"""Chess Trainer API."""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field

from . import (
    assessments, coach, coach_voice, competition, db, middlegame, opening_school, planner, teaching, teaching_content, user, endgames, explain, importer, jobs, judgment, lesson_service, onboarding, openings, plan, play,
    puzzles, reviews, session, syllabus,
)
from .engine import engine, play_engine


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    reviews.backfill_failed_puzzles()
    coach_voice.warm()
    engine.start()
    play_engine.start()
    jobs.start()
    try:
        yield
    finally:
        jobs.stop()
        play_engine.stop()
        engine.stop()
        db.close_pool()


app = FastAPI(title="Dron", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1024)  # big JSON (games, syllabus) shrinks ~5-8x


# ------------------------------------------------------------------ engine

class AnalyzeRequest(BaseModel):
    fen: str
    depth: int = Field(default=18, ge=1, le=40)
    multipv: int = Field(default=3, ge=1, le=5)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "engine": engine.name, "engine_path": engine.path}


@app.post("/api/analyze")
async def analyze(req: AnalyzeRequest) -> dict:
    try:
        result = await run_in_threadpool(engine.analyse, req.fen, req.depth, req.multipv)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid FEN: {exc}") from exc
    return asdict(result)


# ------------------------------------------------------------------- games

class ImportRequest(BaseModel):
    source: Literal["lichess", "chesscom"]
    username: str = Field(min_length=2, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    max_games: int = Field(default=30, ge=1, le=300)
    analyze: bool = True


@app.get("/api/profile")
def profile() -> dict:
    return {
        "lichess": db.get_setting("username_lichess"),
        "chesscom": db.get_setting("username_chesscom"),
    }


@app.post("/api/games/import")
async def import_games(req: ImportRequest) -> dict:
    try:
        result = await run_in_threadpool(importer.import_games, req.source, req.username, req.max_games)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach {req.source}: {exc}") from exc
    if req.analyze:
        with db.session() as c:
            ids = [r["id"] for r in c.execute(
                "SELECT id FROM games WHERE status = 'new' AND source = ? ORDER BY played_at DESC", (req.source,)
            )]
        for gid in ids:
            jobs.enqueue(gid)
        result["queued"] = len(ids)
    return result


GAME_COLUMNS = ("id, source, user_color, white, black, white_elo, black_elo, result, user_result, speed, "
                "time_control, played_at, eco, opening, url, status, accuracy")


def _game_json(row) -> dict:
    d = dict(row)
    p = jobs.progress(d["id"])
    d["progress"] = round(p[0] / p[1], 2) if p else None
    return d


@app.get("/api/games")
def list_games(limit: int = 100) -> list[dict]:
    with db.session() as c:
        rows = c.execute(f"SELECT {GAME_COLUMNS} FROM games ORDER BY played_at DESC LIMIT ?", (limit,)).fetchall()
    return [_game_json(r) for r in rows]


@app.get("/api/games/{game_id}")
def get_game(game_id: str) -> dict:
    with db.session() as c:
        row = c.execute(f"SELECT {GAME_COLUMNS} FROM games WHERE id = ?", (game_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Game not found")
        a = c.execute("SELECT data FROM game_analysis WHERE game_id = ?", (game_id,)).fetchone()
    out = _game_json(row)
    out["analysis"] = json.loads(a["data"]) if a else None
    return out


@app.post("/api/games/{game_id}/analyze")
def analyze_game(game_id: str) -> dict:
    with db.session() as c:
        if c.execute("SELECT 1 FROM games WHERE id = ?", (game_id,)).fetchone() is None:
            raise HTTPException(404, "Game not found")
    return {"queued": jobs.enqueue(game_id)}


# ----------------------------------------------------------------- puzzles

class AttemptRequest(BaseModel):
    solved: bool
    time_ms: int | None = None
    theme: str | None = None


@app.get("/api/puzzles/next")
def next_puzzle(
    theme: str | None = None,
    difficulty: Literal["auto", "easier", "normal", "harder"] = "auto",
    smart: bool = True,
) -> dict:
    p = puzzles.next_puzzle(theme, difficulty, smart)
    if p is None:
        raise HTTPException(404, "No puzzles available yet — the puzzle database may still be importing.")
    return p


@app.post("/api/puzzles/{puzzle_id}/attempt")
def attempt(puzzle_id: str, req: AttemptRequest) -> dict:
    try:
        return puzzles.record_attempt(puzzle_id, req.solved, req.time_ms, req.theme)
    except KeyError as exc:
        raise HTTPException(404, "Puzzle not found") from exc


@app.get("/api/skills")
def skills() -> dict:
    return puzzles.skills_overview()


# ------------------------------------------------------------ reviews/plan

class ReviewAnswer(BaseModel):
    solved: bool
    time_ms: int | None = None


@app.get("/api/review/next")
def review_next(exclude: int | None = None) -> dict:
    item = reviews.next_item(exclude)
    if item is None:
        raise HTTPException(404, "Nothing due for review")
    return item


@app.post("/api/review/{item_id}/answer")
def review_answer(item_id: int, req: ReviewAnswer) -> dict:
    try:
        return reviews.answer(item_id, req.solved, req.time_ms)
    except KeyError as exc:
        raise HTTPException(404, "Review item not found") from exc


@app.get("/api/plan")
def get_plan() -> dict:
    return plan.build()


class Settings(BaseModel):
    daily_goal: int | None = Field(default=None, ge=5, le=200)


@app.put("/api/settings")
def put_settings(s: Settings) -> dict:
    if s.daily_goal is not None:
        db.set_setting("daily_goal", str(s.daily_goal))
    return {"ok": True}


@app.post("/api/games/{game_id}/reviewed")
def mark_reviewed(game_id: str) -> dict:
    with db.session() as c:
        c.execute("UPDATE games SET reviewed_at = strftime('%s','now') WHERE id = ? AND reviewed_at IS NULL", (game_id,))
    return {"ok": True}


@app.get("/api/games/{game_id}/mistakes")
def game_mistakes(game_id: str) -> list[dict]:
    """Review items for this game's mistakes — powers 'Fix your mistakes now'."""
    return reviews.items_for_game(game_id)


@app.get("/api/games/{game_id}/opening-check")
def opening_check(game_id: str) -> dict:
    r = openings.check_game(game_id)
    if r is None:
        raise HTTPException(404, "Game not found")
    return r


# -------------------------------------------------------------------- play

class NewGame(BaseModel):
    color: Literal["white", "black", "random"] = "random"
    bot_rating: int | None = Field(default=None, ge=400, le=2800)
    moves: list[str] = Field(default_factory=list, max_length=200)  # start from this line
    tc: Literal["5+3", "10+0", "10+5", "15+10", "30+0", "30+20"] | None = None  # None = untimed


class PlayMove(BaseModel):
    uci: str = Field(pattern=r"^[a-h][1-8][a-h][1-8][qrbn]?$")


@app.get("/api/play/info")
def play_info() -> dict:
    with db.session() as c:
        r = play.get_play_rating(c)
        suggested = play.suggested_bot_rating(c)
        stretch = play.stretch(c)
        games = c.execute(
            "SELECT COUNT(*) AS n, SUM(result IS NOT NULL AND reason != 'abandoned') AS done FROM play_games"
        ).fetchone()
        recent = [dict(x) for x in c.execute(
            """SELECT id, user_color, bot_rating, result, reason, game_id, created_at FROM play_games
               WHERE status = 'finished' AND reason != 'abandoned' ORDER BY id DESC LIMIT 8"""
        )]
    return {"rating": round(r.rating), "provisional": r.rd > 120, "suggested_bot": suggested, "stretch": stretch,
            "games_played": games["done"] or 0, "recent": recent}


@app.get("/api/play/current")
def play_current() -> dict:
    s = play.current()
    if s is None:
        raise HTTPException(404, "No game in progress")
    return s


@app.post("/api/play/new")
async def play_new(req: NewGame) -> dict:
    try:
        base, inc = competition.TC_PRESETS[req.tc] if req.tc else (None, None)
        return await run_in_threadpool(play.new_game, req.color, req.bot_rating, None, req.moves, base, inc)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/play/{game_id}")
def play_state(game_id: int) -> dict:
    try:
        return play.state(game_id)
    except KeyError as exc:
        raise HTTPException(404, "Game not found") from exc


@app.post("/api/play/{game_id}/move")
async def play_move(game_id: int, req: PlayMove) -> dict:
    try:
        return await run_in_threadpool(play.user_move, game_id, req.uci)
    except KeyError as exc:
        raise HTTPException(404, "Game not found") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/play/{game_id}/flag")
def play_flag(game_id: int) -> dict:
    try:
        return play.flag(game_id)
    except KeyError as exc:
        raise HTTPException(404, "Game not found") from exc


@app.get("/api/play/{game_id}/time")
def play_time(game_id: int) -> dict:
    try:
        return competition.time_use(game_id)
    except KeyError as exc:
        raise HTTPException(404, "Game not found") from exc


@app.post("/api/play/{game_id}/resign")
def play_resign(game_id: int) -> dict:
    try:
        return play.resign(game_id)
    except KeyError as exc:
        raise HTTPException(404, "Game not found") from exc


# ---------------------------------------------------------------- openings

class RepLine(BaseModel):
    color: Literal["white", "black"]
    moves: list[str] = Field(min_length=1, max_length=60)


@app.get("/api/openings/explore")
async def openings_explore(moves: str = "", source: Literal["masters", "lichess", "none"] = "masters") -> dict:
    line = [m for m in moves.split(",") if m]
    try:
        return await run_in_threadpool(openings.explore, line, source)
    except ValueError as exc:
        raise HTTPException(400, f"Bad move list: {exc}") from exc


@app.get("/api/openings/mine")
def openings_mine() -> list[dict]:
    return openings.my_openings()


@app.get("/api/repertoire/{color}")
def get_repertoire(color: Literal["white", "black"]) -> dict:
    return openings.repertoire(color)


@app.post("/api/repertoire")
def add_repertoire(req: RepLine) -> dict:
    try:
        return openings.add_line(req.color, req.moves)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.delete("/api/repertoire/{rep_id}")
def delete_repertoire(rep_id: int) -> dict:
    return {"deleted": openings.delete(rep_id)}


@app.get("/api/endgames")
async def endgames_overview() -> dict:
    return await run_in_threadpool(endgames.overview)


class EndgameStart(BaseModel):
    lesson_id: str | None = None
    conversion_id: str | None = None


class EndgameMove(BaseModel):
    uci: str = Field(pattern=r"^[a-h][1-8][a-h][1-8][qrbn]?$")


@app.post("/api/endgames/start")
async def endgames_start(req: EndgameStart) -> dict:
    try:
        if req.lesson_id:
            return await run_in_threadpool(endgames.start_lesson, req.lesson_id)
        if req.conversion_id:
            return await run_in_threadpool(endgames.start_conversion, req.conversion_id)
    except KeyError as exc:
        raise HTTPException(404, "Unknown lesson or position") from exc
    raise HTTPException(400, "lesson_id or conversion_id required")


@app.post("/api/endgames/{session_id}/move")
async def endgames_move(session_id: str, req: EndgameMove) -> dict:
    try:
        return await run_in_threadpool(endgames.move, session_id, req.uci)
    except KeyError as exc:
        raise HTTPException(404, "Session expired — start again") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/endgames/{session_id}/hint")
async def endgames_hint(session_id: str) -> dict:
    try:
        return await run_in_threadpool(endgames.hint, session_id)
    except KeyError as exc:
        raise HTTPException(404, "Session expired — start again") from exc


# ------------------------------------------------------- today / syllabus

@app.get("/api/today")
async def today() -> dict:
    """Everything the Today screen needs in one call."""
    def work() -> dict:
        ready = onboarding.readiness()
        if not ready["ready"]:
            # The syllabus is built from ALL your games — wait until every one is analyzed.
            return {"preparing": True, "readiness": ready}
        wk_plan, course = planner.week()            # creates this week's plan on the first visit of a week
        sess = session.build()
        wk = planner.summary(wk_plan, course)
        with db.session() as c:
            streak = plan._streak(c)
            rating = puzzles.get_skill(c, "overall")
            ins = coach.insights(c)
            play_r = play.get_play_rating(c)
        level = course["levels"][course["current_level"]]
        by_id = {u["id"]: u for lv in course["levels"] for u in lv["units"]}
        active = [by_id[uid] for uid in dict.fromkeys(u for u in wk_plan["slots"].values() if u) if uid in by_id]
        top = next((i for i in ins if i["tone"] == "warn"), ins[0] if ins else None)
        focus = [wk["theme"]["title"]] if wk["theme"] else []
        msg = coach_voice.daily_message({
            "date": sess["date"], "modules": focus + [m["title"] for m in active if m["title"] not in focus][:1],
            "streak": streak, "minutes": sum(s["minutes"] for s in sess["steps"] if s.get("block") != "extra"),
            "stage": f"Level {level['index'] + 1} ({level['title']}), {wk['title']}",
            "insight": f"{top['title']}: {top['text']}" if top else None, "rating": round(rating.rating),
        })
        return {
            "session": sess, "message": msg, "streak": streak,
            "rating": round(rating.rating), "play_rating": round(play_r.rating),
            "level": {"title": level["title"], "index": level["index"], "progress": level["progress"],
                      "color": level["color"], "count": len(course["levels"])},
            "week": wk, "active": active,
            "promotion": assessments.pending_promotion(),
            "letter": teaching.weekly_letter(wk_plan["week_start"], wk["theme"],
                                             by_id.get(wk_plan["slots"].get("main") or "", {}).get("why", [])),
            "ai": coach_voice.status(), "user": user.get(), "games": ready["total"],
        }
    return await run_in_threadpool(work)


class StepUpdate(BaseModel):
    done: bool = True
    result: dict | None = None


@app.post("/api/session/step/{step_id}")
def session_step(step_id: str, req: StepUpdate) -> dict:
    return session.mark(step_id, req.done, req.result)


@app.post("/api/session/rebuild")
async def session_rebuild() -> dict:
    return await run_in_threadpool(session.build, True)


@app.post("/api/syllabus/practice/{module_id}")
async def syllabus_practice(module_id: str) -> dict:
    try:
        return await run_in_threadpool(session.practice, module_id)
    except KeyError as exc:
        raise HTTPException(404, "Unknown module") from exc


@app.get("/api/course")
@app.get("/api/syllabus")
async def get_course() -> dict:
    """The whole course (levels, units, your progress) and this week's plan."""
    ready = onboarding.readiness()
    if not ready["ready"]:
        return {"preparing": True, "readiness": ready}

    def work() -> dict:
        wk_plan, course = planner.week()
        course = syllabus.build(active_ids=[u for u in wk_plan["slots"].values() if u])
        return {**course, "week": planner.summary(wk_plan, course)}
    return await run_in_threadpool(work)


@app.get("/api/readiness")
def get_readiness() -> dict:
    return onboarding.readiness()


@app.get("/api/coach/ai")
def coach_ai() -> dict:
    return coach_voice.status(refresh=True)


@app.get("/api/coach/explain")
async def coach_explain(mistake_id: str) -> dict:
    with db.session() as c:
        row = c.execute("SELECT * FROM mistake_puzzles WHERE id = ?", (mistake_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Unknown mistake")
    m = dict(row)
    m["drop"] = m.pop("drop_pct") or 0
    return await run_in_threadpool(coach_voice.explain_mistake, m)


@app.get("/api/coach/game-summary/{game_id}")
async def coach_game_summary(game_id: str) -> dict:
    with db.session() as c:
        g = c.execute("SELECT id, user_result, opening FROM games WHERE id = ?", (game_id,)).fetchone()
        a = c.execute("SELECT data FROM game_analysis WHERE game_id = ?", (game_id,)).fetchone()
    if g is None or a is None:
        raise HTTPException(404, "Game not analyzed yet")
    return await run_in_threadpool(coach_voice.game_summary, dict(g), json.loads(a["data"]))


@app.get("/api/me")
async def me() -> dict:
    def work() -> dict:
        with db.session() as c:
            lm = syllabus.learner(c)
            rating = puzzles.get_skill(c, "overall")
            play_r = play.get_play_rating(c)
            streak = plan._streak(c)
            totals = {
                "puzzles": c.execute("SELECT COUNT(*) FROM puzzle_attempts").fetchone()[0],
                "reviews": c.execute("SELECT COUNT(*) FROM review_log").fetchone()[0],
                "games": c.execute("SELECT COUNT(*) FROM games").fetchone()[0],
                "bot_games": c.execute("SELECT COUNT(*) FROM play_games WHERE status='finished' AND reason!='abandoned'").fetchone()[0],
            }
        return {"learner": lm, "rating": round(rating.rating), "play_rating": round(play_r.rating), "streak": streak,
                "totals": totals, "profile": coach.get_profile(), "ai": coach_voice.status(), "user": user.get()}
    return await run_in_threadpool(work)


# --------------------------------------------------------------- onboarding

class Accounts(BaseModel):
    lichess: str | None = Field(default=None, max_length=50, pattern=r"^[A-Za-z0-9_-]*$")
    chesscom: str | None = Field(default=None, max_length=50, pattern=r"^[A-Za-z0-9_-]*$")


class Assessment(BaseModel):
    openings_play: list[str] | None = None
    openings_know: list[str] | None = None
    endgames_known: list[str] | None = None
    tactics_known: list[str] | None = None
    concepts_known: list[str] | None = None
    struggle_phases: list[Literal["opening", "middlegame", "endgame"]] | None = None
    issues: list[str] | None = None
    notes: str | None = Field(default=None, max_length=2000)


@app.get("/api/onboarding/catalog")
async def onboarding_catalog() -> dict:
    return await run_in_threadpool(onboarding.catalog)


@app.get("/api/onboarding/check")
async def onboarding_check(source: Literal["lichess", "chesscom"], username: str) -> dict:
    return await run_in_threadpool(onboarding.check_account, source, username)


@app.post("/api/onboarding/import")
async def onboarding_import(req: Accounts) -> dict:
    accounts = {k: v.strip() for k, v in req.model_dump().items() if v and v.strip()}
    if not accounts:
        raise HTTPException(400, "Connect at least one account (Lichess or Chess.com).")
    return await run_in_threadpool(onboarding.start_import, accounts)


@app.get("/api/onboarding/status")
def onboarding_status() -> dict:
    return onboarding.status()


@app.get("/api/onboarding/assessment")
def onboarding_get_assessment() -> dict:
    return onboarding.get_assessment()


@app.post("/api/onboarding/assessment")
async def onboarding_assessment(req: Assessment) -> dict:
    return await run_in_threadpool(onboarding.save_assessment, req.model_dump(exclude_none=True))


@app.get("/api/onboarding/summary")
async def onboarding_summary() -> dict:
    return await run_in_threadpool(onboarding.summary)


class CoachProfileIn(BaseModel):
    level: Literal["beginner", "intermediate", "advanced"] | None = None
    target_rating: int | None = Field(default=None, ge=400, le=3000)
    minutes: int | None = Field(default=None, ge=10, le=180)
    focus: list[Literal["tactics", "openings", "middlegame", "endgames", "play"]] | None = None
    time_control: Literal["bullet", "blitz", "rapid", "classical"] | None = None
    days_per_week: int | None = Field(default=None, ge=3, le=7)
    format: Literal["otb_classical", "otb_rapid", "online_rapid", "online_blitz", ""] | None = None
    goal_date: str | None = Field(default=None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")
    event_name: str | None = Field(default=None, max_length=80)
    event_date: str | None = Field(default=None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")


@app.post("/api/onboarding/complete")
async def onboarding_complete(p: CoachProfileIn) -> dict:
    def work() -> dict:
        saved = coach.save_profile({**p.model_dump(exclude_none=True), "version": 2})
        with db.session() as c:
            c.execute("DELETE FROM settings WHERE key = 'daily_goal' OR key LIKE 'session:%'")
        return {"profile": saved, "syllabus": syllabus.build()}
    return await run_in_threadpool(work)


# ------------------------------------------------------ explanations/lessons

class ExplainReq(BaseModel):
    fen: str
    move: str = Field(pattern=r"^[a-h][1-8][a-h][1-8][qrbn]?$")
    themes: list[str] | None = None


@app.post("/api/explain")
async def explain_move(req: ExplainReq) -> dict:
    try:
        return await run_in_threadpool(explain.explain, req.fen, req.move, req.themes)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/lessons")
def lessons_list() -> list[dict]:
    return lesson_service.listing()


@app.get("/api/lessons/{lesson_id}")
def lesson_get(lesson_id: str) -> dict:
    try:
        return lesson_service.get(lesson_id)
    except KeyError as exc:
        raise HTTPException(404, "Unknown lesson") from exc


class LessonDone(BaseModel):
    score: float = Field(ge=0, le=1)


@app.post("/api/lessons/{lesson_id}/complete")
def lesson_complete(lesson_id: str, req: LessonDone) -> dict:
    try:
        return lesson_service.complete(lesson_id, req.score)
    except KeyError as exc:
        raise HTTPException(404, "Unknown lesson") from exc


@app.get("/api/judgment")
async def judgment_quizzes(kind: Literal["queen", "minor", "rook"], count: int = 4) -> list[dict]:
    return await run_in_threadpool(judgment.quizzes, kind, max(1, min(10, count)))


class JudgmentAnswer(BaseModel):
    choice: Literal["trade", "keep"]


@app.post("/api/judgment/{quiz_id:path}/answer")
async def judgment_answer(quiz_id: str, req: JudgmentAnswer) -> dict:
    try:
        return await run_in_threadpool(judgment.answer, quiz_id, req.choice)
    except KeyError as exc:
        raise HTTPException(404, "Unknown quiz") from exc


# ------------------------------------------------------------ coach profile

class CoachProfile(BaseModel):
    level: Literal["beginner", "intermediate", "advanced"] | None = None
    target_rating: int | None = Field(default=None, ge=400, le=3000)
    minutes: int | None = Field(default=None, ge=10, le=180)
    focus: list[Literal["tactics", "openings", "middlegame", "endgames", "play"]] | None = None
    time_control: Literal["bullet", "blitz", "rapid", "classical"] | None = None
    days_per_week: int | None = Field(default=None, ge=3, le=7)
    format: Literal["otb_classical", "otb_rapid", "online_rapid", "online_blitz", ""] | None = None
    goal_date: str | None = Field(default=None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")
    event_name: str | None = Field(default=None, max_length=80)
    event_date: str | None = Field(default=None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")


@app.get("/api/coach/profile")
def coach_profile() -> dict:
    return coach.get_profile()


@app.put("/api/coach/profile")
def coach_profile_save(p: CoachProfile) -> dict:
    saved = coach.save_profile(p.model_dump(exclude_none=True))
    # The daily goal now follows your time budget unless you set it explicitly later.
    with db.session() as c:
        c.execute("DELETE FROM settings WHERE key = 'daily_goal'")
    planner.resequence()  # a new days-per-week applies to this week's remaining days
    return saved


@app.get("/api/repertoire/drill/next")
def drill_next(color: Literal["white", "black"] | None = None, exclude: int | None = None, practice: bool = False) -> dict:
    item = openings.drill_next(color, exclude, practice)
    if item is None:
        raise HTTPException(404, "Nothing to drill")
    return item


# --------------------------------------------------------------------- you

class UserName(BaseModel):
    name: str = Field(max_length=40)


class Avatar(BaseModel):
    data: str = Field(max_length=3_000_000)  # data: URL (≈2 MB image after base64)


@app.get("/api/user")
def user_get() -> dict:
    return user.get()


@app.put("/api/user")
def user_name(req: UserName) -> dict:
    return user.set_name(req.name)


@app.post("/api/user/avatar")
def user_avatar(req: Avatar) -> dict:
    try:
        return user.set_avatar(req.data)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.delete("/api/user/avatar")
def user_avatar_delete() -> dict:
    return user.remove_avatar()


@app.get("/api/user/avatar")
def user_avatar_file():
    f = user.avatar_file()
    if f is None:
        raise HTTPException(404, "No picture")
    # The URL carries a version (?v=), so the browser can cache it for good.
    return FileResponse(f[0], media_type=f[1], headers={"Cache-Control": "public, max-age=31536000, immutable"})



# ------------------------------------------------------------- teaching (Phase 7b)

def _unit_or_404(unit_id: str) -> None:
    from .curriculum import UNIT_BY_ID
    if unit_id not in UNIT_BY_ID:
        raise HTTPException(404, "Unknown unit")


@app.get("/api/teaching/units/{unit_id}")
async def teaching_unit(unit_id: str) -> dict:
    _unit_or_404(unit_id)
    return await run_in_threadpool(teaching.unit_state, unit_id)


@app.post("/api/teaching/units/{unit_id}/next")
async def teaching_next(unit_id: str, step: Literal["learn", "guided", "drill", "mix", "test", "use", "remember", "refresher"] | None = None) -> dict:
    _unit_or_404(unit_id)
    return await run_in_threadpool(teaching.next_session, unit_id, step)


@app.get("/api/teaching/units/{unit_id}/learn")
async def teaching_learn(unit_id: str) -> dict:
    try:
        return await run_in_threadpool(teaching_content.learn, unit_id)
    except KeyError as exc:
        raise HTTPException(404, "No lesson for this unit yet") from exc


@app.post("/api/teaching/units/{unit_id}/learn/complete")
def teaching_learn_done(unit_id: str) -> dict:
    _unit_or_404(unit_id)
    teaching.mark_learn_done(unit_id)
    return {"ok": True}


@app.get("/api/teaching/units/{unit_id}/guided/next")
async def teaching_guided_next(unit_id: str) -> dict:
    _unit_or_404(unit_id)
    try:
        return await run_in_threadpool(teaching.guided_next, unit_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


class GuidedResult(BaseModel):
    puzzle_id: str = Field(max_length=20)
    solved: bool
    hints: int = Field(default=0, ge=0, le=3)


@app.post("/api/teaching/units/{unit_id}/guided/result")
def teaching_guided_result(unit_id: str, r: GuidedResult) -> dict:
    _unit_or_404(unit_id)
    return teaching.guided_result(unit_id, r.puzzle_id, r.solved, r.hints)


class MixResult(BaseModel):
    solved: int = Field(ge=0, le=100)
    total: int = Field(ge=0, le=100)


@app.post("/api/teaching/units/{unit_id}/mix")
def teaching_mix(unit_id: str, r: MixResult) -> dict:
    _unit_or_404(unit_id)
    teaching.record_mix(unit_id, r.solved, min(r.total, max(r.solved, r.total)))
    return {"ok": True}


@app.get("/api/teaching/spot")
async def teaching_spot(count: int = 10, rating_max: int = 1500) -> list[dict]:
    count = max(1, min(30, count))
    return await run_in_threadpool(teaching.spot_positions, count, rating_max)


class SpotResult(BaseModel):
    mode: Literal["guided", "drill"]
    correct: bool


@app.post("/api/teaching/units/{unit_id}/spot")
def teaching_spot_result(unit_id: str, r: SpotResult) -> dict:
    _unit_or_404(unit_id)
    return teaching.spot_result(unit_id, r.mode, r.correct)


class TestStart(BaseModel):
    kind: Literal["test", "retention", "refresher"] = "test"


@app.post("/api/teaching/units/{unit_id}/test")
async def teaching_test_start(unit_id: str, r: TestStart) -> dict:
    _unit_or_404(unit_id)
    return await run_in_threadpool(teaching.start_test, unit_id, r.kind)


class TestFinish(BaseModel):
    answers: list[dict] = Field(max_length=20)


@app.post("/api/teaching/tests/{aid}/finish")
def teaching_test_finish(aid: int, r: TestFinish) -> dict:
    try:
        return teaching.finish_test(aid, r.answers)
    except KeyError as exc:
        raise HTTPException(404, "Unknown test") from exc


@app.get("/api/teaching/games/{game_id}")
def teaching_game_links(game_id: str) -> dict:
    return teaching.game_course_links(game_id)



# ------------------------------------------------------------- opening school (Phase 7c)

def _opening_or_404(unit_id: str) -> None:
    from .curriculum import UNIT_BY_ID
    u = UNIT_BY_ID.get(unit_id)
    if not u or not opening_school.applies(u):
        raise HTTPException(404, "Unknown opening unit")


@app.get("/api/openings/units/{unit_id}/lines")
async def opening_lines(unit_id: str) -> dict:
    """The unit's lines — and adds them to your repertoire tree (your moves become drill cards)."""
    _opening_or_404(unit_id)
    return await run_in_threadpool(opening_school.lines, unit_id)


class LineDone(BaseModel):
    name: str = Field(max_length=80)


@app.post("/api/openings/units/{unit_id}/lines/done")
def opening_line_done(unit_id: str, r: LineDone) -> dict:
    _opening_or_404(unit_id)
    try:
        return opening_school.line_done(unit_id, r.name)
    except KeyError as exc:
        raise HTTPException(404, "Unknown line") from exc


class DrillResult(BaseModel):
    solved: int = Field(ge=0, le=100)
    total: int = Field(ge=0, le=100)


@app.post("/api/openings/units/{unit_id}/drill")
def opening_drill_result(unit_id: str, r: DrillResult) -> dict:
    _opening_or_404(unit_id)
    opening_school.record_drill(unit_id, r.solved, max(r.solved, r.total))
    return {"ok": True}


@app.get("/api/openings/library")
async def opening_library() -> list[dict]:
    return await run_in_threadpool(opening_school.library)


@app.get("/api/openings/units/{unit_id}/study")
def opening_study(unit_id: str) -> dict:
    _opening_or_404(unit_id)
    return opening_school.study(unit_id)


@app.get("/api/openings/units/{unit_id}/quiz")
async def opening_quiz(unit_id: str, count: int = 10, mixed: bool = True) -> list[dict]:
    _opening_or_404(unit_id)
    return await run_in_threadpool(opening_school.quiz_positions, unit_id, max(1, min(30, count)), mixed)



# ------------------------------------------------------------- model games (Phase 7d)

@app.get("/api/model-games")
def model_games_list() -> list[dict]:
    return middlegame.list_games()


@app.get("/api/model-games/{game_id}")
def model_game(game_id: str) -> dict:
    try:
        return middlegame.get_game(game_id)
    except KeyError as exc:
        raise HTTPException(404, "Unknown game") from exc


class Guess(BaseModel):
    ply: int = Field(ge=1, le=400)
    uci: str = Field(pattern=r"^[a-h][1-8][a-h][1-8][qrbn]?$")


@app.post("/api/model-games/{game_id}/judge")
async def model_game_judge(game_id: str, g: Guess) -> dict:
    try:
        return await run_in_threadpool(middlegame.judge, game_id, g.ply, g.uci)
    except (KeyError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc


class GuessFinish(BaseModel):
    credit: float = Field(ge=0, le=200)
    total: int = Field(ge=1, le=200)


@app.post("/api/model-games/{game_id}/finish")
def model_game_finish(game_id: str, r: GuessFinish) -> dict:
    if game_id not in {g["id"] for g in middlegame.MODEL_GAMES}:
        raise HTTPException(404, "Unknown game")
    return middlegame.finish(game_id, min(r.credit, r.total), r.total)



# ------------------------------------------------------------- competition (Phase 7e)

class TournamentNew(BaseModel):
    tc: Literal["5+3", "10+0", "10+5", "15+10", "30+0", "30+20"] = "15+10"


@app.post("/api/tournaments")
def tournament_new(r: TournamentNew) -> dict:
    return competition.create(r.tc)


@app.get("/api/tournaments/current")
def tournament_current() -> dict:
    return {"tournament": competition.current(), "history": competition.history()}


@app.post("/api/tournaments/{tid}/next")
async def tournament_next(tid: int) -> dict:
    try:
        return await run_in_threadpool(competition.play_next, tid)
    except KeyError as exc:
        raise HTTPException(404, "Unknown tournament") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


class PrepRequest(BaseModel):
    source: Literal["lichess", "chesscom"]
    username: str = Field(min_length=2, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")


@app.post("/api/prep")
async def opponent_prep(r: PrepRequest) -> dict:
    """Read an opponent's recent public games (nothing is saved) and summarise what to expect."""
    try:
        return await run_in_threadpool(competition.prep, r.source, r.username)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Couldn't reach the chess site — check your connection and try again.") from exc


class SafetyQ(BaseModel):
    fen: str = Field(max_length=100)
    uci: str = Field(pattern=r"^[a-h][1-8][a-h][1-8][qrbn]?$")


@app.post("/api/teaching/safety-check")
def safety_check(q: SafetyQ) -> dict:
    try:
        return competition.safety_check(q.fen, q.uci)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc



# ------------------------------------------------------------- assessments (Phase 7f)

@app.get("/api/assess")
async def assess_overview() -> dict:
    return await run_in_threadpool(assessments.overview)


@app.post("/api/assess/{kind}")
async def assess_start(kind: Literal["placement", "exam", "monthly", "contest"], level: int | None = None) -> dict:
    def work() -> dict:
        if kind == "placement":
            return assessments.start_placement()
        if kind == "monthly":
            return assessments.start_monthly()
        if kind == "contest":
            return assessments.start_contest()
        lv = level if level is not None else syllabus.build()["current_level"]
        return assessments.start_exam(max(0, min(7, lv)))
    try:
        return await run_in_threadpool(work)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/assess/promotion/seen")
def assess_promotion_seen() -> dict:
    assessments.clear_promotion()
    return {"ok": True}


# ------------------------------------------------------------- the website

# `npm run build` puts the finished site in frontend/dist. When it's there, this server hosts it too, so
# Dron runs as ONE process on ONE port (http://127.0.0.1:8000) — no Vite dev server needed day to day.
# Registered last so every /api route above wins.
from pathlib import Path as _Path  # noqa: E402

from fastapi.staticfiles import StaticFiles  # noqa: E402

_DIST = _Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (_DIST / "index.html").is_file():
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
