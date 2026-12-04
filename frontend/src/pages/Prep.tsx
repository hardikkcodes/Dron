import { useState } from "react";
import { opponentPrep, type PrepReport } from "../api";
import Loader from "../components/Loader";

/** Opponent preparation: read their recent public games and see what to expect — nothing is saved. */
export default function Prep({ onOpenUnit }: { onOpenUnit: (id: string) => void }) {
  const [source, setSource] = useState<"lichess" | "chesscom">("lichess");
  const [name, setName] = useState("");
  const [r, setR] = useState<PrepReport | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const go = (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setR(null);
    opponentPrep(source, name.trim()).then(setR).catch((x) => setError(String(x.message ?? x))).finally(() => setBusy(false));
  };

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Opponent preparation</h1>
          <p>Enter your next opponent's username. Dron reads their last 60 public games — nothing is saved — and tells you what to expect.</p>
        </div>
      </div>
      <section className="card titled">
        <div className="box-title"><span>Who are you playing?</span></div>
        <form className="row wrap" style={{ margin: "0 12px" }} onSubmit={go}>
          <div className="seg small-seg">
            <button type="button" className={source === "lichess" ? "on" : ""} onClick={() => setSource("lichess")}>Lichess</button>
            <button type="button" className={source === "chesscom" ? "on" : ""} onClick={() => setSource("chesscom")}>Chess.com</button>
          </div>
          <input placeholder="username" value={name} onChange={(e) => setName(e.target.value)} pattern="[A-Za-z0-9_-]{2,50}" required />
          <button className="primary" disabled={busy || name.trim().length < 2}>Prepare »</button>
        </form>
        {error && <div className="error" style={{ margin: "8px 12px 0" }}>{error}</div>}
      </section>

      {busy && <Loader text="Reading their games…" />}

      {r && (
        <>
          <section className="card titled">
            <div className="box-title"><span>{r.username} ({r.source === "lichess" ? "Lichess" : "Chess.com"})</span>
              <span className="box-title-side">{r.games} games · about {r.avg_moves ?? "?"} moves each</span></div>
            <div className="grid cols-2" style={{ margin: "0 12px" }}>
              <div>
                <h3>As White ({r.as_white.games} games, scores {r.as_white.score ?? "—"}%)</h3>
                <ul className="link-list small">{r.as_white.first_moves.map((m) => <li key={m.move}>1.{m.move} — {m.pct}%</li>)}</ul>
                <div className="tiny muted">{r.as_white.openings.map((o) => `${o.name} (${o.games})`).join(" · ")}</div>
              </div>
              <div>
                <h3>As Black ({r.as_black.games} games, scores {r.as_black.score ?? "—"}%)</h3>
                <ul className="link-list small">{r.as_black.vs_e4.map((m) => <li key={m.move}>1.e4 {m.move} — {m.pct}%</li>)}</ul>
                <div className="tiny muted">{r.as_black.openings.map((o) => `${o.name} (${o.games})`).join(" · ")}</div>
              </div>
            </div>
          </section>
          <section className="card titled">
            <div className="box-title"><span>Your preparation</span></div>
            {r.recommend.length ? (
              <ul className="link-list">
                {r.recommend.map((x) => (
                  <li key={x.unit_id}><button className="link" onClick={() => onOpenUnit(x.unit_id)}>{x.unit}</button> — {x.why}</li>
                ))}
              </ul>
            ) : (
              <p className="small" style={{ margin: "0 12px" }}>No clear pattern in their openings — review your main repertoire and play a tournament at the event's time control.</p>
            )}
          </section>
        </>
      )}
    </div>
  );
}
