import { useCallback, useEffect, useState } from "react";
import { getProfile, importGames, listGames, analyzeGame, type GameSummary, type Source } from "../api";

interface Props {
  onOpen: (id: string) => void;
}

const RESULT_LABEL = { win: "Won", loss: "Lost", draw: "Draw", unknown: "—" } as const;

export default function Games({ onOpen }: Props) {
  const [games, setGames] = useState<GameSummary[]>([]);
  const [source, setSource] = useState<Source>("lichess");
  const [usernames, setUsernames] = useState<Record<Source, string>>({ lichess: "", chesscom: "" });
  const [count, setCount] = useState(30);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(() => {
    listGames().then(setGames).catch((e) => setError(String(e.message ?? e)));
  }, []);

  useEffect(() => {
    refresh();
    getProfile()
      .then((p) => {
        setUsernames({ lichess: p.lichess ?? "", chesscom: p.chesscom ?? "" });
        if (!p.lichess && p.chesscom) setSource("chesscom");
      })
      .catch(() => {});
  }, [refresh]);

  // Poll while anything is being analyzed.
  const working = games.some((g) => g.status === "queued" || g.status === "analyzing");
  useEffect(() => {
    if (!working) return;
    const t = window.setInterval(refresh, 2000);
    return () => window.clearInterval(t);
  }, [working, refresh]);

  const doImport = async () => {
    const username = usernames[source].trim();
    if (!username) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const r = await importGames(source, username, count);
      setMessage(`Fetched ${r.fetched} games, ${r.new} new. ${r.queued ? `Analyzing ${r.queued}…` : ""}`);
      refresh();
    } catch (e) {
      setError(String((e as Error).message ?? e));
    } finally {
      setBusy(false);
    }
  };

  const analyzed = games.filter((g) => g.status === "done");
  const avgAcc = analyzed.length
    ? (analyzed.reduce((s, g) => s + (g.accuracy ?? 0), 0) / analyzed.length).toFixed(1)
    : null;

  return (
    <main className="page">
      <div className="page-head"><div><h1>Your games</h1><p>Import from Lichess or Chess.com — every game is analyzed and its mistakes become training.</p></div></div>
      <section className="card">
        <h2 style={{ marginTop: 0 }}>Import your games</h2>
        <div className="row wrap">
          <select value={source} onChange={(e) => setSource(e.target.value as Source)}>
            <option value="lichess">Lichess</option>
            <option value="chesscom">Chess.com</option>
          </select>
          <input
            value={usernames[source]}
            onChange={(e) => setUsernames((u) => ({ ...u, [source]: e.target.value }))}
            placeholder={`${source === "lichess" ? "Lichess" : "Chess.com"} username`}
            onKeyDown={(e) => e.key === "Enter" && doImport()}
          />
          <select value={count} onChange={(e) => setCount(Number(e.target.value))}>
            {[10, 30, 50, 100].map((n) => (
              <option key={n} value={n}>
                Last {n}
              </option>
            ))}
          </select>
          <button className="primary" onClick={doImport} disabled={busy || !usernames[source].trim()}>
            {busy ? "Importing…" : "Import & analyze"}
          </button>
        </div>
        {message && <div className="muted" style={{ marginTop: 8 }}>{message}</div>}
        {error && <div className="error" style={{ marginTop: 8 }}>{error}</div>}
      </section>

      <section>
        <h2>
          Your games <span className="muted">{games.length} total{avgAcc && ` · avg accuracy ${avgAcc}%`}</span>
        </h2>
        {games.length === 0 ? (
          <p className="muted">No games yet — import some above.</p>
        ) : (
          <table className="games">
            <thead>
              <tr>
                <th>Date</th>
                <th>Opponent</th>
                <th>Result</th>
                <th>Opening</th>
                <th>Type</th>
                <th>Accuracy</th>
              </tr>
            </thead>
            <tbody>
              {games.map((g) => {
                const opp = g.user_color === "white" ? g.black : g.white;
                const oppElo = g.user_color === "white" ? g.black_elo : g.white_elo;
                return (
                  <tr key={g.id} onClick={() => g.status === "done" && onOpen(g.id)} className={g.status === "done" ? "clickable" : ""}>
                    <td className="muted">{new Date(g.played_at * 1000).toLocaleDateString()}</td>
                    <td>
                      <span className={`dot ${g.user_color}`} title={`You played ${g.user_color}`} />
                      {opp} {oppElo && <span className="muted">({oppElo})</span>}
                    </td>
                    <td className={`res ${g.user_result}`}>{RESULT_LABEL[g.user_result]}</td>
                    <td className="opening">{g.opening ?? g.eco ?? "—"}</td>
                    <td className="muted">
                      {g.speed} {g.time_control}
                    </td>
                    <td>
                      {g.status === "done" && <b>{g.accuracy ?? "—"}%</b>}
                      {g.status === "analyzing" && (
                        <span className="muted">analyzing {g.progress ? Math.round(g.progress * 100) : 0}%</span>
                      )}
                      {g.status === "queued" && <span className="muted">queued</span>}
                      {(g.status === "new" || g.status === "error") && (
                        <button
                          className="small-btn"
                          onClick={(e) => {
                            e.stopPropagation();
                            analyzeGame(g.id).then(refresh);
                          }}
                        >
                          {g.status === "error" ? "Retry" : "Analyze"}
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>
    </main>
  );
}
