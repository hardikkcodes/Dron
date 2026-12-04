"""Check every lesson line: legal SAN, and that traps really end in mate or win material."""

from __future__ import annotations

import sys

import chess
import chess.engine

from app import config
from app.lessons import LESSONS

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}


def material(b: chess.Board, color: bool) -> int:
    return sum(VALUES[p.piece_type] for p in b.piece_map().values() if p.color == color)


def main() -> int:
    eng = chess.engine.SimpleEngine.popen_uci(config.find_stockfish())
    bad = 0
    for lesson in LESSONS:
        for i, step in enumerate(lesson["steps"]):
            moves = step.get("moves")
            if not moves:
                if step.get("fen"):
                    ok = chess.Board(step["fen"]).is_valid()
                    print(f"{'OK ' if ok else 'BAD'} {lesson['id']}[{i}] fen valid={ok}")
                    bad += 0 if ok else 1
                continue
            b = chess.Board()
            try:
                for san in moves.split():
                    b.push_san(san)
            except ValueError as exc:
                print(f"BAD {lesson['id']}[{i}] illegal: {exc}")
                bad += 1
                continue
            if lesson["group"] == "traps" and step["type"] in ("walk", "play"):
                side = chess.WHITE if lesson["side"] == "white" else chess.BLACK
                info = eng.analyse(b, chess.engine.Limit(depth=16))
                score = info["score"].pov(side)
                swing = material(b, side) - material(b, not side)
                verdict = "mate" if b.is_checkmate() else f"eval {score} material {swing:+d}"
                need = -60 if lesson.get("goal") == "equal" else 200
                good = b.is_checkmate() and b.turn != side or (score.score(mate_score=10000) or 0) >= need
                print(f"{'OK ' if good else 'BAD'} {lesson['id']}[{i}] {step['type']}: {verdict}")
                bad += 0 if good else 1
            else:
                print(f"OK  {lesson['id']}[{i}] {step['type']} legal ({len(moves.split())} plies)")
    eng.quit()
    print("all good" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
