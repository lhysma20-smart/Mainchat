// Node.js 환경(테스트 러너)에서 PNG require 지원
if (
  typeof require !== "undefined" &&
  (require as unknown as { extensions?: Record<string, () => number> }).extensions &&
  !(require as unknown as { extensions: Record<string, () => number> }).extensions[".png"]
) {
  (require as unknown as { extensions: Record<string, () => number> }).extensions[".png"] = () => 1;
}

export interface Emoticon {
  id: string;
  name: string;
  source: any;
  category?: string;
}

export const emoticons: Emoticon[] = [
  // 1행
  {
    id: "work",
    name: "열일",
    source: require("../../assets/emoticons/work.png"),
  },
  {
    id: "dont_want_to_work",
    name: "일하기시러잉",
    source: require("../../assets/emoticons/dont_want_to_work.png"),
  },
  {
    id: "busy",
    name: "바쁘세요?",
    source: require("../../assets/emoticons/busy.png"),
  },
  {
    id: "angry",
    name: "화남",
    source: require("../../assets/emoticons/angry.png"),
  },
  {
    id: "todo",
    name: "할일",
    source: require("../../assets/emoticons/todo.png"),
  },
  {
    id: "done",
    name: "끝!",
    source: require("../../assets/emoticons/done.png"),
  },
  // 2행
  {
    id: "great",
    name: "대단해요!",
    source: require("../../assets/emoticons/great.png"),
  },
  {
    id: "shy",
    name: "쑥스럽네용",
    source: require("../../assets/emoticons/shy.png"),
  },
  {
    id: "good_idea",
    name: "굿아이디어!",
    source: require("../../assets/emoticons/good_idea.png"),
  },
  {
    id: "leave_it_to_me",
    name: "맡겨주세요!",
    source: require("../../assets/emoticons/leave_it_to_me.png"),
  },
  {
    id: "im_fine",
    name: "난 괜찮아..",
    source: require("../../assets/emoticons/im_fine.png"),
  },
  {
    id: "endure",
    name: "견뎌",
    source: require("../../assets/emoticons/endure.png"),
  },
  // 3행
  {
    id: "please_check",
    name: "확인부탁드립니다!",
    source: require("../../assets/emoticons/please_check.png"),
  },
  {
    id: "checked",
    name: "확인했습니닷!",
    source: require("../../assets/emoticons/checked.png"),
  },
  {
    id: "on_my_way",
    name: "얼른 가겠습니닷!!",
    source: require("../../assets/emoticons/on_my_way.png"),
  },
  {
    id: "safe_trip",
    name: "조심히 오세요",
    source: require("../../assets/emoticons/safe_trip.png"),
  },
  {
    id: "important",
    name: "중요",
    source: require("../../assets/emoticons/important.png"),
  },
  {
    id: "exhausted",
    name: "탈진",
    source: require("../../assets/emoticons/exhausted.png"),
  },
  // 4행
  {
    id: "mirror",
    name: "거울보기",
    source: require("../../assets/emoticons/mirror.png"),
  },
  {
    id: "resignation",
    name: "사직서",
    source: require("../../assets/emoticons/resignation.png"),
  },
  {
    id: "see_you_tomorrow",
    name: "내일 뵙겠습니다",
    source: require("../../assets/emoticons/see_you_tomorrow.png"),
  },
  {
    id: "goodbye",
    name: "들어가세요",
    source: require("../../assets/emoticons/goodbye.png"),
  },
  {
    id: "sleep",
    name: "취침",
    source: require("../../assets/emoticons/sleep.png"),
  },
  {
    id: "wake_up",
    name: "기상",
    source: require("../../assets/emoticons/wake_up.png"),
  },
];

const emoticonMapById = new Map<string, Emoticon>(
  emoticons.map((e) => [e.id, e]),
);

const emoticonMapByName = new Map<string, Emoticon>(
  emoticons.map((e) => [e.name, e]),
);

export function formatEmoticonMessage(emoticon: Emoticon): string {
  return `[이모티콘: ${emoticon.name}]`;
}

export function parseEmoticon(text: string): Emoticon | null {
  if (!text) return null;
  const trimmed = text.trim();

  // Pattern: [이모티콘: 이름] or [emoticon: id]
  const match = trimmed.match(/^\[(?:이모티콘|emoticon):\s*([^\]]+)\]$/i);
  if (match) {
    const key = match[1].trim();
    return emoticonMapByName.get(key) || emoticonMapById.get(key) || null;
  }

  // Exact match by name or id
  return emoticonMapByName.get(trimmed) || emoticonMapById.get(trimmed) || null;
}
