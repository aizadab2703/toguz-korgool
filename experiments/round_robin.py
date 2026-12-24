"""Round-robin tournament (proposal Section 8.1, 'Rating' and 'Ablation' rows).

Agents: random mover; greedy replica of Nurbekova et al. (2023) (depth 1, takes the largest immediate gain);
and depth-3 alpha-beta with each evaluation: hand-written, linear (Phase A), MLP (Phase A),
MLP + TreeStrap (Phase B), MLP + TD-Leaf, small MLP, and TD-Leaf and TreeStrap
trained from random weights (the learning baselines, no Phase A). Every pair plays 50 openings x both colours.
Ratings: Bradley-Terry maximum likelihood in Elo units, hand-written = 1000, with 95% bootstrap intervals.
"""
import itertools, json, math, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "experiments"))
from match import run_games
from concurrent.futures import ThreadPoolExecutor

AGENTS = {"random": 0, "greedy": 1, "hand": 3, "linear": 3, "mlp": 3, "mlp_treestrap": 3, "mlp_tdleaf": 3, "mlp_small": 3,
          "mlp_tdleaf_scratch": 3, "mlp_treestrap_scratch": 3}
PAIRS = int(os.environ.get("PAIRS", 50))
rng = random.Random(7)
openings = [[rng.randrange(9) for _ in range(4)] for _ in range(PAIRS)]
names = list(AGENTS)
jobs = list(itertools.combinations(names, 2))

def run(pair):
    a, b = pair
    sc = run_games(a, b, AGENTS[a], AGENTS[b], 0, openings)
    return a, b, sc

games = []
with ThreadPoolExecutor(2) as ex:
    for a, b, sc in ex.map(run, jobs):
        games += [(a, b, s) for s in sc]
        print(f"{a} vs {b}: {sum(sc)/len(sc):.3f}", flush=True)

def fit(gs, iters=2000):
    idx = {n: i for i, n in enumerate(names)}; r = [0.0] * len(names)
    for _ in range(iters):
        g = [0.0] * len(names)
        for a, b, s in gs:
            p = 1 / (1 + 10 ** ((r[idx[b]] - r[idx[a]]) / 400))
            g[idx[a]] += s - p; g[idx[b]] -= s - p
        r = [max(min(x + 400 * gx / len(gs) * len(names), 3000), -3000) for x, gx in zip(r, g)]
        off = 1000 - r[idx["hand"]]; r = [x + off for x in r]
    return dict(zip(names, r))

elo = fit(games)
boot = {n: [] for n in names}
for b in range(100):
    sample = [games[random.randrange(len(games))] for _ in games]
    for n, v in fit(sample, 600).items():
        boot[n].append(v)
ci = {n: [sorted(v)[2], sorted(v)[97]] for n, v in boot.items()}
table = {}
for a, b, s in games:
    table.setdefault(f"{a} vs {b}", []).append(s)
res = {"games_per_pair": 2 * PAIRS, "total_games": len(games),
       "elo": {n: round(elo[n]) for n in sorted(names, key=lambda n: -elo[n])},
       "elo_ci95": {n: [round(x) for x in ci[n]] for n in names},
       "pair_scores": {k: round(sum(v) / len(v), 3) for k, v in table.items()}}
json.dump(res, open(os.path.join(ROOT, "experiments", "results", "round_robin.json"), "w"), indent=1)
print(json.dumps(res["elo"], indent=1))
