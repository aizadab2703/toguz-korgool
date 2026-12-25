"""HMM skill tracking with EM (proposal Tier 2 'Bayesian methods').

Data: 240 sessions of 60 moves by simulated learners whose true skill changes during the session
(low → medium → high, at random times). A learner of skill k plays a softmax over depth-2 search scores
with temperature 12 (low), 3 (medium) or 0.5 (high). Each move is graded against the engine's best move
(blunder / mistake / good / best) — exactly what the app can observe.
Compared on 60 held-out sessions:
  hand-set model (the app's starting numbers), EM from that start, EM from 5 random starts (best kept);
  held-out log likelihood per move, and accuracy of the Viterbi skill path against the true skill.
"""
import itertools, json, os, random, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over
from toguz.search import Searcher, softmax_pick
from toguz.evaluation import hand
from toguz.extras import move_quality
from toguz.hmm import HMM, default_skill_model, QUALITY

TEMPS = [12.0, 3.0, 0.5]
rng = random.Random(4)

def session(n=60):
    s, k = State(), 0
    switch = sorted(rng.sample(range(10, n - 5), 2))
    states, obs = [], []
    for t in range(n):
        if is_over(s): s = State()
        if t in switch and k < 2: k += 1
        res = Searcher(hand).search(s, 2)
        m = softmax_pick(res.scores, TEMPS[k], rng)
        obs.append(QUALITY.index(move_quality(res.score, res.scores[m]))); states.append(k)
        s, _ = apply_move(s, m)
    return states, obs

data = [session() for _ in range(300)]
train, test = data[:240], data[240:]
tr_obs = [o for _, o in train]; te_obs = [o for _, o in test]
nmoves = sum(len(o) for o in te_obs)

def viterbi_acc(model):
    best = 0
    for perm in itertools.permutations(range(3)):            # hidden labels are only identified up to order
        ok = sum(perm[p] == s for st, o in test for p, s in zip(model.viterbi(o), st))
        best = max(best, ok)
    return best / nmoves

out = {}
hand_m = default_skill_model()
out["hand_set"] = {"heldout_ll_per_move": hand_m.log_likelihood(te_obs) / nmoves, "viterbi_accuracy": viterbi_acc(hand_m)}
em_h = default_skill_model(); hist = em_h.baum_welch(tr_obs, iters=100)
out["em_from_hand_set"] = {"heldout_ll_per_move": em_h.log_likelihood(te_obs) / nmoves, "viterbi_accuracy": viterbi_acc(em_h),
                           "iterations": len(hist), "train_ll_first_last": [hist[0], hist[-1]],
                           "monotone": all(b >= a - 1e-6 * abs(a) for a, b in zip(hist, hist[1:]))}
best = None
for seed in range(5):
    m = HMM.random(3, 4, np.random.default_rng(seed)); h = m.baum_welch(tr_obs, iters=100)
    if best is None or h[-1] > best[1][-1]: best = (m, h)
m, h = best
out["em_from_random_best_of_5"] = {"heldout_ll_per_move": m.log_likelihood(te_obs) / nmoves, "viterbi_accuracy": viterbi_acc(m)}
out["uniform_baseline_ll_per_move"] = float(np.log(1 / 4))
out["learned_emissions_low_med_high"] = np.round(em_h.B, 3).tolist()
out["true_quality_rates_by_skill"] = [np.round(np.bincount([o for st, ob in train for s, o in zip(st, ob) if s == k], minlength=4) /
                                      max(1, sum(1 for st, _ in train for s in st if s == k)), 3).tolist() for k in range(3)]
json.dump(out, open(os.path.join(ROOT, "experiments", "results", "hmm_em.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
