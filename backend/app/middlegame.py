"""Phase 7d — the middlegame school: model games ("guess the move") and idea units.

Idea units (kind "mg_ideas") have three real steps — the rest of the seven are marked n/a:
  learn   the unit's lessons
  guided  guess-the-move through one of the unit's model games with >= 60 % credit (n/a if it has none)
  use     one sparring game against Dron from the unit's key position
Puzzle-backed middlegame units (Greek gift, f7, exposed king) are ordinary tactics units on the strategy track.

Guess credit: the master's move = 1; another move within 0.5 pawns of it (Stockfish) = 0.75; within 1.5 = 0.25.
"""

from __future__ import annotations


import sqlite3
import time

import chess


from . import db
from .model_games import MODEL_BY_ID, MODEL_GAMES

GUESS_PASS = 0.6

_SCHEMA = """
CREATE TABLE IF NOT EXISTS model_game_progress (
    game_id  TEXT PRIMARY KEY,
    best     REAL NOT NULL DEFAULT 0,   -- best credit share 0..1
    plays    INTEGER NOT NULL DEFAULT 0,
    last_at  INTEGER
);
"""


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    c.executescript(_SCHEMA)


def _uci(san_line: str) -> list[str]:
    b = chess.Board()
    return [b.push_san(s).uci() for s in san_line.split()]


_UCI = {g["id"]: _uci(g["moves"]) for g in MODEL_GAMES}


def progress() -> dict[str, dict]:
    with db.session() as c:
        _schema(c)
        return {r["game_id"]: dict(r) for r in c.execute("SELECT * FROM model_game_progress")}


def list_games() -> list[dict]:
    prog = progress()
    out = []
    for g in MODEL_GAMES:
        p = prog.get(g["id"], {})
        out.append({k: g[k] for k in ("id", "title", "white", "black", "year", "event", "opening", "side", "themes", "summary")}
                   | {"best": round(p.get("best", 0), 2), "plays": p.get("plays", 0), "plies": len(_UCI[g["id"]])})
    return out


def get_game(game_id: str) -> dict:
    g = MODEL_BY_ID[game_id]
    return {**{k: g[k] for k in ("id", "title", "white", "black", "year", "event", "opening", "side", "from_ply", "themes",
                                  "summary", "spar")},
            "moves": _UCI[game_id], "san": g["moves"].split(), "notes": g["notes"],
            "best": progress().get(game_id, {}).get("best", 0)}


def judge(game_id: str, ply: int, uci: str) -> dict:
    """Grade your guess for the move at `ply` (1-based) against the master's move."""
    from .engine import engine

    moves = _UCI[game_id]
    if not 1 <= ply <= len(moves):
        raise ValueError("ply out of range")
    b = chess.Board()
    for u in moves[:ply - 1]:
        b.push(chess.Move.from_uci(u))
    master = chess.Move.from_uci(moves[ply - 1])
    guess = chess.Move.from_uci(uci)
    if guess not in b.legal_moves:
        raise ValueError("illegal move")
    master_san = b.san(master)
    if guess == master:
        return {"credit": 1.0, "master": moves[ply - 1], "master_san": master_san, "same": True, "verdict": "Same as the master!"}
    me = b.turn

    def score_after(mv: chess.Move) -> int:
        bb = b.copy()
        bb.push(mv)
        if bb.is_checkmate():
            return 100000
        info = engine.raw(bb, 14, max_time=0.6)
        return info["score"].pov(me).score(mate_score=100000) or 0

    s_master, s_guess = score_after(master), score_after(guess)
    diff = s_master - s_guess
    credit = 0.75 if diff <= 50 else 0.25 if diff <= 150 else 0.0
    verdict = ("Also strong — nearly as good as the master's move." if credit == 0.75
               else "Playable, but the master's move was clearly better." if credit == 0.25
               else "The master found something much stronger.")
    return {"credit": credit, "master": moves[ply - 1], "master_san": master_san, "same": False, "verdict": verdict,
            "loss_cp": max(0, diff) if abs(diff) < 50000 else None}


def finish(game_id: str, credit: float, total: int) -> dict:
    share = credit / total if total else 0
    with db.session() as c:
        _schema(c)
        c.execute(
            """INSERT INTO model_game_progress(game_id, best, plays, last_at) VALUES (?, ?, 1, ?)
               ON CONFLICT(game_id) DO UPDATE SET best = MAX(best, excluded.best), plays = plays + 1, last_at = excluded.last_at""",
            (game_id, share, int(time.time())),
        )
    return {"share": round(share, 3), "passed": share >= GUESS_PASS}


# ------------------------------------------------------------------ idea units

def state_steps(c: sqlite3.Connection, unit: dict) -> tuple[list[dict], bool]:
    """All seven steps for an idea unit, and whether it's mastered."""
    from . import lesson_service

    prog = lesson_service.progress()
    lessons = unit.get("lessons") or []
    done_l = [lid for lid in lessons if prog.get(lid, {}).get("completions", 0) > 0]
    games = unit.get("model_games") or []
    _schema(c)
    best = {r["game_id"]: r["best"] for r in c.execute("SELECT game_id, best FROM model_game_progress")}
    top = max((best.get(g, 0) for g in games), default=0)
    spar = _spar_games(c, unit)
    na = lambda k, why: {"key": k, "status": "na", "detail": why, "progress": 1.0}  # noqa: E731
    steps = [
        {"key": "learn", "status": "done" if len(done_l) == len(lessons) else "todo",
         "detail": f"{len(done_l)}/{len(lessons)} lessons", "progress": len(done_l) / len(lessons) if lessons else 1.0},
        ({"key": "guided", "status": "done" if top >= GUESS_PASS else "todo",
          "detail": f"Guess the move in a model game: best {round(top * 100)}% (goal {round(GUESS_PASS * 100)}%)",
          "progress": min(1, top / GUESS_PASS)} if games else na("guided", "No model game for this unit")),
        na("drill", "Ideas unit — no puzzle drill"),
        na("mix", "Ideas unit — no mixed set"),
        na("test", "Ideas unit — proven in sparring instead"),
        ({"key": "use", "status": "done" if spar >= 1 else "todo",
          "detail": f"{spar} sparring game{'s' if spar != 1 else ''} from the key position (goal 1)",
          "progress": 1.0 if spar >= 1 else 0.0} if _spar_lines(unit) else na("use", "Applied through your other units")),
        na("remember", "Comes back through your games and other units"),
    ]
    mastered = all(s["status"] in ("done", "na") for s in steps)
    return steps, mastered


def _spar_lines(unit: dict) -> list[list[str]]:
    lines = [_uci(s) for s in unit.get("spar") or []]
    for gid in unit.get("model_games") or []:
        g = MODEL_BY_ID[gid]
        lines.append(_UCI[gid][: g["spar"]])
    return lines


def _spar_games(c: sqlite3.Connection, unit: dict) -> int:
    lines = _spar_lines(unit)
    n = 0
    for r in c.execute("SELECT moves FROM play_games WHERE status = 'finished' AND reason != 'abandoned'"):
        mv = (r["moves"] or "").split()
        if any(len(mv) >= len(s) and mv[:len(s)] == s for s in lines):
            n += 1
    return n


def session_steps(unit: dict, which: str) -> list[dict]:
    import random

    from . import lesson_service
    from .lessons import LESSON_BY_ID

    uid, title = unit["id"], unit["title"]
    base = {"module_id": uid, "module": title}
    if which == "learn":
        prog = lesson_service.progress()
        todo = [lid for lid in unit["lessons"] if not prog.get(lid, {}).get("completions")] or unit["lessons"][:1]
        return [{**base, "kind": "lesson", "title": LESSON_BY_ID[lid]["title"], "subtitle": f"Lesson · {title}",
                 "minutes": 8, "params": {"lesson_id": lid}} for lid in todo[:2]]
    if which == "guided" and unit.get("model_games"):
        gid = unit["model_games"][0]
        g = MODEL_BY_ID[gid]
        return [{**base, "kind": "guess", "title": f"Guess the move: {g['title']}",
                 "subtitle": f"{g['white']} – {g['black']}, {g['year']} · you play {g['side']}", "minutes": 12,
                 "params": {"game_id": gid}}]
    if which in ("use", "drill"):
        lines = _spar_lines(unit)
        if not lines:
            return []
        line = random.choice(lines)
        color = "white" if len(line) % 2 == 0 else "black"
        side = unit.get("spar_side")
        if unit.get("model_games") and line in [_UCI[g][: MODEL_BY_ID[g]["spar"]] for g in unit["model_games"]]:
            gid = next(g for g in unit["model_games"] if _UCI[g][: MODEL_BY_ID[g]["spar"]] == line)
            side = MODEL_BY_ID[gid]["side"]
        return [{**base, "kind": "play", "title": f"Sparring: {title}", "subtitle": "Play on from the key position against Dron",
                 "minutes": 15, "params": {"moves": line, "color": side or color}}]
    return []


