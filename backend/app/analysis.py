"""Full-game analysis: per-move evals, classifications, accuracy, phases, critical moments.

Formulas follow Lichess (win% from centipawns, accuracy from win% drop) so numbers
feel familiar. Motif tags are simple, transparent heuristics — good enough to link
mistakes to puzzle themes; they'll get smarter in later phases.
"""

from __future__ import annotations

import io
import math
import statistics
from typing import Callable

import chess
import chess.engine
import chess.pgn

from . import config
from .engine import Engine
from .themes import THEME_NAMES

PIECE_VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}

# Motif tag -> Lichess puzzle theme to train it.
TAG_THEME = {
    "missed_mate": "mate",
    "allowed_mate": "mate",
    "hanging_piece": "hangingPiece",
    "missed_fork": "fork",
    "missed_material": "advantage",
    "missed_check": "kingsideAttack",
}
TAG_LABEL = {
    "missed_mate": "Missed a forced mate",
    "allowed_mate": "Allowed a forced mate",
    "hanging_piece": "Left a piece hanging",
    "missed_fork": "Missed a fork",
    "missed_material": "Missed winning material",
    "missed_check": "Missed a strong check",
}


# ------------------------------------------------------------------ math

def cp_of(score: chess.engine.PovScore) -> int:
    """White-POV centipawns, mates mapped to ±10000-ish, then used clamped."""
    return score.white().score(mate_score=10_000)


def win_pct(cp: int) -> float:
    cp = max(-1000, min(1000, cp))
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def move_accuracy(drop: float) -> float:
    return max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * max(0.0, drop)) - 3.1669))


def classify(drop: float) -> str | None:
    if drop >= 15:
        return "blunder"
    if drop >= 10:
        return "mistake"
    if drop >= 5:
        return "inaccuracy"
    return None


def game_accuracy(win_white: list[float], accs: list[float], movers: list[bool], color: bool) -> float | None:
    """Lichess-style: average of volatility-weighted mean and harmonic mean."""
    n = len(accs)
    if n == 0:
        return None
    window = max(2, min(8, n // 10))
    weights: list[float] = []
    for i in range(n):
        lo = max(0, min(i, len(win_white) - window))
        seg = win_white[lo:lo + window]
        sd = statistics.pstdev(seg) if len(seg) > 1 else 0.0
        weights.append(max(0.5, min(12.0, sd)))
    mine = [(a, w) for a, w, m in zip(accs, weights, movers) if m == color]
    if not mine:
        return None
    weighted = sum(a * w for a, w in mine) / sum(w for _, w in mine)
    harmonic = len(mine) / sum(1 / max(a, 1.0) for a, _ in mine)
    return round((weighted + harmonic) / 2, 1)


# ----------------------------------------------------------------- phases

def phase_of(board: chess.Board) -> str:
    pieces = sum(
        len(board.pieces(pt, c)) for pt in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN) for c in chess.COLORS
    )
    queens = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))
    if pieces <= 6 or (pieces <= 8 and queens == 0):
        return "endgame"
    if board.fullmove_number <= 12 and pieces >= 12:
        return "opening"
    return "middlegame"


# ------------------------------------------------------------------ motifs

def _attacked_valuables(board: chess.Board, sq: chess.Square) -> list[chess.Square]:
    """Enemy pieces (value >= 3, or the king) attacked by the piece on sq."""
    piece = board.piece_at(sq)
    if piece is None:
        return []
    out = []
    for t in board.attacks(sq):
        target = board.piece_at(t)
        if target and target.color != piece.color and (target.piece_type == chess.KING or PIECE_VALUE[target.piece_type] >= 3):
            out.append(t)
    return out


def motif_tags(before: chess.Board, played: chess.Move, best: chess.Move | None,
               cp_before: int, cp_after: int, opp_best: chess.Move | None, mover: bool) -> list[str]:
    tags: list[str] = []
    sign = 1 if mover == chess.WHITE else -1
    mate_now = sign * cp_before >= 9_000
    mate_against_after = sign * cp_after <= -9_000

    if mate_now and sign * cp_after < 9_000:
        tags.append("missed_mate")
    if mate_against_after and sign * cp_before > -9_000:
        tags.append("allowed_mate")

    # Hanging piece: opponent's best reply wins a piece of value >= 3 cleanly.
    after = before.copy()
    after.push(played)
    if opp_best is not None and after.is_capture(opp_best) and not after.is_en_passant(opp_best):
        victim = after.piece_at(opp_best.to_square)
        attacker = after.piece_at(opp_best.from_square)
        if victim and attacker and PIECE_VALUE[victim.piece_type] >= 3:
            defended = after.is_attacked_by(mover, opp_best.to_square)
            gain = PIECE_VALUE[victim.piece_type] - (PIECE_VALUE[attacker.piece_type] if defended else 0)
            if gain >= 2:
                tags.append("hanging_piece")

    if best is not None and best != played:
        b = before.copy()
        is_capture = b.is_capture(best)
        victim = b.piece_at(best.to_square)
        gives_check = b.gives_check(best)
        b.push(best)
        if len(_attacked_valuables(b, best.to_square)) >= 2 and not b.is_attacked_by(not mover, best.to_square):
            tags.append("missed_fork")
        elif is_capture and victim and PIECE_VALUE[victim.piece_type] >= 3:
            tags.append("missed_material")
        elif gives_check and "missed_mate" not in tags:
            tags.append("missed_check")
    return tags


# ---------------------------------------------------------------- main API

def analyze_pgn(pgn: str, user_color: str, engine: Engine,
                progress: Callable[[int, int], None] | None = None,
                depth: int | None = None) -> dict:
    depth = depth or config.ANALYSIS_DEPTH
    game = chess.pgn.read_game(io.StringIO(pgn))
    if game is None:
        raise ValueError("Could not parse PGN")
    user = chess.WHITE if user_color == "white" else chess.BLACK

    board = game.board()
    start_fen = board.fen()
    boards = [board.copy()]
    moves = list(game.mainline_moves())
    for m in moves:
        board.push(m)
        boards.append(board.copy())

    # Evaluate every position (n moves -> n+1 positions).
    infos: list[dict] = []
    total = len(boards)
    for i, b in enumerate(boards):
        if b.is_game_over():
            outcome = b.outcome()
            if outcome and outcome.winner is not None:
                cp = 10_000 if outcome.winner == chess.WHITE else -10_000
            else:
                cp = 0
            infos.append({"cp": cp, "best": None, "pv": []})
        else:
            info = engine.raw(b, depth)
            pv = info.get("pv") or []
            infos.append({"cp": cp_of(info["score"]), "best": pv[0] if pv else None, "pv": pv})
        if progress:
            progress(i + 1, total)

    win_white = [win_pct(x["cp"]) for x in infos]

    move_rows: list[dict] = []
    accs: list[float] = []
    movers: list[bool] = []
    for i, m in enumerate(moves):
        before = boards[i]
        mover = before.turn
        cp_b, cp_a = infos[i]["cp"], infos[i + 1]["cp"]
        wb = win_white[i] if mover == chess.WHITE else 100 - win_white[i]
        wa = win_white[i + 1] if mover == chess.WHITE else 100 - win_white[i + 1]
        drop = max(0.0, wb - wa)
        best = infos[i]["best"]
        cls = None if best == m else classify(drop)
        tags = motif_tags(before, m, best, cp_b, cp_a, infos[i + 1]["best"], mover)
        if "missed_mate" in tags and cls in (None, "inaccuracy"):
            cls = "mistake"
        if cls is None:
            tags = []
        acc = move_accuracy(drop)
        accs.append(acc)
        movers.append(mover)
        move_rows.append({
            "ply": i + 1,
            "color": "white" if mover == chess.WHITE else "black",
            "san": before.san(m),
            "uci": m.uci(),
            "fen_before": before.fen(),
            "fen_after": boards[i + 1].fen(),
            "cp_after": max(-10_000, min(10_000, cp_a)),
            "win_after": round(win_white[i + 1], 1),
            "best_uci": best.uci() if best else None,
            "best_san": before.san(best) if best else None,
            "best_pv": before.variation_san(infos[i]["pv"][:8]) if infos[i]["pv"] else "",
            "drop": round(drop, 1),
            "accuracy": round(acc, 1),
            "class": cls,
            "tags": tags,
            "phase": phase_of(before),
        })

    # Per-side summaries.
    def side_summary(color: bool) -> dict:
        rows = [r for r in move_rows if (r["color"] == "white") == (color == chess.WHITE)]
        counts = {k: sum(1 for r in rows if r["class"] == k) for k in ("inaccuracy", "mistake", "blunder")}
        return {"accuracy": game_accuracy(win_white, accs, movers, color), **counts}

    phases: dict[str, dict] = {}
    for ph in ("opening", "middlegame", "endgame"):
        rows = [r for r in move_rows if r["phase"] == ph and (r["color"] == "white") == (user == chess.WHITE)]
        if rows:
            phases[ph] = {
                "moves": len(rows),
                "accuracy": round(statistics.fmean(r["accuracy"] for r in rows), 1),
                "mistakes": sum(1 for r in rows if r["class"] in ("mistake", "blunder")),
            }

    user_color_name = "white" if user == chess.WHITE else "black"
    critical = sorted(
        (r for r in move_rows if r["color"] == user_color_name and r["class"] in ("mistake", "blunder")),
        key=lambda r: r["drop"], reverse=True,
    )[:5]
    critical_ids = [r["ply"] for r in sorted(critical, key=lambda r: r["ply"])]

    # Themes to train, from motif tags on the user's mistakes.
    theme_counts: dict[str, int] = {}
    for r in move_rows:
        if r["color"] == user_color_name:
            for t in r["tags"]:
                theme = TAG_THEME.get(t)
                if theme:
                    theme_counts[theme] = theme_counts.get(theme, 0) + 1
    train = sorted(theme_counts, key=theme_counts.get, reverse=True)

    report = {
        "start_fen": start_fen,
        "user_color": user_color_name,
        "depth": depth,
        "moves": move_rows,
        "white": side_summary(chess.WHITE),
        "black": side_summary(chess.BLACK),
        "phases": phases,
        "critical_plies": critical_ids,
        "train_themes": train,
        "lessons": lessons(move_rows, phases, user_color_name, critical),
    }
    return report


def lessons(moves: list[dict], phases: dict, color: str, critical: list[dict]) -> list[str]:
    """Plain-language takeaways (templated; the local LLM will enrich these in Phase 5)."""
    out: list[str] = []
    if phases:
        worst = min(phases.items(), key=lambda kv: kv[1]["accuracy"])
        best = max(phases.items(), key=lambda kv: kv[1]["accuracy"])
        if worst[0] != best[0] and best[1]["accuracy"] - worst[1]["accuracy"] >= 8:
            out.append(
                f"Your {worst[0]} was the weak spot ({worst[1]['accuracy']}% accuracy vs "
                f"{best[1]['accuracy']}% in the {best[0]})."
            )
    tag_counts: dict[str, int] = {}
    for r in moves:
        if r["color"] == color:
            for t in r["tags"]:
                tag_counts[t] = tag_counts.get(t, 0) + 1
    for tag, n in sorted(tag_counts.items(), key=lambda kv: -kv[1])[:2]:
        theme = THEME_NAMES.get(TAG_THEME[tag], TAG_THEME[tag])
        out.append(f"{TAG_LABEL[tag]}{'' if n == 1 else f' ({n} times)'} — practice: {theme} puzzles.")
    if critical:
        worst = critical[0]
        move_no = (worst["ply"] + 1) // 2
        dots = "." if worst["color"] == "white" else "..."
        out.append(
            f"Biggest turning point: {move_no}{dots}{worst['san']} — {worst['best_san']} was stronger "
            f"(win chance dropped {worst['drop']:.0f}%)."
        )
    if not out:
        out.append("Clean game — no major mistakes found. Try a longer time control or a stronger opponent.")
    return out
