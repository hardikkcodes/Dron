import type { UnitStep } from "../api";

const MARK: Record<UnitStep["status"], string> = { done: "✓", skipped: "»", na: "–", todo: "", locked: "" };

/** The seven boxes of a unit's path: Learn → Guided → Drill → Mix → Test → Use it → Remember. */
export default function UnitPath({ steps, next, compact = false }: { steps: UnitStep[]; next?: string | null; compact?: boolean }) {
  return (
    <ol className={`unit-path ${compact ? "compact" : ""}`}>
      {steps.map((s) => (
        <li key={s.key} className={`${s.status} ${next === s.key ? "next" : ""}`} title={`${s.label}: ${s.detail}`}>
          <span className="up-mark">{MARK[s.status] || (next === s.key ? "▶" : "")}</span>
          <span className="up-label">{s.label}</span>
        </li>
      ))}
    </ol>
  );
}
