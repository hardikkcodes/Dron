"""Turn your mistakes from analyzed games into 'find the better move' puzzles."""

from __future__ import annotations

import json
import logging

import chess
import chess.engine

from . import db, reviews
from .analysis import cp_of, win_pct
from .engine import Engine

log = logging.getLogger("chess_trainer.mistakes")

MIN_WIN_BEFORE = 15.0  # skip positions that were already lost: not instructive
ACCEPT_MARGIN = 3.0  # moves within 3% win-chance of the best also count as correct
DEPTH = 16


def extract(game_id: str, engine: Engine) -> int:
    with db.session() as c:
        row = c.execute(
            "SELECT a.data FROM game_analysis a WHERE a.game_id = ?", (game_id,)
        ).fetchone()
    if row is None:
        return 0
    report = json.loads(row["data"])
    user = report["user_color"]
    moves = report["moves"]

    created = 0
    for i, m in enumerate(moves):
        if m["color"] != user or m["class"] not in ("mistake", "blunder") or not m["best_uci"]:
            continue
        win_white_before = moves[i - 1]["win_after"] if i > 0 else 50.0
        win_before = win_white_before if user == "white" else 100 - win_white_before
        if win_before < MIN_WIN_BEFORE:
            continue

        board = chess.Board(m["fen_before"])
        try:
            infos = engine.raw_multi(board, DEPTH, multipv=4)
        except Exception:
            log.exception("multipv failed for %s ply %s", game_id, m["ply"])
            continue
        scored = []
        for info in infos:
            pv = info.get("pv")
            if not pv:
                continue
            w = win_pct(cp_of(info["score"]))
            scored.append((pv[0].uci(), w if user == "white" else 100 - w, pv))
        if not scored:
            continue
        best_uci, best_w, best_pv = max(scored, key=lambda s: s[1])
        accepted = sorted({u for u, w, _ in scored if w >= best_w - ACCEPT_MARGIN} | {best_uci})
        if m["uci"] in accepted:
            continue  # deeper search says the move was fine after all

        best_move = chess.Move.from_uci(best_uci)
        pid = f"{game_id}#{m['ply']}"
        with db.session() as c:
            cur = c.execute(
                """INSERT OR IGNORE INTO mistake_puzzles
                   (id, game_id, ply, fen, played_uci, played_san, best_uci, best_san, accepted,
                    line_san, drop_pct, phase, tags)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (pid, game_id, m["ply"], m["fen_before"], m["uci"], m["san"], best_uci, board.san(best_move),
                 " ".join(accepted), board.variation_san(best_pv[:8]), m["drop"], m["phase"], " ".join(m["tags"])),
            )
            if cur.rowcount:
                reviews.add_item(c, "mistake", pid)
                created += 1

    with db.session() as c:
        c.execute("UPDATE games SET mistakes_extracted = 1 WHERE id = ?", (game_id,))
    return created
