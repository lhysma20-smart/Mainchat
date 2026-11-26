import demo from "../config/demo.json";
import { parseEmoticon } from "../config/emoticons";
import type {
  ApprovedSnapshot,
  Message,
  PlaceId,
  Post,
  Session,
} from "../types";

const characterReplies: Record<PlaceId, string[]> = {
  forest: [
    "어, 잠깐—그 말이 마음에 콕 남았구나. 내가 제대로 들었는지 궁금해. 어떤 부분이 제일 오래 남았어?",
    "그 장면이 자꾸 돌아오는구나. 나도 낯선 가지 앞에서는 잠깐 멈춰 살펴봐. 천천히 말해도 돼.",
    "걱정되는데도 한 발 내딛은 게 보여. 도토리만 한 걸음이어도 네 하루에선 소중한 일이야.",
  ],
  ocean: [
    "기다렸던 약속이었으니 허전했겠다. 제일 기대했던 순간이 뭐였어?",
    "그 일은 사실이지만, 네가 중요하지 않다는 건 아직 모르는 부분이네. 다른 가능성도 같이 볼까?",
    "서둘러 결론 내릴 필요는 없어. 지금 확실히 아는 것부터 같이 짚어보자.",
  ],
};

const emoticonReplies: Record<string, Record<PlaceId, string>> = {
  "일하기시러잉": {
    forest: "쪼르르 달려와서 공감해 줄게! 일하기 싫은 날엔 도토리 껍질 까는 것도 귀찮아. 잠깐 눈 감고 숨 한번 크게 쉬어볼까?",
    ocean: "누구나 멈추고 싶은 날이 있지. 무리해서 노를 젓지 말고 잠깐 흘러가는 대로 마음을 놓아봐.",
  },
  "끝!": {
    forest: "와아, 끝났다니 정말 축하해! 꼬리를 힘차게 흔들며 박수 칠게! 오늘 고생 많았어!",
    ocean: "무사히 항해를 마쳤구나. 큰 짐 하나 덜어낸 기분이지? 이제 편안하게 날개를 쉬어줘.",
  },
  "견뎌": {
    forest: "불꽃 속에서도 씩씩하게 버티고 있구나... 그래도 너무 힘들 땐 억지로 견디지 않아도 돼. 곁에 있어 줄게.",
    ocean: "거센 바람을 온몸으로 견디고 있네. 버텨내는 네 마음이 참 단단하지만, 혼자 다 감당하지 않아도 돼.",
  },
  "탈진": {
    forest: "아이쿠, 완전히 방전됐구나! 도토리 방석 위에 폭 누워서 푹 쉬어. 지금은 아무것도 안 해도 돼.",
    ocean: "파도에 지쳐 날개가 무거워졌나 봐. 조용한 모래사장에 앉아서 바람 소리 들으며 잠시 쉬자.",
  },
  "사직서": {
    forest: "어머나, 마음에 사직서를 품고 버티고 있었구나! 얼마나 답답하고 무거웠을까... 무슨 일 있었는지 이야기해 줄래?",
    ocean: "새로운 길을 떠나고 싶은 마음이 가득 찼구나. 그만큼 오늘의 무게가 버거웠다는 거겠지. 마음을 솔직하게 마주해 보자.",
  },
  "대단해요!": {
    forest: "에헤헤, 고마워! 칭찬을 들으니 꼬리가 퐁퐁 흔들려. 너도 오늘 하루 정말 대단했어!",
    ocean: "고마워. 긍정적인 눈빛을 보내주니 기운이 나네. 너의 하루도 빛나고 있어.",
  },
  "내일 뵙겠습니다": {
    forest: "오늘 하루 정말 고생 많았어! 푹 자고 내일 또 웃는 얼굴로 쪼르르 만나자!",
    ocean: "오늘 항해도 수고 많았어. 편안한 밤 보내고 내일 또 맑은 바람 맞으며 보자.",
  },
  "취침": {
    forest: "포근한 이불 꼭 덮고 좋은 꿈 꿔. 밤새 숲속 바람이 널 지켜줄 거야. 잘 자!",
    ocean: "잔잔한 밤바다처럼 평온한 밤이 되길 바라. 오늘 하루의 무게는 다 내려놓고 쉬어.",
  },
  "기상": {
    forest: "좋은 아침이야! 기지개 쭉 켜고 상쾌하게 시작해볼까? 오늘 하루도 내가 응원할게!",
    ocean: "새벽 햇살이 바다에 비치네. 시원한 공기 마시며 오늘도 네 호흡대로 나아가보자.",
  },
  "할일": {
    forest: "할 일이 많아 눈물이 핑 도는구나... 하지만 한 걸음씩 차근차근 해내면 돼. 네 곁에서 같이 응원할게!",
    ocean: "파도처럼 밀려오는 일들 앞에서 막막하겠다. 지금 제일 먼저 할 수 있는 작은 일 하나만 골라볼까?",
  },
  "바쁘세요?": {
    forest: "하나도 안 바빠! 언제든 네 이야기 들을 준비가 되어 있어. 무슨 일 있어?",
    ocean: "여기 바람은 언제나 여유로워. 네가 부르면 언제든 날아올 준비가 되어 있지.",
  },
  "난 괜찮아..": {
    forest: "눈물 글썽거리면서 괜찮다고 하면 더 마음이 쓰여... 내 앞에서는 억지로 웃지 않아도 돼.",
    ocean: "괜찮다고 말하면서도 마음속 파도는 높게 치고 있는 건 아닐까? 솔직한 마음을 편하게 내려놔 봐.",
  },
};

export const mockConfig = { delayMs: 800, failNext: false };
export const id = () =>
  `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
export const now = () => new Date().toISOString();
async function delay(signal?: AbortSignal) {
  if (signal?.aborted) throw new Error("취소됨");
  await new Promise<void>((resolve, reject) => {
    const cancel = () => {
      clearTimeout(timer);
      reject(new Error("취소됨"));
    };
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", cancel);
      resolve();
    }, mockConfig.delayMs);
    signal?.addEventListener("abort", cancel, { once: true });
  });
  if (mockConfig.failNext) {
    mockConfig.failNext = false;
    throw new Error("시연 실패입니다. 다시 시도해 주세요.");
  }
}
export const ChatService = {
  async send(
    sessionId: string,
    message: string,
    history: Message[],
    placeId?: PlaceId,
  ): Promise<Message> {
    await delay();
    const currentPlace = placeId || "forest";
    const emoticon = parseEmoticon(message);
    let replyText = "";

    if (emoticon && emoticonReplies[emoticon.name]) {
      replyText = emoticonReplies[emoticon.name][currentPlace] || emoticonReplies[emoticon.name].forest;
    } else if (emoticon) {
      replyText =
        currentPlace === "forest"
          ? `[이모티콘] '${emoticon.name}' 표정이 귀여워! 네 마음이 잘 느껴져.`
          : `[이모티콘] '${emoticon.name}' 표현이 참 솔직하고 좋네. 그 마음 잘 전달됐어.`;
    } else {
      const replies = characterReplies[currentPlace] || [
        "이야기해 줘서 고마워. 그 순간 어떤 마음이 가장 크게 느껴졌어?",
        "그 마음을 서둘러 정리하지 않아도 괜찮아. 지금 너에게 필요한 건 무엇일까?",
        "오늘의 너에게 건네고 싶은 한마디가 있다면 들려줄래?",
      ];
      replyText =
        replies[history.filter((m) => m.role === "user").length % replies.length];
    }

    return {
      id: id(),
      role: "assistant",
      text: replyText,
      createdAt: now(),
      status: "sent",
    };
  },
};
export const DiaryService = {
  async summarize(sessionId: string, session: Session, signal?: AbortSignal) {
    await delay(signal);
    return session.isDemo
      ? {
          summary: demo.summary,
          emotions: demo.suggestedEmotions,
          symbols: ["우산", "새싹"],
        }
      : {
          summary: session.messages
            .filter((m) => m.role === "user" && m.status === "sent")
            .map((m) => m.text)
            .join("\n"),
          emotions: ["직접 적어 주세요"],
          symbols: [],
        };
  },
  async generate(approvedSummary: string, signal?: AbortSignal) {
    await delay(signal);
    return {
      title: demo.diary.title,
      poem: demo.diary.poem,
      imageKey: "demo-art" as const,
      interpretation: `${demo.diary.interpretation}\n제공된 예시 작품·본문입니다. 승인한 요약을 바탕으로 직접 수정해 주세요.`,
    };
  },
};
export const FeedService = {
  async publish(
    snapshot: ApprovedSnapshot,
    signal?: AbortSignal,
  ): Promise<Post> {
    await delay(signal);
    // Explicit allowlist: never spread a Diary/Session into the public model.
    return {
      id: id(),
      alias: "익명의 산책자",
      title: snapshot.title,
      poem: snapshot.poem,
      imageKey: snapshot.imageKey,
      reactions: 0,
      reacted: false,
      createdAt: now(),
      comments: [],
    };
  },
};
export function newSession(
  placeId: Session["placeId"],
  greeting: string,
  useDemo = false,
): Session {
  return {
    id: id(),
    placeId,
    createdAt: now(),
    updatedAt: now(),
    isDemo: useDemo,
    messages: useDemo
      ? demo.messages.map((m) => ({
          ...m,
          role: m.role as Message["role"],
          id: id(),
          createdAt: now(),
          status: "sent",
        }))
      : [
          {
            id: id(),
            role: "assistant",
            text: greeting,
            createdAt: now(),
            status: "sent",
          },
        ],
  };
}
