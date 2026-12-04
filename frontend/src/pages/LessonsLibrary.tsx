import Loader from "../components/Loader";
import { useEffect, useState } from "react";
import { getLessons, type LessonListItem } from "../api";
import Icon from "../components/Icon";

const GROUPS: { key: LessonListItem["group"]; title: string; icon: string; blurb: string }[] = [
  { key: "openings", title: "Opening principles", icon: "book", blurb: "How to start every game well." },
  { key: "traps", title: "Opening traps", icon: "flag", blurb: "Spring them — and never fall for them." },
  { key: "middlegame", title: "Middlegame judgment", icon: "target", blurb: "Trades, plans and what to do after the opening." },
  { key: "defense", title: "Defense & saving games", icon: "shield", blurb: "Turn bad positions into draws." },
];

/** Every lesson, grouped. Your syllabus schedules them, but you can open any of them here. */
export default function LessonsLibrary({ onOpen }: { onOpen: (id: string) => void }) {
  const [items, setItems] = useState<LessonListItem[] | null>(null);
  useEffect(() => {
    getLessons().then(setItems).catch(() => setItems([]));
  }, []);
  if (!items) return <Loader />;
  return (
    <div className="page">
      <div className="page-head"><div><h1>Lessons</h1><p>Traps, middlegame judgment and defense — each one ends with practice.</p></div></div>
      {GROUPS.map((g) => (
        <section key={g.key}>
          <h2><Icon name={g.icon} size={18} /> {g.title}</h2>
          <p className="muted small" style={{ marginTop: -4 }}>{g.blurb}</p>
          <div className="module-list">
            {items.filter((x) => x.group === g.key).map((x) => (
              <button key={x.id} className={`module ${x.done ? "mastered" : ""}`} onClick={() => onOpen(x.id)}>
                <span className={`task-icon ${x.done ? "green" : ""}`}><Icon name={x.done ? "check" : g.icon} /></span>
                <span className="grow">
                  <span className="task-title">{x.title}</span>
                  <span className="task-detail">{x.summary}</span>
                </span>
                {x.side && <span className="pill grey">as {x.side}</span>}
                <Icon name="arrow" size={16} className="faint" />
              </button>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
