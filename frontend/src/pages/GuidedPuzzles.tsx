import { useEffect, useMemo, useRef, useState } from "react";
import type { DrawShape } from "chessground/draw";
import { guidedNext, guidedResult, type GuidedNext } from "../api";
import Board, { type Key } from "../Board";
import Loader, { ErrorState } from "../components/Loader";
import { usePuzzleSolver, type PuzzleSpec } from "../usePuzzleSolver";

interface Props {
  unitId: string;
  count: number;
  onDone: (r: { solved: number; total: number }) => void;
}

const LADDER = ["Ask yourself", "Look here", "Move this piece"];

/** Easier positions with a three-rung hint ladder: a question, the key squares, the piece to move. */
export default function GuidedPuzzles({ unitId, count, onDone }: Props) {
  const [item, setItem] = useState<GuidedNext | null>(null);
  const [n, setN] = useState(0);
  const [hints, setHints] = useState(0);
  const [score, setScore] = useState({ solved: 0, total: 0 });
  const [error, setError] = useState<string | null>(null);
  const usedSolution = useRef(false);
  const [finished, setFinished] = useState<null | boolean>(null);

  const load = () => {
    setItem(null);
    setHints(0);
    setFinished(null);
    usedSolution.current = false;
    guidedNext(unitId).then(setItem).catch((e) => setError(String(e.message ?? e)));
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(load, [unitId]);

  const spec: PuzzleSpec | null = useMemo(
    () => (item ? { key: item.puzzle.id, fen: item.puzzle.fen, solution: item.puzzle.moves, opponentFirst: true } : null),
    [item],
  );
  const solver = usePuzzleSolver(spec, {
    onComplete: (_clean) => {
      const solved = !usedSolution.current;
      setFinished(solved);
      setScore((s) => ({ solved: s.solved + (solved ? 1 : 0), total: s.total + 1 }));
      if (item) void guidedResult(unitId, item.puzzle.id, solved, hints).catch(() => {});
    },
  });

  const shapes: DrawShape[] = useMemo(() => {
    if (!item || finished !== null) return solver.shapes;
    const out: DrawShape[] = [...solver.shapes];
    if (hints >= 2) item.hints.squares.forEach((sq) => out.push({ orig: sq as Key, brush: "blue" }));
    if (hints >= 3) out.push({ orig: item.hints.piece as Key, brush: "green" });
    return out;
  }, [item, hints, finished, solver.shapes]);

  if (error) return <ErrorState message={error} />;
  if (!item) return <Loader text="Finding an easier position…" />;

  const next = () => {
    if (n + 1 >= count) {
      onDone(score);
      return;
    }
    setN(n + 1);
    load();
  };

  return (
    <div className="layout">
      <div className="board-col">
        <Board config={solver.config} shapes={shapes} />
      </div>
      <div className="panel">
        <div className="spread">
          <b>Guided {n + 1} of {count}</b>
          <span className="muted small num">{score.solved}/{score.total} solved</span>
        </div>
        <div className="bar thin" style={{ maxWidth: "none" }}><span style={{ width: `${(n / count) * 100}%` }} /></div>
        <p className="small">{solver.solverColor === "white" ? "White" : "Black"} to move. Use the hints as much as you need — fewer hints, more credit.</p>

        <ol className="hint-ladder">
          {LADDER.map((label, i) => (
            <li key={label} className={hints > i ? "open" : ""}>
              <b>{i + 1}. {label}</b>
              {hints > i ? (
                <div className="small">
                  {i === 0 && item.hints.question}
                  {i === 1 && <>The blue circles mark the key squares.</>}
                  {i === 2 && <>The green circle is the piece to move.</>}
                </div>
              ) : (
                hints === i && finished === null && <button className="link small" onClick={() => setHints(i + 1)}>Show</button>
              )}
            </li>
          ))}
        </ol>

        {solver.feedback && <div className={`feedback ${solver.failed && finished === null ? "bad" : ""}`}>{solver.feedback}</div>}
        <div className="controls">
          {finished === null ? (
            <button className="ghost" onClick={() => { usedSolution.current = true; solver.showSolution(); }}>Show the solution</button>
          ) : (
            <button className="primary" onClick={next}>{n + 1 >= count ? "Finish" : "Next position"} »</button>
          )}
        </div>
      </div>
    </div>
  );
}
