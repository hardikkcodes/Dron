import Loader from "../components/Loader";
import { useEffect, useState } from "react";
import { getMe, type Me as MeData } from "../api";
import Icon from "../components/Icon";
import LookAndFeel from "../components/LookAndFeel";
import ProfileCard from "../components/ProfileCard";
import { useUser } from "../user";

export type Tool = "games" | "skills" | "puzzles" | "review" | "openings" | "endgames" | "analysis" | "profile"
  | "tournament" | "prep" | "models" | "assess" | "guide" | "tips" | "theory";

const TOOL_GROUPS: { title: string; tools: { key: Tool; label: string; sub: string; icon: string }[] }[] = [
  {
    title: "Train",
    tools: [
      { key: "puzzles", label: "Free puzzles", sub: "Any theme", icon: "puzzle" },
      { key: "review", label: "Review queue", sub: "Spaced repetition", icon: "review" },
      { key: "theory", label: "Opening library", sub: "Every move explained", icon: "book" },
      { key: "openings", label: "Openings explorer", sub: "Statistics & your repertoire", icon: "book" },
      { key: "endgames", label: "Endgames", sub: "Course & conversions", icon: "crown" },
      { key: "models", label: "Model games", sub: "Guess the move", icon: "star" },
      { key: "analysis", label: "Analysis board", sub: "Engine lines", icon: "board" },
    ],
  },
  {
    title: "Compete",
    tools: [
      { key: "assess", label: "Assessments", sub: "Placement, exams, Dron Round", icon: "chart" },
      { key: "tournament", label: "Tournament", sub: "5 rounds vs Dron", icon: "flag" },
      { key: "prep", label: "Opponent prep", sub: "Scout their games", icon: "target" },
    ],
  },
  {
    title: "Your data",
    tools: [
      { key: "games", label: "Games", sub: "Import & review", icon: "list" },
      { key: "skills", label: "Skills", sub: "Rating per theme", icon: "chart" },
      { key: "profile", label: "Coach settings", sub: "Goals, time, events", icon: "settings" },
      { key: "guide", label: "User guide", sub: "How everything works", icon: "bulb" },
      { key: "tips", label: "Chess tips", sub: "Rules of thumb, explained", icon: "star" },
    ],
  },
];

const PACE = { fast: "You pick things up fast", normal: "Steady learner", slow: "You like more repetition" };

/** You: progress at a glance, how you learn, and every tool in one place. */
export default function Me({ onTool }: { onTool: (t: Tool) => void }) {
  const [me, setMe] = useState<MeData | null>(null);
  const user = useUser();
  useEffect(() => {
    getMe().then(setMe).catch(() => {});
  }, []);
  if (!me) return <Loader />;
  const l = me.learner;

  return (
    <div className="page">
      <ProfileCard
        user={user ?? me.user}
        playRating={me.play_rating}
        rows={[
          ["Playing rating", me.play_rating],
          ["Puzzle rating", me.rating],
          ["Day streak", `${me.streak} day${me.streak === 1 ? "" : "s"}`],
          ["Puzzles solved", me.totals.puzzles],
          ["Positions reviewed", me.totals.reviews],
          ["Games analyzed", me.totals.games],
          ["Games vs Dron", me.totals.bot_games],
        ]}
      />

      <section className="card">
        <div className="card-title"><Icon name="bulb" size={18} /> How you learn</div>
        <div className="row wrap" style={{ gap: 6 }}>
          <span className="pill green">{PACE[l.pace]}</span>
          {l.retention !== null && <span className="pill blue">{l.retention}% remembered</span>}
          {l.fatigue && <span className="pill gold">Shorter sets work better</span>}
          {l.best_hour !== null && <span className="pill grey">Sharpest around {l.best_hour}:00</span>}
        </div>
        <p className="muted small" style={{ marginBottom: 0 }}>
          {l.evidence.length
            ? l.evidence.join(" ")
            : "The more you train, the better I understand how you learn — pace, memory and focus all shape your sessions."}
        </p>
      </section>

      <LookAndFeel />

      {TOOL_GROUPS.map((g) => (
        <section key={g.title}>
          <h2>{g.title}</h2>
          <div className="tool-grid">
            {g.tools.map((t) => (
              <button key={t.key} className="tool" onClick={() => onTool(t.key)}>
                <Icon name={t.icon} size={22} />
                <span className="task-title">{t.label}</span>
                <span className="muted tiny">{t.sub}</span>
              </button>
            ))}
          </div>
        </section>
      ))}

      <section className="card flat small">
        <div className="spread">
          <span>
            <b>AI coach:</b>{" "}
            {me.ai.available ? `running locally (${me.ai.model})` : me.ai.installed ? "installed, model still downloading" : "downloading — using the built-in explainer for now"}
          </span>
          <span className={`pill ${me.ai.available ? "green" : "grey"}`}>{me.ai.available ? "on" : "soon"}</span>
        </div>
      </section>
    </div>
  );
}
