"""Glicko ratings (Glickman, 1999): a rating plus a rating deviation (RD) for uncertainty.

Used for learners and for the AI levels (proposal Tier 1, Bayesian methods). One game is one
rating period here, which suits an app where results arrive one at a time.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

Q = math.log(10) / 400


@dataclass
class Rating:
    r: float = 1000.0
    rd: float = 350.0


def g(rd: float) -> float:
    return 1 / math.sqrt(1 + 3 * Q * Q * rd * rd / math.pi ** 2)


def expected(a: Rating, b: Rating) -> float:
    """Probability that a beats b, allowing for b's uncertainty (Glickman's E)."""
    return 1 / (1 + 10 ** (-g(b.rd) * (a.r - b.r) / 400))


def predict(a: Rating, b: Rating) -> float:
    """Outcome probability for a vs b using both deviations (for log-loss evaluation)."""
    return 1 / (1 + 10 ** (-g(math.sqrt(a.rd ** 2 + b.rd ** 2)) * (a.r - b.r) / 400))


def update(a: Rating, b: Rating, score: float, c: float = 15.0, rd_min: float = 30.0) -> Rating:
    """New rating of a after one game against b (score 1, 0.5 or 0). c inflates RD between games."""
    rd = min(math.sqrt(a.rd ** 2 + c * c), 350.0)
    e = expected(Rating(a.r, rd), b)
    gb = g(b.rd)
    d2 = 1 / (Q * Q * gb * gb * e * (1 - e))
    denom = 1 / (rd * rd) + 1 / d2
    r = a.r + Q / denom * gb * (score - e)
    return Rating(r, max(math.sqrt(1 / denom), rd_min))


def elo_gap_for(p: float) -> float:
    """Rating difference at which the stronger side scores p."""
    return -400 * math.log10(1 / p - 1)
