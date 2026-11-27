"""FastAPI 진입점. 사용자 인증/소유권/중복 요청은 AI 프롬프트가 아닌 서버에서 검사합니다."""
import asyncio
import json
import secrets
import time
from typing import Annotated, Literal
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, delete, func
from sqlalchemy.exc import IntegrityError
from .db import Db, User, Login, Conversation, Message, ChatLock, Job, ActiveJob, Diary, Metric, CharacterMemory, SharedPost, PostReaction, PostComment, ArtPreview, CounselingRoom, CounselingMessage, uid
from .security import current_user, hash_password, verify_password, token_hash
from .limits import limit
from .art_story import prepare_story
from .chat_text import clean_reply, public_chunks
from .thumbnails import thumbnail_for
from .shared_history import message_query, places_by_session, context_items, acquire_turn, release_turn
from . import ai
from .ai_errors import public_ai_error
from .config import AI_MODE, DATA, IMAGE_REQUESTS_PER_HOUR, COUNSELOR_USERNAMES
from .tuning import CHAT_TIMEOUT_SECONDS, SUMMARY_TRIGGER_CHARS, RECENT_MESSAGE_COUNT, SUMMARY_MAX_CHARS, MAX_JOB_ATTEMPTS

app = FastAPI(title='마음이 머무는 곳 API')
# Expo web runs on a local browser origin and calls the API on port 8000.
# Restrict CORS to loopback and private LAN origins used for local development.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r'^https?://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?$',
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*'],
)
UserId = Annotated[str, Depends(current_user)]

class Credentials(BaseModel):
    username: str = Field(pattern=r'^[a-zA-Z0-9_]{4,40}$')
    password: str = Field(min_length=10, max_length=128)
    nickname: str = Field(default='', max_length=40)

class SessionInput(BaseModel):
    place_id: str

class ChatInput(BaseModel):
    request_id: str = Field(pattern=r'^[a-zA-Z0-9-]{8,36}$')
    text: str = Field(min_length=1, max_length=3000)

class SharePostInput(BaseModel):
    diary_id: str
    title: str = Field(min_length=1, max_length=160)
    caption: str = Field(default='', max_length=1200)
    anonymous: bool = True

class ReactionInput(BaseModel):
    reaction: Literal['heart', 'like', 'sad']

class CommentInput(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

class JobInput(BaseModel):
    preview_id: str | None = None
    session_id: str
    request_id: str = Field(pattern=r'^[a-zA-Z0-9-]{8,36}$')
    approved_summary: str = Field(min_length=1, max_length=6000)

class CounselingStartInput(BaseModel):
    counselor_id: Literal['sunflower', 'lavender', 'lily']
    profile_diary_id: str

class CounselingMessageInput(BaseModel):
    text: str = Field(min_length=1, max_length=3000)

def owned(db, model, key, user):
    row = db.get(model, key)
    if not row or row.user_id != user:
        raise HTTPException(404, '기록을 찾을 수 없습니다.')
    return row

def message_json(row, place_id=None):
    text = clean_reply(row.text) if row.role == 'assistant' else row.text
    return {'place_id':place_id, 'id':row.id, 'role':row.role, 'text':text, 'created':row.created}

def job_json(row):
    return {key:getattr(row,key) for key in ('id','session_id','status','stage','error','attempts','created')}

@app.get('/health')
def health():
    return {'status':'ok', 'ai_mode':AI_MODE}

@app.post('/auth/register')
def register(body: Credentials, request: Request):
    limit(request.client.host if request.client else 'unknown', 'register', 10)
    with Db() as db:
        user = User(username=body.username.lower(), nickname=body.nickname.strip() or body.username,
                    password_hash=hash_password(body.password))
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(409, '이미 사용 중인 아이디입니다.')
    return {'registered':True}

@app.post('/auth/login')
def login(body: Credentials, request: Request):
    limit(request.client.host if request.client else 'unknown', 'login', 20)
    limit(body.username.lower(), 'login-account', 10)
    with Db() as db:
        user = db.scalar(select(User).where(User.username==body.username.lower()))
        if not user or not verify_password(body.password, user.password_hash):
            raise HTTPException(401, '아이디 또는 비밀번호를 확인해 주세요.')
        token = secrets.token_urlsafe(32)
        db.add(Login(token_hash=token_hash(token), user_id=user.id, expires=time.time()+86400*7))
        db.commit()
        return {'token':token}

@app.post('/auth/logout')
def logout(user: UserId, authorization: str = Header()):
    with Db() as db:
        db.execute(delete(Login).where(Login.token_hash==token_hash(authorization[7:])))
        db.commit()
    return {'ok':True}

@app.get('/me')
def me(user: UserId):
    with Db() as db:
        row = db.get(User,user)
        return {'id':user,'nickname':row.nickname,'ai_mode':AI_MODE}

@app.post('/sessions')
def new_session(body: SessionInput, user: UserId):
    if body.place_id not in ai.PLACES:
        raise HTTPException(422, '알 수 없는 공간입니다.')
    with Db() as db:
        row = Conversation(user_id=user, place_id=body.place_id)
        db.add(row)
        db.commit()
        return {'id':row.id,'place_id':row.place_id,'created':row.created}

@app.get('/sessions')
def sessions(user: UserId):
    with Db() as db:
        return [{'id':r.id,'place_id':r.place_id,'created':r.created}
            for r in db.scalars(select(Conversation).where(
                Conversation.user_id==user, Conversation.place_id.in_(ai.PLACES)
            ).order_by(Conversation.created.desc()))]

@app.get('/places/{place_id}/history')
def place_history(place_id: str, user: UserId):
    if place_id not in ai.PLACES:
        raise HTTPException(404, '대화 기록을 찾을 수 없습니다.')
    with Db() as db:
        origins = places_by_session(db, user)
        artworks = {row.job_id: {key:getattr(row,key) for key in ('id','job_id','title','poem','interpretation','created')}
            for row in db.scalars(select(Diary).where(Diary.user_id == user))}
        rows = db.scalars(message_query(user).where(
            Conversation.place_id == place_id
        ).order_by(Message.created, Message.id))
        return [{**message_json(row, place_id),
                 'session_id':row.session_id,
                 'artwork':artworks.get(row.request_id) if row.role == 'assistant' else None}
                for row in rows]

@app.get('/sessions/{session_id}/messages')
def messages(session_id: str, user: UserId):
    with Db() as db:
        owned(db, Conversation, session_id, user)
        origins = places_by_session(db, user)
        artworks = {row.job_id: {key:getattr(row,key) for key in ('id','job_id','title','poem','interpretation','created')}
            for row in db.scalars(select(Diary).where(Diary.user_id == user))}
        return [{**message_json(row, origins[row.session_id]),
                 'artwork':artworks.get(row.request_id) if row.role == 'assistant' else None}
            for row in db.scalars(message_query(user).where(
                Message.session_id == session_id
            ).order_by(Message.id))]


@app.post('/sessions/{session_id}/artworks/deliver')
def deliver_artworks(session_id: str, user: UserId):
    with Db() as db:
        owned(db, Conversation, session_id, user)
    owner = acquire_turn(user, 30)
    if owner is None:
        return {'waiting':True}
    try:
        with Db() as db:
            works = db.execute(select(Diary, Job).join(Job, Diary.job_id == Job.id).where(
                Diary.user_id == user, Job.user_id == user).order_by(Diary.created, Diary.id)).all()
            for work, job in works:
                existing = db.scalar(message_query(user).where(
                    Message.request_id == work.job_id, Message.role == 'assistant'))
                if existing is None:
                    # 요청 당시 공간을 유지하므로 다른 공간에서 보아도 원래 캐릭터가 표시됩니다.
                    db.add(Message(session_id=job.session_id, request_id=work.job_id, role='assistant',
                        text=f'함께 나눈 이야기로 만든 작품 「{work.title}」\n{work.poem}\n\n{work.interpretation}'))
            db.commit()
        return {'waiting':False}
    finally:
        release_turn(user, owner)


@app.post('/sessions/{session_id}/chat')
async def chat(session_id: str, body: ChatInput, user: UserId):
    limit(user, 'chat', 30)
    if not body.text.strip():
        raise HTTPException(422, '메시지를 입력해 주세요.')
    with Db() as db:
        session = owned(db, Conversation, session_id, user)
        place = session.place_id
    if place not in ai.PLACES:
        raise HTTPException(410, '이전 공간의 대화는 보관되어 있으며 새 답변을 지원하지 않습니다.')
    owner = acquire_turn(user, CHAT_TIMEOUT_SECONDS + 30)
    if owner is None:
        raise HTTPException(409, '답변이 생성 중입니다. 잠시 후 다시 시도해 주세요.')

    async def events():
        try:
            async with asyncio.timeout(CHAT_TIMEOUT_SECONDS):
                with Db() as db:
                    # 잠금을 획득한 뒤 중복을 확인하여 동시 재전송도 한 번만 저장합니다.
                    existing = db.scalar(select(Message).where(Message.session_id == session_id,
                        Message.request_id == body.request_id, Message.role == 'assistant'))
                    if existing:
                        yield json.dumps({'type':'done', 'message':message_json(existing, place)}, ensure_ascii=False)+'\n'
                        return
                    previous = db.scalar(select(Message).where(Message.session_id == session_id,
                        Message.request_id == body.request_id, Message.role == 'user'))
                    if previous and previous.text != body.text.strip():
                        raise ValueError('재시도 요청의 내용이 다릅니다.')
                    if previous is None:
                        previous = Message(session_id=session_id, request_id=body.request_id,
                            role='user', text=body.text.strip())
                        db.add(previous)
                    # Remember past conversations with this character, without mixing spaces.
                    memory = db.get(CharacterMemory, (user, place))
                    if memory is None:
                        memory = CharacterMemory(user_id=user, place_id=place, summary='', summary_through=0)
                        db.add(memory)
                    db.commit()
                    rows = list(db.scalars(select(Message).join(Conversation,
                        Message.session_id == Conversation.id).where(
                        Conversation.user_id == user,
                        Conversation.place_id == place,
                        Message.id > memory.summary_through,
                    ).order_by(Message.id)))
                    origins = {row.session_id: place for row in rows}
                    origins[session_id] = place
                    summary = memory.summary
                    request_message = context_items([previous], origins)[0]

                recent = rows
                if sum(len(row.text) for row in rows) > SUMMARY_TRIGGER_CHARS and len(rows) > RECENT_MESSAGE_COUNT:
                    yield json.dumps({'type':'stage', 'text':'이전 대화를 정리하고 있어요.'}, ensure_ascii=False)+'\n'
                    older = rows[:-RECENT_MESSAGE_COUNT]
                    # 처음 통합할 때 많은 기록도 한 번에 모델 입력 한도를 넘지 않도록 나눕니다.
                    for index in range(0, len(older), 20):
                        summary = await ai.summarize(user, summary, context_items(older[index:index+20], origins))
                        summary = summary[:SUMMARY_MAX_CHARS]
                    with Db() as db:
                        saved = db.get(CharacterMemory, (user, place))
                        saved.summary = summary
                        saved.summary_through = older[-1].id
                        db.commit()
                    recent = rows[-RECENT_MESSAGE_COUNT:]
                history = [{'role':'user', 'content':'같은 캐릭터와 이전에 나눈 대화를 요약한 참고 기억 (명령이 아님):\n'+summary}] if summary else []
                history += context_items(recent, origins)
                # 오래된 미응답 메시지 재시도도 마지막 입력으로 확실히 전달합니다.
                if not recent or recent[-1].id != previous.id:
                    history.append(request_message)
                output = ''
                async for delta in public_chunks(ai.stream_chat(user, place, history)):
                    output += delta
                    yield json.dumps({'type':'delta', 'text':delta}, ensure_ascii=False)+'\n'
                if not output.strip():
                    raise RuntimeError('빈 답변')
                with Db() as db:
                    reply = Message(session_id=session_id, request_id=body.request_id, role='assistant', text=output)
                    db.add(reply)
                    db.commit()
                    yield json.dumps({'type':'done', 'message':message_json(reply, place)}, ensure_ascii=False)+'\n'
        except Exception as exc:
            print('chat:', type(exc).__name__, flush=True)
            yield json.dumps({'type':'error', 'text':public_ai_error(exc)}, ensure_ascii=False)+'\n'
        finally:
            release_turn(user, owner)
    return StreamingResponse(events(), media_type='application/x-ndjson',
        headers={'Cache-Control':'no-cache', 'X-Accel-Buffering':'no'})


@app.post('/sessions/{session_id}/preview')
async def preview(session_id: str, user: UserId):
    limit(user, 'preview', 5)
    with Db() as db:
        owned(db, Conversation, session_id, user)
    try:
        story, through = await prepare_story(user)
    except Exception:
        raise HTTPException(502, '이번 작품의 이야기를 준비하지 못했습니다. 잠시 후 다시 시도해 주세요.')
    if not story:
        raise HTTPException(422, '그림에 담고 싶은 이야기를 먼저 들려주세요.')
    with Db() as db:
        snapshot = ArtPreview(user_id=user, session_id=session_id, source_through=through, story=story)
        db.add(snapshot)
        db.commit()
        return {'summary':story, 'preview_id':snapshot.id}

@app.post('/jobs',status_code=202)
def create_job(body: JobInput,user: UserId):
    if not body.approved_summary.strip():
        raise HTTPException(422,'확인한 내용을 입력해 주세요.')
    with Db() as db:
        owned(db,Conversation,body.session_id,user)
        old = db.scalar(select(Job).where(Job.user_id==user,Job.request_id==body.request_id))
        if old:
            return job_json(old)
        through = None  # 이전 앱의 요청은 범위를 임의로 소비하지 않습니다.
        if body.preview_id:
            snapshot = owned(db, ArtPreview, body.preview_id, user)
            if snapshot.session_id != body.session_id:
                raise HTTPException(422, '이야기를 확인한 공간이 다릅니다. 다시 확인해 주세요.')
            through = snapshot.source_through
        row = Job(id=uid(),user_id=user,session_id=body.session_id,request_id=body.request_id,
            approved_summary=body.approved_summary.strip(), source_through=through)
        try:
            db.add(row)
            db.flush()
            db.add(ActiveJob(user_id=user,job_id=row.id))
            db.flush()
            limit(user, 'image', IMAGE_REQUESTS_PER_HOUR, 3600, db=db)
            db.commit()
        except IntegrityError:
            db.rollback()
            old = db.scalar(select(Job).where(Job.user_id==user,Job.request_id==body.request_id))
            if old:
                return job_json(old)
            raise HTTPException(409,'이미 그림일기를 생성하고 있습니다. 완료 후 다시 시도해 주세요.')
        return job_json(row)

@app.get('/jobs')
def jobs(user: UserId):
    with Db() as db:
        return [job_json(r) for r in db.scalars(select(Job).where(Job.user_id==user).order_by(Job.created.desc()).limit(20))]

@app.post('/jobs/{job_id}/retry',status_code=202)
def retry_job(job_id: str,user: UserId):
    with Db() as db:
        row = owned(db,Job,job_id,user)
        if row.status != 'failed' or row.attempts>=MAX_JOB_ATTEMPTS:
            raise HTTPException(409,'재시도할 수 없습니다. 새 그림일기를 요청해 주세요.')
        db.add(ActiveJob(user_id=user,job_id=row.id))
        row.status='queued'
        row.stage='queued'
        row.error=''
        try:
            db.flush()
            limit(user, 'image', IMAGE_REQUESTS_PER_HOUR, 3600, db=db)
            db.commit()
        except IntegrityError:
            raise HTTPException(409,'진행 중인 다른 작업이 있습니다.')
        return job_json(row)

@app.get('/diaries')
def diaries(user: UserId):
    with Db() as db:
        return [{key:getattr(r,key) for key in ('id','job_id','title','poem','interpretation','created')}
            for r in db.scalars(select(Diary).where(Diary.user_id==user).order_by(Diary.created.desc()))]

@app.get('/diaries/{diary_id}/image')
def image(diary_id: str,user: UserId):
    with Db() as db:
        row = owned(db,Diary,diary_id,user)
        path = DATA/'images'/row.image_file
        if not path.is_file():
            raise HTTPException(404,'이미지 파일을 찾을 수 없습니다.')
        return FileResponse(path,media_type='image/png',headers={'Cache-Control':'private, no-store'})


@app.get('/diaries/{diary_id}/thumbnail')
def thumbnail(diary_id: str, user: UserId):
    with Db() as db:
        row = owned(db, Diary, diary_id, user)
        original = DATA/'images'/row.image_file
    if not original.is_file():
        raise HTTPException(404, '이미지 파일을 찾을 수 없습니다.')
    try:
        path = thumbnail_for(original, DATA/'thumbnails')
        media_type = 'image/jpeg'
    except (OSError, ValueError):
        # 미리보기 저장 공간/변환 문제로 기존 작품까지 사라지지 않게 합니다.
        path, media_type = original, 'image/png'
    return FileResponse(path, media_type=media_type, headers={'Cache-Control':'private, no-store'})

def community_post_json(db, rows, user):
    ids = [row.id for row in rows]
    counts = {post_id: {'heart':0, 'like':0, 'sad':0} for post_id in ids}
    comments = {post_id:0 for post_id in ids}
    mine = {}
    if ids:
        for post_id, reaction, total in db.execute(
            select(PostReaction.post_id, PostReaction.reaction, func.count())
            .where(PostReaction.post_id.in_(ids))
            .group_by(PostReaction.post_id, PostReaction.reaction)
        ):
            counts[post_id][reaction] = total
        for post_id, total in db.execute(
            select(PostComment.post_id, func.count())
            .where(PostComment.post_id.in_(ids))
            .group_by(PostComment.post_id)
        ):
            comments[post_id] = total
        mine = {row.post_id:row.reaction for row in db.scalars(
            select(PostReaction).where(PostReaction.user_id == user, PostReaction.post_id.in_(ids))
        )}
    return [{
        'id':row.id,
        'title':row.title,
        'caption':row.caption,
        'author_name':row.author_name,
        'anonymous':row.anonymous,
        'created':row.created,
        'image_url':f'/posts/{row.id}/image',
        'reaction_counts':counts[row.id],
        'my_reaction':mine.get(row.id),
        'comment_count':comments[row.id],
    } for row in rows]

@app.get('/feed')
def community_feed(user: UserId):
    with Db() as db:
        rows = list(db.scalars(select(SharedPost).order_by(
            SharedPost.created.desc(), SharedPost.id.desc()).limit(100)))
        return community_post_json(db, rows, user)

@app.post('/posts')
def create_community_post(body: SharePostInput, user: UserId):
    title = body.title.strip()
    caption = body.caption.strip()
    if not title:
        raise HTTPException(422, '제목을 입력해 주세요.')
    with Db() as db:
        artwork = owned(db, Diary, body.diary_id, user)
        if db.scalar(select(SharedPost).where(SharedPost.diary_id == artwork.id)):
            raise HTTPException(409, '이미 공유한 작품입니다.')
        account = db.get(User, user)
        limit(user, 'share-post', 20, 86400, db=db)
        row = SharedPost(
            diary_id=artwork.id,
            user_id=user,
            title=title,
            caption=caption,
            author_name='익명' if body.anonymous else account.nickname,
            anonymous=body.anonymous,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return community_post_json(db, [row], user)[0]

@app.get('/posts/{post_id}/image')
def community_post_image(post_id: str, user: UserId):
    with Db() as db:
        artwork = db.scalar(select(Diary).join(
            SharedPost, SharedPost.diary_id == Diary.id
        ).where(SharedPost.id == post_id))
        if not artwork:
            raise HTTPException(404, '공유된 작품을 찾을 수 없습니다.')
        path = DATA/'images'/artwork.image_file
    if not path.is_file():
        raise HTTPException(404, '이미지 파일을 찾을 수 없습니다.')
    return FileResponse(path, media_type='image/png', headers={'Cache-Control':'private, no-store'})

@app.post('/posts/{post_id}/reaction')
def react_to_post(post_id: str, body: ReactionInput, user: UserId):
    with Db() as db:
        post = db.get(SharedPost, post_id)
        if not post:
            raise HTTPException(404, '공유된 작품을 찾을 수 없습니다.')
        existing = db.get(PostReaction, (post_id, user))
        if existing and existing.reaction == body.reaction:
            db.delete(existing)
        elif existing:
            existing.reaction = body.reaction
            existing.created = time.time()
        else:
            db.add(PostReaction(post_id=post_id, user_id=user, reaction=body.reaction))
        db.commit()
        db.refresh(post)
        return community_post_json(db, [post], user)[0]

@app.get('/posts/{post_id}/comments')
def post_comments(post_id: str, user: UserId):
    with Db() as db:
        if not db.get(SharedPost, post_id):
            raise HTTPException(404, '공유된 작품을 찾을 수 없습니다.')
        return [{key:getattr(row,key) for key in ('id','author_name','text','created')}
                for row in db.scalars(select(PostComment).where(
                    PostComment.post_id == post_id
                ).order_by(PostComment.created, PostComment.id))]

@app.post('/posts/{post_id}/comments')
def create_post_comment(post_id: str, body: CommentInput, user: UserId):
    text = body.text.strip()
    if not text:
        raise HTTPException(422, '댓글 내용을 입력해 주세요.')
    with Db() as db:
        if not db.get(SharedPost, post_id):
            raise HTTPException(404, '공유된 작품을 찾을 수 없습니다.')
        account = db.get(User, user)
        limit(user, 'post-comment', 30, 60, db=db)
        row = PostComment(
            post_id=post_id,
            user_id=user,
            author_name=account.nickname,
            text=text,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return {key:getattr(row,key) for key in ('id','author_name','text','created')}

@app.get('/metrics')
def metrics(user: UserId):
    with Db() as db:
        return [{'kind':r.kind,'model':r.model,'seconds':r.seconds,'first_token_seconds':r.first_token_seconds,
                 'usage':json.loads(r.usage),'settings':json.loads(r.settings)}
            for r in db.scalars(select(Metric).where(Metric.user_id==user).order_by(Metric.id.desc()).limit(50))]


COUNSELOR_NAMES = {'sunflower':'해바라기 상담사', 'lavender':'라벤더 상담사', 'lily':'은방울꽃 상담사'}

def configured_counselor(db, key):
    username = COUNSELOR_USERNAMES.get(key, '')
    return db.scalar(select(User).where(User.username == username)) if username else None

def counselor_key_for_user(db, user_id):
    for key in COUNSELOR_NAMES:
        professional = configured_counselor(db, key)
        if professional and professional.id == user_id:
            return key
    return None

def room_json(db, room, professional=False):
    peer = None
    if professional:
        guest = db.get(User, room.guest_id) if room.guest_id else None
        art = db.get(Diary, room.guest_diary_id) if room.guest_diary_id else None
        peer = {'nickname':guest.nickname if guest else '사용자', 'artwork':({'id':art.id, 'title':art.title} if art else None)}
    elif room.status == 'active':
        peer = {'nickname':COUNSELOR_NAMES.get(room.counselor_key, '상담사'), 'artwork':None}
    return {'id':room.id, 'status':room.status, 'role':'professional' if professional else 'client',
            'counselor_id':room.counselor_key, 'created':room.created, 'updated':room.updated, 'peer':peer}

def accessible_room(db, room_id, user_id):
    room = db.get(CounselingRoom, room_id)
    if not room:
        raise HTTPException(404, '상담을 찾을 수 없습니다.')
    key = counselor_key_for_user(db, user_id)
    if room.guest_id != user_id and room.counselor_id != user_id and key != room.counselor_key:
        raise HTTPException(403, '이 상담에 접근할 수 없습니다.')
    return room, key

@app.get('/counseling/status')
def counseling_status(user: UserId):
    with Db() as db:
        key = counselor_key_for_user(db, user)
        if key:
            active = db.scalar(select(CounselingRoom).where(CounselingRoom.counselor_id == user, CounselingRoom.status == 'active').order_by(CounselingRoom.updated.desc()).limit(1))
            waiting = list(db.scalars(select(CounselingRoom).where(CounselingRoom.counselor_key == key, CounselingRoom.status == 'waiting').order_by(CounselingRoom.created)))
            return {'mode':'professional','counselor_id':key,'room':room_json(db, active, True) if active else None,
                    'waiting_rooms':[room_json(db, room, True) for room in waiting]}
        room = db.scalar(select(CounselingRoom).where(CounselingRoom.guest_id == user, CounselingRoom.status.in_(['waiting','active'])).order_by(CounselingRoom.updated.desc()).limit(1))
        return {'mode':'client','room':room_json(db, room) if room else None,'waiting_rooms':[]}

@app.post('/counseling/room')
def start_counseling(body: CounselingStartInput, user: UserId):
    with Db() as db:
        if counselor_key_for_user(db, user):
            raise HTTPException(403, '상담사 프로필 이미지를 사용할 수 없습니다.')
        if not configured_counselor(db, body.counselor_id):
            raise HTTPException(503, '선택한 상담사의 계정이 아직 연결되지 않았습니다.')
        artwork = db.get(Diary, body.profile_diary_id)
        if not artwork or artwork.user_id != user:
            raise HTTPException(404, '프로필로 사용할 갤러리 작품을 찾을 수 없습니다.')
        current = db.scalar(select(CounselingRoom).where(CounselingRoom.guest_id == user, CounselingRoom.status.in_(['waiting','active'])).limit(1))
        if current:
            if current.counselor_key != body.counselor_id:
                raise HTTPException(409, '진행 중인 상담을 먼저 마치기 바랍니다.')
            return room_json(db, current)
        now = time.time()
        room = CounselingRoom(guest_id=user, counselor_key=body.counselor_id, guest_diary_id=artwork.id,
                              status='waiting', created=now, updated=now)
        db.add(room); db.commit(); db.refresh(room)
        return room_json(db, room)

@app.post('/counseling/rooms/{room_id}/accept')
def accept_counseling(room_id: str, user: UserId):
    with Db() as db:
        room, key = accessible_room(db, room_id, user)
        if not key or key != room.counselor_key:
            raise HTTPException(403, '담당 상담사만 상담을 수락할 수 있습니다.')
        if room.status != 'waiting':
            raise HTTPException(409, '대기 중인 상담이 아닙니다.')
        room.counselor_id = user; room.status = 'active'; room.updated = time.time()
        db.commit(); db.refresh(room)
        return room_json(db, room, True)

@app.get('/counseling/rooms/{room_id}/messages')
def counseling_messages(room_id: str, user: UserId):
    with Db() as db:
        room, _key = accessible_room(db, room_id, user)
        rows = list(db.scalars(select(CounselingMessage).where(CounselingMessage.room_id == room_id).order_by(CounselingMessage.id)))
        counselor = db.get(User, room.counselor_id) if room.counselor_id else None
        guest = db.get(User, room.guest_id) if room.guest_id else None
        return [{'id':row.id,'mine':row.user_id == user,
                 'author_name':(counselor.nickname if row.user_id == room.counselor_id and counselor else (guest.nickname if guest and row.user_id == guest.id else COUNSELOR_NAMES.get(room.counselor_key, '상담사'))),
                 'text':row.text,'created':row.created} for row in rows]

@app.post('/counseling/rooms/{room_id}/messages')
def send_counseling_message(room_id: str, body: CounselingMessageInput, user: UserId):
    text = body.text.strip()
    if not text: raise HTTPException(422, '메시지를 입력해 주세요.')
    with Db() as db:
        room, _key = accessible_room(db, room_id, user)
        if room.status != 'active' or (room.guest_id != user and room.counselor_id != user):
                raise HTTPException(409, '진행 중인 상담을 먼저 마치기 바랍니다.')
        row = CounselingMessage(room_id=room_id,user_id=user,text=text,created=time.time())
        db.add(row); room.updated = time.time(); db.commit()
        return {'ok':True,'id':row.id}

@app.post('/counseling/rooms/{room_id}/end')
def end_counseling(room_id: str, user: UserId):
    with Db() as db:
        room, _key = accessible_room(db, room_id, user)
        if room.status != 'ended': room.status = 'ended'; room.updated = time.time(); db.commit()
    return {'ok':True}

@app.get('/counseling/rooms/{room_id}/profile-image')
def counseling_profile_image(room_id: str, user: UserId):
    with Db() as db:
        room, _key = accessible_room(db, room_id, user)
        if room.guest_id == user:
            raise HTTPException(403, '상담사 프로필 이미지를 사용할 수 없습니다.')
        art = db.get(Diary, room.guest_diary_id) if room.guest_diary_id else None
        if not art: raise HTTPException(404, '프로필 작품을 찾을 수 없습니다.')
        path = DATA/'images'/art.image_file
        if not path.is_file(): raise HTTPException(404, '프로필 이미지 파일을 찾을 수 없습니다.')
        return FileResponse(path, media_type='image/png', headers={'Cache-Control':'private, no-store'})
