"""Phase 7b — the teaching engine (docs/CURRICULUM.md §4).

Every tactics / safety unit is a mini-course with seven steps:

  learn     idea cards + worked examples (teaching_content.py)
  guided    easier positions with a hint ladder: a question -> key squares -> the piece to move
  drill     themed puzzles until the theme rating reaches the level target (safety: spotting accuracy)
  mix       a mixed set where the idea hides among others — recognition
  test      10 positions (8 on theme + 2 decoys), no hints, timed to your format; pass >= 80 %
  use       your own games: at most 1 miss of the unit's motifs in your last 10 analysed games
  remember  a retention check >= 7 days after the test

Mastered = drill + test + remember (+ use when your games give evidence). A mastered unit whose motif
shows up again in games played after mastery turns "shaky" until a short refresher is passed. Passing
the test early ("test out") skips learn / guided / drill / mix.
"""

from __future__ import annotations

import json
import random
import sqlite3
import statistics
import time
from collections import Counter

import chess

from . import coach, db, reviews
from .curriculum import UNIT_BY_ID, level_target
from .puzzles import _puzzle_json, get_skill
from .themes import THEME_NAMES

DAY = 86400
STEPS = ["learn", "guided", "drill", "mix", "test", "use", "remember"]
STEP_LABEL = {
    "learn": "Learn", "guided": "Guided", "drill": "Drill", "mix": "Mix", "test": "Test", "use": "Use it",
    "remember": "Remember",
}
GUIDED_N = 6          # guided positions to solve
MIX_N, MIX_PASS = 12, 0.75
SAFETY_DRILL_N, SAFETY_DRILL_PASS = 20, 0.85
TEST_PASS = 0.8
RETENTION_GAP = 7 * DAY
SHAKY_MISSES = 2

# Motif tags on your game mistakes (analysis.py) -> units that teach the fix.
MOTIF_UNITS: dict[str, list[str]] = {
    "hanging_piece": ["l1_safety", "f_hanging"],
    "missed_material": ["f_hanging", "l2_defender"],
    "missed_fork": ["f_fork", "l2_double"],
    "missed_mate": ["f_mate1", "f_backrank"],
    "missed_check": ["l1_safety", "f_backrank"],
    "allowed_mate": ["f_backrank", "l1_safety"],
}
UNIT_MOTIFS: dict[str, list[str]] = {}
for _m, _units in MOTIF_UNITS.items():
    for _u in _units:
        UNIT_MOTIFS.setdefault(_u, []).append(_m)
MOTIF_NAMES = {
    "hanging_piece": "hung a piece", "missed_material": "missed free material", "missed_fork": "missed a fork",
    "missed_mate": "missed a mate", "missed_check": "missed a strong check", "allowed_mate": "allowed a mate",
}

THEME_QUESTION = {
    "hangingPiece": "Is any enemy piece attacked and not defended — or defended too few times?",
    "fork": "Can one of your pieces attack two valuable targets at once?",
    "mateIn1": "Look at every check you have. Is one of them mate?",
    "mateIn2": "Which check leaves the king the fewest squares? Then: can you mate next move?",
    "backRankMate": "Is the enemy king stuck behind its own pawns? Who guards the back rank?",
    "capturingDefender": "Which enemy piece is doing an important job? Can you capture or chase it?",
    "advancedPawn": "Is there a pawn close to promotion? What stops it?",
    "promotion": "Can a pawn reach the last rank — maybe after a sacrifice or a check?",
    "pin": "Is an enemy piece standing in front of something more valuable on a line?",
    "skewer": "Can you attack a valuable piece so that it moves and exposes the one behind it?",
}


def applies(unit: dict) -> bool:
    return unit["kind"] in ("tactics", "safety", "mg_ideas") or (unit["kind"] == "opening_course" and not unit.get("soon"))


# ------------------------------------------------------------------ storage

_SCHEMA = """
CREATE TABLE IF NOT EXISTS unit_steps (
    unit_id    TEXT NOT NULL,
    step       TEXT NOT NULL,
    status     TEXT,              -- done | skipped | NULL (in progress)
    data       TEXT,              -- JSON counters (guided solved, mix results, seen puzzles...)
    updated_at INTEGER,
    PRIMARY KEY (unit_id, step)
);
CREATE TABLE IF NOT EXISTS assessments (
    id          INTEGER PRIMARY KEY,
    unit_id     TEXT NOT NULL,
    kind        TEXT NOT NULL,    -- test | retention | refresher
    items       TEXT NOT NULL,    -- JSON
    time_limit  INTEGER,          -- seconds per position (0 = untimed)
    score       INTEGER,
    total       INTEGER,
    passed      INTEGER,
    detail      TEXT,
    started_at  INTEGER NOT NULL,
    finished_at INTEGER
);
CREATE INDEX IF NOT EXISTS assessments_unit ON assessments(unit_id, kind);
"""


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    c.executescript(_SCHEMA)


def _steps_raw(c: sqlite3.Connection, unit_id: str) -> dict[str, dict]:
    _schema(c)
    out = {}
    for r in c.execute("SELECT step, status, data, updated_at FROM unit_steps WHERE unit_id = ?", (unit_id,)):
        out[r["step"]] = {"status": r["status"], "data": json.loads(r["data"] or "{}"), "updated_at": r["updated_at"]}
    return out


def _put(c: sqlite3.Connection, unit_id: str, step: str, status: str | None = None, data: dict | None = None) -> None:
    _schema(c)
    cur = c.execute("SELECT status, data FROM unit_steps WHERE unit_id = ? AND step = ?", (unit_id, step)).fetchone()
    st = status if status is not None else (cur["status"] if cur else None)
    dt = data if data is not None else (json.loads(cur["data"] or "{}") if cur else {})
    c.execute(
        """INSERT INTO unit_steps(unit_id, step, status, data, updated_at) VALUES (?,?,?,?,?)
           ON CONFLICT(unit_id, step) DO UPDATE SET status = excluded.status, data = excluded.data, updated_at = excluded.updated_at""",
        (unit_id, step, st, json.dumps(dt), int(time.time())),
    )


def _assess(c: sqlite3.Connection, unit_id: str, kind: str) -> list[sqlite3.Row]:
    _schema(c)
    return c.execute(
        "SELECT * FROM assessments WHERE unit_id = ? AND kind = ? AND finished_at IS NOT NULL ORDER BY finished_at DESC",
        (unit_id, kind),
    ).fetchall()


# ------------------------------------------------------------- your games

def recent_games(c: sqlite3.Connection, n: int = 10, after: int | None = None) -> list[tuple[str, int, dict]]:
    rows = c.execute(
        """SELECT g.id, g.played_at, a.created_at FROM games g JOIN game_analysis a ON a.game_id = g.id
           WHERE (? IS NULL OR g.played_at > ?) ORDER BY g.played_at DESC LIMIT ?""",
        (after, after, n),
    ).fetchall()
    out = []
    for r in rows:
        rep = db.report(c, r["id"], r["created_at"])
        if rep:
            out.append((r["id"], r["played_at"] or 0, rep))
    return out


def _misses(rep: dict, motifs: set[str]) -> int:
    u = rep["user_color"]
    return sum(1 for m in rep["moves"]
               if m["color"] == u and m["class"] in ("mistake", "blunder") and motifs & set(m.get("tags", [])))


def motif_counts(c: sqlite3.Connection, n_games: int = 20) -> Counter:
    """Motifs of your mistakes in your most recent analysed games."""
    cnt: Counter = Counter()
    for _, _, rep in recent_games(c, n_games):
        u = rep["user_color"]
        for m in rep["moves"]:
            if m["color"] == u and m["class"] in ("mistake", "blunder"):
                cnt.update(m.get("tags", []))
    return cnt


def game_course_links(game_id: str) -> dict:
    """For a game review: which of your course units this game's mistakes belong to."""
    with db.session() as c:
        rep = db.report(c, game_id)
    if not rep:
        return {"links": []}
    u = rep["user_color"]
    cnt: Counter = Counter()
    for m in rep["moves"]:
        if m["color"] == u and m["class"] in ("mistake", "blunder"):
            cnt.update(t for t in m.get("tags", []) if t in MOTIF_UNITS)
    links = []
    for motif, n in cnt.most_common():
        uid = MOTIF_UNITS[motif][0]
        links.append({"motif": motif, "label": f"You {MOTIF_NAMES[motif]} {n}×" if n > 1 else f"You {MOTIF_NAMES[motif]}",
                      "unit_id": uid, "unit": UNIT_BY_ID[uid]["title"]})
    return {"links": links}


# ------------------------------------------------------------------ state

def _format_limit(profile: dict, spot: bool = False) -> int:
    fmt = profile.get("format") or ""
    tc = profile.get("time_control") or "rapid"
    if "classical" in fmt or (not fmt and tc == "classical"):
        return 45 if spot else 90
    if "blitz" in fmt or (not fmt and tc in ("blitz", "bullet")):
        return 15 if spot else 20
    return 30 if spot else 45


def state(c: sqlite3.Connection, unit: dict, drill: dict, has_learn: bool, games: list | None = None) -> dict:
    """The seven steps for one unit. `drill` = the 7a progress dict (rating-based) for tactics units."""
    uid = unit["id"]
    raw = _steps_raw(c, uid)
    now = int(time.time())
    tests = _assess(c, uid, "test")
    passed_test = next((t for t in tests if t["passed"]), None)
    retention = next((t for t in _assess(c, uid, "retention") if t["passed"]), None)
    best_test = max((t["score"] / t["total"] for t in tests if t["total"]), default=None)

    def st(key):
        return (raw.get(key) or {}).get("status")

    def dat(key):
        return (raw.get(key) or {}).get("data") or {}

    steps: list[dict] = []
    if unit["kind"] == "mg_ideas":
        from . import middlegame
        steps, mastered = middlegame.state_steps(c, unit)
        for s in steps:
            s["label"] = STEP_LABEL[s["key"]]
        nxt = next((s["key"] for s in steps if s["status"] == "todo"), None)
        prog = statistics.fmean(s["progress"] for s in steps if s["status"] != "na") if any(
            s["status"] != "na" for s in steps) else 1.0
        return {"steps": steps, "next_step": nxt, "mastered": mastered, "shaky": False, "shaky_detail": None,
                "progress": round(1.0 if mastered else min(prog, 0.97), 3),
                "checks": [{"label": f"{s['label']}: {s['detail']}", "done": s["status"] in ("done", "na")} for s in steps],
                "can_test_out": False}
    opening = unit["kind"] == "opening_course"
    motifs = set(UNIT_MOTIFS.get(uid, []))
    if opening:
        from . import opening_school
        pre, use_ok = opening_school.state_steps(c, unit)
        steps += pre[:-1]
        use_step = pre[-1]
    if not opening:
        # 1 learn
        if not has_learn:
            steps.append({"key": "learn", "status": "na", "detail": "Lesson coming in a later update", "progress": 1.0})
        else:
            s = st("learn")
            steps.append({"key": "learn", "status": s or "todo", "detail": "Idea cards and worked examples",
                          "progress": 1.0 if s else 0.0})
        # 2 guided
        g = dat("guided").get("solved", 0)
        s = "done" if g >= GUIDED_N else st("guided")
        steps.append({"key": "guided", "status": s or "todo", "detail": f"{min(g, GUIDED_N)}/{GUIDED_N} positions with hints",
                      "progress": 1.0 if s else g / GUIDED_N})
        # 3 drill
        if unit["kind"] == "safety":
            res = dat("drill").get("results", [])[-SAFETY_DRILL_N:]
            acc = sum(res) / len(res) if res else 0
            ok = len(res) >= SAFETY_DRILL_N and acc >= SAFETY_DRILL_PASS
            s = "done" if ok else st("drill")
            steps.append({"key": "drill", "status": s or "todo",
                          "detail": f"Spot loose pieces: {round(acc * 100)}% of last {len(res)} (goal {round(SAFETY_DRILL_PASS * 100)}% of {SAFETY_DRILL_N})",
                          "progress": 1.0 if s else min(1, len(res) / SAFETY_DRILL_N) * min(1, acc / SAFETY_DRILL_PASS)})
        else:
            s = "done" if drill.get("mastered") else st("drill")
            detail = "; ".join(ch["label"] for ch in drill.get("checks", []))
            steps.append({"key": "drill", "status": s or "todo", "detail": detail, "progress": 1.0 if s else drill.get("progress", 0)})
        # 4 mix
        res = dat("mix").get("results", [])[-MIX_N:]
        acc = sum(res) / len(res) if res else 0
        ok = len(res) >= MIX_N and acc >= MIX_PASS
        s = "done" if ok else st("mix")
        steps.append({"key": "mix", "status": s or "todo",
                      "detail": f"Recognition: {round(acc * 100)}% of last {len(res)} mixed (goal {round(MIX_PASS * 100)}% of {MIX_N})",
                      "progress": 1.0 if s else min(1, len(res) / MIX_N) * min(1, acc / MIX_PASS)})
    # 5 test
    steps.append({"key": "test", "status": "done" if passed_test else "todo",
                  "detail": (f"Passed with {passed_test['score']}/{passed_test['total']}" if passed_test
                             else f"Best so far {round(best_test * 100)}% — pass at 80%" if best_test is not None
                             else "10 positions, no hints, pass at 80%"),
                  "progress": 1.0 if passed_test else (best_test or 0) / TEST_PASS * 0.5})
    # 6 use it (your games / sparring)
    if opening:
        steps.append(use_step)
    else:
        if not motifs:
            steps.append({"key": "use", "status": "na", "detail": "No motif to track in your games for this unit", "progress": 1.0})
            use_ok = True
        else:
            games = games if games is not None else recent_games(c, 10)
            miss = sum(_misses(rep, motifs) for _, _, rep in games)
            use_ok = len(games) >= 3 and miss <= 1
            steps.append({"key": "use", "status": "done" if use_ok else "todo",
                          "detail": f"{miss} miss{'es' if miss != 1 else ''} in your last {len(games)} games (goal: at most 1 in 10)",
                          "progress": 1.0 if use_ok else max(0.0, 1 - miss / 10)})
    # 7 remember
    if retention:
        steps.append({"key": "remember", "status": "done", "detail": "Retention check passed", "progress": 1.0})
    elif passed_test:
        due = passed_test["finished_at"] + RETENTION_GAP
        if due <= now:
            steps.append({"key": "remember", "status": "todo", "detail": "Retention check is ready", "progress": 0.0})
        else:
            day = time.strftime("%a %d %b", time.localtime(due))
            steps.append({"key": "remember", "status": "locked", "detail": f"Retention check opens {day}", "progress": 0.0})
    else:
        steps.append({"key": "remember", "status": "locked", "detail": "A week after you pass the test", "progress": 0.0})

    by = {s["key"]: s for s in steps}
    done = lambda k: by[k]["status"] in ("done", "skipped", "na")  # noqa: E731
    mastered = done("drill") and done("test") and done("remember") and use_ok

    # Shaky: the motif came back in games played after mastery.
    shaky = False
    shaky_detail = None
    try:
        hist = c.execute("SELECT mastered_at FROM curriculum_progress WHERE unit_id = ?", (uid,)).fetchone()
    except sqlite3.OperationalError:
        hist = None
    if mastered and motifs and hist and hist["mastered_at"]:
        after = recent_games(c, 10, after=hist["mastered_at"])
        miss = sum(_misses(rep, motifs) for _, _, rep in after)
        refresher = next((t for t in _assess(c, uid, "refresher") if t["passed"]), None)
        last_game = max((p for _, p, _ in after), default=0)
        if miss >= SHAKY_MISSES and not (refresher and refresher["finished_at"] > last_game):
            shaky = True
            shaky_detail = f"{miss} misses in games since you mastered it — a short refresher will fix it"

    for s in steps:
        s["label"] = STEP_LABEL[s["key"]]
    nxt = next((s["key"] for s in steps if s["status"] == "todo"), None)
    progress = statistics.fmean(s["progress"] for s in steps)
    return {
        "steps": steps, "next_step": "refresher" if shaky else nxt, "mastered": mastered, "shaky": shaky,
        "shaky_detail": shaky_detail, "progress": round(1.0 if mastered else min(progress, 0.97), 3),
        "checks": [{"label": f"{s['label']}: {s['detail']}", "done": s["status"] in ("done", "skipped", "na")} for s in steps],
        "can_test_out": not passed_test and not done("mix"),
    }


def unit_state(unit_id: str) -> dict:
    """The unit with its steps, as the unit page needs it."""
    from . import syllabus

    course = syllabus.build()
    u = next((x for lv in course["levels"] for x in lv["units"] if x["id"] == unit_id), None)
    if u is None:
        raise KeyError(unit_id)
    return {**u, "level_title": course["levels"][u["level"]]["title"], "track_title": course["tracks"][u["track"]]}


# ------------------------------------------------------------------ sessions

def step_session_steps(unit: dict, which: str, extra_count: int | None = None) -> list[dict]:
    """Session steps (the SessionRunner's JSON) for one unit step."""
    uid, title = unit["id"], unit["title"]
    base = {"module_id": uid, "module": title}
    themes = unit.get("themes") or []
    if unit["kind"] == "opening_course" and which in ("learn", "guided", "drill", "mix", "use"):
        from . import opening_school
        return opening_school.session_steps(unit, which)
    if unit["kind"] == "mg_ideas":
        from . import middlegame
        return middlegame.session_steps(unit, which)
    if which == "learn":
        return [{**base, "kind": "learn", "title": f"Learn: {title}", "subtitle": "Idea cards and worked examples",
                 "minutes": 6, "params": {"unit_id": uid}}]
    if which == "guided":
        n = extra_count or GUIDED_N
        if unit["kind"] == "safety":
            return [{**base, "kind": "spot", "title": f"Guided: {title}", "subtitle": f"{n} positions — find every loose piece, with help",
                     "minutes": round(n * 0.8), "params": {"unit_id": uid, "count": n, "mode": "guided"}}]
        return [{**base, "kind": "guided", "title": f"Guided: {title}", "subtitle": f"{n} easier positions with a hint ladder",
                 "minutes": round(n * 1.2), "params": {"unit_id": uid, "count": n}}]
    if which == "drill":
        if unit["kind"] == "safety":
            n = extra_count or SAFETY_DRILL_N
            return [{**base, "kind": "spot", "title": f"Drill: {title}", "subtitle": f"{n} positions — speed and accuracy",
                     "minutes": round(n * 0.5), "params": {"unit_id": uid, "count": n, "mode": "drill"}}]
        n = extra_count or 12
        return [{**base, "kind": "puzzles", "title": f"Drill: {title}", "subtitle": f"{n} puzzles at your level · {', '.join(THEME_NAMES.get(t, t) for t in themes)}",
                 "minutes": round(n * 0.8), "params": {"theme": ",".join(themes), "count": n, "difficulty": "auto"}}]
    if which == "mix":
        others = ["fork", "pin", "hangingPiece", "mateIn1", "mateIn2", "skewer", "discoveredAttack", "backRankMate"]
        pool = list(dict.fromkeys(themes + random.sample([t for t in others if t not in themes], 3)))
        return [{**base, "kind": "puzzles", "title": f"Mix: {title}", "subtitle": "Which idea fits? This one hides among others",
                 "minutes": round(MIX_N * 0.8),
                 "params": {"theme": ",".join(pool), "count": MIX_N, "difficulty": "auto", "unit_id": uid, "unit_step": "mix"}}]
    if which in ("test", "remember", "refresher"):
        kind = {"test": "test", "remember": "retention", "refresher": "refresher"}[which]
        label = {"test": "Unit test", "retention": "Retention check", "refresher": "Refresher"}[kind]
        n = {"test": 10, "retention": 5, "refresher": 6}[kind]
        return [{**base, "kind": "test", "title": f"{label}: {title}", "subtitle": f"{n} positions, no hints — pass at {'80' if kind != 'refresher' else '75'}%",
                 "minutes": round(n * 1.0), "params": {"unit_id": uid, "test_kind": kind}}]
    if which == "use":
        return [{**base, "kind": "play", "title": "Use it: play Dron", "subtitle": f"Look for chances to use {title.lower()} — then fix your mistakes",
                 "minutes": 15, "params": {}}]
    return []


def next_session(unit_id: str, which: str | None = None) -> dict:
    """An ephemeral session that runs the unit's next step (or `which`, e.g. "test" to test out)."""
    import datetime as dt

    u = unit_state(unit_id)
    unit = {**UNIT_BY_ID[unit_id], **u}
    step = which or u.get("next_step")
    if step is None:  # mastered: keep it sharp
        step = "drill"
    steps = step_session_steps(unit, step)
    # Learn flows straight into Guided — that's the natural lesson.
    if step == "learn":
        steps += step_session_steps(unit, "guided")
    for i, s in enumerate(steps):
        s.update(id=f"u{i + 1}", done=False, block="main")
    return {"date": dt.date.today().isoformat(), "budget": sum(s["minutes"] for s in steps), "steps": steps,
            "active_modules": [unit["title"]], "ephemeral": True, "day_title": f"{unit['title']} · {STEP_LABEL.get(step, 'Refresher')}"}


def mark_learn_done(unit_id: str) -> None:
    with db.session() as c:
        _put(c, unit_id, "learn", "done")


def record_mix(unit_id: str, solved: int, total: int) -> None:
    with db.session() as c:
        d = _steps_raw(c, unit_id).get("mix", {}).get("data", {})
        res = (d.get("results", []) + [1] * solved + [0] * max(0, total - solved))[-50:]
        _put(c, unit_id, "mix", data={**d, "results": res})


# ------------------------------------------------------------------ guided (hint ladder)

def hints_for(fen: str, moves: list[str], themes: list[str]) -> dict:
    """Three hints for the solver's first move, from the position itself (always consistent with the answer)."""
    b = chess.Board(fen)
    b.push(chess.Move.from_uci(moves[0]))  # the opponent's setup move
    mv = chess.Move.from_uci(moves[1])
    question = next((THEME_QUESTION[t] for t in themes if t in THEME_QUESTION),
                    "Checks, captures, threats: list every one for both sides before you choose.")
    me = b.turn
    after = b.copy()
    after.push(mv)
    targets = []
    for sq in after.attacks(mv.to_square):
        p = after.piece_at(sq)
        if p and p.color != me and p.piece_type != chess.PAWN:
            targets.append(chess.square_name(sq))
    if b.is_capture(mv):
        targets.insert(0, chess.square_name(mv.to_square))
    if not targets:
        targets = [chess.square_name(mv.to_square)]
    return {"question": question, "squares": list(dict.fromkeys(targets))[:3], "piece": chess.square_name(mv.from_square)}


def guided_next(unit_id: str) -> dict:
    unit = UNIT_BY_ID[unit_id]
    themes = unit.get("themes") or ["hangingPiece"]
    with db.session() as c:
        d = _steps_raw(c, unit_id).get("guided", {}).get("data", {})
        seen = set(d.get("seen", []))
        theme = random.choice(themes)
        skill = get_skill(c, theme)
        target = min(skill.rating, level_target(unit["level"])) - 300
        row = None
        for spread in (100, 250, 500, 1000):
            lo = int(target - spread)
            ids = [r[0] for r in c.execute(
                "SELECT puzzle_id FROM puzzle_themes WHERE theme = ? AND rating BETWEEN ? AND ? LIMIT 60",
                (theme, max(400, lo), int(target + spread)))]
            fresh = [i for i in ids if i not in seen]
            if fresh:
                row = c.execute("SELECT * FROM puzzles WHERE id = ?", (random.choice(fresh),)).fetchone()
                break
        if row is None:
            raise LookupError("No puzzles for this theme yet")
        pj = _puzzle_json(row, skill)
    # The question follows the unit's idea first, then the puzzle's own themes.
    hint_themes = [theme] + [t for t in themes if t != theme] + row["themes"].split()
    return {"puzzle": pj, "hints": hints_for(pj["fen"], pj["moves"], hint_themes), "solved": d.get("solved", 0),
            "goal": GUIDED_N}


def guided_result(unit_id: str, puzzle_id: str, solved: bool, hints_used: int) -> dict:
    with db.session() as c:
        d = _steps_raw(c, unit_id).get("guided", {}).get("data", {})
        d["seen"] = (d.get("seen", []) + [puzzle_id])[-300:]
        if solved:
            d["solved"] = d.get("solved", 0) + 1
            d["credit"] = round(d.get("credit", 0) + [1, 0.75, 0.5, 0.25][min(3, hints_used)], 2)
        _put(c, unit_id, "guided", data=d)
    return {"solved": d.get("solved", 0), "goal": GUIDED_N}


# ------------------------------------------------------------------ safety check ("what's loose?")

VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100}


def loose_pieces(board: chess.Board) -> list[str]:
    """Pieces (not pawns or kings) that are attacked and either undefended or attacked by a cheaper piece.
    Attackers pinned to their own king don't count — they can't capture."""
    out = []
    for sq, p in board.piece_map().items():
        if p.piece_type in (chess.KING, chess.PAWN):
            continue
        att = [a for a in board.attackers(not p.color, sq) if not board.is_pinned(not p.color, a)]
        if not att:
            continue
        cheapest = min(VALUE[board.piece_at(a).piece_type] for a in att)
        if not board.attackers(p.color, sq) or cheapest < VALUE[p.piece_type]:
            if cheapest == 100 and board.attackers(p.color, sq):
                continue  # only the king attacks it, and it's defended
            out.append(chess.square_name(sq))
    return sorted(out)


def spot_positions(n: int, rating_max: int = 1500) -> list[dict]:
    """Real positions (from the puzzle database, before the tactic is played) with their loose pieces."""
    out: list[dict] = []
    with db.session() as c:
        top = c.execute("SELECT MAX(rowid) FROM puzzles").fetchone()[0] or 0
        tries = 0
        while len(out) < n and tries < 40 and top:
            tries += 1
            rows = c.execute("SELECT fen, moves, rating FROM puzzles WHERE rowid >= ? LIMIT 80",
                             (random.randint(1, top),)).fetchall()
            for r in rows:
                if r["rating"] > rating_max:
                    continue
                b = chess.Board(r["fen"])
                b.push(chess.Move.from_uci(r["moves"].split()[0]))
                ans = loose_pieces(b)
                # Keep roughly 1 in 5 positions where nothing is loose — "nothing" is a real answer.
                if not ans and random.random() > 0.2:
                    continue
                if len(ans) > 4:
                    continue
                out.append({"fen": b.fen(), "answer": ans, "orientation": "white" if b.turn == chess.WHITE else "black"})
                if len(out) >= n:
                    break
    return out


def spot_result(unit_id: str, mode: str, correct: bool) -> dict:
    with db.session() as c:
        raw = _steps_raw(c, unit_id)
        if mode == "guided":
            d = raw.get("guided", {}).get("data", {})
            if correct:
                d["solved"] = d.get("solved", 0) + 1
            _put(c, unit_id, "guided", data=d)
            return {"solved": d.get("solved", 0), "goal": GUIDED_N}
        d = raw.get("drill", {}).get("data", {})
        d["results"] = (d.get("results", []) + [1 if correct else 0])[-50:]
        _put(c, unit_id, "drill", data=d)
        res = d["results"][-SAFETY_DRILL_N:]
        return {"accuracy": round(100 * sum(res) / len(res)), "count": len(res), "goal": SAFETY_DRILL_N}


# ------------------------------------------------------------------ tests

def start_test(unit_id: str, kind: str = "test") -> dict:
    unit = UNIT_BY_ID[unit_id]
    profile = coach.get_profile()
    n_theme, n_decoy = {"test": (8, 2), "retention": (5, 0), "refresher": (5, 1)}[kind]
    target = level_target(unit["level"])
    items: list[dict] = []
    with db.session() as c:
        _schema(c)
        if unit["kind"] == "opening_course":
            from . import opening_school
            items = opening_school.test_items(unit_id, n_theme + n_decoy)
            limit = max(15, _format_limit(profile) // 2)  # recalling your own move is quicker than a tactic
        elif unit["kind"] == "safety":
            for p in spot_positions(n_theme + n_decoy, rating_max=1600):
                items.append({"type": "spot", **p})
            limit = _format_limit(profile, spot=True)
        else:
            themes = unit.get("themes") or []
            seen = {r[0] for r in c.execute("SELECT puzzle_id FROM puzzle_attempts")}
            used: set[str] = set()

            def pick(theme: str) -> sqlite3.Row | None:
                for spread in (100, 200, 400, 800):
                    ids = [r[0] for r in c.execute(
                        "SELECT puzzle_id FROM puzzle_themes WHERE theme = ? AND rating BETWEEN ? AND ? LIMIT 80",
                        (theme, target - 150 - spread, target - 50 + spread))]
                    fresh = [i for i in ids if i not in seen and i not in used]
                    if fresh:
                        pid = random.choice(fresh)
                        used.add(pid)
                        return c.execute("SELECT * FROM puzzles WHERE id = ?", (pid,)).fetchone()
                return None

            skill = get_skill(c, "overall")
            for i in range(n_theme):
                r = pick(themes[i % len(themes)])
                if r:
                    items.append({"type": "puzzle", "puzzle": _puzzle_json(r, skill), "decoy": False})
            decoys = [t for t in ("fork", "pin", "hangingPiece", "mateIn1", "skewer", "discoveredAttack", "mateIn2") if t not in themes]
            for t in random.sample(decoys, n_decoy):
                r = pick(t)
                if r:
                    items.append({"type": "puzzle", "puzzle": _puzzle_json(r, skill), "decoy": True})
            random.shuffle(items)
            limit = _format_limit(profile)
        cur = c.execute(
            "INSERT INTO assessments(unit_id, kind, items, time_limit, total, started_at) VALUES (?,?,?,?,?,?)",
            (unit_id, kind, json.dumps(items), limit, len(items), int(time.time())),
        )
        aid = cur.lastrowid
    # The client gets the positions without the answers for spot items.
    public = [{k: v for k, v in it.items() if k != "answer"} for it in items]
    return {"id": aid, "unit_id": unit_id, "kind": kind, "items": public, "time_limit": limit,
            "pass_pct": 75 if kind == "refresher" else 80, "title": unit["title"]}


def finish_test(aid: int, answers: list[dict]) -> dict:
    """answers[i] = {solved: bool, time_ms: int} for puzzles, or {selected: [squares], time_ms} for spot items."""
    with db.session() as c:
        _schema(c)
        row = c.execute("SELECT * FROM assessments WHERE id = ?", (aid,)).fetchone()
        if row is None:
            raise KeyError(aid)
        if row["finished_at"]:
            return json.loads(row["detail"])
        items = json.loads(row["items"])
        limit = row["time_limit"] or 0
        results = []
        for it, ans in zip(items, answers + [{}] * (len(items) - len(answers))):
            t = int(ans.get("time_ms") or 0)
            in_time = not limit or t <= limit * 1000 + 1500  # small grace for the opponent's animation
            if it["type"] == "move":
                ok = bool(ans.get("solved"))
                results.append({"ok": ok and in_time, "correct": ok, "in_time": in_time, "answer": it["moves"], "time_ms": t})
            elif it["type"] == "spot":
                ok = sorted(ans.get("selected") or []) == it["answer"]
                results.append({"ok": ok and in_time, "correct": ok, "in_time": in_time, "answer": it["answer"],
                                "selected": sorted(ans.get("selected") or []), "time_ms": t})
            else:
                ok = bool(ans.get("solved"))
                results.append({"ok": ok and in_time, "correct": ok, "in_time": in_time, "puzzle_id": it["puzzle"]["id"],
                                "decoy": it.get("decoy", False), "time_ms": t})
                if not ok:
                    reviews.add_item(c, "puzzle", it["puzzle"]["id"], due=int(time.time()) + DAY)
        score = sum(r["ok"] for r in results)
        from . import assessments

        need = assessments.PASS.get(row["kind"], 0.75 if row["kind"] == "refresher" else TEST_PASS)
        passed = bool(items) and score / len(items) >= need
        detail = {"id": aid, "kind": row["kind"], "unit_id": row["unit_id"], "score": score, "total": len(items),
                  "passed": passed, "pass_pct": round(need * 100), "results": results, "time_limit": limit}
        if row["kind"] in assessments.KINDS:
            detail = assessments.after_finish(c, row, items, results, detail)
        c.execute("UPDATE assessments SET score = ?, passed = ?, detail = ?, finished_at = ? WHERE id = ?",
                  (score, int(passed), json.dumps(detail), int(time.time()), aid))
        if passed and row["kind"] == "test":
            # Test out: earlier steps you skipped count as done.
            raw = _steps_raw(c, row["unit_id"])
            for k in ("learn", "guided", "drill", "mix"):
                if not (raw.get(k) or {}).get("status"):
                    _put(c, row["unit_id"], k, "skipped")
    return detail


# ------------------------------------------------------------------ weekly letter

def weekly_letter(week_start: str, theme: dict | None, theme_why: list[str]) -> dict:
    """A short, number-based note for the start of each week. Cached once per week."""
    key = f"letter:{week_start}"
    raw = db.get_setting(key)
    if raw:
        return json.loads(raw)
    now = int(time.time())
    lines: list[str] = []
    with db.session() as c:
        def puzzles_between(a, b):
            r = c.execute("SELECT COUNT(*), COALESCE(SUM(solved), 0) FROM puzzle_attempts WHERE created_at BETWEEN ? AND ?",
                          (a, b)).fetchone()
            return r[0], r[1]
        n1, s1 = puzzles_between(now - 7 * DAY, now)
        n0, s0 = puzzles_between(now - 14 * DAY, now - 7 * DAY)
        if n1:
            rate = round(100 * s1 / n1)
            trend = ""
            if n0 >= 10:
                diff = rate - round(100 * s0 / n0)
                trend = f" ({'+' if diff >= 0 else ''}{diff} points on the week before)"
            lines.append(f"Last week you solved {s1} of {n1} puzzles — {rate}%{trend}.")
        else:
            lines.append("A fresh week. Short, regular sessions beat long rare ones — even 20 minutes counts.")
        _schema(c)
        tests = c.execute("SELECT COUNT(*), COALESCE(SUM(passed), 0) FROM assessments WHERE finished_at >= ?",
                          (now - 7 * DAY,)).fetchone()
        if tests and tests[0]:
            lines.append(f"You took {tests[0]} test{'s' if tests[0] != 1 else ''} and passed {tests[1]}.")
        cnt = motif_counts(c, 20)
        if cnt:
            motif, n = max(((m, k) for m, k in cnt.items() if m in MOTIF_NAMES), key=lambda x: x[1], default=(None, 0))
            if motif:
                lines.append(f"In your last 20 games you {MOTIF_NAMES[motif]} {n} times — the single most expensive habit to fix.")
    if theme:
        data_why = [w for w in theme_why if not w.startswith("you said you know")]
        why = f" — {data_why[0]}" if data_why else ""
        lines.append(f"This week's theme is {theme['title']}{why}. Watch for it in every game you play.")
    letter = {"week_start": week_start, "lines": lines}
    db.set_setting(key, json.dumps(letter))
    return letter
