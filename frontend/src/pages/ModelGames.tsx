import { useEffect, useState } from "react";
import { listModelGames, type ModelGameInfo } from "../api";
import Loader, { ErrorState } from "../components/Loader";
import GuessGame from "./GuessGame";

/** The model-games library: classic attacking games to study with guess-the-move. */
export default function ModelGames() {
  const [games, setGames] = useState<ModelGameInfo[] | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    listModelGames().then(setGames).catch((e) => setError(String(e.message ?? e)));
  }, [nonce]);

  if (open) return <GuessGame key={open} gameId={open} onDone={() => { setOpen(null); setNonce((n) => n + 1); }} />;
  if (error) return <ErrorState message={error} />;
  if (!games) return <Loader />;

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Model games</h1>
          <p>Classic attacking games. You play the attacker's moves; Stockfish grades every guess against the master's.</p>
        </div>
      </div>
      <table className="datatable">
        <thead><tr><th>Game</th><th className="hide-sm">Opening</th><th style={{ width: 80 }}>You play</th><th style={{ width: 90 }}>Best</th></tr></thead>
        <tbody>
          {games.map((g) => (
            <tr key={g.id} onClick={() => setOpen(g.id)} style={{ cursor: "pointer" }}>
              <td>
                <div className="step-name">{g.title}</div>
                <div className="muted tiny">{g.white} – {g.black}, {g.event} {g.year} · {g.themes.join(", ")}</div>
              </td>
              <td className="hide-sm small">{g.opening}</td>
              <td className="small">{g.side}</td>
              <td>{g.plays ? <span className={`verdict ${g.best >= 0.6 ? "ok" : "next"}`}>{Math.round(g.best * 100)}%</span> : <span className="verdict wait">—</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
