"""Level control and Glicko ratings (proposal Tier 1: 'learners' win rate within the 50-70% band';
'predictive log loss of match outcomes vs a constant baseline').

1. Twelve AI levels: depth-2 search, softmax over root scores with temperature T.
2. Calibration: every pair of levels plays 40 games (20 openings, both colours). Level ratings are
   fitted by Bradley-Terry maximum likelihood on the first 70% of games (in random order).
3. Glicko check: the remaining 30% of games are predicted from Glicko ratings learned online on the
   first 70%; log loss is compared with a constant 0.5 predictor.
4. Simulated learners: softmax players of four different strengths (the human modelled as a noisy
   softmax player, proposal Section 6.5). Each plays 100 games against the level the controller picks
   from the learner's Glicko rating (target 60%). Reported: win rate over games 21-100 (80 games), against a
   fixed middle level as the non-adaptive baseline.
"""
import json, math, os, random, sys, itertools
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.evaluation import hand
from toguz.levels import SoftmaxPlayer, play, opening, Controller
from toguz.glicko import Rating, update, predict

rng = random.Random(2026)
TEMPS = [0, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16, 40]
level = lambda k: SoftmaxPlayer(2, TEMPS[k], hand, random.Random(rng.random()))
K = len(TEMPS)

games = []
for i, j in itertools.combinations(range(K), 2):
    for g in range(20):
        op = opening(random.Random(1000 * i + 37 * j + g))
        games.append((i, j, play(level(i), level(j), op.copy())))
        games.append((j, i, play(level(j), level(i), op.copy())))
rng.shuffle(games)
cut = int(0.7 * len(games)); fit, held = games[:cut], games[cut:]

# Bradley-Terry by gradient ascent on the log likelihood (ratings in Elo units, mean 1000)
r = [1000.0] * K
for _ in range(3000):
    grad = [0.0] * K
    for a, b, s in fit:
        p = 1 / (1 + 10 ** ((r[b] - r[a]) / 400))
        grad[a] += s - p; grad[b] -= s - p
    r = [x + 8 * gx for x, gx in zip(r, grad)]
    m = sum(r) / K; r = [x - m + 1000 for x in r]
levels = {k: Rating(r[k], 40.0) for k in range(K)}

# online Glicko on the fit games, then predict held-out games
G = {k: Rating() for k in range(K)}
for a, b, s in fit:
    ra, rb = G[a], G[b]
    G[a], G[b] = update(ra, rb, s), update(rb, ra, 1 - s)
eps = 1e-6
ll = lambda p, s: -(s * math.log(max(p, eps)) + (1 - s) * math.log(max(1 - p, eps)))
loss_glicko = sum(ll(predict(G[a], G[b]), s) for a, b, s in held) / len(held)
loss_const = sum(ll(0.5, s) for a, b, s in held) / len(held)

# simulated learners
LEARNERS = {"beginner": (1, 6.0), "casual": (1, 1.5), "club": (2, 2.0), "strong": (2, 0.5)}
sim = {}
for name, (d, T) in LEARNERS.items():
    out = {}
    for mode in ("adaptive", "fixed_middle"):
        c = Controller(levels, 0.6)
        lrng = random.Random(hash(name) % 1000)
        scores, chosen = [], []
        for g in range(100):
            k = c.choose_level() if mode == "adaptive" else K // 2
            learner = SoftmaxPlayer(d, T, hand, random.Random(lrng.random()))
            op = opening(random.Random(5000 + g))
            s = play(learner, level(k), op) if g % 2 == 0 else 1 - play(level(k), learner, op)
            c.record(k, s); scores.append(s); chosen.append(k)
        late = scores[20:]
        out[mode] = {"win_rate_games_21_100": sum(late) / len(late), "levels_used": chosen[20:],
                     "final_rating": round(c.learner.r), "final_rd": round(c.learner.rd)}
    sim[name] = out

inside = sum(1 for v in sim.values() if 0.5 <= v["adaptive"]["win_rate_games_21_100"] <= 0.7)
inside_fixed = sum(1 for v in sim.values() if 0.5 <= v["fixed_middle"]["win_rate_games_21_100"] <= 0.7)
res = {"temperatures": TEMPS, "level_ratings": {f"T={TEMPS[k]}": round(r[k]) for k in range(K)},
       "calibration_games": len(games), "heldout_games": len(held),
       "log_loss_glicko": loss_glicko, "log_loss_constant_0.5": loss_const,
       "learners": sim, "learners_in_50_70_band_adaptive": f"{inside}/{len(sim)}",
       "learners_in_50_70_band_fixed": f"{inside_fixed}/{len(sim)}"}
json.dump(res, open(os.path.join(ROOT, "experiments", "results", "levels_glicko.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "learners"}, indent=1))
for n, v in sim.items(): print(n, {m: round(x["win_rate_games_21_100"], 2) for m, x in v.items()})
