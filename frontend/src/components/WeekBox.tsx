import type { WeekSummary } from "../api";
import { LEVEL_CLASS } from "../rank";

const SLOT_LABEL: Record<string, string> = {
  main: "Theme", calculation: "Calculation", openings: "Openings", endgames: "Endgames", strategy: "Strategy", competition: "Competition",
};

/** This week in the course: level, theme of the week and the day-by-day rhythm. */
export default function WeekBox({ week, compact = false, onOpenCourse }: { week: WeekSummary; compact?: boolean; onOpenCourse?: () => void }) {
  const lvCls = LEVEL_CLASS[week.level.index] ?? "";
  return (
    <section className="card titled week-box">
      <div className="box-title">
        <span>Week {week.week_no} · <span className={lvCls}>Level {week.level.index + 1} · {week.level.title}</span></span>
        {onOpenCourse && <button className="link small" onClick={onOpenCourse}>Course »</button>}
      </div>
      {week.event && (
        <div className="event-banner">
          <b>Event mode:</b> {week.event.name} {week.event.days === 0 ? "is today" : `in ${week.event.days} day${week.event.days === 1 ? "" : "s"}`}
          {" "}— no new theory, sharpen what you know{week.event.days <= 1 ? ", and rest" : ""}.
        </div>
      )}
      {week.theme && (
        <div className="week-theme">
          <span className="muted small">Theme of the week</span>
          <b>{week.theme.title}</b>
          {!compact && <span className="muted small">{week.theme.desc}</span>}
        </div>
      )}
      <ol className="week-strip">
        {week.strip.map((d, i) => (
          <li key={d.type} className={d.status}>
            <span className="week-day-no">{i + 1}</span>
            <span className="week-day-label">{d.label}</span>
            <span className="week-day-status">{d.status === "done" ? "✓" : d.status === "today" ? "▶" : "·"}</span>
          </li>
        ))}
      </ol>
      {!compact && (
        <div className="week-units small">
          {Object.entries(week.units).filter(([, u]) => u).map(([slot, u]) => (
            <span key={slot}><span className="muted">{SLOT_LABEL[slot] ?? slot}:</span> {u!.title}</span>
          ))}
        </div>
      )}
    </section>
  );
}
