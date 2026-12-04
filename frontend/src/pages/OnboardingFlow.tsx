import Loader from "../components/Loader";
import { useEffect, useMemo, useState } from "react";
import { MiniBoard } from "../Board";
import {
  checkAccount,
  completeOnboarding,
  getCatalog,
  getSummary,
  onboardingStatus,
  saveAssessment,
  startImport,
  type AssessmentData,
  type Catalog,
  type CoachProfile,
  type OnboardingStatus,
  type OnboardingSummary,
  type PlatformRatings,
} from "../api";
import Icon from "../components/Icon";
import ProfileForm from "../components/ProfileForm";

const STEPS = ["Welcome", "Accounts", "Your games", "Openings", "Endgames", "Tactics", "Concepts", "Struggles", "Goals", "Your plan"];
const STORE = "ct.onboarding";

function load<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(`${STORE}.${key}`);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}
function save(key: string, value: unknown): void {
  try {
    localStorage.setItem(`${STORE}.${key}`, JSON.stringify(value));
  } catch {
    /* ignore */
  }
}

const LABEL: Record<string, string> = {
  bullet: "Bullet", blitz: "Blitz", rapid: "Rapid", classical: "Classical", correspondence: "Correspondence",
  daily: "Daily", puzzle: "Puzzles",
};

function Ratings({ r }: { r: PlatformRatings }) {
  const entries = Object.entries(r.ratings);
  if (!entries.length) return <div className="muted small">No rated games yet.</div>;
  return (
    <div className="rating-chips">
      {entries.map(([k, v]) => (
        <div key={k} className="rating-chip">
          <div className="num" style={{ fontWeight: 750, fontSize: "1.15rem" }}>{v.rating ?? "—"}{v.provisional ? "?" : ""}</div>
          <div className="muted tiny">{LABEL[k] ?? k}{v.games ? ` · ${v.games} games` : ""}</div>
        </div>
      ))}
    </div>
  );
}

/** First-run onboarding: accounts → import & analyze everything → what you know → struggles → goals → plan. */
export default function OnboardingFlow({ onDone }: { onDone: (p: CoachProfile) => void }) {
  const [step, setStep] = useState<number>(() => load("step", 0));
  const [accounts, setAccounts] = useState<{ lichess: string; chesscom: string }>(() => load("accounts", { lichess: "", chesscom: "" }));
  const [checked, setChecked] = useState<Record<string, PlatformRatings>>({});
  const [checking, setChecking] = useState<string | null>(null);
  const [status, setStatus] = useState<OnboardingStatus | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [a, setA] = useState<AssessmentData>(() => load("assessment", {}));
  const [profile, setProfile] = useState<CoachProfile>(() => load("profile", {
    onboarded: false, level: "intermediate", target_rating: null, minutes: 45, focus: ["tactics", "endgames"], time_control: "rapid",
    days_per_week: 5, format: null, goal_date: null, event_name: null, event_date: null,
  }));
  const [summary, setSummary] = useState<OnboardingSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [building, setBuilding] = useState(false);

  useEffect(() => save("step", step), [step]);
  useEffect(() => save("accounts", accounts), [accounts]);
  useEffect(() => save("assessment", a), [a]);
  useEffect(() => save("profile", profile), [profile]);
  useEffect(() => {
    getCatalog().then(setCatalog).catch(() => {});
    onboardingStatus().then(setStatus).catch(() => {});
  }, []);
  // Live progress while importing/analyzing.
  useEffect(() => {
    if (step < 2) return;
    const t = window.setInterval(() => onboardingStatus().then(setStatus).catch(() => {}), 3000);
    return () => window.clearInterval(t);
  }, [step]);
  useEffect(() => {
    if (step === STEPS.length - 1) getSummary().then(setSummary).catch(() => {});
  }, [step]);

  const go = (n: number) => {
    setError(null);
    setStep(n);
    window.scrollTo({ top: 0 });
  };
  const persistAssessment = (next: AssessmentData) => {
    setA(next);
    saveAssessment(next).catch(() => {});
  };
  const toggle = (key: keyof AssessmentData, value: string) => {
    const list = (a[key] as string[] | undefined) ?? [];
    const next = list.includes(value) ? list.filter((x) => x !== value) : [...list, value];
    setA({ ...a, [key]: next });
  };

  const check = async (source: "lichess" | "chesscom") => {
    const name = accounts[source].trim();
    if (!name) return;
    setChecking(source);
    try {
      setChecked((c) => ({ ...c, [source]: c[source] }));
      const r = await checkAccount(source, name);
      setChecked((c) => ({ ...c, [source]: r }));
    } finally {
      setChecking(null);
    }
  };
  const validAccounts = (["lichess", "chesscom"] as const).filter((s) => checked[s]?.ok);

  const beginImport = async () => {
    setError(null);
    try {
      const payload: { lichess?: string; chesscom?: string } = {};
      for (const s of validAccounts) payload[s] = checked[s].username;
      setStatus(await startImport(payload));
      go(2);
    } catch (e) {
      setError(String((e as Error).message ?? e));
    }
  };

  const finish = async () => {
    setBuilding(true);
    try {
      const r = await completeOnboarding(profile);
      try {
        Object.keys(localStorage).filter((k) => k.startsWith(STORE)).forEach((k) => localStorage.removeItem(k));
      } catch {
        /* ignore */
      }
      onDone(r.profile);
    } catch (e) {
      setError(String((e as Error).message ?? e));
      setBuilding(false);
    }
  };

  const importing = status?.import.running;
  const imp = status?.import.platforms ?? {};
  const an = status?.analysis;
  const pct = an && an.total ? Math.round((an.done / an.total) * 100) : 0;

  const opening = (side: "white" | "black") => catalog?.openings.filter((o) => o.side === side) ?? [];
  const openingState = (id: string) =>
    a.openings_play?.includes(id) ? "play" : a.openings_know?.includes(id) ? "know" : "none";
  const cycleOpening = (id: string) => {
    const st = openingState(id);
    const know = (a.openings_know ?? []).filter((x) => x !== id);
    const play = (a.openings_play ?? []).filter((x) => x !== id);
    if (st === "none") know.push(id);
    if (st === "know") play.push(id);
    setA({ ...a, openings_know: know, openings_play: play });
  };

  const footer = (nextLabel: string, onNext: () => void, disabled = false, skip?: () => void) => (
    <div className="ob-foot">
      <button className="ghost" onClick={() => go(Math.max(0, step - 1))} disabled={step === 0}>Back</button>
      <div className="row">
        {skip && <button className="ghost" onClick={skip}>Skip</button>}
        <button className="primary big-btn" onClick={onNext} disabled={disabled}>{nextLabel} <Icon name="arrow" size={18} /></button>
      </div>
    </div>
  );

  const groupedConcepts = useMemo(() => {
    const g: Record<string, Catalog["concepts"]> = {};
    for (const c of catalog?.concepts ?? []) (g[c.group] ??= []).push(c);
    return g;
  }, [catalog]);

  return (
    <div className="ob">
      <div className="ob-top">
        <div className="brand"><div className="brand-mark">द</div><div>Dron<small>your chess guru</small></div></div>
        <div className="ob-progress">
          {STEPS.map((s, i) => <span key={s} className={i < step ? "done" : i === step ? "now" : ""} title={s} />)}
        </div>
        <span className="muted small">{step + 1}/{STEPS.length}</span>
      </div>

      <div className="ob-body">
        {/* ---------------------------------------------------------- welcome */}
        {step === 0 && (
          <section className="ob-card hero-ob">
            <div className="ob-emoji">द</div>
            <h1>Namaste — I'm Dron, your chess guru</h1>
            <p className="ob-lead">
              I'll read <b>every game you've played</b>, look up your ratings, ask what you already know and what
              you find hard — then build a syllabus just for you.
            </p>
            <div className="ob-points">
              <div><Icon name="import" /> Import all your games from Lichess and/or Chess.com</div>
              <div><Icon name="board" /> Analyze each one with Stockfish (keeps running in the background)</div>
              <div><Icon name="bulb" /> A few visual questions about openings, endgames and tactics</div>
              <div><Icon name="target" /> Your personal syllabus, sized to the time you have</div>
            </div>
            {footer("Let's start", () => go(1))}
          </section>
        )}

        {/* --------------------------------------------------------- accounts */}
        {step === 1 && (
          <section className="ob-card">
            <h2>Connect your accounts</h2>
            <p className="muted">At least one is required. Only public game data is read — no passwords.</p>
            {(["lichess", "chesscom"] as const).map((s) => (
              <div key={s} className="account">
                <div className="account-head">
                  <span className={`platform ${s}`}>{s === "lichess" ? "Lichess" : "Chess.com"}</span>
                  {checked[s]?.ok && <span className="pill green">✓ found</span>}
                </div>
                <div className="row">
                  <input
                    placeholder={`${s === "lichess" ? "Lichess" : "Chess.com"} username`}
                    value={accounts[s]}
                    onChange={(e) => {
                      setAccounts({ ...accounts, [s]: e.target.value });
                      setChecked((c) => ({ ...c, [s]: undefined as unknown as PlatformRatings }));
                    }}
                    onKeyDown={(e) => e.key === "Enter" && check(s)}
                  />
                  <button onClick={() => check(s)} disabled={!accounts[s].trim() || checking === s}>
                    {checking === s ? "Checking…" : "Check"}
                  </button>
                </div>
                {checked[s] && !checked[s].ok && <div className="error small">{checked[s].error}</div>}
                {checked[s]?.ok && <Ratings r={checked[s]} />}
              </div>
            ))}
            {error && <div className="error">{error}</div>}
            {footer(`Import all my games`, beginImport, validAccounts.length === 0)}
          </section>
        )}

        {/* ------------------------------------------------------ import/analysis */}
        {step === 2 && (
          <section className="ob-card">
            <h2>Reading your games</h2>
            <p className="muted">
              This can take a while — importing is quick, analysis runs Stockfish on every move of every game. It keeps going
              in the background, so carry on with the questions.
            </p>
            {Object.entries(imp).map(([s, st]) => (
              <div key={s} className="account">
                <div className="spread">
                  <span className={`platform ${s}`}>{s === "lichess" ? "Lichess" : "Chess.com"} · {st.username}</span>
                  <span className={`pill ${st.status === "done" ? "green" : st.status === "error" ? "red" : "gold"}`}>
                    {st.status === "done" ? "✓ imported" : st.status === "error" ? "stopped" : "importing…"}
                  </span>
                </div>
                <div className="big num" style={{ marginTop: 6 }}>{st.imported.toLocaleString()} <span className="muted small">games ({st.new} new)</span></div>
                {st.error && <div className="error small">{st.error} — what was downloaded is kept; you can re-import later from Me → Games.</div>}
                {status?.ratings[s] && <Ratings r={status.ratings[s]} />}
              </div>
            ))}
            {an && (
              <div className="account">
                <div className="spread">
                  <b>Analysis</b>
                  <span className="muted small num">{an.done.toLocaleString()} / {an.total.toLocaleString()} games</span>
                </div>
                <div className="bar" style={{ marginTop: 8, height: 10 }}><div style={{ width: `${Math.max(2, pct)}%` }} /></div>
                <div className="muted tiny" style={{ marginTop: 6 }}>
                  {an.done >= an.total ? "All games analyzed." : `About ${an.eta_minutes} min left at the current pace.`}
                </div>
              </div>
            )}
            {footer(importing ? "Continue (import running)" : "Continue", () => go(3))}
          </section>
        )}

        {/* --------------------------------------------------------- openings */}
        {step === 3 && (
          <section className="ob-card wide">
            <h2>Which openings do you know?</h2>
            <p className="muted">Tap once for <b>"I know it"</b>, twice for <b>"I play it"</b> (I'll add it to your repertoire), three times to clear.</p>
            {(["white", "black"] as const).map((side) => (
              <div key={side}>
                <h3>{side === "white" ? "As White" : "As Black"}</h3>
                <div className="pick-grid">
                  {opening(side).map((o) => {
                    const st = openingState(o.id);
                    return (
                      <button key={o.id} className={`pick ${st}`} onClick={() => cycleOpening(o.id)}>
                        <MiniBoard fen={o.fen} orientation={side} />
                        <span className="pick-name">{o.name}</span>
                        <span className="pick-sub">{o.san}</span>
                        {st !== "none" && <span className={`pick-badge ${st}`}>{st === "play" ? "I play it" : "I know it"}</span>}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
            {footer("Next", () => { persistAssessment(a); go(4); })}
          </section>
        )}

        {/* --------------------------------------------------------- endgames */}
        {step === 4 && (
          <section className="ob-card wide">
            <h2>Which endgames can you already play?</h2>
            <p className="muted">Tap the ones you're confident about — you'll get a quick check instead of the full lesson.</p>
            <div className="pick-grid">
              {catalog?.endgames.map((e) => {
                const on = a.endgames_known?.includes(e.id);
                return (
                  <button key={e.id} className={`pick ${on ? "know" : "none"}`} onClick={() => toggle("endgames_known", e.id)}>
                    <MiniBoard fen={e.fen} orientation={e.orientation} />
                    <span className="pick-name">{e.title}</span>
                    <span className="pick-sub">{e.goal === "win" ? "Win it" : "Hold the draw"}</span>
                    {on && <span className="pick-badge know">I know it</span>}
                  </button>
                );
              })}
            </div>
            {footer("Next", () => { persistAssessment(a); go(5); })}
          </section>
        )}

        {/* ---------------------------------------------------------- tactics */}
        {step === 5 && (
          <section className="ob-card wide">
            <h2>Which tactics do you recognize?</h2>
            <p className="muted">Each diagram shows the motif with the winning move marked. Tap the ones you'd spot in your own games.</p>
            <div className="pick-grid">
              {catalog?.tactics.filter((t) => t.fen).map((t) => {
                const on = a.tactics_known?.includes(t.key);
                return (
                  <button key={t.key} className={`pick ${on ? "know" : "none"}`} onClick={() => toggle("tactics_known", t.key)}>
                    <MiniBoard fen={t.fen!} orientation={t.orientation} arrow={t.arrow} />
                    <span className="pick-name">{t.name}</span>
                    {on && <span className="pick-badge know">I know it</span>}
                  </button>
                );
              })}
            </div>
            {footer("Next", () => { persistAssessment(a); go(6); })}
          </section>
        )}

        {/* --------------------------------------------------------- concepts */}
        {step === 6 && (
          <section className="ob-card">
            <h2>Which ideas are you comfortable with?</h2>
            <p className="muted">Strategy and technique — tap what you already understand.</p>
            {Object.entries(groupedConcepts).map(([g, items]) => (
              <div key={g}>
                <h3>{g}</h3>
                <div className="chips">
                  {items.map((c) => (
                    <button key={c.key} className={`chip big ${a.concepts_known?.includes(c.key) ? "primary" : ""}`}
                      onClick={() => toggle("concepts_known", c.key)}>
                      {a.concepts_known?.includes(c.key) ? "✓ " : ""}{c.name}
                    </button>
                  ))}
                </div>
              </div>
            ))}
            {footer("Next", () => { persistAssessment(a); go(7); })}
          </section>
        )}

        {/* -------------------------------------------------------- struggles */}
        {step === 7 && (
          <section className="ob-card">
            <h2>What do you struggle with?</h2>
            <p className="muted">Be honest — I'll compare it with what your games say.</p>
            <h3>Which part of the game feels hardest?</h3>
            <div className="phase-picks">
              {(["opening", "middlegame", "endgame"] as const).map((ph) => {
                const on = a.struggle_phases?.includes(ph);
                return (
                  <button key={ph} className={`choice ${on ? "on" : ""}`} onClick={() => toggle("struggle_phases", ph)}>
                    <Icon name={ph === "opening" ? "book" : ph === "middlegame" ? "target" : "crown"} />
                    {ph[0].toUpperCase() + ph.slice(1)}
                  </button>
                );
              })}
            </div>
            <h3>What happens in your games?</h3>
            <div className="chips">
              {catalog?.issues.map((i) => (
                <button key={i.key} className={`chip big ${a.issues?.includes(i.key) ? "primary" : ""}`} onClick={() => toggle("issues", i.key)}>
                  {a.issues?.includes(i.key) ? "✓ " : ""}{i.label}
                </button>
              ))}
            </div>
            <h3>Anything else? <span className="muted small">(optional)</span></h3>
            <textarea
              rows={3}
              placeholder="e.g. I always lose to the London System, I panic when my king is attacked…"
              value={a.notes ?? ""}
              onChange={(e) => setA({ ...a, notes: e.target.value })}
              style={{ width: "100%" }}
            />
            {footer("Next", () => { persistAssessment(a); go(8); })}
          </section>
        )}

        {/* ------------------------------------------------------------ goals */}
        {step === 8 && (
          <section className="ob-card">
            <h2>Your goals and time</h2>
            <ProfileForm value={profile} onChange={setProfile} sections={["level", "minutes", "days", "target", "focus", "time", "format"]} />
            {footer("See what I learned", () => go(9))}
          </section>
        )}

        {/* ------------------------------------------------------------ summary */}
        {step === 9 && (
          <section className="ob-card wide">
            <h2>Here's what I know about you</h2>
            {!summary ? (
              <Loader text="Putting together everything I learned…" />
            ) : (
              <div className="stack">
                <div className="grid cols-2">
                  <div className="card flat">
                    <div className="card-title">Your ratings</div>
                    {Object.entries(summary.ratings).length ? Object.entries(summary.ratings).map(([s, r]) => (
                      <div key={s} style={{ marginBottom: 8 }}>
                        <div className="small muted">{s === "lichess" ? "Lichess" : "Chess.com"} · {r.username}</div>
                        <Ratings r={r} />
                      </div>
                    )) : <div className="muted small">No accounts connected.</div>}
                  </div>
                  <div className="card flat">
                    <div className="card-title">Your games</div>
                    <div className="big num">{summary.games.total.toLocaleString()}</div>
                    <div className="muted small">
                      {summary.games.analyzed.toLocaleString()} analyzed so far
                      {summary.accuracy !== null && ` · average accuracy ${summary.accuracy}%`}
                    </div>
                    <div className="small" style={{ marginTop: 6 }}>
                      <span className="res win">{summary.games.results.win ?? 0} wins</span> ·{" "}
                      <span className="res draw">{summary.games.results.draw ?? 0} draws</span> ·{" "}
                      <span className="res loss">{summary.games.results.loss ?? 0} losses</span>
                    </div>
                  </div>
                </div>
                {Object.keys(summary.phases).length > 0 && (
                  <div className="card flat">
                    <div className="card-title">Accuracy by phase</div>
                    <div className="phases">
                      {(["opening", "middlegame", "endgame"] as const).map((ph) => summary.phases[ph] !== undefined && (
                        <div key={ph} className="phase">
                          <span className="phase-name">{ph}{summary.weakest_phase === ph && " ⚠"}</span>
                          <div className="bar"><div className={summary.weakest_phase === ph ? "weak" : ""} style={{ width: `${summary.phases[ph]}%` }} /></div>
                          <span className="small num">{summary.phases[ph]}%</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {summary.top_mistakes.length > 0 && (
                  <div className="card flat">
                    <div className="card-title">What costs you the most</div>
                    <div className="chips">
                      {summary.top_mistakes.map((m) => <span key={m.key} className="pill gold">{m.label} · {m.count}</span>)}
                    </div>
                  </div>
                )}
                {summary.observations.length > 0 && (
                  <div className="card flat">
                    <div className="card-title"><Icon name="bulb" size={17} /> Your answers vs your games</div>
                    <ul className="lessons">{summary.observations.map((o) => <li key={o}>{o}</li>)}</ul>
                  </div>
                )}
                {an && an.done + an.errors < an.total ? (
                  <div className="reason">
                    <b>Still analyzing: {an.done.toLocaleString()} of {an.total.toLocaleString()} games.</b> I'll build your
                    syllabus the moment every game is analyzed (about {an.eta_minutes} min) — you'll see the progress on your
                    home screen, and you can use puzzles, lessons and play meanwhile.
                  </div>
                ) : (
                  <p className="muted small">All games analyzed. Your syllabus will keep adapting as you train.</p>
                )}
              </div>
            )}
            {error && <div className="error">{error}</div>}
            {footer(building ? "Saving…" : an && an.done + an.errors < an.total ? "Finish — build when analysis is done" : "Build my syllabus", finish, building || !summary)}
          </section>
        )}
      </div>
    </div>
  );
}
