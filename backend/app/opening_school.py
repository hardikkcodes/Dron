"""Phase 7c — the opening school. An opening unit is a mini-course with the same seven steps as a tactics unit:

  learn     the unit's lessons (ideas, walkthroughs, traps) — lesson_progress
  guided    play every line of the unit with help; the lines are added to your repertoire tree first
  drill     spaced repetition of your moves in those lines (review_items kind 'rep'): >= 90 % reviewed twice
  mix       "what's the move here?" across this and your other learned openings — >= 75 % of 10
  test      10 positions from the unit's lines, no hints, timed — >= 80 %
  use       2 games in the opening: sparring against Dron from a key position, or real games where you stayed
            in your line until the opponent left it
  remember  a retention check >= 7 days after the test
"""

from __future__ import annotations

import json
import random
import sqlite3
import time

import chess

from . import db, openings
from .curriculum import UNIT_BY_ID, UNITS

MIX_N, MIX_PASS = 10, 0.75
WEAPON_DRILL_N, WEAPON_DRILL_PASS = 20, 0.85
DRILL_REPS, DRILL_SHARE = 2, 0.9
USE_GAMES = 2


def applies(unit: dict) -> bool:
    return unit["kind"] == "opening_course" and not unit.get("soon")


def _user_moves(unit: dict) -> list[tuple[str, str, str]]:
    """(line_name, line-before-move as space-joined UCI, your move) for every move of yours in the unit."""
    mine = chess.WHITE if unit["color"] == "white" else chess.BLACK
    seen, out = set(), []
    for name, line in unit["lines_uci"].items():
        b = chess.Board()
        for i, u in enumerate(line):
            if b.turn == mine and (tuple(line[:i]), u) not in seen:
                seen.add((tuple(line[:i]), u))
                out.append((name, " ".join(line[:i]), u))
            b.push(chess.Move.from_uci(u))
    return out


# ------------------------------------------------------------------ lines & repertoire

def seed(unit_id: str) -> dict:
    """Add the unit's lines to your repertoire tree (your moves become drill cards). Idempotent."""
    unit = UNIT_BY_ID[unit_id]
    replaced: list[str] = []
    added = 0
    if unit.get("weapon"):
        # A second weapon would overwrite your main repertoire (e.g. 4.b4 vs 4.c3) — it's trained on its own.
        return {"added": 0, "replaced": []}
    for line in unit["lines_uci"].values():
        r = openings.add_line(unit["color"], line)
        added += r["added"]
        replaced += [x for x in r["replaced"] if x not in replaced]
    return {"added": added, "replaced": replaced}


def lines(unit_id: str) -> dict:
    from . import teaching

    unit = UNIT_BY_ID[unit_id]
    seeded = seed(unit_id)
    with db.session() as c:
        done = set((teaching._steps_raw(c, unit_id).get("guided") or {}).get("data", {}).get("lines_done", []))
    out = []
    for name, uci in unit["lines_uci"].items():
        out.append({"name": name, "moves": uci, "san": unit["lines"][name], "done": name in done})
    return {"unit_id": unit_id, "title": unit["title"], "color": unit["color"], "lines": out,
            "replaced": seeded["replaced"], "added": seeded["added"],
            "weapon": bool(unit.get("weapon")), "clash": unit.get("clash")}


def record_drill(unit_id: str, solved: int, total: int) -> None:
    """Second weapons drill with their own line quiz (they aren't in the repertoire tree)."""
    from . import teaching

    with db.session() as c:
        d = (teaching._steps_raw(c, unit_id).get("drill") or {}).get("data", {})
        res = (d.get("results", []) + [1] * solved + [0] * max(0, total - solved))[-60:]
        teaching._put(c, unit_id, "drill", data={**d, "results": res})


def line_done(unit_id: str, name: str) -> dict:
    from . import teaching

    unit = UNIT_BY_ID[unit_id]
    if name not in unit["lines_uci"]:
        raise KeyError(name)
    with db.session() as c:
        d = (teaching._steps_raw(c, unit_id).get("guided") or {}).get("data", {})
        done = list(dict.fromkeys(d.get("lines_done", []) + [name]))
        teaching._put(c, unit_id, "guided", data={**d, "lines_done": done})
    return {"done": len(done), "total": len(unit["lines_uci"])}


def quiz_positions(unit_id: str, n: int, mixed: bool = False) -> list[dict]:
    """Your-move positions from the unit's lines (and, when mixed, from your other learned openings)."""
    units = [UNIT_BY_ID[unit_id]]
    if mixed:
        units += [u for u in UNITS if applies(u) and u["id"] != unit_id and _learned(u["id"])]
    pool = []
    for u in units:
        for name, before, mv in _user_moves(u):
            moves = before.split() if before else []
            if len(moves) < 2:
                continue  # skip 1.e4 / 1...c6 — too easy
            b = chess.Board()
            for x in moves:
                b.push(chess.Move.from_uci(x))
            pool.append({"fen": b.fen(), "moves": [mv], "orientation": u["color"], "unit": u["title"], "line": name,
                         "san": b.san(chess.Move.from_uci(mv)), "history": moves})
    random.shuffle(pool)
    # Prefer variety across lines.
    pool.sort(key=lambda p: random.random() + (0.5 if p["unit"] != UNIT_BY_ID[unit_id]["title"] and not mixed else 0))
    return pool[:n]


def _learned(unit_id: str) -> bool:
    from . import lesson_service

    prog = lesson_service.progress()
    return all(prog.get(lid, {}).get("completions", 0) > 0 for lid in UNIT_BY_ID[unit_id]["lessons"])


# ------------------------------------------------------------------ state

def state_steps(c: sqlite3.Connection, unit: dict) -> tuple[list[dict], bool]:
    """The seven steps (before the shared test/remember logic in teaching.state) and whether 'use' is satisfied."""
    from . import lesson_service, teaching

    uid = unit["id"]
    raw = teaching._steps_raw(c, uid)
    prog = lesson_service.progress()
    steps: list[dict] = []

    # 1 learn: every lesson of the unit completed
    done_l = [lid for lid in unit["lessons"] if prog.get(lid, {}).get("completions", 0) > 0]
    stored = lambda k: (raw.get(k) or {}).get("status") or "todo"  # noqa: E731  ("skipped" after a test-out)
    steps.append({"key": "learn", "status": "done" if len(done_l) == len(unit["lessons"]) else stored("learn"),
                  "detail": f"{len(done_l)}/{len(unit['lessons'])} lessons: ideas, walkthroughs, traps",
                  "progress": len(done_l) / len(unit["lessons"])})
    # 2 guided: play every line with help
    g = set(((raw.get("guided") or {}).get("data") or {}).get("lines_done", []))
    n_lines = len(unit["lines_uci"])
    steps.append({"key": "guided", "status": "done" if len(g & set(unit["lines_uci"])) >= n_lines else stored("guided"),
                  "detail": f"{len(g & set(unit['lines_uci']))}/{n_lines} lines played through with help",
                  "progress": len(g & set(unit["lines_uci"])) / n_lines})
    # 3 drill: spaced repetition of your moves in these lines (second weapons: their own line quiz)
    if unit.get("weapon"):
        res = (((raw.get("drill") or {}).get("data") or {}).get("results") or [])[-WEAPON_DRILL_N:]
        acc = sum(res) / len(res) if res else 0
        ok = len(res) >= WEAPON_DRILL_N and acc >= WEAPON_DRILL_PASS
        steps.append({"key": "drill", "status": "done" if ok else stored("drill"),
                      "detail": f"Line quiz: {round(acc * 100)}% of last {len(res)} (goal {round(WEAPON_DRILL_PASS * 100)}% of "
                                f"{WEAPON_DRILL_N}) — a second weapon, kept out of your main repertoire",
                      "progress": 1.0 if ok else min(1, len(res) / WEAPON_DRILL_N) * min(1, acc / WEAPON_DRILL_PASS)})
        return _after_drill(c, unit, raw, steps, stored)
    total = reviewed = 0
    for _, before, mv in _user_moves(unit):
        total += 1
        r = c.execute(
            """SELECT i.reps FROM repertoire r JOIN review_items i ON i.kind = 'rep' AND i.ref = CAST(r.id AS TEXT)
               WHERE r.color = ? AND r.line = ? AND r.uci = ? AND r.is_user = 1""",
            (unit["color"], before, mv),
        ).fetchone()
        if r and r["reps"] >= DRILL_REPS:
            reviewed += 1
    share = reviewed / total if total else 0
    steps.append({"key": "drill", "status": "done" if share >= DRILL_SHARE else stored("drill"),
                  "detail": f"{reviewed}/{total} of your moves recalled at least twice in the line trainer",
                  "progress": min(1, share / DRILL_SHARE)})
    return _after_drill(c, unit, raw, steps, stored)


def _after_drill(c: sqlite3.Connection, unit: dict, raw: dict, steps: list[dict], stored) -> tuple[list[dict], bool]:
    # 4 mix
    res = (((raw.get("mix") or {}).get("data") or {}).get("results") or [])[-MIX_N:]
    acc = sum(res) / len(res) if res else 0
    ok = len(res) >= MIX_N and acc >= MIX_PASS
    steps.append({"key": "mix", "status": "done" if ok else (raw.get("mix") or {}).get("status") or "todo",
                  "detail": f"\"What's the move?\": {round(acc * 100)}% of last {len(res)} (goal {round(MIX_PASS * 100)}% of {MIX_N})",
                  "progress": 1.0 if ok else min(1, len(res) / MIX_N) * min(1, acc / MIX_PASS)})
    # 6 use (computed here, inserted by teaching.state after the test)
    spar = _spar_games(c, unit)
    real = _real_games(c, unit)
    use_ok = spar + real >= USE_GAMES
    use = {"key": "use", "status": "done" if use_ok else "todo",
           "detail": f"{spar} sparring game{'s' if spar != 1 else ''} vs Dron + {real} real game{'s' if real != 1 else ''} "
                     f"where you stayed in your line (goal {USE_GAMES})",
           "progress": min(1, (spar + real) / USE_GAMES)}
    return steps + [use], use_ok


def _spar_games(c: sqlite3.Connection, unit: dict) -> int:
    n = 0
    for r in c.execute("SELECT moves, user_color FROM play_games WHERE status = 'finished' AND reason != 'abandoned'"):
        if r["user_color"] != unit["color"]:
            continue
        mv = (r["moves"] or "").split()
        if any(mv[:len(s)] == s for s in unit["spar_uci"]):
            n += 1
    return n


def _real_games(c: sqlite3.Connection, unit: dict) -> int:
    """Recent games in this opening where you didn't leave the line first."""
    # Only games played after you started this unit count — the old ones were before you studied it.
    try:
        row = c.execute("SELECT started_at FROM curriculum_progress WHERE unit_id = ?", (unit["id"],)).fetchone()
    except sqlite3.OperationalError:
        row = None
    if not row or not row["started_at"]:
        return 0
    first = {tuple(v[:2]) for v in unit["lines_uci"].values()}
    rows = c.execute(
        """SELECT id, pgn FROM games WHERE user_color = ? AND source != 'local' AND played_at > ?
           ORDER BY played_at DESC LIMIT 20""",
        (unit["color"], row["started_at"]),
    ).fetchall()
    n = 0
    for r in rows:
        try:
            import io

            import chess.pgn
            g = chess.pgn.read_game(io.StringIO(r["pgn"]))
            moves = [m.uci() for m in list(g.mainline_moves())[:2]] if g else []
        except Exception:
            continue
        if tuple(moves) not in first:
            continue
        chk = openings.check_game(r["id"]) or {}
        if chk.get("event") in ("followed", "opponent_deviated", "end") and (chk.get("ply") or 99) >= 6:
            n += 1
    return n


# ------------------------------------------------------------------ sessions

def session_steps(unit: dict, which: str) -> list[dict]:
    from .lessons import LESSON_BY_ID
    from . import lesson_service

    uid, title = unit["id"], unit["title"]
    base = {"module_id": uid, "module": title}
    if which == "learn":
        prog = lesson_service.progress()
        todo = [lid for lid in unit["lessons"] if not prog.get(lid, {}).get("completions")] or unit["lessons"][:1]
        return [{**base, "kind": "lesson", "title": LESSON_BY_ID[lid]["title"], "subtitle": f"Lesson · {title}",
                 "minutes": 8, "params": {"lesson_id": lid}} for lid in todo[:2]]
    if which == "guided":
        return [{**base, "kind": "lines", "title": f"Play the lines: {title}",
                 "subtitle": "Your moves, with help — they're added to your repertoire", "minutes": 8,
                 "params": {"unit_id": uid}}]
    if which == "drill":
        if unit.get("weapon"):
            return [{**base, "kind": "linequiz", "title": f"Line quiz: {title}", "subtitle": "Your moves in this weapon, one try each",
                     "minutes": 6, "params": {"unit_id": uid, "count": 12, "unit_step": "drill", "mixed": False}}]
        return [{**base, "kind": "drill", "title": f"Line trainer: {title}", "subtitle": "Spaced repetition of your moves",
                 "minutes": 6, "params": {"count": 15}}]
    if which == "mix":
        return [{**base, "kind": "linequiz", "title": "What's the move here?", "subtitle": "Positions from your openings, mixed",
                 "minutes": 6, "params": {"unit_id": uid, "count": MIX_N, "unit_step": "mix"}}]
    if which == "use":
        line = random.choice(unit["spar_uci"])
        return [{**base, "kind": "play", "title": f"Sparring: {title}", "subtitle": "Play on from a key position against Dron",
                 "minutes": 15, "params": {"moves": line, "color": unit["color"]}}]
    return []  # test / remember / refresher: the shared test step (teaching.step_session_steps)


def test_items(unit_id: str, n: int) -> list[dict]:
    return [{"type": "move", "fen": p["fen"], "moves": p["moves"], "orientation": p["orientation"], "line": p["line"]}
            for p in quiz_positions(unit_id, n)]




# ------------------------------------------------------------------ theory (study board & library)

def study(unit_id: str) -> dict:
    """Everything a beginner needs to study an opening: overview, ideas, mistakes, and every line with an
    explanation for each move (from opening_theory.py)."""
    from .lessons import LESSON_BY_ID
    from .opening_theory import NOTES, UNIT_THEORY

    unit = UNIT_BY_ID[unit_id]
    th = UNIT_THEORY.get(unit_id, {})
    lines = []
    for name, san_line in unit["lines"].items():
        sans = san_line.split()
        b = chess.Board()
        moves = []
        for i, san in enumerate(sans):
            mv = b.parse_san(san)
            b.push(mv)
            moves.append({"ply": i + 1, "san": san, "uci": mv.uci(), "fen": b.fen(),
                          "side": "white" if i % 2 == 0 else "black",
                          "note": NOTES.get(" ".join(sans[: i + 1]))})
        lt = th.get("lines", {}).get(name, {})
        lines.append({"name": name, "idea": lt.get("idea"), "plan": lt.get("plan"), "moves": moves})
    return {
        "unit_id": unit_id, "title": unit["title"], "color": unit["color"], "level": unit["level"],
        "weapon": bool(unit.get("weapon")), "clash": unit.get("clash"),
        "overview": th.get("overview"), "ideas": th.get("ideas", []), "mistakes": th.get("mistakes", []),
        "lessons": [{"id": lid, "title": LESSON_BY_ID[lid]["title"]} for lid in unit.get("lessons", []) if lid in LESSON_BY_ID],
        "lines": lines,
    }


def library() -> list[dict]:
    """All openings for the library page, with your progress."""
    from . import syllabus
    from .opening_theory import UNIT_THEORY

    course = syllabus.build()
    by_id = {u["id"]: u for lv in course["levels"] for u in lv["units"]}
    out = []
    for u in UNITS:
        if u["kind"] != "opening_course" or u.get("soon"):
            continue
        c = by_id.get(u["id"], {})
        out.append({"unit_id": u["id"], "title": u["title"], "color": u["color"], "level": u["level"],
                    "weapon": bool(u.get("weapon")), "overview": UNIT_THEORY.get(u["id"], {}).get("overview"),
                    "lines": len(u["lines"]), "progress": c.get("progress", 0), "mastered": c.get("mastered", False),
                    "next_step": c.get("next_step")})
    return out
