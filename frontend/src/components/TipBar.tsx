import { useEffect, useState } from "react";
import { ALL_TIPS } from "../tips";

/**
 * One tip at a time — no scrolling animation, so it works with "reduce motion" turned on.
 * Changes every 9 s (paused while you hover), with ◀ ▶ buttons and a link to all tips.
 */
export default function TipBar({ onAll }: { onAll: () => void }) {
  const [i, setI] = useState(() => Math.floor(Math.random() * ALL_TIPS.length));
  const [paused, setPaused] = useState(false);
  useEffect(() => {
    if (paused) return;
    const id = window.setInterval(() => setI((x) => (x + 1) % ALL_TIPS.length), 9000);
    return () => window.clearInterval(id);
  }, [paused]);
  const t = ALL_TIPS[i];
  const step = (d: number) => setI((x) => (x + d + ALL_TIPS.length) % ALL_TIPS.length);
  return (
    <div className="tipbar" onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)} aria-live="polite">
      <span className="ticker-label">★ TIP ★</span>
      <button className="tip-nav" onClick={() => step(-1)} aria-label="Previous tip">◀</button>
      <span className="tip-text" title={t.why}>
        <span className="tip-group">{t.group}:</span> {t.tip}
      </span>
      <button className="tip-nav" onClick={() => step(1)} aria-label="Next tip">▶</button>
      <span className="tip-count">{i + 1}/{ALL_TIPS.length}</span>
      <button className="link tip-all" onClick={onAll}>All tips »</button>
    </div>
  );
}
