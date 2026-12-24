"""Level control (proposal Tier 1, Decision 3).

The AI plays a softmax over the search's root move scores: P(move) ∝ exp(score / T).
A level is a temperature T. Each level's strength is measured once, offline, as a Glicko rating
from games between levels. In play, the controller keeps a Glicko rating for the learner and
picks the level the learner is expected to beat with probability `target` (0.6, inside the
proposal's 50-70% band), so a learner who improves meets a stronger level and one who
struggles meets a softer one.
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import Callable, Dict, List
from .rules import State, legal_moves, apply_move, is_over, result
from .search import Searcher, softmax_pick
from .glicko import Rating, update, expected, elo_gap_for


@dataclass
class SoftmaxPlayer:
    """Search to `depth`, then sample a move from a softmax over root scores. T = 0 means always the best move."""
    depth: int
    temperature: float
    evaluate: Callable
    rng: random.Random = field(default_factory=random.Random)

    def choose(self, s: State) -> int:
        res = Searcher(self.evaluate).search(s, self.depth)
        if self.temperature <= 0:
            return res.move
        return softmax_pick(res.scores, self.temperature, self.rng)


def play(a, b, s: State = None, max_plies: int = 400) -> float:
    """Score for a (player 0) against b."""
    s = s or State()
    for _ in range(max_plies):
        if is_over(s):
            break
        mover = a if s.to_move == 0 else b
        s, _ = apply_move(s, mover.choose(s))
    r = result(s)
    return 0.5 if r is None else r


def opening(rng: random.Random, plies: int = 2) -> State:
    s = State()
    for _ in range(plies):
        s, _ = apply_move(s, rng.choice(legal_moves(s)))
    return s


@dataclass
class Controller:
    levels: Dict[int, Rating]           # level index -> measured rating of that level
    target: float = 0.6                 # learner's expected score against the chosen level
    learner: Rating = field(default_factory=Rating)

    def choose_level(self) -> int:
        want = self.learner.r - elo_gap_for(self.target)
        return min(self.levels, key=lambda k: abs(self.levels[k].r - want))

    def record(self, level: int, score: float) -> None:
        self.learner = update(self.learner, self.levels[level], score)

    def expected_score(self, level: int) -> float:
        return expected(self.learner, self.levels[level])
