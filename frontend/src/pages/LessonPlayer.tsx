import Loader from "../components/Loader";
import { useEffect, useMemo, useState } from "react";
import { Chess } from "chess.js";
import type { Config } from "chessground/config";
import Board, { type Key } from "../Board";
import { answerJudgment, completeLesson, getJudgment, getLesson, type JudgmentQuiz, type Lesson, type LessonStep } from "../api";
import CoachSays from "../components/CoachSays";
import Icon from "../components/Icon";
import { legalDests, turnColor, uciArrow, uciSquares } from "../chess-utils";
import { playMoveSound, sounds } from "../sound";
import Puzzles from "./Puzzles";

/** Render **bold** and line breaks from lesson text. */
export function RichText({ text }: { text: string }) {
  return (
    <div className="rich">
      {text.split("\n").map((line, i) => (
        <p key={i}>
          {line.split("**").map((part, j) => (j % 2 ? <b key={j}>{part}</b> : <span key={j}>{part}</span>))}
        </p>
      ))}
    </div>
  );
}

const START = new Chess().fen();

interface Props {
  lessonId: string;
  onDone: (score: number) => void;
  onExit?: () => void;
}

/** Plays one lesson: slides, walkthroughs, "play it yourself", trade quizzes and puzzle sets. */
export default function LessonPlayer({ lessonId, onDone, onExit }: Props) {
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [idx, setIdx] = useState(0);
  const [scores, setScores] = useState<number[]>([]);

  useEffect(() => {
    getLesson(lessonId).then(setLesson).catch(() => {});
    setIdx(0);
    setScores([]);
  }, [lessonId]);

  if (!lesson) return <Loader text="Opening the lesson…" />;
  const step = lesson.steps[idx];
  const last = idx === lesson.steps.length - 1;

  const next = (score?: number) => {
    const all = score === undefined ? scores : [...scores, score];
    setScores(all);
    if (last) {
      const s = all.length ? all.reduce((a, b) => a + b, 0) / all.length : 1;
      sounds.end();
      completeLesson(lesson.id, s).finally(() => onDone(s));
    } else {
      setIdx((i) => i + 1);
      window.scrollTo({ top: 0 });
    }
  };

  return (
    <div className="page">
      <div className="lesson-head">
        {onExit && <button className="ghost small" onClick={onExit}><Icon name="back" size={16} /> Back</button>}
        <div className="grow">
          <div className="task-title">{lesson.title}</div>
          <div className="lesson-dots">
            {lesson.steps.map((_, i) => <span key={i} className={i < idx ? "done" : i === idx ? "now" : ""} />)}
          </div>
        </div>
      </div>
      {step.type === "text" && <TextStep key={idx} step={step} onNext={() => next()} last={last} />}
      {step.type === "walk" && <WalkStep key={idx} step={step} onNext={() => next()} />}
      {step.type === "play" && <PlayStep key={idx} step={step} onNext={(s) => next(s)} />}
      {step.type === "judgment" && <JudgmentStep key={idx} step={step} onNext={(s) => next(s)} />}
      {step.type === "puzzles" && (
        <div>
          <p className="muted" style={{ marginTop: 0 }}>Now practice it: {step.count} puzzles.</p>
          <Puzzles key={idx} theme={step.theme ?? null} onThemeChange={() => {}}
            session={{ count: step.count ?? 5, onDone: (r) => next(r.total ? r.solved / r.total : 1) }} />
        </div>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ steps

function TextStep({ step, onNext, last }: { step: LessonStep; onNext: () => void; last: boolean }) {
  const fen = step.fen ?? step.line?.final_fen ?? null;
  const config: Config = useMemo(() => ({
    fen: fen ?? START, orientation: step.orientation ?? "white", viewOnly: true,
    lastMove: step.line?.uci.length ? uciSquares(step.line.uci[step.line.uci.length - 1]) : undefined,
  }), [fen, step]);
  const shapes = useMemo(() => (step.arrows ?? []).flatMap((a) => uciArrow(a, "green")), [step]);
  return (
    <div className={fen ? "layout" : ""}>
      {fen && <div className="board-wrap"><Board config={config} shapes={shapes} /></div>}
      <aside className={`panel ${fen ? "" : "text-only"}`}>
        <RichText text={step.text ?? ""} />
        <div className="controls">
          <button className="primary big-btn" onClick={onNext}>{last ? "Finish lesson" : "Continue"} <Icon name="arrow" size={18} /></button>
        </div>
      </aside>
    </div>
  );
}

function WalkStep({ step, onNext }: { step: LessonStep; onNext: () => void }) {
  const line = step.line!;
  const [ply, setPly] = useState(0);
  const go = (p: number) => {
    const np = Math.max(0, Math.min(line.uci.length, p));
    if (np > ply) playMoveSound(line.san[np - 1]);
    setPly(np);
  };
  const config: Config = useMemo(() => ({
    fen: line.fens[ply], orientation: step.orientation ?? "white", viewOnly: true,
    lastMove: ply ? uciSquares(line.uci[ply - 1]) : undefined,
  }), [ply, line, step]);
  const comment = step.comments?.[String(ply)];
  const end = ply === line.uci.length;
  const moveText = line.san.slice(0, ply).map((s, i) => (i % 2 === 0 ? `${i / 2 + 1}.${s}` : s)).join(" ");
  return (
    <div className="layout">
      <div className="board-col">
        <div className="board-wrap"><Board config={config} /></div>
        <div className="controls center">
          <button onClick={() => go(0)}>⏮</button>
          <button onClick={() => go(ply - 1)}>◀</button>
          <button className="primary" onClick={() => go(ply + 1)} disabled={end}>Next move ▶</button>
        </div>
      </div>
      <aside className="panel">
        <div className="muted small">Move {Math.ceil(ply / 2)} · {ply}/{line.uci.length}</div>
        <div className="movetext">{moveText || "Starting position"}</div>
        {comment ? <CoachSays text={comment} /> : <p className="muted">Press “Next move” to step through the line.</p>}
        {end && (
          <div className="controls">
            <button className="primary big-btn" onClick={onNext}>Continue <Icon name="arrow" size={18} /></button>
          </div>
        )}
      </aside>
    </div>
  );
}

function PlayStep({ step, onNext }: { step: LessonStep; onNext: (score: number) => void }) {
  const line = step.line!;
  const side = step.side ?? "white";
  const mine = (ply: number) => (ply % 2 === 0) === (side === "white"); // ply 0 = White's first move
  const [ply, setPly] = useState(0);
  const [misses, setMisses] = useState(0);
  const [hint, setHint] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const [msg, setMsg] = useState<string | null>(null);
  const done = ply >= line.uci.length;

  // Opponent moves play automatically.
  useEffect(() => {
    if (done || mine(ply)) return;
    const t = window.setTimeout(() => {
      playMoveSound(line.san[ply]);
      setPly((p) => p + 1);
    }, 600);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ply, done]);

  const fen = line.fens[ply];
  const board = useMemo(() => new Chess(fen), [fen]);
  const onMove = (from: Key, to: Key) => {
    const expected = line.uci[ply];
    if (`${from}${to}` === expected.slice(0, 4)) {
      playMoveSound(line.san[ply]);
      setMsg(null);
      setHint(null);
      setPly((p) => p + 1);
      if (ply + 1 >= line.uci.length) sounds.correct();
    } else {
      sounds.wrong();
      const n = misses + 1;
      setMisses(n);
      setMsg("That's not the move in this line — try again.");
      if (n >= 2) setHint(expected);
      setVersion((v) => v + 1);
    }
  };
  const myTurn = !done && mine(ply);
  const config: Config = useMemo(() => ({
    fen, orientation: side, turnColor: turnColor(board),
    lastMove: ply ? uciSquares(line.uci[ply - 1]) : undefined, check: board.inCheck(),
    movable: { free: false, color: myTurn ? side : undefined, dests: myTurn ? legalDests(board) : new Map(), showDests: true,
               events: { after: onMove } },
    highlight: { lastMove: true, check: true },
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [fen, myTurn, version]);
  const shapes = hint ? uciArrow(hint, "yellow") : [];
  return (
    <div className="layout">
      <div className="board-wrap"><Board config={config} shapes={shapes} /></div>
      <aside className="panel">
        <h2 style={{ marginTop: 0 }}>Your turn to play it</h2>
        <p className="muted">{step.intro}</p>
        <div className="status">{done ? "Line complete! 🎉" : myTurn ? `Your move (${side})` : "Opponent…"}</div>
        {msg && <div className="feedback bad">{msg}{hint && " (hint shown)"}</div>}
        <div className="muted small" style={{ marginTop: 8 }}>{misses} miss{misses !== 1 ? "es" : ""}</div>
        {done && (
          <div className="controls">
            <button className="primary big-btn" onClick={() => onNext(Math.max(0, 1 - misses * 0.2))}>Continue <Icon name="arrow" size={18} /></button>
          </div>
        )}
      </aside>
    </div>
  );
}

function JudgmentStep({ step, onNext }: { step: LessonStep; onNext: (score: number) => void }) {
  const [quizzes, setQuizzes] = useState<JudgmentQuiz[] | null>(null);
  const [i, setI] = useState(0);
  const [result, setResult] = useState<Awaited<ReturnType<typeof answerJudgment>> | null>(null);
  const [correct, setCorrect] = useState(0);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getJudgment(step.kind ?? "queen", step.count ?? 4).then(setQuizzes).catch(() => setQuizzes([]));
  }, [step]);

  const q = quizzes?.[i];
  const config: Config = useMemo(() => ({
    fen: q?.fen ?? START, orientation: q?.orientation ?? "white", viewOnly: true,
  }), [q]);
  const shapes = useMemo(() => (q ? uciArrow(q.trade_uci, result ? (result.answer === "trade" ? "green" : "red") : "blue") : []), [q, result]);

  if (!quizzes) return <div className="muted">Finding positions from your games… (the engine checks each one)</div>;
  if (!quizzes.length) {
    return (
      <div className="card">
        <p>I couldn't find clear-cut positions of this kind in your analyzed games yet — once more games are analyzed, this
          section will fill up with your own decisions.</p>
        <button className="primary" onClick={() => onNext(1)}>Continue</button>
      </div>
    );
  }

  const choose = async (choice: "trade" | "keep") => {
    if (!q || busy) return;
    setBusy(true);
    try {
      const r = await answerJudgment(q.id, choice);
      setResult(r);
      if (r.correct) {
        setCorrect((c) => c + 1);
        sounds.correct();
      } else sounds.wrong();
    } finally {
      setBusy(false);
    }
  };
  const nextQ = () => {
    setResult(null);
    if (i + 1 >= quizzes.length) onNext(correct / quizzes.length);
    else setI(i + 1);
  };

  return (
    <div className="layout">
      <div className="board-wrap"><Board config={config} shapes={shapes} /></div>
      <aside className="panel">
        <div className="muted small">From your game · position {i + 1} of {quizzes.length} · {q!.phase}</div>
        <h2 style={{ marginTop: 6 }}>{step.intro}</h2>
        <p>
          You could play <b>{q!.trade_san}</b> (blue arrow) — a trade.{" "}
          {q!.material > 0 ? "You're ahead in material." : q!.material < 0 ? "You're behind in material." : "Material is equal."}
        </p>
        {!result ? (
          <div className="controls">
            <button className="primary big-btn" onClick={() => choose("trade")} disabled={busy}>Trade</button>
            <button className="big-btn" onClick={() => choose("keep")} disabled={busy}>Keep the pieces</button>
          </div>
        ) : (
          <>
            <div className={`result-banner ${result.correct ? "success" : "failed"}`}>
              {result.correct ? "Correct!" : `Not quite — the right call was to ${result.answer === "trade" ? "trade" : "keep the pieces"}.`}
              {result.answer === "keep" && <div className="small" style={{ fontWeight: 500 }}>Best was {result.best_san}</div>}
            </div>
            <CoachSays text={result.text} ai={result.source === "ai"} />
            <div className="controls">
              <button className="primary" onClick={nextQ}>{i + 1 >= quizzes.length ? "Continue" : "Next position"} <Icon name="arrow" size={16} /></button>
            </div>
          </>
        )}
      </aside>
    </div>
  );
}
