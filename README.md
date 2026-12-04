# Dron — your chess guru

**New here? Read the [user guide](docs/USER_GUIDE.md)** — also inside Dron under **Guide** in the menu.

A free, private chess coach that runs entirely on your own computer: Stockfish analysis of all your
Lichess / Chess.com games, a personal syllabus, puzzles picked for you, spaced repetition of your own
mistakes, an adaptive bot, opening and endgame trainers, and an optional local AI voice (Ollama).
No accounts, no subscriptions, nothing leaves your machine except public game/puzzle downloads.
See [PLAN.md](PLAN.md) for the design.

## Set it up on any laptop

**You need:** ~4 GB free disk (puzzles ~1.6 GB, optional AI model ~2 GB), 8 GB RAM recommended, internet for the
first run. Copy the project folder to the new laptop *without* `backend/.venv`, `frontend/node_modules`
and `frontend/dist` (they're rebuilt), or clone it if you keep it in git.

### Windows 10 / 11

Open PowerShell in the project folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

```powershell
.\start.ps1
```

`setup.ps1` installs Python 3.12, Node.js LTS, Stockfish and Ollama with **winget**, creates the Python
environment, imports the opening names and the Lichess puzzle database, builds the website and downloads
the AI model. Options: `-SkipPuzzles` (do it later), `-NoAI` (no Ollama; Dron uses its built-in explainer).

### macOS / Linux

```bash
chmod +x setup.sh start.sh && ./setup.sh
```

```bash
./start.sh
```

Uses Homebrew on macOS, or apt / dnf / pacman on Linux (Node.js 18+ is required; on older Ubuntu get it
from nodejs.org). Same options: `--skip-puzzles`, `--no-ai`.

### Then

Dron opens at **http://127.0.0.1:8000**. The first visit walks you through onboarding: connect your
Lichess and/or Chess.com username, wait while every game is analyzed, answer a few visual questions,
and your syllabus is built. Set your name and picture under **Profile**.

`start` runs a single server (API + website on one port). For development use `start.ps1 -Dev` /
`./start.sh --dev` (auto-reloading backend + Vite on port 5173).

### Manual setup (if you prefer)

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id OpenJS.NodeJS.LTS
winget install -e --id Stockfish.Stockfish
winget install -e --id Ollama.Ollama
cd backend
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m scripts.import_openings
.venv\Scripts\python -m scripts.import_puzzles
cd ..rontend
npm install
npm run build
ollama pull qwen2.5:3b
```

Puzzle import also accepts a file you already downloaded: `--file path\to\lichess_db_puzzle.csv.zst`
(or a `.parquet` file from Lichess' mirror).

### Settings (environment variables)

| Variable | Default | What |
|---|---|---|
| `STOCKFISH_PATH` | auto-detected | Path to the Stockfish binary if it isn't found |
| `CHESS_TRAINER_DATA` | `%LOCALAPPDATA%\ChessTrainer` (`~/ChessTrainer` on Mac/Linux) | Where the database, cache and your picture live |
| `ENGINE_THREADS` | half your CPU cores | Stockfish threads for analysis |
| `ENGINE_HASH_MB` | 256 | Stockfish hash size |
| `ANALYSIS_DEPTH` | 14 | Depth for background game analysis |

**Backup / move your progress:** copy the data folder (`trainer.db` and `avatar.*`). Everything you've
done lives there.

### Troubleshooting

- *"Stockfish not found"* — install it, or set `STOCKFISH_PATH` to the executable.
- *npm blocked by execution policy* — use `npm.cmd`, or run the scripts as shown above.
- *AI coach says "built-in explainer"* — Ollama isn't running or the model isn't pulled: `ollama pull qwen2.5:3b`.
- *Puzzle download is slow* — the importer uses Lichess' fast Hugging Face mirror by default. If you want
  the original server anyway, add `--source official`; to skip for now, run setup with `-SkipPuzzles`
  (Windows) / `--skip-puzzles` (macOS/Linux) and import later with
  `backend\.venv\Scripts\python -m scripts.import_puzzles`.

## Performance notes

- SQLite in WAL mode with a pooled connection per request, 64 MB page cache, memory-mapped reads, and
  indexes on every hot lookup; schema checks run once per process.
- Parsed game reports are cached in memory, so screens that aggregate hundreds of analyzed games
  (Today, syllabus, coach insights, endgame conversions) don't re-parse JSON: Today went from ~470 ms
  to ~20 ms.
- Responses over 1 KB are gzip-compressed (5-8x smaller); your picture is cached by the browser for good.
- Engine work is split across separate Stockfish processes (interactive, background analysis, bot) with a
  priority queue, so your bot game is never stuck behind an import.
- The website uses system fonts only — no web-font downloads.

## What's in Phase 1

- **Games**: import from Lichess / Chess.com → background Stockfish analysis → review with
  accuracy, per-phase scores, critical moments, eval graph, coach's notes, "Train this" links.
- **Puzzles**: Lichess puzzles picked near your rating; Glicko-2 rating per theme.
- **Skills**: your rating for every tactical / mate / endgame theme, weakest first.
- **Analysis board**: free play with live engine lines; paste any FEN.

## What's in Phase 2

- **Today** (home): daily plan — reviews due, daily puzzle goal, a focus theme with the reason
  it was picked, games to go through — plus streak, rating trend, weaknesses, strengths and
  patterns from your games.
- **Review**: spaced repetition (FSRS, as in Anki). Every mistake in your analyzed games becomes a
  "find the better move" position; puzzles you fail come back the next day. Intervals grow as
  you get them right.
- **Smart puzzles**: the coach picks the theme (weak spots, mistakes from your games,
  unexplored themes, variety) and tells you why; auto difficulty keeps you near a 70% solve rate.

## What's in Phase 3

- **Play**: an engine opponent whose strength follows your results (Glicko-2; starts from your
  real ratings). Stockfish's strength limiter above ~1320, a "human-like" mode below. Every game is
  analyzed right away (ahead of any import backlog) and you get **Fix your mistakes**: each mistake
  becomes a position to solve, then it joins your spaced-repetition queue.
- **Openings**
  - *Explore*: every named variation (Lichess opening names), master stats or stats from players
    at your level (Lichess Opening Explorer, cached), your own results per move, live engine eval,
    "Play from here vs bot".
  - *My repertoire*: build White/Black trees from Explore; your moves become drill cards.
  - *Drill*: FSRS spaced repetition of your repertoire moves.
  - *My openings*: score and accuracy per opening you actually play.
  - Game review tells you where you (or your opponent) left your prep.

One-time opening names import: `.venv\Scripts\python -m scripts.import_openings`.

## What's in Phase 4

- **Endgames**: a 13-lesson course (basic mates, king & pawn, Lucena/Philidor, queen vs pawn,
  wrong bishop), every position verified against the 7-piece tablebase
  (`python -m scripts.validate_endgames`). You play against perfect defense; a move that spoils the
  result is rejected on the spot with a hint available. Lessons come back via spaced repetition.
- **Convert your own winning endgames**: positions from your games where you were clearly winning,
  failed conversions first, played out against the tablebase / full-strength Stockfish.
- **Coach profile + onboarding**: level, minutes per day, focus areas, time control, rating goal.
  The daily plan always includes your focus areas and fits your time budget; the puzzle goal follows it.
- **Coach's notes**: insights computed from your data (weakest phase, conversion rate, best and
  worst openings, rating trend), each with a one-click next step.
- **Review backlog control**: at most 15 new review cards per day, like Anki.
- **New UI** (since replaced by the classic look): dark design system, desktop sidebar, mobile top bar + bottom tabs, full-width board
  on phones, tables become cards on small screens.

## What's in Phase 5

- **4 tabs only**: Today · Learn · Play · Me (every tool lives under Me → Tools).
- **One guided session a day**: "Start session" runs warm-up → reviews → your syllabus modules →
  a game vs the coach → extra puzzles, one step at a time in a distraction-free focus mode.
  Built from your time budget; progress survives reloads.
- **Personal syllabus** (`app/syllabus.py`): 3 stages, 24 modules (tactics, endgames, openings,
  your games, conversions, play) with mastery checklists. Placement from your level/ratings,
  ordering from evidence in your games and ratings, gaps from earlier stages pulled forward.
- **Learner model**: pace (puzzles-to-mastery), retention (FSRS recall), fatigue (solve-rate drop
  late in a day) and best hour — used to size each session's reps.
- **AI coach voice** (`app/coach_voice.py`): local Ollama model if installed (auto-detected),
  otherwise a built-in explainer. Engine facts only — the model just phrases them.
  Install on a fast connection: `winget install Ollama.Ollama` then `ollama pull qwen2.5:3b`
  (or `qwen2.5:7b` for better explanations on a 12 GB GPU).

## What's in Phase 6

- **Full onboarding** (`app/onboarding.py`, `OnboardingFlow.tsx`): connect Lichess and/or Chess.com,
  import **all** games, fetch platform ratings, analyze everything in the background, then visual
  questions (openings, endgames, tactics with diagrams, concepts), struggles, goals — and a summary that
  compares your answers with your games. Openings you "play" seed your repertoire.
- **Syllabus uses your answers**: struggles boost the modules that fix them; things you say you know
  become quick checks (unless your games disagree).
- **Lessons** (`app/lessons.py`): opening principles, 8 traps (walkthrough + play it yourself),
  trading queens/pieces/rooks, plans after the opening, defending and saving lost games.
  `python -m scripts.validate_lessons` checks every line and that each trap really wins.
- **Trade-or-keep quizzes from your own games** (`app/judgment.py`), answered by Stockfish.
- **"Why?" for every puzzle move** (`app/explain.py`): why the best move works, why yours didn't —
  engine facts phrased by the local AI, with a guard that rejects any AI text mentioning a move
  that isn't in the engine's facts.
- Bot waits at least 1 s before replying; move/capture/check/success sounds; bigger board.

## Layout

```
backend/   FastAPI + python-chess + Stockfish
frontend/  React + TypeScript + chessground
```

## What's new: classic look, profile, speed

- **Classic web design**: Codeforces / 90s style — white pages, Verdana, blue links, bevelled buttons,
  "→ titled" boxes, striped tables, Win98-style progress bars, a tip ticker, hit-counter streak, 88×31
  footer badges. Home shows Dron's message as a blog post, the session as a table, and your profile on the right.
- **Your name and display picture** (Profile): name shown in Codeforces rank colours by playing rating
  (Newbie → Grandmaster); picture is center-cropped to 256 px before upload and stored locally.
- **Faster backend** (see Performance notes) and one-command setup scripts for Windows, macOS and Linux.

## What's new: the course (Phase 7a)

- **Course tab**: 8 levels (Newbie → Grandmaster, by rating band) × 6 tracks (tactics, calculation,
  openings, strategy, endgames, competition), 55 units. Units unlock by mastery, not by date; weak units
  from earlier levels are pulled forward as gaps. Plan: [docs/CURRICULUM.md](docs/CURRICULUM.md).
- **One theme a week**: each week picks a theme unit plus one unit per track. Training days follow a
  rhythm — Learn → Practise → Openings → Endgame & strategy → Apply & test (3–7 days a week, set in
  Coach settings). Skipped days slide; nothing piles up.
- **Every day has the same shape**: interleaved warm-up of ideas you know, spaced review, the day's main
  block, calculation — plus an optional bonus set on long days.

## What's new: the teaching engine (Phase 7b)

- **Every tactics unit is a mini-course:** Learn (idea cards + worked examples) → Guided (hint ladder) →
  Drill → Mix (recognition) → Test (timed, 80% to pass) → Use it (your own games) → Remember (a week later).
  Open any unit from the Course table; one **Continue** button always starts the next step, or
  **I know this — test me** to test out.
- **Safety check unit:** click every loose piece in real positions. It trains the habit behind most lost
  games (hung pieces).
- **Dron adapts to your games:** the mistakes you repeat move their units up, a mastered idea that comes
  back in your games gets a refresher, and each week starts with a short letter.
- Content check: `cd backend; .venv\Scripts\python -m scripts.validate_teaching`.

## What's new: the opening school (Phase 7c)

- **Your repertoire as a course:** the Italian (Møller Attack, Fried Liver), the Caro-Kann and the King's
  Indian setup are ready now. The other 10 openings in your plan (Smith-Morra, London + Jobava, Evans,
  Vienna, Dragon, …) are listed as coming soon.
- Each opening has the same seven steps as a tactics unit: lessons → play the lines with hints (they join
  your repertoire tree) → line trainer → "What's the move?" → test → sparring against Dron from the opening
  → a retention check.

## What's new: the full course (Phases 7c–7g)

- **Opening school complete (7c):** 14 openings with lessons, lines, traps and sparring. The Italian,
  Philidor fix, Smith-Morra, French Advance, Fantasy, 150 Attack and Scandinavian form your main White
  repertoire; the Caro-Kann and King's Indian setup your Black repertoire. The Evans, Vienna, London + Jobava,
  Dragon and Bronstein-Larsen are second weapons, trained without overwriting your main repertoire.
- **Middlegame school, attack first (7d):** 11 units from development and the initiative to converting attacks,
  plus 7 classic attacking games with Stockfish-graded **guess-the-move** (`app/model_games.py`,
  `scripts/validate_model_games.py`).
- **Competition (7e):**
  - game clocks with increments and losses on time, and a time-use chart after timed games;
  - a 5-round **tournament simulator** with a performance-rating report;
  - **opponent preparation** from public games;
  - **event mode** for the 14 days before your tournament;
  - an optional **safety check** before each move.
- **Assessments (7f):**
  - a **placement test**;
  - **level exams** with promotion;
  - a **monthly skills radar**;
  - **Dron Rounds**, a weekly contest with its own rating;
  - streak freezes (one missed day a week is forgiven).
- **Content for every level (7g):** Learn lessons with worked examples for all 42 tactics, calculation and endgame
  units at Levels 1–8.
- **Course revamp:**
  - units grouped by track;
  - a promotion rule with a direct link to the exam;
  - "next up" suggestions;
  - Profile tools grouped as Train / Compete / Your data;
  - an in-app **Guide**.

Content checks: `validate_lessons`, `validate_teaching`, `validate_model_games`, `validate_endgames` (all in `backend/scripts`).
