"""Expectimax vs minimax against modelled learners (proposal Tier 2).

Opponents: noisy softmax players (one-ply values, temperature T_true), the learner model of levels_eval.py.
Our two agents search the same depth (3, and 2 for closer games against stronger learners) with the same hand-written evaluation:
  minimax   (alpha-beta, assumes best replies)
  expectimax (chance nodes from the softmax model, T fitted by maximum likelihood from 300 of the learner's moves)
Each pairing: 60 openings x both colours = 120 games. Reported: score and mean final kazan margin.
"""
import json, os, random, sys, statistics
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over, result
from toguz.search import Searcher
from toguz.evaluation import hand
from toguz.expectimax import ExpectimaxPlayer, softmax_probs, one_ply_values, fit_temperature
from toguz.levels import opening

class SoftmaxLearner:
    def __init__(self, T, rng): self.T, self.rng = T, rng
    def choose(self, s):
        pr = softmax_probs(one_ply_values(s), self.T); r = self.rng.random(); c = 0
        for m, p in pr.items():
            c += p
            if r <= c: return m
        return m

class Minimax:
    def __init__(self, d): self.d = d
    def choose(self, s): return Searcher(hand).search(s, self.d).move

def game(a, b, s):
    while not is_over(s):
        s, _ = apply_move(s, (a if s.to_move == 0 else b).choose(s))
    return s

out = {}
DEPTH = int(os.environ.get('DEPTH', 3)); TEMPS = [float(x) for x in os.environ.get('TEMPS', '1,4,12').split(',')]
for T_true in TEMPS:
    rng = random.Random(int(T_true * 100))
    # learner's moves for fitting T (random positions from its own games)
    sample, s = [], State()
    while len(sample) < 300:
        if is_over(s): s = State()
        m = SoftmaxLearner(T_true, rng).choose(s); sample.append((s, m)); s, _ = apply_move(s, m)
    T_hat = fit_temperature(sample)
    row = {"T_fitted": round(T_hat, 2)}
    for name, agent in (("minimax", Minimax(DEPTH)), ("expectimax", ExpectimaxPlayer(DEPTH, T_hat))):
        scores, margins = [], []
        for g in range(60):
            op = opening(random.Random(9000 + g))
            for side in (0, 1):
                L = SoftmaxLearner(T_true, random.Random(rng.random()))
                end = game(agent, L, op.copy()) if side == 0 else game(L, agent, op.copy())
                r = result(end); sc = r if side == 0 else 1 - r
                scores.append(sc); margins.append(end.kazan[side] - end.kazan[1 - side])
        row[name] = {"score": sum(scores) / len(scores), "mean_margin": statistics.mean(margins),
                     "margin_se": statistics.stdev(margins) / len(margins) ** 0.5}
    out[f"depth={DEPTH},T_true={T_true}"] = row
    print(T_true, row, flush=True)
path = os.path.join(ROOT, "experiments", "results", "expectimax.json")
old = json.load(open(path)) if os.path.exists(path) else {}
old.update(out); json.dump(old, open(path, "w"), indent=1)
