import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Board from "../Board";
import {
  getSkills,
  nextPuzzle,
  recordAttempt,
  type AttemptResult,
  type Difficulty,
  type Puzzle,
  type SkillsOverview,
} from "../api";
import { usePuzzleSolver, type PuzzleSpec } from "../usePuzzleSolver";
import WhyPanel from "../components/WhyPanel";

interface Props {
  /** null = smart mix chosen by the coach */
  theme: string | null;
  onThemeChange: (theme: string | null) => void;
  /** Guided-session mode: fixed theme/difficulty, a target count, then hand back. */
  session?: { count: number; difficulty?: Difficulty; onDone: (stats: { solved: number; total: number }) => void };
}

export default function Puzzles({ theme, onThemeChange, session }: Props) {
  const [difficulty, setDifficulty] = useState<Difficulty>(session?.difficulty ?? "auto");
  const [count, setCount] = useState({ done: 0, solved: 0 });
  const counted = useRef<string | null>(null);
  const [skills, setSkills] = useState<SkillsOverview | null>(null);
  const [puzzle, setPuzzle] = useState<Puzzle | null>(null);
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const loadId = useRef(0);

  const refreshSkills = useCallback(() => {
    getSkills().then(setSkills).catch(() => {});
  }, []);

  const load = useCallback(() => {
    const id = ++loadId.current;
    setLoading(true);
    setResult(null);
    setError(null);
    nextPuzzle(theme, difficulty)
      .then((p) => {
        if (id === loadId.current) setPuzzle(p);
      })
      .catch((e) => {
        if (id !== loadId.current) return;
        setPuzzle(null);
        setError(String(e.message ?? e));
      })
      .finally(() => id === loadId.current && setLoading(false));
  }, [theme, difficulty]);

  useEffect(load, [load]);
  useEffect(refreshSkills, [refreshSkills]);

  const submit = (solved: boolean, timeMs: number) => {
    if (!puzzle) return;
    recordAttempt(puzzle.id, solved, timeMs, puzzle.focus ?? theme)
      .then((r) => {
        setResult((prev) => prev ?? r); // keep the first (rated) result
        refreshSkills();
      })
      .catch((e) => setError(String(e.message ?? e)));
  };

  const spec: PuzzleSpec | null = useMemo(
    () => (puzzle ? { key: puzzle.id, fen: puzzle.fen, solution: puzzle.moves, opponentFirst: true } : null),
    [puzzle],
  );
  const solver = usePuzzleSolver(spec, {
    onFirstFail: () => submit(false, 0),
    onComplete: (clean, t) => clean && submit(true, t),
  });
  const { phase } = solver;
  const done = phase === "solved" || phase === "failed";

  // Count each finished puzzle once (for session progress).
  useEffect(() => {
    if (done && puzzle && counted.current !== puzzle.id) {
      counted.current = puzzle.id;
      setCount((c) => ({ done: c.done + 1, solved: c.solved + (phase === "solved" ? 1 : 0) }));
    }
  }, [done, phase, puzzle]);
  const sessionComplete = !!session && count.done >= session.count;

  const themeOptions = skills?.groups ?? [];
  const currentRating = theme
    ? themeOptions.flatMap((g) => g.themes).find((t) => t.key === theme)?.rating
    : skills?.overall.rating;

  return (
    <main className="layout">
      <div className="board-wrap">
        <Board config={solver.config} shapes={solver.shapes} />
      </div>

      <aside className="panel">
        {session && (
          <div className="spread small">
            <span className="muted">Puzzle {Math.min(count.done + (done ? 0 : 1), session.count)} of {session.count}</span>
            <span className="muted">{count.solved} solved</span>
          </div>
        )}
        {session && <div className="bar thin" style={{ maxWidth: "none" }}><span style={{ width: `${(count.done / session.count) * 100}%` }} /></div>}
        <div className="row" style={session ? { display: "none" } : undefined}>
          <select value={theme ?? ""} onChange={(e) => onThemeChange(e.target.value || null)}>
            <option value="">✨ Smart mix (coach picks)</option>
            {themeOptions.map((g) => (
              <optgroup key={g.name} label={g.name}>
                {g.themes.map((t) => (
                  <option key={t.key} value={t.key}>
                    {t.name}
                    {t.rating ? ` · ${t.rating}` : ""}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value as Difficulty)}>
            <option value="auto">Auto difficulty</option>
            <option value="easier">Easier</option>
            <option value="normal">Normal</option>
            <option value="harder">Harder</option>
          </select>
        </div>

        <div className="rating-line">
          <span className="big">{currentRating ?? skills?.overall.rating ?? "—"}</span>
          <span className="muted">{theme ? "theme rating" : "puzzle rating"}</span>
          {result?.rated && (
            <span className={result.delta >= 0 ? "delta up" : "delta down"}>
              {result.delta >= 0 ? "+" : ""}
              {result.delta}
            </span>
          )}
        </div>

        {puzzle?.reason && <div className="reason">🎯 {puzzle.reason}</div>}

        {!puzzle && !loading && error && (
          <div className="card">
            <p>{error}</p>
            <button onClick={load}>Try again</button>
          </div>
        )}

        {puzzle && (
          <>
            <div className="status">
              {phase === "intro" && "Watch the opponent's move…"}
              {phase === "solving" && `Find the best move for ${solver.solverColor}.`}
              {phase === "solved" && "Solved! 🎉"}
              {phase === "failed" && "Puzzle over"}
            </div>
            {solver.feedback && (
              <div className={`feedback ${solver.failed && phase === "solving" ? "bad" : ""}`}>{solver.feedback}</div>
            )}
            {phase === "solving" && solver.wrong && (
              <WhyPanel key={solver.wrong.uci} wrong={solver.wrong} themes={puzzle.themes.map((t) => t.name)} />
            )}
            {done && solver.solverFen && (
              <WhyPanel
                key={puzzle.id}
                best={{ fen: solver.solverFen, uci: puzzle.moves[1] }}
                wrong={solver.wrong}
                themes={puzzle.themes.map((t) => t.name)}
              />
            )}

            <div className="controls">
              {phase === "solving" && (
                <>
                  <button onClick={solver.showHint}>Hint</button>
                  <button onClick={solver.showSolution}>Show solution</button>
                </>
              )}
              {done && !sessionComplete && (
                <button className="primary" onClick={load} disabled={loading}>
                  Next puzzle →
                </button>
              )}
              {sessionComplete && (
                <button className="primary" onClick={() => session!.onDone({ solved: count.solved, total: count.done })}>
                  Step done · continue →
                </button>
              )}
            </div>

            {done && (
              <div className="card">
                <div className="muted">
                  Puzzle {puzzle.rating} ·{" "}
                  <a href={puzzle.game_url} target="_blank" rel="noreferrer">
                    from this game
                  </a>
                </div>
                <div className="chips">
                  {puzzle.themes.map((t) => (
                    <button key={t.key} className="chip" onClick={() => onThemeChange(t.key)} title="Train this theme">
                      {t.name}
                    </button>
                  ))}
                </div>
                {result && result.themes.length > 0 && (
                  <ul className="theme-changes">
                    {result.themes.map((t) => (
                      <li key={t.key}>
                        {t.name}: {t.rating}{" "}
                        <span className={t.delta >= 0 ? "delta up" : "delta down"}>
                          {t.delta >= 0 ? "+" : ""}
                          {t.delta}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
                {phase === "failed" && result?.rated && (
                  <div className="muted small" style={{ marginTop: 8 }}>
                    Added to your review queue — it'll come back tomorrow.
                  </div>
                )}
                {result && !result.rated && <div className="muted">Already seen — not rated.</div>}
              </div>
            )}
          </>
        )}

        {skills && (
          <div className="muted small" style={{ marginTop: 16 }}>
            Last {skills.recent.attempts} puzzles: {skills.recent.solved} solved
            {puzzle?.recent_success != null && difficulty === "auto" && " · difficulty tuned to keep you near 70%"}
          </div>
        )}
        {error && puzzle && <div className="error">{error}</div>}
      </aside>
    </main>
  );
}
