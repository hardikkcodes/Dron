"""Endgame trainer: curriculum lessons and 'convert your own winning endgames'.

You play against perfect defense: the Lichess 7-piece tablebase when the position is
small enough, otherwise full-strength Stockfish. A move that throws away the result
is rejected immediately ("try again") instead of letting you play on in a lost cause.
"""

from __future__ import annotations

import json
import logging
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass, field

import chess
import httpx

from . import config, db, fsrs, reviews
from .analysis import cp_of, win_pct
from .endgame_lessons import CHAPTERS, LESSON_BY_ID, LESSONS
from .engine import engine

log = logging.getLogger("chess_trainer.endgames")

TB_URL = "https://tablebase.lichess.ovh/standard"
TB_MAX_PIECES = 7
MOVE_CAP = 80  # your moves before a 'win' attempt times out
CONVERT_MIN_WIN = 85.0  # win% (your view) that counts as a winning endgame in your games

SCHEMA = """
CREATE TABLE IF NOT EXISTS tb_cache (
    fen  TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    fetched_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS endgame_progress (
    key         TEXT PRIMARY KEY,           -- lesson id, or "conv:<game_id>#<ply>"
    attempts    INTEGER NOT NULL DEFAULT 0,
    completions INTEGER NOT NULL DEFAULT 0,
    best_mistakes INTEGER,
    last_at     INTEGER
);
"""
_schema_done = False


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    global _schema_done
    if not _schema_done:
        c.executescript(SCHEMA)
        _schema_done = True


# --------------------------------------------------------------- tablebase

def _tb_key(board: chess.Board) -> str:
    # The halfmove clock matters (50-move rule), the fullmove number doesn't.
    parts = board.fen().split()
    return " ".join(parts[:5])


def tablebase(board: chess.Board) -> dict | None:
    if len(board.piece_map()) > TB_MAX_PIECES or board.castling_rights:
        return None
    key = _tb_key(board)
    with db.session() as c:
        _schema(c)
        row = c.execute("SELECT data FROM tb_cache WHERE fen = ?", (key,)).fetchone()
    if row:
        return json.loads(row["data"])
    try:
        r = httpx.get(TB_URL, params={"fen": board.fen()}, timeout=20,
                      headers={"User-Agent": config.HTTP_USER_AGENT})
        r.raise_for_status()
        data = r.json()
    except Exception as exc:
        log.warning("tablebase lookup failed: %s", exc)
        return None
    with db.session() as c:
        c.execute("INSERT OR REPLACE INTO tb_cache(fen, data, fetched_at) VALUES (?, ?, ?)",
                  (key, json.dumps(data), int(time.time())))
    return data


def _winning(cat: str | None) -> bool:
    return cat == "win"


def _not_losing(cat: str | None) -> bool:
    return cat in ("win", "draw", "cursed-win", "blessed-loss", "maybe-win", "maybe-loss", None) and cat != "loss"


# ----------------------------------------------------------------- sessions

@dataclass
class Session:
    id: str
    key: str  # progress key
    title: str
    board: chess.Board
    user_color: bool
    goal: str  # win | draw
    finish: str  # mate | promote | hold | convert
    hold_moves: int = 12
    mistakes: int = 0
    user_moves: int = 0
    hints: int = 0
    status: str = "playing"  # playing | success | failed
    message: str = ""
    history: list[str] = field(default_factory=list)
    started: float = field(default_factory=time.time)
    lesson_id: str | None = None


_sessions: dict[str, Session] = {}
_lock = threading.Lock()


def _mode(board: chess.Board) -> str:
    return "tablebase" if len(board.piece_map()) <= TB_MAX_PIECES and not board.castling_rights else "engine"


def _user_win_pct(board: chess.Board, user: bool) -> float:
    info = engine.raw(board, 16, max_time=1.0)
    w = win_pct(cp_of(info["score"]))
    return w if user == chess.WHITE else 100 - w


def _state(s: Session, extra: dict | None = None) -> dict:
    tb = tablebase(s.board) if s.status == "playing" else None
    out = {
        "id": s.id, "key": s.key, "title": s.title, "fen": s.board.fen(),
        "user_color": "white" if s.user_color == chess.WHITE else "black",
        "goal": s.goal, "finish": s.finish, "hold_moves": s.hold_moves,
        "user_moves": s.user_moves, "mistakes": s.mistakes, "hints": s.hints,
        "status": s.status, "message": s.message, "mode": _mode(s.board),
        "last_move": s.history[-1] if s.history else None,
        "dtm": abs(tb["dtm"]) if tb and tb.get("dtm") is not None else None,
        "lesson_id": s.lesson_id,
    }
    if extra:
        out.update(extra)
    return out


def start_lesson(lesson_id: str) -> dict:
    lesson = LESSON_BY_ID.get(lesson_id)
    if lesson is None:
        raise KeyError(lesson_id)
    b = chess.Board(lesson["fen"])
    s = Session(
        id=secrets.token_hex(6), key=lesson_id, title=lesson["title"], board=b, user_color=b.turn,
        goal=lesson["goal"], finish=lesson["finish"], hold_moves=lesson.get("hold_moves", 12), lesson_id=lesson_id,
    )
    with _lock:
        _sessions[s.id] = s
    _bump(s.key, attempt=True)
    return _state(s)


def start_conversion(conv_id: str) -> dict:
    game_id, ply = conv_id.rsplit("#", 1)
    with db.session() as c:
        row = c.execute("SELECT data FROM game_analysis WHERE game_id = ?", (game_id,)).fetchone()
    if row is None:
        raise KeyError(conv_id)
    rep = json.loads(row["data"])
    move = next((m for m in rep["moves"] if m["ply"] == int(ply)), None)
    if move is None:
        raise KeyError(conv_id)
    b = chess.Board(move["fen_before"])
    s = Session(
        id=secrets.token_hex(6), key=f"conv:{conv_id}", title="Convert your winning endgame", board=b,
        user_color=b.turn, goal="win", finish="convert",
    )
    with _lock:
        _sessions[s.id] = s
    _bump(s.key, attempt=True)
    return _state(s)


def get(session_id: str) -> Session:
    s = _sessions.get(session_id)
    if s is None:
        raise KeyError(session_id)
    return s


def state(session_id: str) -> dict:
    return _state(get(session_id))


def _judge(s: Session, mv: chess.Move) -> tuple[bool, str]:
    """Is this move good enough for the goal? (ok, message)"""
    b = s.board
    tb = tablebase(b)
    if tb is not None:
        cats = {m["uci"]: m["category"] for m in tb.get("moves", [])}
        cat_after = cats.get(mv.uci())  # from the opponent's point of view
        if s.goal == "win":
            ok = cat_after in ("loss",) or (cat_after is None and b.is_checkmate())
            if not ok and cat_after in ("blessed-loss",):
                return False, "That wins only in theory — the 50-move rule saves your opponent. Find a faster way."
            if not ok:
                return False, "That throws away the win. Try again."
            return True, ""
        ok = cat_after not in ("win",)
        return ok, "" if ok else "That loses! Find a move that holds the draw."
    # Engine mode: compare winning chances before and after.
    before = _user_win_pct(b, s.user_color)
    after_board = b.copy()
    after_board.push(mv)
    if after_board.is_checkmate():
        return True, ""
    after = _user_win_pct(after_board, s.user_color)
    if s.goal == "win" and after < 75 and before - after > 8:
        return False, f"That lets the win slip (winning chances {before:.0f}% → {after:.0f}%). Try again."
    return True, ""


def _opponent_reply(s: Session) -> chess.Move | None:
    b = s.board
    if b.is_game_over():
        return None
    tb = tablebase(b)
    if tb and tb.get("moves"):
        return chess.Move.from_uci(tb["moves"][0]["uci"])  # best defense
    info = engine.raw(b, 18, max_time=0.8)
    pv = info.get("pv")
    return pv[0] if pv else next(iter(b.legal_moves))


def _check_finish(s: Session, just_promoted: bool) -> None:
    b = s.board
    if b.is_checkmate():
        if b.turn != s.user_color:
            s.status, s.message = "success", "Checkmate! ✅"
        else:
            s.status, s.message = "failed", "You got mated."
        return
    if b.is_stalemate() or b.is_insufficient_material() or b.can_claim_draw():
        if s.goal == "draw":
            s.status, s.message = "success", "Draw secured ✅"
        else:
            s.status, s.message = "failed", "It's a draw — the win slipped away."
        return
    if s.goal == "draw" and s.user_moves >= s.hold_moves:
        s.status, s.message = "success", f"You held for {s.hold_moves} moves ✅"
        return
    if s.finish == "promote" and just_promoted:
        tb = tablebase(b)
        if tb is None or tb.get("category") in ("loss",):
            s.status, s.message = "success", "Promoted with a winning position ✅"
            return
    if s.finish == "convert":
        tb = tablebase(b)
        if tb is not None and tb.get("category") == "loss" and (tb.get("dtm") is None or abs(tb["dtm"]) <= 12):
            s.status, s.message = "success", "Converted — a forced mate is on the board ✅"
            return
        if tb is None and _user_win_pct(b, s.user_color) >= 99.5:
            s.status, s.message = "success", "Converted to a decisive advantage ✅"
            return
    if s.goal == "win" and s.user_moves >= MOVE_CAP:
        s.status, s.message = "failed", "Out of moves — try a more direct plan."


def move(session_id: str, uci: str) -> dict:
    s = get(session_id)
    if s.status != "playing":
        raise ValueError("Session finished")
    b = s.board
    if b.turn != s.user_color:
        raise ValueError("Not your turn")
    mv = chess.Move.from_uci(uci)
    if mv not in b.legal_moves:
        # Auto-queen if the UI sent a bare promotion move.
        mv = chess.Move.from_uci(uci + "q") if len(uci) == 4 else mv
        if mv not in b.legal_moves:
            raise ValueError("Illegal move")
    ok, msg = _judge(s, mv)
    if not ok:
        s.mistakes += 1
        return _state(s, {"rejected": True, "rejected_move": mv.uci(), "message": msg})

    promoted = mv.promotion is not None
    b.push(mv)
    s.history.append(mv.uci())
    s.user_moves += 1
    s.message = ""
    _check_finish(s, promoted)
    reply = None
    if s.status == "playing":
        reply = _opponent_reply(s)
        if reply is not None:
            b.push(reply)
            s.history.append(reply.uci())
            _check_finish(s, False)
    if s.status != "playing":
        _record(s)
    else:
        # Look up the new position while you think, so judging your next move is instant.
        threading.Thread(target=tablebase, args=(b.copy(),), daemon=True).start()
    return _state(s, {"rejected": False, "reply": reply.uci() if reply else None})


def hint(session_id: str) -> dict:
    s = get(session_id)
    tb = tablebase(s.board)
    if tb and tb.get("moves"):
        best = tb["moves"][0]
    else:
        info = engine.raw(s.board, 18, max_time=1.5)
        pv = info.get("pv") or []
        best = {"uci": pv[0].uci(), "san": s.board.san(pv[0])} if pv else None
    s.hints += 1
    return {"uci": best["uci"] if best else None, "san": best["san"] if best else None}


def _bump(key: str, attempt: bool = False) -> None:
    with db.session() as c:
        _schema(c)
        c.execute(
            """INSERT INTO endgame_progress(key, attempts, last_at) VALUES (?, 1, strftime('%s','now'))
               ON CONFLICT(key) DO UPDATE SET attempts = attempts + ?, last_at = strftime('%s','now')""",
            (key, 1 if attempt else 0),
        )


def _record(s: Session) -> None:
    clean = s.status == "success" and s.mistakes == 0 and s.hints == 0
    with db.session() as c:
        _schema(c)
        if s.status == "success":
            c.execute(
                """UPDATE endgame_progress SET completions = completions + 1,
                     best_mistakes = MIN(COALESCE(best_mistakes, 999), ?) WHERE key = ?""",
                (s.mistakes + s.hints, s.key),
            )
        # Spaced repetition: lessons (and conversions) come back to keep the technique fresh.
        reviews.add_item(c, "endgame", s.key)
        row = c.execute("SELECT * FROM review_items WHERE kind = 'endgame' AND ref = ?", (s.key,)).fetchone()
        card = fsrs.Card(row["stability"], row["difficulty"], row["last_review"], row["reps"], row["lapses"])
        grade = fsrs.GOOD if clean else fsrs.HARD if s.status == "success" else fsrs.AGAIN
        new, due = fsrs.review(card, grade)
        c.execute(
            """UPDATE review_items SET stability = ?, difficulty = ?, last_review = ?, reps = ?, lapses = ?, due = ?
               WHERE id = ?""",
            (new.stability, new.difficulty, new.last_review, new.reps, new.lapses, due, row["id"]),
        )
        c.execute("INSERT INTO review_log(item_id, grade, solved, time_ms) VALUES (?, ?, ?, ?)",
                  (row["id"], grade, int(s.status == "success"), int((time.time() - s.started) * 1000)))


# ---------------------------------------------------------- course overview

def overview() -> dict:
    now = int(time.time())
    with db.session() as c:
        _schema(c)
        prog = {r["key"]: dict(r) for r in c.execute("SELECT * FROM endgame_progress")}
        due = {r["ref"]: r["due"] for r in c.execute("SELECT ref, due FROM review_items WHERE kind = 'endgame'")}
    chapters = []
    next_lesson = None
    for cid, title, blurb in CHAPTERS:
        items = []
        for lesson in (x for x in LESSONS if x["chapter"] == cid):
            p = prog.get(lesson["id"], {})
            done = p.get("completions", 0) > 0
            item = {
                "id": lesson["id"], "title": lesson["title"], "goal": lesson["goal"], "fen": lesson["fen"],
                "tips": lesson["tips"], "attempts": p.get("attempts", 0), "completions": p.get("completions", 0),
                "best_mistakes": p.get("best_mistakes"), "done": done,
                "due": lesson["id"] in due and due[lesson["id"]] <= now,
            }
            if not done and next_lesson is None:
                next_lesson = item
            items.append(item)
        chapters.append({"id": cid, "title": title, "blurb": blurb, "lessons": items})
    total = len(LESSONS)
    completed = sum(1 for x in LESSONS if prog.get(x["id"], {}).get("completions", 0) > 0)
    due_ids = [k for k, d in due.items() if d <= now]
    return {"chapters": chapters, "total": total, "completed": completed, "next": next_lesson,
            "due": due_ids, "conversions": conversions(limit=12)}


def conversions(limit: int = 20) -> list[dict]:
    """Winning endgames from your own games — failed conversions first."""
    with db.session() as c:
        _schema(c)
        rows = c.execute(
            """SELECT g.id, g.white, g.black, g.user_color, g.user_result, g.played_at, g.opening, a.created_at
               FROM games g JOIN game_analysis a ON a.game_id = g.id ORDER BY g.played_at DESC LIMIT 200"""
        ).fetchall()
        prog = {r["key"]: dict(r) for r in c.execute("SELECT * FROM endgame_progress WHERE key LIKE 'conv:%'")}
        reps = {r["id"]: db.report(c, r["id"], r["created_at"]) for r in rows}
    out = []
    for r in rows:
        rep = reps[r["id"]]
        if rep is None:
            continue
        user = r["user_color"]
        moves = rep["moves"]
        for i, m in enumerate(moves):
            if m["color"] != user or m["phase"] != "endgame":
                continue
            w = moves[i - 1]["win_after"] if i > 0 else 50.0
            mine = w if user == "white" else 100 - w
            if mine >= CONVERT_MIN_WIN and mine < 99.5:
                key = f"{r['id']}#{m['ply']}"
                p = prog.get(f"conv:{key}", {})
                out.append({
                    "id": key, "game_id": r["id"], "fen": m["fen_before"], "ply": m["ply"],
                    "opponent": r["black"] if user == "white" else r["white"], "result": r["user_result"],
                    "played_at": r["played_at"], "win_chance": round(mine),
                    "converted_in_game": r["user_result"] == "win",
                    "pieces": len(chess.Board(m["fen_before"]).piece_map()),
                    "completions": p.get("completions", 0),
                })
                break
    out.sort(key=lambda x: (x["converted_in_game"], x["completions"] > 0, -x["played_at"]))
    return out[:limit]


def stats() -> dict:
    """How well you convert winning endgames in real games (for coach insights)."""
    conv = conversions(limit=200)
    if not conv:
        return {"winning_endgames": 0, "converted": 0}
    return {"winning_endgames": len(conv), "converted": sum(1 for x in conv if x["converted_in_game"])}
