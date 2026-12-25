"""n-gram move model and k-means play styles (proposal Tier 2; syllabus weeks 6 and 12).

Games between four kinds of players, each a different 'style':
  greedy   one-ply, always the largest immediate gain
  cautious depth-2 minimax with the hand-written evaluation
  sower    usually plays its fullest hole (softmax over hole size, T = 1)
  random   uniform over legal moves
600 games, every style against every style. Moves are recorded for the n-gram model; each (player, game)
gives a feature vector for k-means.
"""
import json, os, random, sys, itertools, collections
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over
from toguz.search import Searcher, softmax_pick
from toguz.evaluation import hand
from toguz.ngram import NGram
from toguz.styles import game_features, standardise, kmeans, silhouette, FEATURES

rng = random.Random(12)
def greedy(s):
    v = {m: apply_move(s, m)[1].captured + 6 * (apply_move(s, m)[1].tuz_made != -1) for m in legal_moves(s)}
    best = max(v.values()); return rng.choice([m for m in v if v[m] == best])
def cautious(s): return Searcher(hand).search(s, 2).move
def sower(s):
    b = s.to_move * 9; return softmax_pick({m: float(s.holes[b + m]) for m in legal_moves(s)}, 1.0, rng)
def rand(s): return rng.choice(legal_moves(s))
STYLES = {"greedy": greedy, "cautious": cautious, "sower": sower, "random": rand}

games = []
for g in range(600):
    a, b = rng.choice(list(STYLES)), rng.choice(list(STYLES))
    s = State(); states, moves = [], []
    while not is_over(s) and len(moves) < 300:
        m = STYLES[a if s.to_move == 0 else b](s); states.append(s); moves.append(m); s, _ = apply_move(s, m)
    games.append((a, b, states, moves))

# ---- n-gram: tokens are holes 1-9; legal sets for each position, for a fair perplexity
seqs = [[m + 1 for m in mv] for _, _, _, mv in games]
legal = [[[h + 1 for h in legal_moves(s)] for s in st] for _, _, st, _ in games]
tr, dv, te = slice(0, 420), slice(420, 510), slice(510, 600)
res_ng = {"uniform_over_legal": float(np.exp(np.mean([np.log(len(l)) for L in legal[te] for l in L])))}
for n in (1, 2, 3):
    m = NGram(n, k=0.1).fit(seqs[tr])
    if n == 3: m.tune_lambdas(seqs[dv], legal[dv], steps=10)
    elif n == 2: m.lambdas = [0.3, 0.7]
    res_ng[f"{n}-gram"] = m.perplexity(seqs[te], legal[te])
res_ng["3-gram_lambdas"] = m.lambdas

# ---- k-means on (player, game) style vectors
X, y = [], []
for a, b, st, mv in games:
    X.append(game_features(st, mv, 0)); y.append(a)
    X.append(game_features(st, mv, 1)); y.append(b)
X = np.array(X); Z, mu, sd = standardise(X)
sil = {}
for k in range(2, 7):
    lab, C, inertia = kmeans(Z, k, seed=0)
    idx = np.random.default_rng(0).choice(len(Z), 600, replace=False)
    sil[k] = silhouette(Z[idx], lab[idx])
k_best = max(sil, key=sil.get)
lab, C, _ = kmeans(Z, 4, seed=0)
purity = sum(collections.Counter(np.array(y)[lab == j]).most_common(1)[0][1] for j in range(4)) / len(y)
clusters = {int(j): dict(collections.Counter(np.array(y)[lab == j])) for j in range(4)}
centres = {int(j): dict(zip(FEATURES, np.round(C[j] * sd + mu, 2).tolist())) for j in range(4)}
out = {"ngram_perplexity_heldout": res_ng, "kmeans_silhouette_by_k": sil, "k_best_by_silhouette": k_best,
       "purity_k4": purity, "clusters_k4_true_styles": clusters, "cluster_centres_k4": centres}
json.dump(out, open(os.path.join(ROOT, "experiments", "results", "ngram_styles.json"), "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
