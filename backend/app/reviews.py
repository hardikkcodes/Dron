"""Spaced-repetition review queue: failed puzzles + mistakes from your games."""

from __future__ import annotations

import sqlite3
import time

from . import db, fsrs
from .analysis import TAG_LABEL, TAG_THEME
from .themes import THEME_NAMES

DAY = 86_400


def add_item(c: sqlite3.Connection, kind: str, ref: str, due: int | None = None) -> None:
    c.execute(
        "INSERT OR IGNORE INTO review_items(kind, ref, due) VALUES (?, ?, ?)",
        (kind, ref, due if due is not None else int(time.time())),
    )


def backfill_failed_puzzles() -> int:
    """Queue any puzzle whose first attempt failed but isn't in the review queue yet."""
    with db.session() as c:
        cur = c.execute(
            """INSERT OR IGNORE INTO review_items(kind, ref, due)
               SELECT 'puzzle', a.puzzle_id, a.created_at + ?
               FROM puzzle_attempts a
               WHERE a.id = (SELECT MIN(id) FROM puzzle_attempts b WHERE b.puzzle_id = a.puzzle_id)
                 AND a.solved = 0""",
            (DAY,),
        )
        return cur.rowcount


NEW_PER_DAY = 15  # like Anki: a big import backlog is introduced gradually, not all at once


def new_allowance(c: sqlite3.Connection) -> int:
    """How many never-seen review cards you can still start today."""
    started_today = c.execute(
        """SELECT COUNT(*) FROM (
             SELECT l.item_id, MIN(l.created_at) AS first FROM review_log l
             JOIN review_items i ON i.id = l.item_id WHERE i.kind IN ('mistake', 'puzzle')
             GROUP BY l.item_id)
           WHERE date(first, 'unixepoch', 'localtime') = date('now', 'localtime')"""
    ).fetchone()[0]
    return max(0, NEW_PER_DAY - started_today)


def due_count(c: sqlite3.Connection, now: int | None = None) -> int:
    """Cards due now: every learned card that's due, plus today's allowance of new ones."""
    now = now or int(time.time())
    learned = c.execute(
        "SELECT COUNT(*) FROM review_items WHERE due <= ? AND kind IN ('mistake', 'puzzle') AND reps > 0", (now,)
    ).fetchone()[0]
    new = c.execute(
        "SELECT COUNT(*) FROM review_items WHERE due <= ? AND kind IN ('mistake', 'puzzle') AND reps = 0", (now,)
    ).fetchone()[0]
    return learned + min(new, new_allowance(c))


def due_breakdown(c: sqlite3.Connection, now: int | None = None) -> dict[str, int]:
    """Due counts by kind, respecting the daily new-card limit."""
    now = now or int(time.time())
    allowance = new_allowance(c)
    out: dict[str, int] = {}
    for kind in ("mistake", "puzzle"):
        learned = c.execute(
            "SELECT COUNT(*) FROM review_items WHERE due <= ? AND kind = ? AND reps > 0", (now, kind)
        ).fetchone()[0]
        new = c.execute(
            "SELECT COUNT(*) FROM review_items WHERE due <= ? AND kind = ? AND reps = 0", (now, kind)
        ).fetchone()[0]
        take = min(new, allowance)
        allowance -= take
        out[kind] = learned + take
    return out


def items_for_game(game_id: str) -> list[dict]:
    """All 'find the better move' items from one game, in move order (ignores due dates)."""
    with db.session() as c:
        rows = c.execute(
            """SELECT i.* FROM review_items i JOIN mistake_puzzles m ON i.kind = 'mistake' AND i.ref = m.id
               WHERE m.game_id = ? ORDER BY m.ply""",
            (game_id,),
        ).fetchall()
        out = [x for x in (_item_json(c, r) for r in rows) if x]
    for i, x in enumerate(out):
        x["remaining"] = len(out) - i
    return out


def next_item(exclude: int | None = None) -> dict | None:
    now = int(time.time())
    with db.session() as c:
        # Learned cards first (they're at risk of being forgotten), then new ones within
        # today's allowance; within each, mistakes from your own games first.
        new_ok = 1 if new_allowance(c) > 0 else 0
        row = c.execute(
            """SELECT * FROM review_items WHERE due <= ? AND id != ? AND kind IN ('mistake', 'puzzle')
                 AND (reps > 0 OR ? = 1)
               ORDER BY (reps > 0) DESC, (kind = 'mistake') DESC, due ASC LIMIT 1""",
            (now, exclude or -1, new_ok),
        ).fetchone()
        if row is None:
            return None
        remaining = due_count(c, now)
        item = _item_json(c, row)
        if item is None:  # dangling reference; drop it
            c.execute("DELETE FROM review_items WHERE id = ?", (row["id"],))
            return None
    item["remaining"] = remaining
    return item


def _item_json(c: sqlite3.Connection, row: sqlite3.Row) -> dict | None:
    base = {"item_id": row["id"], "kind": row["kind"], "reps": row["reps"], "lapses": row["lapses"]}
    if row["kind"] == "puzzle":
        p = c.execute("SELECT * FROM puzzles WHERE id = ?", (row["ref"],)).fetchone()
        if p is None:
            return None
        return {
            **base,
            "puzzle": {
                "id": p["id"], "fen": p["fen"], "moves": p["moves"].split(), "rating": p["rating"],
                "themes": [{"key": t, "name": THEME_NAMES[t]} for t in p["themes"].split() if t in THEME_NAMES],
                "game_url": p["game_url"],
            },
        }
    m = c.execute(
        """SELECT m.*, g.white, g.black, g.user_color, g.played_at, g.opening, g.url
           FROM mistake_puzzles m JOIN games g ON g.id = m.game_id WHERE m.id = ?""",
        (row["ref"],),
    ).fetchone()
    if m is None:
        return None
    tags = (m["tags"] or "").split()
    return {
        **base,
        "mistake": {
            "id": m["id"], "game_id": m["game_id"], "ply": m["ply"], "fen": m["fen"],
            "played_uci": m["played_uci"], "played_san": m["played_san"],
            "best_uci": m["best_uci"], "best_san": m["best_san"],
            "accepted": m["accepted"].split(), "line_san": m["line_san"],
            "drop": m["drop_pct"], "phase": m["phase"],
            "tags": [{"key": t, "label": TAG_LABEL.get(t, t), "theme": TAG_THEME.get(t)} for t in tags],
            "opponent": m["black"] if m["user_color"] == "white" else m["white"],
            "user_color": m["user_color"], "played_at": m["played_at"],
            "opening": m["opening"], "url": m["url"],
        },
    }


def answer(item_id: int, solved: bool, time_ms: int | None) -> dict:
    now = int(time.time())
    with db.session() as c:
        row = c.execute("SELECT * FROM review_items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise KeyError(item_id)
        card = fsrs.Card(row["stability"], row["difficulty"], row["last_review"], row["reps"], row["lapses"])
        grade = fsrs.grade_for(solved, time_ms)
        new, due = fsrs.review(card, grade, now)
        c.execute(
            """UPDATE review_items SET stability = ?, difficulty = ?, last_review = ?, reps = ?, lapses = ?, due = ?
               WHERE id = ?""",
            (new.stability, new.difficulty, new.last_review, new.reps, new.lapses, due, item_id),
        )
        c.execute(
            "INSERT INTO review_log(item_id, grade, solved, time_ms) VALUES (?, ?, ?, ?)",
            (item_id, grade, int(solved), time_ms),
        )
    return {"grade": grade, "due": due, "next_in_days": round((due - now) / DAY, 2)}
