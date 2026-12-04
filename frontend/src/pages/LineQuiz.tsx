import { useEffect, useMemo, useRef, useState } from "react";
import { openingQuiz, type QuizPosition } from "../api";
import Board from "../Board";
import Loader, { ErrorState } from "../components/Loader";
import { usePuzzleSolver, type PuzzleSpec } from "../usePuzzleSolver";

/** "What's the move here?" — positions from your openings, one try each. */
export default function LineQuiz({ unitId, count, mixed = true, onDone }: { unitId: string; count: number; mixed?: boolean; onDone: (r: { solved: number; total: number }) => void }) {
  const [items, setItems] = useState<QuizPosition[] | null>(null);
  const [i, setI] = useState(0);
  const [score, setScore] = useState({ solved: 0, total: 0 });
  const [result, setResult] = useState<null | boolean>(null);
  const [error, setError] = useState<string | null>(null);
  const answered = useRef(false);

  useEffect(() => {
    openingQuiz(unitId, count, mixed).then(setItems).catch((e) => setError(String(e.message ?? e)));
  }, [unitId, count, mixed]);

  const item = items?.[i];
  const spec: PuzzleSpec | null = useMemo(
    () => (item ? { key: `${unitId}:${i}`, fen: item.fen, solution: item.moves, opponentFirst: false } : null),
    [item, i, unitId],
  );
  const record = (ok: boolean) => {
    if (answered.current) return;
    answered.current = true;
    setResult(ok);
    setScore((s) => ({ solved: s.solved + (ok ? 1 : 0), total: s.total + 1 }));
  };
  const solver = usePuzzleSolver(spec, {
    onFirstFail: () => {
      record(false);
      window.setTimeout(() => solver.showSolution(), 300);
    },
    onComplete: (clean) => record(clean),
  });

  if (error) return <ErrorState message={error} />;
  if (!items) return <Loader text="Picking positions from your openings…" />;
  if (!items.length) return <ErrorState message="No positions yet — play through the lines first." />;
  if (!item) return null;

  const n = Math.min(count, items.length);
  const next = () => {
    if (i + 1 >= n) {
      onDone(score);
      return;
    }
    answered.current = false;
    setResult(null);
    setI(i + 1);
  };

  return (
    <div className="layout">
      <div className="board-col"><Board config={solver.config} shapes={solver.shapes} /></div>
      <div className="panel">
        <div className="spread">
          <b>Position {i + 1} of {n}</b>
          <span className="muted small num">{score.solved}/{score.total} right</span>
        </div>
        <div className="bar thin" style={{ maxWidth: "none" }}><span style={{ width: `${(i / n) * 100}%` }} /></div>
        <p>You're {item.orientation}. <b>What's your move?</b> <span className="muted small">One try.</span></p>
        {result !== null && (
          <>
            <div className={`feedback ${result ? "" : "bad"}`}>{result ? "Right!" : `Your line plays ${item.san}.`}</div>
            <p className="small muted">{item.unit} · {item.line}</p>
            <div className="controls"><button className="primary" onClick={next}>{i + 1 >= n ? "Finish" : "Next"} »</button></div>
          </>
        )}
      </div>
    </div>
  );
}
