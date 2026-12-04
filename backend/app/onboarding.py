"""First-run onboarding: connect accounts, import + analyze every game, fetch platform ratings,
ask what you know and what you struggle with, then combine it all into a picture of you.
"""

from __future__ import annotations

import json
import logging
import statistics
import threading
import time

import chess
import httpx

from . import coach, config, db, importer, jobs, openings
from .endgame_lessons import LESSONS
from .themes import THEME_NAMES

log = logging.getLogger("chess_trainer.onboarding")
HEADERS = {"User-Agent": config.HTTP_USER_AGENT}

# ------------------------------------------------------------------ catalogs

OPENING_CATALOG = [
    # id, name, side you play, SAN moves of the main line
    ("italian", "Italian Game", "white", "e4 e5 Nf3 Nc6 Bc4"),
    ("ruy", "Ruy Lopez", "white", "e4 e5 Nf3 Nc6 Bb5"),
    ("scotch", "Scotch Game", "white", "e4 e5 Nf3 Nc6 d4"),
    ("vienna", "Vienna Game", "white", "e4 e5 Nc3"),
    ("kings_gambit", "King's Gambit", "white", "e4 e5 f4"),
    ("london", "London System", "white", "d4 d5 Bf4"),
    ("queens_gambit", "Queen's Gambit", "white", "d4 d5 c4"),
    ("english", "English Opening", "white", "c4"),
    ("sicilian", "Sicilian Defense", "black", "e4 c5"),
    ("french", "French Defense", "black", "e4 e6"),
    ("caro", "Caro-Kann Defense", "black", "e4 c6"),
    ("scandinavian", "Scandinavian Defense", "black", "e4 d5"),
    ("e5", "Open Game (1…e5)", "black", "e4 e5"),
    ("pirc", "Pirc Defense", "black", "e4 d6"),
    ("qgd", "Queen's Gambit Declined", "black", "d4 d5 c4 e6"),
    ("slav", "Slav Defense", "black", "d4 d5 c4 c6"),
    ("kid", "King's Indian Defense", "black", "d4 Nf6 c4 g6"),
    ("nimzo", "Nimzo-Indian Defense", "black", "d4 Nf6 c4 e6 Nc3 Bb4"),
    ("dutch", "Dutch Defense", "black", "d4 f5"),
]

TACTIC_CATALOG = [
    "fork", "pin", "skewer", "discoveredAttack", "doubleCheck", "hangingPiece", "trappedPiece",
    "deflection", "attraction", "capturingDefender", "backRankMate", "smotheredMate", "mateIn2",
    "xRayAttack", "interference", "clearance", "quietMove", "intermezzo", "zugzwang", "promotion",
]

CONCEPTS = [
    ("development", "Develop pieces & castle early", "Opening principles"),
    ("center", "Fight for the center", "Opening principles"),
    ("trades", "When to trade pieces", "Middlegame"),
    ("queen_trade", "When to trade queens", "Middlegame"),
    ("open_files", "Rooks on open files", "Middlegame"),
    ("outposts", "Knight outposts & weak squares", "Middlegame"),
    ("pawn_structure", "Pawn structures (IQP, chains)", "Middlegame"),
    ("bishop_pair", "Bishop pair, good vs bad bishop", "Middlegame"),
    ("king_attack", "Attacking the king", "Middlegame"),
    ("prophylaxis", "Prophylaxis (stop their plan)", "Middlegame"),
    ("defense", "Defending worse positions", "Defense"),
    ("swindles", "Saving lost games (perpetual, stalemate)", "Defense"),
]

ISSUES = [
    ("blunders", "I hang pieces / blunder"),
    ("tactics", "I miss tactics in my games"),
    ("calculation", "I can't calculate far enough"),
    ("after_opening", "I don't know what to do after the opening"),
    ("opening_surprise", "Opponents surprise me in the opening"),
    ("converting", "I can't convert winning positions"),
    ("defending", "I collapse when I'm worse"),
    ("endgames", "Endgames confuse me"),
    ("time", "I get into time trouble"),
    ("tilt", "I play badly after a loss (tilt)"),
]


def _line(san_moves: str) -> tuple[list[str], str]:
    b = chess.Board()
    ucis = []
    for san in san_moves.split():
        mv = b.parse_san(san)
        ucis.append(mv.uci())
        b.push(mv)
    return ucis, b.fen()


_catalog_cache: dict | None = None


def catalog() -> dict:
    """The onboarding picker contents. Static once the puzzle DB is in, so it's built once per process."""
    global _catalog_cache
    if _catalog_cache is None:
        out = _build_catalog()
        if all(t["fen"] for t in out["tactics"]):  # don't cache while puzzles are still importing
            _catalog_cache = out
        return out
    return _catalog_cache


def _build_catalog() -> dict:
    ops = []
    for oid, name, side, san in OPENING_CATALOG:
        ucis, fen = _line(san)
        ops.append({"id": oid, "name": name, "side": side, "moves": ucis, "san": san, "fen": fen})
    tactics = []
    with db.session() as c:
        for theme in TACTIC_CATALOG:
            row = c.execute(
                # Most popular of a 3,000-puzzle sample: sorting every match (300k+ rows per theme in the
                # full Lichess DB) took ~0.5 s a theme.
                """SELECT p.fen, p.moves FROM
                     (SELECT puzzle_id FROM puzzle_themes WHERE theme = ? AND rating BETWEEN 900 AND 1500 LIMIT 3000) t
                   JOIN puzzles p ON p.id = t.puzzle_id ORDER BY p.popularity DESC, p.plays DESC LIMIT 1""",
                (theme,),
            ).fetchone()
            item = {"key": theme, "name": THEME_NAMES.get(theme, theme), "fen": None, "arrow": None, "orientation": "white"}
            if row:
                b = chess.Board(row["fen"])
                mv = row["moves"].split()
                b.push(chess.Move.from_uci(mv[0]))
                item.update(fen=b.fen(), arrow=mv[1] if len(mv) > 1 else None,
                            orientation="white" if b.turn == chess.WHITE else "black")
            tactics.append(item)
    endgames = [{"id": x["id"], "title": x["title"], "fen": x["fen"], "goal": x["goal"],
                 "orientation": "white" if chess.Board(x["fen"]).turn == chess.WHITE else "black"} for x in LESSONS]
    return {
        "openings": ops, "tactics": tactics, "endgames": endgames,
        "concepts": [{"key": k, "name": n, "group": g} for k, n, g in CONCEPTS],
        "issues": [{"key": k, "label": label} for k, label in ISSUES],
    }


# ------------------------------------------------------------------ accounts

def check_account(source: str, username: str) -> dict:
    """Verify the account exists and fetch its ratings."""
    username = username.strip()
    try:
        if source == "lichess":
            r = httpx.get(f"https://lichess.org/api/user/{username}", headers=HEADERS, timeout=30)
            if r.status_code == 404:
                return {"ok": False, "error": f"No Lichess user '{username}'"}
            r.raise_for_status()
            u = r.json()
            perfs = u.get("perfs", {})
            ratings = {k: {"rating": v.get("rating"), "games": v.get("games", 0), "provisional": v.get("prov", False)}
                       for k, v in perfs.items() if k in ("bullet", "blitz", "rapid", "classical", "correspondence", "puzzle")
                       and v.get("games", 0) > 0}
            return {"ok": True, "username": u.get("username", username), "ratings": ratings,
                    "total_games": u.get("count", {}).get("all")}
        r = httpx.get(f"https://api.chess.com/pub/player/{username.lower()}/stats", headers=HEADERS, timeout=30)
        if r.status_code == 404:
            return {"ok": False, "error": f"No Chess.com user '{username}'"}
        r.raise_for_status()
        st = r.json()
        ratings = {}
        for key, label in (("chess_bullet", "bullet"), ("chess_blitz", "blitz"), ("chess_rapid", "rapid"), ("chess_daily", "daily")):
            if key in st and st[key].get("last"):
                rec = st[key].get("record", {})
                ratings[label] = {"rating": st[key]["last"].get("rating"),
                                  "games": rec.get("win", 0) + rec.get("loss", 0) + rec.get("draw", 0),
                                  "best": st[key].get("best", {}).get("rating")}
        if st.get("tactics", {}).get("highest"):
            ratings["puzzle"] = {"rating": st["tactics"]["highest"].get("rating"), "games": None}
        return {"ok": True, "username": username, "ratings": ratings, "total_games": None}
    except httpx.HTTPError as exc:
        return {"ok": False, "error": f"Could not reach {source}: {exc}"}


# --------------------------------------------------------------- import job

_status: dict = {"platforms": {}, "running": False}
_lock = threading.Lock()


def _run_import(accounts: dict[str, str]) -> None:
    for source, username in accounts.items():
        st = _status["platforms"].setdefault(source, {})
        st.update(status="importing", imported=0, new=0, error=None, username=username)
        it = importer.iter_lichess(username) if source == "lichess" else importer.iter_chesscom(username)
        batch: list = []
        try:
            for row in it:
                batch.append(row)
                if len(batch) >= 50:
                    st["new"] += importer.save(batch)
                    st["imported"] += len(batch)
                    batch = []
            if batch:
                st["new"] += importer.save(batch)
                st["imported"] += len(batch)
            st["status"] = "done"
            db.set_setting(f"username_{source}", username)
        except Exception as exc:  # network trouble: keep what we have, report it
            log.exception("import failed for %s", source)
            if batch:
                st["new"] += importer.save(batch)
                st["imported"] += len(batch)
            st.update(status="error", error=str(exc)[:200])
    # Analyze everything that isn't analyzed yet (newest first).
    with db.session() as c:
        ids = [r["id"] for r in c.execute("SELECT id FROM games WHERE status = 'new' ORDER BY played_at DESC")]
    for gid in ids:
        jobs.enqueue(gid, priority=1)
    _status["running"] = False


def start_import(accounts: dict[str, str]) -> dict:
    with _lock:
        if _status["running"]:
            return status()
        _status["running"] = True
        _status["platforms"] = {}
    ratings = {}
    for source, username in accounts.items():
        info = check_account(source, username)
        if info.get("ok"):
            ratings[source] = info
    saved = json.loads(db.get_setting("platform_ratings") or "{}")
    saved.update(ratings)
    db.set_setting("platform_ratings", json.dumps(saved))
    threading.Thread(target=_run_import, args=(accounts,), daemon=True).start()
    return status()


def readiness() -> dict:
    """Is everything imported and analyzed? The syllabus is only built from the complete picture."""
    with db.session() as c:
        rows = {r["status"]: r["n"] for r in c.execute("SELECT status, COUNT(*) AS n FROM games GROUP BY status")}
        by_source = {r["source"]: r["n"] for r in c.execute(
            "SELECT source, COUNT(*) AS n FROM games WHERE source IN ('lichess', 'chesscom') GROUP BY source")}
    names = {"lichess": db.get_setting("username_lichess"), "chesscom": db.get_setting("username_chesscom")}
    # Import progress lives in memory while an import runs; otherwise report what's in the database.
    platforms = _status["platforms"] or {
        s: {"status": "done", "imported": n, "new": n, "error": None, "username": names.get(s)} for s, n in by_source.items()
    }
    total = sum(rows.values())
    done = rows.get("done", 0)
    errors = rows.get("error", 0)
    pending = total - done - errors
    importing = bool(_status["running"])
    return {
        "ready": not importing and pending == 0, "importing": importing,
        "total": total, "done": done, "errors": errors, "pending": pending,
        "eta_minutes": round(pending * 12 / 60),
        "platforms": platforms,
    }


def status() -> dict:
    with db.session() as c:
        total = c.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        done = c.execute("SELECT COUNT(*) FROM games WHERE status = 'done'").fetchone()[0]
        errors = c.execute("SELECT COUNT(*) FROM games WHERE status = 'error'").fetchone()[0]
    return {
        "import": {"running": _status["running"], "platforms": _status["platforms"]},
        "ratings": json.loads(db.get_setting("platform_ratings") or "{}"),
        "analysis": {"total": total, "done": done, "errors": errors,
                     "eta_minutes": round((total - done - errors) * 12 / 60)},
    }


# ----------------------------------------------------------- self-assessment

def get_assessment() -> dict:
    return json.loads(db.get_setting("self_assessment") or "{}")


def save_assessment(a: dict) -> dict:
    """Store your answers; openings you play get added to your repertoire as a starting point."""
    current = get_assessment()
    current.update({k: v for k, v in a.items() if v is not None})
    db.set_setting("self_assessment", json.dumps(current))
    added = 0
    by_id = {o[0]: o for o in OPENING_CATALOG}
    for oid in current.get("openings_play", []):
        if oid in by_id:
            _, _, side, san = by_id[oid]
            ucis, _ = _line(san)
            # Your repertoire must start at move 1 for your color.
            try:
                added += openings.add_line(side, ucis)["added"]
            except Exception:
                log.exception("could not add %s to repertoire", oid)
    return {**current, "repertoire_moves_added": added}


# ------------------------------------------------------------------ summary

def summary() -> dict:
    """Everything the coach now knows about you — data and your own answers side by side."""
    a = get_assessment()
    st = status()
    with db.session() as c:
        phase_acc: dict[str, list[float]] = {"opening": [], "middlegame": [], "endgame": []}
        accs = []
        for gid, ts in c.execute("SELECT game_id, created_at FROM game_analysis").fetchall():
            rep = db.report(c, gid, ts)
            if rep is None:
                continue
            you = rep[rep["user_color"]]
            if you.get("accuracy") is not None:
                accs.append(you["accuracy"])
            for ph, v in rep.get("phases", {}).items():
                if v.get("moves", 0) >= 3:
                    phase_acc[ph].append(v["accuracy"])
        motifs = c.execute(
            "SELECT tags FROM mistake_puzzles"
        ).fetchall()
        res = c.execute("SELECT user_result, COUNT(*) AS n FROM games GROUP BY user_result").fetchall()
    tag_count: dict[str, int] = {}
    for (tags,) in motifs:
        for t in (tags or "").split():
            tag_count[t] = tag_count.get(t, 0) + 1
    from .analysis import TAG_LABEL

    phases = {k: round(statistics.fmean(v), 1) for k, v in phase_acc.items() if len(v) >= 3}
    weakest = min(phases, key=phases.get) if phases else None
    results = {r["user_result"]: r["n"] for r in res}

    # Where your own view and the data disagree (or agree) — this is what a coach would point out.
    observations = []
    struggles = set(a.get("struggle_phases", []))
    if weakest and weakest not in struggles and struggles:
        observations.append(f"You named {', '.join(sorted(struggles))} as hard, but your games say the {weakest} costs you most "
                            f"({phases[weakest]}% accuracy). We'll cover both.")
    elif weakest and weakest in struggles:
        observations.append(f"You're right about the {weakest}: it's your lowest-accuracy phase ({phases[weakest]}%).")
    if tag_count.get("hanging_piece", 0) >= 5 and "blunders" not in a.get("issues", []):
        observations.append(f"Your games show {tag_count['hanging_piece']} positions where a piece was left hanging — "
                            "blunder-checking will be part of every session.")
    if a.get("tactics_known") and tag_count:
        known = set(a["tactics_known"])
        if "fork" in known and tag_count.get("missed_fork", 0) >= 3:
            observations.append(f"You know forks, yet you missed {tag_count['missed_fork']} in your games — "
                                "the gap is spotting them during play, so we'll train speed and recognition.")
    return {
        "ratings": st["ratings"],
        "games": {"total": st["analysis"]["total"], "analyzed": st["analysis"]["done"], "results": results},
        "accuracy": round(statistics.fmean(accs), 1) if accs else None,
        "phases": phases, "weakest_phase": weakest,
        "top_mistakes": [{"key": k, "label": TAG_LABEL.get(k, k), "count": n}
                         for k, n in sorted(tag_count.items(), key=lambda kv: -kv[1])[:5]],
        "assessment": a, "observations": observations,
        "profile": coach.get_profile(),
    }
