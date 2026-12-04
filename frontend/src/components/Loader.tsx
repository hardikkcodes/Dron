/** Loading and error states used everywhere, so nothing is ever a blank screen. */

export default function Loader({ text = "Loading…", full = false }: { text?: string; full?: boolean }) {
  return (
    <div className={`loader ${full ? "full" : ""}`} role="status" aria-live="polite">
      <div className="loader-board" aria-hidden="true">
        {Array.from({ length: 4 }).map((_, i) => <span key={i} />)}
      </div>
      <div className="loader-text">{text}</div>
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="card error-state">
      <div className="error-icon">!</div>
      <div className="grow">
        <div className="task-title">Something went wrong</div>
        <div className="muted small">{message}</div>
      </div>
      {onRetry && <button onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function SkeletonCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="card skeleton">
      {Array.from({ length: lines }).map((_, i) => <div key={i} className="sk-line" style={{ width: `${90 - i * 18}%` }} />)}
    </div>
  );
}
