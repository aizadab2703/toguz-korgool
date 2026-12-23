"""Evaluation functions. Scores are from the side to move's point of view (negamax)."""
from __future__ import annotations
import json
import math
import os
import numpy as np
from .rules import State
from .features import features, DIM, NAMES

WEIGHTS_PATH = os.path.join(os.path.dirname(__file__), "weights.json")


def hand(s: State) -> float:
    """The proposal's hand-written evaluation (Section 6.4): kazan difference plus 6 per tuz."""
    p = s.to_move if s.to_move in (0, 1) else 0
    q = 1 - p
    return float(s.kazan[p] - s.kazan[q] + 6 * ((s.tuz[p] != -1) - (s.tuz[q] != -1)))


def baseline(s: State) -> float:
    """The proposal's baseline: my kazan minus opponent kazan."""
    p = s.to_move if s.to_move in (0, 1) else 0
    return float(s.kazan[p] - s.kazan[1 - p])


class Learned:
    """Logistic regression over board features: P(side to move wins). Score = log-odds * 10."""

    def __init__(self, w=None, b=0.0):
        self.w = np.zeros(DIM) if w is None else np.asarray(w, dtype=np.float64)
        self.b = float(b)

    def prob(self, s: State) -> float:
        z = float(features(s) @ self.w + self.b)
        return 1.0 / (1.0 + math.exp(-max(-30, min(30, z))))

    def __call__(self, s: State) -> float:
        return float(features(s) @ self.w + self.b) * 10.0

    def save(self, path: str = WEIGHTS_PATH) -> None:
        with open(path, "w") as f:
            json.dump({"names": NAMES, "w": self.w.tolist(), "b": self.b}, f, indent=1)

    @staticmethod
    def load(path: str = WEIGHTS_PATH) -> "Learned":
        if not os.path.exists(path):
            return Learned()
        with open(path) as f:
            d = json.load(f)
        return Learned(d["w"], d["b"])
