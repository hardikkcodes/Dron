"""SQLite storage. One file, created on first use.

Performance notes:
- Connections are pooled (opening one + setting PRAGMAs costs ~1 ms; a Today page used ~15).
- WAL + NORMAL sync, a 64 MB page cache, memory temp tables and a 256 MB mmap window keep the
  5M-row puzzle table fast.
- Parsed game-analysis reports (~30 KB of JSON each) are cached in memory: several screens
  aggregate over hundreds of them and JSON parsing was the single biggest cost.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from collections import OrderedDict
from contextlib import contextmanager
from typing import Callable, Iterator

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS games (
    id            TEXT PRIMARY KEY,          -- "<source>:<native id>"
    source        TEXT NOT NULL,             -- lichess | chesscom
    username      TEXT NOT NULL,             -- account the game was imported for
    user_color    TEXT NOT NULL,             -- white | black
    white         TEXT, black TEXT,
    white_elo     INTEGER, black_elo INTEGER,
    result        TEXT,                      -- 1-0 | 0-1 | 1/2-1/2
    user_result   TEXT,                      -- win | loss | draw
    speed         TEXT,                      -- bullet | blitz | rapid | classical | daily
    time_control  TEXT,
    played_at     INTEGER,                   -- unix seconds
    eco           TEXT, opening TEXT,
    url           TEXT,
    pgn           TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'new', -- new | queued | analyzing | done | error
    accuracy      REAL,                      -- user's accuracy, set after analysis
    imported_at   INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);
CREATE INDEX IF NOT EXISTS games_played ON games(played_at DESC);

CREATE TABLE IF NOT EXISTS game_analysis (
    game_id    TEXT PRIMARY KEY REFERENCES games(id) ON DELETE CASCADE,
    data       TEXT NOT NULL,                -- JSON report
    created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS puzzles (
    id         TEXT PRIMARY KEY,
    fen        TEXT NOT NULL,                -- position BEFORE the opponent's first move
    moves      TEXT NOT NULL,                -- UCI, space separated; moves[0] is the opponent's
    rating     INTEGER NOT NULL,
    rating_dev INTEGER,
    popularity INTEGER,
    plays      INTEGER,
    themes     TEXT,                         -- space separated
    game_url   TEXT,
    openings   TEXT                          -- space separated opening tags
);
CREATE INDEX IF NOT EXISTS puzzles_rating ON puzzles(rating);

CREATE TABLE IF NOT EXISTS puzzle_themes (
    theme     TEXT NOT NULL,
    rating    INTEGER NOT NULL,
    puzzle_id TEXT NOT NULL,
    PRIMARY KEY (theme, rating, puzzle_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS puzzle_attempts (
    id          INTEGER PRIMARY KEY,
    puzzle_id   TEXT NOT NULL,
    solved      INTEGER NOT NULL,
    time_ms     INTEGER,
    theme_focus TEXT,                        -- theme the user chose, if any
    rating_before REAL,
    rating_after  REAL,
    created_at  INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);
CREATE INDEX IF NOT EXISTS attempts_puzzle ON puzzle_attempts(puzzle_id);

-- Spaced-repetition queue (FSRS). kind = 'puzzle' (Lichess puzzle id) | 'mistake' (mistake_puzzles id)
CREATE TABLE IF NOT EXISTS review_items (
    id          INTEGER PRIMARY KEY,
    kind        TEXT NOT NULL,
    ref         TEXT NOT NULL,
    stability   REAL,
    difficulty  REAL,
    due         INTEGER NOT NULL,
    last_review INTEGER,
    reps        INTEGER NOT NULL DEFAULT 0,
    lapses      INTEGER NOT NULL DEFAULT 0,
    created_at  INTEGER NOT NULL DEFAULT (strftime('%s','now')),
    UNIQUE (kind, ref)
);
CREATE INDEX IF NOT EXISTS review_due ON review_items(due);

CREATE TABLE IF NOT EXISTS review_log (
    id        INTEGER PRIMARY KEY,
    item_id   INTEGER NOT NULL,
    grade     INTEGER NOT NULL,
    solved    INTEGER NOT NULL,
    time_ms   INTEGER,
    created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

-- "Find the move you missed": positions from your own games.
CREATE TABLE IF NOT EXISTS mistake_puzzles (
    id          TEXT PRIMARY KEY,            -- "<game_id>#<ply>"
    game_id     TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    ply         INTEGER NOT NULL,
    fen         TEXT NOT NULL,
    played_uci  TEXT NOT NULL,
    played_san  TEXT NOT NULL,
    best_uci    TEXT NOT NULL,
    best_san    TEXT NOT NULL,
    accepted    TEXT NOT NULL,               -- space-separated UCI moves that also count as correct
    line_san    TEXT,
    drop_pct    REAL,                        -- win-chance lost by the move played
    phase       TEXT,
    tags        TEXT,                        -- space-separated motif tags
    created_at  INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

-- Named openings (Lichess chess-openings dataset). epd = position key.
CREATE TABLE IF NOT EXISTS openings (
    epd  TEXT NOT NULL,
    eco  TEXT NOT NULL,
    name TEXT NOT NULL,
    pgn  TEXT NOT NULL,
    uci  TEXT NOT NULL,
    ply  INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS openings_epd ON openings(epd);
CREATE INDEX IF NOT EXISTS openings_uci ON openings(uci);

-- Your repertoire: one row per move in the tree. For your side there is one move per position.
CREATE TABLE IF NOT EXISTS repertoire (
    id         INTEGER PRIMARY KEY,
    color      TEXT NOT NULL,                -- white | black (which repertoire)
    epd        TEXT NOT NULL,                -- position before the move
    uci        TEXT NOT NULL,
    san        TEXT NOT NULL,
    line       TEXT NOT NULL,                -- UCI moves from the start position to epd
    is_user    INTEGER NOT NULL,             -- 1 = your move, 0 = opponent's move
    created_at INTEGER NOT NULL DEFAULT (strftime('%s','now')),
    UNIQUE (color, epd, uci)
);
CREATE INDEX IF NOT EXISTS repertoire_epd ON repertoire(color, epd);

-- Games against the built-in adaptive engine (in progress and finished).
CREATE TABLE IF NOT EXISTS play_games (
    id         INTEGER PRIMARY KEY,
    user_color TEXT NOT NULL,
    bot_rating INTEGER NOT NULL,
    start_fen  TEXT NOT NULL,
    moves      TEXT NOT NULL DEFAULT '',     -- UCI, space separated
    status     TEXT NOT NULL DEFAULT 'playing', -- playing | finished
    result     TEXT,                         -- 1-0 | 0-1 | 1/2-1/2
    reason     TEXT,                         -- checkmate | resign | stalemate | ...
    game_id    TEXT,                         -- games.id once saved for analysis
    created_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE INDEX IF NOT EXISTS games_status ON games(status);
CREATE INDEX IF NOT EXISTS mistakes_game ON mistake_puzzles(game_id);
CREATE INDEX IF NOT EXISTS attempts_created ON puzzle_attempts(created_at);
CREATE INDEX IF NOT EXISTS review_log_created ON review_log(created_at);
CREATE INDEX IF NOT EXISTS review_log_item ON review_log(item_id);
CREATE INDEX IF NOT EXISTS play_games_status ON play_games(status);

CREATE TABLE IF NOT EXISTS skills (
    skill      TEXT PRIMARY KEY,             -- "overall" or a puzzle theme
    rating     REAL NOT NULL,
    rd         REAL NOT NULL,
    volatility REAL NOT NULL,
    attempts   INTEGER NOT NULL DEFAULT 0,
    solved     INTEGER NOT NULL DEFAULT 0,
    updated_at INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);
"""

MIGRATIONS = {
    # table: [(column, definition)]
    "games": [
        ("reviewed_at", "INTEGER"),              # when you opened the review
        ("mistakes_extracted", "INTEGER NOT NULL DEFAULT 0"),
    ],
    # Phase 7e: clocks and tournaments for games against Dron.
    "play_games": [
        ("tc_base", "INTEGER"),                  # seconds; NULL = untimed
        ("tc_inc", "INTEGER"),
        ("clock_w", "INTEGER"),                  # ms left
        ("clock_b", "INTEGER"),
        ("turn_started", "REAL"),                # epoch seconds when the side to move started thinking
        ("times", "TEXT"),                       # JSON list: ms spent on each ply
        ("tournament_id", "INTEGER"),
        ("round", "INTEGER"),
    ],
}


def _migrate(conn: sqlite3.Connection) -> None:
    """Add columns introduced after a table was first created."""
    for table, cols in MIGRATIONS.items():
        have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        for name, definition in cols:
            if name not in have:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")


_init_lock = threading.Lock()
_initialized = False

_POOL_MAX = 8
_pool: list[sqlite3.Connection] = []
_pool_lock = threading.Lock()


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-65536")      # 64 MB page cache per connection
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA mmap_size=268435456")    # 256 MB memory-mapped reads
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


def init() -> None:
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        conn = connect()
        try:
            conn.executescript(SCHEMA)
            _migrate(conn)
            conn.commit()
            conn.execute("PRAGMA optimize")           # refresh query-planner stats where useful
        finally:
            conn.close()
        _initialized = True


def _acquire() -> sqlite3.Connection:
    with _pool_lock:
        if _pool:
            return _pool.pop()
    return connect()


def _release(conn: sqlite3.Connection) -> None:
    try:
        if conn.in_transaction:
            conn.rollback()
    except sqlite3.Error:
        conn.close()
        return
    with _pool_lock:
        if len(_pool) < _POOL_MAX:
            _pool.append(conn)
            return
    conn.close()


def close_pool() -> None:
    with _pool_lock:
        while _pool:
            _pool.pop().close()


@contextmanager
def session() -> Iterator[sqlite3.Connection]:
    """A pooled connection that commits on success and rolls back on error.

    Each `with` block gets its own connection, so nested sessions behave exactly like before."""
    init()
    conn = _acquire()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        _release(conn)


_schema_done: set[str] = set()


def schema_once(fn: Callable[[sqlite3.Connection], None]) -> Callable[[sqlite3.Connection], None]:
    """Run a module's CREATE TABLE IF NOT EXISTS block once per process instead of on every call."""
    key = f"{fn.__module__}.{fn.__qualname__}"

    def wrapper(c: sqlite3.Connection) -> None:
        if key in _schema_done:
            return
        fn(c)
        _schema_done.add(key)

    return wrapper


# --------------------------------------------------------- analysis reports

_REPORTS_MAX = 1500
_reports: OrderedDict[str, tuple[int, dict]] = OrderedDict()
_reports_lock = threading.Lock()


def report(c: sqlite3.Connection, game_id: str, created_at: int | None = None) -> dict | None:
    """Parsed analysis report for a game, cached in memory. Treat the result as read-only.

    Pass `created_at` (from game_analysis) when you already have it, to skip a lookup."""
    if created_at is None:
        row = c.execute("SELECT created_at FROM game_analysis WHERE game_id = ?", (game_id,)).fetchone()
        if row is None:
            return None
        created_at = row[0]
    with _reports_lock:
        hit = _reports.get(game_id)
        if hit and hit[0] == created_at:
            _reports.move_to_end(game_id)
            return hit[1]
    row = c.execute("SELECT data, created_at FROM game_analysis WHERE game_id = ?", (game_id,)).fetchone()
    if row is None:
        return None
    rep = json.loads(row[0])
    with _reports_lock:
        _reports[game_id] = (row[1], rep)
        _reports.move_to_end(game_id)
        while len(_reports) > _REPORTS_MAX:
            _reports.popitem(last=False)
    return rep


def get_setting(key: str, default: str | None = None) -> str | None:
    with session() as c:
        row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    with session() as c:
        c.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
