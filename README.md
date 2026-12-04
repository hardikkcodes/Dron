# Dron

**A free, private chess coach that runs on your own computer.**

Dron analyses your Lichess and Chess.com games with Stockfish, then builds a personal course around
the mistakes you actually make. It teaches each idea before drilling it, schedules reviews before you
forget, and adapts the plan as your games change.

No accounts, no subscriptions, and no paid APIs. Your games, ratings and progress stay on your machine;
the only network traffic is public game, puzzle and opening data.

New here? Read the [user guide](docs/USER_GUIDE.md), or open **Guide** inside the app.

## What it does

- **Game analysis** — import all your games from Lichess and Chess.com, or play inside Dron. Every game
  is analysed in the background, with accuracy, per-phase scores, critical moments, an evaluation graph,
  coach's notes and one-click "Train this" links.
- **A personal course** — 8 levels (Newbie to Grandmaster) and 6 tracks (tactics, calculation,
  openings, strategy, endgames and competition), with 55 units. Each unit follows a visible path:
  **Learn → Guided → Drill → Mix → Test → Use it → Remember**. Units unlock by mastery, and weak units
  from earlier levels are pulled forward as gaps.
- **One guided session a day** — warm-up, spaced review, the day's main block and calculation, sized to
  your time budget. Progress survives a reload; skipped days slide instead of piling up.
- **Puzzles and review** — millions of Lichess puzzles picked near your level, a Glicko-2 rating for
  every theme, and FSRS spaced repetition (the algorithm behind Anki) for failed puzzles and mistakes
  from your own games.
- **Openings** — study every named variation, build a White and Black repertoire, drill it with spaced
  repetition, and spar from your chosen lines. 14 openings have full lessons, traps and model games.
- **Middlegames and endgames** — pawn structures, plans, model games and Stockfish-graded
  guess-the-move. The endgame course has 13 lessons, with every position checked against the 7-piece
  tablebase.
- **Play and compete** — an adaptive bot whose strength follows your results, game clocks, a tournament
  simulator, opponent preparation, placement tests, level exams and a weekly Dron Rounds contest.
- **A local coach voice** — optional Ollama support phrases engine facts in plain language. Without
  Ollama, Dron uses a built-in explainer. The AI never calculates or invents moves.

## Requirements

| | |
|---|---|
| Disk | ~4 GB free (puzzle database ~1 GB, optional AI model ~2 GB) |
| Memory | 8 GB RAM recommended |
| Network | Required for setup and for importing games, puzzles and openings |
| Software | Python 3.10+ (3.12 recommended), Node.js 18+, Stockfish |
| Optional | [Ollama](https://ollama.com) with `qwen2.5:3b` for AI-written explanations |

The setup scripts install Python, Node.js, Stockfish and Ollama for you. Manual installation is covered
below if you prefer to manage those yourself.

## Quick start

### Windows 10 / 11

Open PowerShell in the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\start.ps1
```

`setup.ps1` uses **winget** to install the prerequisites, creates the Python environment, imports the
opening names and puzzle database, builds the website and downloads the AI model.

Options:

```powershell
.\setup.ps1 -SkipPuzzles   # import puzzles later
.\setup.ps1 -NoAI          # skip Ollama; use the built-in explainer
```

### macOS / Linux

```bash
chmod +x setup.sh start.sh
./setup.sh
./start.sh
```

`setup.sh` uses Homebrew on macOS and apt, dnf or pacman on Linux. On older Ubuntu, install Node.js 18+
from [nodejs.org](https://nodejs.org) first.

Options:

```bash
./setup.sh --skip-puzzles   # import puzzles later
./setup.sh --no-ai          # skip Ollama; use the built-in explainer
```

### First run

Dron opens at **http://127.0.0.1:8000**. The first visit walks you through onboarding:

1. Connect your Lichess and/or Chess.com username.
2. Wait while Dron imports and analyses all your games.
3. Answer a few visual questions about openings, tactics, endgames and goals.
4. Your course and daily plan are built from your answers and your games.

Set your name and picture under **Profile**.

`start` runs a single server for both the API and the website. For development, use
`.\start.ps1 -Dev` (Windows) or `./start.sh --dev` (macOS/Linux): the backend reloads automatically and
Vite serves the site on **http://127.0.0.1:5173**.

## Manual setup

Install Python 3.10+, Node.js 18+ and Stockfish first, then run the following from the project folder.

**Backend and data:**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m scripts.import_openings
python -m scripts.import_puzzles
```

On Windows, create the environment with `py -3.12 -m venv .venv` instead of `python3 -m venv .venv`.

**Frontend:**

```bash
cd ../frontend
npm install
npm run build
```

**Optional AI coach:**

```bash
ollama pull qwen2.5:3b
```

**Start Dron** from the project root:

```bash
cd ..
./start.sh          # macOS / Linux
.\start.ps1         # Windows
```

### Puzzle import options

The importer downloads Lichess' fast Hugging Face mirror by default and falls back to the official
server if needed.

```bash
# Use a file you already downloaded (.csv.zst or .parquet)
python -m scripts.import_puzzles --file /path/to/lichess_db_puzzle.csv.zst

# Force the original Lichess server
python -m scripts.import_puzzles --source official

# See every option
python -m scripts.import_puzzles --help
```

On Windows, replace `python` with `.venv\Scripts\python` while in `backend`.

## Using Dron

| Section | What is there |
|---|---|
| **Home** | Dron's message, the weekly theme, the day's session, reviews due and your progress. Press **Start session** to run the plan step by step. |
| **Course** | The full 8-level programme, grouped by track. Open any unit to see why it is in your plan and press **Continue** to start the next step. |
| **Play** | Play against Dron, review the finished game, and turn your mistakes into training positions. |
| **Profile** | Your name and picture, ratings, coach settings (time budget, days per week, focus areas) and all extra tools. |
| **Puzzles / Games / Guide** | Quick links in the header, plus the complete in-app guide. |

The daily plan and weekly theme come from your games. Each recommendation includes a short reason, so
you always know why Dron picked it.

## Configuration

Every runtime setting can be overridden with an environment variable.

| Variable | Default | Purpose |
|---|---|---|
| `STOCKFISH_PATH` | Auto-detected | Path to the Stockfish binary |
| `CHESS_TRAINER_DATA` | `%LOCALAPPDATA%\ChessTrainer` on Windows, `~/ChessTrainer` on macOS/Linux | Where the database, cache and profile picture are stored |
| `ENGINE_THREADS` | Half your CPU cores | Stockfish threads for analysis |
| `ENGINE_HASH_MB` | `256` | Stockfish hash size in MB |
| `ANALYSIS_DEPTH` | `14` | Fixed depth for background game analysis |
| `ENGINE_MAX_DEPTH` | `30` | Maximum depth for interactive analysis |

Example (macOS/Linux):

```bash
export CHESS_TRAINER_DATA="$HOME/.chess-trainer"
export STOCKFISH_PATH="/usr/local/bin/stockfish"
./start.sh
```

Example (Windows PowerShell):

```powershell
$env:CHESS_TRAINER_DATA = "D:\ChessTrainer"
$env:STOCKFISH_PATH = "C:\Program Files\Stockfish\stockfish.exe"
.\start.ps1
```

## Your data

Everything Dron knows lives in the data folder:

- `trainer.db` — games, analysis, ratings, course progress and review schedule
- `avatar.*` — your profile picture

To back up or move your progress, copy that folder. To start fresh, stop Dron and remove it. Nothing is
uploaded anywhere.

## Project layout

```text
backend/
  app/            FastAPI app, analysis, coaching logic and course content
  scripts/        Data importers and content validators
frontend/
  src/pages/      Screens: Home, Course, Play, Profile and tools
  src/components/ Shared UI components
  src/api.ts      Typed API client
docs/
  USER_GUIDE.md   How to use every feature
  CURRICULUM.md   The full course design
setup.ps1         Windows setup
setup.sh          macOS / Linux setup
start.ps1         Windows launcher
start.sh          macOS / Linux launcher
```

## Development

Run the backend with auto-reload and the Vite dev server:

```powershell
.\start.ps1 -Dev
```

```bash
./start.sh --dev
```

The backend runs on port 8000 and the Vite site on port 5173. To produce a production build:

```bash
cd frontend
npm run build
```

### Content checks

From `backend` with the virtual environment active:

```bash
python -m scripts.validate_lessons
python -m scripts.validate_teaching
python -m scripts.validate_model_games
python -m scripts.validate_endgames
python -m scripts.validate_opening_theory
```

## Troubleshooting

| Problem | Fix |
|---|---|
| **"Stockfish not found"** | Install Stockfish, or set `STOCKFISH_PATH` to the executable. |
| **npm is blocked by the execution policy** | Use `npm.cmd`, or run the setup and start scripts as shown above. |
| **The coach says "built-in explainer"** | Ollama is not running or the model is missing. Start Ollama and run `ollama pull qwen2.5:3b`. |
| **Puzzle download is slow** | Keep the default mirror, or skip it with `-SkipPuzzles` / `--skip-puzzles` and import later. |
| **Port 8000 is already in use** | Stop the other program, or use development mode on port 5173. |
| **The project was copied from another OS** | Re-run `setup.ps1` or `setup.sh`; it recreates the virtual environment and frontend packages for the current OS. |
| **The backend environment is broken** | Re-run the setup script. It is safe to run repeatedly. |

## Documentation

- [User guide](docs/USER_GUIDE.md) — every screen and feature
- [Curriculum](docs/CURRICULUM.md) — levels, tracks, units and the weekly rhythm
