"""Puzzle selection and per-theme skill ratings."""

from __future__ import annotations

import random
import sqlite3
import time

from . import db, glicko, reviews
from .themes import THEME_GROUP, THEME_NAMES

# Offset from your rating for each difficulty. "normal" is a bit below your rating,
# which gives roughly a 60-65% solve rate: challenging but not frustrating.
DIFFICULTY_OFFSET = {"easier": -300, "normal": -100, "harder": 150}


def get_skill(c: sqlite3.Connection, skill: str) -> glicko.Rating:
    row = c.execute("SELECT rating, rd, volatility FROM skills WHERE skill = ?", (skill,)).fetchone()
    if row is None:
        # A new theme starts from your overall rating, but uncertain.
        if skill != "overall":
            base = get_skill(c, "overall")
            return glicko.Rating(rating=base.rating, rd=max(base.rd, 250.0))
        return glicko.Rating()
    return glicko.Rating(row["rating"], row["rd"], row["volatility"])


def _save_skill(c: sqlite3.Connection, skill: str, r: glicko.Rating, solved: bool) -> None:
    c.execute(
        """INSERT INTO skills(skill, rating, rd, volatility, attempts, solved, updated_at)
           VALUES (?, ?, ?, ?, 1, ?, strftime('%s','now'))
           ON CONFLICT(skill) DO UPDATE SET rating = excluded.rating, rd = excluded.rd,
             volatility = excluded.volatility, attempts = attempts + 1,
             solved = solved + excluded.solved, updated_at = excluded.updated_at""",
        (skill, r.rating, r.rd, r.vol, int(solved)),
    )


def puzzle_count(c: sqlite3.Connection) -> int:
    row = c.execute("SELECT COUNT(*) AS n FROM (SELECT 1 FROM puzzles LIMIT 1)").fetchone()
    return row["n"]


# Themes the smart chooser may pick, with a base weight (rare motifs less often).
SMART_THEMES: dict[str, float] = {
    **{t: 1.0 for t in (
        "fork", "pin", "skewer", "discoveredAttack", "hangingPiece", "trappedPiece", "deflection",
        "attraction", "clearance", "interference", "intermezzo", "capturingDefender", "sacrifice",
        "quietMove", "defensiveMove", "exposedKing", "kingsideAttack", "advancedPawn", "promotion",
        "mateIn1", "mateIn2", "mateIn3", "backRankMate",
        "pawnEndgame", "rookEndgame", "bishopEndgame", "knightEndgame", "queenEndgame",
    )},
    **{t: 0.4 for t in (
        "doubleCheck", "xRayAttack", "zugzwang", "queensideAttack", "attackingF2F7", "underPromotion",
        "enPassant", "mateIn4", "smotheredMate", "anastasiaMate", "arabianMate", "bodenMate",
        "doubleBishopMate", "dovetailMate", "hookMate", "queenRookEndgame",
    )},
}
MIXED_SHARE = 0.2  # share of smart picks that are fully random, to keep the overall rating calibrated


def adaptive_offset(c: sqlite3.Connection) -> tuple[int, float | None]:
    """Shift difficulty so recent success stays around 70%."""
    rows = c.execute(
        "SELECT solved FROM puzzle_attempts WHERE rating_after != rating_before ORDER BY id DESC LIMIT 20"
    ).fetchall()
    if len(rows) < 8:
        return DIFFICULTY_OFFSET["normal"], None
    rate = sum(r["solved"] for r in rows) / len(rows)
    offset = DIFFICULTY_OFFSET["normal"] + (rate - 0.7) * 500
    return int(max(-350, min(200, offset))), rate


def recent_game_themes(c: sqlite3.Connection, days: int = 60) -> dict[str, int]:
    """Puzzle themes linked to mistakes in your recent games."""
    from .analysis import TAG_THEME

    counts: dict[str, int] = {}
    for r in c.execute(
        """SELECT m.tags FROM mistake_puzzles m JOIN games g ON g.id = m.game_id
           WHERE g.played_at >= strftime('%s','now') - ? * 86400""",
        (days,),
    ):
        for tag in (r["tags"] or "").split():
            theme = TAG_THEME.get(tag)
            if theme in SMART_THEMES:
                counts[theme] = counts.get(theme, 0) + 1
    return counts


def choose_theme(c: sqlite3.Connection) -> tuple[str | None, str]:
    """Pick the next training theme. Returns (theme or None for mixed, reason)."""
    if random.random() < MIXED_SHARE:
        return None, "Mixed puzzle — keeps your overall rating honest"

    overall = get_skill(c, "overall").rating
    skills = {r["skill"]: r for r in c.execute("SELECT * FROM skills")}
    from_games = recent_game_themes(c)
    recent_focus = [r["theme_focus"] for r in c.execute(
        "SELECT theme_focus FROM puzzle_attempts ORDER BY id DESC LIMIT 6"
    )]

    options: list[tuple[str, float, str]] = []
    for theme, base in SMART_THEMES.items():
        s = skills.get(theme)
        attempts = s["attempts"] if s else 0
        parts: dict[str, float] = {}
        if s and attempts >= 3:
            gap = overall - s["rating"]
            parts["weak"] = max(0.0, min(2.0, gap / 150))
            parts["explore"] = 0.2 * s["rd"] / 350
        else:
            parts["explore"] = 0.6
        if theme in from_games:
            parts["games"] = min(2.0, 0.7 * from_games[theme])
        weight = base * (0.3 + sum(parts.values()))
        if recent_focus.count(theme) >= 3:
            weight *= 0.3  # variety: don't hammer one theme
        top = max(parts, key=parts.get)
        name = THEME_NAMES[theme]
        if top == "games" and parts["games"] >= 0.5:
            n = from_games[theme]
            reason = f"{name} — linked to {n} mistake{'s' if n != 1 else ''} in your recent games"
        elif top == "weak" and parts["weak"] > 0.2:
            reason = f"{name} — one of your weaker themes ({round(s['rating'])} vs {round(overall)} overall)"
        elif attempts < 3:
            reason = f"{name} — exploring a theme you haven't tried much yet"
        else:
            reason = f"{name} — keeping it sharp"
        options.append((theme, weight, reason))

    total = sum(w for _, w, _ in options)
    pick = random.uniform(0, total)
    for theme, w, reason in options:
        pick -= w
        if pick <= 0:
            return theme, reason
    return options[-1][0], options[-1][2]


def next_puzzle(theme: str | None = None, difficulty: str = "auto", smart: bool = True) -> dict | None:
    with db.session() as c:
        if puzzle_count(c) == 0:
            return None
        reason = None
        mixed = None
        if theme and "," in theme:
            # Interleaved set ("fork,pin,skewer"): each puzzle draws one of the themes at random.
            mixed = [t for t in theme.split(",") if t]
            theme = random.choice(mixed) if mixed else None
        if mixed:
            reason = f"Mixed set: {', '.join(THEME_NAMES.get(t, t) for t in mixed)}"
        elif theme is None and smart:
            theme, reason = choose_theme(c)
        elif theme:
            reason = f"{THEME_NAMES.get(theme, theme)} — your chosen focus"
        else:
            reason = "Mixed puzzle"

        skill = get_skill(c, theme or "overall")
        if difficulty == "auto":
            offset, rate = adaptive_offset(c)
        else:
            offset, rate = DIFFICULTY_OFFSET.get(difficulty, -100), None
        target = skill.rating + offset

        found = _pick(c, theme, target, skill)
        if found is None and theme is not None:
            # Theme exhausted (or not imported yet): fall back to mixed.
            theme, reason = None, "Mixed puzzle"
            found = _pick(c, None, target, get_skill(c, "overall"))
        if found is None:
            return None
        found["focus"] = theme
        found["reason"] = reason
        found["recent_success"] = rate
        return found


def _pick(c: sqlite3.Connection, theme: str | None, target: float, skill: glicko.Rating) -> dict | None:
    for spread in (75, 150, 300, 600, 1200):
        r = int(target + random.uniform(-spread, spread))
        if theme:
            ids = [row["puzzle_id"] for row in c.execute(
                "SELECT puzzle_id FROM puzzle_themes WHERE theme = ? AND rating >= ? ORDER BY rating LIMIT 40",
                (theme, r),
            )]
        else:
            ids = [row["id"] for row in c.execute(
                "SELECT id FROM puzzles WHERE rating >= ? ORDER BY rating LIMIT 40", (r,)
            )]
        if not ids:
            continue
        seen = {row["puzzle_id"] for row in c.execute(
            f"SELECT puzzle_id FROM puzzle_attempts WHERE puzzle_id IN ({','.join('?' * len(ids))})", ids
        )}
        fresh = [i for i in ids if i not in seen]
        if fresh:
            row = c.execute("SELECT * FROM puzzles WHERE id = ?", (random.choice(fresh),)).fetchone()
            return _puzzle_json(row, skill)
    return None


def _puzzle_json(row: sqlite3.Row, skill: glicko.Rating) -> dict:
    themes = row["themes"].split()
    return {
        "id": row["id"],
        "fen": row["fen"],
        "moves": row["moves"].split(),
        "rating": row["rating"],
        "themes": [{"key": t, "name": THEME_NAMES.get(t, t)} for t in themes if t in THEME_NAMES],
        "game_url": row["game_url"],
        "openings": row["openings"].replace("_", " ").split() if row["openings"] else [],
        "your_rating": round(skill.rating),
    }


def record_attempt(puzzle_id: str, solved: bool, time_ms: int | None, theme_focus: str | None) -> dict:
    with db.session() as c:
        p = c.execute("SELECT rating, rating_dev, themes FROM puzzles WHERE id = ?", (puzzle_id,)).fetchone()
        if p is None:
            raise KeyError(puzzle_id)
        # Only the first attempt at a puzzle counts for rating.
        already = c.execute("SELECT 1 FROM puzzle_attempts WHERE puzzle_id = ? LIMIT 1", (puzzle_id,)).fetchone()

        before = get_skill(c, "overall")
        after = before
        changes: list[dict] = []
        if not already:
            score = 1.0 if solved else 0.0
            p_rd = max(p["rating_dev"] or 75, 50)
            after = glicko.update(before, p["rating"], p_rd, score)
            _save_skill(c, "overall", after, solved)
            for t in p["themes"].split():
                if t not in THEME_GROUP:
                    continue
                tb = get_skill(c, t)
                ta = glicko.update(tb, p["rating"], p_rd, score)
                _save_skill(c, t, ta, solved)
                changes.append({"key": t, "name": THEME_NAMES[t], "rating": round(ta.rating), "delta": round(ta.rating - tb.rating)})

        c.execute(
            "INSERT INTO puzzle_attempts(puzzle_id, solved, time_ms, theme_focus, rating_before, rating_after) VALUES (?,?,?,?,?,?)",
            (puzzle_id, int(solved), time_ms, theme_focus, before.rating, after.rating),
        )
        if not already and not solved:
            # Failed puzzles come back tomorrow for spaced review.
            reviews.add_item(c, "puzzle", puzzle_id, due=int(time.time()) + reviews.DAY)
    return {
        "rated": not already,
        "rating": round(after.rating),
        "delta": round(after.rating - before.rating),
        "themes": changes,
    }


def skills_overview() -> dict:
    with db.session() as c:
        rows = {r["skill"]: r for r in c.execute("SELECT * FROM skills")}
        recent = c.execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(solved), 0) AS s FROM (SELECT solved FROM puzzle_attempts ORDER BY id DESC LIMIT 50)"
        ).fetchone()
    overall = rows.get("overall")
    groups = []
    from .themes import THEME_GROUPS
    for gname, themes in THEME_GROUPS.items():
        items = []
        for key, name in themes.items():
            r = rows.get(key)
            items.append({
                "key": key, "name": name,
                "rating": round(r["rating"]) if r else None,
                "rd": round(r["rd"]) if r else None,
                "attempts": r["attempts"] if r else 0,
                "solved": r["solved"] if r else 0,
            })
        groups.append({"name": gname, "themes": items})
    return {
        "overall": {
            "rating": round(overall["rating"]) if overall else round(glicko.DEFAULT_RATING),
            "rd": round(overall["rd"]) if overall else round(glicko.DEFAULT_RD),
            "attempts": overall["attempts"] if overall else 0,
            "solved": overall["solved"] if overall else 0,
        },
        "recent": {"attempts": recent["n"], "solved": recent["s"]},
        "groups": groups,
    }
