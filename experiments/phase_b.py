"""Phase B: TreeStrap(minimax) (Veness et al., 2009) and the TD-Leaf(lambda) learning baseline
(Baxter et al., 2000), both starting from the Phase A network.

TreeStrap: for a position, expand the full minimax tree to depth D, evaluate all leaves with
the current network in one batch, back the values up, and train EVERY interior node towards its
backed-up minimax value. The network is no longer capped by the hand-written evaluation's labels.

TD-Leaf(lambda): play games with depth-D search; at each move take the leaf of the principal
variation and move its value towards the lambda-return of later leaf values.

  python experiments/phase_b.py --method treestrap --positions 20000 --depth 2
  python experiments/phase_b.py --method tdleaf --games 300 --depth 2
"""
import argparse, json, os, random, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over, result
from toguz.net import MLP, encode, NIN

W = os.path.join(ROOT, "engine", "weights")


def terminal_value(s: State, mover: int) -> float:
    a, b = s.kazan[mover], s.kazan[1 - mover]
    return 0.0 if a == b else (1.0 if a > b else -1.0)


def expand(root: State, depth: int):
    """All nodes of the full tree. Node = (state, parent index, depth). Leaves are depth==D or terminal."""
    nodes = [(root, -1, 0)]
    i = 0
    while i < len(nodes):
        s, _, d = nodes[i]
        if d < depth and not is_over(s):
            for h in legal_moves(s):
                nodes.append((apply_move(s, h)[0], i, d + 1))
        i += 1
    return nodes


def backup(net: MLP, nodes):
    """Minimax (negamax) values for every node, each from its own side to move's view."""
    n = len(nodes)
    kids = [[] for _ in range(n)]
    for i, (_, p, _) in enumerate(nodes):
        if p >= 0:
            kids[p].append(i)
    leaf = [i for i in range(n) if not kids[i]]
    val = np.zeros(n)
    nonterm = [i for i in leaf if not is_over(nodes[i][0])]
    if nonterm:
        val[nonterm] = net.predict(np.array([encode(nodes[i][0]) for i in nonterm]))
    for i in leaf:
        s = nodes[i][0]
        if is_over(s):
            parent_mover = nodes[nodes[i][1]][0].to_move if nodes[i][1] >= 0 else 0
            # value from the view of the side that would move here = opposite of parent mover
            val[i] = -terminal_value(s, parent_mover)
    for i in range(n - 1, -1, -1):
        if kids[i]:
            val[i] = max(-val[k] for k in kids[i])
    interior = [i for i in range(n) if kids[i]]
    return interior, val


def treestrap(net, states, depth, lr, batch=64, log=print):
    t0 = time.time()
    Xb, yb = [], []
    opt = Adam(net, lr)
    for j, s in enumerate(states):
        nodes = expand(s, depth)
        interior, val = backup(net, nodes)
        for i in interior:
            Xb.append(encode(nodes[i][0])); yb.append(val[i])
        if len(Xb) >= batch * 8:
            opt.step(np.array(Xb), np.array(yb)); Xb, yb = [], []
        if (j + 1) % 2000 == 0:
            log(f"treestrap {j + 1}/{len(states)} positions, {time.time() - t0:.0f}s")
    return net


class Adam:
    def __init__(self, net, lr):
        self.net, self.lr, self.t = net, lr, 0
        ps = self._params()
        self.m = [np.zeros_like(p) for p in ps]; self.v = [np.zeros_like(p) for p in ps]

    def _params(self):
        n = self.net
        return [n.W1, n.B1, n.W2, n.B2, n.W3, np.array([n.B3])]

    def step(self, X, y):
        g = self.net.grads(X, y)
        g[5] = np.array([g[5]])
        self.t += 1
        ps = self._params()
        for k in range(6):
            self.m[k] = 0.9 * self.m[k] + 0.1 * g[k]
            self.v[k] = 0.999 * self.v[k] + 0.001 * g[k] ** 2
            d = self.lr * (self.m[k] / (1 - 0.9 ** self.t)) / (np.sqrt(self.v[k] / (1 - 0.999 ** self.t)) + 1e-8)
            if k < 5:
                ps[k] -= d
            else:
                self.net.B3 -= float(d[0])


def pv_leaf(net, s, depth):
    """Best move and the PV leaf position (depth-limited full search with batched leaves)."""
    nodes = expand(s, depth)
    interior, val = backup(net, nodes)
    kids = {}
    for i, (_, p, _) in enumerate(nodes):
        kids.setdefault(p, []).append(i)
    i = 0
    first = None
    while i in kids:
        best = max(kids[i], key=lambda k: -val[k])
        if first is None:
            first = best
        i = best
    leaf_state = nodes[i][0]
    # the move from root to `first`
    move = next(h for h in legal_moves(s) if apply_move(s, h)[0].key() == nodes[first][0].key())
    sign = 1 if (nodes[i][2] % 2 == 0) else -1  # leaf value back to root mover's view
    return move, leaf_state, sign


def tdleaf(net, games, depth, lr, lam=0.7, seed=0, log=print):
    rng = random.Random(seed)
    opt = Adam(net, lr)
    t0 = time.time()
    for g in range(games):
        s = State(); leaves = []; signs = []; movers = []
        while not is_over(s) and s.ply < 300:
            if rng.random() < 0.1:
                h = rng.choice(legal_moves(s)); s = apply_move(s, h)[0]; continue
            h, leaf, sign = pv_leaf(net, s, depth)
            leaves.append(leaf); signs.append(sign); movers.append(s.to_move)
            s = apply_move(s, h)[0]
        if not leaves:
            continue
        X = np.array([encode(l) for l in leaves])
        v = net.predict(X) * np.array(signs)  # value from each move's mover view
        r = result(s); r = 0.5 if r is None else r
        # value in player-0 view
        v0 = np.array([vi if m == 0 else -vi for vi, m in zip(v, movers)])
        final = 2 * r - 1
        n = len(v0); targets0 = np.zeros(n); g_ret = final
        for t in range(n - 1, -1, -1):
            nxt = v0[t + 1] if t + 1 < n else final
            g_ret = (1 - lam) * nxt + lam * g_ret if t + 1 < n else final
            targets0[t] = g_ret
        tgt = np.array([t0_ if m == 0 else -t0_ for t0_, m in zip(targets0, movers)]) * np.array(signs)
        opt.step(X, np.clip(tgt, -1, 1))
        if (g + 1) % 50 == 0:
            log(f"tdleaf {g + 1}/{games} games, {time.time() - t0:.0f}s")
    return net


def sample_states(n, seed):
    rng = random.Random(seed); out = []
    while len(out) < n:
        s = State()
        for _ in range(rng.randint(0, 120)):
            if is_over(s): break
            s = apply_move(s, rng.choice(legal_moves(s)))[0]
        if not is_over(s):
            out.append(s)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["treestrap", "tdleaf"], default="treestrap")
    ap.add_argument("--positions", type=int, default=20000)
    ap.add_argument("--games", type=int, default=300)
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--name")
    ap.add_argument("--scratch", action="store_true", help="start from random weights instead of Phase A")
    a = ap.parse_args()
    net = MLP(seed=a.seed) if a.scratch else MLP.from_json(json.load(open(os.path.join(W, "mlp.json"))))
    t = time.time()
    if a.method == "treestrap":
        net = treestrap(net, sample_states(a.positions, a.seed), a.depth, a.lr)
        name = "mlp_treestrap"
    else:
        net = tdleaf(net, a.games, a.depth, a.lr, seed=a.seed)
        name = "mlp_tdleaf"
    name = a.name or name
    net.export_c(os.path.join(W, name + ".txt"))
    json.dump(net.to_json(), open(os.path.join(W, name + ".json"), "w"))
    print(json.dumps({"method": a.method, "seconds": time.time() - t, "saved": name}))
