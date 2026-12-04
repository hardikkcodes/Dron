import { Chess } from "chess.js";
import type { DrawShape } from "chessground/draw";
import type { Key } from "chessground/types";

export function legalDests(game: Chess): Map<Key, Key[]> {
  const dests = new Map<Key, Key[]>();
  for (const m of game.moves({ verbose: true })) {
    const list = dests.get(m.from as Key) ?? [];
    list.push(m.to as Key);
    dests.set(m.from as Key, list);
  }
  return dests;
}

export function turnColor(game: Chess): "white" | "black" {
  return game.turn() === "w" ? "white" : "black";
}

export function uciArrow(uci: string | null | undefined, brush = "green"): DrawShape[] {
  if (!uci || uci.length < 4) return [];
  return [{ orig: uci.slice(0, 2) as Key, dest: uci.slice(2, 4) as Key, brush }];
}

export function uciSquares(uci: string): [Key, Key] {
  return [uci.slice(0, 2) as Key, uci.slice(2, 4) as Key];
}

export function moveLabel(ply: number, san: string): string {
  const n = Math.ceil(ply / 2);
  return ply % 2 === 1 ? `${n}. ${san}` : `${n}... ${san}`;
}
