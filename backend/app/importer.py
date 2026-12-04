"""Import a player's recent standard-chess games from Lichess and Chess.com public APIs."""

from __future__ import annotations

import io
import json
from dataclasses import dataclass

import chess.pgn
import httpx

from . import config, db

HEADERS = {"User-Agent": config.HTTP_USER_AGENT}


@dataclass
class GameRow:
    id: str
    source: str
    username: str
    user_color: str
    white: str
    black: str
    white_elo: int | None
    black_elo: int | None
    result: str
    user_result: str
    speed: str
    time_control: str
    played_at: int
    eco: str | None
    opening: str | None
    url: str
    pgn: str


def _user_result(result: str, color: str) -> str:
    if result == "1/2-1/2":
        return "draw"
    if result not in ("1-0", "0-1"):
        return "unknown"
    white_won = result == "1-0"
    return "win" if white_won == (color == "white") else "loss"


# ---------------------------------------------------------------- Lichess

def iter_lichess(username: str, max_games: int | None = None):
    """Stream a user's standard games, newest first. max_games=None means all of them."""
    url = f"https://lichess.org/api/games/user/{username}"
    params = {"pgnInJson": "true", "opening": "true", "clocks": "true"}
    if max_games:
        params["max"] = max_games
    with httpx.stream("GET", url, params=params, headers={**HEADERS, "Accept": "application/x-ndjson"},
                      timeout=httpx.Timeout(60, read=300)) as r:
        if r.status_code == 404:
            raise ValueError(f"Lichess user '{username}' not found")
        r.raise_for_status()
        for line in r.iter_lines():
            if not line.strip():
                continue
            g = json.loads(line)
            if g.get("variant") != "standard" or not g.get("pgn"):
                continue
            players = g["players"]
            white = players["white"].get("user", {}).get("name", "Anonymous")
            black = players["black"].get("user", {}).get("name", "Anonymous")
            color = "white" if white.lower() == username.lower() else "black"
            winner = g.get("winner")
            result = "1-0" if winner == "white" else "0-1" if winner == "black" else "1/2-1/2"
            if g.get("status") in ("aborted", "noStart"):
                continue
            clock = g.get("clock") or {}
            tc = f"{clock.get('initial', 0) // 60}+{clock.get('increment', 0)}" if clock else "-"
            opening = g.get("opening") or {}
            yield (
                GameRow(
                    id=f"lichess:{g['id']}", source="lichess", username=username, user_color=color,
                    white=white, black=black,
                    white_elo=players["white"].get("rating"), black_elo=players["black"].get("rating"),
                    result=result, user_result=_user_result(result, color),
                    speed=g.get("speed", ""), time_control=tc, played_at=g["createdAt"] // 1000,
                    eco=opening.get("eco"), opening=opening.get("name"),
                    url=f"https://lichess.org/{g['id']}", pgn=g["pgn"],
                )
            )


def fetch_lichess(username: str, max_games: int | None) -> list[GameRow]:
    return list(iter_lichess(username, max_games))


# -------------------------------------------------------------- Chess.com

def _chesscom_opening(eco_url: str | None) -> str | None:
    if not eco_url:
        return None
    slug = eco_url.rstrip("/").rsplit("/", 1)[-1]
    return slug.replace("-", " ")


def iter_chesscom(username: str, max_games: int | None = None):
    """Stream a user's standard games, newest month first. max_games=None means all of them."""
    base = f"https://api.chess.com/pub/player/{username.lower()}/games/archives"
    n = 0
    with httpx.Client(headers=HEADERS, timeout=60) as client:
        r = client.get(base)
        if r.status_code == 404:
            raise ValueError(f"Chess.com user '{username}' not found")
        r.raise_for_status()
        archives = r.json().get("archives", [])
        for month_url in reversed(archives):  # newest first
            games = client.get(month_url).json().get("games", [])
            for g in sorted(games, key=lambda x: x.get("end_time", 0), reverse=True):
                if g.get("rules") != "chess" or not g.get("pgn"):
                    continue
                pgn = g["pgn"]
                headers = chess.pgn.read_headers(io.StringIO(pgn))
                result = headers.get("Result", "*") if headers else "*"
                white, black = g["white"]["username"], g["black"]["username"]
                color = "white" if white.lower() == username.lower() else "black"
                native_id = g["url"].rstrip("/").rsplit("/", 1)[-1]
                n += 1
                yield (
                    GameRow(
                        id=f"chesscom:{native_id}", source="chesscom", username=username, user_color=color,
                        white=white, black=black,
                        white_elo=g["white"].get("rating"), black_elo=g["black"].get("rating"),
                        result=result, user_result=_user_result(result, color),
                        speed=g.get("time_class", ""), time_control=g.get("time_control", ""),
                        played_at=g.get("end_time", 0),
                        eco=headers.get("ECO") if headers else None,
                        opening=_chesscom_opening(g.get("eco")),
                        url=g["url"], pgn=pgn,
                    )
                )
                if max_games and n >= max_games:
                    return


def fetch_chesscom(username: str, max_games: int | None) -> list[GameRow]:
    return list(iter_chesscom(username, max_games))


# ---------------------------------------------------------------- Storage

def save(rows: list[GameRow]) -> int:
    """Insert new games; returns how many were new."""
    new = 0
    with db.session() as c:
        for g in rows:
            cur = c.execute(
                """INSERT OR IGNORE INTO games
                   (id, source, username, user_color, white, black, white_elo, black_elo, result, user_result,
                    speed, time_control, played_at, eco, opening, url, pgn)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (g.id, g.source, g.username, g.user_color, g.white, g.black, g.white_elo, g.black_elo,
                 g.result, g.user_result, g.speed, g.time_control, g.played_at, g.eco, g.opening, g.url, g.pgn),
            )
            new += cur.rowcount
    return new


def import_games(source: str, username: str, max_games: int = 50) -> dict:
    username = username.strip()
    if source == "lichess":
        rows = fetch_lichess(username, max_games)
    elif source == "chesscom":
        rows = fetch_chesscom(username, max_games)
    else:
        raise ValueError(f"Unknown source: {source}")
    new = save(rows)
    db.set_setting(f"username_{source}", username)
    return {"fetched": len(rows), "new": new}
