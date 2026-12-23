"""Board features for the learned evaluation. Always computed from the side to move's point of view."""
from __future__ import annotations
import numpy as np
from .rules import State, N, WIN, tuz_owner

NAMES = [
    "kazan_diff", "my_kazan_to_win", "opp_kazan_to_win", "my_stones", "opp_stones",
    "my_mobility", "opp_mobility", "my_tuz", "opp_tuz", "my_tuz_pos", "opp_tuz_pos",
    "my_capture_threat", "opp_capture_threat", "my_tuz_threat", "opp_tuz_threat",
    "my_big_holes", "opp_big_holes", "my_empty", "opp_empty", "my_odd_targets", "opp_odd_targets",
]
DIM = len(NAMES)


def _threats(s: State, p: int):
    """Best immediate capture and whether a tuz can be made, for player p (simulated sowing)."""
    best, tuz = 0, 0
    for h in range(N):
        i = p * N + h
        n = s.holes[i]
        if n == 0 or tuz_owner(s, i) != -1:
            continue
        last = (i + 1) % 18 if n == 1 else (i + n - 1) % 18
        if last // N == p:
            continue
        # count stones that end in last hole (laps add one per pass)
        laps = 0 if n == 1 else (n - 1) // 18
        c = s.holes[last] + 1 + laps
        if c % 2 == 0:
            best = max(best, c)
        elif c == 3 and s.tuz[p] == -1 and last % N != N - 1:
            tuz = 1
    return best, tuz


def features(s: State) -> np.ndarray:
    p = s.to_move if s.to_move in (0, 1) else 0
    q = 1 - p
    my = s.holes[p * N:p * N + N]
    op = s.holes[q * N:q * N + N]
    mc, mt = _threats(s, p)
    oc, ot = _threats(s, q)
    f = [
        (s.kazan[p] - s.kazan[q]) / 20.0,
        (WIN - s.kazan[p]) / WIN,
        (WIN - s.kazan[q]) / WIN,
        sum(my) / 81.0,
        sum(op) / 81.0,
        sum(1 for x in my if x > 0) / 9.0,
        sum(1 for x in op if x > 0) / 9.0,
        1.0 if s.tuz[p] != -1 else 0.0,
        1.0 if s.tuz[q] != -1 else 0.0,
        (s.tuz[p] % N) / 8.0 if s.tuz[p] != -1 else 0.0,
        (s.tuz[q] % N) / 8.0 if s.tuz[q] != -1 else 0.0,
        mc / 20.0,
        oc / 20.0,
        float(mt),
        float(ot),
        sum(1 for x in my if x >= 12) / 9.0,
        sum(1 for x in op if x >= 12) / 9.0,
        sum(1 for x in my if x == 0) / 9.0,
        sum(1 for x in op if x == 0) / 9.0,
        sum(1 for x in op if x % 2 == 1) / 9.0,
        sum(1 for x in my if x % 2 == 1) / 9.0,
    ]
    return np.asarray(f, dtype=np.float64)
