import { useEffect, useState } from "react";
import { getOpeningLibrary, type LibraryOpening } from "../api";
import Loader, { ErrorState } from "../components/Loader";
import { LEVEL_CLASS } from "../rank";

/** Every opening in your repertoire, grouped and browsable — click one to study it move by move. */
export default function OpeningLibrary({ onStudy }: { onStudy: (unitId: string) => void }) {
  const [list, setList] = useState<LibraryOpening[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    getOpeningLibrary().then(setList).catch((e) => setError(String(e.message ?? e)));
  }, []);
  if (error) return <ErrorState message={error} />;
  if (!list) return <Loader text="Opening the library…" />;

  const groups = [
    { title: "Your White repertoire (1.e4)", hint: "What you play as White against each Black defence.",
      items: list.filter((o) => o.color === "white" && !o.weapon) },
    { title: "Your Black repertoire", hint: "Caro-Kann against 1.e4, King's Indian setup against everything else.",
      items: list.filter((o) => o.color === "black" && !o.weapon) },
    { title: "Second weapons", hint: "Extra openings to surprise opponents — studied on their own, outside your main repertoire.",
      items: list.filter((o) => o.weapon) },
  ];

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Opening library</h1>
          <p>Every opening you're learning, with an explanation for <b>every move</b>. Start with Level 2 openings if you're new.</p>
        </div>
      </div>
      {groups.map((g) => (
        <section key={g.title} className="card titled">
          <div className="box-title"><span>{g.title}</span><span className="box-title-side">{g.items.length} openings</span></div>
          <p className="small muted" style={{ margin: "0 12px 8px" }}>{g.hint}</p>
          <div className="opening-cards">
            {g.items.sort((a, b) => a.level - b.level).map((o) => (
              <button key={o.unit_id} className="opening-card" onClick={() => onStudy(o.unit_id)}>
                <div className="spread">
                  <b className="task-title">{o.title}</b>
                  <span className={`tiny ${LEVEL_CLASS[o.level]}`}>Level {o.level + 1}</span>
                </div>
                <div className="small muted opening-card-text">{o.overview}</div>
                <div className="spread tiny">
                  <span>{o.lines} lines</span>
                  {o.mastered ? <span className="verdict ok">Mastered</span>
                    : o.progress > 0 ? <span className="verdict next">{Math.round(o.progress * 100)}%</span>
                    : <span className="verdict wait">Not started</span>}
                </div>
              </button>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
