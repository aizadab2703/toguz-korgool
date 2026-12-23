"""The proposal's learned evaluation (Section 6.1).

Input: 39 numbers from the side to move's view (same encoding as csrc/tk.c):
  my 9 holes /20, opponent 9 holes /20, my kazan /82, opponent kazan /82,
  9-way one-hot of my tuz, 9-way one-hot of the opponent's tuz, side to move.
Stage 1: linear model trained with SGD.  Stage 2: MLP 39 -> 128 -> 64 -> 1 (ReLU, tanh output),
trained with back-propagation (Adam). Output: predicted margin from the side to move, in [-1, 1].
"""
from __future__ import annotations
import json
import numpy as np
from .rules import State, N

NIN = 39
SCALE = 40.0  # kazan units per 1.0 of output, used when the net is put inside search


def encode(s: State) -> np.ndarray:
    p = s.to_move if s.to_move in (0, 1) else 0
    q = 1 - p
    x = np.zeros(NIN)
    x[0:9] = np.array(s.holes[p * N:p * N + N]) / 20.0
    x[9:18] = np.array(s.holes[q * N:q * N + N]) / 20.0
    x[18] = s.kazan[p] / 82.0
    x[19] = s.kazan[q] / 82.0
    if s.tuz[p] != -1:
        x[20 + s.tuz[p] % N] = 1
    if s.tuz[q] != -1:
        x[29 + s.tuz[q] % N] = 1
    x[38] = float(p)
    return x


def target(v: float) -> float:
    """Search score (kazan units, +-100000 for a won/lost game) -> [-1, 1]."""
    if abs(v) >= 1000:
        return float(np.sign(v))
    return float(np.clip(v / SCALE, -1, 1))


class Linear:
    def __init__(self):
        self.w = np.zeros(NIN)
        self.b = 0.0

    def predict(self, X):
        return np.clip(X @ self.w + self.b, -1, 1)

    def fit(self, X, y, epochs=20, lr=0.05, batch=256, l2=1e-5, seed=0):
        rng = np.random.default_rng(seed)
        for _ in range(epochs):
            idx = rng.permutation(len(X))
            for i in range(0, len(X), batch):
                j = idx[i:i + batch]
                err = X[j] @ self.w + self.b - y[j]
                self.w -= lr * (X[j].T @ err / len(j) + l2 * self.w)
                self.b -= lr * err.mean()
        return self

    def export_c(self, path):
        with open(path, "w") as f:
            f.write(f"linear {SCALE}\n" + " ".join(f"{v:.9g}" for v in list(self.w) + [self.b]) + "\n")

    def to_json(self):
        return {"kind": "linear", "scale": SCALE, "w": self.w.tolist(), "b": self.b}


class MLP:
    def __init__(self, h1=128, h2=64, seed=0):
        r = np.random.default_rng(seed)
        self.W1 = r.normal(0, np.sqrt(2 / NIN), (h1, NIN)); self.B1 = np.zeros(h1)
        self.W2 = r.normal(0, np.sqrt(2 / h1), (h2, h1)); self.B2 = np.zeros(h2)
        self.W3 = r.normal(0, np.sqrt(1 / h2), h2); self.B3 = 0.0

    @property
    def params(self):
        return [self.W1, self.B1, self.W2, self.B2, self.W3]

    def forward(self, X):
        a1 = np.maximum(0, X @ self.W1.T + self.B1)
        a2 = np.maximum(0, a1 @ self.W2.T + self.B2)
        z = a2 @ self.W3 + self.B3
        return np.tanh(z), (X, a1, a2, z)

    def predict(self, X):
        return self.forward(X)[0]

    def grads(self, X, y):
        out, (X, a1, a2, z) = self.forward(X)
        n = len(X)
        dz = 2 * (out - y) * (1 - out ** 2) / n
        gW3 = a2.T @ dz; gB3 = dz.sum()
        d2 = np.outer(dz, self.W3) * (a2 > 0)
        gW2 = d2.T @ a1; gB2 = d2.sum(0)
        d1 = (d2 @ self.W2) * (a1 > 0)
        gW1 = d1.T @ X; gB1 = d1.sum(0)
        return [gW1, gB1, gW2, gB2, gW3, gB3]

    def fit(self, X, y, Xv=None, yv=None, epochs=30, lr=1e-3, batch=512, seed=0, log=print):
        rng = np.random.default_rng(seed)
        ps = [self.W1, self.B1, self.W2, self.B2, self.W3]
        m = [np.zeros_like(p) for p in ps] + [0.0]
        v = [np.zeros_like(p) for p in ps] + [0.0]
        t = 0
        best = (1e9, None)
        for ep in range(epochs):
            idx = rng.permutation(len(X))
            for i in range(0, len(X), batch):
                j = idx[i:i + batch]
                g = self.grads(X[j], y[j])
                t += 1
                for k in range(6):
                    m[k] = 0.9 * m[k] + 0.1 * g[k]
                    v[k] = 0.999 * v[k] + 0.001 * g[k] ** 2
                    step = lr * (m[k] / (1 - 0.9 ** t)) / (np.sqrt(v[k] / (1 - 0.999 ** t)) + 1e-8)
                    if k < 5:
                        ps[k] -= step
                    else:
                        self.B3 -= step
            if Xv is not None:
                mse = float(np.mean((self.predict(Xv) - yv) ** 2))
                log(f"epoch {ep + 1}: val MSE {mse:.5f}")
                if mse < best[0]:
                    best = (mse, self.copy())
        if best[1] is not None:
            self.__dict__.update(best[1].__dict__)
        return self

    def copy(self):
        c = MLP.__new__(MLP)
        c.W1, c.B1, c.W2, c.B2, c.W3, c.B3 = self.W1.copy(), self.B1.copy(), self.W2.copy(), self.B2.copy(), self.W3.copy(), self.B3
        return c

    def export_c(self, path):
        h1, h2 = len(self.B1), len(self.B2)
        with open(path, "w") as f:
            f.write(f"mlp {SCALE} {h1} {h2}\n")
            for a in (self.W1.ravel(), self.B1, self.W2.ravel(), self.B2, self.W3, [self.B3]):
                f.write(" ".join(f"{x:.9g}" for x in a) + "\n")

    def to_json(self):
        return {"kind": "mlp", "scale": SCALE, "W1": self.W1.tolist(), "B1": self.B1.tolist(), "W2": self.W2.tolist(),
                "B2": self.B2.tolist(), "W3": self.W3.tolist(), "B3": self.B3}

    @staticmethod
    def from_json(d):
        m = MLP.__new__(MLP)
        m.W1, m.B1, m.W2, m.B2, m.W3 = (np.array(d[k]) for k in ("W1", "B1", "W2", "B2", "W3"))
        m.B3 = d["B3"]
        return m

    def __call__(self, s: State) -> float:
        """Evaluation for the Python search (kazan units)."""
        return float(self.predict(encode(s)[None])[0]) * SCALE
