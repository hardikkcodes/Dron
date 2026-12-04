"""Glicko-2 rating update for a single game (Glickman, 2012)."""

from __future__ import annotations

import math
from dataclasses import dataclass

SCALE = 173.7178
TAU = 0.5
DEFAULT_RATING = 1500.0
DEFAULT_RD = 350.0
DEFAULT_VOL = 0.06
MIN_RD = 45.0  # never get fully "certain": keeps ratings responsive to improvement


@dataclass
class Rating:
    rating: float = DEFAULT_RATING
    rd: float = DEFAULT_RD
    vol: float = DEFAULT_VOL


def _g(phi: float) -> float:
    return 1 / math.sqrt(1 + 3 * phi**2 / math.pi**2)


def expected(player: Rating, opp_rating: float, opp_rd: float) -> float:
    mu, mu_j, phi_j = (player.rating - 1500) / SCALE, (opp_rating - 1500) / SCALE, opp_rd / SCALE
    return 1 / (1 + math.exp(-_g(phi_j) * (mu - mu_j)))


def update(player: Rating, opp_rating: float, opp_rd: float, score: float) -> Rating:
    mu = (player.rating - 1500) / SCALE
    phi = player.rd / SCALE
    mu_j = (opp_rating - 1500) / SCALE
    phi_j = opp_rd / SCALE
    g = _g(phi_j)
    e = 1 / (1 + math.exp(-g * (mu - mu_j)))
    v = 1 / (g**2 * e * (1 - e))
    delta = v * g * (score - e)

    # Volatility (Illinois algorithm).
    a = math.log(player.vol**2)

    def f(x: float) -> float:
        ex = math.exp(x)
        return ex * (delta**2 - phi**2 - v - ex) / (2 * (phi**2 + v + ex) ** 2) - (x - a) / TAU**2

    A = a
    if delta**2 > phi**2 + v:
        B = math.log(delta**2 - phi**2 - v)
    else:
        k = 1
        while f(a - k * TAU) < 0:
            k += 1
        B = a - k * TAU
    fA, fB = f(A), f(B)
    while abs(B - A) > 1e-6:
        C = A + (A - B) * fA / (fB - fA)
        fC = f(C)
        if fC * fB <= 0:
            A, fA = B, fB
        else:
            fA /= 2
        B, fB = C, fC
    vol = math.exp(A / 2)

    phi_star = math.sqrt(phi**2 + vol**2)
    phi_new = 1 / math.sqrt(1 / phi_star**2 + 1 / v)
    mu_new = mu + phi_new**2 * g * (score - e)
    return Rating(
        rating=mu_new * SCALE + 1500,
        rd=max(MIN_RD, phi_new * SCALE),
        vol=vol,
    )
