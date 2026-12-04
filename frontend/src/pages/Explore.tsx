import { useEffect, useMemo, useState } from "react";
import { Chess, type Square } from "chess.js";
import type { Config } from "chessground/config";
import Board, { type Key } from "../Board";
import EvalBar from "../components/EvalBar";
import { analyze, formatScore, whiteShare, type Analysis } from "../api";
import { legalDests, turnColor, uciArrow } from "../chess-utils";

/** Free analysis board: play any moves, see the engine's top lines. */
export default function Explore() {
  const [fens, setFens] = useState<string[]>([new Chess().fen()]);
  const [lastMove, setLastMove] = useState<[Key, Key] | undefined>();
  const [orientation, setOrientation] = useState<"white" | "black">("white");
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [fenInput, setFenInput] = useState("");

  const fen = fens[fens.length - 1];
  const game = useMemo(() => new Chess(fen), [fen]);
  const turn = turnColor(game);

  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true);
    setError(null);
    analyze(fen, 18, 3, ctrl.signal)
      .then(setAnalysis)
      .catch((e) => {
        if (e.name !== "AbortError") setError(String(e.message ?? e));
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    return () => ctrl.abort();
  }, [fen]);

  const onMove = (from: Key, to: Key) => {
    const next = new Chess(fen);
    try {
      next.move({ from: from as Square, to: to as Square, promotion: "q" });
    } catch {
      return;
    }
    setLastMove([from, to]);
    setFens((f) => [...f, next.fen()]);
  };

  const config: Config = useMemo(
    () => ({
      fen,
      orientation,
      turnColor: turn,
      lastMove,
      check: game.inCheck(),
      movable: { free: false, color: turn, dests: legalDests(game), showDests: true, events: { after: onMove } },
      highlight: { lastMove: true, check: true },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fen, orientation, lastMove],
  );

  const best = analysis?.fen === game.fen() ? analysis.lines[0] : undefined;
  const status = game.isCheckmate()
    ? `Checkmate — ${turn === "white" ? "Black" : "White"} wins`
    : game.isDraw()
      ? "Draw"
      : `${turn === "white" ? "White" : "Black"} to move`;

  const loadFen = () => {
    try {
      const g = new Chess(fenInput.trim());
      setFens([g.fen()]);
      setLastMove(undefined);
      setFenInput("");
    } catch {
      setError("That FEN isn't valid.");
    }
  };

  return (
    <main className="layout">
      <div className="board-wrap">
        <EvalBar share={whiteShare(best)} orientation={orientation} label={best ? formatScore(best) : ""} />
        <Board config={config} shapes={uciArrow(best?.move_uci)} />
      </div>

      <aside className="panel">
        <div className="status">{status}</div>
        <div className="controls">
          <button
            onClick={() => {
              setFens((f) => (f.length > 1 ? f.slice(0, -1) : f));
              setLastMove(undefined);
            }}
            disabled={fens.length < 2}
          >
            Undo
          </button>
          <button
            onClick={() => {
              setFens([new Chess().fen()]);
              setLastMove(undefined);
            }}
          >
            Reset
          </button>
          <button onClick={() => setOrientation((o) => (o === "white" ? "black" : "white"))}>Flip</button>
        </div>

        <h2>
          Engine {analysis && <span className="muted">depth {analysis.depth}</span>}
          {loading && <span className="muted"> · thinking…</span>}
        </h2>
        {error && <div className="error">{error}</div>}
        <ol className="lines">
          {analysis?.lines.map((l) => (
            <li key={l.move_uci}>
              <span className="score">{formatScore(l)}</span>
              <span className="pv">{l.pv_san}</span>
            </li>
          ))}
        </ol>

        <h2>Position</h2>
        <code className="fen">{fen}</code>
        <div className="row" style={{ marginTop: 8 }}>
          <input
            value={fenInput}
            onChange={(e) => setFenInput(e.target.value)}
            placeholder="Paste a FEN to load it"
            onKeyDown={(e) => e.key === "Enter" && loadFen()}
          />
          <button onClick={loadFen} disabled={!fenInput.trim()}>
            Load
          </button>
        </div>
      </aside>
    </main>
  );
}
