"""The weekly rhythm (docs/CURRICULUM.md §6): one theme per week, one kind of day at a time.

Each week picks one unit per track slot from the course queue (syllabus.build). Each training day takes
the next day type in the week's sequence that you haven't completed yet — so a skipped day slides to the
next one instead of piling up. A day is complete when its main block is done. When every type is done,
the remaining days of the week are free days (reviews + optional practice).

Every day has the same shape, scaled to your minutes: warm-up 10 % (interleaved ideas you already know),
review 20 % (spaced repetition), main block 50 % (today's day type), calculation / play 20 %.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import random
import sqlite3
import time

from . import coach, db, reviews, syllabus, teaching
from .themes import THEME_NAMES

log = logging.getLogger("chess_trainer.planner")

# Ordered day types per number of training days a week.
SEQUENCES: dict[int, list[str]] = {
    7: ["learn", "practise", "calculation", "openings", "endgame_strategy", "apply", "review"],
    6: ["learn", "practise", "openings", "calculation", "endgame_strategy", "apply"],
    5: ["learn", "practise", "openings", "endgame_strategy", "apply"],
    4: ["learn", "openings", "endgame_strategy", "apply"],
    3: ["learn", "mixed", "apply"],
}
DAY_INFO: dict[str, tuple[str, str]] = {
    "learn": ("Learn day", "Meet this week's idea on easier positions, then practise it."),
    "practise": ("Practise day", "Drill this week's idea until you spot it without help — then a mixed set."),
    "calculation": ("Calculation day", "Forcing lines: calculate to the end before you move."),
    "openings": ("Openings day", "Your repertoire: new moves, and drill what you already have."),
    "endgame_strategy": ("Endgame & strategy day", "Technique you can't learn from tactics alone."),
    "mixed": ("Openings & endgames day", "Your repertoire, then endgame or strategy work."),
    "apply": ("Apply & test day", "Prove this week's idea in a unit check, then use it in a real game."),
    "review": ("Review day", "Lighter: spaced repetition and a mixed set."),
    "free": ("Free day", "This week's plan is done. Reviews keep things fresh — anything else is a bonus."),
}
# Event mode (your tournament is within 14 days): no new theory — sharpen, rehearse openings, play at the
# event's time control; the last two days are light.
EVENT_SEQUENCE = ["openings", "practise", "apply", "openings", "review"]

SET_MAX = 25  # puzzles in one set — longer sets get dull; the day adds variety instead

SLOT_TRACKS: dict[str, tuple[str, ...]] = {
    "main": ("tactics", "calculation"),
    "calculation": ("calculation",),
    "openings": ("openings",),
    "endgames": ("endgames",),
    "strategy": ("strategy",),
    "competition": ("competition",),
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS week_plan (
    week_start TEXT PRIMARY KEY,   -- Monday, ISO date
    data       TEXT NOT NULL       -- JSON: level, slots, sequence, days
);
"""


@db.schema_once
def _schema(c: sqlite3.Connection) -> None:
    c.executescript(_SCHEMA)


def _today() -> dt.date:
    return dt.date.today()


def _monday(d: dt.date) -> dt.date:
    return d - dt.timedelta(days=d.weekday())


def _load(week_start: str) -> dict | None:
    with db.session() as c:
        _schema(c)
        row = c.execute("SELECT data FROM week_plan WHERE week_start = ?", (week_start,)).fetchone()
    return json.loads(row[0]) if row else None


def _save(plan: dict) -> None:
    with db.session() as c:
        _schema(c)
        c.execute(
            "INSERT INTO week_plan(week_start, data) VALUES (?, ?) ON CONFLICT(week_start) DO UPDATE SET data = excluded.data",
            (plan["week_start"], json.dumps(plan)),
        )


def _week_number(week_start: str) -> int:
    """1-based count of weeks you've had a plan (this one included)."""
    with db.session() as c:
        _schema(c)
        n = c.execute("SELECT COUNT(*) FROM week_plan WHERE week_start <= ?", (week_start,)).fetchone()[0]
    return max(1, n)


def days_per_week(profile: dict | None = None) -> int:
    p = profile or coach.get_profile()
    return max(3, min(7, int(p.get("days_per_week") or 5)))


def current_unit_ids() -> list[str]:
    """This week's units, read-only (used to flag `active` units on the course page)."""
    plan = _load(_monday(_today()).isoformat())
    return [u for u in (plan or {}).get("slots", {}).values() if u]


# ------------------------------------------------------------------ the week

def _pick_slots(queue: list[dict], taken: set[str] | None = None) -> dict[str, str | None]:
    taken = set(taken or ())
    slots: dict[str, str | None] = {}
    for slot, tracks in SLOT_TRACKS.items():
        pick = next((u["id"] for u in queue if u["track"] in tracks and u["id"] not in taken
                     and (slot != "main" or u["kind"] in ("tactics", "safety"))), None)
        slots[slot] = pick
        if pick and slot in ("main", "calculation"):
            taken.add(pick)  # the calculation slot must differ from the main unit
    return slots


def week(save: bool = True, course: dict | None = None) -> tuple[dict, dict]:
    """(this week's plan, the course). Creates the plan on the first call of a week; swaps a slot's unit
    for the next one of the same track as soon as it's mastered."""
    ws = _monday(_today()).isoformat()
    plan = _load(ws)
    course = course or syllabus.build(active_ids=list((plan or {}).get("slots", {}).values()))
    queue = course["queue"]
    by_id = {u["id"]: u for lv in course["levels"] for u in lv["units"]}
    if plan is None:
        n = days_per_week()
        from . import competition
        event = competition.event_info(coach.get_profile())
        plan = {"week_start": ws, "level": course["current_level"], "sequence": EVENT_SEQUENCE if event else SEQUENCES[n],
                "days": {}, "slots": _pick_slots(queue), "event": bool(event)}
        changed = True
    else:
        changed = False
        for slot, uid in list(plan["slots"].items()):
            # Swap a slot's unit when it's mastered, removed from the course, or not ready yet.
            stale = bool(uid) and (uid not in by_id or by_id[uid].get("mastered") or by_id[uid].get("soon"))
            if stale or (not uid and _pick_slots(queue).get(slot)):
                others = {v for k, v in plan["slots"].items() if k != slot and v}
                nxt = _pick_slots(queue, taken=others if slot in ("main", "calculation") else None)[slot]
                plan["slots"][slot] = nxt
                plan.setdefault("advanced", []).append({"slot": slot, "from": uid, "to": nxt, "at": int(time.time())})
                changed = True
    if save and changed:
        _save(plan)
        syllabus.mark_started([u for u in plan["slots"].values() if u])
    return plan, course


def today_type(plan: dict, date: str | None = None) -> str:
    date = date or _today().isoformat()
    if date in plan["days"]:
        return plan["days"][date]["type"]
    done = {d["type"] for k, d in plan["days"].items() if d.get("done") and k < date}
    remaining = [t for t in plan["sequence"] if t not in done]
    return remaining[0] if remaining else "free"


def resequence() -> None:
    """Days per week changed: switch this week's sequence, keeping the days you've already done."""
    plan = _load(_monday(_today()).isoformat())
    if plan is None:
        return
    from . import competition
    event = competition.event_info(coach.get_profile())
    seq = EVENT_SEQUENCE if event else SEQUENCES[days_per_week()]
    plan["event"] = bool(event)
    if seq != plan["sequence"]:
        plan["sequence"] = seq
        _save(plan)


def replan(keep_main: bool = True) -> dict:
    """Re-pick this week's units from the current course (after the course changed), keeping the days you've
    done — and the theme of the week, unless it's mastered or gone."""
    ws = _monday(_today()).isoformat()
    plan = _load(ws)
    course = syllabus.build(active_ids=[])
    fresh = _pick_slots(course["queue"])
    if plan is None:
        return week()[0]
    by_id = {u["id"]: u for lv in course["levels"] for u in lv["units"]}
    old_main = plan["slots"].get("main")
    if keep_main and old_main in by_id and not by_id[old_main]["mastered"]:
        fresh = _pick_slots(course["queue"], taken={old_main})
        fresh["main"] = old_main
    plan["slots"] = fresh
    plan.setdefault("advanced", []).append({"replanned": True, "at": int(time.time())})
    _save(plan)
    syllabus.mark_started([u for u in fresh.values() if u])
    return plan


def mark_day_done(date: str) -> None:
    plan = _load(_monday(dt.date.fromisoformat(date)).isoformat())
    if plan and date in plan["days"] and not plan["days"][date].get("done"):
        plan["days"][date]["done"] = True
        _save(plan)


def summary(plan: dict | None = None, course: dict | None = None) -> dict:
    """The week strip for the Home page."""
    if plan is None or course is None:
        plan, course = week(save=False)
    by_id = {u["id"]: u for lv in course["levels"] for u in lv["units"]}
    today = _today().isoformat()
    t_type = today_type(plan)
    done_types = {d["type"] for d in plan["days"].values() if d.get("done")}
    strip = []
    for t in plan["sequence"]:
        status = "done" if t in done_types else "today" if t == t_type else "upcoming"
        strip.append({"type": t, "label": DAY_INFO[t][0].replace(" day", ""), "status": status})
    main = by_id.get(plan["slots"].get("main") or "")
    lv = course["levels"][course["current_level"]]
    from . import competition
    return {
        "event": competition.event_info(coach.get_profile()),
        "week_start": plan["week_start"], "week_no": _week_number(plan["week_start"]),
        "today": today, "type": t_type, "title": DAY_INFO[t_type][0], "blurb": DAY_INFO[t_type][1],
        "strip": strip,
        "level": {"index": lv["index"], "title": lv["title"], "color": lv["color"], "progress": lv["progress"],
                  "count": len(course["levels"])},
        "theme": {"id": main["id"], "title": main["title"], "desc": main["desc"]} if main else None,
        "units": {slot: ({"id": uid, "title": by_id[uid]["title"], "track": by_id[uid]["track"]} if uid in by_id else None)
                  for slot, uid in plan["slots"].items()},
    }


# ------------------------------------------------------------------ the day

def _puzzles(title: str, subtitle: str, theme: str | None, count: int, difficulty: str = "auto", **base) -> dict:
    return {**base, "kind": "puzzles", "title": title, "subtitle": subtitle, "minutes": max(2, round(count * 0.8)),
            "params": {"theme": theme, "count": count, "difficulty": difficulty}}


def _names(themes: list[str]) -> str:
    return ", ".join(THEME_NAMES.get(t, t) for t in themes)


def build_day(force_type: str | None = None, save: bool = True) -> dict:
    """Today's session in the weekly rhythm (same JSON shape the session runner already plays)."""
    from . import endgames as eg
    from .session import _step_for_module  # the per-unit step builders

    profile = coach.get_profile()
    budget = int(profile.get("minutes", 30))
    plan, course = week(save=save)
    reps = course["reps"]
    date = _today().isoformat()
    dtype = force_type or today_type(plan, date)
    from . import competition
    event = competition.event_info(profile)
    if event and event["days"] <= 1 and not force_type:
        dtype = "review"  # rest before the event: reviews and a light mix only
    full = {u["id"]: {**syllabus.MODULE_BY_ID[u["id"]], **u} for lv in course["levels"] for u in lv["units"]}
    slot = {k: full.get(v) if v else None for k, v in plan["slots"].items()}
    main_u = slot.get("main")

    with db.session() as c:
        due = reviews.due_count(c)
        rep_due = c.execute(
            "SELECT COUNT(*) FROM review_items WHERE kind = 'rep' AND due <= ?", (int(time.time()),)
        ).fetchone()[0]
        rep_moves = {r["color"]: r["n"] for r in c.execute(
            "SELECT color, COUNT(*) AS n FROM repertoire WHERE is_user = 1 GROUP BY color")}
    convs = [x for x in eg.conversions(limit=30) if not x["completions"]]
    extra = {"rep_moves": rep_moves, "conversion": convs[0] if convs else None}

    def unit_step(u: dict | None, block: str) -> dict | None:
        if not u:
            return None
        try:
            st = _step_for_module(u, reps, extra)
        except Exception:
            log.exception("could not build a step for %s", u["id"])
            return None
        if st:
            st["block"] = block
        return st

    main_min = max(8, round(budget * 0.5))
    main_n = max(6, min(SET_MAX * 2, round(main_min / 0.8)))
    steps: list[dict] = []

    # ---- warm-up: a refresher for an idea that came back in your games, or ideas you already know (interleaved)
    shaky = next((u for u in full.values() if u.get("shaky")), None)
    if shaky and dtype != "free":
        for st in teaching.step_session_steps(shaky, "refresher"):
            st["block"] = "warmup"
            st["subtitle"] = f"{shaky.get('shaky_detail') or 'It came back in your games'} · 6 positions"
            steps.append(st)
    elif budget >= 20 and dtype != "free":
        known = [t for u in full.values() if u["mastered"] and u["kind"] == "tactics" for t in u["themes"]]
        known = [t for t in dict.fromkeys(known) if not main_u or t not in (main_u.get("themes") or [])]
        n = max(4, min(8, round(budget * 0.1 / 0.8)))
        if known:
            pick = random.sample(known, min(4, len(known)))
            steps.append(_puzzles("Warm-up mix", f"Ideas you already know: {_names(pick)}", ",".join(pick), n, "easier",
                                  block="warmup"))
        else:
            steps.append(_puzzles("Warm-up", f"{n} easier puzzles to get going", None, n, "easier", block="warmup"))

    # ---- review: spaced repetition
    if due:
        share = 0.35 if dtype in ("review", "free") else 0.2
        n = min(due, max(4, round(budget * share / 0.6)))
        steps.append({"kind": "review", "title": f"Review {n} position{'s' if n != 1 else ''}",
                      "subtitle": "Spaced repetition: your game mistakes and missed puzzles",
                      "minutes": max(2, round(n * 0.6)), "params": {"count": n}, "block": "review"})

    # ---- main block
    main_steps: list[dict] = []
    base = {"module_id": main_u["id"], "module": main_u["title"]} if main_u else {}
    themes = (main_u or {}).get("themes") or []
    if dtype in ("learn", "practise", "apply") and main_u and teaching.applies(main_u) and main_u.get("steps"):
        # Phase 7b: the theme unit's own path (Learn → Guided → Drill → Mix → Test → Use it → Remember).
        status = {x["key"]: x["status"] for x in main_u["steps"]}
        prefer = {"learn": ["learn", "guided", "drill", "mix"], "practise": ["drill", "mix", "guided"],
                  "apply": ["test", "remember", "refresher"]}[dtype]
        if dtype == "apply" and main_u.get("shaky"):
            prefer = ["refresher"]
        # Two steps a day at most: Learn day = Learn + Guided, Practise day = Drill + Mix.
        keys = [k for k in prefer if status.get(k) == "todo" or k == "refresher" and main_u.get("shaky")][:2]
        if dtype != "apply" and not keys:
            keys = ["drill"]  # everything done: keep it sharp at your level
        for k in keys:
            if sum(x["minutes"] for x in main_steps) >= main_min:
                break
            main_steps += teaching.step_session_steps(main_u, k)
        if dtype == "apply":
            if not keys:  # test passed, retention not due yet: a harder check keeps it honest
                main_steps.append(_puzzles(f"Unit check: {main_u['title']}", "No hints, a bit harder — does it stick?",
                                           ",".join(themes), 8, "harder", **base))
            main_steps.append({"kind": "play", "title": "Use it: play Dron",
                               "subtitle": f"Look for chances to use {main_u['title'].lower()} — then fix your mistakes",
                               "minutes": 15, "params": {}})
            if budget >= 45:
                st = unit_step(slot.get("competition"), "main")
                if st and st["kind"] != "play":
                    main_steps.append(st)
    elif dtype == "learn" and main_u:
        n_easy = max(4, min(12, round(main_n * 0.4)))
        # You said you know it: a quick check instead of the full set.
        n_norm = syllabus.QUICK_CHECK_ATTEMPTS if main_u.get("claimed") else max(5, min(SET_MAX, main_n - n_easy))
        main_steps.append(_puzzles(f"Learn: {main_u['title']}", f"Meet the idea on easier positions · {_names(themes)}",
                                   themes[0], n_easy, "easier", **base))
        main_steps.append(_puzzles(f"Practise: {main_u['title']}", f"Now at your level · {n_norm} puzzles",
                                   ",".join(themes), n_norm, "auto", **base))
    elif dtype == "practise" and main_u:
        per = max(5, min(SET_MAX, round(main_n * 0.75 / max(1, min(2, len(themes))))))
        for t in themes[:2]:
            main_steps.append(_puzzles(f"{THEME_NAMES.get(t, t)} drill", f"Independent practice · {main_u['title']}", t, per, "auto", **base))
        others = [t for u in full.values() if u["kind"] == "tactics" and (u["mastered"] or u["progress"] > 0.3)
                  for t in u["themes"] if t not in themes]
        mix = list(dict.fromkeys(themes + random.sample(others, min(3, len(others)))))
        main_steps.append(_puzzles("Mixed set", "Which idea fits? This week's theme hides among others", ",".join(mix),
                                   max(5, round(main_n * 0.25)), "auto", **base))
    elif dtype == "calculation":
        cu = slot.get("calculation") or (main_u if main_u and main_u["track"] == "calculation" else None)
        if cu:
            st = unit_step(cu, "main")
            if st and st["kind"] == "puzzles":
                n = min(SET_MAX, main_n)
                st["params"].update(count=n, theme=",".join(cu["themes"]))
                st.update(minutes=round(n * 0.9), title=f"Calculation: {cu['title']}", subtitle=_names(cu["themes"]))
                main_steps.append(st)
            elif st:
                main_steps.append(st)
        else:
            main_steps.append(_puzzles("Calculation: 3-move combinations", "Calculate the whole line before your first move",
                                       "long", min(SET_MAX, main_n), "auto"))
    elif dtype in ("openings", "mixed"):
        ou = slot.get("openings")
        if ou and teaching.applies(ou) and ou.get("steps"):
            # Opening school: the unit's own path, two steps a day.
            status = {x["key"]: x["status"] for x in ou["steps"]}
            keys = [k for k in ("learn", "guided", "drill", "mix", "test", "use", "remember") if status.get(k) == "todo"][:2]
            for k in keys or ["drill"]:
                main_steps += teaching.step_session_steps(ou, k)
        else:
            st = unit_step(ou, "main")
            if st:
                main_steps.append(st)
        if rep_due:
            n = min(rep_due, 12)
            main_steps.append({"kind": "drill", "title": f"Opening drill · {n} move{'s' if n != 1 else ''}",
                               "subtitle": "Spaced repetition of your repertoire", "minutes": max(2, n // 2),
                               "params": {"count": n}})
    if dtype in ("endgame_strategy", "mixed"):
        week_no = _week_number(plan["week_start"])
        order = ["endgames", "strategy", "competition"] if week_no % 2 else ["strategy", "endgames", "competition"]
        picked = next((s for s in order if slot.get(s)), None)

        def path_or_step(u: dict | None) -> list[dict]:
            """A unit's own path (two open steps) when it has one, else its classic step."""
            if not u:
                return []
            if teaching.applies(u) and u.get("steps"):
                status = {x["key"]: x["status"] for x in u["steps"]}
                keys = [k for k in ("learn", "guided", "drill", "mix", "test", "use", "remember") if status.get(k) == "todo"][:2]
                out: list[dict] = []
                for k in keys or ["drill"]:
                    out += teaching.step_session_steps(u, k)
                return out
            st = unit_step(u, "main")
            return [st] if st else []

        main_steps += path_or_step(slot.get(picked)) if picked else []
        # Longer days get a second piece from another slot.
        if budget >= 60 or dtype == "endgame_strategy":
            second = next((s for s in order if slot.get(s) and s != picked), None)
            if second and budget >= 45:
                main_steps += path_or_step(slot.get(second))[:1]
    if dtype == "apply" and not main_steps:
        if main_u:
            main_steps.append(_puzzles(f"Unit check: {main_u['title']}", "No hints, a bit harder — does it stick?",
                                       ",".join(themes), 8, "harder", **base))
        main_steps.append({"kind": "play", "title": "Play Dron", "subtitle": "Use this week's idea — then fix your mistakes",
                           "minutes": 15, "params": {}})
        if budget >= 45:
            st = unit_step(slot.get("competition"), "main")
            if st and st["kind"] != "play":
                main_steps.append(st)
    if dtype in ("review", "free"):
        n = max(6, min(SET_MAX, round(budget * (0.3 if dtype == "review" else 0.2) / 0.8)))
        main_steps.append(_puzzles("Smart puzzle mix", f"{n} puzzles chosen for you", None, n, "auto"))
        if rep_due:
            n2 = min(rep_due, 10)
            main_steps.append({"kind": "drill", "title": f"Opening drill · {n2} move{'s' if n2 != 1 else ''}",
                               "subtitle": "Keep your repertoire fresh", "minutes": max(2, n2 // 2), "params": {"count": n2}})
    if not main_steps and main_u:  # e.g. learn/practise day without a tactics unit left
        st = unit_step(main_u, "main")
        if st:
            main_steps.append(st)
    for st in main_steps:
        st["block"] = "main"
    steps.extend(main_steps)

    # ---- calculation / play (20 %)
    if dtype in ("learn", "practise", "openings", "endgame_strategy", "mixed") and budget >= 25:
        cu = slot.get("calculation")
        n = max(4, min(12, round(budget * 0.2 / 0.9)))
        if cu and cu.get("themes") and dtype != "calculation":
            steps.append(_puzzles(f"Calculation: {cu['title']}", _names(cu["themes"]), ",".join(cu["themes"]), n, "auto",
                                  module_id=cu["id"], module=cu["title"], block="calc"))
        else:
            steps.append(_puzzles("Calculation drill", "3-move combinations — see the end first", "long", n, "auto",
                                  block="calc"))

    # Spare time on a long day: a bonus mixed set (optional, never part of the day's goal).
    spare = budget - sum(s["minutes"] for s in steps)
    if spare >= 12 and dtype not in ("review", "free"):
        n = min(SET_MAX, round(spare / 0.8))
        steps.append(_puzzles("Bonus: smart mix", f"{n} puzzles chosen for you — optional", None, n, "auto", block="extra"))

    # Fit the budget: the main block always stays; drop the bonus, then calculation, then the warm-up.
    for drop in ("extra", "calc", "warmup"):
        while sum(s["minutes"] for s in steps) > budget + 5 and any(s.get("block") == drop for s in steps):
            steps.remove(next(s for s in reversed(steps) if s.get("block") == drop))

    for i, s in enumerate(steps):
        s["id"] = f"s{i + 1}"
        s["done"] = False
        s.setdefault("block", "main")
    title, blurb = DAY_INFO[dtype]
    session = {
        "date": date, "created": int(time.time()), "budget": budget, "steps": steps,
        "day_type": dtype, "day_title": title, "day_blurb": blurb,
        "active_modules": [u["title"] for u in (slot.get("main"), slot.get("openings")) if u],
        "week_start": plan["week_start"],
    }
    if save and dtype != "free" and date not in plan["days"]:
        plan["days"][date] = {"type": dtype, "done": False}
        _save(plan)
    return session
