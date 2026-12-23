"""Phase A (proposal Section 6.1): self-play positions labelled by deep search, then
a linear model (SGD) and an MLP (backprop) trained to predict the label at depth 0.

  python experiments/phase_a.py --games 5000 --positions 200000 --train-depth 5 --test-depth 7

Writes data/phase_a/*.npz, engine/weights/{linear,mlp}.txt (for C), engine/weights/mlp.json
(for Python and the app) and experiments/results/phase_a.json.
"""
import argparse, json, os, random, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over, check_invariant
from toguz.search import Searcher
from toguz.evaluation import hand
from toguz.net import encode, target, Linear, MLP

BIN = os.path.join(ROOT, "engine", "csrc", "tk")


def self_play(n_games, seed, random_share=0.3):
    """Games between hand-eval depth-2 engines with 30% random moves (proposal Section 5)."""
    rng = random.Random(seed)
    games = []
    for _ in range(n_games):
        s = State(); pos = []
        while not is_over(s) and s.ply < 400:
            assert check_invariant(s)
            pos.append(s)
            ms = legal_moves(s)
            h = rng.choice(ms) if rng.random() < random_share else Searcher(hand).search(s, 2).move
            s = apply_move(s, h)[0]
        games.append(pos)
    return games


def label(states, depth, workers=2):
    """Label with the C search (hand-written evaluation), split over processes."""
    def run(chunk):
        inp = "".join(f"label {depth} 0 {' '.join(map(str, s.holes + s.kazan + s.tuz + [s.to_move]))}\n" for s in chunk)
        out = subprocess.run([BIN], input=inp, capture_output=True, text=True, check=True).stdout.strip().split("\n")
        return [float(l.split()[0]) for l in out]
    chunks = [states[i::workers] for i in range(workers)]
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(run, chunks))
    out = [0.0] * len(states)
    for w in range(workers):
        out[w::workers] = res[w]
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=5000)
    ap.add_argument("--positions", type=int, default=200000)
    ap.add_argument("--train-depth", type=int, default=5)
    ap.add_argument("--test-depth", type=int, default=7)
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    t0 = time.time(); log = {}
    os.makedirs(os.path.join(ROOT, "data", "phase_a"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "engine", "weights"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "experiments", "results"), exist_ok=True)

    games = self_play(a.games, a.seed)
    # split BY GAME: 80 / 10 / 10
    rng = np.random.default_rng(a.seed); order = rng.permutation(len(games))
    ntr, nva = int(0.8 * len(games)), int(0.1 * len(games))
    split = {"train": order[:ntr], "val": order[ntr:ntr + nva], "test": order[ntr + nva:]}
    total = sum(len(g) for g in games)
    keep = min(1.0, a.positions / total)
    data = {}
    for name, ids in split.items():
        st = [s for gi in ids for s in games[gi] if rng.random() < keep]
        depth = a.test_depth if name == "test" else a.train_depth
        t = time.time(); v = label(st, depth)
        print(f"{name}: {len(st)} positions labelled at depth {depth} in {time.time() - t:.0f}s", flush=True)
        X = np.array([encode(s) for s in st]); y = np.array([target(x) for x in v])
        hb = np.array([target(hand(s)) for s in st])
        np.savez_compressed(os.path.join(ROOT, "data", "phase_a", f"{name}.npz"), X=X, y=y, hand=hb)
        data[name] = (X, y, hb)
    log["games"] = a.games; log["positions"] = {k: int(len(v[0])) for k, v in data.items()}
    log["self_play_seconds"] = time.time() - t0

    Xtr, ytr, _ = data["train"]; Xva, yva, _ = data["val"]; Xte, yte, hte = data["test"]
    mse = lambda p, y: float(np.mean((p - y) ** 2))
    sign = lambda p, y: float(np.mean(np.sign(p) == np.sign(y)))
    lin = Linear().fit(Xtr, ytr)
    mlp = MLP(seed=a.seed).fit(Xtr, ytr, Xva, yva, epochs=a.epochs)
    res = {}
    for name, p in (("hand", hte), ("linear", lin.predict(Xte)), ("mlp", mlp.predict(Xte))):
        res[name] = {"mse": mse(p, yte), "sign_acc": sign(p, yte)}
    res["mlp_mse_reduction_vs_hand"] = 1 - res["mlp"]["mse"] / res["hand"]["mse"]
    res["linear_mse_reduction_vs_hand"] = 1 - res["linear"]["mse"] / res["hand"]["mse"]
    log["test_vs_depth%d_labels" % a.test_depth] = res
    lin.export_c(os.path.join(ROOT, "engine", "weights", "linear.txt"))
    mlp.export_c(os.path.join(ROOT, "engine", "weights", "mlp.txt"))
    json.dump(mlp.to_json(), open(os.path.join(ROOT, "engine", "weights", "mlp.json"), "w"))
    json.dump(lin.to_json(), open(os.path.join(ROOT, "engine", "weights", "linear.json"), "w"))
    log["seconds"] = time.time() - t0
    json.dump(log, open(os.path.join(ROOT, "experiments", "results", "phase_a.json"), "w"), indent=1)
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
