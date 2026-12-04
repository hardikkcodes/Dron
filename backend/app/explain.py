"""Explain any move: why the best move is best, or why yours wasn't.

All chess facts come from Stockfish (evaluations, best line, the refutation, material swings, mates).
The coach voice (local AI or template) only turns those facts into sentences.
"""

from __future__ import annotations

import chess
import chess.engine

from . import coach_voice
from .analysis import cp_of, win_pct
from .engine import engine

VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
PIECE = {chess.PAWN: "pawn", chess.KNIGHT: "knight", chess.BISHOP: "bishop", chess.ROOK: "rook", chess.QUEEN: "queen", chess.KING: "king"}


def _material(b: chess.Board, color: bool) -> int:
    return sum(VALUES[p.piece_type] for p in b.piece_map().values() if p.color == color) - \
        sum(VALUES[p.piece_type] for p in b.piece_map().values() if p.color != color)


def _line(board: chess.Board, pv: list[chess.Move], n: int = 6) -> str:
    return board.variation_san(pv[:n]) if pv else ""


def _score_text(score: chess.engine.PovScore, color: bool) -> str:
    s = score.pov(color)
    if s.is_mate():
        m = s.mate()
        return f"mate in {abs(m)} for {'you' if m > 0 else 'your opponent'}"
    cp = s.score()
    return f"{cp / 100:+.1f} (from your side)"


def _after(board: chess.Board, pv: list[chess.Move], color: bool, n: int = 6) -> tuple[int, bool]:
    """Material swing for `color` along the first n plies, and whether it ends in mate."""
    b = board.copy()
    start = _material(b, color)
    for mv in pv[:n]:
        b.push(mv)
    return _material(b, color) - start, b.is_checkmate()


def _threats(board: chess.Board, move: chess.Move) -> list[str]:
    """Simple, verifiable facts about what the move itself does."""
    facts = []
    b = board.copy()
    piece = b.piece_at(move.from_square)
    captured = b.piece_at(move.to_square)
    if captured:
        facts.append(f"it captures a {PIECE[captured.piece_type]}")
    gives_check = b.gives_check(move)
    b.push(move)
    if gives_check:
        facts.append("it gives check")
    if piece:
        attacked = [b.piece_at(s) for s in b.attacks(move.to_square)]
        targets = [p for p in attacked if p and p.color != piece.color and (VALUES[p.piece_type] >= 3 or p.piece_type == chess.KING)]
        if len(targets) >= 2:
            facts.append("it attacks two pieces at once (" + " and ".join(PIECE[t.piece_type] for t in targets[:2]) + ")")
    return facts


def explain(fen: str, move_uci: str, themes: list[str] | None = None) -> dict:
    board = chess.Board(fen)
    color = board.turn
    move = chess.Move.from_uci(move_uci)
    if move not in board.legal_moves:
        raise ValueError("Illegal move")
    san = board.san(move)

    root = engine.raw_multi(board, 16, multipv=2, max_time=2.5)
    best_pv = root[0].get("pv") or []
    best = best_pv[0] if best_pv else move
    best_san = board.san(best)
    best_cp = cp_of(root[0]["score"])
    second = root[1] if len(root) > 1 and root[1].get("pv") else None

    after = board.copy()
    after.push(move)
    if after.is_checkmate():
        return _finish(fen, san, "best", f"{san} is checkmate.", {"best_san": san, "line": san})
    info = engine.raw(after, 16, max_time=2.0)
    reply_pv = info.get("pv") or []
    played_cp = cp_of(info["score"])

    mine = lambda cp: win_pct(cp) if color == chess.WHITE else 100 - win_pct(cp)  # noqa: E731
    drop = mine(best_cp) - mine(played_cp)
    is_best = move == best or drop < 3
    facts = _threats(board, move)

    if is_best:
        swing, mates = _after(board, best_pv if move == best else [move] + reply_pv, color)
        line = _line(board, best_pv if move == best else [move] + reply_pv)
        parts = []
        if mates:
            parts.append("the line ends in checkmate")
        elif swing > 0:
            parts.append(f"you come out {swing} point{'s' if swing != 1 else ''} of material ahead")
        if facts:
            parts.insert(0, ", ".join(facts))
        alt = ""
        if second is not None:
            sb = board.san(second["pv"][0])
            gap = mine(best_cp) - mine(cp_of(second["score"]))
            if gap >= 5:
                alt = f" The next best try, {sb}, gives up about {gap:.0f}% of your winning chances."
        theme_txt = f" Theme: {', '.join(themes)}." if themes else ""
        fallback = (f"{san} is the strongest move: " + ("; ".join(parts) if parts else "it keeps the initiative")
                    + f". Main line: {line}.{alt}{theme_txt}")
        facts_txt = (f"Move {san} is the engine's best move. Facts: {'; '.join(parts) or 'keeps the advantage'}. "
                     f"Evaluation after it: {_score_text(root[0]['score'], color)}. Main line: {line}.{alt}"
                     + (f" Puzzle themes: {', '.join(themes)}." if themes else ""))
        return _finish(fen, san, "best", fallback, {"best_san": best_san, "line": line}, facts_txt)

    # Not the best move: show the refutation.
    swing, mates = _after(after, reply_pv, color, n=5)
    refute = _line(after, reply_pv, 5)
    reply_san = after.san(reply_pv[0]) if reply_pv else ""
    bad = []
    if mates:
        bad.append(f"it allows checkmate ({refute})")
    elif swing < 0:
        bad.append(f"after {reply_san} you lose {abs(swing)} point{'s' if swing != -1 else ''} of material")
    verdict = "mistake" if drop >= 10 else "inaccuracy" if drop >= 5 else "ok"
    best_line = _line(board, best_pv)
    fallback = (f"{san} isn't best — " + ("; ".join(bad) if bad else f"it lets your opponent reply {reply_san}")
                + f" (refutation: {refute}). {best_san} was stronger: {best_line}.")
    facts_txt = (f"The student played {san}. Facts: {'; '.join(bad) or 'it lets the opponent equalize'}. "
                 f"Opponent's best reply line: {refute}. Winning chances lost: {drop:.0f}%. "
                 f"Best move was {best_san}, line: {best_line}.")
    return _finish(fen, san, verdict, fallback, {"best_san": best_san, "line": best_line, "refutation": refute}, facts_txt)


def _finish(fen: str, san: str, verdict: str, fallback: str, extra: dict, facts: str | None = None) -> dict:
    if facts is None:
        out = {"text": fallback, "source": "coach"}
    else:
        prompt = ("FACTS (from the chess engine — the only truth):\n- " + facts.replace(". ", ".\n- ")
                  + "\n\nTASK: In 2-3 short sentences, tell the student why, using ONLY the facts above. "
                    "Name the move they played and the concrete consequence. "
                    "Do not mention any move that is not written in the facts.")
        out = coach_voice.generate(prompt, fallback, cache_key=f"explain:{fen}:{san}", max_tokens=160)
    return {"move": san, "verdict": verdict, **extra, **out}
