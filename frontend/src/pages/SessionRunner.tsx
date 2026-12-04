import Loader from "../components/Loader";
import { useEffect, useState } from "react";
import { getEndgames, markStep, mixResult, openingDrillResult, type EndgameLesson, type Session, type SessionStep } from "../api";
import Icon from "../components/Icon";
import { Trainer, type Active } from "./Endgames";
import { DrillView, ExploreView } from "./Openings";
import Play from "./Play";
import Puzzles from "./Puzzles";
import Review from "./Review";
import LessonPlayer from "./LessonPlayer";
import GuidedPuzzles from "./GuidedPuzzles";
import SpotTrainer from "./SpotTrainer";
import TestRunner from "./TestRunner";
import UnitLearn from "./UnitLearn";
import LineTrainer from "./LineTrainer";
import LineQuiz from "./LineQuiz";
import GuessGame from "./GuessGame";

interface Props {
  session: Session;
  onExit: (s: Session) => void;
}

const STEP_ICON: Record<SessionStep["kind"], string> = {
  puzzles: "puzzle", review: "review", endgame: "crown", drill: "book", build: "book", play: "robot", lesson: "bulb",
  learn: "bulb", guided: "target", spot: "shield", test: "flag", lines: "book", linequiz: "book", guess: "star",
};

/** Runs today's session step by step — one thing on screen at a time. */
export default function SessionRunner({ session: initial, onExit }: Props) {
  const [session, setSession] = useState(initial);
  const [fixGame, setFixGame] = useState<string | null>(null);
  const [lessons, setLessons] = useState<EndgameLesson[]>([]);
  const [line, setLine] = useState<string[]>([]);
  const [between, setBetween] = useState<SessionStep | null>(null); // "step complete" interstitial

  const steps = session.steps;
  const current = steps.find((s) => !s.done) ?? null;
  const doneCount = steps.filter((s) => s.done).length;

  useEffect(() => {
    getEndgames().then((o) => setLessons(o.chapters.flatMap((c) => c.lessons))).catch(() => {});
  }, []);

  const complete = async (step: SessionStep, result?: Record<string, unknown>) => {
    // Mixed recognition sets count toward the unit's Mix step.
    if (step.params.unit_step === "mix" && step.params.unit_id && result && typeof result.total === "number") {
      void mixResult(step.params.unit_id, Number(result.solved ?? 0), Number(result.total)).catch(() => {});
    }
    if (step.params.unit_step === "drill" && step.params.unit_id && result && typeof result.total === "number") {
      void openingDrillResult(step.params.unit_id, Number(result.solved ?? 0), Number(result.total)).catch(() => {});
    }
    const s = session.ephemeral
      ? { ...session, steps: session.steps.map((x) => (x.id === step.id ? { ...x, done: true } : x)) }
      : await markStep(step.id, true, result);
    setSession(s);
    setFixGame(null);
    setLine([]);
    setBetween(step);
    window.scrollTo({ top: 0 });
  };

  const header = (
    <div className="session-head">
      <button className="ghost small" onClick={() => onExit(session)}>
        <Icon name="x" size={16} /> Exit
      </button>
      {session.day_title && <span className="day-badge desktop-only">{session.day_title}</span>}
      <div className="session-steps">
        {steps.map((s) => (
          <span key={s.id} className={`seg-dot ${s.done ? "done" : current?.id === s.id ? "now" : ""}`} title={s.title} />
        ))}
      </div>
      <span className="muted small num">{doneCount}/{steps.length}</span>
    </div>
  );

  // ---------------- finished
  if (!current) {
    return (
      <div className="page">
        {header}
        <section className="card center-card">
          <div className="big">🏁</div>
          <h2>Session complete!</h2>
          <p className="muted">
            {steps.length} steps done. Everything you did today feeds back into your syllabus — tomorrow's session adapts to it.
          </p>
          <div className="controls center">
            <button className="primary big-btn" onClick={() => onExit(session)}>Back to Today</button>
          </div>
        </section>
      </div>
    );
  }

  // ---------------- between steps
  if (between) {
    return (
      <div className="page">
        {header}
        <section className="card center-card">
          <div className="step-check"><Icon name="check" size={28} /></div>
          <h2 style={{ marginBottom: 4 }}>{between.title} — done</h2>
          <p className="muted">Up next:</p>
          <div className="next-step">
            <span className="task-icon green"><Icon name={STEP_ICON[current.kind]} /></span>
            <div style={{ textAlign: "left" }}>
              <div className="task-title">{current.title}</div>
              <div className="task-detail">{current.subtitle} · ~{current.minutes} min</div>
            </div>
          </div>
          <div className="controls center">
            <button className="primary big-btn" onClick={() => setBetween(null)}>
              Continue <Icon name="arrow" size={18} />
            </button>
            <button className="ghost" onClick={() => onExit(session)}>Take a break</button>
          </div>
        </section>
      </div>
    );
  }

  // ---------------- the current step
  const p = current.params;
  let body: JSX.Element;
  switch (current.kind) {
    case "puzzles":
      body = (
        <Puzzles
          key={current.id}
          theme={p.theme ?? null}
          onThemeChange={() => {}}
          session={{ count: p.count ?? 10, difficulty: p.difficulty, onDone: (r) => complete(current, r) }}
        />
      );
      break;
    case "review":
      body = (
        <Review
          key={current.id}
          limit={p.count}
          onStepDone={(r) => complete(current, r)}
          onDone={() => complete(current)}
          onOpenGame={() => {}}
          onTrain={() => {}}
        />
      );
      break;
    case "endgame": {
      const active: Active | null = p.lesson_id
        ? { kind: "lesson", id: p.lesson_id }
        : null;
      const lesson = lessons.find((l) => l.id === p.lesson_id) ?? null;
      body = active ? (
        <Trainer
          key={current.id}
          active={active}
          lesson={lesson}
          nextLesson={null}
          onBack={() => complete(current, { skipped: true })}
          onNext={() => {}}
          onOpenGame={() => {}}
          onStepDone={(r) => complete(current, r)}
        />
      ) : (
        <ConversionStep id={p.conversion_id!} onDone={(r) => complete(current, r)} />
      );
      break;
    }
    case "lesson":
      body = <LessonPlayer key={current.id} lessonId={p.lesson_id!} onDone={(score) => complete(current, { score })} />;
      break;
    case "learn":
      body = <UnitLearn key={current.id} unitId={p.unit_id!} onDone={() => complete(current)} />;
      break;
    case "guided":
      body = <GuidedPuzzles key={current.id} unitId={p.unit_id!} count={p.count ?? 6} onDone={(r) => complete(current, r)} />;
      break;
    case "spot":
      body = <SpotTrainer key={current.id} unitId={p.unit_id!} count={p.count ?? 10} mode={p.mode ?? "drill"} onDone={(r) => complete(current, r)} />;
      break;
    case "test":
      body = (
        <TestRunner key={current.id} unitId={p.unit_id!} kind={p.test_kind ?? "test"}
          onDone={(r) => complete(current, { score: r.score, total: r.total, passed: r.passed })} />
      );
      break;
    case "guess":
      body = <GuessGame key={current.id} gameId={p.game_id!} onDone={(r) => complete(current, r)} />;
      break;
    case "lines":
      body = <LineTrainer key={current.id} unitId={p.unit_id!} onDone={(r) => complete(current, r)} />;
      break;
    case "linequiz":
      body = <LineQuiz key={current.id} unitId={p.unit_id!} count={p.count ?? 10} mixed={p.mixed ?? true} onDone={(r) => complete(current, r)} />;
      break;
    case "drill":
      body = <DrillView key={current.id} limit={p.count} onStepDone={() => complete(current)} />;
      break;
    case "build":
      body = (
        <ExploreView
          key={current.id}
          line={line}
          onLine={setLine}
          onPlayFrom={() => {}}
          build={{ color: p.color ?? "white", onDone: () => complete(current) }}
        />
      );
      break;
    case "play":
      body = fixGame ? (
        <Review
          key={`fix-${fixGame}`}
          gameId={fixGame}
          onDone={() => complete(current)}
          onOpenGame={() => {}}
          onTrain={() => {}}
          onPlayAgain={() => complete(current)}
        />
      ) : (
        <Play key={current.id} startLine={p.moves ?? null} startColor={p.color} onFix={setFixGame} onOpenGame={() => {}}
          onStepDone={() => complete(current)} />
      );
      break;
  }

  return (
    <div className="page">
      {header}
      <div className="step-title">
        <span className="task-icon green"><Icon name={STEP_ICON[current.kind]} /></span>
        <div className="grow">
          <div className="task-title">{current.title}</div>
          <div className="task-detail">{current.subtitle}</div>
        </div>
        <button className="ghost small" onClick={() => complete(current, { skipped: true })}>Skip</button>
      </div>
      {body}
    </div>
  );
}

/** A conversion position from your games as a session step. */
function ConversionStep({ id, onDone }: { id: string; onDone: (r: { success: boolean }) => void }) {
  const [conv, setConv] = useState<Active | null>(null);
  useEffect(() => {
    getEndgames().then((o) => {
      const c = o.conversions.find((x) => x.id === id);
      if (c) setConv({ kind: "conversion", conv: c });
    });
  }, [id]);
  if (!conv) return <Loader />;
  return (
    <Trainer active={conv} lesson={null} nextLesson={null} onBack={() => onDone({ success: false })}
      onNext={() => {}} onOpenGame={() => {}} onStepDone={onDone} />
  );
}
