import { useMemo } from "react";
import type { Config } from "chessground/config";
import type { DrawShape } from "chessground/draw";
import Board, { type Key } from "../Board";

interface Props {
  fen: string;
  orientation: "white" | "black";
  selected: string[];
  onToggle?: (sq: string) => void;
  /** After checking: the right answer, to colour hits, misses and wrong picks. */
  reveal?: string[] | null;
  /** Extra highlights (e.g. hints or a lesson example). */
  highlight?: string[];
}

/** A board where you click pieces instead of moving them — for "which pieces are loose?". */
export default function SpotBoard({ fen, orientation, selected, onToggle, reveal, highlight = [] }: Props) {
  const occupied = useMemo(() => {
    const set = new Set<string>();
    const rows = fen.split(" ")[0].split("/");
    rows.forEach((row, r) => {
      let f = 0;
      for (const ch of row) {
        if (/\d/.test(ch)) f += Number(ch);
        else {
          set.add(`${"abcdefgh"[f]}${8 - r}`);
          f += 1;
        }
      }
    });
    return set;
  }, [fen]);

  const config: Config = useMemo(
    () => ({
      fen,
      orientation,
      viewOnly: !onToggle,
      movable: { color: undefined, free: false },
      draggable: { enabled: false },
      selectable: { enabled: false },
      highlight: { lastMove: false, check: true },
      drawable: { enabled: false, visible: true },
      events: {
        select: (key: Key) => {
          if (onToggle && occupied.has(key)) onToggle(key);
        },
      },
    }),
    [fen, orientation, onToggle, occupied],
  );

  const shapes: DrawShape[] = useMemo(() => {
    const out: DrawShape[] = [];
    if (reveal) {
      for (const sq of new Set([...reveal, ...selected])) {
        const hit = reveal.includes(sq) && selected.includes(sq);
        const missed = reveal.includes(sq) && !selected.includes(sq);
        out.push({ orig: sq as Key, brush: hit ? "green" : missed ? "blue" : "red" });
      }
    } else {
      for (const sq of selected) out.push({ orig: sq as Key, brush: "green" });
    }
    for (const sq of highlight) out.push({ orig: sq as Key, brush: "yellow" });
    return out;
  }, [selected, reveal, highlight]);

  return <Board config={config} shapes={shapes} />;
}
