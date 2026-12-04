import { useEffect, useMemo, useState } from "react";
import { Chess } from "chess.js";
import { getOpeningLines, getOpeningStudy, openingLineDone, type OpeningLines, type OpeningStudy } from "../api";
import Board from "../Board";
import Loader, { ErrorState } from "../components/Loader";
import { usePuzzleSolver, type PuzzleSpec } from "../usePuzzleSolver";

/** A line must end on your move for the trainer to finish it. */
function trimToMine(moves: string[], color: "white" | "black"): string[] {
  const mineEven = color === "white"; // white moves at even indexes
  let end = moves.length;
  while (end > 0 && ((end - 1) % 2 === 0) !== mineEven) end -= 1;
  return moves.slice(0, end);
}

const key = (fen: string) => fen.split(" ").slice(0, 4).join(" ");

interface Props {
  unitId: string;
  /** Practise just this line (from the study board). */
  onlyLine?: string;
  onDone: (r: { solved: number; total: number }) => void;
}

/**
 * Guided line training: you play your side, Dron plays the other — and every move is explained.
 * Hints are a ladder: first the idea behind the right move, then the piece to move.
 */
export default function LineTrainer({ unitId, onlyLine, onDone }: Props) {
  const [data, setData] = useState<OpeningLines | null>(null);
  const [study, setStudy] = useState<OpeningStudy | null>(null);
  const [idx, setIdx] = useState(0);
  const [finished, setFinished] = useState(false);
  const [mistakes, setMistakes] = useState(0);
  const [ideaHint, setIdeaHint] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getOpeningLines(unitId), getOpeningStudy(unitId)])
      .then(([d, st]) => {
        const lines = onlyLine ? d.lines.filter((l) => l.name === onlyLine) : d.lines;
        setData({ ...d, lines });
        setStudy(st);
        const first = lines.findIndex((l) => !l.done);
        setIdx(first >= 0 && !onlyLine ? first : 0);
      })
      .catch((e) => setError(String(e.message ?? e)));
  }, [unitId, onlyLine]);

  const line = data?.lines[idx];
  const sline = study?.lines.find((l) => l.name === line?.name);
  const moves = useMemo(() => (line && data ? trimToMine(line.moves, data.color) : []), [line, data]);
  const spec: PuzzleSpec | null = useMemo(
    () => (line && data ? { key: `${unitId}:${line.name}:${idx}`, fen: new Chess().fen(), solution: moves, opponentFirst: data.color === "black" } : null),
    [line, data, moves, idx, unitId],
  );
  const solver = usePuzzleSolver(spec, {
    onFirstFail: () => setMistakes((m) => m + 1),
    onComplete: () => {
      setFinished(true);
      if (line) void openingLineDone(unitId, line.name).catch(() => {});
    },
  });

  // Which ply is on the board right now (0 = start).
  const ply = useMemo(() => {
    if (!sline) return 0;
    const k = key(String(solver.config.fen ?? ""));
    for (let i = sline.moves.length - 1; i >= 0; i--) if (key(sline.moves[i].fen) === k) return i + 1;
    return 0;
  }, [sline, solver.config.fen]);

  useEffect(() => setIdeaHint(false), [ply, idx]);

  if (error) return <ErrorState message={error} />;
  if (!data || !line || !study || !sline) return <Loader text="Getting the lines ready…" />;

  const total = data.lines.length;
  const next = () => {
    if (idx + 1 >= total) {
      onDone({ solved: total, total });
      return;
    }
    setIdx(idx + 1);
    setFinished(false);
  };
  const last = ply > 0 ? sline.moves[ply - 1] : null;
  const upcoming = sline.moves[ply];
  const myTurn = !finished && upcoming && upcoming.side === data.color && ply < moves.length;
  const played = sline.moves.slice(0, ply);

  return (
    <div className="layout">
      <div className="board-col"><Board config={solver.config} shapes={solver.shapes} /></div>
      <div className="panel">
        {data.weapon && idx === 0 && ply === 0 && (
          <div className="reason" style={{ marginTop: 0, marginBottom: 10 }}>
            <b>Second weapon:</b> {data.clash ? `it plays ${data.clash}, so ` : ""}it's trained on its own and not written
            into your main repertoire.
          </div>
        )}
        {data.replaced.length > 0 && idx === 0 && ply === 0 && (
          <div className="reason" style={{ marginTop: 0, marginBottom: 10 }}>
            Updated your {data.color} repertoire: <b>{data.replaced.join(", ")}</b> was replaced by this opening's moves.
          </div>
        )}
        <div className="spread">
          <b>{total > 1 ? `Line ${idx + 1} of ${total}: ` : ""}{line.name}</b>
          <span className="muted small">{mistakes} slip{mistakes === 1 ? "" : "s"}</span>
        </div>
        {sline.idea && <p className="small" style={{ margin: "6px 0" }}><b>The idea:</b> {sline.idea}</p>}

        <div className="movetext study-moves">
          {played.length ? played.map((m, i) => (
            <span key={i} className={m.side === data.color ? "my-move" : ""}>{i % 2 === 0 ? `${i / 2 + 1}.` : ""}{m.san} </span>
          )) : <span className="muted">You play {data.color}. {data.color === "black" ? "White moves first." : "Make the first move."}</span>}
          {!finished && <span className="muted"> …</span>}
        </div>

        {last && (
          <div className={`study-note ${last.side === data.color ? "mine" : ""}`}>
            <div className="study-label">{Math.ceil(ply / 2)}{last.side === "white" ? "." : "..."} {last.san}
              <span className="muted small"> — {last.side === data.color ? "your move" : "Dron's move"}</span></div>
            <p>{last.note ?? "A developing move."}</p>
          </div>
        )}

        {solver.wrong && !finished && upcoming && (
          <div className="study-note wrong">
            <div className="study-label">Not this line — {solver.wrong.san} isn't the move here</div>
            <p>Think about it: {upcoming.note ?? "find the move from the lesson."} Try again, or use a hint.</p>
          </div>
        )}

        {myTurn && !solver.wrong && (
          <div className="study-note ask">
            <div className="study-label">Your move</div>
            {ideaHint && upcoming.note ? <p><b>Hint — the idea:</b> {upcoming.note}</p> : <p className="muted small">What does this opening want here?</p>}
          </div>
        )}

        {finished && (
          <div className="study-note plan">
            <div className="study-label">Line complete — your plan from here</div>
            <p>{sline.plan}</p>
          </div>
        )}

        <div className="controls">
          {!finished ? (
            <>
              {!ideaHint ? (
                <button onClick={() => setIdeaHint(true)} disabled={!myTurn}>Hint: the idea</button>
              ) : (
                <button onClick={solver.showHint} disabled={!myTurn}>Hint: show the piece</button>
              )}
              <button className="ghost" onClick={solver.showSolution}>Show the line</button>
            </>
          ) : (
            <button className="primary" onClick={next}>{idx + 1 >= total ? "Finish" : "Next line"} »</button>
          )}
        </div>
      </div>
    </div>
  );
}
