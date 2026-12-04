import { useEffect, useState } from "react";
import { getUnit, practiceModule, unitSession, type Session, type UnitDetail } from "../api";
import Icon from "../components/Icon";
import Loader, { ErrorState } from "../components/Loader";
import UnitPath from "../components/UnitPath";
import { LEVEL_CLASS } from "../rank";

const NEXT_LABEL: Record<string, string> = {
  learn: "Start the lesson", guided: "Guided practice", drill: "Drill at your level", mix: "Mixed recognition set",
  test: "Take the unit test", use: "Play a game and use it", remember: "Take the retention check", refresher: "Take the refresher",
};

/** One unit as a mini-course: why it's in your plan, its seven steps, and one Continue button. */
export default function UnitPage({ unitId, onStart, onStudy }: { unitId: string; onStart: (s: Session) => void; onStudy?: (id: string) => void }) {
  const [u, setU] = useState<UnitDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getUnit(unitId).then(setU).catch((e) => setError(String(e.message ?? e)));
  }, [unitId]);

  if (error) return <ErrorState message={error} />;
  if (!u) return <Loader text="Opening the unit…" />;

  const start = (p: Promise<Session>) => {
    setBusy(true);
    p.then(onStart).catch((e) => setError(String(e.message ?? e))).finally(() => setBusy(false));
  };
  const path = u.steps;
  const nextKey = u.next_step ?? (u.mastered ? "drill" : null);

  return (
    <div className="page">
      <section className="card blog-entry">
        <div className="muted small">
          <span className={LEVEL_CLASS[u.level]}>Level {u.level + 1} · {u.level_title}</span> · {u.track_title}
        </div>
        <h1 className="blog-title">{u.title}</h1>
        <p className="blog-body" style={{ marginTop: 8 }}>{u.desc}</p>
        <div className="row wrap" style={{ gap: 4 }}>
          {u.mastered && !u.shaky && <span className="pill green">mastered</span>}
          {u.shaky && <span className="pill red">shaky</span>}
          {u.active && <span className="pill gold">this week</span>}
          {u.gap && <span className="pill red">gap from level {u.level + 1}</span>}
          {u.tested_out && <span className="pill grey">tested out</span>}
        </div>
      </section>

      {u.shaky && <div className="reason">{u.shaky_detail}</div>}
      {u.why.length > 0 && (
        <section className="card titled">
          <div className="box-title"><span>Why it's in your plan</span></div>
          <ul className="link-list">{u.why.map((w) => <li key={w}>{w[0].toUpperCase() + w.slice(1)}</li>)}</ul>
        </section>
      )}

      {u.lines && u.lines.length > 0 && (
        <section className="card titled">
          <div className="box-title"><span>Your lines ({u.color})</span>
            {onStudy && <button className="small-btn" onClick={() => onStudy(u.id)}>Study the theory, move by move »</button>}</div>
          <table className="datatable">
            <tbody>
              {u.lines.map((l) => (
                <tr key={l.name}>
                  <td style={{ width: 170 }}><b>{l.name}</b></td>
                  <td className="movetext" style={{ margin: 0, border: "none", background: "none" }}>{l.san}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {path ? (
        <section className="card titled">
          <div className="box-title"><span>Your path</span><span className="box-title-side">{Math.round(u.progress * 100)}%</span></div>
          <UnitPath steps={path} next={u.next_step} />
          <table className="datatable" style={{ marginTop: 10 }}>
            <tbody>
              {path.map((s, k) => (
                <tr key={s.key} className={u.next_step === s.key ? "next" : ""}>
                  <td className="num" style={{ width: 30 }}>{k + 1}</td>
                  <td style={{ width: 110 }}><b>{s.label}</b></td>
                  <td className="small">{s.detail}</td>
                  <td style={{ width: 90 }}>
                    {s.status === "done" ? <span className="verdict ok">Done</span>
                      : s.status === "skipped" ? <span className="verdict wait">Tested out</span>
                      : s.status === "na" ? <span className="verdict wait">—</span>
                      : s.status === "locked" ? <span className="verdict wait">Later</span>
                      : u.next_step === s.key ? <span className="verdict next">Next</span> : <span className="verdict wait">To do</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="box-foot" style={{ gap: 8, flexWrap: "wrap" }}>
            {u.can_test_out && u.next_step !== "test" && (
              <button disabled={busy} onClick={() => start(unitSession(u.id, "test"))}>I know this — test me</button>
            )}
            {nextKey && (
              <button className="primary big-btn" disabled={busy} onClick={() => start(unitSession(u.id))}>
                {u.mastered && !u.shaky ? "Keep it sharp" : NEXT_LABEL[nextKey] ?? "Continue"} »
              </button>
            )}
            {!nextKey && <span className="muted small">Everything that's open is done — the next step unlocks later.</span>}
          </div>
        </section>
      ) : (
        <section className="card titled">
          <div className="box-title"><span>To master it</span><span className="box-title-side">{Math.round(u.progress * 100)}%</span></div>
          <ul className="checklist">
            {u.checks.map((c) => (
              <li key={c.label} className={c.done ? "done" : ""}><Icon name={c.done ? "check" : "target"} size={15} /> {c.label}</li>
            ))}
          </ul>
          <div className="box-foot">
            <button className="primary big-btn" disabled={busy} onClick={() => start(practiceModule(u.id))}>Practise now »</button>
          </div>
        </section>
      )}
    </div>
  );
}
