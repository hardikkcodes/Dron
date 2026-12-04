import { useEffect, useState } from "react";
import { getCourse, isPreparing, type Course, type ModuleInfo, type Preparing as PreparingData } from "../api";
import Loader, { ErrorState } from "../components/Loader";
import Preparing from "../components/Preparing";
import Icon from "../components/Icon";
import WeekBox from "../components/WeekBox";
import { LEVEL_CLASS } from "../rank";
import UnitPath from "../components/UnitPath";

interface Props {
  onPractice: (m: ModuleInfo) => void;
  onOpenUnit: (id: string) => void;
  onModels: () => void;
  onTheory: () => void;
  onAssess: () => void;
  onLibrary: (which: "openings" | "endgames") => void;
  onLessons: () => void;
  onTool: (t: "puzzles" | "play") => void;
}

/** The course: 8 levels of units across six tracks, this week's plan, and why each unit is there. */
export default function Learn({ onPractice, onOpenUnit, onModels, onTheory, onAssess, onLibrary, onLessons, onTool }: Props) {
  const [s, setS] = useState<Course | null>(null);
  const [open, setOpen] = useState<ModuleInfo | null>(null);
  const [lvIdx, setLvIdx] = useState<number | null>(null);
  const [prep, setPrep] = useState<PreparingData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    setError(null);
    getCourse()
      .then((x) => {
        if (isPreparing(x)) {
          setPrep(x);
          return;
        }
        setPrep(null);
        setS(x);
        setLvIdx((i) => i ?? x.current_level);
      })
      .catch((e) => setError(String(e.message ?? e)));
  }, [nonce]);

  if (error) return <ErrorState message={error} onRetry={() => setNonce((n) => n + 1)} />;
  if (prep) {
    return <Preparing initial={prep.readiness} onReady={() => setNonce((n) => n + 1)}
      onTool={(t) => (t === "lessons" ? onLessons() : onTool(t))} />;
  }
  if (!s || lvIdx === null) return <Loader text="Loading your course…" />;
  const level = s.levels[lvIdx];
  const isCurrent = lvIdx === s.current_level;
  const extra = isCurrent ? s.queue.filter((u) => u.level !== lvIdx) : [];
  const rows = [...extra, ...level.units];
  const TRACK_ORDER = ["tactics", "calculation", "openings", "strategy", "endgames", "competition"] as const;
  const groups = TRACK_ORDER.map((t) => ({ track: t, units: rows.filter((u) => u.track === t) })).filter((g) => g.units.length);
  const real = level.units.filter((u) => !u.soon);
  const mastered = real.filter((u) => u.mastered).length;
  const nextUp = s.queue.filter((u) => !u.mastered).slice(0, 3);

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Course</h1>
          <p>Eight levels, six tracks, one theme a week. Units unlock by mastery, not by the calendar.</p>
        </div>
      </div>

      <WeekBox week={s.week} />

      <section className="card titled">
        <div className="box-title"><span>Levels</span><span className="box-title-side">you're on level {s.current_level + 1}</span></div>
        <div className="level-tabs">
          {s.levels.map((lv, i) => (
            <button key={lv.id} className={`level-tab ${lv.status} ${i === lvIdx ? "sel" : ""}`} onClick={() => setLvIdx(i)}>
              <span className="level-no">{lv.status === "done" ? "✓" : i + 1}</span>
              <span className={`level-name ${LEVEL_CLASS[i]}`}>{lv.title}</span>
              <span className="level-band muted tiny">{lv.lo ? `${lv.lo}–${lv.hi}` : `< ${lv.hi}`}</span>
            </button>
          ))}
        </div>
        <div className="level-head">
          <div>
            <b className={LEVEL_CLASS[lvIdx]}>Level {lvIdx + 1} · {level.title}</b>
            {isCurrent && <span className="pill green" style={{ marginLeft: 8 }}>you are here</span>}
            {level.status === "locked" && <span className="pill grey" style={{ marginLeft: 8 }}>coming up</span>}
            <div className="muted small">{level.blurb} Tactics units here need a {level.target} theme rating.</div>
          </div>
          <span className="num small">{Math.round(level.progress * 100)}%</span>
        </div>
        <div className="bar" style={{ margin: "0 12px 10px" }}><div style={{ width: `${Math.max(2, level.progress * 100)}%` }} /></div>
        {isCurrent && (
          <div className="promo-rule">
            <span><b>Promotion:</b> master all {real.length} units ({mastered} done) — <i>or</i> pass the Level {lvIdx + 1} exam.</span>
            <button className="small-btn" onClick={onAssess}>Exam &amp; assessments »</button>
          </div>
        )}
        {isCurrent && nextUp.length > 0 && (
          <div className="next-up">
            <span className="muted small">Next up for you:</span>
            {nextUp.map((u) => (
              <button key={u.id} className="link small" onClick={() => (u.steps ? onOpenUnit(u.id) : setOpen(u))}>{u.title}</button>
            ))}
          </div>
        )}

        <table className="datatable units-table">
          <thead>
            <tr>
              <th style={{ width: 34 }}>#</th>
              <th>Unit</th>
              <th className="hide-sm" style={{ width: 110 }}>Track</th>
              <th className="hide-sm" style={{ width: 130 }}>Progress</th>
              <th style={{ width: 96 }}>Status</th>
            </tr>
          </thead>
          {groups.map((g) => (
          <tbody key={g.track}>
            <tr className="track-row"><td colSpan={5}>{s.tracks[g.track]} <span className="muted tiny">· {g.units.filter((u) => u.mastered).length}/{g.units.length} mastered</span></td></tr>
            {g.units.map((m, i) => (
              <tr key={`${m.id}-${i}`} className={m.active ? "next" : ""} onClick={() => (m.steps ? onOpenUnit(m.id) : setOpen(m))}>
                <td className="num">{i + 1}</td>
                <td>
                  <div className="step-name">{m.title}</div>
                  <div className="muted tiny">{m.desc}</div>
                  <div className="row wrap" style={{ gap: 4, marginTop: 3 }}>
                    {m.active && <span className="pill gold">this week</span>}
                    {m.gap && <span className="pill red">gap from level {m.level + 1}</span>}
                    {m.preview && <span className="pill blue">preview of level {m.level + 1}</span>}
                    {m.tested_out && <span className="pill grey">tested out</span>}
                    {m.claimed && !m.mastered && <span className="pill grey">quick check</span>}
                    {m.shaky && <span className="pill red">shaky</span>}
                  </div>
                  {m.steps && <UnitPath steps={m.steps} next={m.next_step} compact />}
                </td>
                <td className="hide-sm small">{s.tracks[m.track]}</td>
                <td className="hide-sm">
                  <div className="bar thin" style={{ marginTop: 0 }}><div style={{ width: `${Math.max(3, m.progress * 100)}%` }} /></div>
                  <span className="tiny muted num">{Math.round(m.progress * 100)}%</span>
                </td>
                <td>
                  {m.soon ? <span className="verdict wait">Coming soon</span>
                    : m.mastered ? <span className="verdict ok">Mastered</span>
                    : m.progress > 0 ? <span className="verdict next">In progress</span>
                    : <span className="verdict wait">Not started</span>}
                </td>
              </tr>
            ))}
          </tbody>
          ))}
        </table>
      </section>

      <section className="card titled">
        <div className="box-title"><span>Library</span></div>
        <ul className="link-list">
          <li><button className="link" onClick={() => onLibrary("openings")}>Openings</button> <span className="muted small">— explorer, your repertoire, drills</span></li>
          <li><button className="link" onClick={onTheory}>Opening library</button> <span className="muted small">— every opening you're learning, explained move by move</span></li>
          <li><button className="link" onClick={onModels}>Model games</button> <span className="muted small">— guess the master's moves in classic attacking games</span></li>
          <li><button className="link" onClick={onLessons}>Lessons</button> <span className="muted small">— traps, trades, plans, defence</span></li>
          <li><button className="link" onClick={() => onLibrary("endgames")}>Endgames</button> <span className="muted small">— all lessons and your conversions</span></li>
        </ul>
      </section>

      {open && (
        <div className="modal-backdrop" onClick={() => setOpen(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="spread">
              <h2 style={{ margin: 0, border: "none" }}>{open.title}</h2>
              <button className="ghost icon-btn" onClick={() => setOpen(null)}><Icon name="x" /></button>
            </div>
            <div className="muted small">Level {open.level + 1} · {s.tracks[open.track]}</div>
            <p>{open.desc}</p>
            {open.why.length > 0 && (
              <div className="reason">
                <b>Why this is in your plan:</b> {open.why.join("; ")}.
              </div>
            )}
            <h3>To master it</h3>
            <ul className="checklist">
              {open.checks.map((c) => (
                <li key={c.label} className={c.done ? "done" : ""}>
                  <Icon name={c.done ? "check" : "target"} size={15} /> {c.label}
                </li>
              ))}
            </ul>
            <div className="controls">
              <button className="primary big-btn" onClick={() => { setOpen(null); onPractice(open); }}>
                Practise now »
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
