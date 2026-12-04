import { useEffect, useMemo, useState } from "react";
import type { Config } from "chessground/config";
import type { DrawShape } from "chessground/draw";
import { completeLearn, getLearn, type LearnData } from "../api";
import Board, { type Key } from "../Board";
import Loader, { ErrorState } from "../components/Loader";
import { playMoveSound } from "../sound";

/** Bold **text** without a markdown dependency. */
export function Rich({ text }: { text: string }) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return <>{parts.map((p, i) => (p.startsWith("**") ? <b key={i}>{p.slice(2, -2)}</b> : <span key={i}>{p}</span>))}</>;
}

/** The Learn step: idea cards (with a check question each) and worked examples from real games. */
export default function UnitLearn({ unitId, onDone }: { unitId: string; onDone: () => void }) {
  const [data, setData] = useState<LearnData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(0); // 0 = intro, 1..cards, then examples
  const [picked, setPicked] = useState<number | null>(null);

  useEffect(() => {
    getLearn(unitId).then(setData).catch((e) => setError(String(e.message ?? e)));
  }, [unitId]);

  if (error) return <ErrorState message={error} />;
  if (!data) return <Loader text="Opening the lesson…" />;

  const nCards = data.cards.length;
  const total = 1 + nCards + data.examples.length;
  const go = (p: number) => {
    setPage(p);
    setPicked(null);
    window.scrollTo({ top: 0 });
  };
  const finish = () => completeLearn(unitId).finally(onDone);

  const dots = (
    <div className="lesson-dots">
      {Array.from({ length: total }, (_, k) => <span key={k} className={k < page ? "done" : k === page ? "now" : ""} />)}
    </div>
  );

  if (page === 0) {
    return (
      <section className="panel text-only">
        {dots}
        <h2 style={{ border: "none" }}>What you'll learn</h2>
        <p className="rich"><Rich text={data.intro} /></p>
        <p className="muted small">{nCards} short cards, then {data.examples.length} worked example{data.examples.length === 1 ? "" : "s"} from real games.</p>
        <div className="controls"><button className="primary" onClick={() => go(1)}>Start »</button></div>
      </section>
    );
  }

  if (page <= nCards) {
    const card = data.cards[page - 1];
    const q = card.quiz;
    const answered = picked !== null;
    return (
      <section className="panel text-only">
        {dots}
        <div className="muted tiny">Card {page} of {nCards}</div>
        <h2 style={{ border: "none", marginTop: 4 }}>{card.title}</h2>
        <div className="rich"><p><Rich text={card.text} /></p></div>
        {q && (
          <div className="quiz">
            <b>{q.q}</b>
            <div className="quiz-options">
              {q.options.map((o, k) => (
                <button key={o} disabled={answered}
                  className={`quiz-option ${answered && k === q.answer ? "right" : ""} ${answered && k === picked && k !== q.answer ? "wrong" : ""}`}
                  onClick={() => setPicked(k)}>
                  {String.fromCharCode(65 + k)}. {o}
                </button>
              ))}
            </div>
            {answered && (
              <div className={`feedback ${picked === q.answer ? "" : "bad"}`}>
                {picked === q.answer ? "Right. " : "Not quite. "}<span className="small" style={{ color: "var(--text)" }}>{q.explain}</span>
              </div>
            )}
          </div>
        )}
        <div className="controls">
          <button className="ghost" onClick={() => go(page - 1)}>« Back</button>
          <button className="primary" disabled={!!q && !answered} onClick={() => go(page + 1)}>
            {page === nCards && !data.examples.length ? "Finish" : "Next"} »
          </button>
        </div>
      </section>
    );
  }

  const ex = data.examples[page - nCards - 1];
  return <Example key={page} ex={ex} index={page - nCards} count={data.examples.length} dots={dots}
    onBack={() => go(page - 1)} onNext={page + 1 >= total ? finish : () => go(page + 1)} last={page + 1 >= total} />;
}

function Example({ ex, index, count, dots, onBack, onNext, last }: {
  ex: LearnData["examples"][number]; index: number; count: number; dots: JSX.Element;
  onBack: () => void; onNext: () => void; last: boolean;
}) {
  const [k, setK] = useState(0);
  const step = ex.steps[k];
  const prevMove = step.move;
  const config: Config = useMemo(() => ({
    fen: step.fen, orientation: ex.orientation, viewOnly: true, coordinates: true,
    lastMove: prevMove ? [prevMove.slice(0, 2) as Key, prevMove.slice(2, 4) as Key] : undefined,
    drawable: { enabled: false, visible: true },
  }), [step.fen, ex.orientation, prevMove]);
  const shapes: DrawShape[] = useMemo(() => {
    const next = ex.steps[k + 1]?.move;
    const out: DrawShape[] = ex.highlight.map((sq) => ({ orig: sq as Key, brush: "red" }));
    if (k === 0 && next && ex.steps.length > 1) return out; // let you look first
    return out;
  }, [ex, k]);
  const advance = () => {
    const nxt = ex.steps[k + 1];
    if (nxt) {
      playMoveSound(nxt.text.includes("capturing") ? "x" : nxt.text.includes("check") ? "+" : "");
      setK(k + 1);
    }
  };
  return (
    <div className="layout">
      <div className="board-col"><Board config={config} shapes={shapes} /></div>
      <div className="panel">
        {dots}
        <div className="muted tiny">Worked example {index} of {count}</div>
        <p className="rich" style={{ minHeight: 60 }}><Rich text={step.text} /></p>
        <div className="controls">
          {k > 0 && <button className="ghost" onClick={() => setK(k - 1)}>« Back a move</button>}
          {k + 1 < ex.steps.length
            ? <button className="primary" onClick={advance}>{k === 0 ? "Show the idea" : "Next move"} »</button>
            : <button className="primary" onClick={onNext}>{last ? "Finish the lesson" : "Next example"} »</button>}
          {k === 0 && <button className="ghost" onClick={onBack}>« Back</button>}
        </div>
      </div>
    </div>
  );
}
