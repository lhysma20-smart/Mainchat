import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, Text, TextInput, View } from "react-native";
import { Image } from "expo-image";
import { Button, Copy, Sheet, Title, colors, styles } from "../../components/ui";
import { counselors, type CounselorId } from "../../config/counselors";
import ArtworkImage from "./ArtworkImage";
import { API_URL, api, authHeaders, type Artwork, type CounselingMessage, type CounselingRoom, type CounselingStatus } from "../../services/api";

type Props = { artworks: Artwork[]; imageScope: string; onBack: () => void };

export default function Counseling({ artworks, imageScope, onBack }: Props) {
  const [status, setStatus] = useState<CounselingStatus | null>(null);
  const [room, setRoom] = useState<CounselingRoom | null>(null);
  const [messages, setMessages] = useState<CounselingMessage[]>([]);
  const [selectedCounselor, setSelectedCounselor] = useState<CounselorId | null>(null);
  const [selectedArtwork, setSelectedArtwork] = useState<Artwork | null>(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refreshStatus = useCallback(async () => {
    const next = await api<CounselingStatus>("/counseling/status");
    setStatus(next);
    setRoom(next.room);
  }, []);

  const refreshMessages = useCallback(async (roomId: string) => {
    setMessages(await api<CounselingMessage[]>(`/counseling/rooms/${roomId}/messages`));
  }, []);

  useEffect(() => {
    void refreshStatus().catch((e) => setError(e instanceof Error ? e.message : "상담 상태를 불러오지 못했습니다."));
    const timer = setInterval(() => {
      void refreshStatus().catch(() => {});
    }, 3000);
    return () => clearInterval(timer);
  }, [refreshStatus]);

  useEffect(() => {
    if (!room || room.status !== "active") return;
    void refreshMessages(room.id).catch((e) => setError(e instanceof Error ? e.message : "대화 내용을 불러오지 못했습니다."));
    const timer = setInterval(() => void refreshMessages(room.id).catch(() => {}), 2500);
    return () => clearInterval(timer);
  }, [room?.id, room?.status, refreshMessages]);

  async function requestCounseling() {
    if (!selectedCounselor || !selectedArtwork || busy) return;
    setBusy(true); setError("");
    try {
      const next = await api<CounselingRoom>("/counseling/room", "POST", {
        counselor_id: selectedCounselor,
        profile_diary_id: selectedArtwork.id,
      });
      setRoom(next); setPickerOpen(false); setSelectedArtwork(null);
      await refreshStatus();
    } catch (e) {
      setError(e instanceof Error ? e.message : "상담을 신청하지 못했습니다.");
    } finally { setBusy(false); }
  }

  async function accept(roomId: string) {
    setBusy(true); setError("");
    try {
      const next = await api<CounselingRoom>(`/counseling/rooms/${roomId}/accept`, "POST");
      setRoom(next); await refreshStatus();
    } catch (e) { setError(e instanceof Error ? e.message : "상담 연결에 실패했습니다."); }
    finally { setBusy(false); }
  }

  async function endRoom() {
    if (!room || busy) return;
    setBusy(true);
    try {
      await api(`/counseling/rooms/${room.id}/end`, "POST");
      setRoom(null); setMessages([]); await refreshStatus();
    } catch (e) { setError(e instanceof Error ? e.message : "상담을 종료하지 못했습니다."); }
    finally { setBusy(false); }
  }

  async function sendMessage() {
    const text = draft.trim();
    if (!room || !text || busy) return;
    setBusy(true); setError("");
    try {
      await api(`/counseling/rooms/${room.id}/messages`, "POST", { text });
      setDraft(""); await refreshMessages(room.id);
    } catch (e) { setError(e instanceof Error ? e.message : "메시지를 보내지 못했습니다."); }
    finally { setBusy(false); }
  }

  if (status?.mode === "professional") {
    const profile = room?.peer?.artwork;
    return (
      <View style={{ flex: 1, minHeight: 460 }}>
        {room?.status === "active" ? (
          <View style={{ flex: 1, gap: 12 }}>
            <View style={[styles.row, { padding: 14 }]}>
              {profile && <Image source={{ uri: `${API_URL}/counseling/rooms/${room.id}/profile-image`, headers: authHeaders() }} style={{ width: 52, height: 52, borderRadius: 26 }} />}
              <View style={{ flex: 1 }}><Title>{room.peer?.nickname ?? "상담 사용자"}</Title>{profile && <Copy muted>프로필 작품 · {profile.title}</Copy>}</View>
              <Button label="상담 종료" secondary disabled={busy} onPress={() => void endRoom()} />
            </View>
            <MessageList messages={messages} />
            <Composer draft={draft} setDraft={setDraft} send={sendMessage} busy={busy} />
          </View>
        ) : (
          <ScrollView contentContainerStyle={styles.content}>
            <View style={[styles.row, { justifyContent: "space-between" }]}><Button label="뒤로" secondary icon="chevron-back" onPress={onBack} /><Title>상담 대기</Title></View>
            {error ? <Copy>{error}</Copy> : null}
            {!status.waiting_rooms.length && <Copy muted>새 상담 신청을 기다리고 있습니다.</Copy>}
            {status.waiting_rooms.map((waiting) => (
              <View key={waiting.id} style={styles.card}>
                <Image source={{ uri: `${API_URL}/counseling/rooms/${waiting.id}/profile-image`, headers: authHeaders() }} style={{ width: "100%", aspectRatio: 1, borderRadius: 16, backgroundColor: "#eee" }} contentFit="cover" />
                <Title>{waiting.peer?.nickname ?? "상담 사용자"}</Title>
                <Copy muted>프로필 작품 · {waiting.peer?.artwork?.title ?? "갤러리 작품"}</Copy>
                <Button label="1:1 상담 수락" disabled={busy} onPress={() => void accept(waiting.id)} />
              </View>
            ))}
          </ScrollView>
        )}
      </View>
    );
  }

  if (room) {
    if (room.status === "waiting") {
      const counselor = counselors[room.counselor_id];
      return <View style={[styles.content, { flex: 1, justifyContent: "center", alignItems: "center" }]}>
        <Image source={counselor.image} style={{ width: 128, height: 128, borderRadius: 64 }} contentFit="cover" />
        <Title>{counselor.name}</Title><Copy muted>상담사 연결을 기다리고 있습니다.</Copy>
        <ActivityIndicator color={colors.green} />
        {error ? <Copy>{error}</Copy> : null}
        <Button label="신청 취소" secondary disabled={busy} onPress={() => void endRoom()} />
      </View>;
    }
    const counselor = counselors[room.counselor_id];
    return <View style={{ flex: 1, minHeight: 460, gap: 12 }}>
      <View style={[styles.row, { padding: 14 }]}><Image source={counselor.image} style={{ width: 48, height: 48, borderRadius: 24 }} contentFit="cover" /><View style={{ flex: 1 }}><Title>{room.peer?.nickname ?? counselor.name}</Title><Copy muted>전문 상담사와 1:1 상담</Copy></View><Button label="상담 종료" secondary disabled={busy} onPress={() => void endRoom()} /></View>
      <MessageList messages={messages} />
      {error ? <Copy>{error}</Copy> : null}
      <Composer draft={draft} setDraft={setDraft} send={sendMessage} busy={busy} />
    </View>;
  }

  return <>
    <ScrollView contentContainerStyle={styles.content}>
      <Button label="공간으로 돌아가기" secondary icon="chevron-back" onPress={onBack} />
      {error ? <Copy>{error}</Copy> : null}
      <View style={{ width: "100%", flexDirection: "row", alignItems: "flex-start", justifyContent: "center", gap: 10 }}>
        {(Object.keys(counselors) as CounselorId[]).map((id) => {
          const counselor = counselors[id];
          return <Pressable key={id} accessibilityRole="button" onPress={() => { setSelectedCounselor(id); setPickerOpen(true); }} style={{ flex: 1, alignItems: "center", gap: 8 }}>
            <Image source={counselor.image} contentFit="cover" style={{ width: "100%", aspectRatio: 0.9, borderRadius: 24, borderWidth: 3, borderColor: "#242424" }} />
            <Text style={{ textAlign: "center", color: "#242424", fontSize: 14, fontWeight: "700" }}>{counselor.name}</Text>
          </Pressable>;
        })}
      </View>
    </ScrollView>
    {pickerOpen && selectedCounselor && <Sheet title="프로필로 사용할 작품 선택" onClose={() => { setPickerOpen(false); setSelectedArtwork(null); }} footer={<Button label={busy ? "신청 중..." : "이 작품으로 상담 신청"} disabled={!selectedArtwork || busy} onPress={() => void requestCounseling()} />}>
      {!artworks.length && <Copy muted>갤러리에 작품이 없습니다.</Copy>}
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 12 }}>
        {artworks.map((art) => <Pressable key={art.id} accessibilityRole="button" onPress={() => setSelectedArtwork(art)} style={{ width: "47%", gap: 6, padding: 6, borderRadius: 14, borderWidth: selectedArtwork?.id === art.id ? 3 : 1, borderColor: selectedArtwork?.id === art.id ? colors.green : colors.line }}>
          <ArtworkImage id={art.id} scope={imageScope} style={{ width: "100%", aspectRatio: 0.78, borderRadius: 9 }} />
          <Text numberOfLines={1} style={{ color: colors.text, fontWeight: "600" }}>{art.title}</Text>
        </Pressable>)}
      </View>
    </Sheet>}
  </>;
}

function MessageList({ messages }: { messages: CounselingMessage[] }) {
  return <ScrollView style={{ flex: 1 }} contentContainerStyle={[styles.content, { flexGrow: 1, justifyContent: "flex-end" }]}>
    {messages.map((message) => <View key={message.id} style={{ alignItems: message.mine ? "flex-end" : "flex-start" }}>
      <Copy muted>{message.author_name}</Copy>
      <View style={[styles.card, { maxWidth: "88%", backgroundColor: message.mine ? "#E7EEDB" : "#FFFCF7" }]}><Copy>{message.text}</Copy></View>
    </View>)}
  </ScrollView>;
}

function Composer({ draft, setDraft, send, busy }: { draft: string; setDraft: (value: string) => void; send: () => void; busy: boolean }) {
  return <View style={[styles.row, { padding: 12, backgroundColor: "#FFFCF7" }]}>
    <TextInput value={draft} onChangeText={setDraft} placeholder="메시지를 입력하세요" multiline maxLength={3000} style={{ flex: 1, minHeight: 48, maxHeight: 110, padding: 12, backgroundColor: "#F2EEE5", borderRadius: 16, color: colors.text }} />
    <Button label="보내기" disabled={busy || !draft.trim()} onPress={send} />
  </View>;
}
