#!/usr/bin/env bash
# Start Dron on Linux or macOS.
#
#   ./start.sh              one server on http://127.0.0.1:8000 (builds the site if needed)
#   ./start.sh --dev        developer mode: auto-reloading backend + Vite on http://127.0.0.1:5173
#   ./start.sh --no-open    don't open the browser
#   ./start.sh -h           show this help
set -Eeuo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd)"

PORT=8000
DEV_PORT=5173
DEV=0
OPEN=1
for arg in "$@"; do
  case "$arg" in
    --dev) DEV=1 ;;
    --no-open) OPEN=0 ;;
    -h|--help)
      awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"
      exit 0
      ;;
    *) echo "Unknown option: $arg (try --help)" >&2; exit 2 ;;
  esac
done

die() { printf '\nError: %s\n' "$1" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

port_busy() {
  (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null
}

open_url() {
  if have xdg-open; then xdg-open "$1" >/dev/null 2>&1
  elif have open; then open "$1" >/dev/null 2>&1
  fi
}

# ---------------------------------------------------------------- checks
VENV_PY="$ROOT/backend/.venv/bin/python"
if [ ! -x "$VENV_PY" ]; then
  die "Dron is not set up yet (or backend/.venv belongs to another OS). Run ./setup.sh first."
fi
if ! "$VENV_PY" -c 'import fastapi, uvicorn' >/dev/null 2>&1; then
  die "The backend environment is broken. Run ./setup.sh to reinstall it."
fi

# Stockfish is required: the app opens it during startup.
if [ -z "${STOCKFISH_PATH:-}" ]; then
  for candidate in "$(command -v stockfish 2>/dev/null || true)" \
                   /usr/games/stockfish /usr/local/bin/stockfish \
                   /opt/homebrew/bin/stockfish /usr/local/opt/stockfish/bin/stockfish; do
    if [ -n "$candidate" ] && [ -x "$candidate" ]; then STOCKFISH_PATH="$candidate"; break; fi
  done
fi
if [ -n "${STOCKFISH_PATH:-}" ] && [ ! -x "$STOCKFISH_PATH" ]; then
  # Allow STOCKFISH_PATH=stockfish as well as an absolute path.
  resolved="$(command -v "$STOCKFISH_PATH" 2>/dev/null || true)"
  if [ -n "$resolved" ]; then STOCKFISH_PATH="$resolved"; fi
fi
if [ -z "${STOCKFISH_PATH:-}" ] || [ ! -x "$STOCKFISH_PATH" ]; then
  die "Stockfish was not found. Run ./setup.sh (it installs Stockfish) or set STOCKFISH_PATH=/path/to/stockfish."
fi
export STOCKFISH_PATH

DATA_DIR="${CHESS_TRAINER_DATA:-${LOCALAPPDATA:-$HOME}/ChessTrainer}"

ai_status() {
  local tags
  if tags="$(curl -fsS --max-time 1 http://127.0.0.1:11434/api/tags 2>/dev/null)"; then
    if printf '%s' "$tags" | grep -q '"qwen2.5:3b"'; then
      printf 'qwen2.5:3b (local Ollama)'
    else
      printf 'local Ollama'
    fi
  else
    printf 'built-in explainer (Ollama not running)'
  fi
}

# The production server on 8000 is exclusive.
if port_busy "$PORT"; then
  if curl -fsS --max-time 1 "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1; then
    printf 'Dron is already running at http://127.0.0.1:%s\n' "$PORT"
    exit 0
  fi
  die "Port $PORT is already in use by another program. Stop it and try again."
fi

# ---------------------------------------------------------------- dev mode
if [ "$DEV" = 1 ]; then
  if port_busy "$DEV_PORT"; then
    die "Port $DEV_PORT is already in use (the Vite dev server). Stop it and try again."
  fi
  [ -d "$ROOT/frontend/node_modules" ] \
    || die "Frontend dependencies are missing. Run ./setup.sh first."
  have npm || die "npm was not found. Run ./setup.sh first."

  echo "Starting Dron in development mode..."
  echo "  Backend: auto-reload on http://127.0.0.1:$PORT"
  echo "  Website: http://127.0.0.1:$DEV_PORT"
  echo "  Stockfish: $STOCKFISH_PATH"

  (cd "$ROOT/backend" && exec "$VENV_PY" -m uvicorn app.main:app \
      --host 127.0.0.1 --port "$PORT" --reload) &
  BACK_PID=$!

  cleanup() {
    if [ -n "${BACK_PID:-}" ] && kill -0 "$BACK_PID" 2>/dev/null; then
      kill "$BACK_PID" 2>/dev/null || true
      wait "$BACK_PID" 2>/dev/null || true
    fi
  }
  trap cleanup EXIT
  trap 'exit 130' INT TERM

  # Wait for the backend (and Stockfish) before opening Vite.
  BACKEND_OK=0
  for ((i = 0; i < 60; i++)); do
    if curl -fsS --max-time 1 "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1; then
      BACKEND_OK=1
      break
    fi
    if ! kill -0 "$BACK_PID" 2>/dev/null; then break; fi
    sleep 0.5
  done
  if [ "$BACKEND_OK" != 1 ]; then
    die "The backend failed to start. See the log above."
  fi

  VITE=(run dev -- --host 127.0.0.1)
  if [ "$OPEN" = 1 ]; then VITE+=(--open); fi
  (cd "$ROOT/frontend" && exec npm "${VITE[@]}")
  exit
fi

# --------------------------------------------------------- production mode
needs_build=0
if [ ! -f "$ROOT/frontend/dist/index.html" ]; then
  needs_build=1
else
  newer="$(find "$ROOT/frontend/src" "$ROOT/frontend/index.html" \
                 "$ROOT/frontend/vite.config.ts" "$ROOT/frontend/tsconfig.json" \
                 "$ROOT/frontend/package.json" "$ROOT/docs/USER_GUIDE.md" \
                 -newer "$ROOT/frontend/dist/index.html" -print -quit 2>/dev/null || true)"
  if [ -n "$newer" ]; then needs_build=1; fi
fi

if [ "$needs_build" = 1 ]; then
  have npm || die "The website is not built and npm is missing. Run ./setup.sh first."
  [ -d "$ROOT/frontend/node_modules" ] \
    || die "Frontend dependencies are missing. Run ./setup.sh first."
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64)      ESBUILD=linux-x64 ;;
    Linux-aarch64|Linux-arm64) ESBUILD=linux-arm64 ;;
    Darwin-arm64)      ESBUILD=darwin-arm64 ;;
    Darwin-x86_64)     ESBUILD=darwin-x64 ;;
    *)                 ESBUILD="" ;;
  esac
  if [ -n "$ESBUILD" ] && [ ! -d "$ROOT/frontend/node_modules/@esbuild/$ESBUILD" ]; then
    die "Frontend packages were installed for a different OS. Run ./setup.sh to reinstall them."
  fi
  echo "Building the website..."
  (cd "$ROOT/frontend" && npm run build)
fi

echo "Dron is starting on http://127.0.0.1:$PORT  (Ctrl+C to stop)"
echo "  Data folder: $DATA_DIR"
echo "  Stockfish:   $STOCKFISH_PATH"
echo "  AI coach:    $(ai_status)"

if [ "$OPEN" = 1 ]; then
  (
    for ((i = 0; i < 60; i++)); do
      if curl -fsS --max-time 1 "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1; then
        open_url "http://127.0.0.1:$PORT"
        exit 0
      fi
      sleep 0.5
    done
  ) >/dev/null 2>&1 &
fi

exec "$VENV_PY" -m uvicorn app.main:app --app-dir "$ROOT/backend" \
  --host 127.0.0.1 --port "$PORT"
