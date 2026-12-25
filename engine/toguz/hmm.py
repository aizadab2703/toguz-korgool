"""Hidden Markov model of a learner's skill (syllabus weeks 9-10: HMMs, learning parameters with EM).

Hidden state: skill level (low / medium / high), which can change between moves.
Observation:  quality of each move compared with the engine (blunder / mistake / good / best).

  forward / backward  scaled recursions (no underflow on long games)
  filter              P(skill now | moves so far): what the app shows a learner or teacher
  viterbi             most likely skill path
  baum_welch          EM: learns the start, transition and emission probabilities from unlabelled
                      move-quality sequences (E-step: forward-backward posteriors; M-step: expected counts)
"""
from __future__ import annotations
from typing import List, Sequence, Tuple
import numpy as np

SKILL = ["low", "medium", "high"]
QUALITY = ["blunder", "mistake", "good", "best"]


class HMM:
    def __init__(self, pi: np.ndarray, A: np.ndarray, B: np.ndarray):
        self.pi, self.A, self.B = np.asarray(pi, float), np.asarray(A, float), np.asarray(B, float)

    @staticmethod
    def random(k: int, m: int, rng: np.random.Generator) -> "HMM":
        r = lambda *s: (lambda x: x / x.sum(-1, keepdims=True))(rng.random(s) + 0.5)
        return HMM(r(k), r(k, k), r(k, m))

    def forward(self, obs: Sequence[int]) -> Tuple[np.ndarray, np.ndarray]:
        n, k = len(obs), len(self.pi)
        a, c = np.zeros((n, k)), np.zeros(n)
        a[0] = self.pi * self.B[:, obs[0]]
        c[0] = a[0].sum(); a[0] /= c[0]
        for t in range(1, n):
            a[t] = (a[t - 1] @ self.A) * self.B[:, obs[t]]
            c[t] = a[t].sum(); a[t] /= c[t]
        return a, c

    def backward(self, obs: Sequence[int], c: np.ndarray) -> np.ndarray:
        n, k = len(obs), len(self.pi)
        b = np.ones((n, k))
        for t in range(n - 2, -1, -1):
            b[t] = self.A @ (self.B[:, obs[t + 1]] * b[t + 1]) / c[t + 1]
        return b

    def log_likelihood(self, seqs: Sequence[Sequence[int]]) -> float:
        return float(sum(np.log(self.forward(o)[1]).sum() for o in seqs))

    def filter(self, obs: Sequence[int]) -> np.ndarray:
        return self.forward(obs)[0][-1]

    def viterbi(self, obs: Sequence[int]) -> List[int]:
        n, k = len(obs), len(self.pi)
        lA, lB = np.log(self.A), np.log(self.B)
        d = np.log(self.pi) + lB[:, obs[0]]
        back = np.zeros((n, k), int)
        for t in range(1, n):
            s = d[:, None] + lA
            back[t] = s.argmax(0)
            d = s.max(0) + lB[:, obs[t]]
        path = [int(d.argmax())]
        for t in range(n - 1, 0, -1):
            path.append(int(back[t][path[-1]]))
        return path[::-1]

    def baum_welch(self, seqs: Sequence[Sequence[int]], iters: int = 50, tol: float = 1e-4, prior: float = 1e-2) -> List[float]:
        """EM. Returns the log likelihood after each iteration (never decreases, up to the small prior)."""
        k, m = self.B.shape
        history = []
        for _ in range(iters):
            pi_n = np.full(k, prior); A_n = np.full((k, k), prior); B_n = np.full((k, m), prior)
            ll = 0.0
            for obs in seqs:
                a, c = self.forward(obs)
                b = self.backward(obs, c)
                ll += np.log(c).sum()
                g = a * b                                   # P(state_t | all moves)
                pi_n += g[0]
                for t in range(len(obs) - 1):
                    xi = a[t][:, None] * self.A * (self.B[:, obs[t + 1]] * b[t + 1])[None, :] / c[t + 1]
                    A_n += xi
                for t, o in enumerate(obs):
                    B_n[:, o] += g[t]
            self.pi = pi_n / pi_n.sum()
            self.A = A_n / A_n.sum(1, keepdims=True)
            self.B = B_n / B_n.sum(1, keepdims=True)
            history.append(float(ll))
            if len(history) > 1 and abs(history[-1] - history[-2]) < tol * abs(history[-2]):
                break
        return history

    def sample(self, n: int, rng: np.random.Generator) -> Tuple[List[int], List[int]]:
        s = rng.choice(len(self.pi), p=self.pi)
        states, obs = [], []
        for _ in range(n):
            states.append(int(s)); obs.append(int(rng.choice(self.B.shape[1], p=self.B[s])))
            s = rng.choice(len(self.pi), p=self.A[s])
        return states, obs


def default_skill_model() -> HMM:
    """Hand-set starting model used before any data (same numbers as extras.SkillTracker)."""
    return HMM([1 / 3] * 3,
               [[0.90, 0.09, 0.01], [0.04, 0.90, 0.06], [0.01, 0.05, 0.94]],
               [[0.25, 0.35, 0.30, 0.10], [0.10, 0.25, 0.40, 0.25], [0.03, 0.12, 0.40, 0.45]])
