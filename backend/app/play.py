"""Play against the adaptive engine. Its strength follows your results (Glicko-2),
and every finished game is analyzed so your mistakes go straight into training."""

from __future__ import annotations

import datetime as dt
import json
import random
import time
import sqlite3
import statistics

import chess
import chess.pgn

from . import db, glicko, jobs, openings
from .engine import play_engine

MIN_BOT = 400
MAX_BOT = 2800
BOT_RD = 60.0  # how sure we are of the bot's rating


# ------------------------------------------------------------------ ratings

def _initial_rating(c: sqlite3.Connection) -> float:
    """Start from your real ratings in imported games if we have them."""
    elos = [r[0] for r in c.execute(
        """SELECT CASE WHEN user_color = 'white' THEN white_elo ELSE black_elo END
           FROM games WHERE source IN ('lichess', 'chesscom') ORDER BY played_at DESC LIMIT 50"""
    ) if r[0]]
    if elos:
        return float(statistics.median(elos))
    return 1200.0


def get_play_rating(c: sqlite3.Connection) -> glicko.Rating:
    row = c.execute("SELECT rating, rd, volatility FROM skills WHERE skill = 'play'").fetchone()
    if row:
        return glicko.Rating(row["rating"], row["rd"], row["volatility"])
    return glicko.Rating(rating=_initial_rating(c), rd=200.0)


def _save_play_rating(c: sqlite3.Connection, r: glicko.Rating, score: float) -> None:
    c.execute(
        """INSERT INTO skills(skill, rating, rd, volatility, attempts, solved) VALUES ('play', ?, ?, ?, 1, ?)
           ON CONFLICT(skill) DO UPDATE SET rating = excluded.rating, rd = excluded.rd,
             volatility = excluded.volatility, attempts = attempts + 1, solved = solved + excluded.solved,
             updated_at = strftime('%s','now')""",
        (r.rating, r.rd, r.vol, 1 if score == 1 else 0),
    )


STRETCH_MIN, STRETCH_MAX = 200, 400  # the bot plays this much above your level


def stretch(c: sqlite3.Connection) -> int:
    """How far above your level the bot plays: +300 to start, +200 if you're losing a lot,
    up to +400 when you're holding your own (last 6 games)."""
    rows = c.execute(
        """SELECT user_color, result FROM play_games
           WHERE status = 'finished' AND reason != 'abandoned' AND result IS NOT NULL ORDER BY id DESC LIMIT 6"""
    ).fetchall()
    if len(rows) < 2:
        return 300
    scores = [0.5 if r["result"] == "1/2-1/2" else 1.0 if (r["result"] == "1-0") == (r["user_color"] == "white") else 0.0
              for r in rows]
    s = sum(scores) / len(scores)
    return int(max(STRETCH_MIN, min(STRETCH_MAX, STRETCH_MIN + 400 * s)))


def suggested_bot_rating(c: sqlite3.Connection) -> int:
    """Train against stronger opposition: your playing strength + 200..400."""
    target = get_play_rating(c).rating + stretch(c)
    return int(max(MIN_BOT, min(MAX_BOT, round(target / 25) * 25)))


# -------------------------------------------------------------------- games

def _board(row: sqlite3.Row) -> chess.Board:
    b = chess.Board(row["start_fen"])
    for u in row["moves"].split():
        b.push(chess.Move.from_uci(u))
    return b


def state(game_id: int) -> dict:
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (game_id,)).fetchone()
        if row is None:
            raise KeyError(game_id)
        rating = get_play_rating(c)
        analysis = None
        if row["game_id"]:
            g = c.execute(
                "SELECT status, accuracy, mistakes_extracted FROM games WHERE id = ?", (row["game_id"],)
            ).fetchone()
            if g:
                n = c.execute("SELECT COUNT(*) FROM mistake_puzzles WHERE game_id = ?", (row["game_id"],)).fetchone()[0]
                analysis = {"status": g["status"], "accuracy": g["accuracy"], "mistakes": n,
                            "ready": g["status"] == "done" and bool(g["mistakes_extracted"])}
    board = chess.Board(row["start_fen"])
    sans = []
    for u in row["moves"].split():
        mv = chess.Move.from_uci(u)
        sans.append(board.san(mv))
        board.push(mv)
    return {
        "id": row["id"],
        "user_color": row["user_color"],
        "bot_rating": row["bot_rating"],
        "start_fen": row["start_fen"],
        "moves": row["moves"].split(),
        "sans": sans,
        "fen": board.fen(),
        "status": row["status"],
        "result": row["result"],
        "reason": row["reason"],
        "game_id": row["game_id"],
        "analysis": analysis,
        "your_rating": round(rating.rating),
        "your_rating_provisional": rating.rd > 120,
        "opening": openings.name_for_line(row["start_fen"], row["moves"].split()),
        "clock": ({"base": row["tc_base"], "inc": row["tc_inc"] or 0, "white_ms": row["clock_w"], "black_ms": row["clock_b"],
                   "turn_started": row["turn_started"], "server_now": time.time()} if row["tc_base"] else None),
        "tournament": ({"id": row["tournament_id"], "round": row["round"]} if row["tournament_id"] else None),
    }


def _speed(base: int | None, inc: int | None) -> str:
    if not base:
        return "untimed"
    est = base + 40 * (inc or 0)  # Lichess's estimate of game duration
    return "bullet" if est < 180 else "blitz" if est < 480 else "rapid" if est < 1500 else "classical"


def current() -> dict | None:
    with db.session() as c:
        row = c.execute("SELECT id FROM play_games WHERE status = 'playing' ORDER BY id DESC LIMIT 1").fetchone()
    return state(row["id"]) if row else None


def new_game(color: str, bot_rating: int | None, start_fen: str | None, setup: list[str] | None,
             tc_base: int | None = None, tc_inc: int | None = None, tournament_id: int | None = None,
             round_no: int | None = None) -> dict:
    if color == "random":
        color = random.choice(["white", "black"])
    board = chess.Board(start_fen) if start_fen else chess.Board()
    for u in setup or []:
        board.push(chess.Move.from_uci(u))  # raises on illegal moves
    with db.session() as c:
        # Abandon any unfinished game silently (no rating change).
        c.execute("UPDATE play_games SET status = 'finished', reason = 'abandoned' WHERE status = 'playing'")
        rating = int(bot_rating) if bot_rating else suggested_bot_rating(c)
        rating = max(MIN_BOT, min(MAX_BOT, rating))
        start = chess.Board(start_fen) if start_fen else chess.Board()
        clock = tc_base * 1000 if tc_base else None
        cur = c.execute(
            """INSERT INTO play_games(user_color, bot_rating, start_fen, moves, tc_base, tc_inc, clock_w, clock_b,
                 turn_started, times, tournament_id, round) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (color, rating, start.fen(), " ".join(setup or []), tc_base, (tc_inc or 0) if tc_base else None,
             clock, clock, time.time() if tc_base else None, "[]", tournament_id, round_no),
        )
        gid = cur.lastrowid
    _maybe_bot_move(gid)
    return state(gid)


def _spend(c: sqlite3.Connection, row: sqlite3.Row, white_moved: bool, now: float) -> int | None:
    """Charge the side that just moved for its thinking time. Returns ms left (None when untimed)."""
    if not row["tc_base"]:
        return None
    spent = int(max(0.0, now - (row["turn_started"] or now)) * 1000)
    col = "clock_w" if white_moved else "clock_b"
    left = (row[col] or 0) - spent
    times = json.loads(row["times"] or "[]") + [spent]
    if left > 0:
        left += (row["tc_inc"] or 0) * 1000
    c.execute(f"UPDATE play_games SET {col} = ?, times = ?, turn_started = ? WHERE id = ?",
              (left, json.dumps(times), now, row["id"]))
    return left


def flag(game_id: int) -> dict:
    """The client says your clock ran out — the server checks and ends the game on time."""
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (game_id,)).fetchone()
    if row is None:
        raise KeyError(game_id)
    if row["status"] == "playing" and row["tc_base"]:
        board = _board(row)
        col = "clock_w" if board.turn == chess.WHITE else "clock_b"
        left = (row[col] or 0) - int((time.time() - (row["turn_started"] or time.time())) * 1000)
        if left <= 0:
            _finish(game_id, board, flagged="white" if board.turn == chess.WHITE else "black")
    return state(game_id)


def _maybe_bot_move(game_id: int) -> None:
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (game_id,)).fetchone()
    board = _board(row)
    user_turn = (board.turn == chess.WHITE) == (row["user_color"] == "white")
    if row["status"] != "playing" or user_turn or board.is_game_over(claim_draw=True):
        return
    mv = play_engine.bot_move(board, row["bot_rating"])
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (game_id,)).fetchone()
        # The bot is charged its real thinking time plus the 1 s the board waits before showing the move.
        _spend(c, row, board.turn == chess.WHITE, time.time() + 1.0)
        c.execute("UPDATE play_games SET moves = TRIM(moves || ' ' || ?) WHERE id = ?", (mv.uci(), game_id))
    board.push(mv)
    if board.is_game_over(claim_draw=True):
        _finish(game_id, board)


def user_move(game_id: int, uci: str) -> dict:
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (game_id,)).fetchone()
    if row is None:
        raise KeyError(game_id)
    if row["status"] != "playing":
        raise ValueError("Game is over")
    board = _board(row)
    if (board.turn == chess.WHITE) != (row["user_color"] == "white"):
        raise ValueError("Not your turn")
    mv = chess.Move.from_uci(uci)
    if mv not in board.legal_moves:
        raise ValueError("Illegal move")
    with db.session() as c:
        left = _spend(c, row, board.turn == chess.WHITE, time.time())
        flagged = left is not None and left <= 0
        if not flagged:
            c.execute("UPDATE play_games SET moves = TRIM(moves || ' ' || ?) WHERE id = ?", (uci, game_id))
    if flagged:
        _finish(game_id, board, flagged=row["user_color"])
        return state(game_id)
    board.push(mv)
    if board.is_game_over(claim_draw=True):
        _finish(game_id, board)
    else:
        _maybe_bot_move(game_id)
    return state(game_id)


def resign(game_id: int) -> dict:
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (game_id,)).fetchone()
    if row is None:
        raise KeyError(game_id)
    if row["status"] == "playing":
        _finish(game_id, _board(row), resigned=True)
    return state(game_id)


def _finish(game_id: int, board: chess.Board, resigned: bool = False, flagged: str | None = None) -> None:
    with db.session() as c:
        row = c.execute("SELECT * FROM play_games WHERE id = ?", (game_id,)).fetchone()
        user_white = row["user_color"] == "white"
        if resigned:
            result, reason = ("0-1" if user_white else "1-0"), "resignation"
        elif flagged:
            # Lost on time — unless the other side can't possibly mate (then it's a draw).
            winner_white = flagged == "black"
            if board.has_insufficient_material(chess.WHITE if winner_white else chess.BLACK):
                result, reason = "1/2-1/2", "timeout vs insufficient material"
            else:
                result, reason = ("1-0" if winner_white else "0-1"), "time forfeit"
        else:
            outcome = board.outcome(claim_draw=True)
            result = outcome.result() if outcome else "1/2-1/2"
            reason = outcome.termination.name.lower().replace("_", " ") if outcome else "draw"
        score = 0.5 if result == "1/2-1/2" else 1.0 if (result == "1-0") == user_white else 0.0

        before = get_play_rating(c)
        after = glicko.update(before, row["bot_rating"], BOT_RD, score)
        _save_play_rating(c, after, score)

        # Save as a regular game so it gets analyzed and its mistakes become training.
        moves = row["moves"].split()
        start_fen = row["start_fen"]
        game = chess.pgn.Game()
        if start_fen != chess.STARTING_FEN:
            game.setup(chess.Board(start_fen))
        node = game
        for u in moves:
            node = node.add_variation(chess.Move.from_uci(u))
        bot_name = f"Bot {row['bot_rating']}"
        game.headers.update({
            "Event": "Training game", "Site": "Chess Trainer",
            "Date": dt.date.today().strftime("%Y.%m.%d"),
            "White": "You" if user_white else bot_name, "Black": bot_name if user_white else "You",
            "Result": result,
        })
        name = openings.name_for_line(start_fen, moves)
        gid = f"local:{game_id}"
        if len(moves) >= 4:
            c.execute(
                """INSERT OR REPLACE INTO games(id, source, username, user_color, white, black, white_elo, black_elo,
                     result, user_result, speed, time_control, played_at, eco, opening, url, pgn, status)
                   VALUES (?, 'local', 'me', ?, ?, ?, ?, ?, ?, ?, ?, ?, strftime('%s','now'), ?, ?, '', ?, 'new')""",
                (gid, row["user_color"], game.headers["White"], game.headers["Black"],
                 round(before.rating) if user_white else row["bot_rating"],
                 row["bot_rating"] if user_white else round(before.rating),
                 result, {1.0: "win", 0.0: "loss", 0.5: "draw"}[score],
                 _speed(row["tc_base"], row["tc_inc"]),
                 f"{row['tc_base'] // 60}+{row['tc_inc'] or 0}" if row["tc_base"] else "-",
                 name["eco"] if name else None, name["name"] if name else None, str(game)),
            )
        c.execute(
            "UPDATE play_games SET status = 'finished', result = ?, reason = ?, game_id = ? WHERE id = ?",
            (result, reason, gid if len(moves) >= 4 else None, game_id),
        )
        c.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES ('last_play_delta', ?)",
            (str(round(after.rating - before.rating)),),
        )
    if len(moves) >= 4:
        jobs.enqueue(gid)
    if row["tournament_id"]:
        from . import competition
        competition.record_round(row["tournament_id"], game_id)
