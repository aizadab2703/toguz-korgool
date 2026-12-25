"""Play styles by k-means clustering (proposal Tier 2 'Unsupervised learning').

Each (player, game) becomes a vector of style features; k-means (from scratch, k-means++ start)
groups them. In the app a teacher can see which pupils play greedily, cautiously or at random,
without anyone labelling games by hand.
"""
from __future__ import annotations
from typing import List, Sequence, Tuple
import numpy as np
from .rules import State, apply_move, legal_moves

FEATURES = ["took the largest available gain", "played the fullest hole", "agreed with depth-2 search",
            "opponent's best reply captured", "mean korgools sown"]


def game_features(states: Sequence[State], moves: Sequence[int], player: int) -> np.ndarray:
    """Behavioural style features of one player in one game (each a share or a mean over their moves)."""
    from .search import Searcher
    from .evaluation import hand
    took, fullest, agree, gave, sown = [], [], [], [], []
    for s, m in zip(states, moves):
        if s.to_move != player:
            continue
        legal = legal_moves(s)
        gain = {h: apply_move(s, h)[1].captured + 6 * (apply_move(s, h)[1].tuz_made != -1) for h in legal}
        row = s.holes[player * 9:player * 9 + 9]
        took.append(1.0 if gain[m] == max(gain.values()) and max(gain.values()) > 0 else 0.0)
        fullest.append(1.0 if row[m] == max(row[h] for h in legal) else 0.0)
        res = Searcher(hand).search(s, 2)
        agree.append(1.0 if res.scores[m] >= res.score - 1e-9 else 0.0)
        t, _ = apply_move(s, m)
        gave.append(max([apply_move(t, h)[1].captured for h in legal_moves(t)] or [0]))
        sown.append(row[m])
    f = lambda x: float(np.mean(x)) if x else 0.0
    return np.array([f(took), f(fullest), f(agree), f(gave), f(sown)])


def standardise(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    mu, sd = X.mean(0), X.std(0) + 1e-9
    return (X - mu) / sd, mu, sd


def kmeans(X: np.ndarray, k: int, seed: int = 0, iters: int = 100) -> Tuple[np.ndarray, np.ndarray, float]:
    rng = np.random.default_rng(seed)
    C = [X[rng.integers(len(X))]]
    for _ in range(1, k):                                   # k-means++
        d = np.min(((X[:, None] - np.array(C)[None]) ** 2).sum(-1), 1)
        C.append(X[rng.choice(len(X), p=d / d.sum())])
    C = np.array(C)
    for _ in range(iters):
        lab = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        newC = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
        if np.allclose(newC, C):
            break
        C = newC
    inertia = float(((X - C[lab]) ** 2).sum())
    return lab, C, inertia


def silhouette(X: np.ndarray, lab: np.ndarray) -> float:
    D = np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1))
    s = []
    for i in range(len(X)):
        same = lab == lab[i]
        if same.sum() <= 1:
            s.append(0.0); continue
        a = D[i, same].sum() / (same.sum() - 1)
        b = min(D[i, lab == j].mean() for j in set(lab) if j != lab[i])
        s.append((b - a) / max(a, b))
    return float(np.mean(s))
