"""Phase 7f — assessments & motivation. All of them run through the shared test runner (teaching.finish_test).

* Placement test  20 tactics positions in 5 rating bands (≈ levels 1–6). Highest band with >= 60 % = your level.
* Level exam      20 positions from your current level (its tactics/attack themes, endgame themes and, when you've
                  learned them, its openings) at the level's target rating. Pass 75 % → promotion to the next level.
* Monthly check   30 positions across six skills → a radar chart, compared with last month.
* Dron Rounds     a weekly contest: the same 10 puzzles for the whole week, rising difficulty, points for speed,
                  and a contest rating of its own.
"""

from __future__ import annotations

import datetime as dt
import json
import random
import sqlite3
import time

from . import db
from .curriculum import LEVELS, UNITS, level_target
from .puzzles import _puzzle_json, get_skill

KINDS = ("placement", "exam", "monthly", "contest")
PASS = {"placement": 0.0, "exam": 0.75, "monthly": 0.0, "contest": 0.0}

TACTIC_POOL = ["fork", "pin", "skewer", "hangingPiece", "discoveredAttack", "mateIn1", "mateIn2", "backRankMate",
               "deflection", "attraction", "capturingDefender", "trappedPiece", "sacrifice", "quietMove", "intermezzo"]
TRACKS = {
    "tactics": ["fork", "pin", "skewer", "discoveredAttack", "deflection", "capturingDefender"],
    "calculation": ["mateIn2", "mateIn3", "long"],
    "endgames": ["rookEndgame", "pawnEndgame", "endgame"],
    "defence": ["defensiveMove", "equality"],
}
TRACK_TITLES = {"tactics": "Tactics", "calculation": "Calculation", "endgames": "Endgames", "defence": "Defence",
                "safety": "Board safety", "openings": "Openings"}


# ------------------------------------------------------------------ item builders

def _pick(c: sqlite3.Connection, themes: list[str] | None, lo: int, hi: int, n: int, used: set[str],
          seen: set[str], rnd: random.Random | None = None) -> list[sqlite3.Row]:
    rnd = rnd or random
    out = []
    tries = 0
    while len(out) < n and tries < n * 6:
        tries += 1
        theme = rnd.choice(themes) if themes else None
        if theme:
            ids = [r[0] for r in c.execute(
                "SELECT puzzle_id FROM puzzle_themes WHERE theme = ? AND rating BETWEEN ? AND ? LIMIT 120", (theme, lo, hi))]
        else:
            ids = [r[0] for r in c.execute("SELECT id FROM puzzles WHERE rating BETWEEN ? AND ? LIMIT 120", (lo, hi))]
        ids = sorted(i for i in ids if i not in used and i not in seen)
        if not ids:
            continue
        pid = rnd.choice(ids)
        used.add(pid)
        row = c.execute("SELECT * FROM puzzles WHERE id = ?", (pid,)).fetchone()
        if row:
            out.append(row)
    return out


def _save(c: sqlite3.Connection, unit_id: str, kind: str, items: list[dict], limit: int, title: str) -> dict:
    from .teaching import _schema as t_schema

    t_schema(c)
    cur = c.execute("INSERT INTO assessments(unit_id, kind, items, time_limit, total, started_at) VALUES (?,?,?,?,?,?)",
                    (unit_id, kind, json.dumps(items), limit, len(items), int(time.time())))
    public = [{k: v for k, v in it.items() if k != "answer"} for it in items]
    return {"id": cur.lastrowid, "unit_id": unit_id, "kind": kind, "items": public, "time_limit": limit,
            "pass_pct": round(PASS[kind] * 100), "title": title}


def start_placement() -> dict:
    bands = [(700, 950), (950, 1200), (1200, 1450), (1450, 1700), (1700, 2000)]
    items: list[dict] = []
    with db.session() as c:
        skill = get_skill(c, "overall")
        used: set[str] = set()
        for b, (lo, hi) in enumerate(bands):
            for r in _pick(c, TACTIC_POOL, lo, hi, 4, used, set()):
                items.append({"type": "puzzle", "puzzle": _puzzle_json(r, skill), "band": b, "track": "tactics"})
        return _save(c, "placement", "placement", items, 60, "Placement test")


def start_exam(level: int) -> dict:
    target = level_target(level)
    lvl_units = [u for u in UNITS if u["level"] == level and not u.get("soon")]
    themes = sorted({t for u in lvl_units if u["kind"] in ("tactics", "safety") for t in (u.get("themes") or [])})
    tactic = [t for t in themes if t not in ("rookEndgame", "pawnEndgame", "queenEndgame", "bishopEndgame",
                                              "knightEndgame", "queenRookEndgame", "zugzwang")]
    endgame = [t for t in themes if t not in tactic] or ["endgame"]
    items: list[dict] = []
    with db.session() as c:
        skill = get_skill(c, "overall")
        seen = {r[0] for r in c.execute("SELECT puzzle_id FROM puzzle_attempts")}
        used: set[str] = set()
        for r in _pick(c, tactic or TACTIC_POOL, target - 200, target + 50, 14, used, seen):
            items.append({"type": "puzzle", "puzzle": _puzzle_json(r, skill), "track": "tactics"})
        for r in _pick(c, endgame, target - 250, target, 3, used, seen):
            items.append({"type": "puzzle", "puzzle": _puzzle_json(r, skill), "track": "endgames"})
        items += _opening_items(level, 3)
        while len(items) < 20:
            extra = _pick(c, TACTIC_POOL, target - 200, target, 20 - len(items), used, seen)
            if not extra:
                break
            items += [{"type": "puzzle", "puzzle": _puzzle_json(r, skill), "track": "tactics"} for r in extra]
        random.shuffle(items)
        return _save(c, f"exam:{level}", "exam", items, 60, f"Level {level + 1} exam · {LEVELS[level]['title']}")


def _opening_items(level: int | None, n: int) -> list[dict]:
    from . import opening_school

    units = [u for u in UNITS if opening_school.applies(u) and (level is None or u["level"] <= level)
             and opening_school._learned(u["id"])]
    out: list[dict] = []
    for u in random.sample(units, len(units)):
        for p in opening_school.quiz_positions(u["id"], 2):
            out.append({"type": "move", "fen": p["fen"], "moves": p["moves"], "orientation": p["orientation"],
                        "line": p["line"], "track": "openings"})
        if len(out) >= n:
            break
    return out[:n]


def start_monthly() -> dict:
    from .teaching import spot_positions

    items: list[dict] = []
    with db.session() as c:
        skill = get_skill(c, "overall")
        r0 = round(skill.rating)
        seen = {r[0] for r in c.execute("SELECT puzzle_id FROM puzzle_attempts")}
        used: set[str] = set()
        for track, themes in TRACKS.items():
            n = {"tactics": 8, "calculation": 5, "endgames": 5, "defence": 4}[track]
            for r in _pick(c, themes, r0 - 200, r0 + 100, n, used, seen):
                items.append({"type": "puzzle", "puzzle": _puzzle_json(r, skill), "track": track})
        for p in spot_positions(4, rating_max=1600):
            items.append({"type": "spot", **p, "track": "safety"})
        opening = _opening_items(None, 4)
        items += opening
        random.shuffle(items)
        return _save(c, "monthly", "monthly", items, 60, "Monthly skills check")


def _week_key(d: dt.date | None = None) -> str:
    y, w, _ = (d or dt.date.today()).isocalendar()
    return f"{y}-W{w:02d}"


def contest_info() -> dict:
    """This week's Dron Round: taken or not, plus your contest rating history."""
    wk = _week_key()
    from .teaching import _schema as t_schema

    with db.session() as c:
        t_schema(c)
        mine = c.execute("SELECT detail FROM assessments WHERE unit_id = ? AND finished_at IS NOT NULL", (f"contest:{wk}",)).fetchone()
        hist = [json.loads(r["detail"]) for r in c.execute(
            "SELECT detail FROM assessments WHERE kind = 'contest' AND finished_at IS NOT NULL ORDER BY finished_at")]
    rating = hist[-1].get("rating_after") if hist else None
    return {"week": wk, "taken": bool(mine), "result": json.loads(mine["detail"]) if mine else None,
            "rating": rating, "history": [{"week": h.get("week"), "points": h.get("points"), "rating": h.get("rating_after")}
                                          for h in hist[-20:]]}


def start_contest() -> dict:
    wk = _week_key()
    info = contest_info()
    if info["taken"]:
        raise ValueError("You've already played this week's Dron Round — a new one starts on Monday.")
    with db.session() as c:
        skill = get_skill(c, "overall")
        r0 = int(info["rating"] or skill.rating)
        rnd = random.Random(wk)  # the same set for the whole week
        used: set[str] = set()
        items = []
        for i in range(10):
            lo = r0 - 250 + i * 70
            rows = _pick(c, TACTIC_POOL, lo, lo + 80, 1, used, set(), rnd)
            if rows:
                items.append({"type": "puzzle", "puzzle": _puzzle_json(rows[0], skill), "track": "contest", "points": i + 1,
                              "rating": rows[0]["rating"]})
        return _save(c, f"contest:{wk}", "contest", items, 120, f"Dron Round {wk}")


# ------------------------------------------------------------------ after grading

def after_finish(c: sqlite3.Connection, row: sqlite3.Row, items: list[dict], results: list[dict], detail: dict) -> dict:
    kind = row["kind"]
    for it, r in zip(items, results):
        r["track"] = it.get("track")
    if kind == "placement":
        bands: dict[int, list[int]] = {}
        for it, r in zip(items, results):
            bands.setdefault(it["band"], []).append(int(r["ok"]))
        best = -1
        for b in sorted(bands):
            if sum(bands[b]) / len(bands[b]) >= 0.6:
                best = b
        # Bands ≈ levels 1..5 (index 0..4); none passed → level 1.
        level = max(0, best)
        detail.update(placement_level=level, placement_title=LEVELS[level]["title"],
                      bands=[{"band": b, "score": sum(v), "total": len(v)} for b, v in sorted(bands.items())])
        c.execute("INSERT INTO settings(key, value) VALUES ('placement', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                  (json.dumps({"level": level, "at": int(time.time())}),))
    elif kind == "exam":
        level = int(row["unit_id"].split(":")[1])
        detail.update(level=level, level_title=LEVELS[level]["title"])
        if detail["passed"] and level + 1 < len(LEVELS):
            detail.update(promoted_to=LEVELS[level + 1]["title"])
            c.execute("INSERT INTO settings(key, value) VALUES ('promotion', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                      (json.dumps({"from": level, "to": level + 1, "title": LEVELS[level + 1]["title"], "at": int(time.time())}),))
    elif kind == "monthly":
        tracks: dict[str, list[int]] = {}
        for it, r in zip(items, results):
            tracks.setdefault(it.get("track") or "tactics", []).append(int(r["ok"]))
        scores = {k: round(100 * sum(v) / len(v)) for k, v in tracks.items()}
        prev = c.execute("SELECT detail FROM assessments WHERE kind = 'monthly' AND finished_at IS NOT NULL AND id != ? "
                         "ORDER BY finished_at DESC LIMIT 1", (row["id"],)).fetchone()
        detail.update(tracks=[{"key": k, "title": TRACK_TITLES.get(k, k), "score": v} for k, v in scores.items()],
                      previous=(json.loads(prev["detail"]).get("tracks") if prev else None))
    elif kind == "contest":
        prev = c.execute("SELECT detail FROM assessments WHERE kind = 'contest' AND finished_at IS NOT NULL AND id != ? "
                         "ORDER BY finished_at DESC LIMIT 1", (row["id"],)).fetchone()
        rating = json.loads(prev["detail"]).get("rating_after") if prev else round(get_skill(c, "overall").rating)
        points = 0.0
        for it, r in zip(items, results):
            if r["ok"]:
                secs = (r.get("time_ms") or 0) / 1000
                speed = 1.0 if secs <= 30 else max(0.5, 1 - (secs - 30) / 180)
                points += it["points"] * speed
            expected = 1 / (1 + 10 ** ((it["rating"] - rating) / 400))
            rating += 16 * (int(r["ok"]) - expected)
        detail.update(week=row["unit_id"].split(":", 1)[1], points=round(points, 1), max_points=55,
                      rating_after=round(rating), rating_before=round(json.loads(prev["detail"]).get("rating_after")) if prev else None)
    return detail


# ------------------------------------------------------------------ overview & promotion

def overview() -> dict:
    from . import syllabus
    from .teaching import _schema as t_schema

    course = syllabus.build()
    lvl = course["current_level"]
    with db.session() as c:
        t_schema(c)
        last = lambda kind: c.execute(  # noqa: E731
            "SELECT detail, finished_at FROM assessments WHERE kind = ? AND finished_at IS NOT NULL ORDER BY finished_at DESC LIMIT 1",
            (kind,)).fetchone()
        p, m = last("placement"), last("monthly")
        exams = [json.loads(r["detail"]) for r in c.execute(
            "SELECT detail FROM assessments WHERE kind = 'exam' AND finished_at IS NOT NULL ORDER BY finished_at DESC LIMIT 5")]
    days_since_monthly = (time.time() - m["finished_at"]) / 86400 if m else None
    return {
        "level": {"index": lvl, "title": course["levels"][lvl]["title"], "progress": course["levels"][lvl]["progress"]},
        "placement": json.loads(p["detail"]) if p else None,
        "exams": exams,
        "monthly": json.loads(m["detail"]) if m else None,
        "monthly_due": days_since_monthly is None or days_since_monthly >= 28,
        "contest": contest_info(),
        "promotion": pending_promotion(),
    }


def pending_promotion() -> dict | None:
    raw = db.get_setting("promotion")
    return json.loads(raw) if raw else None


def clear_promotion() -> None:
    with db.session() as c:
        c.execute("DELETE FROM settings WHERE key = 'promotion'")


def placement_level() -> int | None:
    raw = db.get_setting("placement")
    if not raw:
        return None
    d = json.loads(raw)
    return d["level"] if time.time() - d["at"] < 120 * 86400 else None


def exams_passed() -> set[int]:
    from .teaching import _schema as t_schema

    with db.session() as c:
        t_schema(c)
        return {int(r["unit_id"].split(":")[1]) for r in c.execute(
            "SELECT unit_id FROM assessments WHERE kind = 'exam' AND passed = 1")}

