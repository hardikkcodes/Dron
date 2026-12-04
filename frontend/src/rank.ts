/**
 * Rank titles and colours by rating — the same 8 bands as the course levels
 * (backend/app/curriculum.py LEVELS; keep them in sync).
 */
export interface Rank {
  title: string;
  color: string;
  cls: string;
  level: number;
}

const RANKS: [number, string, string][] = [
  [2200, "Grandmaster", "r-gm"],
  [2000, "International Master", "r-im"],
  [1800, "Master", "r-master"],
  [1600, "Candidate Master", "r-cm"],
  [1400, "Expert", "r-expert"],
  [1200, "Specialist", "r-specialist"],
  [1000, "Pupil", "r-pupil"],
  [0, "Newbie", "r-newbie"],
];

const COLORS: Record<string, string> = {
  "r-gm": "#ff0000", "r-im": "#ff5500", "r-master": "#ff8c00", "r-cm": "#aa00aa", "r-expert": "#0000ff",
  "r-specialist": "#03a89e", "r-pupil": "#008000", "r-newbie": "#808080",
};

/** Class name for a course level index (0-based). */
export const LEVEL_CLASS = ["r-newbie", "r-pupil", "r-specialist", "r-expert", "r-cm", "r-master", "r-im", "r-gm"];

export function rankOf(rating: number): Rank {
  const i = RANKS.findIndex(([min]) => rating >= min);
  const [, title, cls] = RANKS[i];
  return { title, cls, color: COLORS[cls], level: RANKS.length - 1 - i };
}
