import { useCallback, useEffect, useState } from "react";
import { spotPositions, spotResult, type SpotPosition } from "../api";
import Loader, { ErrorState } from "../components/Loader";
import SpotBoard from "../components/SpotBoard";
import { sounds } from "../sound";

interface Props {
  unitId: string;
  count: number;
  mode: "guided" | "drill";
  onDone: (r: { solved: number; total: number }) => void;
}

const NAME: Record<string, string> = { n: "knight", b: "bishop", r: "rook", q: "queen" };

function pieceAt(fen: string, sq: string): string {
  const rows = fen.split(" ")[0].split("/");
  const row = rows[8 - Number(sq[1])];
  let f = 0;
  for (const ch of row) {
    if (/\d/.test(ch)) f += Number(ch);
    else {
      if ("abcdefgh"[f] === sq[0]) return ch;
      f += 1;
    }
  }
  return "";
}

function describe(fen: string, squares: string[]): string {
  if (!squares.length) return "Nothing was loose — a calm position. Saying so is a right answer too.";
  const side = fen.split(" ")[1];
  return squares
    .map((sq) => {
      const p = pieceAt(fen, sq);
      const mine = (p === p.toUpperCase()) === (side === "w");
      return `${mine ? "your" : "their"} ${NAME[p.toLowerCase()] ?? "piece"} on ${sq}`;
    })
    .join(", ");
}

/** "Click every loose piece" — the safety-check habit, one real position at a time. */
export default function SpotTrainer({ unitId, count, mode, onDone }: Props) {
  const [queue, setQueue] = useState<SpotPosition[]>([]);
  const [i, setI] = useState(0);
  const [selected, setSelected] = useState<string[]>([]);
  const [checked, setChecked] = useState<null | boolean>(null);
  const [hint, setHint] = useState(0);
  const [score, setScore] = useState({ solved: 0, total: 0 });
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    spotPositions(Math.min(30, count)).then(setQueue).catch((e) => setError(String(e.message ?? e)));
  }, [count]);

  const pos = queue[i];
  const toggle = useCallback((sq: string) => {
    if (checked !== null) return;
    setSelected((s) => (s.includes(sq) ? s.filter((x) => x !== sq) : [...s, sq]));
  }, [checked]);

  if (error) return <ErrorState message={error} />;
  if (!pos) return <Loader text="Finding real positions…" />;
  const answer = pos.answer ?? [];

  const check = (picked: string[]) => {
    const ok = [...picked].sort().join() === [...answer].sort().join();
    setSelected(picked);
    setChecked(ok);
    setScore((s) => ({ solved: s.solved + (ok ? 1 : 0), total: s.total + 1 }));
    ok ? sounds.correct() : sounds.wrong();
    void spotResult(unitId, mode, ok).catch(() => {});
  };

  const next = () => {
    if (i + 1 >= Math.min(count, queue.length)) {
      onDone(score);
      return;
    }
    setI(i + 1);
    setSelected([]);
    setChecked(null);
    setHint(0);
  };

  const toMove = pos.fen.split(" ")[1] === "w" ? "White" : "Black";
  return (
    <div className="layout">
      <div className="board-col">
        <SpotBoard fen={pos.fen} orientation={pos.orientation} selected={selected} onToggle={toggle}
          reveal={checked !== null ? answer : null} highlight={hint >= 2 && checked === null ? answer.slice(0, 1) : []} />
      </div>
      <div className="panel">
        <div className="spread">
          <b>Position {i + 1} of {Math.min(count, queue.length)}</b>
          <span className="muted small num">{score.solved}/{score.total} right</span>
        </div>
        <div className="bar thin" style={{ maxWidth: "none" }}><span style={{ width: `${(i / Math.min(count, queue.length)) * 100}%` }} /></div>
        <p>
          {toMove} to move. <b>Click every loose piece</b> — yours and theirs. Loose = attacked and not defended, or attacked
          by a cheaper piece. Kings and pawns don't count.
        </p>
        {checked === null ? (
          <>
            {mode === "guided" && (
              <div className="reason">
                {hint === 0 && <button className="link" onClick={() => setHint(1)}>Need a hint?</button>}
                {hint >= 1 && <>There {answer.length === 1 ? "is" : "are"} <b>{answer.length || "no"}</b> loose piece{answer.length === 1 ? "" : "s"} here. </>}
                {hint === 1 && answer.length > 0 && <button className="link" onClick={() => setHint(2)}>Show one</button>}
              </div>
            )}
            <div className="controls">
              <button className="primary" onClick={() => check(selected)} disabled={!selected.length}>Check ({selected.length})</button>
              <button onClick={() => check([])}>Nothing is loose</button>
              {selected.length > 0 && <button className="ghost" onClick={() => setSelected([])}>Clear</button>}
            </div>
          </>
        ) : (
          <>
            <div className={`feedback ${checked ? "" : "bad"}`}>{checked ? "Right!" : "Not quite."}</div>
            <p className="small">
              <b>Loose:</b> {describe(pos.fen, answer)}
              {!checked && <><br /><span className="muted">Green = found, blue = missed, red = not loose.</span></>}
            </p>
            <div className="controls">
              <button className="primary" onClick={next}>{i + 1 >= Math.min(count, queue.length) ? "Finish" : "Next position"} »</button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
