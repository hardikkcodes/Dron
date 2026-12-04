import { useEffect, useMemo, useRef, useState } from "react";
import { Chess } from "chess.js";
import type { Config } from "chessground/config";
import { finishModelGame, getModelGame, judgeGuess, type GuessVerdict, type ModelGame } from "../api";
import Board, { type Key } from "../Board";
import { legalDests, turnColor, uciSquares } from "../chess-utils";
import Loader, { ErrorState } from "../components/Loader";
import { playMoveSound, sounds } from "../sound";

function boardAt(moves: string[], ply: number): Chess {
  const g = new Chess();
  for (const u of moves.slice(0, ply)) g.move({ from: u.slice(0, 2), to: u.slice(2, 4), promotion: u[4] as "q" | undefined });
  return g;
}

/** Guess-the-move through a model game: you play the attacker, Dron grades each guess against the master. */
export default function GuessGame({ gameId, onDone }: { gameId: string; onDone: (r: { solved: number; total: number }) => void }) {
  const [game, setGame] = useState<ModelGame | null>(null);
  const [ply, setPly] = useState(0); // moves already on the board
  const [verdict, setVerdict] = useState<GuessVerdict | null>(null);
  const [credit, setCredit] = useState(0);
  const [guesses, setGuesses] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [final, setFinal] = useState<{ share: number; passed: boolean } | null>(null);
  const [version, setVersion] = useState(0);
  const timer = useRef<number | null>(null);

  useEffect(() => {
    getModelGame(gameId).then((g) => { setGame(g); setPly(g.from_ply); }).catch((e) => setError(String(e.message ?? e)));
    return () => { if (timer.current) window.clearTimeout(timer.current); };
  }, [gameId]);

  const pos = useMemo(() => (game ? boardAt(game.moves, ply) : new Chess()), [game, ply]);
  const total = game ? game.moves.length : 0;
  const myTurn = !!game && ply < total && turnColor(pos) === game.side && !verdict && !busy;

  // Auto-play the opponent's replies.
  useEffect(() => {
    if (!game || verdict || final || ply >= total) return;
    if (turnColor(pos) !== game.side) {
      timer.current = window.setTimeout(() => {
        playMoveSound(game.san[ply]);
        setPly((p) => p + 1);
      }, 700);
    }
  }, [game, ply, pos, verdict, final, total]);

  useEffect(() => {
    if (game && ply >= total && !final && guesses > 0) {
      finishModelGame(game.id, credit, guesses).then((r) => { setFinal(r); sounds.end(); }).catch(() => setFinal({ share: credit / guesses, passed: credit / guesses >= 0.6 }));
    }
  }, [game, ply, total, final, guesses, credit]);

  const onMove = (from: Key, to: Key) => {
    if (!game || !myTurn) return;
    let uci = `${from}${to}`;
    const piece = pos.get(from as never) as { type: string } | null;
    if (piece?.type === "p" && (to[1] === "8" || to[1] === "1")) uci += "q";
    setBusy(true);
    judgeGuess(game.id, ply + 1, uci)
      .then((v) => {
        setVerdict(v);
        setCredit((c) => c + v.credit);
        setGuesses((n) => n + 1);
        v.credit >= 0.75 ? sounds.correct() : sounds.wrong();
      })
      .catch((e) => { setError(String(e.message ?? e)); })
      .finally(() => { setBusy(false); setVersion((x) => x + 1); });
  };

  const config: Config = useMemo(() => {
    const last = ply > 0 && game ? uciSquares(game.moves[ply - 1]) : undefined;
    return {
      fen: pos.fen(), orientation: game?.side ?? "white", turnColor: turnColor(pos), lastMove: last, check: pos.inCheck(),
      movable: { free: false, color: myTurn ? game!.side : undefined, dests: myTurn ? legalDests(pos) : new Map(), showDests: true,
                 events: { after: onMove } },
      highlight: { lastMove: true, check: true },
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pos, myTurn, version, game, ply]);

  if (error) return <ErrorState message={error} />;
  if (!game) return <Loader text="Setting up the model game…" />;

  const next = () => {
    if (!verdict) return;
    playMoveSound(game.san[ply]);
    setVerdict(null);
    setPly((p) => p + 1);
  };
  const note = verdict ? game.notes[String(ply + 1)] : game.notes[String(ply)];
  const share = guesses ? credit / guesses : 0;

  return (
    <div className="layout">
      <div className="board-col"><Board config={config} shapes={verdict ? [{ orig: verdict.master.slice(0, 2) as Key, dest: verdict.master.slice(2, 4) as Key, brush: "green" }] : []} /></div>
      <div className="panel">
        <div className="muted small">{game.white} – {game.black}, {game.event} {game.year} · {game.opening}</div>
        <h2 style={{ margin: "4px 0 6px", border: "none" }}>{game.title}</h2>
        <div className="spread small">
          <span>You play <b>{game.side}</b> · move {Math.floor(ply / 2) + 1}</span>
          <span className="num">{guesses ? `${Math.round(share * 100)}% (${credit.toFixed(2)}/${guesses})` : "—"}</span>
        </div>
        <div className="bar thin" style={{ maxWidth: "none" }}><span style={{ width: `${(ply / total) * 100}%` }} /></div>
        {final ? (
          <>
            <div className={`feedback ${final.passed ? "" : "bad"}`}>
              {Math.round(final.share * 100)}% — {final.passed ? "a master's eye!" : "keep studying this game (goal 60%)."}
            </div>
            <p className="small">{game.summary}</p>
            <div className="controls"><button className="primary" onClick={() => onDone({ solved: Math.round(credit), total: guesses })}>Finish »</button></div>
          </>
        ) : verdict ? (
          <>
            <div className={`feedback ${verdict.credit >= 0.75 ? "" : "bad"}`}>
              {verdict.same ? "You found the master's move!" : `The master played ${verdict.master_san}.`} <span className="small">{!verdict.same && verdict.verdict}</span>
            </div>
            {note && <div className="reason">{note}</div>}
            <div className="controls"><button className="primary" onClick={next}>Continue »</button></div>
          </>
        ) : (
          <>
            <p>{myTurn ? <b>Your move — what would the master play?</b> : busy ? "Checking your move with Stockfish…" : "Opponent to move…"}</p>
            {note && <div className="reason">{note}</div>}
          </>
        )}
      </div>
    </div>
  );
}
