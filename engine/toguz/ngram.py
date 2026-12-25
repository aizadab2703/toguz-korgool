"""An n-gram language model of moves (syllabus week 12: language models, from n-grams up).

A game is a sentence and each move (hole 1-9, from the mover's side) is a word. The model predicts
the next move from the previous n-1 moves, with interpolated add-k smoothing:

    P(w | h) = λ_n P_n(w | h_{n-1}) + λ_{n-1} P_{n-1}(w | h_{n-2}) + ... + λ_1 P_1(w)

Uses in the app: predicting what a learner tends to play next (an opponent prior for expectimax,
and a way to describe habits: "you often answer hole 9 with hole 9"). Evaluated by perplexity on
held-out games, the same measure used for text language models.
"""
from __future__ import annotations
import math
from collections import Counter, defaultdict
from typing import Dict, List, Sequence, Tuple

V = 9
BOS = 0          # start-of-game token


class NGram:
    def __init__(self, n: int = 3, k: float = 0.1, lambdas: Sequence[float] = None):
        self.n, self.k = n, k
        self.lambdas = list(lambdas) if lambdas else [1 / n] * n
        self.counts: List[Dict[Tuple[int, ...], Counter]] = [defaultdict(Counter) for _ in range(n)]

    def fit(self, games: Sequence[Sequence[int]]) -> "NGram":
        for g in games:
            seq = [BOS] * (self.n - 1) + list(g)
            for i in range(self.n - 1, len(seq)):
                for order in range(self.n):                    # order 0 = unigram
                    ctx = tuple(seq[i - order:i]) if order else ()
                    self.counts[order][ctx][seq[i]] += 1
        return self

    def prob(self, ctx: Sequence[int], w: int, legal: Sequence[int] = None) -> float:
        vocab = list(legal) if legal is not None else list(range(1, V + 1))
        p = 0.0
        for order in range(self.n):
            c = tuple(ctx[len(ctx) - order:]) if order else ()
            table = self.counts[order].get(c, Counter())
            tot = sum(table[x] for x in vocab)
            p += self.lambdas[order] * (table[w] + self.k) / (tot + self.k * len(vocab))
        return p

    def perplexity(self, games: Sequence[Sequence[int]], legal: Sequence[Sequence[Sequence[int]]] = None) -> float:
        ll, n = 0.0, 0
        for gi, g in enumerate(games):
            seq = [BOS] * (self.n - 1) + list(g)
            for i in range(self.n - 1, len(seq)):
                lg = legal[gi][i - self.n + 1] if legal is not None else None
                ll += math.log(self.prob(seq[i - self.n + 1:i], seq[i], lg)); n += 1
        return math.exp(-ll / n)

    def tune_lambdas(self, dev: Sequence[Sequence[int]], legal=None, steps: int = 20) -> None:
        """Pick interpolation weights on held-out data by a coarse grid over the simplex (n ≤ 3)."""
        best = (self.perplexity(dev, legal), self.lambdas)
        grid = [i / steps for i in range(steps + 1)]
        for a in grid:
            for b in grid:
                if a + b <= 1 and self.n == 3:
                    self.lambdas = [1 - a - b, a, b]
                    pp = self.perplexity(dev, legal)
                    if pp < best[0]:
                        best = (pp, list(self.lambdas))
        self.lambdas = best[1]
