"""Extra course techniques around the core.

- AdaptiveDifficulty: an MDP solved by value iteration (week 7).
- SkillTracker: HMM over hidden skill with forward filtering, emissions from move quality (weeks 9-10).
- schedule_round_robin: a CSP solved by backtracking with MRV (week 8).
"""
from __future__ import annotations
import itertools
import math
from typing import Dict, List, Optional, Tuple
import numpy as np

# ---------------------------------------------------------------- MDP: adaptive difficulty
LEVELS = 7


class AdaptiveDifficulty:
    """State = (level, recent form: -1 lost, 0 close, +1 won). Actions: -1 down, 0 stay, +1 up.
    Player model: P(win) = sigmoid((skill - level) * 1.2). Reward +1 for a close game, -1 when the
    player is likely to quit (two clear losses), small penalty for changing level."""

    def __init__(self, skill: float = 3.0, gamma: float = 0.9):
        self.skill, self.gamma = skill, gamma
        self.states = [(l, f) for l in range(1, LEVELS + 1) for f in (-1, 0, 1)]
        self.V = {s: 0.0 for s in self.states}
        self.policy: Dict[Tuple[int, int], int] = {}

    def outcomes(self, level: int):
        pw = 1 / (1 + math.exp(-(self.skill - level) * 1.2))
        close = 0.4 * (1 - abs(pw - 0.5) * 2)
        win = pw * (1 - close)
        lose = (1 - pw) * (1 - close)
        return [(1, win, 0.0), (0, close, 1.0), (-1, lose, 0.0)]

    def reward(self, s, a, form) -> float:
        r = 1.0 if form == 0 else 0.0
        if form == -1 and s[1] == -1:
            r -= 1.0
        if form == 1 and s[1] == 1:
            r -= 0.5  # bored
        return r - 0.05 * abs(a)

    def solve(self, iters: int = 200) -> "AdaptiveDifficulty":
        for _ in range(iters):
            newV = {}
            for s in self.states:
                best = -1e9
                for a in (-1, 0, 1):
                    l2 = min(LEVELS, max(1, s[0] + a))
                    q = sum(p * (self.reward(s, a, f) + self.gamma * self.V[(l2, f)]) for f, p, _ in self.outcomes(l2))
                    if q > best:
                        best, self.policy[s] = q, a
                newV[s] = best
            self.V = newV
        return self

    def next_level(self, level: int, last_form: int) -> int:
        a = self.policy.get((level, last_form), 0)
        return min(LEVELS, max(1, level + a))


# ---------------------------------------------------------------- HMM: skill tracking
SKILL = ["low", "medium", "high"]
QUALITY = ["blunder", "mistake", "good", "best"]


class SkillTracker:
    """Hidden skill per topic; observation = quality of each move compared with the engine."""

    def __init__(self):
        self.T = np.array([[0.90, 0.09, 0.01], [0.04, 0.90, 0.06], [0.01, 0.05, 0.94]])
        self.E = np.array([[0.25, 0.35, 0.30, 0.10], [0.10, 0.25, 0.40, 0.25], [0.03, 0.12, 0.40, 0.45]])
        self.belief: Dict[str, np.ndarray] = {}

    def update(self, topic: str, quality: str) -> np.ndarray:
        b = self.belief.get(topic, np.array([1 / 3] * 3))
        b = b @ self.T
        b = b * self.E[:, QUALITY.index(quality)]
        b = b / b.sum()
        self.belief[topic] = b
        return b

    def fit(self, sequences: List[List[str]], laplace: float = 1.0) -> None:
        """Re-estimate emissions with one EM step (Baum-Welch E-step via forward-backward)."""
        counts = np.full_like(self.E, laplace)
        for seq in sequences:
            obs = [QUALITY.index(q) for q in seq]
            n = len(obs)
            a = np.zeros((n, 3)); bta = np.ones((n, 3))
            a[0] = np.array([1 / 3] * 3) * self.E[:, obs[0]]; a[0] /= a[0].sum()
            for t in range(1, n):
                a[t] = (a[t - 1] @ self.T) * self.E[:, obs[t]]; a[t] /= a[t].sum()
            for t in range(n - 2, -1, -1):
                bta[t] = self.T @ (self.E[:, obs[t + 1]] * bta[t + 1]); bta[t] /= bta[t].sum()
            gam = a * bta; gam /= gam.sum(axis=1, keepdims=True)
            for t, o in enumerate(obs):
                counts[:, o] += gam[t]
        self.E = counts / counts.sum(axis=1, keepdims=True)

    def summary(self, topic: str) -> Dict:
        b = self.belief.get(topic, np.array([1 / 3] * 3))
        return {"topic": topic, "belief": dict(zip(SKILL, map(float, b))), "most_likely": SKILL[int(b.argmax())]}


def move_quality(best_score: float, played_score: float) -> str:
    d = best_score - played_score
    if d <= 0.5:
        return "best"
    if d <= 5:
        return "good"
    if d <= 15:
        return "mistake"
    return "blunder"


# ---------------------------------------------------------------- CSP: class tournament
def schedule_round_robin(players: List[str], boards: Optional[int] = None) -> List[List[Tuple[str, str]]]:
    """Variables: each pair -> round. Constraints: a player plays at most once per round,
    at most `boards` games per round. Backtracking with MRV (pair with fewest legal rounds first)."""
    ps = players[:] + (["(bye)"] if len(players) % 2 else [])
    n = len(ps)
    rounds = n - 1
    boards = boards or n // 2
    pairs = list(itertools.combinations(ps, 2))
    assign: Dict[Tuple[str, str], int] = {}
    busy = {(p, r): False for p in ps for r in range(rounds)}
    load = [0] * rounds

    def legal(pair):
        a, b = pair
        return [r for r in range(rounds) if not busy[(a, r)] and not busy[(b, r)] and load[r] < boards]

    def bt():
        left = [p for p in pairs if p not in assign]
        if not left:
            return True
        pair = min(left, key=lambda p: len(legal(p)))  # MRV
        for r in legal(pair):
            assign[pair] = r; busy[(pair[0], r)] = busy[(pair[1], r)] = True; load[r] += 1
            if all(legal(p) for p in left if p != pair) and bt():  # forward checking
                return True
            del assign[pair]; busy[(pair[0], r)] = busy[(pair[1], r)] = False; load[r] -= 1
        return False

    if not bt():
        raise ValueError("no schedule")
    out = [[] for _ in range(rounds)]
    for (a, b), r in assign.items():
        out[r].append((a, b) if (r + len(out[r])) % 2 == 0 else (b, a))
    return out
