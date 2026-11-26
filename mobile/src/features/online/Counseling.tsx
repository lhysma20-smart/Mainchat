import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Alert, ScrollView, Text, TextInput, View } from "react-native";
import { Image as ExpoImage } from "expo-image";
import { Button, Copy, Title, styles } from "../../components/ui";
import { API_URL, api, authHeaders, type Artwork, type CounselingMessage, type CounselingRoom } from "../../services/api";

type Role = "counselor" | "guest" | "random";

export default function Counseling({ artworks, onBack }: { artworks: Artwork[]; onBack: () => void }) {
  const [room, setRoom] = useState<CounselingRoom | null>(null);
  const [role, setRole] = useState<Role>("counselor");
  const [profileId, setProfileId] = useState("");
  const [messages, setMessages] = useState<CounselingMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refreshRoom = useCallback(async () => {
    const next = await api<CounselingRoom | null>("/counseling/room");
    setRoom(next);
    return next;
  }, []);
  const refreshMessages = useCallback(async (id: string) => {
    setMessages(await api<CounselingMessage[]>(`/counseling/rooms/${id}/messages`));
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => {
      void refreshRoom().catch((e) => setError(e instanceof Error ? e.message : "상담방을 불러오지 못했어요."));
    }, 0);
    return () => clearTimeout(timer);
  }, [refreshRoom]);
  const roomId = room?.id;
  useEffect(() => {
    if (!roomId) return;
    let alive = true;
    const poll = async () => {
      try {
        const next = await refreshRoom();
        if (alive && next) await refreshMessages(next.id);
      } catch (e) { if (alive) setError(e instanceof Error ? e.message : "상담 상태를 확인하지 못했어요."); }
    };
    void poll();
    const timer = setInterval(() => void poll(), 2000);
    return () => { alive = false; clearInterval(timer); };
  }, [roomId, refreshMessages, refreshRoom]);

  async function start() {
    if (!profileId) { setError("상대에게 보여 줄 내 작품을 하나 선택해 주세요."); return; }
    setBusy(true); setError("");
    try { setRoom(await api<CounselingRoom>("/counseling/room", "POST", { role, profile_diary_id: profileId })); }
    catch (e) { setError(e instanceof Error ? e.message : "상담을 시작하지 못했어요."); }
    finally { setBusy(false); }
  }
  async function send() {
    if (!room || !draft.trim() || busy) return;
    setBusy(true); setError("");
    try { await api(`/counseling/rooms/${room.id}/messages`, "POST", { text: draft.trim() }); setDraft(""); await refreshMessages(room.id); }
    catch (e) { setError(e instanceof Error ? e.message : "메시지를 보내지 못했어요."); }
    finally { setBusy(false); }
  }
  function end() {
    if (!room) return;
    Alert.alert("상담을 끝낼까요?", "상대도 더 이상 이 상담방에서 메시지를 보낼 수 없습니다.", [
      { text: "계속 상담", style: "cancel" },
      { text: "상담 끝", style: "destructive", onPress: () => void (async () => {
        setBusy(true);
        try { await api(`/counseling/rooms/${room.id}/end`, "POST"); setRoom(null); setMessages([]); }
        catch (e) { setError(e instanceof Error ? e.message : "상담을 끝내지 못했어요."); }
        finally { setBusy(false); }
      })() },
    ]);
  }
  async function cancelWaiting() {
    if (!room || busy) return;
    setBusy(true); setError("");
    try {
      await api(`/counseling/rooms/${room.id}/end`, "POST");
      setRoom(null); setMessages([]); onBack();
    } catch (e) {
      setError(e instanceof Error ? e.message : "상담 대기를 취소하지 못했어요.");
    } finally { setBusy(false); }
  }

  if (!room) return <ScrollView contentContainerStyle={styles.content}>
    <Title>1:1 상담</Title>
    <Copy muted>AI는 상담방에 참여하지 않습니다. 두 사람이 텍스트로만 대화하며, 서로 선택한 작품으로 대화의 분위기를 가늠할 수 있어요.</Copy>
    {error ? <Copy>{error}</Copy> : null}
    <Copy>역할을 선택해 주세요</Copy>
    <View style={[styles.row, { flexWrap: "wrap" }]}>
      {(["counselor", "guest", "random"] as Role[]).map((value) => <View key={value} style={{ flex: 1, minWidth: 92 }}><Button
        label={{ counselor: "상담사", guest: "손님", random: "랜덤" }[value]}
        secondary={role !== value} onPress={() => setRole(value)} disabled={busy} /></View>)}
    </View>
    <Copy>내 프로필 작품 선택</Copy>
    {!artworks.length ? <Copy muted>완성한 작품이 있어야 1:1 상담을 시작할 수 있어요.</Copy> : artworks.map((art) => <View key={art.id} style={[styles.card, profileId === art.id && { borderColor: "#526E46", borderWidth: 2 }]}>
      <Button label={profileId === art.id ? "선택됨" : `${art.title} 선택`} secondary={profileId !== art.id} onPress={() => setProfileId(art.id)} disabled={busy} />
      <Copy>{art.title}</Copy><Text numberOfLines={2} style={{ color: "#6F6559" }}>{art.poem}</Text>
    </View>)}
    <Button label={busy ? "상담방 준비 중…" : "시작"} disabled={busy || !profileId} onPress={() => void start()} />
  </ScrollView>;

  const peerArt = room.peer?.artwork;
  return <View style={{ flex: 1 }}>
    <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
      <Title>1:1 상담 · {room.role === "counselor" ? "상담사" : "손님"}</Title>
      {room.status === "waiting" ? <View style={styles.card}><ActivityIndicator /><Copy>상대 참여자를 기다리고 있어요. 이 화면을 열어 둔 채 잠시 기다려 주세요.</Copy><Button label="상담 취소하고 공간으로 돌아가기" secondary disabled={busy} onPress={() => void cancelWaiting()} /><Button label="상담 끝" secondary disabled={busy} onPress={end} /></View> : <>
        <Copy muted>사람 대 사람 채팅입니다. AI 응답이나 자동 감정 분석은 제공하지 않습니다.</Copy>
        {room.peer && <View style={styles.card}>
          <Copy>{room.peer.nickname}님의 작품 프로필</Copy>
          {peerArt && <>
            <ExpoImage source={{ uri: `${API_URL}/counseling/rooms/${room.id}/peer-profile/image`, headers: authHeaders() }} contentFit="contain" style={{ width: "100%", aspectRatio: 2 / 3, backgroundColor: "#EEE9DE" }} />
            <Title>{peerArt.title}</Title><Text selectable style={{ color: "#51483F", lineHeight: 24 }}>{peerArt.poem}</Text>
            <Copy muted>작품에서 느껴지는 분위기를 조심스럽게 대화의 실마리로 삼아 보세요. 감정을 단정하거나 진단하지 마세요.</Copy>
          </>}
        </View>}
        {messages.map((message) => <View key={message.id} style={[styles.card, { alignSelf: message.mine ? "flex-end" : "flex-start", maxWidth: "90%", backgroundColor: message.mine ? "#E7EEDB" : "#FFFCF7" }]}>
          {!message.mine && <Copy muted>{message.author_name}</Copy>}<Copy>{message.text}</Copy>
        </View>)}
        <Button label="상담 끝" secondary disabled={busy} onPress={end} />
      </>}
    </ScrollView>
    {room.status === "active" && <View style={{ padding: 12, gap: 8, backgroundColor: "#FFFCF7" }}>
      {error ? <Copy>{error}</Copy> : null}
      <View style={styles.row}><TextInput value={draft} onChangeText={setDraft} placeholder="상대에게 보낼 메시지" multiline maxLength={3000} editable={!busy} style={{ flex: 1, minHeight: 46, padding: 12, backgroundColor: "#F2EEE5", borderRadius: 16 }} />
        <Button label="보내기" disabled={busy || !draft.trim()} onPress={() => void send()} /></View>
    </View>}
  </View>;
}
