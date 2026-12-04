import { useEffect, useState } from "react";
import { getReadiness, type Readiness } from "../api";
import Icon from "./Icon";

/**
 * Shown until every imported game is analyzed — Dron builds your syllabus from the complete picture,
 * not from a partial one. Polls for progress and calls onReady when done.
 */
export default function Preparing({ initial, onReady, onTool }: {
  initial: Readiness;
  onReady: () => void;
  onTool: (t: "puzzles" | "play" | "lessons") => void;
}) {
  const [r, setR] = useState<Readiness>(initial);
  const [startDone] = useState(initial.done);
  const [startAt] = useState(Date.now());

  useEffect(() => {
    const t = window.setInterval(() => {
      getReadiness().then((x) => {
        setR(x);
        if (x.ready) {
          window.clearInterval(t);
          onReady();
        }
      }).catch(() => {});
    }, 5000);
    return () => window.clearInterval(t);
  }, [onReady]);

  const pct = r.total ? Math.round(((r.done + r.errors) / r.total) * 100) : 0;
  // A live ETA from the pace actually observed on this machine (falls back to the server estimate).
  const elapsedMin = (Date.now() - startAt) / 60000;
  const rate = elapsedMin > 0.5 ? (r.done - startDone) / elapsedMin : 0;
  const eta = rate > 0 ? Math.ceil(r.pending / rate) : r.eta_minutes;

  return (
    <div className="today">
      <section className="card preparing">
        <div className="prep-spinner" aria-hidden="true"><span>द</span></div>
        <h1>Dron is studying your games</h1>
        <p className="muted">
          Your syllabus is built from <b>every</b> game you've played, so I'm analyzing each one with Stockfish first.
          This page updates by itself — you can leave it open or come back later.
        </p>

        {Object.entries(r.platforms).length > 0 && (
          <div className="prep-platforms">
            {Object.entries(r.platforms).map(([k, p]) => (
              <div key={k} className="prep-platform">
                <span className={`platform ${k}`}>{k === "lichess" ? "Lichess" : "Chess.com"}</span>
                <span className="num">{p.imported.toLocaleString()} games</span>
                <span className={`pill ${p.status === "done" ? "green" : p.status === "error" ? "red" : "gold"}`}>
                  {p.status === "done" ? "imported" : p.status === "error" ? "stopped" : "importing…"}
                </span>
              </div>
            ))}
          </div>
        )}

        <div className="prep-progress">
          <div className="spread">
            <b>{r.importing ? "Importing games…" : "Analyzing games"}</b>
            <span className="num muted">{(r.done + r.errors).toLocaleString()} / {r.total.toLocaleString()}</span>
          </div>
          <div className="bar big-bar"><div style={{ width: `${Math.max(2, pct)}%` }} /></div>
          <div className="spread small muted">
            <span>{pct}% done</span>
            <span>{r.pending > 0 ? `about ${eta} min left` : "finishing up…"}</span>
          </div>
        </div>
      </section>

      <section>
        <h2 style={{ margin: "4px 0 10px" }}>While you wait</h2>
        <div className="grid cols-3">
          <button className="module" onClick={() => onTool("puzzles")}>
            <span className="task-icon green"><Icon name="puzzle" /></span>
            <span className="grow"><span className="task-title">Puzzles</span><span className="task-detail">Warm up your tactics</span></span>
          </button>
          <button className="module" onClick={() => onTool("lessons")}>
            <span className="task-icon blue"><Icon name="bulb" /></span>
            <span className="grow"><span className="task-title">Lessons</span><span className="task-detail">Traps & middlegame ideas</span></span>
          </button>
          <button className="module" onClick={() => onTool("play")}>
            <span className="task-icon gold"><Icon name="robot" /></span>
            <span className="grow"><span className="task-title">Play Dron</span><span className="task-detail">A game vs the bot</span></span>
          </button>
        </div>
      </section>
    </div>
  );
}
