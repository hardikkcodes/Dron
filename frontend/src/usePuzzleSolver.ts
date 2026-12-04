import { useEffect, useMemo, useRef, useState } from "react";
import { Chess, type Square } from "chess.js";
import type { Config } from "chessground/config";
import type { DrawShape } from "chessground/draw";
import type { Key } from "chessground/types";
import { legalDests, turnColor, uciSquares } from "./chess-utils";
import { playMoveSound, sounds } from "./sound";

export interface PuzzleSpec {
  /** Changes whenever a new puzzle should start. */
  key: string;
  fen: string;
  /** UCI moves. If opponentFirst, solution[0] is the opponent's setup move. */
  solution: string[];
  opponentFirst: boolean;
  /** Extra moves accepted as correct at the solver's first move (ends the puzzle). */
  accepted?: string[];
}

export type SolverPhase = "idle" | "intro" | "solving" | "solved" | "failed";

interface Callbacks {
  /** Called once, the first time the solver errs (or takes a hint / the solution). */
  onFirstFail?: () => void;
  /** Called once at the end. solvedClean = no mistakes, hints or solution peeks. */
  onComplete?: (solvedClean: boolean, timeMs: number) => void;
}

function applyUci(fen: string, uci: string): Chess {
  const g = new Chess(fen);
  g.move({ from: uci.slice(0, 2) as Square, to: uci.slice(2, 4) as Square, promotion: (uci[4] as "q") ?? undefined });
  return g;
}

/** All puzzle-solving state for a chessground board: move checking, replies, hints, solution. */
export function usePuzzleSolver(spec: PuzzleSpec | null, callbacks: Callbacks) {
  const [fen, setFen] = useState(spec?.fen ?? new Chess().fen());
  const [lastMove, setLastMove] = useState<[Key, Key] | undefined>();
  const [step, setStep] = useState(0);
  const [phase, setPhase] = useState<SolverPhase>("idle");
  const [failed, setFailed] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [hint, setHint] = useState<DrawShape[]>([]);
  const [version, setVersion] = useState(0);
  // For explanations: the position you had to solve, and your last wrong attempt in it.
  const [solverFen, setSolverFen] = useState<string | null>(null);
  const [wrong, setWrong] = useState<{ fen: string; uci: string; san: string } | null>(null);
  const startedAt = useRef(0);
  const timers = useRef<number[]>([]);
  const cb = useRef(callbacks);
  cb.current = callbacks;
  const failedRef = useRef(false);
  const completed = useRef(false);

  const clearTimers = () => {
    timers.current.forEach((t) => window.clearTimeout(t));
    timers.current = [];
  };
  const later = (fn: () => void, ms: number) => timers.current.push(window.setTimeout(fn, ms));

  // Start a new puzzle whenever the spec key changes.
  useEffect(() => {
    clearTimers();
    setHint([]);
    setFeedback(null);
    setFailed(false);
    setWrong(null);
    setSolverFen(null);
    failedRef.current = false;
    completed.current = false;
    if (!spec) {
      setPhase("idle");
      return;
    }
    setFen(spec.fen);
    setLastMove(undefined);
    if (spec.opponentFirst) {
      setStep(0);
      setPhase("intro");
      later(() => {
        const g = applyUci(spec.fen, spec.solution[0]);
        playMoveSound(g.history().at(-1));
        setFen(g.fen());
        setSolverFen(g.fen());
        setLastMove(uciSquares(spec.solution[0]));
        setStep(1);
        setPhase("solving");
        startedAt.current = Date.now();
      }, 600);
    } else {
      setStep(0);
      setPhase("solving");
      setSolverFen(spec.fen);
      startedAt.current = Date.now();
    }
    return clearTimers;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [spec?.key]);

  const markFailed = () => {
    if (!failedRef.current) {
      failedRef.current = true;
      setFailed(true);
      cb.current.onFirstFail?.();
    }
  };

  const complete = (solved: boolean) => {
    if (completed.current) return;
    completed.current = true;
    const clean = solved && !failedRef.current;
    setPhase(clean ? "solved" : "failed");
    cb.current.onComplete?.(clean, Date.now() - startedAt.current);
  };

  const firstSolverStep = spec?.opponentFirst ? 1 : 0;

  const onMove = (from: Key, to: Key) => {
    if (!spec || phase !== "solving") return;
    const expected = spec.solution[step];
    let uci = `${from}${to}`;
    const piece = new Chess(fen).get(from as Square);
    if (piece?.type === "p" && (to[1] === "8" || to[1] === "1")) {
      uci += expected.startsWith(uci) && expected.length === 5 ? expected[4] : "q";
    }
    let after: Chess;
    try {
      after = applyUci(fen, uci);
    } catch {
      setVersion((v) => v + 1);
      return;
    }

    const isAlternative = step === firstSolverStep && (spec.accepted ?? []).includes(uci);
    const correct = uci === expected || after.isCheckmate() || isAlternative;
    if (!correct) {
      sounds.wrong();
      setWrong({ fen, uci, san: after.history().at(-1) ?? uci });
      setFeedback("Not the best move — try again.");
      markFailed();
      setVersion((v) => v + 1); // snap the piece back
      return;
    }

    setHint([]);
    playMoveSound(after.history().at(-1));
    setFen(after.fen());
    setLastMove([from, to]);
    const nextStep = step + 1;
    if (nextStep >= spec.solution.length || after.isCheckmate() || (isAlternative && uci !== expected)) {
      setStep(nextStep);
      setFeedback(failedRef.current ? "That's it." : "Correct!");
      if (!failedRef.current) setTimeout(() => sounds.correct(), 150);
      complete(true);
      return;
    }
    setFeedback(failedRef.current ? "That's it — keep going." : "Correct — keep going…");
    setStep(nextStep);
    later(() => {
      const reply = spec.solution[nextStep];
      const g2 = applyUci(after.fen(), reply);
      playMoveSound(g2.history().at(-1));
      setFen(g2.fen());
      setLastMove(uciSquares(reply));
      setStep(nextStep + 1);
    }, 350);
  };

  const showHint = () => {
    if (!spec || phase !== "solving") return;
    markFailed();
    setHint([{ orig: spec.solution[step].slice(0, 2) as Key, brush: "yellow" }]);
  };

  const showSolution = () => {
    if (!spec || phase !== "solving") return;
    markFailed();
    setHint([]);
    setFeedback("Solution:");
    complete(false);
    let f = fen;
    spec.solution.slice(step).forEach((uci, i) => {
      later(() => {
        f = applyUci(f, uci).fen();
        setFen(f);
        setLastMove(uciSquares(uci));
      }, 500 * (i + 1));
    });
  };

  const game = useMemo(() => new Chess(fen), [fen]);
  const solverColor: "white" | "black" = useMemo(() => {
    if (!spec) return "white";
    const t = new Chess(spec.fen).turn();
    const startColor = t === "w" ? "white" : "black";
    return spec.opponentFirst ? (startColor === "white" ? "black" : "white") : startColor;
  }, [spec]);

  const config: Config = useMemo(
    () => ({
      fen,
      orientation: solverColor,
      turnColor: turnColor(game),
      lastMove,
      check: game.inCheck(),
      movable: {
        free: false,
        color: phase === "solving" ? solverColor : undefined,
        dests: phase === "solving" ? legalDests(game) : new Map(),
        showDests: true,
        events: { after: onMove },
      },
      highlight: { lastMove: true, check: true },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fen, lastMove, phase, solverColor, version, step],
  );

  return { config, shapes: hint, phase, feedback, failed, solverColor, showHint, showSolution, solverFen, wrong };
}
