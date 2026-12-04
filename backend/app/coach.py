"""Your coach profile (goals, time, focus) and data-driven coaching insights."""

from __future__ import annotations

import json
import sqlite3
import statistics

from . import db

FOCUS_AREAS = ("tactics", "openings", "middlegame", "endgames", "play")
DEFAULT_PROFILE = {
    "onboarded": False,
    "level": "intermediate",  # beginner | intermediate | advanced
    "target_rating": None,
    "minutes": 30,  # per day
    "focus": ["tactics", "endgames"],
    "time_control": "rapid",
    # Course (Phase 7): weekly rhythm and competition goals.
    "days_per_week": 5,         # 3..7 training days
    "format": None,             # otb_classical | otb_rapid | online_rapid | online_blitz
    "goal_date": None,          # ISO date for target_rating, or None
    "event_name": None,         # your next tournament (turns on event mode later)
    "event_date": None,
}
CLEARABLE = ("target_rating", "format", "goal_date", "event_name", "event_date")


def get_profile() -> dict:
    raw = db.get_setting("coach_profile")
    p = dict(DEFAULT_PROFILE)
    if raw:
        try:
            p.update(json.loads(raw))
        except json.JSONDecodeError:
            pass
    # The full onboarding (accounts, import, self-assessment) is version 2; older profiles redo it.
    if p.get("version", 1) < 2:
        p["onboarded"] = False
    return p


def save_profile(update: dict) -> dict:
    p = get_profile()
    for k in list(DEFAULT_PROFILE) + ["version"]:
        if k in update and update[k] is not None:
            p[k] = update[k]
        if k in CLEARABLE and update.get(k) == "":
            p[k] = None  # "" clears an optional field
    p["days_per_week"] = max(3, min(7, int(p.get("days_per_week") or 5)))
    p["focus"] = [f for f in p["focus"] if f in FOCUS_AREAS] or ["tactics"]
    p["minutes"] = max(10, min(180, int(p["minutes"])))
    p["onboarded"] = True
    db.set_setting("coach_profile", json.dumps(p))
    return p


def puzzle_goal(p: dict) -> int:
    """Daily puzzle target from your time budget (~40% of it, about 1 puzzle per minute)."""
    base = p["minutes"] * 0.4
    if "tactics" in p["focus"]:
        base *= 1.5
    return int(max(5, min(60, round(base / 5) * 5)))


# ------------------------------------------------------------------ insights

def insights(c: sqlite3.Connection) -> list[dict]:
    """Short, specific observations about your chess, each with a next step."""
    out: list[dict] = []

    # 1) Which phase costs you most (from analyzed games).
    phase_acc: dict[str, list[float]] = {"opening": [], "middlegame": [], "endgame": []}
    for gid, ts in c.execute(
        """SELECT a.game_id, a.created_at FROM game_analysis a JOIN games g ON g.id = a.game_id
           ORDER BY g.played_at DESC LIMIT 40"""
    ).fetchall():
        rep = db.report(c, gid, ts)
        if rep is None:
            continue
        for ph, v in rep.get("phases", {}).items():
            if v.get("moves", 0) >= 3:
                phase_acc[ph].append(v["accuracy"])
    avg = {ph: statistics.fmean(v) for ph, v in phase_acc.items() if len(v) >= 3}
    if len(avg) >= 2:
        worst = min(avg, key=avg.get)
        best = max(avg, key=avg.get)
        if avg[best] - avg[worst] >= 5:
            action = {"endgame": {"type": "endgames"}, "opening": {"type": "openings"},
                      "middlegame": {"type": "puzzles"}}[worst]
            out.append({
                "icon": "phase", "tone": "warn",
                "title": f"Your {worst} is the weak link",
                "text": f"Average accuracy {avg[worst]:.0f}% in the {worst} vs {avg[best]:.0f}% in the {best} "
                        f"over your last {len(phase_acc[worst])} games.",
                "action": action, "cta": {"endgame": "Train endgames", "opening": "Study openings",
                                          "middlegame": "Tactics training"}[worst],
            })

    # 2) Converting winning endgames.
    try:
        from .endgames import stats as eg_stats

        st = eg_stats()
        if st["winning_endgames"] >= 3:
            rate = st["converted"] / st["winning_endgames"]
            if rate < 0.8:
                out.append({
                    "icon": "endgame", "tone": "warn",
                    "title": "Winning endgames are slipping",
                    "text": f"You converted {st['converted']} of {st['winning_endgames']} clearly winning endgames "
                            f"({rate:.0%}). Replay the ones you missed against perfect defense.",
                    "action": {"type": "endgames"}, "cta": "Practice conversions",
                })
    except Exception:
        pass

    # 3) Openings that score badly / well.
    groups: dict[tuple[str, str], list[float]] = {}
    for r in c.execute("SELECT user_color, opening, user_result FROM games WHERE opening IS NOT NULL"):
        fam = r["opening"].split(":")[0].strip()
        s = {"win": 1.0, "draw": 0.5, "loss": 0.0}.get(r["user_result"])
        if s is not None:
            groups.setdefault((r["user_color"], fam), []).append(s)
    scored = [(k, statistics.fmean(v), len(v)) for k, v in groups.items() if len(v) >= 3]
    if scored:
        (col, name), sc, n = min(scored, key=lambda x: x[1])
        if sc < 0.45:
            out.append({
                "icon": "opening", "tone": "warn",
                "title": f"Trouble in the {name}",
                "text": f"As {col} you score {sc:.0%} in {n} games. Learn the main ideas and add a line to your repertoire.",
                "action": {"type": "openings"}, "cta": "Open the explorer",
            })
        (col, name), sc, n = max(scored, key=lambda x: x[1])
        if sc >= 0.65:
            out.append({
                "icon": "star", "tone": "good",
                "title": f"Your {name} is a weapon",
                "text": f"{sc:.0%} score as {col} over {n} games — keep playing it and deepen the repertoire.",
                "action": {"type": "repertoire"}, "cta": "My repertoire",
            })

    # 4) Puzzle rating trend over the last 7 days.
    rows = c.execute(
        """SELECT rating_before, rating_after FROM puzzle_attempts
           WHERE rating_after != rating_before AND created_at >= strftime('%s','now') - 7 * 86400 ORDER BY id"""
    ).fetchall()
    if len(rows) >= 10:
        delta = rows[-1]["rating_after"] - rows[0]["rating_before"]
        if abs(delta) >= 25:
            out.append({
                "icon": "trend", "tone": "good" if delta > 0 else "warn",
                "title": f"Puzzle rating {'+' if delta > 0 else ''}{delta:.0f} this week",
                "text": "Your tactical vision is improving — keep the streak going." if delta > 0
                else "A dip is normal when the difficulty rises. Slow down and calculate to the end.",
                "action": {"type": "puzzles"}, "cta": "Puzzles",
            })

    return out[:4]
