"""Engine-vs-engine matches with paired openings and alternating colours (evaluation plan T1)."""
from __future__ import annotations
import math
import random
from typing import Callable
from .rules import State, legal_moves, apply_move, is_over, result
from .search import Searcher


def play(eval_a: Callable, eval_b: Callable, depth: int, opening, a_first: bool, max_plies: int = 400) -> float:
    s = State()
    for h in opening:
        if h in legal_moves(s):
            s = apply_move(s, h)[0]
    while not is_over(s) and s.ply < max_plies:
        a_to_move = (s.to_move == 0) == a_first
        ev = eval_a if a_to_move else eval_b
        s = apply_move(s, Searcher(ev).search(s, depth).move)[0]
    r = result(s)
    if r is None:
        r = 1.0 if s.kazan[0] > s.kazan[1] else (0.0 if s.kazan[1] > s.kazan[0] else 0.5)
    return r if a_first else 1 - r


def match(eval_a, eval_b, n_pairs: int, depth: int, seed: int = 0) -> dict:
    rng = random.Random(seed)
    score = 0.0
    games = 0
    for _ in range(n_pairs):
        opening = [rng.randrange(9) for _ in range(4)]
        score += play(eval_a, eval_b, depth, opening, True)
        score += play(eval_a, eval_b, depth, opening, False)
        games += 2
    p = score / games
    se = math.sqrt(max(p * (1 - p), 1e-9) / games)
    elo = lambda x: -400 * math.log10(1 / min(max(x, 1e-3), 1 - 1e-3) - 1)
    z = (p - 0.5) / math.sqrt(0.25 / games)
    p_value = math.erfc(abs(z) / math.sqrt(2))
    return {"games": games, "score": p, "ci95": [p - 1.96 * se, p + 1.96 * se], "elo": elo(p),
            "elo_ci95": [elo(p - 1.96 * se), elo(p + 1.96 * se)], "p_value": p_value}
