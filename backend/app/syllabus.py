"""Your course engine: levels -> units -> mastery checks (data in curriculum.py, plan in docs/CURRICULUM.md).

How it personalizes:
  * Placement: you start at the level your ratings suggest; units you already master (by data) are
    marked "tested out".
  * Ordering: within a level, units move up when your games or ratings show the weakness, when they
    match your focus areas or struggles; weak units from earlier levels are pulled forward as gaps.
  * Pace: a learner model (how fast you master units, how well you retain, when you tire) sets how
    many reps each session gets.
The weekly planner (planner.py) picks this week's units from the ordered queue, one per track slot.
"""

from __future__ import annotations

import json
import sqlite3
import statistics
import time

from . import coach, db
from .curriculum import LEVELS, TRACKS, UNIT_BY_ID, UNITS, level_for_rating, level_target
from .endgame_lessons import LESSON_BY_ID
from .puzzles import get_skill, recent_game_themes
from .themes import THEME_NAMES

# Back-compat names: a unit is the old "module".
MODULES = UNITS
MODULE_BY_ID = UNIT_BY_ID
_ORDER = {u["id"]: i for i, u in enumerate(UNITS)}

from .onboarding import ISSUES as _ISSUES  # noqa: E402

ISSUE_LABEL = dict(_ISSUES)

TACTIC_ATTEMPTS = 12  # puzzles per theme before mastery can be judged
QUICK_CHECK_ATTEMPTS = 6  # when you told me you already know the theme

# What you told me you struggle with -> units that fix it.
ISSUE_MODULES = {
    "blunders": ["f_hanging", "f_games", "l2_defender"],
    "tactics": ["f_fork", "l2_defender", "c_pins", "c_discovered", "l3_trapped", "c_deflection"],
    "calculation": ["f_backrank", "l3_long", "c_mates", "a_quiet", "l6_long"],
    "after_opening": ["c_plan", "c_trades"],
    "opening_surprise": ["f_traps", "c_traps", "op_italian", "op_caro", "op_kid"],
    "converting": ["c_convert", "a_technique", "c_trades", "l2_promotion"],
    "defending": ["c_defense"],
    "endgames": ["f_basic_mates", "f_kp", "l2_pawn_endings", "c_opposition", "l3_rook_endings", "c_rooks"],
}
PHASE_AREAS = {"opening": {"openings"}, "middlegame": {"tactics", "middlegame"}, "endgame": {"endgames"}}
# Concepts you said you know -> lesson units that become a quick check.
CONCEPT_MODULES = {
    "development": "f_principles", "center": "f_principles", "trades": "c_trades", "queen_trade": "c_trades",
    "defense": "c_defense", "swindles": "c_defense",
}


# ------------------------------------------------------------------ learner

def learner(c: sqlite3.Connection) -> dict:
    """How you learn: pace, retention, fatigue, best time of day."""
    out: dict = {"pace": "normal", "retention": None, "fatigue": False, "best_hour": None, "evidence": []}

    # Retention: recall rate on cards you'd already learned (reps > 1 at answer time ~ reviewed before).
    rows = c.execute(
        """SELECT l.solved FROM review_log l JOIN review_items i ON i.id = l.item_id
           WHERE l.created_at >= strftime('%s','now') - 30 * 86400 AND i.reps > 1"""
    ).fetchall()
    if len(rows) >= 10:
        out["retention"] = round(100 * sum(r[0] for r in rows) / len(rows))

    # Fatigue: success early vs late in a day's puzzle run.
    days: dict[str, list[int]] = {}
    for r in c.execute(
        """SELECT date(created_at, 'unixepoch', 'localtime') AS d, solved FROM puzzle_attempts
           WHERE rating_after != rating_before ORDER BY id"""
    ):
        days.setdefault(r["d"], []).append(r["solved"])
    early = [s for v in days.values() for s in v[:10]]
    late = [s for v in days.values() for s in v[20:]]
    if len(early) >= 20 and len(late) >= 15:
        drop = statistics.fmean(early) - statistics.fmean(late)
        if drop >= 0.15:
            out["fatigue"] = True
            out["evidence"].append(f"Your solve rate drops {drop:.0%} after ~20 puzzles in a day — sessions stay shorter.")

    # Best hour (needs enough data).
    hours: dict[int, list[int]] = {}
    for r in c.execute(
        "SELECT CAST(strftime('%H', created_at, 'unixepoch', 'localtime') AS INTEGER) AS h, solved FROM puzzle_attempts"
    ):
        hours.setdefault(r["h"], []).append(r["solved"])
    good = {h: statistics.fmean(v) for h, v in hours.items() if len(v) >= 15}
    if len(good) >= 2:
        out["best_hour"] = max(good, key=good.get)

    # Pace: how many attempts it took to master tactics modules vs expected.
    hist = _history(c)
    taken = [h["attempts_to_master"] for h in hist.values() if h.get("attempts_to_master")]
    if len(taken) >= 2:
        avg = statistics.fmean(taken)
        out["pace"] = "fast" if avg <= TACTIC_ATTEMPTS * 1.1 else "slow" if avg >= TACTIC_ATTEMPTS * 2 else "normal"
        out["evidence"].append(f"You master a tactics module in about {avg:.0f} puzzles ({out['pace']} pace).")
    if out["retention"] is not None:
        out["evidence"].append(f"You remember {out['retention']}% of reviewed positions.")
    return out


def reps_for(pace: str, fatigue: bool) -> int:
    n = {"fast": 8, "normal": 10, "slow": 14}[pace]
    return min(n, 8) if fatigue else n


# ------------------------------------------------------------------ progress

_PROGRESS_SCHEMA = """
CREATE TABLE IF NOT EXISTS curriculum_progress (
    unit_id            TEXT PRIMARY KEY,
    started_at         INTEGER,     -- first week it was one of your units
    mastered_at        INTEGER,
    tested_out         INTEGER NOT NULL DEFAULT 0,  -- mastered before it was ever started
    attempts_to_master INTEGER
);
"""


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    c.executescript(_PROGRESS_SCHEMA)
    # One-time move of the old JSON history (the syllabus_history setting) into the table.
    raw = c.execute("SELECT value FROM settings WHERE key = 'syllabus_history'").fetchone()
    if raw:
        for uid, h in json.loads(raw[0]).items():
            c.execute(
                """INSERT OR IGNORE INTO curriculum_progress(unit_id, started_at, mastered_at, tested_out, attempts_to_master)
                   VALUES (?,?,?,?,?)""",
                (uid, h.get("started_at"), h.get("mastered_at"), int(bool(h.get("tested_out"))), h.get("attempts_to_master")),
            )
        c.execute("DELETE FROM settings WHERE key = 'syllabus_history'")
        c.commit()


def _history(c: sqlite3.Connection) -> dict[str, dict]:
    _schema(c)
    out: dict[str, dict] = {}
    for r in c.execute("SELECT * FROM curriculum_progress"):
        h = {k: r[k] for k in ("started_at", "mastered_at", "attempts_to_master") if r[k] is not None}
        if r["mastered_at"] is not None:
            h["tested_out"] = bool(r["tested_out"])
        out[r["unit_id"]] = h
    return out


def _save_history(c: sqlite3.Connection, hist: dict) -> None:
    _schema(c)
    for uid, h in hist.items():
        if not h:
            continue
        c.execute(
            """INSERT INTO curriculum_progress(unit_id, started_at, mastered_at, tested_out, attempts_to_master)
               VALUES (?,?,?,?,?)
               ON CONFLICT(unit_id) DO UPDATE SET started_at = excluded.started_at, mastered_at = excluded.mastered_at,
                 tested_out = excluded.tested_out, attempts_to_master = excluded.attempts_to_master""",
            (uid, h.get("started_at"), h.get("mastered_at"), int(bool(h.get("tested_out"))), h.get("attempts_to_master")),
        )


def mark_started(unit_ids: list[str]) -> None:
    """Called by the planner when units become this week's units."""
    now = int(time.time())
    with db.session() as c:
        _schema(c)
        for uid in unit_ids:
            c.execute("INSERT OR IGNORE INTO curriculum_progress(unit_id, started_at) VALUES (?, ?)", (uid, now))
            c.execute("UPDATE curriculum_progress SET started_at = ? WHERE unit_id = ? AND started_at IS NULL", (now, uid))


def _theme_stats(c: sqlite3.Connection, theme: str) -> dict:
    s = c.execute("SELECT rating, attempts FROM skills WHERE skill = ?", (theme,)).fetchone()
    recent = [r[0] for r in c.execute(
        """SELECT a.solved FROM puzzle_attempts a JOIN puzzles p ON p.id = a.puzzle_id
           WHERE (' ' || p.themes || ' ') LIKE ? AND a.rating_after != a.rating_before
           ORDER BY a.id DESC LIMIT ?""",
        (f"% {theme} %", TACTIC_ATTEMPTS),
    )]
    return {"rating": s["rating"] if s else None, "attempts": s["attempts"] if s else 0,
            "recent": statistics.fmean(recent) if len(recent) >= 6 else None}


def _progress(c: sqlite3.Connection, m: dict, stage_target: int, extra: dict) -> dict:
    """(progress 0..1, mastered, checklist)"""
    kind = m["kind"]
    checks: list[dict] = []
    if kind == "tactics":
        parts = []
        known = set(extra.get("assessment", {}).get("tactics_known", []))
        for t in m["themes"]:
            st = _theme_stats(c, t)
            need_n = QUICK_CHECK_ATTEMPTS if t in known else TACTIC_ATTEMPTS
            enough = st["attempts"] >= need_n
            strong = (st["rating"] or 0) >= stage_target or (st["recent"] or 0) >= 0.75
            p = 0.4 * min(1, st["attempts"] / need_n)
            if st["rating"]:
                p += 0.6 * max(0.0, min(1.0, (st["rating"] - (stage_target - 300)) / 300))
            parts.append(p if not (enough and strong) else 1.0)
            label = THEME_NAMES.get(t, t)
            checks.append({"label": f"{label}: rating {round(st['rating']) if st['rating'] else '—'} (goal {stage_target}) "
                                    f"· {st['attempts']}/{need_n} puzzles" + (" (quick check)" if t in known else ""),
                           "done": enough and strong})
        prog = statistics.fmean(parts)
    elif kind == "endgame":
        done = 0
        for lid in m["lessons"]:
            ok = extra["endgame_done"].get(lid, 0) > 0
            done += ok
            checks.append({"label": LESSON_BY_ID[lid]["title"], "done": ok})
        prog = done / len(m["lessons"])
    elif kind == "opening":
        have = extra["rep_moves"]
        parts = []
        for col, need in m["min_moves"].items():
            n = have.get(col, 0)
            parts.append(min(1, n / need))
            checks.append({"label": f"{need} of your moves as {col} ({n} so far)", "done": n >= need})
        prog = statistics.fmean(parts)
    elif kind == "games":
        n = extra["mistakes_fixed"]
        prog = min(1, n / m["count"])
        checks.append({"label": f"Fix {m['count']} mistakes from your games ({n} so far)", "done": n >= m["count"]})
    elif kind == "convert":
        avail = extra["conversions_available"]
        need = min(m["count"], max(1, avail)) if avail else m["count"]
        n = extra["conversions_done"]
        prog = min(1, n / need)
        checks.append({"label": f"Convert {need} winning endgame{'s' if need != 1 else ''} from your games ({n} so far)",
                       "done": n >= need})
        if avail == 0:
            checks.append({"label": "No winning endgames found in your games yet — import more games", "done": False})
    elif kind == "lesson":
        from .lessons import LESSON_BY_ID as LB
        done = 0
        for lid in m["lesson_ids"]:
            ok = extra["lessons_done"].get(lid, 0) > 0
            done += ok
            checks.append({"label": LB[lid]["title"], "done": ok})
        prog = done / len(m["lesson_ids"])
    elif kind == "play":
        n = extra["play_games"]
        prog = min(1, n / m["count"])
        checks.append({"label": f"Play {m['count']} games vs the coach ({n} so far)", "done": n >= m["count"]})
    else:
        prog = 0.0
    return {"progress": round(prog, 3), "mastered": all(x["done"] for x in checks) and bool(checks), "checks": checks}


def _extra(c: sqlite3.Connection) -> dict:
    from . import endgames as eg  # avoid an import cycle at module load

    eg_done = {}
    try:
        with db.session() as c2:
            eg._schema(c2)
            eg_done = {r["key"]: r["completions"] for r in c2.execute("SELECT key, completions FROM endgame_progress")}
    except Exception:
        pass
    rep = {r["color"]: r["n"] for r in c.execute(
        "SELECT color, COUNT(*) AS n FROM repertoire WHERE is_user = 1 GROUP BY color")}
    fixed = c.execute(
        """SELECT COUNT(DISTINCT l.item_id) FROM review_log l JOIN review_items i ON i.id = l.item_id
           WHERE i.kind = 'mistake' AND l.solved = 1"""
    ).fetchone()[0]
    play_games = c.execute(
        "SELECT COUNT(*) FROM play_games WHERE status = 'finished' AND reason != 'abandoned'"
    ).fetchone()[0]
    try:
        conv_avail = len(eg.conversions(limit=50))
    except Exception:
        conv_avail = 0
    from . import lesson_service, onboarding
    lessons_done = {k: v["completions"] for k, v in lesson_service.progress().items()}
    return {
        "lessons_done": lessons_done, "assessment": onboarding.get_assessment(),
        "endgame_done": eg_done, "rep_moves": rep, "mistakes_fixed": fixed, "play_games": play_games,
        "conversions_available": conv_avail,
        "conversions_done": sum(1 for k, v in eg_done.items() if k.startswith("conv:") and v > 0),
    }


# ------------------------------------------------------------------ the course

def _start_level(profile: dict, overall: float, puzzle_attempts: int, play_rating: float | None) -> int:
    """Where you start: your data wins over your self-assessment once there's enough of it."""
    if puzzle_attempts >= 30:
        return level_for_rating(overall)
    if play_rating:
        return level_for_rating(play_rating)
    return {"beginner": 0, "intermediate": 2, "advanced": 4}[profile.get("level", "intermediate")]


def build(active_ids: list[str] | None = None) -> dict:
    """The whole course with your progress. `active_ids` = this week's units (defaults to the saved week plan)."""
    from . import play as play_mod  # avoid an import cycle at module load

    now = int(time.time())
    profile = coach.get_profile()
    with db.session() as c:
        overall = get_skill(c, "overall")
        attempts = c.execute("SELECT COUNT(*) FROM puzzle_attempts").fetchone()[0]
        try:
            play_r = play_mod.get_play_rating(c).rating
        except Exception:
            play_r = None
        lm = learner(c)
        extra = _extra(c)
        from_games = recent_game_themes(c)
        hist = _history(c)
        start = _start_level(profile, overall.rating, attempts, play_r)
        from . import assessments
        placed = assessments.placement_level()
        if placed is not None:
            start = placed  # your placement test beats the rating estimate
        passed_exams = assessments.exams_passed()

        from . import teaching
        from .teaching_content import LEARN

        recent = teaching.recent_games(c, 10)
        motif_cnt = teaching.motif_counts(c, 20)
        units = []
        for m in UNITS:
            p = _progress(c, m, level_target(m["level"]), extra)
            if m.get("soon"):
                p = {"progress": 0.0, "mastered": False,
                     "checks": [{"label": "Lessons for this opening arrive in a later update", "done": False}]}
            elif teaching.applies(m):
                # Phase 7b: the seven-step path decides progress and mastery.
                p = teaching.state(c, m, p, has_learn=m["id"] in LEARN, games=recent)
            h = hist.setdefault(m["id"], {})
            if p["mastered"] and "mastered_at" not in h:
                h["mastered_at"] = now
                h["tested_out"] = "started_at" not in h
                if m["kind"] == "tactics":
                    total = sum((c.execute("SELECT attempts FROM skills WHERE skill = ?", (t,)).fetchone() or [0])[0]
                                for t in m["themes"])
                    h["attempts_to_master"] = round(total / len(m["themes"]))
            units.append({**m, **p, "history": h})

        # ---- personal ordering
        focus = set(profile.get("focus", []))
        weak_phase = None
        insights = coach.insights(c)
        for ins in insights:
            if ins["icon"] == "phase":
                weak_phase = ins["title"].split()[1]  # "Your <phase> is the weak link"
        conv_weak = any(i["icon"] == "endgame" for i in insights)

        a = extra["assessment"]
        claimed = set()
        for m in units:
            if m["kind"] == "tactics" and m["themes"] and set(m["themes"]) <= set(a.get("tactics_known", [])):
                claimed.add(m["id"])
            if m["kind"] == "endgame" and set(m["lessons"]) <= set(a.get("endgames_known", [])):
                claimed.add(m["id"])
        for concept in a.get("concepts_known", []):
            if concept in CONCEPT_MODULES:
                claimed.add(CONCEPT_MODULES[concept])

        def reasons(m: dict) -> tuple[list[str], float]:
            """Why this unit matters for you, and how strongly the data says so."""
            out, need = [], 0.0
            if m["kind"] == "tactics":
                hits = sum(from_games.get(t, 0) for t in m["themes"])
                if hits:
                    out.append(f"linked to {hits} mistake{'s' if hits != 1 else ''} in your recent games")
                    need += min(3.0, 0.3 * hits)
                for t in m["themes"]:
                    s = c.execute("SELECT rating, attempts FROM skills WHERE skill = ?", (t,)).fetchone()
                    if s and s["attempts"] >= 3 and s["rating"] < overall.rating - 75:
                        out.append(f"{THEME_NAMES.get(t, t)} is below your overall puzzle rating")
                        need += min(2.0, (overall.rating - s["rating"]) / 100)
                        break
            motif_hits = sum(motif_cnt.get(mt, 0) for mt in teaching.UNIT_MOTIFS.get(m["id"], []))
            if motif_hits:
                parts = [f"{teaching.MOTIF_NAMES[mt]} {motif_cnt[mt]}×" for mt in teaching.UNIT_MOTIFS[m["id"]] if motif_cnt.get(mt)]
                out.append("in your last 20 games you " + ", ".join(parts))
                need += min(3.5, 0.15 * motif_hits)
            if m.get("shaky"):
                out.insert(0, "it was mastered, but it's showing up in your games again")
                need += 3.0
            if (m["kind"] in ("endgame", "convert") or m["track"] == "endgames") and (weak_phase == "endgame" or conv_weak):
                out.append("your games show endgames slipping")
                need += 1.5
            if m["track"] == "openings" and weak_phase == "opening":
                out.append("you lose ground in the opening")
                need += 1.5
            for issue in a.get("issues", []):
                if m["id"] in ISSUE_MODULES.get(issue, []):
                    out.append(f"you told me: {ISSUE_LABEL.get(issue, issue)}")
                    need += 1.5
                    break
            for ph in a.get("struggle_phases", []):
                if m["area"] in PHASE_AREAS.get(ph, set()):
                    out.append(f"you find the {ph} hard")
                    need += 0.8
                    break
            if m["area"] in focus:
                out.append("one of your focus areas")
            if m["id"] in claimed:
                if need > 0.8:
                    out.insert(0, "you said you know this, but your games/answers suggest a quick check")
                else:
                    need -= 1.5  # trust you: it moves down the list and only needs a quick check
            return out, need

        for m in units:
            m["claimed"] = m["id"] in claimed
            m["why"], need = reasons(m)
            score = _ORDER[m["id"]] * 0.3
            score -= need
            score -= 1.0 if m["area"] in focus else 0
            score -= m["progress"] * 0.8  # finish what you started
            m["score"] = score

        current = start
        while current < len(LEVELS) - 1 and (current in passed_exams or all(
                m["mastered"] for m in units if m["level"] == current and not m.get("soon"))):
            current += 1

        # Shaky units (mastered, but back in your games) count as open again.
        open_now = [m for m in units if (not m["mastered"] or m.get("shaky")) and m["level"] == current and not m.get("soon")]
        # Gaps from earlier levels, only when the data says they're weak.
        gaps = [m for m in units if (not m["mastered"] or m.get("shaky")) and m["level"] < current and m["why"]
                and m["kind"] in ("tactics", "safety", "endgame", "convert")]
        for g in gaps:
            g["gap"] = True
        # A track with nothing left at your level borrows the first unit of the next level (a preview).
        have_tracks = {m["track"] for m in gaps + open_now}
        preview = []
        for track in TRACKS:
            if track in have_tracks:
                continue
            nxt = next((m for m in units if not m["mastered"] and not m.get("soon") and m["track"] == track
                        and m["level"] > current), None)
            if nxt and nxt["level"] <= current + 1:
                nxt["preview"] = True
                preview.append(nxt)
        queue = sorted(gaps + open_now, key=lambda m: m["score"]) + preview

        if active_ids is None:
            from . import planner
            active_ids = planner.current_unit_ids()
        active = [m for m in units if m["id"] in set(active_ids)]
        _save_history(c, hist)

    levels = []
    for li, lv in enumerate(LEVELS):
        mods = [m for m in units if m["level"] == li]
        levels.append({
            **lv,
            "index": li,
            "target": level_target(li),
            "status": "done" if all(m["mastered"] for m in mods if not m.get("soon")) else "current" if li == current
            else "skipped" if li < current else "locked",
            "progress": round(statistics.fmean(m["progress"] for m in mods), 3),
            "units": [_module_json(m, active) for m in mods],
        })
    return {
        "levels": levels,
        "current_level": current,
        "placement": start,
        "queue": [_module_json(m, active) for m in queue],
        "active": [_module_json(m, active) for m in active],
        "learner": lm,
        "reps": reps_for(lm["pace"], lm["fatigue"]),
        "tracks": {k: v["title"] for k, v in TRACKS.items()},
    }


def _module_json(m: dict, active: list[dict]) -> dict:
    return {
        "id": m["id"], "title": m["title"], "kind": m["kind"], "area": m["area"], "desc": m["desc"],
        "track": m["track"], "level": m["level"],
        "progress": m["progress"], "mastered": m["mastered"], "checks": m["checks"], "why": m.get("why", []),
        "active": any(a["id"] == m["id"] for a in active), "gap": m.get("gap", False), "preview": m.get("preview", False),
        "tested_out": bool(m["history"].get("tested_out")) and m["mastered"],
        "themes": m.get("themes"), "lessons": m.get("lessons"), "lesson_ids": m.get("lesson_ids"),
        "claimed": m.get("claimed", False), "score": round(m.get("score", 0), 2), "soon": bool(m.get("soon")),
        "color": m.get("color"),
        "lines": [{"name": k, "san": v} for k, v in (m.get("lines") or {}).items()] or None,
        # Phase 7b path (tactics / safety units); None for other kinds.
        "steps": m.get("steps"), "next_step": m.get("next_step"), "shaky": m.get("shaky", False),
        "shaky_detail": m.get("shaky_detail"), "can_test_out": m.get("can_test_out", False),
    }
