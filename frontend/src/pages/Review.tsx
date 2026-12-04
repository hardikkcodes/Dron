import Loader from "../components/Loader";
import { useCallback, useEffect, useMemo, useState } from "react";
import Board from "../Board";
import { answerReview, explainMistake, getGameMistakes, nextReview, type ReviewItem } from "../api";
import { moveLabel, uciArrow } from "../chess-utils";
import { usePuzzleSolver, type PuzzleSpec } from "../usePuzzleSolver";
import CoachSays from "../components/CoachSays";

interface Props {
  /** When set: practice exactly this game's mistakes, in order, then stop. */
  gameId?: string | null;
  onDone: () => void;
  onOpenGame: (id: string) => void;
  onTrain: (theme: string | null) => void;
  onPlayAgain?: () => void;
  /** Guided-session mode: stop after `limit` positions and hand back. */
  limit?: number;
  onStepDone?: (stats: { solved: number; total: number }) => void;
}

function nextLabel(days: number): string {
  if (days < 1 / 24) return "in a few minutes";
  if (days < 1.5) return "tomorrow";
  return `in ${Math.round(days)} days`;
}

/** Spaced-repetition session (your game mistakes + missed puzzles), or one game's "fix your mistakes". */
export default function Review({ gameId, onDone, onOpenGame, onTrain, onPlayAgain, limit, onStepDone }: Props) {
  const [explain, setExplain] = useState<{ text: string; source: string } | null>(null);
  const [item, setItem] = useState<ReviewItem | null>(null);
  const [queue, setQueue] = useState<ReviewItem[] | null>(null); // game mode
  const [idx, setIdx] = useState(0);
  const [empty, setEmpty] = useState(false);
  const [scheduled, setScheduled] = useState<string | null>(null);
  const [count, setCount] = useState(0);
  const [clean, setClean] = useState(0);

  const [limitHit, setLimitHit] = useState(false);
  const load = useCallback(
    (exclude?: number) => {
      setScheduled(null);
      if (limit !== undefined && count >= limit) {
        setLimitHit(true);
        return;
      }
      if (gameId) {
        const next = idx + 1;
        setIdx(next);
        setItem(queue?.[next] ?? null);
        setEmpty(!queue || next >= queue.length);
        return;
      }
      nextReview(exclude)
        .then((it) => {
          setItem(it);
          setEmpty(false);
        })
        .catch(() => {
          setItem(null);
          setEmpty(true);
        });
    },
    [gameId, idx, queue, limit, count],
  );

  useEffect(() => {
    setCount(0);
    setClean(0);
    if (gameId) {
      getGameMistakes(gameId)
        .then((items) => {
          setQueue(items);
          setIdx(0);
          setItem(items[0] ?? null);
          setEmpty(items.length === 0);
        })
        .catch(() => setEmpty(true));
    } else {
      load();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gameId]);

  const spec: PuzzleSpec | null = useMemo(() => {
    if (!item) return null;
    const key = `${item.item_id}:${item.reps}:${gameId ?? ""}`;
    if (item.mistake) {
      const m = item.mistake;
      return { key, fen: m.fen, solution: [m.best_uci], opponentFirst: false, accepted: m.accepted };
    }
    const p = item.puzzle!;
    return { key, fen: p.fen, solution: p.moves, opponentFirst: true };
  }, [item, gameId]);

  const solver = usePuzzleSolver(spec, {
    onComplete: (ok, t) => {
      if (!item) return;
      setCount((c) => c + 1);
      if (ok) setClean((c) => c + 1);
      answerReview(item.item_id, ok, t)
        .then((r) => setScheduled(`Next review ${nextLabel(r.next_in_days)}.`))
        .catch(() => {});
    },
  });
  const { phase } = solver;
  const done = phase === "solved" || phase === "failed";
  const shapes = done && item?.mistake ? uciArrow(item.mistake.played_uci, "red") : solver.shapes;

  // The coach explains each of your own mistakes once you've had your go at it.
  useEffect(() => {
    setExplain(null);
    if (!done || !item?.mistake) return;
    let live = true;
    explainMistake(item.mistake.id).then((e) => live && setExplain(e)).catch(() => {});
    return () => {
      live = false;
    };
  }, [done, item]);

  if (onStepDone && (empty || limitHit)) {
    return (
      <section className="card center-card">
        <div className="big">✅</div>
        <h2>{count ? `Reviews done — ${clean}/${count} on the first try` : "Nothing due right now"}</h2>
        <p className="muted">Each position is rescheduled based on how well you knew it.</p>
        <div className="controls center">
          <button className="primary big-btn" onClick={() => onStepDone({ solved: clean, total: count })}>
            Continue session →
          </button>
        </div>
      </section>
    );
  }

  if (empty) {
    return (
      <main className="page">
        <section className="card center-card">
          <div className="big">{gameId ? (count ? "💪" : "✨") : "✅"}</div>
          {gameId ? (
            <>
              <h2>{count ? `Done — ${clean}/${count} found on the first try` : "No instructive mistakes in this game"}</h2>
              <p className="muted">
                {count
                  ? "These positions are now in your review queue and will come back at spaced intervals until they stick."
                  : "Nothing big enough to turn into a training position. Nice game!"}
              </p>
            </>
          ) : (
            <>
              <h2>All caught up!</h2>
              <p className="muted">
                {count > 0 ? `You reviewed ${count} position${count !== 1 ? "s" : ""}. ` : ""}
                Nothing else is due. New mistakes from your games and puzzles you miss will show up here.
              </p>
            </>
          )}
          <div className="controls center">
            {gameId && onPlayAgain && <button className="primary" onClick={onPlayAgain}>Play again</button>}
            {gameId && <button onClick={() => onOpenGame(gameId)}>Full game review</button>}
            {!gameId && <button className="primary" onClick={() => onTrain(null)}>Smart puzzles</button>}
            <button onClick={onDone}>Back to Today</button>
          </div>
        </section>
      </main>
    );
  }
  if (!item) return <Loader />;

  const m = item.mistake;

  return (
    <main className="layout">
      <div className="board-wrap">
        <Board config={solver.config} shapes={shapes} />
      </div>
      <aside className="panel">
        <div className="muted small">
          {gameId ? `Fix your mistakes · ${idx + 1} of ${queue?.length ?? 0}` : `Review · ${item.remaining} due`}
          {count > 0 && ` · ${count} done`}
        </div>

        {m ? (
          <>
            <h2 style={{ marginTop: 8 }}>{gameId ? `Move ${Math.ceil(m.ply / 2)}` : `From your game vs ${m.opponent}`}</h2>
            <div className="muted small">
              {new Date(m.played_at * 1000).toLocaleDateString()} · {m.opening ?? ""} · {m.phase}
            </div>
            <div className="card">
              In the game you played <b className="c-blunder">{moveLabel(m.ply, m.played_san)}</b>, which cost about{" "}
              {Math.round(m.drop)}% winning chances.
              <div style={{ marginTop: 6 }}>
                <b>Find a better move for {m.user_color}.</b>
              </div>
            </div>
          </>
        ) : (
          <>
            <h2 style={{ marginTop: 8 }}>A puzzle you missed</h2>
            <div className="muted small">
              Rating {item.puzzle!.rating} · {item.puzzle!.themes.map((t) => t.name).join(", ")}
            </div>
          </>
        )}

        <div className="status">
          {phase === "intro" && "Watch the opponent's move…"}
          {phase === "solving" && !m && `Find the best move for ${solver.solverColor}.`}
          {phase === "solved" && "Got it! 🎉"}
          {phase === "failed" && "Let's lock this one in."}
        </div>
        {solver.feedback && (
          <div className={`feedback ${solver.failed && phase === "solving" ? "bad" : ""}`}>{solver.feedback}</div>
        )}

        <div className="controls">
          {phase === "solving" && (
            <>
              <button onClick={solver.showHint}>Hint</button>
              <button onClick={solver.showSolution}>Show answer</button>
            </>
          )}
          {done && (
            <button className="primary" onClick={() => load(item.item_id)}>
              Next →
            </button>
          )}
        </div>

        {done && (
          <div className="card">
            {m && (
              <>
                <div>
                  Best was <b>{m.best_san}</b>
                  {m.accepted.length > 1 && <span className="muted"> (other good moves were accepted too)</span>}.
                </div>
                <div className="muted small" style={{ marginTop: 4 }}>{m.line_san}</div>
                {m.tags.length > 0 && (
                  <div className="chips">
                    {m.tags.map((t) =>
                      t.theme ? (
                        <button key={t.key} className="chip" onClick={() => onTrain(t.theme)}>
                          {t.label} → train it
                        </button>
                      ) : null,
                    )}
                  </div>
                )}
                {!gameId && (
                  <div style={{ marginTop: 8 }}>
                    <button className="link" onClick={() => onOpenGame(m.game_id)}>Open the full game →</button>
                  </div>
                )}
              </>
            )}
            {m && <CoachSays text={explain?.text} ai={explain?.source === "ai"} />}
            {scheduled && <div className="muted small" style={{ marginTop: 8 }}>{scheduled}</div>}
          </div>
        )}
      </aside>
    </main>
  );
}
