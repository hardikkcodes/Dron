import { useCallback, useEffect, useMemo, useState } from "react";
import { Chess } from "chess.js";
import type { Config } from "chessground/config";
import { getOpeningStudy, type OpeningStudy as Study } from "../api";
import Board, { type Key } from "../Board";
import { uciSquares } from "../chess-utils";
import Loader, { ErrorState } from "../components/Loader";
import { playMoveSound } from "../sound";
import LineTrainer from "./LineTrainer";

interface Props {
  unitId: string;
  onOpenUnit: (id: string) => void;
  onLesson: (lessonId: string) => void;
  onPlayFrom: (moves: string[], color: "white" | "black") => void;
}

const START = new Chess().fen();

/** Study an opening the way a coach teaches it: overview, ideas, mistakes — then every line, move by move. */
export default function OpeningStudy({ unitId, onOpenUnit, onLesson, onPlayFrom }: Props) {
  const [s, setS] = useState<Study | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [li, setLi] = useState(0);
  const [ply, setPly] = useState(0);
  const [practise, setPractise] = useState(false);

  useEffect(() => {
    getOpeningStudy(unitId).then(setS).catch((e) => setError(String(e.message ?? e)));
  }, [unitId]);

  const line = s?.lines[li];
  const total = line?.moves.length ?? 0;
  const go = useCallback((p: number) => {
    if (!line) return;
    const n = Math.max(0, Math.min(total, p));
    if (n === ply + 1) playMoveSound(line.moves[n - 1].san);
    setPly(n);
  }, [line, total, ply]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (practise) return;
      if (e.key === "ArrowRight") go(ply + 1);
      if (e.key === "ArrowLeft") go(ply - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [go, ply, practise]);

  const config: Config = useMemo(() => {
    const m = line && ply > 0 ? line.moves[ply - 1] : null;
    return {
      fen: m ? m.fen : START, orientation: s?.color ?? "white", viewOnly: true, coordinates: true,
      lastMove: m ? (uciSquares(m.uci) as [Key, Key]) : undefined, drawable: { enabled: false, visible: true },
    };
  }, [line, ply, s?.color]);

  if (error) return <ErrorState message={error} />;
  if (!s || !line) return <Loader text="Opening the book…" />;

  if (practise) {
    return (
      <div className="page">
        <div className="crumbs"><button className="link" onClick={() => setPractise(false)}>« Back to studying {s.title}</button></div>
        <LineTrainer unitId={unitId} onlyLine={line.name} onDone={() => setPractise(false)} />
      </div>
    );
  }

  const cur = ply > 0 ? line.moves[ply - 1] : null;
  const yourMove = cur && cur.side === s.color;
  const pairs: { n: number; w?: number; b?: number }[] = [];
  line.moves.forEach((_m, i) => {
    if (i % 2 === 0) pairs.push({ n: i / 2 + 1, w: i + 1 });
    else pairs[pairs.length - 1].b = i + 1;
  });

  return (
    <div className="page">
      <section className="card blog-entry">
        <div className="muted small">Level {s.level + 1} · you play {s.color}{s.weapon ? " · second weapon" : ""}</div>
        <h1 className="blog-title">{s.title}</h1>
        {s.overview && <p className="blog-body" style={{ marginTop: 8 }}>{s.overview}</p>}
        {s.weapon && s.clash && <p className="small muted">Second weapon: it plays {s.clash}, so it's studied on its own and not added to your main repertoire.</p>}
        <div className="grid cols-2" style={{ marginTop: 10 }}>
          <div>
            <h3>Key ideas</h3>
            <ul className="guide-list">{s.ideas.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
          <div>
            <h3>Beginner mistakes to avoid</h3>
            <ul className="guide-list">{s.mistakes.map((x) => <li key={x}>{x}</li>)}</ul>
          </div>
        </div>
        <div className="row wrap" style={{ gap: 8 }}>
          {s.lessons.map((l) => <button key={l.id} className="small-btn" onClick={() => onLesson(l.id)}>Lesson: {l.title}</button>)}
          <button className="small-btn" onClick={() => onOpenUnit(s.unit_id)}>Course unit »</button>
        </div>
      </section>

      <div className="subtabs">
        {s.lines.map((l, i) => (
          <button key={l.name} className={i === li ? "on" : ""} onClick={() => { setLi(i); setPly(0); }}>{l.name}</button>
        ))}
      </div>

      <div className="layout">
        <div className="board-col">
          <Board config={config} />
          <div className="controls center">
            <button onClick={() => go(0)} title="Start">⏮</button>
            <button onClick={() => go(ply - 1)} title="Previous (←)">◀</button>
            <span className="muted ply num">{ply}/{total}</span>
            <button className="primary" onClick={() => go(ply + 1)} title="Next (→)">Next ▶</button>
            <button onClick={() => go(total)} title="End">⏭</button>
          </div>
        </div>
        <div className="panel">
          <h2 style={{ marginTop: 0, border: "none" }}>{line.name}</h2>
          {ply === 0 ? (
            <div className="study-note">
              <div className="study-label">What this line is about</div>
              <p>{line.idea}</p>
              <p className="muted small">Press <b>Next ▶</b> (or the → key) to play through the line. Every move is explained.</p>
            </div>
          ) : (
            <div className={`study-note ${yourMove ? "mine" : ""}`}>
              <div className="study-label">
                {Math.ceil(ply / 2)}{cur!.side === "white" ? "." : "..."} {cur!.san}
                <span className="muted small"> — {yourMove ? "your move" : "opponent's move"}</span>
              </div>
              <p>{cur!.note ?? "A developing move."}</p>
            </div>
          )}
          {ply === total && (
            <div className="study-note plan">
              <div className="study-label">Your plan from here</div>
              <p>{line.plan}</p>
            </div>
          )}
          <div className="movetext study-moves">
            {pairs.map((p) => (
              <span key={p.n} className="study-pair">
                <span className="mnum">{p.n}.</span>
                {p.w && <button className={`mv ${ply === p.w ? "active" : ""}`} onClick={() => go(p.w!)}>{line.moves[p.w - 1].san}</button>}
                {p.b && <button className={`mv ${ply === p.b ? "active" : ""}`} onClick={() => go(p.b!)}>{line.moves[p.b - 1].san}</button>}
              </span>
            ))}
          </div>
          <div className="controls">
            <button className="primary" onClick={() => setPractise(true)}>Practise this line »</button>
            <button onClick={() => onPlayFrom(line.moves.slice(0, Math.max(ply, 2)).map((m) => m.uci), s.color)}>
              Play from here vs Dron
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
