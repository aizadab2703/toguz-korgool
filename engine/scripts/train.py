"""Generate self-play games, train the learned evaluation, save weights and a report.
Usage: python scripts/train.py --games 20000 --depth 2"""
import argparse, json, sys, os, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from toguz.learn import generate, split_by_game, train, log_loss, ece
from toguz.features import NAMES

ap = argparse.ArgumentParser()
ap.add_argument("--games", type=int, default=2000)
ap.add_argument("--depth", type=int, default=1)
ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args()
t = time.time()
X, y, g = generate(a.games, seed=a.seed, depth=a.depth)
np.savez_compressed(os.path.join(os.path.dirname(__file__), "..", "data", "selfplay.npz"), X=X, y=y, g=g)
tr, va, te = split_by_game(g, a.seed)
best = None
for l2 in (1e-2, 1e-3, 1e-4):
    m = train(X[tr], y[tr], epochs=30, l2=l2)
    pv = 1 / (1 + np.exp(-(X[va] @ m.w + m.b)))
    ll = log_loss(pv, y[va])
    if best is None or ll < best[0]:
        best = (ll, l2, m)
ll, l2, m = best
pt = 1 / (1 + np.exp(-(X[te] @ m.w + m.b)))
m.save()
rep = {"games": a.games, "positions": int(len(X)), "l2": l2, "val_log_loss": ll,
       "test_log_loss": log_loss(pt, y[te]), "test_log_loss_constant": log_loss(np.full(te.sum(), y[tr].mean()), y[te]),
       "test_ece": ece(pt, y[te]), "weights": dict(zip(NAMES, map(float, m.w))), "seconds": time.time() - t}
json.dump(rep, open(os.path.join(os.path.dirname(__file__), "..", "data", "train_report.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != "weights"}, indent=1))
