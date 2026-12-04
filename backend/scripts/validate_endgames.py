"""Check every curriculum position against the tablebase: legal, <= 7 pieces, goal matches."""

from __future__ import annotations

import sys
import time

import chess
import httpx

from app import config
from app.endgame_lessons import LESSONS

GOOD = {"win": {"win"}, "draw": {"draw", "cursed-win", "blessed-loss"}}


def main() -> int:
    bad = 0
    with httpx.Client(headers={"User-Agent": config.HTTP_USER_AGENT}, timeout=60) as c:
        for lesson in LESSONS:
            b = chess.Board(lesson["fen"])
            status = b.status()
            if status != chess.STATUS_VALID:
                print(f"INVALID {lesson['id']}: {status!r}")
                bad += 1
                continue
            r = c.get("https://tablebase.lichess.ovh/standard", params={"fen": lesson["fen"]}).json()
            ok = r["category"] in GOOD[lesson["goal"]]
            print(f"{'OK ' if ok else 'BAD'} {lesson['id']:15} goal={lesson['goal']:4} tb={r['category']:12} dtm={r.get('dtm')}")
            bad += 0 if ok else 1
            time.sleep(0.5)
    print("all good" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
