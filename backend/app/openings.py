"""Opening explorer, your opening stats, repertoire builder and repertoire checks."""

from __future__ import annotations

import io
import json
import logging
import sqlite3
import threading
import time

import chess
import chess.pgn
import httpx

from . import config, db, reviews

log = logging.getLogger("chess_trainer.openings")

EXPLORER = "https://explorer.lichess.ovh"
CACHE_SECONDS = 30 * 86_400
INDEX_PLIES = 30  # positions from your games indexed for the explorer
DB_SPEEDS = "blitz,rapid,classical"

SCHEMA = """
CREATE TABLE IF NOT EXISTS explorer_cache (
    key        TEXT PRIMARY KEY,
    data       TEXT NOT NULL,
    fetched_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS game_positions (
    game_id  TEXT NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    ply      INTEGER NOT NULL,
    epd      TEXT NOT NULL,
    next_uci TEXT,
    PRIMARY KEY (game_id, ply)
);
CREATE INDEX IF NOT EXISTS game_positions_epd ON game_positions(epd);
"""

_schema_done = False
_index_lock = threading.Lock()


@db.schema_once
def _ensure_schema(c: sqlite3.Connection) -> None:
    global _schema_done
    if not _schema_done:
        c.executescript(SCHEMA)
        _schema_done = True


def epd(board: chess.Board) -> str:
    return board.epd()


def board_from(start_fen: str | None, moves: list[str]) -> chess.Board:
    b = chess.Board(start_fen) if start_fen else chess.Board()
    for u in moves:
        b.push(chess.Move.from_uci(u))
    return b


# ------------------------------------------------------------------- names

def name_for_line(start_fen: str | None, moves: list[str]) -> dict | None:
    """Deepest named opening reached along the line."""
    b = chess.Board(start_fen) if start_fen else chess.Board()
    keys = []
    for u in moves[:40]:
        try:
            b.push(chess.Move.from_uci(u))
        except ValueError:
            break
        keys.append(epd(b))
    if not keys:
        return None
    with db.session() as c:
        found = {r["epd"]: dict(r) for r in c.execute(
            f"SELECT epd, eco, name FROM openings WHERE epd IN ({','.join('?' * len(keys))})", keys
        )}
    for k in reversed(keys):
        if k in found:
            return {"eco": found[k]["eco"], "name": found[k]["name"]}
    return None


# ---------------------------------------------------------- your games index

def index_games() -> int:
    """Index the first plies of every game (for 'your games' stats in the explorer)."""
    with _index_lock, db.session() as c:
        _ensure_schema(c)
        todo = c.execute(
            "SELECT id, pgn FROM games WHERE id NOT IN (SELECT DISTINCT game_id FROM game_positions)"
        ).fetchall()
        for row in todo:
            game = chess.pgn.read_game(io.StringIO(row["pgn"]))
            if game is None:
                continue
            b = game.board()
            rows = []
            for i, mv in enumerate(game.mainline_moves()):
                if i >= INDEX_PLIES:
                    break
                rows.append((row["id"], i, epd(b), mv.uci()))
                b.push(mv)
            c.executemany("INSERT OR IGNORE INTO game_positions VALUES (?,?,?,?)", rows)
        return len(todo)


def _your_moves(c: sqlite3.Connection, key: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in c.execute(
        """SELECT p.next_uci AS uci, g.user_result AS res, g.user_color AS color
           FROM game_positions p JOIN games g ON g.id = p.game_id WHERE p.epd = ?""",
        (key,),
    ):
        d = out.setdefault(r["uci"], {"games": 0, "wins": 0, "draws": 0, "losses": 0})
        d["games"] += 1
        d[{"win": "wins", "draw": "draws", "loss": "losses"}.get(r["res"], "draws")] += 1
    for d in out.values():
        d["score"] = round(100 * (d["wins"] + 0.5 * d["draws"]) / d["games"]) if d["games"] else None
    return out


# ------------------------------------------------------- lichess explorer API

def _explorer(c: sqlite3.Connection, source: str, fen: str, rating_band: str | None) -> dict | None:
    key = f"{source}|{rating_band or ''}|{fen}"
    row = c.execute("SELECT data, fetched_at FROM explorer_cache WHERE key = ?", (key,)).fetchone()
    if row and time.time() - row["fetched_at"] < CACHE_SECONDS:
        return json.loads(row["data"])
    params = {"fen": fen, "moves": 12, "topGames": 0, "recentGames": 0}
    if source == "lichess":
        params.update({"speeds": DB_SPEEDS, "ratings": rating_band or "1400,1600,1800"})
    try:
        r = httpx.get(f"{EXPLORER}/{source}", params=params, timeout=15,
                      headers={"User-Agent": config.HTTP_USER_AGENT})
        r.raise_for_status()
        data = r.json()
    except Exception as exc:  # offline / rate limited: degrade gracefully
        log.warning("explorer %s failed: %s", source, exc)
        return json.loads(row["data"]) if row else None
    c.execute("INSERT OR REPLACE INTO explorer_cache(key, data, fetched_at) VALUES (?, ?, ?)",
              (key, json.dumps(data), int(time.time())))
    return data


def _rating_band(c: sqlite3.Connection) -> str:
    from .play import get_play_rating

    r = get_play_rating(c).rating
    bands = [400, 1000, 1200, 1400, 1600, 1800, 2000, 2200, 2500]
    near = sorted(bands, key=lambda b: abs(b - r))[:2]
    return ",".join(str(b) for b in sorted(near))


def explore(moves: list[str], source: str = "masters", color: str | None = None) -> dict:
    board = board_from(None, moves)
    key = epd(board)
    fen = board.fen()
    index_games()
    with db.session() as c:
        _ensure_schema(c)
        band = _rating_band(c) if source == "lichess" else None
        ext = _explorer(c, source, fen, band) if source in ("masters", "lichess") else None
        yours = _your_moves(c, key)
        rep = {}
        for col in ("white", "black"):
            if color and col != color:
                continue
            for r in c.execute("SELECT id, uci, is_user FROM repertoire WHERE color = ? AND epd = ?", (col, key)):
                rep.setdefault(r["uci"], []).append({"color": col, "id": r["id"], "is_user": bool(r["is_user"])})
        # Named lines that continue from here.
        prefix = " ".join(moves)
        conts = c.execute(
            "SELECT eco, name, uci, ply FROM openings WHERE uci LIKE ? ORDER BY ply",
            ((prefix + " %") if prefix else "%",),
        ).fetchall()
        here = c.execute("SELECT eco, name FROM openings WHERE epd = ?", (key,)).fetchone()

    by_move: dict[str, dict] = {}

    def entry(uci: str) -> dict:
        if uci not in by_move:
            mv = chess.Move.from_uci(uci)
            by_move[uci] = {"uci": uci, "san": board.san(mv), "db": None, "yours": None, "rep": [], "lines": []}
        return by_move[uci]

    if ext:
        for m in ext.get("moves", []):
            try:
                e = entry(m["uci"])
            except ValueError:
                continue
            total = m["white"] + m["draws"] + m["black"]
            e["db"] = {"games": total, "white": m["white"], "draws": m["draws"], "black": m["black"],
                       "avg_rating": m.get("averageRating")}
    for uci, stats in yours.items():
        if uci and chess.Move.from_uci(uci) in board.legal_moves:
            entry(uci)["yours"] = stats
    for uci, refs in rep.items():
        entry(uci)["rep"] = refs
    n = len(moves)
    for r in conts:
        line = r["uci"].split()
        if len(line) > n:
            e = entry(line[n])
            if len(e["lines"]) < 3:
                e["lines"].append({"eco": r["eco"], "name": r["name"], "ply": r["ply"]})

    ordered = sorted(by_move.values(), key=lambda e: (
        -(e["db"]["games"] if e["db"] else 0), -(e["yours"]["games"] if e["yours"] else 0), -len(e["lines"])
    ))
    name = {"eco": here["eco"], "name": here["name"]} if here else name_for_line(None, moves)
    totals = None
    if ext:
        totals = {"white": ext.get("white", 0), "draws": ext.get("draws", 0), "black": ext.get("black", 0)}
    return {
        "fen": fen, "moves": moves, "opening": name, "source": source, "rating_band": band,
        "explorer_available": ext is not None, "totals": totals, "candidates": ordered,
    }


# ------------------------------------------------------------ your openings

def my_openings() -> list[dict]:
    with db.session() as c:
        rows = c.execute(
            """SELECT user_color, opening, user_result, accuracy FROM games
               WHERE opening IS NOT NULL AND status != 'error'"""
        ).fetchall()
    groups: dict[tuple[str, str], dict] = {}
    for r in rows:
        family = r["opening"].split(":")[0].strip()
        g = groups.setdefault((r["user_color"], family), {
            "color": r["user_color"], "name": family, "games": 0, "wins": 0, "draws": 0, "losses": 0, "acc": [],
        })
        g["games"] += 1
        g[{"win": "wins", "draw": "draws", "loss": "losses"}.get(r["user_result"], "draws")] += 1
        if r["accuracy"] is not None:
            g["acc"].append(r["accuracy"])
    out = []
    for g in groups.values():
        acc = g.pop("acc")
        g["score"] = round(100 * (g["wins"] + 0.5 * g["draws"]) / g["games"])
        g["accuracy"] = round(sum(acc) / len(acc), 1) if acc else None
        out.append(g)
    return sorted(out, key=lambda g: -g["games"])


# --------------------------------------------------------------- repertoire

def add_line(color: str, moves: list[str]) -> dict:
    """Add every move of a line. Your moves replace a different move you had in that position."""
    board = chess.Board()
    added, replaced = 0, []
    with db.session() as c:
        for i, u in enumerate(moves):
            mv = chess.Move.from_uci(u)
            if mv not in board.legal_moves:
                raise ValueError(f"Illegal move {u} at ply {i + 1}")
            key = epd(board)
            is_user = (board.turn == chess.WHITE) == (color == "white")
            san = board.san(mv)
            if is_user:
                old = c.execute(
                    "SELECT id, san, line FROM repertoire WHERE color = ? AND epd = ? AND is_user = 1 AND uci != ?",
                    (color, key, u),
                ).fetchone()
                if old:
                    replaced.append(old["san"])
                    _delete_subtree(c, old["id"])
            cur = c.execute(
                "INSERT OR IGNORE INTO repertoire(color, epd, uci, san, line, is_user) VALUES (?,?,?,?,?,?)",
                (color, key, u, san, " ".join(moves[:i]), int(is_user)),
            )
            if cur.rowcount:
                added += 1
                if is_user:
                    reviews.add_item(c, "rep", str(cur.lastrowid))
            board.push(mv)
    return {"added": added, "replaced": replaced}


def _delete_subtree(c: sqlite3.Connection, rep_id: int) -> int:
    row = c.execute("SELECT color, uci, line FROM repertoire WHERE id = ?", (rep_id,)).fetchone()
    if row is None:
        return 0
    full = (row["line"] + " " + row["uci"]).strip()
    ids = [rep_id] + [r["id"] for r in c.execute(
        "SELECT id FROM repertoire WHERE color = ? AND (line = ? OR line LIKE ?)",
        (row["color"], full, full + " %"),
    )]
    for i in ids:
        for (iid,) in c.execute("SELECT id FROM review_items WHERE kind = 'rep' AND ref = ?", (str(i),)).fetchall():
            c.execute("DELETE FROM review_log WHERE item_id = ?", (iid,))
        c.execute("DELETE FROM review_items WHERE kind = 'rep' AND ref = ?", (str(i),))
        c.execute("DELETE FROM repertoire WHERE id = ?", (i,))
    return len(ids)


def delete(rep_id: int) -> int:
    with db.session() as c:
        return _delete_subtree(c, rep_id)


def repertoire(color: str) -> dict:
    with db.session() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id, epd, uci, san, line, is_user FROM repertoire WHERE color = ? ORDER BY LENGTH(line), id",
            (color,),
        )]
        due = c.execute(
            """SELECT COUNT(*) FROM review_items i JOIN repertoire r ON i.kind = 'rep' AND i.ref = CAST(r.id AS TEXT)
               WHERE r.color = ? AND i.due <= ?""",
            (color, int(time.time())),
        ).fetchone()[0]
    return {"color": color, "moves": rows, "due": due, "user_moves": sum(1 for r in rows if r["is_user"])}


def drill_next(color: str | None = None, exclude: int | None = None, practice: bool = False) -> dict | None:
    """Next repertoire move to recall. practice=True ignores due dates."""
    now = int(time.time())
    with db.session() as c:
        q = """SELECT i.id AS item_id, i.reps, i.due, r.* FROM review_items i
               JOIN repertoire r ON i.kind = 'rep' AND i.ref = CAST(r.id AS TEXT)
               WHERE i.id != ?"""
        args: list = [exclude or -1]
        if color:
            q += " AND r.color = ?"
            args.append(color)
        if not practice:
            q += " AND i.due <= ?"
            args.append(now)
        q += " ORDER BY i.due ASC LIMIT 1" if not practice else " ORDER BY RANDOM() LIMIT 1"
        row = c.execute(q, args).fetchone()
        if row is None:
            return None
        due_left = c.execute(
            "SELECT COUNT(*) FROM review_items WHERE kind = 'rep' AND due <= ?", (now,)
        ).fetchone()[0]
    line = row["line"].split() if row["line"] else []
    board = board_from(None, line)
    return {
        "item_id": row["item_id"], "rep_id": row["id"], "color": row["color"], "line": line,
        "line_san": _sans(line), "fen": board.fen(), "uci": row["uci"], "san": row["san"],
        "opening": name_for_line(None, line + [row["uci"]]), "remaining": due_left, "reps": row["reps"],
    }


def _sans(moves: list[str]) -> list[str]:
    b = chess.Board()
    out = []
    for u in moves:
        mv = chess.Move.from_uci(u)
        out.append(b.san(mv))
        b.push(mv)
    return out


# ------------------------------------------------- did you follow your prep?

def check_game(game_id: str) -> dict | None:
    with db.session() as c:
        g = c.execute("SELECT pgn, user_color FROM games WHERE id = ?", (game_id,)).fetchone()
        if g is None:
            return None
        color = g["user_color"]
        rep: dict[str, dict[str, sqlite3.Row]] = {}
        for r in c.execute("SELECT epd, uci, san, is_user FROM repertoire WHERE color = ?", (color,)):
            rep.setdefault(r["epd"], {})[r["uci"]] = r
    if not rep:
        return {"has_repertoire": False}
    game = chess.pgn.read_game(io.StringIO(g["pgn"]))
    if game is None or game.board().fen() != chess.STARTING_FEN:
        return {"has_repertoire": True, "event": None}
    board = game.board()
    for i, mv in enumerate(game.mainline_moves()):
        key = epd(board)
        options = rep.get(key)
        user_turn = (board.turn == chess.WHITE) == (color == "white")
        ply = i + 1
        if not options:
            return {"has_repertoire": True, "event": "end", "ply": ply,
                    "message": f"Your repertoire ran out before move {(ply + 1) // 2} — consider extending it."}
        if mv.uci() not in options:
            played = board.san(mv)
            if user_turn:
                expected = next((o["san"] for o in options.values() if o["is_user"]), None)
                return {"has_repertoire": True, "event": "you_deviated", "ply": ply, "played": played,
                        "expected": expected,
                        "message": f"You left your repertoire at move {(ply + 1) // 2}: played {played}, your prep says {expected}."}
            return {"has_repertoire": True, "event": "opponent_deviated", "ply": ply, "played": played,
                    "moves": [m.uci() for m in list(game.mainline_moves())[:i + 1]],
                    "message": f"Your opponent left your prep at move {(ply + 1) // 2} with {played} — add a reply to your repertoire."}
        board.push(mv)
    return {"has_repertoire": True, "event": "followed", "message": "You stayed in your repertoire the whole game."}
