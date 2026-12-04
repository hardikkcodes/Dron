import Loader from "../components/Loader";
import { useEffect, useState } from "react";
import { getSkills, type SkillsOverview } from "../api";

interface Props {
  onTrain: (theme: string | null) => void;
}

/** Skill map: your puzzle rating per theme, weakest first within each group. */
export default function Skills({ onTrain }: Props) {
  const [data, setData] = useState<SkillsOverview | null>(null);
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    getSkills().then(setData).catch(() => {});
  }, []);

  if (!data) return <Loader />;
  const overall = data.overall.rating;
  const min = overall - 400;
  const max = overall + 400;
  const pct = (r: number) => Math.max(2, Math.min(100, ((r - min) / (max - min)) * 100));

  const rated = data.groups.flatMap((g) => g.themes).filter((t) => t.rating !== null && t.attempts >= 3);
  const weakest = [...rated].sort((a, b) => a.rating! - b.rating!).slice(0, 3);

  return (
    <main className="page">
      <div className="page-head"><div><h1>Skills</h1><p>Your rating for every tactical motif, mate pattern and endgame type. Tap one to train it.</p></div></div>
      <section className="card skills-hero">
        <div>
          <div className="big">{overall}</div>
          <div className="muted">Puzzle rating {data.overall.rd > 150 && "(provisional)"}</div>
        </div>
        <div>
          <div className="big">{data.overall.attempts}</div>
          <div className="muted">Puzzles done</div>
        </div>
        <div>
          <div className="big">
            {data.overall.attempts ? Math.round((data.overall.solved / data.overall.attempts) * 100) : 0}%
          </div>
          <div className="muted">Solved</div>
        </div>
        <button className="primary" onClick={() => onTrain(null)}>Train mixed puzzles</button>
      </section>

      {weakest.length > 0 && (
        <section className="card">
          <h3 style={{ marginTop: 0 }}>Your weakest themes</h3>
          <div className="chips">
            {weakest.map((t) => (
              <button key={t.key} className="chip primary" onClick={() => onTrain(t.key)}>
                {t.name} · {t.rating}
              </button>
            ))}
          </div>
        </section>
      )}

      <div className="row" style={{ justifyContent: "flex-end" }}>
        <label className="muted small toggle">
          <input type="checkbox" checked={showAll} onChange={(e) => setShowAll(e.target.checked)} /> show untried themes
        </label>
      </div>

      <div className="skill-groups">
        {data.groups.map((g) => {
          const items = g.themes
            .filter((t) => showAll || t.attempts > 0)
            .sort((a, b) => (a.rating ?? 9999) - (b.rating ?? 9999));
          if (items.length === 0) return null;
          return (
            <section key={g.name} className="card">
              <h3 style={{ marginTop: 0 }}>{g.name}</h3>
              {items.map((t) => (
                <div key={t.key} className="skill" onClick={() => onTrain(t.key)} title="Train this theme">
                  <span className="skill-name">{t.name}</span>
                  <div className="bar">
                    {t.rating !== null && (
                      <div
                        className={t.rating < overall - 50 ? "weak" : t.rating > overall + 50 ? "strong" : ""}
                        style={{ width: `${pct(t.rating)}%` }}
                      />
                    )}
                  </div>
                  <span className="small skill-num">{t.rating ?? "—"}</span>
                  <span className="muted small skill-num">{t.attempts ? `${t.solved}/${t.attempts}` : ""}</span>
                </div>
              ))}
            </section>
          );
        })}
      </div>
      {data.overall.attempts === 0 && <p className="muted">Solve some puzzles and your skill map will appear here.</p>}
    </main>
  );
}
