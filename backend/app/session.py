"""Today's guided session: one ordered list of steps, built by the weekly planner (planner.py).

Built once per day (stable), so progress survives reloads. Each step is something the UI can run
directly: a puzzle set, reviews, an endgame lesson, an opening drill, a game vs the coach...
"""

from __future__ import annotations

import datetime as dt
import logging
import json
import time

from . import db, syllabus
from .endgame_lessons import LESSON_BY_ID
from .themes import THEME_NAMES

log = logging.getLogger("chess_trainer.session")


def _key() -> str:
    return f"session:{dt.date.today().isoformat()}"


def _load() -> dict | None:
    raw = db.get_setting(_key())
    return json.loads(raw) if raw else None


def _save(s: dict) -> None:
    db.set_setting(_key(), json.dumps(s))


def _step_for_module(m: dict, reps: int, extra: dict) -> dict | None:
    base = {"module_id": m["id"], "module": m["title"]}
    kind = m["kind"]
    if kind == "tactics":
        # Train the weakest theme in the module first.
        themes = m["themes"]
        open_checks = [t for t, chk in zip(themes, m["checks"]) if not chk["done"]] or themes
        theme = open_checks[0]
        if m.get("claimed"):
            reps = syllabus.QUICK_CHECK_ATTEMPTS  # you said you know it: a quick check, not a full module
        return {**base, "kind": "puzzles", "title": f"{THEME_NAMES.get(theme, theme)} puzzles",
                "subtitle": f"{reps} puzzles · {m['title']}", "minutes": round(reps * 0.8),
                "params": {"theme": theme, "count": reps, "difficulty": "auto"}}
    if kind == "endgame":
        lessons = m["lessons"]
        nxt = next((lid for lid, chk in zip(lessons, m["checks"]) if not chk["done"]), lessons[0])
        return {**base, "kind": "endgame", "title": LESSON_BY_ID[nxt]["title"],
                "subtitle": f"Endgame lesson · {m['title']}", "minutes": 8, "params": {"lesson_id": nxt}}
    if kind == "convert":
        conv = extra.get("conversion")
        if not conv:
            return None
        return {**base, "kind": "endgame", "title": f"Convert your endgame vs {conv['opponent']}",
                "subtitle": "From your own game · against perfect defense", "minutes": 8,
                "params": {"conversion_id": conv["id"]}}
    if kind == "opening":
        need = {col: n - extra["rep_moves"].get(col, 0) for col, n in m["min_moves"].items()}
        lacking = [col for col, n in need.items() if n > 0]
        if lacking:
            col = lacking[0]
            return {**base, "kind": "build", "title": f"Add a line to your {col} repertoire",
                    "subtitle": "Pick moves in the explorer — I'll drill them for you", "minutes": 10,
                    "params": {"color": col}}
        return {**base, "kind": "drill", "title": "Opening drill", "subtitle": m["title"], "minutes": 5,
                "params": {"count": 10}}
    if kind == "games":
        return {**base, "kind": "review", "title": "Fix mistakes from your games",
                "subtitle": m["title"], "minutes": 8, "params": {"count": 10, "only": "mistake"}}
    if kind == "play":
        return {**base, "kind": "play", "title": "Play Dron", "subtitle": "Then fix your mistakes",
                "minutes": 15, "params": {}}
    if kind == "lesson":
        from .lessons import LESSON_BY_ID as LB
        ids = m["lesson_ids"]
        nxt = next((lid for lid, chk in zip(ids, m["checks"]) if not chk["done"]), ids[0])
        return {**base, "kind": "lesson", "title": LB[nxt]["title"], "subtitle": f"Lesson · {m['title']}",
                "minutes": 8, "params": {"lesson_id": nxt}}
    return None


def build(force: bool = False) -> dict:
    """Today's session. Built once per day by the weekly planner; `force` builds a fresh one — after
    today's day is complete that's the next day of the week (an extra session)."""
    existing = _load()
    if existing and not force:
        return existing
    from . import planner

    force_type = None
    if force:
        plan, _ = planner.week(save=False)
        today = dt.date.today().isoformat()
        if plan["days"].get(today, {}).get("done"):
            done = {d["type"] for d in plan["days"].values() if d.get("done")}
            force_type = next((t for t in plan["sequence"] if t not in done), "free")
    session = planner.build_day(force_type=force_type)
    _save(session)
    return session


def practice(module_id: str) -> dict:
    """A one-step, unsaved session for practising a single unit on demand."""
    plan = syllabus.build()
    m = next((x for lv in plan["levels"] for x in lv["units"] if x["id"] == module_id), None)
    if m is None:
        raise KeyError(module_id)
    from . import endgames as eg

    with db.session() as c:
        rep_moves = {r["color"]: r["n"] for r in c.execute(
            "SELECT color, COUNT(*) AS n FROM repertoire WHERE is_user = 1 GROUP BY color")}
    full = {**syllabus.MODULE_BY_ID[module_id], **m}
    convs = [x for x in eg.conversions(limit=30) if not x["completions"]]
    step = _step_for_module(full, plan["reps"], {"rep_moves": rep_moves, "conversion": convs[0] if convs else None})
    if step is None:
        raise KeyError(module_id)
    step.update(id="p1", done=False)
    return {"date": dt.date.today().isoformat(), "budget": step["minutes"], "steps": [step],
            "active_modules": [m["title"]], "ephemeral": True}


def mark(step_id: str, done: bool = True, result: dict | None = None) -> dict:
    s = build()
    for st in s["steps"]:
        if st["id"] == step_id:
            st["done"] = done
            if result:
                st["result"] = result
    _save(s)
    # The day counts as done for the weekly rhythm once its main block is finished.
    main = [st for st in s["steps"] if st.get("block", "main") == "main"]
    if s.get("day_type") and main and all(st["done"] for st in main):
        from . import planner
        planner.mark_day_done(s["date"])
    return s
