"""Self-play data and training of the learned evaluation (weeks 5-6).

Self-play: alpha-beta with the baseline evaluation, softmax move choice and random openings
(so games differ). Every position gets the final result from its side-to-move's view.
Training: logistic regression with mini-batch SGD and L2, split BY GAME (70/15/15).
"""
from __future__ import annotations
import random
from typing import List, Tuple
import numpy as np
from .rules import State, legal_moves, apply_move, is_over, result
from .search import Searcher, softmax_pick
from .evaluation import baseline, Learned
from .features import features


def play_game(rng: random.Random, depth: int = 2, temperature: float = 1.5, random_plies: int = 4, max_plies: int = 400):
    s = State()
    positions: List[State] = []
    while not is_over(s) and s.ply < max_plies:
        positions.append(s)
        ms = legal_moves(s)
        if s.ply < random_plies:
            h = rng.choice(ms)
        else:
            res = Searcher(baseline).search(s, depth)
            h = softmax_pick(res.scores, temperature, rng)
        s = apply_move(s, h)[0]
    r = result(s)
    if r is None:
        r = 1.0 if s.kazan[0] > s.kazan[1] else (0.0 if s.kazan[1] > s.kazan[0] else 0.5)
    return positions, r


def generate(n_games: int, seed: int = 0, **kw) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Returns X (features), y (1 if side to move won, 0.5 draw, 0 lost), g (game id)."""
    rng = random.Random(seed)
    X, y, g = [], [], []
    for gi in range(n_games):
        pos, r = play_game(rng, **kw)
        for s in pos:
            X.append(features(s))
            y.append(r if s.to_move == 0 else 1.0 - r)
            g.append(gi)
    return np.array(X), np.array(y), np.array(g)


def split_by_game(g: np.ndarray, seed: int = 0):
    games = np.unique(g)
    rng = np.random.default_rng(seed)
    rng.shuffle(games)
    a, b = int(0.7 * len(games)), int(0.85 * len(games))
    tr, va, te = set(games[:a]), set(games[a:b]), set(games[b:])
    return (np.array([x in tr for x in g]), np.array([x in va for x in g]), np.array([x in te for x in g]))


def log_loss(p, y):
    p = np.clip(p, 1e-7, 1 - 1e-7)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def train(X, y, epochs: int = 30, lr: float = 0.1, l2: float = 1e-4, batch: int = 256, seed: int = 0) -> Learned:
    rng = np.random.default_rng(seed)
    w = np.zeros(X.shape[1])
    b = 0.0
    for _ in range(epochs):
        idx = rng.permutation(len(X))
        for i in range(0, len(X), batch):
            j = idx[i:i + batch]
            z = X[j] @ w + b
            p = 1 / (1 + np.exp(-z))
            err = p - y[j]
            w -= lr * (X[j].T @ err / len(j) + l2 * w)
            b -= lr * float(err.mean())
    return Learned(w, b)


def ece(p, y, bins: int = 10) -> float:
    """Expected calibration error."""
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for a, b in zip(edges[:-1], edges[1:]):
        m = (p >= a) & (p < b) if b < 1 else (p >= a) & (p <= b)
        if m.any():
            total += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(total)
