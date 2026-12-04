import { useState } from "react";
import { Chess, type Square } from "chess.js";
import { explainMove, type Explanation } from "../api";
import CoachSays from "./CoachSays";

interface Ask {
  fen: string;
  uci: string;
  label: string; // e.g. "Why is Nf5 best?"
}

function sanOf(fen: string, uci: string): string {
  try {
    return new Chess(fen).move({ from: uci.slice(0, 2) as Square, to: uci.slice(2, 4) as Square, promotion: (uci[4] as "q") ?? undefined }).san;
  } catch {
    return uci;
  }
}

/** Buttons that ask the coach "why?" about specific moves, and show the engine-grounded answer. */
export default function WhyPanel({ best, wrong, themes }: {
  best?: { fen: string; uci: string } | null;
  wrong?: { fen: string; uci: string } | null;
  themes?: string[];
}) {
  const [answers, setAnswers] = useState<Record<string, Explanation | "loading">>({});
  const asks: Ask[] = [];
  if (best) asks.push({ ...best, label: `Why is ${sanOf(best.fen, best.uci)} best?` });
  if (wrong && (!best || wrong.uci !== best.uci)) asks.push({ ...wrong, label: `Why not ${sanOf(wrong.fen, wrong.uci)}?` });
  if (!asks.length) return null;

  const ask = (a: Ask) => {
    const key = `${a.fen}|${a.uci}`;
    if (answers[key]) return;
    setAnswers((s) => ({ ...s, [key]: "loading" }));
    explainMove(a.fen, a.uci, themes)
      .then((e) => setAnswers((s) => ({ ...s, [key]: e })))
      .catch(() => setAnswers((s) => {
        const n = { ...s };
        delete n[key];
        return n;
      }));
  };

  return (
    <div className="why">
      <div className="row wrap">
        {asks.map((a) => (
          <button key={a.label} className="chip primary" onClick={() => ask(a)}>💡 {a.label}</button>
        ))}
      </div>
      {asks.map((a) => {
        const ans = answers[`${a.fen}|${a.uci}`];
        if (!ans) return null;
        return (
          <CoachSays
            key={a.label}
            title={a.label}
            text={ans === "loading" ? null : ans.text}
            ai={ans !== "loading" && ans.source === "ai"}
          />
        );
      })}
    </div>
  );
}
