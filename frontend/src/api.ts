// ----------------------------------------------------------------- helpers

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    let msg = res.status >= 500 ? "Dron's engine hit an error — please try again." : `Request failed (${res.status})`;
    try {
      const body = await res.json();
      msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      /* ignore */
    }
    throw new Error(msg);
  }
  return res.json();
}

// ------------------------------------------------------------------ engine

export interface EngineLine {
  move_uci: string;
  move_san: string;
  score_cp: number | null; // White's point of view
  mate: number | null; // White's point of view
  pv_san: string;
}

export interface Analysis {
  fen: string;
  depth: number;
  lines: EngineLine[];
}

export function analyze(fen: string, depth = 18, multipv = 3, signal?: AbortSignal): Promise<Analysis> {
  return request("/api/analyze", { method: "POST", body: JSON.stringify({ fen, depth, multipv }), signal });
}

/** Human-readable score, e.g. "+0.34" or "#3" / "#-2". */
export function formatScore(line: EngineLine): string {
  if (line.mate !== null) return `#${line.mate}`;
  const cp = line.score_cp ?? 0;
  return `${cp >= 0 ? "+" : ""}${(cp / 100).toFixed(2)}`;
}

/** White's share of the eval bar, 0..1, using the Lichess win-probability curve. */
export function whiteShare(line: EngineLine | undefined): number {
  if (!line) return 0.5;
  if (line.mate !== null) return line.mate > 0 ? 1 : 0;
  return winShare(line.score_cp ?? 0);
}

export function winShare(cp: number): number {
  const c = Math.max(-1000, Math.min(1000, cp));
  return 1 / (1 + Math.exp(-0.00368208 * c));
}

export function formatCp(cp: number): string {
  if (cp >= 9000) return "#";
  if (cp <= -9000) return "-#";
  return `${cp >= 0 ? "+" : ""}${(cp / 100).toFixed(1)}`;
}

// ------------------------------------------------------------------- games

export type Source = "lichess" | "chesscom";
export type GameStatus = "new" | "queued" | "analyzing" | "done" | "error";
export type MoveClass = "inaccuracy" | "mistake" | "blunder" | null;

export interface GameSummary {
  id: string;
  source: Source;
  user_color: "white" | "black";
  white: string;
  black: string;
  white_elo: number | null;
  black_elo: number | null;
  result: string;
  user_result: "win" | "loss" | "draw" | "unknown";
  speed: string;
  time_control: string;
  played_at: number;
  eco: string | null;
  opening: string | null;
  url: string;
  status: GameStatus;
  accuracy: number | null;
  progress: number | null;
}

export interface MoveRow {
  ply: number;
  color: "white" | "black";
  san: string;
  uci: string;
  fen_before: string;
  fen_after: string;
  cp_after: number;
  win_after: number;
  best_uci: string | null;
  best_san: string | null;
  best_pv: string;
  drop: number;
  accuracy: number;
  class: MoveClass;
  tags: string[];
  phase: "opening" | "middlegame" | "endgame";
}

export interface SideSummary {
  accuracy: number | null;
  inaccuracy: number;
  mistake: number;
  blunder: number;
}

export interface GameReport {
  start_fen: string;
  user_color: "white" | "black";
  depth: number;
  moves: MoveRow[];
  white: SideSummary;
  black: SideSummary;
  phases: Partial<Record<"opening" | "middlegame" | "endgame", { moves: number; accuracy: number; mistakes: number }>>;
  critical_plies: number[];
  train_themes: string[];
  lessons: string[];
}

export interface GameDetail extends GameSummary {
  analysis: GameReport | null;
}

export const getProfile = () => request<{ lichess: string | null; chesscom: string | null }>("/api/profile");
export const listGames = () => request<GameSummary[]>("/api/games");
export const getGame = (id: string) => request<GameDetail>(`/api/games/${encodeURIComponent(id)}`);
export const analyzeGame = (id: string) =>
  request<{ queued: boolean }>(`/api/games/${encodeURIComponent(id)}/analyze`, { method: "POST" });
export const importGames = (source: Source, username: string, max_games: number) =>
  request<{ fetched: number; new: number; queued?: number }>("/api/games/import", {
    method: "POST",
    body: JSON.stringify({ source, username, max_games, analyze: true }),
  });

// ----------------------------------------------------------------- puzzles

export type Difficulty = "auto" | "easier" | "normal" | "harder";

export interface Puzzle {
  id: string;
  fen: string;
  moves: string[];
  rating: number;
  themes: { key: string; name: string }[];
  game_url: string;
  openings: string[];
  your_rating: number;
  focus?: string | null;
  reason?: string;
  recent_success?: number | null;
}

export interface AttemptResult {
  rated: boolean;
  rating: number;
  delta: number;
  themes: { key: string; name: string; rating: number; delta: number }[];
}

export const nextPuzzle = (theme: string | null, difficulty: Difficulty, smart = true) => {
  const q = new URLSearchParams({ difficulty, smart: String(smart) });
  if (theme) q.set("theme", theme);
  return request<Puzzle>(`/api/puzzles/next?${q}`);
};

export const recordAttempt = (id: string, solved: boolean, time_ms: number, theme: string | null) =>
  request<AttemptResult>(`/api/puzzles/${id}/attempt`, {
    method: "POST",
    body: JSON.stringify({ solved, time_ms, theme }),
  });

// ------------------------------------------------------------------ skills

export interface ThemeSkill {
  key: string;
  name: string;
  rating: number | null;
  rd: number | null;
  attempts: number;
  solved: number;
}

export interface SkillsOverview {
  overall: { rating: number; rd: number; attempts: number; solved: number };
  recent: { attempts: number; solved: number };
  groups: { name: string; themes: ThemeSkill[] }[];
}

export const getSkills = () => request<SkillsOverview>("/api/skills");

// ----------------------------------------------------------------- reviews

export interface MistakePuzzle {
  id: string;
  game_id: string;
  ply: number;
  fen: string;
  played_uci: string;
  played_san: string;
  best_uci: string;
  best_san: string;
  accepted: string[];
  line_san: string;
  drop: number;
  phase: string;
  tags: { key: string; label: string; theme: string | null }[];
  opponent: string;
  user_color: "white" | "black";
  played_at: number;
  opening: string | null;
  url: string;
}

export interface ReviewItem {
  item_id: number;
  kind: "puzzle" | "mistake";
  reps: number;
  lapses: number;
  remaining: number;
  puzzle?: Pick<Puzzle, "id" | "fen" | "moves" | "rating" | "themes" | "game_url">;
  mistake?: MistakePuzzle;
}

export const nextReview = (exclude?: number) =>
  request<ReviewItem>(`/api/review/next${exclude ? `?exclude=${exclude}` : ""}`);
export const answerReview = (id: number, solved: boolean, time_ms: number) =>
  request<{ grade: number; due: number; next_in_days: number }>(`/api/review/${id}/answer`, {
    method: "POST",
    body: JSON.stringify({ solved, time_ms }),
  });

// -------------------------------------------------------------------- plan

export interface PlanTask {
  key: string;
  title: string;
  detail: string;
  done: boolean;
  progress?: number;
  minutes?: number;
  action: CoachAction;
}

export interface CoachAction {
  type:
    | "import" | "review" | "puzzles" | "theme" | "game" | "drill" | "openings" | "play"
    | "endgames" | "endgame" | "repertoire";
  theme?: string;
  game_id?: string;
  lesson?: string;
}

export interface Insight {
  icon: string;
  tone: "good" | "warn";
  title: string;
  text: string;
  action: CoachAction;
  cta: string;
}

export interface SkillBrief {
  key: string;
  name: string;
  rating: number;
  attempts: number;
}

export interface Plan {
  tasks: PlanTask[];
  extra: PlanTask[];
  minutes: { budget: number; planned: number };
  profile: CoachProfile;
  insights: Insight[];
  endgames: { completed: number; total: number };
  today: { puzzles: number; solved: number; goal: number; reviews: number };
  streak: number;
  rating: { current: number; provisional: boolean; history: { day: string; rating: number }[] };
  reviews_due: number;
  weakest: SkillBrief[];
  strongest: SkillBrief[];
  from_games: { key: string; name: string; count: number }[];
  games: { total: number; analyzing: number };
}

export const getPlan = () => request<Plan>("/api/plan");
export const setDailyGoal = (daily_goal: number) =>
  request<{ ok: boolean }>("/api/settings", { method: "PUT", body: JSON.stringify({ daily_goal }) });
export const getGameMistakes = (id: string) => request<ReviewItem[]>(`/api/games/${encodeURIComponent(id)}/mistakes`);

export interface OpeningCheck {
  has_repertoire: boolean;
  event?: "end" | "you_deviated" | "opponent_deviated" | "followed" | null;
  ply?: number;
  played?: string;
  expected?: string | null;
  moves?: string[];
  message?: string;
}
export const getOpeningCheck = (id: string) =>
  request<OpeningCheck>(`/api/games/${encodeURIComponent(id)}/opening-check`);

// -------------------------------------------------------------------- play

export interface PlayState {
  id: number;
  user_color: "white" | "black";
  bot_rating: number;
  start_fen: string;
  moves: string[];
  sans: string[];
  fen: string;
  status: "playing" | "finished";
  result: string | null;
  reason: string | null;
  game_id: string | null;
  analysis: { status: GameStatus; accuracy: number | null; mistakes: number; ready: boolean } | null;
  your_rating: number;
  your_rating_provisional: boolean;
  opening: { eco: string; name: string } | null;
  /** Timed games (Phase 7e). */
  clock?: { base: number; inc: number; white_ms: number; black_ms: number; turn_started: number; server_now: number } | null;
  tournament?: { id: number; round: number } | null;
}

export interface PlayInfo {
  rating: number;
  provisional: boolean;
  suggested_bot: number;
  stretch: number;
  games_played: number;
  recent: { id: number; user_color: string; bot_rating: number; result: string; reason: string; game_id: string | null; created_at: number }[];
}

export const getPlayInfo = () => request<PlayInfo>("/api/play/info");
export const getCurrentPlay = () => request<PlayState>("/api/play/current");
export const getPlay = (id: number) => request<PlayState>(`/api/play/${id}`);
export const newPlay = (color: "white" | "black" | "random", bot_rating: number | null, moves: string[] = [], tc: string | null = null) =>
  request<PlayState>("/api/play/new", { method: "POST", body: JSON.stringify({ color, bot_rating, moves, tc }) });
export const flagPlay = (id: number) => request<PlayState>(`/api/play/${id}/flag`, { method: "POST" });
export interface TimeUse {
  timed: boolean;
  tc?: string;
  moves: { ply: number; san: string; seconds: number; clock_left: number; class: string | null; drop: number | null }[];
  insights: string[];
}
export const getTimeUse = (id: number) => request<TimeUse>(`/api/play/${id}/time`);
export const safetyCheck = (fen: string, uci: string) =>
  request<{ ok: boolean; warnings: string[] }>("/api/teaching/safety-check", { method: "POST", body: JSON.stringify({ fen, uci }) });
export const TIME_CONTROLS = ["5+3", "10+0", "10+5", "15+10", "30+0", "30+20"] as const;
export const playMove = (id: number, uci: string) =>
  request<PlayState>(`/api/play/${id}/move`, { method: "POST", body: JSON.stringify({ uci }) });
export const resignPlay = (id: number) => request<PlayState>(`/api/play/${id}/resign`, { method: "POST" });

// ---------------------------------------------------------------- openings

export interface ExplorerMove {
  uci: string;
  san: string;
  db: { games: number; white: number; draws: number; black: number; avg_rating?: number } | null;
  yours: { games: number; wins: number; draws: number; losses: number; score: number | null } | null;
  rep: { color: "white" | "black"; id: number; is_user: boolean }[];
  lines: { eco: string; name: string; ply: number }[];
}

export interface Explore {
  fen: string;
  moves: string[];
  opening: { eco: string; name: string } | null;
  source: "masters" | "lichess" | "none";
  rating_band: string | null;
  explorer_available: boolean;
  totals: { white: number; draws: number; black: number } | null;
  candidates: ExplorerMove[];
}

export const explore = (moves: string[], source: "masters" | "lichess" | "none") =>
  request<Explore>(`/api/openings/explore?moves=${moves.join(",")}&source=${source}`);

export interface MyOpening {
  color: "white" | "black";
  name: string;
  games: number;
  wins: number;
  draws: number;
  losses: number;
  score: number;
  accuracy: number | null;
}
export const getMyOpenings = () => request<MyOpening[]>("/api/openings/mine");

export interface RepMove {
  id: number;
  epd: string;
  uci: string;
  san: string;
  line: string;
  is_user: number;
}
export interface Repertoire {
  color: "white" | "black";
  moves: RepMove[];
  due: number;
  user_moves: number;
}
export const getRepertoire = (color: "white" | "black") => request<Repertoire>(`/api/repertoire/${color}`);
export const addRepertoireLine = (color: "white" | "black", moves: string[]) =>
  request<{ added: number; replaced: string[] }>("/api/repertoire", {
    method: "POST",
    body: JSON.stringify({ color, moves }),
  });
export const deleteRepertoireMove = (id: number) =>
  request<{ deleted: number }>(`/api/repertoire/${id}`, { method: "DELETE" });

export interface DrillItem {
  item_id: number;
  rep_id: number;
  color: "white" | "black";
  line: string[];
  line_san: string[];
  fen: string;
  uci: string;
  san: string;
  opening: { eco: string; name: string } | null;
  remaining: number;
  reps: number;
}
export const nextDrill = (color: "white" | "black" | null, exclude?: number, practice = false) => {
  const q = new URLSearchParams({ practice: String(practice) });
  if (color) q.set("color", color);
  if (exclude) q.set("exclude", String(exclude));
  return request<DrillItem>(`/api/repertoire/drill/next?${q}`);
};

// ---------------------------------------------------------------- endgames

export interface EndgameLesson {
  id: string;
  title: string;
  goal: "win" | "draw";
  fen: string;
  tips: string[];
  attempts: number;
  completions: number;
  best_mistakes: number | null;
  done: boolean;
  due: boolean;
}

export interface Conversion {
  id: string;
  game_id: string;
  fen: string;
  ply: number;
  opponent: string;
  result: string;
  played_at: number;
  win_chance: number;
  converted_in_game: boolean;
  pieces: number;
  completions: number;
}

export interface EndgameOverview {
  chapters: { id: string; title: string; blurb: string; lessons: EndgameLesson[] }[];
  total: number;
  completed: number;
  next: EndgameLesson | null;
  due: string[];
  conversions: Conversion[];
}

export interface EndgameSession {
  id: string;
  key: string;
  title: string;
  fen: string;
  user_color: "white" | "black";
  goal: "win" | "draw";
  finish: "mate" | "promote" | "hold" | "convert";
  hold_moves: number;
  user_moves: number;
  mistakes: number;
  hints: number;
  status: "playing" | "success" | "failed";
  message: string;
  mode: "tablebase" | "engine";
  last_move: string | null;
  dtm: number | null;
  lesson_id: string | null;
  rejected?: boolean;
  rejected_move?: string;
  reply?: string | null;
}

export const getEndgames = () => request<EndgameOverview>("/api/endgames");
export const startEndgame = (body: { lesson_id?: string; conversion_id?: string }) =>
  request<EndgameSession>("/api/endgames/start", { method: "POST", body: JSON.stringify(body) });
export const endgameMove = (id: string, uci: string) =>
  request<EndgameSession>(`/api/endgames/${id}/move`, { method: "POST", body: JSON.stringify({ uci }) });
export const endgameHint = (id: string) =>
  request<{ uci: string | null; san: string | null }>(`/api/endgames/${id}/hint`, { method: "POST" });

// ------------------------------------------------------------ coach profile

export type FocusArea = "tactics" | "openings" | "middlegame" | "endgames" | "play";
export interface CoachProfile {
  onboarded: boolean;
  level: "beginner" | "intermediate" | "advanced";
  target_rating: number | null;
  minutes: number;
  focus: FocusArea[];
  time_control: "bullet" | "blitz" | "rapid" | "classical";
  /** Training days a week (3–7) — sets the weekly rhythm. */
  days_per_week: number;
  format: "otb_classical" | "otb_rapid" | "online_rapid" | "online_blitz" | null;
  goal_date: string | null;
  event_name: string | null;
  event_date: string | null;
}
export const getCoachProfile = () => request<CoachProfile>("/api/coach/profile");
/** Optional fields the server clears when sent "" (null means "leave unchanged"). */
const CLEARABLE = ["format", "goal_date", "event_name", "event_date"] as const;
const profileBody = (p: Partial<CoachProfile>) => {
  const out: Record<string, unknown> = { ...p };
  for (const k of CLEARABLE) if (k in p && p[k] === null) out[k] = "";
  return JSON.stringify(out);
};
export const saveCoachProfile = (p: Partial<CoachProfile>) =>
  request<CoachProfile>("/api/coach/profile", { method: "PUT", body: profileBody(p) });

// ---------------------------------------------------- syllabus & sessions

export interface SessionStep {
  id: string;
  kind: "puzzles" | "review" | "endgame" | "drill" | "build" | "play" | "lesson" | "learn" | "guided" | "spot" | "test" | "lines" | "linequiz" | "guess";
  title: string;
  subtitle: string;
  minutes: number;
  params: {
    theme?: string | null;
    count?: number;
    difficulty?: Difficulty;
    lesson_id?: string;
    conversion_id?: string;
    color?: "white" | "black";
    /** Teaching steps (Phase 7b). */
    unit_id?: string;
    unit_step?: "mix" | "drill";
    mixed?: boolean;
    game_id?: string;
    mode?: "guided" | "drill";
    test_kind?: "test" | "retention" | "refresher";
    /** Sparring: start a game against Dron from this line, as this colour. */
    moves?: string[];
  };
  module_id?: string;
  module?: string;
  /** warmup | review | main | calc | extra (optional bonus) — the day is complete when every "main" step is done. */
  block?: "warmup" | "review" | "main" | "calc" | "extra";
  done: boolean;
}

export interface Session {
  date: string;
  budget: number;
  steps: SessionStep[];
  active_modules: string[];
  /** One-off practice (not today's saved session). */
  ephemeral?: boolean;
  /** Weekly-rhythm sessions (Phase 7); older saved sessions don't have these. */
  day_type?: DayType;
  day_title?: string;
  day_blurb?: string;
}

export type DayType = "learn" | "practise" | "calculation" | "openings" | "endgame_strategy" | "mixed" | "apply" | "review" | "free";
export type Track = "tactics" | "calculation" | "openings" | "strategy" | "endgames" | "competition";

export interface WeekSummary {
  event?: { name: string; date: string; days: number } | null;
  week_start: string;
  week_no: number;
  today: string;
  type: DayType;
  title: string;
  blurb: string;
  strip: { type: DayType; label: string; status: "done" | "today" | "upcoming" }[];
  level: { index: number; title: string; color: string; progress: number; count: number };
  theme: { id: string; title: string; desc: string } | null;
  units: Record<string, { id: string; title: string; track: Track } | null>;
}

export interface ModuleInfo {
  id: string;
  title: string;
  kind: string;
  area: string;
  desc: string;
  progress: number;
  mastered: boolean;
  checks: { label: string; done: boolean }[];
  why: string[];
  active: boolean;
  gap: boolean;
  tested_out: boolean;
  themes?: string[] | null;
  lessons?: string[] | null;
  track: Track;
  level: number;
  /** Borrowed from the next level because its track has nothing left at yours. */
  preview: boolean;
  claimed: boolean;
  /** Phase 7b seven-step path (tactics & safety units); null for other kinds. */
  steps: UnitStep[] | null;
  next_step: UnitStepKey | "refresher" | null;
  shaky: boolean;
  shaky_detail: string | null;
  can_test_out: boolean;
  /** Opening school (7c). */
  soon?: boolean;
  color?: "white" | "black" | null;
  lines?: { name: string; san: string }[] | null;
}

export type UnitStepKey = "learn" | "guided" | "drill" | "mix" | "test" | "use" | "remember";
export interface UnitStep {
  key: UnitStepKey;
  label: string;
  status: "todo" | "done" | "skipped" | "na" | "locked";
  detail: string;
  progress: number;
}
export interface UnitDetail extends ModuleInfo {
  level_title: string;
  track_title: string;
}

export interface AiStatus {
  available: boolean;
  model: string | null;
  installed: boolean;
}

export interface Today {
  session: Session;
  message: { text: string; source: "ai" | "coach" };
  streak: number;
  rating: number;
  play_rating: number;
  level: { title: string; index: number; progress: number; color: string; count: number };
  week: WeekSummary;
  letter: { week_start: string; lines: string[] };
  promotion?: { from: number; to: number; title: string } | null;
  active: ModuleInfo[];
  ai: AiStatus;
  user: UserInfo;
  games: number;
}

export interface Learner {
  pace: "fast" | "normal" | "slow";
  retention: number | null;
  fatigue: boolean;
  best_hour: number | null;
  evidence: string[];
}

export interface CourseLevel {
  id: string;
  title: string;
  blurb: string;
  color: string;
  lo: number;
  hi: number;
  target: number;
  index: number;
  status: "done" | "current" | "skipped" | "locked";
  progress: number;
  units: ModuleInfo[];
}

export interface Course {
  levels: CourseLevel[];
  current_level: number;
  placement: number;
  queue: ModuleInfo[];
  active: ModuleInfo[];
  learner: Learner;
  reps: number;
  tracks: Record<Track, string>;
  week: WeekSummary;
}

export interface Me {
  learner: Learner;
  rating: number;
  play_rating: number;
  streak: number;
  totals: { puzzles: number; reviews: number; games: number; bot_games: number };
  profile: CoachProfile;
  ai: AiStatus;
  user: UserInfo;
}

export const getToday = () => request<Today | Preparing>("/api/today");
export const markStep = (id: string, done = true, result?: Record<string, unknown>) =>
  request<Session>(`/api/session/step/${id}`, { method: "POST", body: JSON.stringify({ done, result }) });
export const rebuildSession = () => request<Session>("/api/session/rebuild", { method: "POST" });
export const getCourse = () => request<Course | Preparing>("/api/course");
export const practiceModule = (id: string) => request<Session>(`/api/syllabus/practice/${id}`, { method: "POST" });
export const getMe = () => request<Me>("/api/me");
export const explainMistake = (id: string) =>
  request<{ text: string; source: "ai" | "coach" }>(`/api/coach/explain?mistake_id=${encodeURIComponent(id)}`);
export const gameSummary = (id: string) =>
  request<{ text: string; source: "ai" | "coach" }>(`/api/coach/game-summary/${encodeURIComponent(id)}`);

export const markGameReviewed = (id: string) =>
  request<{ ok: boolean }>(`/api/games/${encodeURIComponent(id)}/reviewed`, { method: "POST" });

// -------------------------------------------------------------- onboarding

export interface PlatformRatings {
  ok: boolean;
  username: string;
  ratings: Record<string, { rating: number | null; games: number | null; provisional?: boolean; best?: number }>;
  total_games: number | null;
  error?: string;
}

export interface OnboardingStatus {
  import: {
    running: boolean;
    platforms: Record<string, { status: "importing" | "done" | "error"; imported: number; new: number; error: string | null; username: string }>;
  };
  ratings: Record<string, PlatformRatings>;
  analysis: { total: number; done: number; errors: number; eta_minutes: number };
}

export interface Catalog {
  openings: { id: string; name: string; side: "white" | "black"; moves: string[]; san: string; fen: string }[];
  tactics: { key: string; name: string; fen: string | null; arrow: string | null; orientation: "white" | "black" }[];
  endgames: { id: string; title: string; fen: string; goal: "win" | "draw"; orientation: "white" | "black" }[];
  concepts: { key: string; name: string; group: string }[];
  issues: { key: string; label: string }[];
}

export interface AssessmentData {
  openings_play?: string[];
  openings_know?: string[];
  endgames_known?: string[];
  tactics_known?: string[];
  concepts_known?: string[];
  struggle_phases?: ("opening" | "middlegame" | "endgame")[];
  issues?: string[];
  notes?: string;
}

export interface OnboardingSummary {
  ratings: Record<string, PlatformRatings>;
  games: { total: number; analyzed: number; results: Record<string, number> };
  accuracy: number | null;
  phases: Record<string, number>;
  weakest_phase: string | null;
  top_mistakes: { key: string; label: string; count: number }[];
  assessment: AssessmentData;
  observations: string[];
  profile: CoachProfile;
}

export const checkAccount = (source: "lichess" | "chesscom", username: string) =>
  request<PlatformRatings>(`/api/onboarding/check?source=${source}&username=${encodeURIComponent(username)}`);
export const startImport = (accounts: { lichess?: string; chesscom?: string }) =>
  request<OnboardingStatus>("/api/onboarding/import", { method: "POST", body: JSON.stringify(accounts) });
export const onboardingStatus = () => request<OnboardingStatus>("/api/onboarding/status");
export const getCatalog = () => request<Catalog>("/api/onboarding/catalog");
export const saveAssessment = (a: AssessmentData) =>
  request<AssessmentData>("/api/onboarding/assessment", { method: "POST", body: JSON.stringify(a) });
export const getSummary = () => request<OnboardingSummary>("/api/onboarding/summary");
export const completeOnboarding = (p: Partial<CoachProfile>) =>
  request<{ profile: CoachProfile; syllabus: unknown }>("/api/onboarding/complete", { method: "POST", body: profileBody(p) });

// ---------------------------------------------------------- explanations

export interface Explanation {
  move: string;
  verdict: "best" | "mistake" | "inaccuracy" | "ok";
  best_san: string;
  line: string;
  refutation?: string;
  text: string;
  source: "ai" | "coach";
}
export const explainMove = (fen: string, move: string, themes?: string[]) =>
  request<Explanation>("/api/explain", { method: "POST", body: JSON.stringify({ fen, move, themes }) });

// ----------------------------------------------------------------- lessons

export interface LessonLine { uci: string[]; san: string[]; fens: string[]; final_fen: string }
export interface LessonStep {
  type: "text" | "walk" | "play" | "judgment" | "puzzles";
  text?: string;
  fen?: string;
  moves?: string;
  line?: LessonLine;
  orientation?: "white" | "black";
  arrows?: string[];
  comments?: Record<string, string>;
  side?: "white" | "black";
  intro?: string;
  kind?: "queen" | "minor" | "rook";
  count?: number;
  theme?: string;
}
export interface Lesson {
  id: string;
  group: "openings" | "traps" | "middlegame" | "defense";
  title: string;
  summary: string;
  side?: "white" | "black";
  steps: LessonStep[];
}
export interface LessonListItem {
  id: string; group: Lesson["group"]; title: string; summary: string; opening?: string; side?: string;
  steps: number; done: boolean; best_score: number | null;
}
export const getLessons = () => request<LessonListItem[]>("/api/lessons");
export const getLesson = (id: string) => request<Lesson>(`/api/lessons/${id}`);
export const completeLesson = (id: string, score: number) =>
  request<unknown>(`/api/lessons/${id}/complete`, { method: "POST", body: JSON.stringify({ score }) });

export interface JudgmentQuiz {
  id: string; fen: string; trade_uci: string; trade_san: string; phase: string; material: number; orientation: "white" | "black";
}
export const getJudgment = (kind: "queen" | "minor" | "rook", count: number) =>
  request<JudgmentQuiz[]>(`/api/judgment?kind=${kind}&count=${count}`);
export const answerJudgment = (id: string, choice: "trade" | "keep") =>
  request<{ correct: boolean; answer: "trade" | "keep"; best_san: string; best_line: string; text: string; source: "ai" | "coach" }>(
    `/api/judgment/${encodeURIComponent(id)}/answer`, { method: "POST", body: JSON.stringify({ choice }) });

// --------------------------------------------------------------- readiness

export interface Readiness {
  ready: boolean;
  importing: boolean;
  total: number;
  done: number;
  errors: number;
  pending: number;
  eta_minutes: number;
  platforms: Record<string, { status: "importing" | "done" | "error"; imported: number; new: number; username: string }>;
}
export interface Preparing { preparing: true; readiness: Readiness }
export const isPreparing = (x: unknown): x is Preparing => !!x && (x as Preparing).preparing === true;
export const getReadiness = () => request<Readiness>("/api/readiness");

// -------------------------------------------------------------------- you

export interface UserInfo {
  name: string;
  avatar: string | null; // URL of your display picture
}

export const getUser = () => request<UserInfo>("/api/user");
export const saveUserName = (name: string) => request<UserInfo>("/api/user", { method: "PUT", body: JSON.stringify({ name }) });
export const uploadAvatar = (data: string) =>
  request<UserInfo>("/api/user/avatar", { method: "POST", body: JSON.stringify({ data }) });
export const removeAvatar = () => request<UserInfo>("/api/user/avatar", { method: "DELETE" });

// ------------------------------------------------------------- teaching (7b)

export interface LearnCard {
  title: string;
  text: string;
  quiz?: { q: string; options: string[]; answer: number; explain: string };
}
export interface LearnExample {
  fen: string;
  orientation: "white" | "black";
  highlight: string[];
  moves: string[];
  steps: { fen: string; text: string; move?: string }[];
}
export interface LearnData {
  unit_id: string;
  intro: string;
  cards: LearnCard[];
  examples: LearnExample[];
}
export interface GuidedNext {
  puzzle: Puzzle;
  hints: { question: string; squares: string[]; piece: string };
  solved: number;
  goal: number;
}
export interface SpotPosition {
  fen: string;
  answer?: string[];
  orientation: "white" | "black";
}
export type TestItem =
  | { type: "puzzle"; puzzle: Puzzle; decoy?: boolean }
  | { type: "spot"; fen: string; orientation: "white" | "black" }
  | { type: "move"; fen: string; moves: string[]; orientation: "white" | "black"; line: string };
export interface TestStart {
  id: number;
  unit_id: string;
  kind: "test" | "retention" | "refresher" | "placement" | "exam" | "monthly" | "contest";
  items: TestItem[];
  time_limit: number;
  pass_pct: number;
  title: string;
}
export interface TestResult {
  id: number;
  kind: string;
  unit_id: string;
  score: number;
  total: number;
  passed: boolean;
  pass_pct: number;
  time_limit: number;
  results: { ok: boolean; correct: boolean; in_time: boolean; answer?: string[]; selected?: string[]; decoy?: boolean; track?: string }[];
  /** Assessment extras (7f). */
  placement_level?: number;
  placement_title?: string;
  level?: number;
  level_title?: string;
  promoted_to?: string;
  tracks?: { key: string; title: string; score: number }[];
  previous?: { key: string; title: string; score: number }[] | null;
  week?: string;
  points?: number;
  max_points?: number;
  rating_after?: number;
  rating_before?: number | null;
}

const T = "/api/teaching";
const post = (body: unknown) => ({ method: "POST", body: JSON.stringify(body) });
export const getUnit = (id: string) => request<UnitDetail>(`${T}/units/${id}`);
export const unitSession = (id: string, step?: string) =>
  request<Session>(`${T}/units/${id}/next${step ? `?step=${step}` : ""}`, { method: "POST" });
export const getLearn = (id: string) => request<LearnData>(`${T}/units/${id}/learn`);
export const completeLearn = (id: string) => request<{ ok: boolean }>(`${T}/units/${id}/learn/complete`, { method: "POST" });
export const guidedNext = (id: string) => request<GuidedNext>(`${T}/units/${id}/guided/next`);
export const guidedResult = (id: string, puzzle_id: string, solved: boolean, hints: number) =>
  request<{ solved: number; goal: number }>(`${T}/units/${id}/guided/result`, post({ puzzle_id, solved, hints }));
export const mixResult = (id: string, solved: number, total: number) =>
  request<{ ok: boolean }>(`${T}/units/${id}/mix`, post({ solved, total }));
export const spotPositions = (count: number) => request<SpotPosition[]>(`${T}/spot?count=${count}`);
export const spotResult = (id: string, mode: "guided" | "drill", correct: boolean) =>
  request<{ solved?: number; goal?: number; accuracy?: number; count?: number }>(`${T}/units/${id}/spot`, post({ mode, correct }));
export const startTest = (id: string, kind: TestStart["kind"]) => request<TestStart>(`${T}/units/${id}/test`, post({ kind }));
export const finishTest = (aid: number, answers: Record<string, unknown>[]) =>
  request<TestResult>(`${T}/tests/${aid}/finish`, post({ answers }));
export const gameCourseLinks = (gameId: string) =>
  request<{ links: { motif: string; label: string; unit_id: string; unit: string }[] }>(`${T}/games/${encodeURIComponent(gameId)}`);

// ------------------------------------------------------------- opening school (7c)

export interface OpeningLines {
  unit_id: string;
  title: string;
  color: "white" | "black";
  lines: { name: string; moves: string[]; san: string; done: boolean }[];
  replaced: string[];
  added: number;
  /** Second weapon: trained on its own, not written into your main repertoire. */
  weapon: boolean;
  clash: string | null;
}
export interface QuizPosition {
  fen: string;
  moves: string[];
  orientation: "white" | "black";
  unit: string;
  line: string;
  san: string;
  history: string[];
}
export const getOpeningLines = (id: string) => request<OpeningLines>(`/api/openings/units/${id}/lines`);
export const openingLineDone = (id: string, name: string) =>
  request<{ done: number; total: number }>(`/api/openings/units/${id}/lines/done`, { method: "POST", body: JSON.stringify({ name }) });
export const openingQuiz = (id: string, count: number, mixed = true) =>
  request<QuizPosition[]>(`/api/openings/units/${id}/quiz?count=${count}&mixed=${mixed}`);
export const openingDrillResult = (id: string, solved: number, total: number) =>
  request<{ ok: boolean }>(`/api/openings/units/${id}/drill`, { method: "POST", body: JSON.stringify({ solved, total }) });

// ------------------------------------------------------------- model games (7d)

export interface ModelGameInfo {
  id: string;
  title: string;
  white: string;
  black: string;
  year: number;
  event: string;
  opening: string;
  side: "white" | "black";
  themes: string[];
  summary: string;
  best: number;
  plays: number;
  plies: number;
}
export interface ModelGame extends Omit<ModelGameInfo, "plays" | "plies"> {
  from_ply: number;
  spar: number;
  moves: string[];
  san: string[];
  notes: Record<string, string>;
}
export interface GuessVerdict {
  credit: number;
  master: string;
  master_san: string;
  same: boolean;
  verdict: string;
  loss_cp?: number | null;
}
export const listModelGames = () => request<ModelGameInfo[]>("/api/model-games");
export const getModelGame = (id: string) => request<ModelGame>(`/api/model-games/${id}`);
export const judgeGuess = (id: string, ply: number, uci: string) =>
  request<GuessVerdict>(`/api/model-games/${id}/judge`, { method: "POST", body: JSON.stringify({ ply, uci }) });
export const finishModelGame = (id: string, credit: number, total: number) =>
  request<{ share: number; passed: boolean }>(`/api/model-games/${id}/finish`, { method: "POST", body: JSON.stringify({ credit, total }) });

// ------------------------------------------------------------- tournaments & prep (7e)

export interface TournamentRound {
  round: number;
  color: "white" | "black";
  bot_rating: number | null;
  play_id: number | null;
  result: string | null;
  score: number | null;
}
export interface TournamentReport {
  performance: number | null;
  avg_opponent: number;
  points: number;
  games: number;
  lines: string[];
  rounds: { round: number; bot: number | null; color: string; result: string | null; accuracy: number | null; opening: string | null; reason: string | null; avg_seconds: number | null }[];
}
export interface Tournament {
  id: number;
  tc: string;
  rounds: TournamentRound[];
  status: "running" | "finished" | "abandoned";
  points: number;
  played: number;
  start_rating: number;
  next_round: number | null;
  report: TournamentReport | null;
}
export const getTournament = () => request<{ tournament: Tournament | null; history: Tournament[] }>("/api/tournaments/current");
export const newTournament = (tc: string) => request<Tournament>("/api/tournaments", { method: "POST", body: JSON.stringify({ tc }) });
export const tournamentNext = (id: number) => request<PlayState>(`/api/tournaments/${id}/next`, { method: "POST" });

export interface PrepReport {
  username: string;
  source: string;
  games: number;
  as_white: { games: number; score: number | null; first_moves: { move: string; pct: number }[]; openings: { name: string; games: number }[] };
  as_black: { games: number; score: number | null; vs_e4: { move: string; pct: number }[]; openings: { name: string; games: number }[] };
  avg_moves: number | null;
  recommend: { unit_id: string; unit: string; why: string }[];
}
export const opponentPrep = (source: "lichess" | "chesscom", username: string) =>
  request<PrepReport>("/api/prep", { method: "POST", body: JSON.stringify({ source, username }) });

// ------------------------------------------------------------- assessments (7f)

export interface AssessOverview {
  level: { index: number; title: string; progress: number };
  placement: TestResult | null;
  exams: TestResult[];
  monthly: TestResult | null;
  monthly_due: boolean;
  contest: { week: string; taken: boolean; result: TestResult | null; rating: number | null;
    history: { week: string; points: number; rating: number }[] };
  promotion: { from: number; to: number; title: string } | null;
}
export const getAssessments = () => request<AssessOverview>("/api/assess");
export const startAssessment = (kind: "placement" | "exam" | "monthly" | "contest") =>
  request<TestStart>(`/api/assess/${kind}`, { method: "POST" });
export const promotionSeen = () => request<{ ok: boolean }>("/api/assess/promotion/seen", { method: "POST" });

// ------------------------------------------------------------- opening theory (study board & library)

export interface StudyMove { ply: number; san: string; uci: string; fen: string; side: "white" | "black"; note: string | null }
export interface StudyLine { name: string; idea: string | null; plan: string | null; moves: StudyMove[] }
export interface OpeningStudy {
  unit_id: string;
  title: string;
  color: "white" | "black";
  level: number;
  weapon: boolean;
  clash: string | null;
  overview: string | null;
  ideas: string[];
  mistakes: string[];
  lessons: { id: string; title: string }[];
  lines: StudyLine[];
}
export interface LibraryOpening {
  unit_id: string; title: string; color: "white" | "black"; level: number; weapon: boolean; overview: string | null;
  lines: number; progress: number; mastered: boolean; next_step: string | null;
}
export const getOpeningStudy = (id: string) => request<OpeningStudy>(`/api/openings/units/${id}/study`);
export const getOpeningLibrary = () => request<LibraryOpening[]>("/api/openings/library");
