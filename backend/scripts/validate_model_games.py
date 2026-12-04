r"""Replay every model game: legal moves, the claimed finish, valid note plies and sparring points.

Usage (from backend/):  .venv\Scripts\python -m scripts.validate_model_games
"""

from __future__ import annotations

import sys

import chess
import chess.engine

from app import config
from app.model_games import MODEL_GAMES


def main() -> int:
    bad = 0
    eng = chess.engine.SimpleEngine.popen_uci(config.find_stockfish())
    for g in MODEL_GAMES:
        b = chess.Board()
        moves = g["moves"].split()
        try:
            for san in moves:
                b.push_san(san)
        except ValueError as exc:
            print(f"BAD {g['id']}: illegal at ply {len(b.move_stack) + 1}: {exc}")
            bad += 1
            continue
        side = chess.WHITE if g["side"] == "white" else chess.BLACK
        if g["finish"] == "mate":
            ok = b.is_checkmate() and b.turn != side
            verdict = "mate" if ok else "NOT mate"
        else:
            sc = eng.analyse(b, chess.engine.Limit(depth=18))["score"].pov(side).score(mate_score=10000)
            ok = sc is not None and sc >= 300
            verdict = f"eval {sc} for the attacker"
        if any(int(k) > len(moves) for k in g["notes"]) or not (0 < g["spar"] < len(moves)) or g["from_ply"] >= len(moves):
            ok = False
            verdict += " (bad note/spar/from_ply)"
        print(f"{'OK ' if ok else 'BAD'} {g['id']}: {len(moves)} plies, {verdict}")
        bad += 0 if ok else 1
    eng.quit()
    print("all good" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
