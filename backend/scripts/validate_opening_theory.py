r"""Check the opening theory: legal note keys, every move of every line explained, every line has idea + plan.

Usage (from backend/):  .venv\Scripts\python -m scripts.validate_opening_theory
"""

from __future__ import annotations

import sys

import chess

from app.curriculum import UNITS
from app.opening_theory import NOTES, UNIT_THEORY


def main() -> int:
    bad = 0
    for key in NOTES:
        b = chess.Board()
        try:
            for san in key.split():
                b.push_san(san)
        except ValueError as exc:
            print(f"BAD key '{key}': {exc}")
            bad += 1
    total = covered = 0
    for u in UNITS:
        if u["kind"] != "opening_course":
            continue
        th = UNIT_THEORY.get(u["id"])
        if not th:
            print(f"BAD {u['id']}: no theory")
            bad += 1
            continue
        for name, line in u["lines"].items():
            sans = line.split()
            missing = [i + 1 for i in range(len(sans)) if " ".join(sans[: i + 1]) not in NOTES]
            total += len(sans)
            covered += len(sans) - len(missing)
            lt = th["lines"].get(name)
            if not lt or not lt.get("idea") or not lt.get("plan"):
                print(f"BAD {u['id']} / {name}: missing idea or plan")
                bad += 1
            if missing:
                print(f"GAP {u['id']} / {name}: no note at plies {missing}")
                bad += 1
        extra = set(th["lines"]) - set(u["lines"])
        if extra:
            print(f"BAD {u['id']}: theory for unknown lines {extra}")
            bad += 1
    print(f"{len(NOTES)} notes; {covered}/{total} moves explained ({100 * covered // max(1, total)}%)")
    print("all good" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
