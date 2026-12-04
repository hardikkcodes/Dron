import { useEffect, useState } from "react";
import { TIME_CONTROLS, getTournament, newTournament, tournamentNext, type Tournament as T } from "../api";
import Loader, { ErrorState } from "../components/Loader";

/** A 5-round tournament against Dron's bots: Swiss-style pairings, your time control, a report at the end. */
export default function Tournament({ onPlay, onOpenGame }: { onPlay: () => void; onOpenGame: (id: string) => void }) {
  const [t, setT] = useState<T | null>(null);
  const [history, setHistory] = useState<T[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [tc, setTc] = useState("15+10");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () =>
    getTournament().then((r) => { setT(r.tournament); setHistory(r.history); setLoaded(true); }).catch((e) => setError(String(e.message ?? e)));
  useEffect(() => { void load(); }, []);

  if (error) return <ErrorState message={error} onRetry={() => { setError(null); void load(); }} />;
  if (!loaded) return <Loader />;

  const start = () => {
    setBusy(true);
    newTournament(tc).then(setT).catch((e) => setError(String(e.message ?? e))).finally(() => setBusy(false));
  };
  const playNext = () => {
    if (!t) return;
    setBusy(true);
    tournamentNext(t.id).then(() => onPlay()).catch((e) => setError(String(e.message ?? e))).finally(() => setBusy(false));
  };
  const running = t && t.status === "running";

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Tournament</h1>
          <p>Five rounds against Dron's bots at your time control. Win and the next opponent gets stronger — like a Swiss.</p>
        </div>
      </div>

      {running ? (
        <section className="card titled">
          <div className="box-title"><span>Tournament #{t.id} · {t.tc}</span><span className="box-title-side">{t.points}/{t.played} points</span></div>
          <RoundsTable t={t} onOpenGame={onOpenGame} />
          <div className="box-foot">
            <button className="primary big-btn" disabled={busy} onClick={playNext}>Play round {t.next_round} »</button>
          </div>
        </section>
      ) : (
        <section className="card titled">
          <div className="box-title"><span>New tournament</span></div>
          <p className="small">Pick the time control of your next real event. Each game is analysed afterwards, and the report shows your
            performance rating, accuracy per round, time use and where games turned.</p>
          <div className="seg small-seg" style={{ margin: "0 12px" }}>
            {TIME_CONTROLS.map((x) => <button key={x} className={tc === x ? "on" : ""} onClick={() => setTc(x)}>{x}</button>)}
          </div>
          <div className="box-foot"><button className="primary big-btn" disabled={busy} onClick={start}>Start a 5-round tournament »</button></div>
        </section>
      )}

      {t && t.report && (
        <section className="card titled">
          <div className="box-title"><span>Report: tournament #{t.id}</span>
            <span className="box-title-side">performance {t.report.performance ?? "—"}</span></div>
          <ul className="link-list">{t.report.lines.map((l) => <li key={l}>{l}</li>)}</ul>
          <RoundsTable t={t} onOpenGame={onOpenGame} />
        </section>
      )}

      {history.length > 1 && (
        <section className="card titled">
          <div className="box-title"><span>Past tournaments</span></div>
          <table className="datatable">
            <thead><tr><th>#</th><th>Time control</th><th>Score</th><th>Performance</th></tr></thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id}><td>{h.id}</td><td>{h.tc}</td><td>{h.points}/{h.played}</td><td>{h.report?.performance ?? "—"}</td></tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}

function RoundsTable({ t, onOpenGame }: { t: T; onOpenGame: (id: string) => void }) {
  const rep = t.report?.rounds ?? [];
  return (
    <table className="datatable">
      <thead><tr><th>Round</th><th>Colour</th><th>Opponent</th><th>Result</th><th className="hide-sm">Accuracy</th><th></th></tr></thead>
      <tbody>
        {t.rounds.map((r) => {
          const x = rep.find((y) => y.round === r.round);
          const won = r.score === 1, lost = r.score === 0;
          return (
            <tr key={r.round} className={r.round === t.next_round && t.status === "running" ? "next" : ""}>
              <td>{r.round}</td>
              <td>{r.color}</td>
              <td>{r.bot_rating ? `Bot ${r.bot_rating}` : "—"}</td>
              <td>{r.score === null ? <span className="verdict wait">—</span>
                : <span className={`verdict ${won ? "ok" : lost ? "" : "wait"}`} style={lost ? { color: "var(--red)" } : undefined}>
                    {won ? "Win" : lost ? "Loss" : "Draw"}</span>}</td>
              <td className="hide-sm">{x?.accuracy != null ? `${x.accuracy}%` : "—"}</td>
              <td>{r.play_id && r.score !== null && <button className="link small" onClick={() => onOpenGame(`local:${r.play_id}`)}>review</button>}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
