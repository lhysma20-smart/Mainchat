"""토리(forest)와 나루(ocean) 대화의 세션 상태 판정과 감정 분석 JSON 검증을 담당합니다."""
import re
from typing import Literal
from pydantic import BaseModel, Field

EMOTIONS = ('기쁨', '분노', '상처', '슬픔', '당황', '불안')
SUMMARY_PREFIX = '같은 캐릭터와 이전에 나눈 대화를 요약한 참고 기억'

CRISIS_TOKENS = (
    '죽고싶',
    '자살',
    '자해',
    '살기싫',
    '없어지고싶',
    '사라지고싶',
    '끝내고싶',
    '더이상못살',
    '스스로목숨',
    '목숨을끊',
)

ANALYSIS_DECLINE_TOKENS = ('분석하지마', '분석안', '리포트안', '시쓰지마', '시만들지마')
ANALYSIS_REQUEST_RE = re.compile(r'(감정\s*분석|분석\s*(?:좀\s*)?해|리포트|시(?:로|를)?\s*(?:써|만들|지어|남겨|담아))')
AFFIRMATIVE_RE = re.compile(r'(?:(?:응+|어+|네+|예+|좋아+|그래+|해\s*줘+|부탁해+|할래+|ㅇㅇ|ㄱㄱ|콜)[,!~\s.]*)+')


class EmotionScores(BaseModel):
    기쁨: int = 0
    분노: int = 0
    상처: int = 0
    슬픔: int = 0
    당황: int = 0
    불안: int = 0


class EvidenceItem(BaseModel):
    emotion: Literal['기쁨', '분노', '상처', '슬픔', '당황', '불안']
    quote: str = ''


class RawEmotionAnalysis(BaseModel):
    """OpenAI Structured Outputs strict 스키마(dict 미사용)와 호환되는 응답 모델."""
    emotion_scores: EmotionScores = Field(default_factory=EmotionScores)
    top2_emotions: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    intensity: Literal['낮음', '보통', '높음'] = '낮음'
    diagnosis: str = ''
    context_keywords: list[str] = Field(default_factory=list)
    context_summary: str = ''
    one_line: str = ''
    risk_flag: bool = False
    insufficient_data: bool = False


class EmotionAnalysis(BaseModel):
    emotion_scores: dict[str, int] = Field(default_factory=dict)
    top2_emotions: list[str] = Field(default_factory=list)
    evidence: dict[str, str] = Field(default_factory=dict)
    intensity: Literal['낮음', '보통', '높음'] = '낮음'
    diagnosis: str = ''
    context_keywords: list[str] = Field(default_factory=list)
    context_summary: str = ''
    one_line: str = ''
    risk_flag: bool = False
    insufficient_data: bool = False


def conversation_turns(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    """합성된 요약 기억 항목을 제외한 실제 대화 턴만 반환합니다."""
    return [
        m for m in messages
        if not (m.get('role') == 'user' and m.get('content', '').startswith(SUMMARY_PREFIX))
    ]


def is_crisis_text(text: str) -> bool:
    compact = re.sub(r'\s+', '', text)
    return any(token in compact for token in CRISIS_TOKENS)


def detect_safety(messages: list[dict[str, str]]) -> Literal['normal', 'crisis', 'post_crisis']:
    turns = conversation_turns(messages)
    user_indices = [i for i, m in enumerate(turns) if m.get('role') == 'user']
    if not user_indices:
        return 'normal'
    last_idx = user_indices[-1]
    if is_crisis_text(turns[last_idx].get('content', '')):
        return 'crisis'
    if len(user_indices) >= 2:
        prev_idx = user_indices[-2]
        if is_crisis_text(turns[prev_idx].get('content', '')):
            return 'post_crisis'
        between_assistant = [
            m.get('content', '')
            for m in turns[prev_idx + 1:last_idx]
            if m.get('role') == 'assistant'
        ]
        if any('109' in text and ('119' in text or '1388' in text or '전화' in text) for text in between_assistant):
            return 'post_crisis'
    return 'normal'


def detect_analysis_requested(messages: list[dict[str, str]], safety: str) -> bool:
    if safety == 'crisis':
        return False
    turns = conversation_turns(messages)
    user_indices = [i for i, m in enumerate(turns) if m.get('role') == 'user']
    if not user_indices:
        return False
    last_idx = user_indices[-1]
    last_text = turns[last_idx].get('content', '').strip()
    compact = re.sub(r'\s+', '', last_text)
    if any(token in compact for token in ANALYSIS_DECLINE_TOKENS):
        return False
    if ANALYSIS_REQUEST_RE.search(last_text):
        return True
    prior_assistants = [
        m.get('content', '') for m in turns[:last_idx] if m.get('role') == 'assistant'
    ]
    if prior_assistants and AFFIRMATIVE_RE.fullmatch(last_text):
        prev = prior_assistants[-1]
        if any(topic in prev for topic in ('시로', '시를', '감정 분석', '리포트')) and any(
            cue in prev for cue in ('?', '볼까', '줄까', '어때', '원해')
        ):
            return True
    return False


def validate_emotion_analysis(raw: EmotionAnalysis | RawEmotionAnalysis) -> EmotionAnalysis:
    """감정 6종 점수 합계 100, 상위 2개, 강도 기준을 서버 코드에서 재검증합니다."""
    if raw.insufficient_data:
        return EmotionAnalysis(
            emotion_scores={emotion: 0 for emotion in EMOTIONS},
            top2_emotions=['', ''],
            evidence={},
            intensity='낮음',
            diagnosis='',
            context_keywords=[],
            context_summary='',
            one_line='',
            risk_flag=raw.risk_flag,
            insufficient_data=True,
        )

    raw_scores = (
        raw.emotion_scores.model_dump()
        if isinstance(raw.emotion_scores, EmotionScores)
        else raw.emotion_scores
    )
    scores = {emotion: max(0, int(raw_scores.get(emotion, 0))) for emotion in EMOTIONS}
    total = sum(scores.values())
    if total == 0:
        return EmotionAnalysis(
            emotion_scores={emotion: 0 for emotion in EMOTIONS},
            top2_emotions=['', ''],
            evidence={},
            intensity='낮음',
            risk_flag=raw.risk_flag,
            insufficient_data=True,
        )

    if total != 100:
        exact = {emotion: scores[emotion] * 100 / total for emotion in EMOTIONS}
        floored = {emotion: int(exact[emotion]) for emotion in EMOTIONS}
        remainder = 100 - sum(floored.values())
        order = sorted(
            range(len(EMOTIONS)),
            key=lambda idx: (exact[EMOTIONS[idx]] - floored[EMOTIONS[idx]], idx),
            reverse=True,
        )
        for idx in order[:remainder]:
            floored[EMOTIONS[idx]] += 1
        scores = floored

    ranked = [
        EMOTIONS[idx]
        for idx in sorted(
            range(len(EMOTIONS)),
            key=lambda idx: (scores[EMOTIONS[idx]], idx),
            reverse=True,
        )
    ]
    candidate = list(raw.top2_emotions)
    if (
        len(candidate) == 2
        and candidate[0] in EMOTIONS
        and candidate[1] in EMOTIONS
        and candidate[0] != candidate[1]
        and [scores[candidate[0]], scores[candidate[1]]] == [scores[ranked[0]], scores[ranked[1]]]
    ):
        top2 = candidate
    else:
        top2 = ranked[:2]

    top2_sum = scores[top2[0]] + scores[top2[1]]
    intensity: Literal['낮음', '보통', '높음'] = (
        '낮음' if top2_sum < 50 else ('보통' if top2_sum <= 70 else '높음')
    )
    raw_evidence = (
        {item.emotion: item.quote for item in raw.evidence}
        if isinstance(raw.evidence, list)
        else raw.evidence
    )
    evidence = {
        key: str(value).strip()
        for key, value in raw_evidence.items()
        if key in EMOTIONS and scores[key] > 0 and str(value).strip()
    }
    return EmotionAnalysis(
        emotion_scores=scores,
        top2_emotions=top2,
        evidence=evidence,
        intensity=intensity,
        diagnosis=raw.diagnosis.strip(),
        context_keywords=[str(item).strip() for item in raw.context_keywords if str(item).strip()][:3],
        context_summary=raw.context_summary.strip(),
        one_line=raw.one_line.strip(),
        risk_flag=raw.risk_flag,
        insufficient_data=False,
    )


def format_session_context(
    safety: str,
    analysis_requested: bool,
    analysis: EmotionAnalysis | None = None,
) -> str:
    lines = [
        '[SESSION_STATE]',
        f'safety: {safety}',
        f'analysis_requested: {"true" if analysis_requested else "false"}',
        '[/SESSION_STATE]',
        '[EMOTION_ANALYSIS]',
    ]
    if analysis_requested and safety != 'crisis' and analysis is not None and not analysis.insufficient_data:
        lines.append(analysis.model_dump_json())
    lines.append('[/EMOTION_ANALYSIS]')
    return '\n'.join(lines)
