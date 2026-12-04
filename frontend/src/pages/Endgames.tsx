import Loader from "../components/Loader";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Chess, type Square } from "chess.js";
import type { Config } from "chessground/config";
import type { DrawShape } from "chessground/draw";
import Board, { MiniBoard, type Key } from "../Board";
import {
  endgameHint,
  endgameMove,
  getEndgames,
  startEndgame,
  type Conversion,
  type EndgameLesson,
  type EndgameOverview,
  type EndgameSession,
} from "../api";
import Icon from "../components/Icon";
import { legalDests, turnColor, uciArrow, uciSquares } from "../chess-utils";

interface Props {
  lesson: string | null;
  onLesson: (id: string | null) => void;
  onOpenGame: (id: string) => void;
  onSwitchLearn: () => void;
}

export type Active = { kind: "lesson"; id: string } | { kind: "conversion"; conv: Conversion };

/** Endgame course + "convert your own winning endgames", played against perfect defense. */
export default function Endgames({ lesson, onLesson, onOpenGame, onSwitchLearn }: Props) {
  const [data, setData] = useState<EndgameOverview | null>(null);
  const [active, setActive] = useState<Active | null>(lesson ? { kind: "lesson", id: lesson } : null);

  const load = useCallback(() => {
    getEndgames().then(setData).catch(() => {});
  }, []);
  useEffect(load, [load]);
  useEffect(() => {
    if (lesson) setActive({ kind: "lesson", id: lesson });
  }, [lesson]);

  const allLessons = useMemo(() => data?.chapters.flatMap((c) => c.lessons) ?? [], [data]);

  if (active) {
    const l = active.kind === "lesson" ? allLessons.find((x) => x.id === active.id) ?? null : null;
    const idx = l ? allLessons.indexOf(l) : -1;
    return (
      <Trainer
        key={active.kind === "lesson" ? active.id : active.conv.id}
        active={active}
        lesson={l}
        nextLesson={idx >= 0 ? allLessons[idx + 1] ?? null : null}
        onBack={() => {
          setActive(null);
          onLesson(null);
          load();
        }}
        onNext={(id) => setActive({ kind: "lesson", id })}
        onOpenGame={onOpenGame}
      />
    );
  }

  if (!data) return <Loader />;
  const pct = Math.round((data.completed / data.total) * 100);

  return (
    <div className="page">
      <div className="seg mobile-only" style={{ alignSelf: "flex-start" }}>
        <button onClick={onSwitchLearn}>Openings</button>
        <button className="on">Endgames</button>
      </div>
      <div className="page-head">
        <div>
          <h1>Endgames</h1>
          <p>Learn the techniques, then prove them against the tablebase — perfect defense that never errs.</p>
        </div>
      </div>

      <section className="card accent">
        <div className="spread wrap" style={{ flexWrap: "wrap" }}>
          <div className="grow" style={{ minWidth: 220 }}>
            <div className="card-title" style={{ marginBottom: 6 }}><Icon name="crown" size={18} /> Your endgame course</div>
            <div className="course-progress">
              <div className="bar"><div style={{ width: `${Math.max(2, pct)}%` }} /></div>
              <span className="num small">{data.completed}/{data.total}</span>
            </div>
            {data.due.filter((d) => !d.startsWith("conv:")).length > 0 && (
              <div className="small" style={{ marginTop: 8 }}>
                <span className="pill gold">↻ {data.due.filter((d) => !d.startsWith("conv:")).length} due for a refresh</span>
              </div>
            )}
          </div>
          {data.next && (
            <button className="primary big-btn" onClick={() => setActive({ kind: "lesson", id: data.next!.id })}>
              {data.completed ? "Continue" : "Start"}: {data.next.title} <Icon name="arrow" size={18} />
            </button>
          )}
        </div>
      </section>

      {data.conversions.length > 0 && (
        <section>
          <h2>Convert your own winning endgames</h2>
          <p className="muted small" style={{ marginTop: -4 }}>
            Positions from your games where you were clearly winning. Red ones you didn't win in the game — win them now.
          </p>
          <div className="lesson-grid">
            {data.conversions.map((c) => (
              <button key={c.id} className={`lesson ${c.completions ? "done" : ""}`} onClick={() => setActive({ kind: "conversion", conv: c })}>
                <MiniBoard fen={c.fen} orientation={new Chess(c.fen).turn() === "w" ? "white" : "black"} />
                <div className="spread">
                  <span className="lesson-title small">vs {c.opponent}</span>
                  {c.completions ? (
                    <span className="pill green">✓</span>
                  ) : c.converted_in_game ? (
                    <span className="pill grey">won</span>
                  ) : (
                    <span className="pill red">{c.result === "draw" ? "drew" : "lost"}</span>
                  )}
                </div>
                <span className="muted tiny">{new Date(c.played_at * 1000).toLocaleDateString()} · {c.win_chance}% winning</span>
              </button>
            ))}
          </div>
        </section>
      )}

      {data.chapters.map((ch) => (
        <section key={ch.id}>
          <h2>{ch.title}</h2>
          <p className="muted small" style={{ marginTop: -4 }}>{ch.blurb}</p>
          <div className="lesson-grid">
            {ch.lessons.map((l) => (
              <LessonCard key={l.id} l={l} isNext={data.next?.id === l.id} onClick={() => setActive({ kind: "lesson", id: l.id })} />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

function LessonCard({ l, isNext, onClick }: { l: EndgameLesson; isNext: boolean; onClick: () => void }) {
  const orient = new Chess(l.fen).turn() === "w" ? "white" : "black";
  return (
    <button className={`lesson ${l.done ? "done" : ""} ${isNext ? "next" : ""}`} onClick={onClick}>
      <MiniBoard fen={l.fen} orientation={orient} />
      <div className="spread">
        <span className="lesson-title">{l.title}</span>
        {l.done ? <span className="pill green">✓</span> : isNext ? <span className="pill gold">next</span> : null}
      </div>
      <div className="row small">
        <span className={`pill ${l.goal === "win" ? "green" : "blue"}`}>{l.goal === "win" ? "Win" : "Draw"}</span>
        <span className="muted tiny">as {orient}</span>
        {l.due && <span className="pill gold">↻ refresh</span>}
      </div>
    </button>
  );
}

// ------------------------------------------------------------------ trainer

function goalText(s: EndgameSession): string {
  if (s.goal === "draw") return `Hold the draw for ${s.hold_moves} moves`;
  if (s.finish === "promote") return "Win: promote the pawn";
  if (s.finish === "convert") return "Win: convert your advantage";
  return "Win: deliver checkmate";
}

export function Trainer({
  active, lesson, nextLesson, onBack, onNext, onOpenGame, onStepDone,
}: {
  active: Active;
  lesson: EndgameLesson | null;
  nextLesson: EndgameLesson | null;
  onBack: () => void;
  onNext: (id: string) => void;
  onOpenGame: (id: string) => void;
  /** Guided-session mode: hand back when finished (or skipped). */
  onStepDone?: (stats: { success: boolean }) => void;
}) {
  const [s, setS] = useState<EndgameSession | null>(null);
  const [fen, setFen] = useState<string | null>(null);
  const [lastMove, setLastMove] = useState<[Key, Key] | undefined>();
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<{ text: string; bad: boolean } | null>(null);
  const [hint, setHint] = useState<DrawShape[]>([]);
  const [version, setVersion] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const start = useCallback(() => {
    setError(null);
    setFeedback(null);
    setHint([]);
    const body = active.kind === "lesson" ? { lesson_id: active.id } : { conversion_id: active.conv.id };
    startEndgame(body)
      .then((x) => {
        setS(x);
        setFen(x.fen);
        setLastMove(undefined);
      })
      .catch((e) => setError(String(e.message ?? e)));
  }, [active]);
  useEffect(start, [start]);

  const board = useMemo(() => new Chess(fen ?? undefined), [fen]);
  const playing = s?.status === "playing";
  const myTurn = !!s && playing && !busy && turnColor(board) === s.user_color;

  const onMove = async (from: Key, to: Key) => {
    if (!s || !myTurn) return;
    const piece = board.get(from as Square);
    const promo = piece?.type === "p" && (to[1] === "8" || to[1] === "1") ? "q" : "";
    const uci = `${from}${to}${promo}`;
    // Show your move immediately.
    const local = new Chess(fen!);
    try {
      local.move({ from: from as Square, to: to as Square, promotion: promo ? "q" : undefined });
    } catch {
      setVersion((v) => v + 1);
      return;
    }
    setFen(local.fen());
    setLastMove([from, to]);
    setBusy(true);
    setHint([]);
    try {
      const r = await endgameMove(s.id, uci);
      if (r.rejected) {
        setFeedback({ text: r.message, bad: true });
        setFen(r.fen); // snap back
        setLastMove(r.last_move ? uciSquares(r.last_move) : undefined);
        setVersion((v) => v + 1);
      } else {
        setFeedback(r.status === "playing" ? { text: "Good move.", bad: false } : null);
        window.setTimeout(() => {
          setFen(r.fen);
          setLastMove(r.last_move ? uciSquares(r.last_move) : undefined);
        }, 250);
      }
      setS(r);
    } catch (e) {
      setError(String((e as Error).message ?? e));
      setFen(s.fen);
      setVersion((v) => v + 1);
    } finally {
      setBusy(false);
    }
  };

  const askHint = async () => {
    if (!s) return;
    const h = await endgameHint(s.id);
    if (h.uci) {
      setHint(uciArrow(h.uci, "yellow"));
      setFeedback({ text: `Try ${h.san}.`, bad: false });
      setS({ ...s, hints: s.hints + 1 });
    }
  };

  const config: Config = useMemo(
    () => ({
      fen: fen ?? "8/8/8/8/8/8/8/8 w - - 0 1",
      orientation: s?.user_color ?? "white",
      turnColor: turnColor(board),
      lastMove,
      check: board.inCheck(),
      movable: {
        free: false,
        color: myTurn ? s!.user_color : undefined,
        dests: myTurn ? legalDests(board) : new Map(),
        showDests: true,
        events: { after: onMove },
      },
      highlight: { lastMove: true, check: true },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fen, lastMove, myTurn, version, s?.user_color],
  );

  const conv = active.kind === "conversion" ? active.conv : null;

  return (
    <div className="page">
      {!onStepDone && (
        <div>
          <button className="ghost small" onClick={onBack}><Icon name="back" size={16} /> All endgames</button>
        </div>
      )}
      <div className="layout">
        <div className="board-col">
          <div className="board-wrap">
            <Board config={config} shapes={hint} />
          </div>
        </div>
        <aside className="panel">
          <div className="spread">
            <h2 style={{ margin: 0 }}>{lesson?.title ?? s?.title ?? "…"}</h2>
            {s && <span className="pill grey">{s.mode === "tablebase" ? "Perfect defense" : "Stockfish defense"}</span>}
          </div>
          {conv && (
            <div className="muted small" style={{ marginTop: 4 }}>
              From your game vs {conv.opponent} · {new Date(conv.played_at * 1000).toLocaleDateString()} ·{" "}
              {conv.converted_in_game ? "you won it" : `you ${conv.result === "draw" ? "drew" : "lost"} it`}
            </div>
          )}
          {s && (
            <div className={`goal-banner ${s.goal}`}>
              <Icon name={s.goal === "win" ? "flag" : "shield"} size={18} />
              {goalText(s)} as {s.user_color}
            </div>
          )}

          {s && playing && (
            <>
              <div className="status">{busy ? "Opponent is thinking…" : myTurn ? "Your move" : "…"}</div>
              {feedback && <div className={`feedback ${feedback.bad ? "bad" : ""}`}>{feedback.text}</div>}
              <div className="row small muted" style={{ marginTop: 8, flexWrap: "wrap" }}>
                <span>Move {s.user_moves + 1}{s.goal === "draw" ? ` of ${s.hold_moves}` : ""}</span>
                <span>· {s.mistakes} slip{s.mistakes !== 1 ? "s" : ""}</span>
                {s.hints > 0 && <span>· {s.hints} hint{s.hints !== 1 ? "s" : ""}</span>}
                {s.dtm !== null && s.goal === "win" && <span>· mate in ≤ {Math.ceil(s.dtm / 2)} with best play</span>}
              </div>
              <div className="controls">
                <button onClick={askHint} disabled={!myTurn}><Icon name="bulb" size={16} /> Hint</button>
                <button className="ghost" onClick={start}>Restart</button>
              </div>
            </>
          )}

          {s && !playing && (
            <>
              <div className={`result-banner ${s.status}`}>
                {s.message}
                <div className="small" style={{ fontWeight: 500, marginTop: 4, color: "var(--text-2)" }}>
                  {s.status === "success"
                    ? s.mistakes + s.hints === 0
                      ? "Flawless — it'll come back in a few days to keep it fresh."
                      : `${s.mistakes} slip${s.mistakes !== 1 ? "s" : ""}, ${s.hints} hint${s.hints !== 1 ? "s" : ""} — it'll come back soon for another go.`
                    : "Have another try — every attempt makes the pattern stick."}
                </div>
              </div>
              {onStepDone ? (
                <div className="controls">
                  <button className="primary" onClick={() => onStepDone({ success: s.status === "success" })}>
                    Continue session <Icon name="arrow" size={16} />
                  </button>
                  <button onClick={start}>Try again</button>
                </div>
              ) : (
                <div className="controls">
                  {s.status === "success" && nextLesson && (
                    <button className="primary" onClick={() => onNext(nextLesson.id)}>
                      Next: {nextLesson.title} <Icon name="arrow" size={16} />
                    </button>
                  )}
                  <button onClick={start}>Try again</button>
                  {conv && <button className="ghost" onClick={() => onOpenGame(conv.game_id)}>Open the game</button>}
                  <button className="ghost" onClick={onBack}>Back to course</button>
                </div>
              )}
            </>
          )}

          {lesson && lesson.tips.length > 0 && (
            <>
              <h3>Technique</h3>
              <ul className="tips">
                {lesson.tips.map((t) => <li key={t}>{t}</li>)}
              </ul>
            </>
          )}
          {conv && (
            <p className="muted small">
              A move that lets the win slip is rejected so you can find a better one — just like a coach stopping
              you mid-game.
            </p>
          )}
          {error && <div className="error">{error}</div>}
        </aside>
      </div>
    </div>
  );
}
