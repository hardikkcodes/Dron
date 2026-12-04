"""FSRS (Free Spaced Repetition Scheduler) v4.5 — the algorithm behind modern Anki.

Each review item has a stability S (days until recall probability drops to 90%)
and a difficulty D (1..10). After each review we update both and schedule the
next review when predicted recall falls to DESIRED_RETENTION.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

W = [0.4872, 1.4003, 3.7145, 13.8206, 5.1618, 1.2298, 0.8975, 0.031, 1.6474, 0.1367,
     1.0461, 2.1072, 0.0793, 0.3246, 1.587, 0.2272, 2.8755]
DECAY = -0.5
FACTOR = 19 / 81
DESIRED_RETENTION = 0.9
MAX_INTERVAL_DAYS = 365
RELEARN_SECONDS = 10 * 60  # a failed item comes back in 10 minutes
DAY = 86_400

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4


@dataclass
class Card:
    stability: float | None = None  # None = never reviewed
    difficulty: float | None = None
    last_review: int | None = None
    reps: int = 0
    lapses: int = 0


def _clamp_d(d: float) -> float:
    return min(10.0, max(1.0, d))


def _init_difficulty(g: int) -> float:
    return _clamp_d(W[4] - (g - 3) * W[5])


def retrievability(elapsed_days: float, s: float) -> float:
    return (1 + FACTOR * elapsed_days / s) ** DECAY


def interval_days(s: float) -> int:
    days = s / FACTOR * (DESIRED_RETENTION ** (1 / DECAY) - 1)
    return int(min(MAX_INTERVAL_DAYS, max(1, round(days))))


def review(card: Card, grade: int, now: int | None = None) -> tuple[Card, int]:
    """Apply a review; returns (updated card, due timestamp)."""
    now = now or int(time.time())
    if card.stability is None or card.difficulty is None or card.last_review is None:
        s = W[grade - 1]
        d = _init_difficulty(grade)
    else:
        elapsed = max(0.0, (now - card.last_review) / DAY)
        r = retrievability(elapsed, card.stability)
        d0 = card.difficulty
        d = _clamp_d(W[7] * _init_difficulty(3) + (1 - W[7]) * (d0 - W[6] * (grade - 3)))
        if grade == AGAIN:
            s = W[11] * d0 ** -W[12] * ((card.stability + 1) ** W[13] - 1) * math.exp(W[14] * (1 - r))
            s = min(s, card.stability)
        else:
            hard = W[15] if grade == HARD else 1.0
            easy = W[16] if grade == EASY else 1.0
            s = card.stability * (
                math.exp(W[8]) * (11 - d0) * card.stability ** -W[9] * (math.exp(W[10] * (1 - r)) - 1) * hard * easy + 1
            )
    new = Card(
        stability=max(0.1, s),
        difficulty=d,
        last_review=now,
        reps=card.reps + 1,
        lapses=card.lapses + (1 if grade == AGAIN and card.reps > 0 else 0),
    )
    due = now + RELEARN_SECONDS if grade == AGAIN else now + interval_days(new.stability) * DAY
    return new, due


def grade_for(solved: bool, time_ms: int | None) -> int:
    """Map a puzzle result to an FSRS grade."""
    if not solved:
        return AGAIN
    if time_ms is not None and time_ms < 8_000:
        return EASY
    if time_ms is not None and time_ms > 60_000:
        return HARD
    return GOOD
