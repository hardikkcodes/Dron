import { useCallback, useEffect, useState } from "react";
import { getToday, isPreparing, promotionSeen, rebuildSession, type ModuleInfo, type Preparing as PreparingData, type Today as TodayData } from "../api";
import Loader, { ErrorState, SkeletonCard } from "../components/Loader";
import Preparing from "../components/Preparing";
import Avatar from "../components/Avatar";
import { LEVEL_CLASS, rankOf } from "../rank";
import { useUser } from "../user";
import WeekBox from "../components/WeekBox";
import Icon from "../components/Icon";

interface Props {
  onStart: (t: TodayData) => void;
  onOpenLearn: () => void;
  onOpenUnit: (id: string) => void;
  onTool: (t: "puzzles" | "play" | "lessons" | "assess" | "tournament") => void;
  refreshKey?: number;
}

const STEP_ICON: Record<string, string> = {
  puzzles: "puzzle", review: "review", endgame: "crown", drill: "book", build: "book", play: "robot", lesson: "bulb",
};

function greeting(): string {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

/** The one screen you need: what the coach says, and a single button to start. */
export default function Today({ onStart, onOpenLearn, onOpenUnit, onTool, refreshKey }: Props) {
  const [t, setT] = useState<TodayData | null>(null);
  const [prep, setPrep] = useState<PreparingData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  const user = useUser();
  const [promoSeen, setPromoSeen] = useState(false);

  const load = useCallback(() => {
    setError(null);
    getToday()
      .then((x) => {
        if (isPreparing(x)) {
          setPrep(x);
          setT(null);
        } else {
          setPrep(null);
          setT(x);
        }
      })
      .catch((e) => setError(String(e.message ?? e)));
  }, []);
  useEffect(load, [load, refreshKey, nonce]);

  if (error) return <ErrorState message={error} onRetry={() => setNonce((n) => n + 1)} />;
  if (prep) return <Preparing initial={prep.readiness} onReady={() => setNonce((n) => n + 1)} onTool={onTool} />;
  if (!t) {
    return (
      <div className="today">
        <Loader text="Dron is preparing today's session…" />
        <SkeletonCard lines={4} />
        <SkeletonCard lines={2} />
      </div>
    );
  }

  const steps = t.session.steps;
  const left = steps.filter((s) => !s.done);
  const minutes = left.reduce((a, s) => a + s.minutes, 0);
  const started = left.length < steps.length;
  const name = user?.name || t.user?.name;
  const rank = rankOf(t.play_rating);
  const today = new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" });

  return (
    <div className="cf-layout">
      <div className="cf-main">
        <article className="card blog-entry">
          <h1 className="blog-title">{greeting()}{name ? `, ${name.split(" ")[0]}` : ""}!</h1>
          <div className="blog-byline">
            By <span className="r-gm">Dron</span>, {today}
            {t.message.source === "ai" && <span className="pill blue" style={{ marginLeft: 8 }}>AI</span>}
          </div>
          <div className="blog-body">{t.message.text}</div>
        </article>

        {t.promotion && !promoSeen && (
          <section className="card promotion">
            <div className="promo-badge">★</div>
            <div className="grow">
              <b>Promoted to Level {t.promotion.to + 1} · {t.promotion.title}!</b>
              <div className="small">You passed the Level {t.promotion.from + 1} exam. New units are open in the Course.</div>
            </div>
            <button className="small-btn" onClick={() => { setPromoSeen(true); void promotionSeen(); }}>Nice!</button>
          </section>
        )}

        {t.week && <WeekBox week={t.week} compact onOpenCourse={onOpenLearn} />}

        {t.letter?.lines?.length > 0 && (
          <section className="card titled letter">
            <div className="box-title"><span>Dron's letter for this week</span></div>
            {t.letter.lines.map((l) => <p key={l} className="small" style={{ margin: "0 12px 6px" }}>{l}</p>)}
          </section>
        )}

        <section className="card titled">
          <div className="box-title">
            <span>{t.session.day_title ? `${t.session.day_title}` : left.length && started ? "Continue your session" : "Today's session"}</span>
            {left.length > 0 && <span className="box-title-side">{left.length} step{left.length !== 1 && "s"} · ~{minutes} min</span>}
          </div>
          {t.session.day_blurb && <p className="small muted" style={{ marginTop: 0 }}>{t.session.day_blurb}</p>}
          {!t.session.day_type && !t.session.ephemeral && (
            <div className="reason" style={{ marginTop: 0, marginBottom: 10 }}>
              Your weekly course is ready — today would be <b>{t.week.title}</b>. This session was planned the old way.{" "}
              <button className="link" onClick={() => rebuildSession().then(() => setNonce((n) => n + 1))}>Switch to the course plan »</button>
            </div>
          )}
          {left.length ? (
            <>
              <table className="datatable">
                <thead>
                  <tr><th style={{ width: 36 }}>#</th><th>Step</th><th className="hide-sm">Time</th><th style={{ width: 96 }}>Status</th></tr>
                </thead>
                <tbody>
                  {steps.map((s, i) => (
                    <tr key={s.id} className={s.done ? "done" : s === left[0] ? "next" : ""}>
                      <td className="num">{i + 1}</td>
                      <td>
                        <div className="step-name"><Icon name={STEP_ICON[s.kind]} size={14} /> {s.title}
                          {s.block === "extra" && <span className="pill grey" style={{ marginLeft: 4 }}>optional</span>}</div>
                        <div className="muted tiny">{s.subtitle}</div>
                      </td>
                      <td className="num hide-sm">{s.minutes} min</td>
                      <td>
                        {s.done ? <span className="verdict ok">Done</span>
                          : s === left[0] ? <span className="verdict next">Up next</span>
                          : <span className="verdict wait">Waiting</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="box-foot">
                <button className="primary big-btn" onClick={() => onStart(t)}>
                  {started ? "Continue" : "Start session"} »
                </button>
              </div>
            </>
          ) : (
            <div className="empty" style={{ padding: 16 }}>
              <div className="big">🏁</div>
              <div className="session-label">Today's session is done</div>
              <p className="muted small">Rest is part of training. Want more?</p>
              <button onClick={() => rebuildSession().then(() => setNonce((n) => n + 1))}>Build an extra session</button>
            </div>
          )}
        </section>

        {t.active.length > 0 && (
          <section className="card titled">
            <div className="box-title">
              <span>This week's units</span>
              <button className="link small" onClick={onOpenLearn}>Course »</button>
            </div>
            <div className="grid cols-2">
              {t.active.map((m) => <ModuleMini key={m.id} m={m} onClick={() => (m.steps ? onOpenUnit(m.id) : onOpenLearn())} />)}
            </div>
          </section>
        )}
      </div>

      <aside className="cf-side">
        <section className="card titled side-user">
          <div className="box-title"><span className={rank.cls}>{name || "You"}</span></div>
          <div className="side-user-body">
            <div>
              <div className={`rank-title small ${rank.cls}`}>{rank.title}</div>
              <ul className="profile-rows">
                <li>Playing: <b className={rank.cls}>{t.play_rating}</b></li>
                <li>Puzzles: <b className={rankOf(t.rating).cls}>{t.rating}</b></li>
                <li>Level: <b className={LEVEL_CLASS[t.level.index]}>{t.level.index + 1} · {t.level.title}</b> ({Math.round(t.level.progress * 100)}%)</li>
              </ul>
            </div>
            <Avatar user={user ?? t.user} size={64} />
          </div>
          <div className="bar thin"><div style={{ width: `${Math.max(3, t.level.progress * 100)}%` }} /></div>
        </section>

        <section className="card titled">
          <div className="box-title"><span>Streak</span></div>
          <div className="counter-row">
            <Odometer value={t.streak} />
            <span className="small">day{t.streak === 1 ? "" : "s"} in a row <Icon name="flame" size={14} /></span>
          </div>
          <div className="counter-row">
            <Odometer value={t.games} />
            <span className="small">games analyzed</span>
          </div>
        </section>

        <section className="card titled">
          <div className="box-title"><span>Quick links</span></div>
          <ul className="link-list">
            <li><button className="link" onClick={() => onTool("puzzles")}>Solve puzzles</button></li>
            <li><button className="link" onClick={() => onTool("play")}>Play Dron</button></li>
            <li><button className="link" onClick={() => onTool("lessons")}>Lessons library</button></li>
            <li><button className="link" onClick={onOpenLearn}>Your course</button></li>
            <li><button className="link" onClick={() => onTool("assess")}>Dron Round &amp; assessments</button></li>
            <li><button className="link" onClick={() => onTool("tournament")}>Tournament</button></li>
          </ul>
        </section>

        <div className="side-note tiny muted">
          AI coach: {t.ai.available ? `on (${t.ai.model})` : "built-in explainer"}
        </div>
      </aside>
    </div>
  );
}

/** A 90s hit-counter style number. */
function Odometer({ value, digits = 5 }: { value: number; digits?: number }) {
  return (
    <span className="odometer" aria-label={String(value)}>
      {String(Math.max(0, value)).padStart(digits, "0").split("").map((d, i) => <span key={i}>{d}</span>)}
    </span>
  );
}

export function ModuleMini({ m, onClick }: { m: ModuleInfo; onClick?: () => void }) {
  return (
    <button className="module-mini" onClick={onClick}>
      <div className="spread">
        <span className="task-title">{m.title}</span>
        <span className="muted small num">{Math.round(m.progress * 100)}%</span>
      </div>
      <div className="bar"><div style={{ width: `${Math.max(3, m.progress * 100)}%` }} /></div>
      {m.steps && m.next_step && (
        <div className="tiny"><b>Next:</b> {m.steps.find((s) => s.key === m.next_step)?.label ?? "Refresher"}</div>
      )}
      {m.why[0] && <div className="muted tiny">Because {m.why[0]}</div>}
    </button>
  );
}
