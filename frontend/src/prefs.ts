/** Per-device look & feel preferences (board theme). */

export const BOARD_THEMES = [
  { key: "walnut", name: "Walnut", light: "#f0d9b5", dark: "#b58863" },
  { key: "emerald", name: "Emerald", light: "#ebecd0", dark: "#739552" },
  { key: "ocean", name: "Ocean", light: "#dee3e6", dark: "#8ca2ad" },
  { key: "midnight", name: "Midnight", light: "#c3c9d4", dark: "#5c6b84" },
] as const;
export type BoardTheme = (typeof BOARD_THEMES)[number]["key"];

const KEY = "ct.board";

export function getBoardTheme(): BoardTheme {
  try {
    const v = localStorage.getItem(KEY) as BoardTheme | null;
    return v && BOARD_THEMES.some((t) => t.key === v) ? v : "walnut";
  } catch {
    return "walnut";
  }
}

export function applyBoardTheme(theme: BoardTheme = getBoardTheme()): void {
  document.documentElement.dataset.board = theme;
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    /* ignore */
  }
}
