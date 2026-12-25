"""Expectimax against a model of the learner (syllabus week 4; proposal Tier 2 'Bayesian methods / games').

Minimax assumes the opponent always finds the best reply. A beginner does not. Expectimax replaces the
opponent's min nodes by chance nodes: the opponent plays move m with probability

    P(m) ∝ exp(q(m) / T),   q(m) = the opponent's one-ply value of m (kazan gain + 6 per tuz),

the same noisy-softmax model of a human used for level control. T is the learner's temperature
(T → 0: a perfect one-ply player; large T: nearly random). T is fitted by maximum likelihood
from the learner's own moves (`fit_temperature`).

Used in two ways: as a stronger coach that sets traps a weak player is likely to fall into
(higher expected margin than minimax against such players), and to estimate a learner's T.
"""
from __future__ import annotations
import math
from typing import Callable, Dict, List, Sequence, Tuple
from .rules import State, legal_moves, apply_move, is_over
from .evaluation import hand

WIN = 1000.0


def one_ply_values(s: State) -> Dict[int, float]:
    """Opponent model's view: immediate gain of each legal move for the side to move."""
    p = s.to_move
    out = {}
    for m in legal_moves(s):
        t, mr = apply_move(s, m)
        out[m] = mr.captured + (6 if mr.tuz_made != -1 else 0)
    return out


def softmax_probs(values: Dict[int, float], T: float) -> Dict[int, float]:
    if T <= 1e-9:
        best = max(values.values())
        ms = [m for m, v in values.items() if v == best]
        return {m: (1 / len(ms) if m in ms else 0.0) for m in values}
    mx = max(values.values())
    w = {m: math.exp((v - mx) / T) for m, v in values.items()}
    z = sum(w.values())
    return {m: x / z for m, x in w.items()}


def _leaf(s: State, me: int, evaluate: Callable[[State], float]) -> float:
    if is_over(s):
        d = s.kazan[me] - s.kazan[1 - me]
        return WIN + d if d > 0 else (-WIN + d if d < 0 else 0.0)
    v = evaluate(s)                       # from the side to move
    return v if s.to_move == me else -v


def expectimax(s: State, depth: int, me: int, T: float, evaluate: Callable[[State], float] = hand) -> float:
    if depth == 0 or is_over(s):
        return _leaf(s, me, evaluate)
    if s.to_move == me:
        return max(expectimax(apply_move(s, m)[0], depth - 1, me, T, evaluate) for m in legal_moves(s))
    probs = softmax_probs(one_ply_values(s), T)
    return sum(p * expectimax(apply_move(s, m)[0], depth - 1, me, T, evaluate) for m, p in probs.items() if p > 0)


def best_move(s: State, depth: int, T: float, evaluate: Callable[[State], float] = hand) -> Tuple[int, Dict[int, float]]:
    me = s.to_move
    scores = {m: expectimax(apply_move(s, m)[0], depth - 1, me, T, evaluate) for m in legal_moves(s)}
    return max(scores, key=scores.get), scores


def log_likelihood(moves: Sequence[Tuple[State, int]], T: float) -> float:
    ll = 0.0
    for s, m in moves:
        p = softmax_probs(one_ply_values(s), T).get(m, 0.0)
        ll += math.log(max(p, 1e-12))
    return ll


def fit_temperature(moves: Sequence[Tuple[State, int]], grid: Sequence[float] = None) -> float:
    """Maximum-likelihood temperature of the softmax opponent model, by search over a log grid."""
    grid = grid or [0.25 * 1.25 ** k for k in range(30)]
    return max(grid, key=lambda T: log_likelihood(moves, T))


class ExpectimaxPlayer:
    def __init__(self, depth: int, T: float, evaluate: Callable[[State], float] = hand):
        self.depth, self.T, self.evaluate = depth, T, evaluate

    def choose(self, s: State) -> int:
        return best_move(s, self.depth, self.T, self.evaluate)[0]
