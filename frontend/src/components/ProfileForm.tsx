import type { CoachProfile, FocusArea } from "../api";

export const LEVELS: { key: CoachProfile["level"]; label: string; sub: string }[] = [
  { key: "beginner", label: "Beginner", sub: "under ~1000" },
  { key: "intermediate", label: "Intermediate", sub: "~1000–1600" },
  { key: "advanced", label: "Advanced", sub: "1600+" },
];
export const MINUTES = [15, 30, 45, 60, 90];
export const FOCUS: { key: FocusArea; label: string; sub: string }[] = [
  { key: "tactics", label: "Tactics", sub: "spot combinations" },
  { key: "openings", label: "Openings", sub: "build a repertoire" },
  { key: "middlegame", label: "Middlegame", sub: "plans & your games" },
  { key: "endgames", label: "Endgames", sub: "technique & conversion" },
  { key: "play", label: "Play", sub: "games vs the coach" },
];
export const TIME_CONTROLS: CoachProfile["time_control"][] = ["bullet", "blitz", "rapid", "classical"];

export const DAYS = [3, 4, 5, 6, 7];
export const FORMATS: { key: NonNullable<CoachProfile["format"]>; label: string; sub: string }[] = [
  { key: "otb_classical", label: "Over the board · classical", sub: "long games, deep calculation" },
  { key: "otb_rapid", label: "Over the board · rapid", sub: "15–60 minute games" },
  { key: "online_rapid", label: "Online · rapid", sub: "10–30 minute games" },
  { key: "online_blitz", label: "Online · blitz", sub: "3–5 minute games, speed" },
];

type Section = "level" | "target" | "minutes" | "focus" | "time" | "days" | "format" | "event";

interface Props {
  value: CoachProfile;
  onChange: (p: CoachProfile) => void;
  sections?: Section[];
}

/** The questions that tailor the coach to you. Used by onboarding and the profile page. */
export default function ProfileForm({ value, onChange, sections = ["level", "target", "minutes", "focus", "time"] }: Props) {
  const set = (patch: Partial<CoachProfile>) => onChange({ ...value, ...patch });
  const toggleFocus = (f: FocusArea) => {
    const has = value.focus.includes(f);
    const next = has ? value.focus.filter((x) => x !== f) : [...value.focus, f];
    set({ focus: next.length ? next : value.focus });
  };

  return (
    <div className="stack">
      {sections.includes("level") && (
        <div>
          <h3>Your level</h3>
          <div className="choice-grid">
            {LEVELS.map((l) => (
              <button key={l.key} className={`choice ${value.level === l.key ? "on" : ""}`} onClick={() => set({ level: l.key })}>
                {l.label}
                <small>{l.sub}</small>
              </button>
            ))}
          </div>
        </div>
      )}
      {sections.includes("target") && (
        <div>
          <h3>Rating goal <span className="muted small">(optional)</span></h3>
          <div className="row wrap">
            <input
              type="number"
              min={400}
              max={3000}
              step={50}
              placeholder="e.g. 1600"
              value={value.target_rating ?? ""}
              onChange={(e) => set({ target_rating: e.target.value ? Number(e.target.value) : null })}
            />
            <span className="small muted">by</span>
            <input type="date" value={value.goal_date ?? ""} onChange={(e) => set({ goal_date: e.target.value || null })} />
          </div>
        </div>
      )}
      {sections.includes("days") && (
        <div>
          <h3>Training days per week</h3>
          <div className="seg">
            {DAYS.map((d) => (
              <button key={d} className={(value.days_per_week ?? 5) === d ? "on" : ""} onClick={() => set({ days_per_week: d })}>
                {d} days
              </button>
            ))}
          </div>
          <p className="muted small" style={{ margin: "6px 0 0" }}>
            Each week has one theme; {value.days_per_week ?? 5} training days split it into learn, practise, openings,
            endgames and an apply-and-test day. Skipped days slide — nothing piles up.
          </p>
        </div>
      )}
      {sections.includes("format") && (
        <div>
          <h3>What are you training for?</h3>
          <div className="choice-grid">
            {FORMATS.map((f) => (
              <button key={f.key} className={`choice ${value.format === f.key ? "on" : ""}`} onClick={() => set({ format: f.key })}>
                {f.label}
                <small>{f.sub}</small>
              </button>
            ))}
          </div>
        </div>
      )}
      {sections.includes("event") && (
        <div>
          <h3>Next tournament <span className="muted small">(optional)</span></h3>
          <div className="row wrap">
            <input placeholder="Event name" maxLength={80} value={value.event_name ?? ""}
              onChange={(e) => set({ event_name: e.target.value || null })} />
            <input type="date" value={value.event_date ?? ""} onChange={(e) => set({ event_date: e.target.value || null })} />
          </div>
        </div>
      )}
      {sections.includes("minutes") && (
        <div>
          <h3>Time per day</h3>
          <div className="seg">
            {MINUTES.map((m) => (
              <button key={m} className={value.minutes === m ? "on" : ""} onClick={() => set({ minutes: m })}>
                {m} min
              </button>
            ))}
          </div>
        </div>
      )}
      {sections.includes("focus") && (
        <div>
          <h3>What do you want to improve? <span className="muted small">(pick any)</span></h3>
          <div className="choice-grid">
            {FOCUS.map((f) => (
              <button key={f.key} className={`choice ${value.focus.includes(f.key) ? "on" : ""}`} onClick={() => toggleFocus(f.key)}>
                {f.label}
                <small>{f.sub}</small>
              </button>
            ))}
          </div>
        </div>
      )}
      {sections.includes("time") && (
        <div>
          <h3>You mostly play</h3>
          <div className="seg">
            {TIME_CONTROLS.map((t) => (
              <button key={t} className={value.time_control === t ? "on" : ""} onClick={() => set({ time_control: t })}>
                {t[0].toUpperCase() + t.slice(1)}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
