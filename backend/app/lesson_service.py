"""Serve lessons (SAN -> UCI/FEN prepared for the board) and track your progress through them."""

from __future__ import annotations

import time

import chess

from . import db
from .lessons import LESSON_BY_ID, LESSONS

SCHEMA = """
CREATE TABLE IF NOT EXISTS lesson_progress (
    lesson_id    TEXT PRIMARY KEY,
    completions  INTEGER NOT NULL DEFAULT 0,
    best_score   REAL,
    last_at      INTEGER
);
"""


@db.schema_once
def _schema(c) -> None:
    c.executescript(SCHEMA)


def _prepare_line(san: str) -> dict:
    b = chess.Board()
    ucis, sans, fens = [], [], [b.fen()]
    for s in san.split():
        mv = b.parse_san(s)
        ucis.append(mv.uci())
        sans.append(s)
        b.push(mv)
        fens.append(b.fen())
    return {"uci": ucis, "san": sans, "fens": fens, "final_fen": b.fen()}


def progress() -> dict[str, dict]:
    with db.session() as c:
        _schema(c)
        return {r["lesson_id"]: dict(r) for r in c.execute("SELECT * FROM lesson_progress")}


def listing() -> list[dict]:
    prog = progress()
    out = []
    for x in LESSONS:
        p = prog.get(x["id"], {})
        out.append({"id": x["id"], "group": x["group"], "title": x["title"], "summary": x["summary"],
                    "opening": x.get("opening"), "side": x.get("side"), "steps": len(x["steps"]),
                    "done": p.get("completions", 0) > 0, "best_score": p.get("best_score")})
    return out


def get(lesson_id: str) -> dict:
    x = LESSON_BY_ID.get(lesson_id)
    if x is None:
        raise KeyError(lesson_id)
    steps = []
    for st in x["steps"]:
        s = dict(st)
        if st.get("moves"):
            s["line"] = _prepare_line(st["moves"])
        steps.append(s)
    return {**{k: v for k, v in x.items() if k != "steps"}, "steps": steps}


def complete(lesson_id: str, score: float) -> dict:
    if lesson_id not in LESSON_BY_ID:
        raise KeyError(lesson_id)
    with db.session() as c:
        _schema(c)
        c.execute(
            """INSERT INTO lesson_progress(lesson_id, completions, best_score, last_at) VALUES (?, 1, ?, ?)
               ON CONFLICT(lesson_id) DO UPDATE SET completions = completions + 1,
                 best_score = MAX(COALESCE(best_score, 0), excluded.best_score), last_at = excluded.last_at""",
            (lesson_id, score, int(time.time())),
        )
    return progress()[lesson_id]
