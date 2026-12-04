"""Phase 7e — competition: time use, tournaments against Dron, opponent preparation, event mode, safety check.

* Time use: after a timed game against Dron, how long you spent on each move — and where that hurt you
  (fast blunders, mistakes in time trouble, long thinks on easy moves).
* Tournament simulator: 5 rounds against bots around your rating (a win raises the next opponent, a loss
  lowers it — like a Swiss), your time control, a report at the end with a performance rating.
* Opponent preparation: their public games (Lichess / Chess.com) → what they play, how they score, and which
  of your opening units to review.
* Event mode: your next tournament (Coach settings) reshapes the last 14 days (see planner.py).
* Safety check: before a move in a game, which of your pieces it would leave loose — and whether it allows mate.
"""

from __future__ import annotations

import datetime as dt
import json
import random
import sqlite3
import statistics
import time
from collections import Counter

import chess

from . import db, importer, play

ROUNDS = 5
TC_PRESETS = {"5+3": (300, 3), "10+0": (600, 0), "10+5": (600, 5), "15+10": (900, 10), "30+0": (1800, 0), "30+20": (1800, 20)}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tournaments (
    id          INTEGER PRIMARY KEY,
    tc          TEXT NOT NULL,
    rounds      INTEGER NOT NULL,
    status      TEXT NOT NULL DEFAULT 'running',   -- running | finished | abandoned
    start_rating INTEGER NOT NULL,
    data        TEXT NOT NULL,                      -- JSON: [{round, bot_rating, color, play_id, result, score}]
    report      TEXT,
    created_at  INTEGER NOT NULL DEFAULT (strftime('%s','now'))
);
"""


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    c.executescript(_SCHEMA)


# ------------------------------------------------------------------ time use

def time_use(play_id: int) -> dict:
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (play_id,)).fetchone()
        if row is None:
            raise KeyError(play_id)
        rep = db.report(c, row["game_id"]) if row["game_id"] else None
    times = json.loads(row["times"] or "[]")
    if not row["tc_base"] or not times:
        return {"timed": False, "moves": [], "insights": []}
    b = chess.Board(row["start_fen"])
    moves = row["moves"].split()
    # times[] lines up with the moves played after the game started (setup moves had no clock).
    offset = len(moves) - len(times)
    user_white = row["user_color"] == "white"
    by_ply = {m["ply"]: m for m in (rep or {}).get("moves", [])}
    clock = {True: row["tc_base"] * 1000, False: row["tc_base"] * 1000}
    out = []
    for i, u in enumerate(moves):
        mv = chess.Move.from_uci(u)
        white = b.turn == chess.WHITE
        san = b.san(mv)
        b.push(mv)
        if i < offset:
            continue
        spent = times[i - offset]
        clock[white] = clock[white] - spent + (row["tc_inc"] or 0) * 1000
        if white == user_white:
            a = by_ply.get(i + 1, {})
            out.append({"ply": i + 1, "san": san, "seconds": round(spent / 1000, 1), "clock_left": round(max(0, clock[white]) / 1000),
                        "class": a.get("class"), "drop": a.get("drop")})
    insights = []
    if out:
        secs = [m["seconds"] for m in out]
        avg = statistics.fmean(secs)
        longest = max(out, key=lambda m: m["seconds"])
        insights.append(f"Average {avg:.0f} s per move; your longest think was {longest['seconds']:.0f} s on {longest['san']}.")
        fast_bad = [m for m in out if m["class"] in ("mistake", "blunder") and m["seconds"] < max(5, avg * 0.4)]
        if fast_bad:
            insights.append(f"{len(fast_bad)} mistake{'s' if len(fast_bad) != 1 else ''} played quickly "
                            f"({', '.join(m['san'] for m in fast_bad[:3])}) — slow down when the position is sharp.")
        trouble = [m for m in out if m["clock_left"] < row["tc_base"] * 0.1 and m["class"] in ("mistake", "blunder")]
        if trouble:
            insights.append(f"{len(trouble)} mistake{'s' if len(trouble) != 1 else ''} came in time trouble — "
                            "spend less time early on moves you already know.")
        slow_easy = [m for m in out if m["seconds"] > avg * 3 and m["class"] is None and (m["drop"] or 0) < 1]
        if slow_easy and len(out) > 8:
            insights.append(f"Long thinks on moves that didn't matter much: {', '.join(m['san'] for m in slow_easy[:3])}.")
    if rep is None:
        insights.append("Mistake labels appear once the game is analysed (a minute or two).")
    return {"timed": True, "tc": f"{row['tc_base'] // 60}+{row['tc_inc'] or 0}", "moves": out, "insights": insights}


# ------------------------------------------------------------------ tournaments

def _load(c: sqlite3.Connection, tid: int) -> sqlite3.Row:
    _schema(c)
    row = c.execute("SELECT * FROM tournaments WHERE id = ?", (tid,)).fetchone()
    if row is None:
        raise KeyError(tid)
    return row


def create(tc: str) -> dict:
    if tc not in TC_PRESETS:
        raise ValueError("Unknown time control")
    with db.session() as c:
        _schema(c)
        c.execute("UPDATE tournaments SET status = 'abandoned' WHERE status = 'running'")
        rating = round(play.get_play_rating(c).rating)
        first = random.choice(["white", "black"])
        data = [{"round": i + 1, "color": first if i % 2 == 0 else ("black" if first == "white" else "white"),
                 "bot_rating": None, "play_id": None, "result": None, "score": None} for i in range(ROUNDS)]
        cur = c.execute("INSERT INTO tournaments(tc, rounds, start_rating, data) VALUES (?,?,?,?)",
                        (tc, ROUNDS, rating, json.dumps(data)))
        tid = cur.lastrowid
    return get(tid)


def get(tid: int) -> dict:
    with db.session() as c:
        row = _load(c, tid)
    data = json.loads(row["data"])
    points = sum(r["score"] or 0 for r in data)
    played = sum(1 for r in data if r["score"] is not None)
    nxt = next((r for r in data if r["score"] is None), None)
    return {"id": row["id"], "tc": row["tc"], "rounds": data, "status": row["status"], "points": points, "played": played,
            "start_rating": row["start_rating"], "next_round": nxt["round"] if nxt else None,
            "report": json.loads(row["report"]) if row["report"] else None}


def current() -> dict | None:
    with db.session() as c:
        _schema(c)
        row = c.execute("SELECT id FROM tournaments WHERE status IN ('running', 'finished') ORDER BY id DESC LIMIT 1").fetchone()
    return get(row["id"]) if row else None


def history() -> list[dict]:
    with db.session() as c:
        _schema(c)
        rows = c.execute("SELECT id FROM tournaments WHERE status = 'finished' ORDER BY id DESC LIMIT 10").fetchall()
    return [get(r["id"]) for r in rows]


def play_next(tid: int) -> dict:
    """Start (or resume) the next round's game. Returns the game state."""
    with db.session() as c:
        row = _load(c, tid)
    if row["status"] != "running":
        raise ValueError("This tournament is over")
    data = json.loads(row["data"])
    nxt = next((r for r in data if r["score"] is None), None)
    if nxt is None:
        raise ValueError("All rounds are played")
    if nxt["play_id"]:
        st = play.state(nxt["play_id"])
        if st["status"] == "playing":
            return st
    points = sum(r["score"] or 0 for r in data)
    played = sum(1 for r in data if r["score"] is not None)
    # Swiss feel: start near your rating; +/-100 for every half point above/below a 50 % score.
    opp = row["start_rating"] + 50 + int(200 * (points - played / 2))
    opp = max(row["start_rating"] - 200, min(row["start_rating"] + 400, opp))
    opp = int(round(opp / 25) * 25)
    base, inc = TC_PRESETS[row["tc"]]
    st = play.new_game(nxt["color"], opp, None, [], tc_base=base, tc_inc=inc, tournament_id=tid, round_no=nxt["round"])
    nxt["bot_rating"], nxt["play_id"] = opp, st["id"]
    with db.session() as c:
        c.execute("UPDATE tournaments SET data = ? WHERE id = ?", (json.dumps(data), tid))
    return play.state(st["id"])


def record_round(tid: int, play_id: int) -> None:
    """Called by play._finish when a tournament game ends."""
    with db.session() as c:
        row = _load(c, tid)
        g = c.execute("SELECT result, user_color FROM play_games WHERE id = ?", (play_id,)).fetchone()
        data = json.loads(row["data"])
        for r in data:
            if r["play_id"] == play_id and r["score"] is None:
                res = g["result"]
                r["result"] = res
                r["score"] = 0.5 if res == "1/2-1/2" else 1.0 if (res == "1-0") == (g["user_color"] == "white") else 0.0
        status = "finished" if all(r["score"] is not None for r in data) else row["status"]
        c.execute("UPDATE tournaments SET data = ?, status = ? WHERE id = ?", (json.dumps(data), status, tid))
    if status == "finished":
        build_report(tid)


def build_report(tid: int) -> dict:
    """Score, performance rating, accuracy and time per round, where games turned, openings."""
    t = get(tid)
    rounds = t["rounds"]
    opps = [r["bot_rating"] for r in rounds if r["bot_rating"]]
    n = len([r for r in rounds if r["score"] is not None])
    w = sum(1 for r in rounds if r["score"] == 1.0)
    lo = sum(1 for r in rounds if r["score"] == 0.0)
    avg_opp = statistics.fmean(opps) if opps else 0
    perf = round(avg_opp + 400 * (w - lo) / n) if n else None
    lines, per_round = [], []
    turned: Counter = Counter()
    with db.session() as c:
        for r in rounds:
            pg = c.execute("SELECT game_id, reason, times FROM play_games WHERE id = ?", (r["play_id"],)).fetchone() if r["play_id"] else None
            gid = pg["game_id"] if pg else None
            g = c.execute("SELECT accuracy, opening FROM games WHERE id = ?", (gid,)).fetchone() if gid else None
            rep = db.report(c, gid) if gid else None
            if rep:
                u = rep["user_color"]
                prev = 50.0
                for m in rep["moves"]:
                    mine = m["win_after"] if u == "white" else 100 - m["win_after"]
                    if m["color"] == u and prev >= 40 and mine < 20:
                        turned[m["phase"]] += 1
                        break
                    prev = mine
            times = json.loads(pg["times"] or "[]") if pg else []
            per_round.append({"round": r["round"], "bot": r["bot_rating"], "color": r["color"], "result": r["result"],
                              "accuracy": g["accuracy"] if g else None, "opening": g["opening"] if g else None,
                              "reason": pg["reason"] if pg else None,
                              "avg_seconds": round(statistics.fmean(times[::2]) / 1000, 1) if len(times) > 2 else None})
    lines.append(f"You scored {t['points']}/{n} against an average opponent of {round(avg_opp)}.")
    if perf:
        lines.append(f"Performance rating: {perf}.")
    if turned:
        ph, k = turned.most_common(1)[0]
        lines.append(f"Games turned against you most often in the {ph} ({k}×) — that's next week's focus.")
    flags = sum(1 for p in per_round if p["reason"] == "time forfeit")
    if flags:
        lines.append(f"You lost {flags} game{'s' if flags != 1 else ''} on time — practise faster play in the opening.")
    report = {"performance": perf, "avg_opponent": round(avg_opp), "points": t["points"], "games": n, "lines": lines,
              "rounds": per_round}
    with db.session() as c:
        c.execute("UPDATE tournaments SET report = ? WHERE id = ?", (json.dumps(report), tid))
    return report


# ------------------------------------------------------------------ opponent preparation

# Their reply to 1.e4 / their first move as White -> your opening unit for it.
VS_BLACK = {"e7e5": "op_italian", "c7c5": "op_smith_morra", "e7e6": "op_french_adv", "c7c6": "op_fantasy",
            "d7d5": "op_scandi", "d7d6": "op_pirc150", "g7g6": "op_pirc150"}
VS_WHITE = {"e2e4": "op_caro", "d2d4": "op_kid", "c2c4": "op_kid", "g1f3": "op_kid"}


def prep(source: str, username: str, n: int = 60) -> dict:
    """Read an opponent's recent public games (nothing is saved) and summarise what to expect."""
    from .curriculum import UNIT_BY_ID

    it = importer.iter_lichess(username, n) if source == "lichess" else importer.iter_chesscom(username, n)
    as_white_first, as_black_vs_e4, as_black_vs_d4 = Counter(), Counter(), Counter()
    openings = {"white": Counter(), "black": Counter()}
    scores = {"white": [], "black": []}
    lengths = []
    count = 0
    import io

    import chess.pgn
    for g in it:
        count += 1
        game = chess.pgn.read_game(io.StringIO(g.pgn))
        if game is None:
            continue
        mv = [m.uci() for m in list(game.mainline_moves())[:2]]
        lengths.append(len(list(game.mainline_moves())) // 2)
        col = g.user_color
        scores[col].append({"win": 1.0, "draw": 0.5, "loss": 0.0}.get(g.user_result, 0.5))
        if g.opening:
            openings[col][g.opening.split(":")[0].strip().title()] += 1
        if col == "white" and mv:
            as_white_first[mv[0]] += 1
        if col == "black" and len(mv) == 2:
            (as_black_vs_e4 if mv[0] == "e2e4" else as_black_vs_d4 if mv[0] == "d2d4" else Counter())[mv[1]] += 1
    if count == 0:
        raise ValueError("No games found for that player")

    def san_first(u: str, white: bool) -> str:
        b = chess.Board()
        if not white:
            b.push(chess.Move.from_uci("e2e4"))
        try:
            return b.san(chess.Move.from_uci(u))
        except Exception:
            return u

    def top(cnt: Counter, k: int = 3) -> list[tuple[str, int]]:
        total = sum(cnt.values()) or 1
        return [(m, round(100 * v / total)) for m, v in cnt.most_common(k)]

    rec = []
    for u, pct in top(as_black_vs_e4, 2):
        uid = VS_BLACK.get(u)
        if uid and pct >= 20:
            rec.append({"unit_id": uid, "unit": UNIT_BY_ID[uid]["title"],
                        "why": f"against 1.e4 they answer {san_first(u, False)} {pct}% of the time"})
    for u, pct in top(as_white_first, 2):
        uid = VS_WHITE.get(u)
        if uid and pct >= 20:
            b = chess.Board()
            rec.append({"unit_id": uid, "unit": UNIT_BY_ID[uid]["title"],
                        "why": f"as White they open {b.san(chess.Move.from_uci(u))} {pct}% of the time"})
    seen, recs = set(), []
    for r in rec:
        if r["unit_id"] not in seen:
            seen.add(r["unit_id"])
            recs.append(r)

    def rate(xs: list[float]) -> int | None:
        return round(100 * statistics.fmean(xs)) if xs else None

    b0 = chess.Board()
    return {
        "username": username, "source": source, "games": count,
        "as_white": {"games": len(scores["white"]), "score": rate(scores["white"]),
                     "first_moves": [{"move": b0.san(chess.Move.from_uci(m)), "pct": p} for m, p in top(as_white_first)],
                     "openings": [{"name": k, "games": v} for k, v in openings["white"].most_common(5)]},
        "as_black": {"games": len(scores["black"]), "score": rate(scores["black"]),
                     "vs_e4": [{"move": san_first(m, False), "pct": p} for m, p in top(as_black_vs_e4)],
                     "openings": [{"name": k, "games": v} for k, v in openings["black"].most_common(5)]},
        "avg_moves": round(statistics.fmean(lengths)) if lengths else None,
        "recommend": recs,
        "fetched_at": int(time.time()),
    }


# ------------------------------------------------------------------ event mode

def event_info(profile: dict) -> dict | None:
    """Your next tournament if it's within 14 days (event mode), else None."""
    d = profile.get("event_date")
    if not d:
        return None
    try:
        days = (dt.date.fromisoformat(d) - dt.date.today()).days
    except ValueError:
        return None
    if not 0 <= days <= 14:
        return None
    return {"name": profile.get("event_name") or "your tournament", "date": d, "days": days}


# ------------------------------------------------------------------ safety check

NAMES = {chess.KNIGHT: "knight", chess.BISHOP: "bishop", chess.ROOK: "rook", chess.QUEEN: "queen"}


def safety_check(fen: str, uci: str) -> dict:
    """What a move would leave loose, and whether it allows mate in one."""
    from .teaching import loose_pieces

    b = chess.Board(fen)
    mv = chess.Move.from_uci(uci)
    if mv not in b.legal_moves:
        raise ValueError("Illegal move")
    me = b.turn
    before = {sq for sq in loose_pieces(b) if b.piece_at(chess.parse_square(sq)).color == me}
    b.push(mv)
    warnings = []
    for sq in loose_pieces(b):
        p = b.piece_at(chess.parse_square(sq))
        if p.color == me and (sq not in before or sq == chess.square_name(mv.to_square)):
            warnings.append(f"your {NAMES.get(p.piece_type, 'piece')} on {sq} would be loose")
    mate = next((b.san(r) for r in b.legal_moves if b.gives_check(r) and _is_mate_after(b, r)), None)
    if mate:
        warnings.insert(0, f"it allows mate in one ({mate})")
    return {"ok": not warnings, "warnings": warnings}


def _is_mate_after(b: chess.Board, mv: chess.Move) -> bool:
    b.push(mv)
    try:
        return b.is_checkmate()
    finally:
        b.pop()
