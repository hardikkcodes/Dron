/** A message from the coach. `ai` marks text written by the local AI model (vs the built-in explainer). */
export default function CoachSays({ text, ai, title }: { text?: string | null; ai?: boolean; title?: string }) {
  return (
    <div className="coach-says">
      <div className="coach-avatar">द</div>
      <div className="grow">
        <div className="coach-name">
          {title ?? "Dron"}
          {ai && <span className="pill blue" style={{ marginLeft: 8 }}>AI</span>}
        </div>
        {text ? <div className="coach-text">{text}</div> : <div className="coach-text muted">Thinking…</div>}
      </div>
    </div>
  );
}
