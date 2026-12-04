import { TIP_GROUPS } from "../tips";

/** Every tip, grouped, with the reason behind it — browsable at your own pace. */
export default function Tips() {
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Chess tips</h1>
          <p>Short rules of thumb, and why they work. The tip bar at the top shows one at a time.</p>
        </div>
      </div>
      <div className="grid cols-2">
        {TIP_GROUPS.map((g) => (
          <section key={g.title} className="card titled">
            <div className="box-title"><span>{g.title}</span></div>
            <ol className="tips-list">
              {g.tips.map((t) => (
                <li key={t.tip}><b>{t.tip}</b><div className="muted small">{t.why}</div></li>
              ))}
            </ol>
          </section>
        ))}
      </div>
    </div>
  );
}
