"""Check the Phase 7b teaching content and generators.

Usage (from backend/):  .venv\\Scripts\\python -m scripts.validate_teaching

* every Learn entry belongs to a unit that uses the seven-step path;
* every quiz has a valid answer index and an explanation;
* worked examples can be generated for every unit (needs the puzzle database);
* the loose-piece finder agrees with hand-checked positions;
* hints point at squares that exist and at the solver's own piece.
"""

from __future__ import annotations

import sys

import chess

from app import teaching, teaching_content
from app.curriculum import UNIT_BY_ID

CASES = [
    # (fen, expected loose pieces) — hand-checked
    ("4k3/8/8/3n4/8/2B5/8/4K3 w - - 0 1", ["c3"]),                # the knight on d5 attacks the undefended bishop
    ("4k3/8/8/3n4/4P3/8/8/4K3 w - - 0 1", ["d5"]),                # pawn attacks an undefended knight
    ("4k3/2p5/3n4/4P3/8/8/8/4K3 w - - 0 1", ["d6"]),              # knight defended by a pawn, but attacked by a cheaper pawn
    ("4k3/8/8/8/8/8/3r4/3QK3 w - - 0 1", ["d1", "d2"]),           # undefended rook; queen attacked by a cheaper rook
    ("4k3/8/8/8/1n6/3B4/4K3/8 w - - 0 1", []),                    # bishop defended by the king, attacked by a knight (equal value)
]


def main() -> int:
    errors = 0
    for uid, spec in teaching_content.LEARN.items():
        u = UNIT_BY_ID.get(uid)
        if not u or not teaching.applies(u):
            print(f"FAIL {uid}: not a seven-step unit")
            errors += 1
            continue
        for card in spec["cards"]:
            q = card.get("quiz")
            if q and not (0 <= q["answer"] < len(q["options"]) and q["explain"]):
                print(f"FAIL {uid}: bad quiz '{q['q'][:40]}'")
                errors += 1
        ex = teaching_content.examples(uid)
        if not ex:
            print(f"WARN {uid}: no worked examples (is the puzzle database imported?)")
        else:
            for e in ex:
                chess.Board(e["fen"])  # parses
        print(f"ok   {uid}: {len(spec['cards'])} cards, {len(ex)} examples")

    cases = CASES
    for fen, want in cases:
        got = teaching.loose_pieces(chess.Board(fen))
        if got != sorted(want):
            print(f"FAIL loose {fen}: got {got}, want {want}")
            errors += 1
    print(f"ok   loose-piece finder: {len(cases)} cases")

    for uid in ("f_fork", "f_hanging", "l2_pins"):
        try:
            g = teaching.guided_next(uid)
        except LookupError:
            print(f"WARN {uid}: no guided puzzles")
            continue
        b = chess.Board(g["puzzle"]["fen"])
        b.push(chess.Move.from_uci(g["puzzle"]["moves"][0]))
        piece = b.piece_at(chess.parse_square(g["hints"]["piece"]))
        if not piece or piece.color != b.turn:
            print(f"FAIL {uid}: hint piece {g['hints']['piece']} isn't the solver's")
            errors += 1
    print("ok   hints")
    print("All good." if not errors else f"{errors} problem(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
