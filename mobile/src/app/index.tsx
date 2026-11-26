import OnlineApp from "../features/online/OnlineApp";

export default function Index() {
  // AI_MODE is selected by the backend. Both modes share this app shell so a
  // mock run rehearses the same UI as an OpenAI-backed run.
  return <OnlineApp />;
}
