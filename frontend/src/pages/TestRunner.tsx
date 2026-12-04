import { useCallback, useEffect, useRef, useState } from "react";
import { finishTest, startTest, type TestResult, type TestStart } from "../api";
import Board from "../Board";
import Loader, { ErrorState } from "../components/Loader";
import SpotBoard from "../components/SpotBoard";
import { usePuzzleSolver, type PuzzleSpec } from "../usePuzzleSolver";
import { sounds } from "../sound";

interface Props {
  unitId: string;
  kind: TestStart["kind"];
  onDone: (r: TestResult) => void;
  /** Start a different kind of assessment (placement, exam, monthly, contest). */
  start?: () => Promise<TestStart>;
}

const KIND_TITLE: Record<string, string> = {
  test: "Unit test", retention: "Retention check", refresher: "Refresher", placement: "Placement test", exam: "Level exam",
  monthly: "Monthly check", contest: "Dron Round",
};

/** A scored test: no hints, a clock per position, a result screen. */
export default function TestRunner({ unitId, kind, onDone, start }: Props) {
  const [test, setTest] = useState<TestStart | null>(null);
  const [i, setI] = useState(0);
  const [answers, setAnswers] = useState<Record<string, unknown>[]>([]);
  const [result, setResult] = useState<TestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [started, setStarted] = useState(false);

  const begin = () => {
    answersRef.current = [];
    setTest(null);
    setResult(null);
    setAnswers([]);
    setI(0);
    setStarted(false);
    (start ? start() : startTest(unitId, kind)).then(setTest).catch((e) => setError(String(e.message ?? e)));
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(begin, [unitId, kind]);

  const answersRef = useRef<Record<string, unknown>[]>([]);
  answersRef.current = answers;
  const record = useCallback((a: Record<string, unknown>) => {
    if (!test) return;
    const next = [...answersRef.current, a];
    answersRef.current = next;
    setAnswers(next);
    if (next.length >= test.items.length) {
      finishTest(test.id, next).then((r) => {
        setResult(r);
        r.passed ? sounds.end() : sounds.wrong();
      }).catch((e) => setError(String(e.message ?? e)));
    } else {
      setI(next.length);
    }
  }, [test]);

  if (error) return <ErrorState message={error} onRetry={begin} />;
  if (!test) return <Loader text="Preparing your test…" />;

  if (!test.items.length) {
    return <ErrorState message="Not enough positions for this test yet — the puzzle database may still be importing." />;
  }

  if (!started) {
    return (
      <section className="card center-card">
        <h2>{KIND_TITLE[test.kind]}: {test.title}</h2>
        <p>
          <b>{test.items.length} positions</b>, no hints, <b>{test.time_limit} seconds</b> each. Pass mark: <b>{test.pass_pct}%</b>.
          {test.kind === "test" && " Some positions don't use this unit's idea at all — spotting that is part of the test."}
        </p>
        <p className="muted small">A slow correct answer doesn't count, just like a real game clock. Missed puzzles go into your review queue.</p>
        <div className="controls center"><button className="primary big-btn" onClick={() => setStarted(true)}>Start the test »</button></div>
      </section>
    );
  }

  if (result) {
    return (
      <section className="card center-card">
        <div className="big">{result.passed ? "✓" : "✗"}</div>
        <h2 className={result.passed ? "verdict ok" : "verdict"} style={{ border: "none" }}>
          {["placement", "monthly", "contest"].includes(test.kind) ? "Finished" : result.passed ? "Passed" : "Not yet"} — {result.score}/{result.total}
        </h2>
        <p className="muted">
          {result.passed
            ? test.kind === "test" ? "The idea is in. A short retention check opens in 7 days."
              : test.kind === "exam" ? `Level passed — promoted to ${result.promoted_to ?? "the next level"}!`
              : ["placement", "monthly", "contest"].includes(test.kind) ? "Your results are on the next screen." : "Well kept."
            : `You need ${result.pass_pct}%. Practise a bit more and try again — the positions will be new.`}
        </p>
        <div className="test-dots">
          {result.results.map((r, k) => (
            <span key={k} className={r.ok ? "ok" : r.correct ? "late" : "bad"} title={r.ok ? "Right" : r.correct ? "Right but too slow" : "Missed"}>
              {k + 1}
            </span>
          ))}
        </div>
        <p className="tiny muted">Green = right · amber = right but over the time limit · red = missed</p>
        <div className="controls center">
          <button className="primary" onClick={() => onDone(result)}>Continue »</button>
          {!result.passed && <button onClick={begin}>Try again now</button>}
        </div>
      </section>
    );
  }

  const item = test.items[i];
  return (
    <div>
      <div className="spread" style={{ marginBottom: 8 }}>
        <b>{KIND_TITLE[test.kind]} · {i + 1} of {test.items.length}</b>
        <div className="test-dots small-dots">
          {test.items.map((_, k) => <span key={k} className={k < i ? "done" : k === i ? "now" : ""} />)}
        </div>
      </div>
      {item.type === "puzzle" ? (
        <TestPuzzle key={`p${i}`} spec={{ key: `${test.id}-${i}`, fen: item.puzzle.fen, solution: item.puzzle.moves, opponentFirst: true }}
          limit={test.time_limit} onAnswer={record} />
      ) : item.type === "move" ? (
        <TestPuzzle key={`m${i}`} spec={{ key: `${test.id}-${i}`, fen: item.fen, solution: item.moves, opponentFirst: false }}
          limit={test.time_limit} onAnswer={record} prompt="What's your move in your repertoire?" />
      ) : (
        <TestSpot key={`s${i}`} fen={item.fen} orientation={item.orientation} limit={test.time_limit} onAnswer={record} />
      )}
    </div>
  );
}

function useClock(limit: number) {
  const start = useRef(Date.now());
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(id);
  }, []);
  const elapsed = (now - start.current) / 1000;
  return { elapsed, left: Math.max(0, Math.ceil(limit - elapsed)), ms: () => Date.now() - start.current };
}

function Clock({ left, limit }: { left: number; limit: number }) {
  return <span className={`test-clock ${left <= 5 ? "low" : ""}`}>{left > 0 ? `0:${String(left).padStart(2, "0")}` : "time"}{limit ? "" : ""}</span>;
}

function TestPuzzle({ spec, limit, onAnswer, prompt }: { spec: PuzzleSpec; limit: number; onAnswer: (a: Record<string, unknown>) => void; prompt?: string }) {
  const clock = useClock(limit);
  const sent = useRef(false);
  const send = (solved: boolean) => {
    if (sent.current) return;
    sent.current = true;
    window.setTimeout(() => onAnswer({ solved, time_ms: clock.ms() }), 700);
  };
  const solver = usePuzzleSolver(spec, { onComplete: (clean) => send(clean), onFirstFail: () => send(false) });
  return (
    <div className="layout">
      <div className="board-col"><Board config={solver.config} /></div>
      <div className="panel">
        <div className="spread">
          <b>{solver.solverColor === "white" ? "White" : "Black"} to move</b>
          <Clock left={clock.left} limit={limit} />
        </div>
        <p className="small muted">{prompt ?? "Find the best move."} One try — a wrong move ends this position.</p>
        {solver.feedback && <div className={`feedback ${solver.failed ? "bad" : ""}`}>{solver.feedback}</div>}
        <div className="controls"><button className="ghost" onClick={() => send(false)}>I don't know — skip</button></div>
      </div>
    </div>
  );
}

function TestSpot({ fen, orientation, limit, onAnswer }: { fen: string; orientation: "white" | "black"; limit: number; onAnswer: (a: Record<string, unknown>) => void }) {
  const clock = useClock(limit);
  const [selected, setSelected] = useState<string[]>([]);
  const toggle = useCallback((sq: string) => setSelected((s) => (s.includes(sq) ? s.filter((x) => x !== sq) : [...s, sq])), []);
  return (
    <div className="layout">
      <div className="board-col"><SpotBoard fen={fen} orientation={orientation} selected={selected} onToggle={toggle} /></div>
      <div className="panel">
        <div className="spread">
          <b>Which pieces are loose?</b>
          <Clock left={clock.left} limit={limit} />
        </div>
        <p className="small muted">Click every loose piece, yours and theirs (not kings or pawns).</p>
        <div className="controls">
          <button className="primary" onClick={() => onAnswer({ selected, time_ms: clock.ms() })} disabled={!selected.length}>Submit ({selected.length})</button>
          <button onClick={() => onAnswer({ selected: [], time_ms: clock.ms() })}>Nothing is loose</button>
        </div>
      </div>
    </div>
  );
}
