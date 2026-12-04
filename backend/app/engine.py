"""Thin, thread-safe wrapper around a single Stockfish process."""

from __future__ import annotations

import threading
from dataclasses import dataclass

import chess
import chess.engine

from . import config


@dataclass
class Line:
    move_uci: str
    move_san: str
    score_cp: int | None  # centipawns from White's point of view
    mate: int | None  # moves to mate from White's point of view (+ = White mates)
    pv_san: str


@dataclass
class Analysis:
    fen: str
    depth: int
    lines: list[Line]


class Engine:
    """One Stockfish process shared by the app; calls are serialized with a lock."""

    def __init__(self, threads: int | None = None, hash_mb: int | None = None) -> None:
        self._engine: chess.engine.SimpleEngine | None = None
        self._lock = threading.Lock()
        self.path: str | None = None
        self.name: str | None = None
        self._threads = threads or config.ENGINE_THREADS
        self._hash = hash_mb or config.ENGINE_HASH_MB

    def start(self) -> None:
        self.path = config.find_stockfish()
        self._engine = chess.engine.SimpleEngine.popen_uci(self.path)
        self._engine.configure({"Threads": self._threads, "Hash": self._hash})
        self.name = self._engine.id.get("name")

    def stop(self) -> None:
        if self._engine is not None:
            self._engine.quit()
            self._engine = None

    # Depth limits alone can explode in some endgames; every search also gets a time cap.
    def raw(self, board: chess.Board, depth: int, max_time: float = 1.5) -> chess.engine.InfoDict:
        """Single-PV analysis returning python-chess's raw info (for batch work)."""
        if self._engine is None:
            raise RuntimeError("Engine not started")
        with self._lock:
            return self._engine.analyse(board, chess.engine.Limit(depth=depth, time=max_time))

    def raw_multi(self, board: chess.Board, depth: int, multipv: int, max_time: float = 3.0) -> list[chess.engine.InfoDict]:
        if self._engine is None:
            raise RuntimeError("Engine not started")
        with self._lock:
            return self._engine.analyse(board, chess.engine.Limit(depth=depth, time=max_time), multipv=multipv)

    def bot_move(self, board: chess.Board, rating: int) -> chess.Move:
        """A move at roughly the given playing strength.

        >= Stockfish's minimum UCI_Elo: its built-in strength limiter.
        Below that: shallow multi-PV search, then pick among the top moves with a
        temperature that grows as the rating drops (more human-looking errors).
        """
        if self._engine is None:
            raise RuntimeError("Engine not started")
        opt = self._engine.options.get("UCI_Elo")
        elo_min = int(opt.min) if opt and opt.min is not None else 1320
        elo_max = int(opt.max) if opt and opt.max is not None else 3190
        with self._lock:
            if rating >= elo_min:
                self._engine.configure({"UCI_LimitStrength": True, "UCI_Elo": min(elo_max, int(rating))})
                return self._engine.play(board, chess.engine.Limit(time=0.25)).move
            self._engine.configure({"UCI_LimitStrength": False})
            depth = 1 if rating < 700 else 2 if rating < 1000 else 4
            infos = self._engine.analyse(board, chess.engine.Limit(depth=depth, time=1.0), multipv=6)
        return _humanish_pick(board, infos, rating, elo_min)

    def analyse(self, fen: str, depth: int = 18, multipv: int = 3) -> Analysis:
        if self._engine is None:
            raise RuntimeError("Engine not started")

        board = chess.Board(fen)  # raises ValueError on an invalid FEN
        if board.is_game_over():
            return Analysis(fen=board.fen(), depth=0, lines=[])

        depth = max(1, min(depth, config.MAX_DEPTH))
        with self._lock:
            infos = self._engine.analyse(board, chess.engine.Limit(depth=depth, time=6.0), multipv=multipv)

        lines: list[Line] = []
        for info in infos:
            pv = info.get("pv") or []
            if not pv:
                continue
            score = info["score"].white()
            lines.append(
                Line(
                    move_uci=pv[0].uci(),
                    move_san=board.san(pv[0]),
                    score_cp=score.score(),
                    mate=score.mate(),
                    pv_san=board.variation_san(pv[:12]),
                )
            )

        reached = max((info.get("depth", 0) for info in infos), default=0)
        return Analysis(fen=board.fen(), depth=reached, lines=lines)


def _humanish_pick(board: chess.Board, infos: list, rating: int, elo_min: int) -> chess.Move:
    import math
    import random

    options = []
    for info in infos:
        pv = info.get("pv")
        if not pv:
            continue
        cp = info["score"].pov(board.turn).score(mate_score=10_000)
        cp = max(-1000, min(1000, cp))
        win = 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)
        options.append((pv[0], win))
    if not options:
        return next(iter(board.legal_moves))
    best = max(w for _, w in options)
    temp = 3 + (elo_min - rating) / 30  # ~3 near 1300, ~25 at 600
    weights = [math.exp((w - best) / max(1.0, temp)) for _, w in options]
    return random.choices([m for m, _ in options], weights=weights)[0]


engine = Engine()  # interactive: board eval, puzzles
batch_engine = Engine()  # background game analysis, so it never blocks the UI
play_engine = Engine(threads=1, hash_mb=64)  # your sparring opponent (strength-limited)
