"""Equal-time fallback (proposal Section 9): a smaller MLP, 39-32-16-1 (about 1,800 parameters instead of 13,400),
distilled from the same Phase A labels, then improved by TD-Leaf like the main network.
  python experiments/small_net.py
"""
import json, os, sys, time
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine")); sys.path.insert(0, os.path.join(ROOT, "experiments"))
from toguz.net import MLP
D = os.path.join(ROOT, "data", "phase_a"); W = os.path.join(ROOT, "engine", "weights")
tr, va, te = (np.load(os.path.join(D, f"{k}.npz")) for k in ("train", "val", "test"))
t = time.time()
net = MLP(h1=32, h2=16, seed=0).fit(tr["X"], tr["y"], va["X"], va["y"], epochs=40, log=lambda *a: None)
mse = float(np.mean((net.predict(te["X"]) - te["y"]) ** 2))
hand = float(np.mean((te["hand"] - te["y"]) ** 2))
net.export_c(os.path.join(W, "mlp_small.txt")); json.dump(net.to_json(), open(os.path.join(W, "mlp_small.json"), "w"))
from phase_b import tdleaf
net2 = tdleaf(net.copy(), 300, 2, 2e-4, seed=3)
net2.export_c(os.path.join(W, "mlp_small_tdleaf.txt")); json.dump(net2.to_json(), open(os.path.join(W, "mlp_small_tdleaf.json"), "w"))
mse2 = float(np.mean((net2.predict(te["X"]) - te["y"]) ** 2))
out = {"params": int(sum(np.size(getattr(net, k)) for k in ("W1", "B1", "W2", "B2", "W3")) + 1), "test_mse_depth7": mse, "test_mse_after_tdleaf": mse2,
       "hand_test_mse": hand, "seconds": time.time() - t}
json.dump(out, open(os.path.join(ROOT, "experiments", "results", "small_net.json"), "w"), indent=1); print(out)
