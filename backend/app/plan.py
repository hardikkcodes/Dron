"""Today's training plan + progress stats for the home dashboard."""

from __future__ import annotations

import datetime as dt
import sqlite3
import time

from . import coach, db, endgames, reviews
from .puzzles import SMART_THEMES, get_skill, recent_game_themes
from .themes import THEME_NAMES

DEFAULT_GOAL = 20
FOCUS_COUNT = 10

TODAY = "date(created_at, 'unixepoch', 'localtime') = date('now', 'localtime')"


def _streak(c: sqlite3.Connection) -> int:
    days = {r[0] for r in c.execute(
        """SELECT date(created_at, 'unixepoch', 'localtime') FROM puzzle_attempts
           UNION SELECT date(created_at, 'unixepoch', 'localtime') FROM review_log"""
    )}
    day = dt.date.today()
    if day.isoformat() not in days:
        day -= dt.timedelta(days=1)  # streak still alive if you trained yesterday
    n = 0
    last_freeze: dt.date | None = None
    while True:
        if day.isoformat() in days:
            n += 1
        elif (last_freeze is None or (last_freeze - day).days >= 7) and (day - dt.timedelta(days=1)).isoformat() in days:
            last_freeze = day  # streak freeze: one missed day per week is forgiven
        else:
            break
        day -= dt.timedelta(days=1)
    return n


def _rating_history(c: sqlite3.Connection, days: int = 30) -> list[dict]:
    rows = c.execute(
        """SELECT date(created_at, 'unixepoch', 'localtime') AS day, rating_after
           FROM puzzle_attempts
           WHERE rating_after != rating_before AND created_at >= strftime('%s','now') - ? * 86400
           ORDER BY id""",
        (days,),
    ).fetchall()
    last: dict[str, float] = {}
    for r in rows:
        last[r["day"]] = r["rating_after"]
    return [{"day": d, "rating": round(v)} for d, v in last.items()]


def build() -> dict:
    now = int(time.time())
    with db.session() as c:
        profile = coach.get_profile()
        explicit_goal = db_get(c, "daily_goal")
        goal = int(explicit_goal) if explicit_goal else coach.puzzle_goal(profile)
        insights = coach.insights(c)
        today = c.execute(f"SELECT COUNT(*) AS n, COALESCE(SUM(solved),0) AS s FROM puzzle_attempts WHERE {TODAY}").fetchone()
        reviews_today = c.execute(f"SELECT COUNT(*) FROM review_log WHERE {TODAY}").fetchone()[0]
        due = c.execute(
            "SELECT kind, COUNT(*) AS n FROM review_items WHERE due <= ? GROUP BY kind", (now,)
        ).fetchall()
        due_by_kind = {r["kind"]: r["n"] for r in due}
        due_by_kind.update(reviews.due_breakdown(c, now))  # respects the daily new-card limit
        due_total = due_by_kind.get("mistake", 0) + due_by_kind.get("puzzle", 0)
        rep_due = due_by_kind.get("rep", 0)
        rep_today = c.execute(
            f"""SELECT COUNT(*) FROM review_log l JOIN review_items i ON i.id = l.item_id
                WHERE i.kind = 'rep' AND date(l.created_at, 'unixepoch', 'localtime') = date('now', 'localtime')"""
        ).fetchone()[0]
        rep_total = c.execute("SELECT COUNT(*) FROM repertoire WHERE is_user = 1").fetchone()[0]
        played_today = c.execute(
            f"SELECT COUNT(*) FROM play_games WHERE status = 'finished' AND reason != 'abandoned' AND {TODAY}"
        ).fetchone()[0]
        from .play import suggested_bot_rating
        bot = suggested_bot_rating(c)

        overall = get_skill(c, "overall")
        skills = [dict(r) for r in c.execute("SELECT * FROM skills WHERE skill != 'overall' AND attempts >= 3")]
        skills = [s for s in skills if s["skill"] in THEME_NAMES]
        weakest = sorted(skills, key=lambda s: s["rating"])[:3]
        strongest = sorted(skills, key=lambda s: -s["rating"])[:3]
        from_games = recent_game_themes(c)

        # Today's focus theme: the biggest gap, else the most common mistake in your games.
        focus = None
        focusable = [s for s in skills if s["skill"] in SMART_THEMES]
        weakest_focus = min(focusable, key=lambda s: s["rating"]) if focusable else None
        if weakest_focus and weakest_focus["rating"] < overall.rating - 50:
            w = weakest_focus
            focus = {"key": w["skill"], "name": THEME_NAMES[w["skill"]], "rating": round(w["rating"]),
                     "reason": f"your weakest theme ({round(w['rating'])} vs {round(overall.rating)} overall)"}
        elif from_games:
            k = max(from_games, key=from_games.get)
            focus = {"key": k, "name": THEME_NAMES.get(k, k), "rating": None,
                     "reason": f"it shows up in {from_games[k]} of your recent game mistakes"}
        focus_done = 0
        if focus:
            focus_done = c.execute(
                f"SELECT COUNT(*) FROM puzzle_attempts WHERE {TODAY} AND theme_focus = ?", (focus["key"],)
            ).fetchone()[0]

        games_total = c.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        analyzing = c.execute("SELECT COUNT(*) FROM games WHERE status IN ('queued','analyzing')").fetchone()[0]
        unreviewed = [dict(r) for r in c.execute(
            """SELECT id, white, black, user_color, user_result, accuracy, played_at, opening
               FROM games WHERE status = 'done' AND reviewed_at IS NULL ORDER BY played_at DESC LIMIT 3"""
        )]
        streak = _streak(c)
        history = _rating_history(c)

    # Endgame course status.
    eg = endgames.overview()
    eg_due = [x for x in eg["due"] if not x.startswith("conv:")]
    eg_today = _count_today_endgames()

    focus_areas = set(profile["focus"])
    # Each task: priority (lower = earlier), minutes (estimate), area (for focus weighting).
    tasks: list[dict] = []

    def add(task: dict, priority: float, minutes: int, area: str | None = None) -> None:
        if area and area in focus_areas:
            priority -= 2  # your chosen focus areas come first
        task["minutes"] = minutes
        task["_p"] = priority
        task["_area"] = area
        tasks.append(task)

    if games_total == 0:
        add({"key": "import", "title": "Import your games",
             "detail": "So I can find your mistakes and build training from them.",
             "done": False, "action": {"type": "import"}}, -10, 2)
    if due_total or reviews_today:
        parts = []
        if due_by_kind.get("mistake"):
            parts.append(f"{due_by_kind['mistake']} from your games")
        if due_by_kind.get("puzzle"):
            parts.append(f"{due_by_kind['puzzle']} puzzles you missed")
        add({"key": "review", "title": f"Review {due_total} position{'s' if due_total != 1 else ''}" if due_total else "Reviews done",
             "detail": ", ".join(parts) if parts else f"{reviews_today} reviewed today",
             "done": due_total == 0, "action": {"type": "review"}}, 0, max(2, min(10, round(due_total * 0.6))), "tactics")
    if rep_due or rep_today:
        add({"key": "drill", "title": f"Drill {rep_due} opening move{'s' if rep_due != 1 else ''}" if rep_due else "Opening drill done",
             "detail": "Recall your repertoire before you forget it", "done": rep_due == 0,
             "action": {"type": "drill"}}, 1, max(2, min(10, rep_due // 2)), "openings")
    elif rep_total == 0:
        add({"key": "repertoire", "title": "Build your opening repertoire",
             "detail": "Pick your lines as White and Black — I'll drill them with spaced repetition.",
             "done": False, "action": {"type": "openings"}}, 5, 10, "openings")
    if eg_due:
        add({"key": "eg_review", "title": f"Endgame refresh: {len(eg_due)} technique{'s' if len(eg_due) != 1 else ''}",
             "detail": "Replay endgames you've learned so the technique sticks", "done": False,
             "action": {"type": "endgames"}}, 2, 4 * len(eg_due), "endgames")
    elif eg["next"]:
        n = eg["next"]
        add({"key": "eg_next", "title": f"Endgame lesson: {n['title']}" if not eg_today else f"Endgame practice done ({eg_today})",
             "detail": f"{eg['completed']}/{eg['total']} lessons completed · play it against perfect defense",
             "done": eg_today > 0, "action": {"type": "endgame", "lesson": n["id"]}}, 4, 6, "endgames")
    add({"key": "puzzles", "title": f"Daily puzzles: {today['n']}/{goal}",
         "detail": "Smart mix chosen for you", "done": today["n"] >= goal,
         "action": {"type": "puzzles"}, "progress": min(1.0, today["n"] / goal) if goal else 1.0},
        3, max(3, round(goal * 0.6)), "tactics")
    if focus:
        add({"key": "focus", "title": f"Focus: {focus['name']} ({min(focus_done, FOCUS_COUNT)}/{FOCUS_COUNT})",
             "detail": f"Because it's {focus['reason']}.", "done": focus_done >= FOCUS_COUNT,
             "action": {"type": "theme", "theme": focus["key"]},
             "progress": min(1.0, focus_done / FOCUS_COUNT)}, 4, FOCUS_COUNT, "tactics")
    if profile["minutes"] >= 25 or "play" in focus_areas:
        add({"key": "play", "title": f"Play a training game vs Bot {bot}" if not played_today else f"Played {played_today} training game{'s' if played_today != 1 else ''}",
             "detail": "Strength adapts to you; afterwards you fix your own mistakes", "done": played_today > 0,
             "action": {"type": "play"}}, 6, 15, "play")
    for g in unreviewed[:2]:
        opp = g["black"] if g["user_color"] == "white" else g["white"]
        res = {"win": "Won", "loss": "Lost", "draw": "Drew"}.get(g["user_result"], "Played")
        add({"key": f"game:{g['id']}", "title": f"Go through your game vs {opp}",
             "detail": f"{res} · {g['accuracy']}% accuracy · {g['opening'] or ''}".rstrip(" ·"),
             "done": False, "action": {"type": "game", "game_id": g["id"]}}, 7, 5, "middlegame")

    # Fit the plan to your time budget:
    #  1) the best task from each of your focus areas is always in,
    #  2) then fill the remaining time in priority order.
    tasks.sort(key=lambda t: t["_p"])
    budget = profile["minutes"]
    chosen: list[dict] = []
    seen_areas: set[str] = set()
    for t in tasks:
        if t["done"] or t["key"] == "import":
            chosen.append(t)
        elif t.get("_area") in focus_areas and t["_area"] not in seen_areas:
            chosen.append(t)
            seen_areas.add(t["_area"])
    used = sum(t["minutes"] for t in chosen if not t["done"])
    for t in tasks:
        if t in chosen:
            continue
        if used + t["minutes"] <= budget + 3:
            chosen.append(t)
            used += t["minutes"]
    extra = [t for t in tasks if t not in chosen]
    planned = [t for t in tasks if t in chosen]  # keep priority order
    for t in planned + extra:
        t.pop("_p", None)
        t.pop("_area", None)
    tasks = planned

    def skill_json(s: dict) -> dict:
        return {"key": s["skill"], "name": THEME_NAMES[s["skill"]], "rating": round(s["rating"]), "attempts": s["attempts"]}

    return {
        "tasks": tasks,
        "extra": extra,
        "minutes": {"budget": profile["minutes"], "planned": used},
        "profile": profile,
        "insights": insights,
        "endgames": {"completed": eg["completed"], "total": eg["total"]},
        "today": {"puzzles": today["n"], "solved": today["s"], "goal": goal, "reviews": reviews_today},
        "streak": streak,
        "rating": {"current": round(overall.rating), "provisional": overall.rd > 150, "history": history},
        "reviews_due": due_total,
        "weakest": [skill_json(s) for s in weakest],
        "strongest": [skill_json(s) for s in strongest],
        "from_games": [{"key": k, "name": THEME_NAMES.get(k, k), "count": n}
                       for k, n in sorted(from_games.items(), key=lambda kv: -kv[1])[:5]],
        "games": {"total": games_total, "analyzing": analyzing},
    }


def _count_today_endgames() -> int:
    with db.session() as c:
        return c.execute(
            f"""SELECT COUNT(*) FROM review_log l JOIN review_items i ON i.id = l.item_id
                WHERE i.kind = 'endgame' AND date(l.created_at, 'unixepoch', 'localtime') = date('now', 'localtime')"""
        ).fetchone()[0]


def db_get(c: sqlite3.Connection, key: str) -> str | None:
    row = c.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None
