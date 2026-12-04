#!/usr/bin/env bash
# Dron — one-time setup on Pop!_OS / Ubuntu / Debian, Fedora, Arch, or macOS.
#
#   chmod +x setup.sh start.sh && ./setup.sh
#
# Options:
#   --skip-puzzles   don't download/import the Lichess puzzle database now
#   --no-ai          skip Ollama and the local AI model (built-in explainer is used instead)
#   -h, --help       show this help
#
# Environment overrides:
#   PYTHON_BIN       Python interpreter to use (default: python3 / python3.12)
#   OLLAMA_MODEL     model to pull (default: qwen2.5:3b)
#   STOCKFISH_PATH   path to a Stockfish binary if it is not on PATH
#
# The script is safe to re-run: it only recreates generated folders (.venv,
# node_modules) when they are missing or were built for another OS.
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd)"

usage() {
  awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"
}

SKIP_PUZZLES=0
NO_AI=0
for arg in "$@"; do
  case "$arg" in
    --skip-puzzles) SKIP_PUZZLES=1 ;;
    --no-ai) NO_AI=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $arg (try --help)" >&2; exit 2 ;;
  esac
done

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  C_CYAN=$'\033[36m'; C_GREEN=$'\033[32m'; C_YELLOW=$'\033[33m'; C_RED=$'\033[31m'; C_OFF=$'\033[0m'
else
  C_CYAN=''; C_GREEN=''; C_YELLOW=''; C_RED=''; C_OFF=''
fi

step() { printf '\n%s==> %s%s\n' "$C_CYAN" "$1" "$C_OFF"; }
info() { printf '    %s\n' "$1"; }
warn() { printf '%sWarning:%s %s\n' "$C_YELLOW" "$C_OFF" "$1" >&2; }
die()  { printf '\n%sError:%s %s\n' "$C_RED" "$C_OFF" "$1" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

trap 'code=$?; if [ "$code" -ne 0 ]; then printf "\n%sSetup stopped (exit %s).%s Fix the problem above, then re-run ./setup.sh — it is safe to re-run.\n" "$C_RED" "$code" "$C_OFF" >&2; fi' ERR

if [ "$(id -u)" -eq 0 ]; then
  warn "You are running as root. Dron's data would go to /root/ChessTrainer;"
  warn "prefer running './setup.sh' as your normal user (the script asks for sudo itself)."
fi

# ---------------------------------------------------------------- 1. tools
PKG=""
if have apt-get; then PKG=apt
elif have dnf; then PKG=dnf
elif have pacman; then PKG=pacman
elif have brew; then PKG=brew
else
  die "No supported package manager found (apt, dnf, pacman or brew). Install Python 3.10+, Node.js 18+ and Stockfish yourself, then re-run."
fi

if [ "$PKG" != brew ] && [ "$(id -u)" -ne 0 ]; then
  have sudo || die "sudo is required to install system packages."
  step "Requesting sudo (needed for system packages)"
  sudo -v || die "sudo authentication failed."
fi
as_root() {
  if [ "$(id -u)" -eq 0 ]; then "$@"; else sudo "$@"; fi
}

step "Installing system packages (Python 3, Node.js, Stockfish)"
case "$PKG" in
  apt)
    as_root apt-get update
    as_root apt-get install -y python3 python3-venv python3-pip python3-dev \
      build-essential nodejs npm stockfish curl ca-certificates
    ;;
  dnf)
    as_root dnf install -y python3 python3-pip python3-devel gcc gcc-c++ make \
      nodejs npm stockfish curl ca-certificates
    ;;
  pacman)
    as_root pacman -S --needed --noconfirm python python-pip nodejs npm stockfish \
      curl ca-certificates base-devel
    ;;
  brew)
    brew install python@3.12 node stockfish curl ca-certificates
    ;;
esac

step "Checking Node.js"
have node || die "Node.js was not installed. Install Node.js 18+ from https://nodejs.org and re-run."
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
if [ "$NODE_MAJOR" -lt 18 ]; then
  warn "Node.js $(node --version) is too old (18+ required)."
  case "$PKG" in
    apt)
      step "Installing Node.js 22 from NodeSource"
      # The distro 'npm' package conflicts with NodeSource's bundled npm.
      as_root apt-get remove -y npm >/dev/null 2>&1 || true
      if [ "$(id -u)" -eq 0 ]; then
        curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
      else
        curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
      fi
      as_root apt-get install -y nodejs
      ;;
    brew)
      brew install node
      ;;
    *)
      die "Please install Node.js 18+ (https://nodejs.org) and re-run."
      ;;
  esac
  NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
  [ "$NODE_MAJOR" -ge 18 ] || die "Node.js 18+ is still not available after installation."
fi
have npm || die "npm was not found. Install Node.js 18+ (it includes npm) and re-run."
info "Node.js $(node --version), npm $(npm --version)"

step "Checking Python"
PY="${PYTHON_BIN:-}"
if [ -z "$PY" ]; then
  if have python3.12; then
    PY=python3.12
  elif [ "$PKG" = brew ] && [ -x "$(brew --prefix)/opt/python@3.12/bin/python3.12" ]; then
    PY="$(brew --prefix)/opt/python@3.12/bin/python3.12"
  elif have python3; then
    PY=python3
  else
    die "Python 3.10+ was not found."
  fi
fi
"$PY" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' \
  || die "$PY is too old — Python 3.10+ is required."
info "$("$PY" --version) at $(command -v "$PY")"

step "Checking Stockfish"
SF=""
for candidate in "${STOCKFISH_PATH:-}" "$(command -v stockfish 2>/dev/null || true)" \
                 /usr/games/stockfish /usr/local/bin/stockfish \
                 /opt/homebrew/bin/stockfish /usr/local/opt/stockfish/bin/stockfish; do
  if [ -n "$candidate" ] && [ -x "$candidate" ]; then SF="$candidate"; break; fi
done
if [ -n "$SF" ]; then
  info "Found Stockfish at $SF"
else
  warn "'stockfish' was not found. Install it or set STOCKFISH_PATH before starting Dron."
fi

# -------------------------------------------------------------- 2. backend
step "Backend: Python virtual environment"
VENV="$ROOT/backend/.venv"
VENV_PY="$VENV/bin/python"

if [ -e "$VENV" ] && [ -n "$(find "$VENV" ! -user "$(id -u)" -print -quit 2>/dev/null)" ]; then
  die "backend/.venv contains files owned by another user (usually because setup was run with sudo). Remove it with: sudo rm -rf '$VENV' — then re-run ./setup.sh as $(id -un)."
fi

# The project folder was copied from Windows in this case: .venv is a Windows
# virtualenv (Scripts/, Lib/) and is unusable on Linux. Recreate it.
if [ -e "$VENV" ] && { [ ! -x "$VENV_PY" ] || ! "$VENV_PY" -c 'import sys' >/dev/null 2>&1; }; then
  warn "backend/.venv was not created on this OS (probably a Windows virtualenv). Recreating it."
  rm -rf "$VENV"
fi
if [ ! -x "$VENV_PY" ]; then
  "$PY" -m venv "$VENV" || die "Could not create the Python virtual environment. Install python3-venv and re-run."
fi
"$VENV_PY" -m pip install --upgrade pip --quiet --disable-pip-version-check
"$VENV_PY" -m pip install -r "$ROOT/backend/requirements.txt" --quiet --disable-pip-version-check
"$VENV_PY" -c 'import fastapi, uvicorn, chess, httpx, zstandard, pyarrow' \
  || die "Python packages did not install correctly."
info "Python packages installed."

# Does a table already have data? Used to avoid re-downloading big datasets.
has_rows() {
  (cd "$ROOT/backend" && "$VENV_PY" - "$1" <<'PY'
import sys
from app import db
db.init()
with db.session() as c:
    row = c.execute(f"SELECT 1 FROM {sys.argv[1]} LIMIT 1").fetchone()
raise SystemExit(0 if row else 1)
PY
  )
}

# The import writes puzzles_imported_at only after it finishes, so an interrupted
# import is not mistaken for a complete one.
puzzles_complete() {
  (cd "$ROOT/backend" && "$VENV_PY" - <<'PY'
from app import db
raise SystemExit(0 if db.get_setting("puzzles_imported_at") else 1)
PY
  )
}

step "Opening names (small download from Lichess, CC0)"
if has_rows openings; then
  info "Opening names are already imported — skipping."
else
  if (cd "$ROOT/backend" && "$VENV_PY" -m scripts.import_openings); then
    info "Opening names imported."
  else
    warn "Opening-name import failed. Dron still works; re-run setup later to retry."
  fi
fi

PUZZLES_STATE="not imported"
if [ "$SKIP_PUZZLES" = 1 ]; then
  PUZZLES_STATE="skipped (--skip-puzzles)"
  info "Skipping the puzzle database (--skip-puzzles)."
elif puzzles_complete; then
  PUZZLES_STATE="already imported"
  info "Puzzle database is already imported — skipping."
else
  step "Puzzle database (fast Lichess mirror, ~900 MB, usually 5–15 minutes; CC0)"
  info "Uses Lichess' Hugging Face mirror; falls back to the official server if needed."
  info "If this is too slow, press Ctrl+C and re-run setup with --skip-puzzles."
  if (cd "$ROOT/backend" && "$VENV_PY" -m scripts.import_puzzles); then
    PUZZLES_STATE="imported"
    info "Puzzles imported."
  else
    PUZZLES_STATE="FAILED — re-run setup to retry"
    warn "Puzzle import failed. Dron still starts; when you have a good connection, run:"
    warn "  (cd backend && .venv/bin/python -m scripts.import_puzzles)"
  fi
fi

# ------------------------------------------------------------- 3. frontend
step "Frontend: installing packages and building the website"
if [ -d "$ROOT/frontend/node_modules" ] && [ -n "$(find "$ROOT/frontend/node_modules" ! -user "$(id -u)" -print -quit 2>/dev/null)" ]; then
  die "frontend/node_modules contains files owned by another user (usually because setup was run with sudo). Remove it with: sudo rm -rf '$ROOT/frontend/node_modules' — then re-run ./setup.sh as $(id -un)."
fi
if [ -f "$ROOT/frontend/package-lock.json" ]; then
  # npm ci removes node_modules first, which also replaces Windows-only
  # esbuild/rollup binaries if the folder was copied from another machine.
  (cd "$ROOT/frontend" && npm ci --no-audit --no-fund)
else
  (cd "$ROOT/frontend" && npm install --no-audit --no-fund)
fi
if [ -d "$ROOT/frontend/dist" ] && [ -n "$(find "$ROOT/frontend/dist" ! -user "$(id -u)" -print -quit 2>/dev/null)" ]; then
  die "frontend/dist contains files owned by another user (usually because setup was run with sudo). Remove it with: sudo rm -rf '$ROOT/frontend/dist' — then re-run ./setup.sh as $(id -un)."
fi
(cd "$ROOT/frontend" && npm run build)
[ -f "$ROOT/frontend/dist/index.html" ] || die "The frontend build did not produce frontend/dist/index.html."
info "Website built into frontend/dist."

# -------------------------------------------------------------- 4. AI model
AI_STATE="disabled (--no-ai)"
if [ "$NO_AI" = 0 ]; then
  AI_STATE="not installed"
  step "Local AI coach (Ollama)"
  if ! have ollama; then
    info "Installing Ollama with its official installer..."
    if [ "$PKG" = brew ]; then
      if brew install ollama; then AI_STATE="installed (model not pulled)"; fi
    else
      if curl -fsSL https://ollama.com/install.sh | sh; then
        AI_STATE="installed (model not pulled)"
      else
        warn "Ollama install failed. Dron still works with its built-in explainer."
      fi
    fi
  fi

  if have ollama; then
    MODEL="${OLLAMA_MODEL:-qwen2.5:3b}"
    OLLAMA_URL="http://127.0.0.1:11434"
    OLLAMA_START_HINT="ollama serve"

    ollama_answers() {
      curl -fsS --max-time 1 "$OLLAMA_URL/api/tags" >/dev/null 2>&1
    }

    # Make sure the daemon is running. The official installer normally sets up a
    # service, but that can be missing (binary present without a unit, a per-user
    # install, or macOS), so fall back to starting the daemon directly.
    if [ "$PKG" = brew ]; then
      OLLAMA_START_HINT="brew services start ollama"
      brew services start ollama >/dev/null 2>&1 || true
    elif have systemctl && [ "$(ps -p 1 -o comm= 2>/dev/null || true)" = systemd ]; then
      OLLAMA_START_HINT="sudo systemctl start ollama"
      as_root systemctl enable --now ollama >/dev/null 2>&1 || true
    fi

    info "Waiting for Ollama to answer on $OLLAMA_URL ..."
    OLLAMA_UP=0
    for ((i = 0; i < 10; i++)); do
      if ollama_answers; then
        OLLAMA_UP=1
        break
      fi
      sleep 1
    done

    if [ "$OLLAMA_UP" = 0 ]; then
      # No service answered (or no unit exists); run a per-user daemon so the
      # model can still be pulled now. It keeps running for this login session.
      info "No Ollama service detected; starting a per-user daemon..."
      OLLAMA_LOG="${TMPDIR:-/tmp}/dron-ollama.log"
      nohup ollama serve >"$OLLAMA_LOG" 2>&1 &
      OLLAMA_PID=$!
      disown "$OLLAMA_PID" 2>/dev/null || true
      for ((i = 0; i < 30; i++)); do
        if ollama_answers; then
          OLLAMA_UP=1
          break
        fi
        sleep 1
      done
      [ "$OLLAMA_UP" = 1 ] || info "See $OLLAMA_LOG for details."
    fi

    if [ "$OLLAMA_UP" = 1 ]; then
      if ollama list 2>/dev/null | awk '{print $1}' | grep -Fqx "$MODEL"; then
        AI_STATE="$MODEL (already installed)"
        info "Model $MODEL is already installed."
      else
        step "Downloading the AI coach model $MODEL (~2 GB, runs locally)"
        if ollama pull "$MODEL"; then
          AI_STATE="$MODEL"
        else
          warn "Model download failed. Dron still works; run 'ollama pull $MODEL' later."
          AI_STATE="installed (model missing)"
        fi
      fi
    else
      warn "Ollama is installed but is not responding."
      warn "Start it with '$OLLAMA_START_HINT', then run 'ollama pull $MODEL'."
      AI_STATE="installed (service not running)"
    fi
  fi
fi

chmod +x "$ROOT/setup.sh" "$ROOT/start.sh" 2>/dev/null || true

# ---------------------------------------------------------------- summary
DATA_DIR="${CHESS_TRAINER_DATA:-${LOCALAPPDATA:-$HOME}/ChessTrainer}"
printf '\n%sAll set!%s\n\n' "$C_GREEN" "$C_OFF"
printf '  Start Dron:  ./start.sh\n'
printf '  Website:     http://127.0.0.1:8000\n'
printf '  Data folder: %s\n' "$DATA_DIR"
printf '  Puzzles:     %s\n' "$PUZZLES_STATE"
printf '  AI coach:    %s\n' "$AI_STATE"
printf '\nThe first visit opens onboarding (connect Lichess and/or Chess.com).\n'
