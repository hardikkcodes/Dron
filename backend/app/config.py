"""Runtime configuration. Override anything with environment variables."""

from __future__ import annotations

import glob
import os
import shutil
from pathlib import Path


def find_stockfish() -> str:
    """Locate the Stockfish binary.

    Order: STOCKFISH_PATH env var -> `stockfish` on PATH -> winget's package folder.
    """
    env = os.environ.get("STOCKFISH_PATH")
    if env and Path(env).is_file():
        return env

    on_path = shutil.which("stockfish")
    if on_path:
        return on_path

    local = os.environ.get("LOCALAPPDATA", "")
    pattern = os.path.join(local, "Microsoft", "WinGet", "Packages", "Stockfish.Stockfish*", "**", "stockfish*.exe")
    matches = sorted(glob.glob(pattern, recursive=True))
    if matches:
        return matches[0]

    raise FileNotFoundError(
        "Stockfish not found. Install it (winget install Stockfish.Stockfish) "
        "or set the STOCKFISH_PATH environment variable."
    )


# Data lives outside OneDrive so the large puzzle DB doesn't sync.
DATA_DIR = Path(os.environ.get("CHESS_TRAINER_DATA", Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ChessTrainer"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "trainer.db"

# Identifies this app to the Lichess / Chess.com APIs (no personal details).
HTTP_USER_AGENT = "chess-trainer/0.1 (personal training app)"

# Background game analysis: fixed depth per position.
ANALYSIS_DEPTH = int(os.environ.get("ANALYSIS_DEPTH", 14))

ENGINE_THREADS =int(os.environ.get("ENGINE_THREADS", max(1, (os.cpu_count() or 2) // 2)))
ENGINE_HASH_MB = int(os.environ.get("ENGINE_HASH_MB", 256))
MAX_DEPTH = int(os.environ.get("ENGINE_MAX_DEPTH", 30))
