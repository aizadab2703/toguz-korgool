"""Random games + search results for the TypeScript port to check itself against."""
import json, random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from toguz.rules import State, legal_moves, apply_move, is_over
from toguz.search import Searcher
from toguz.evaluation import Learned, baseline
from toguz.features import features
from toguz.hints import explain
rng = random.Random(42); L = Learned.load(); out = []
for g in range(60):
    s = State(); moves = []; checks = []
    while not is_over(s):
        h = rng.choice(legal_moves(s))
        if len(checks) < 3 and rng.random() < 0.1:
            checks.append({"ply": s.ply, "best_baseline_d3": Searcher(baseline).search(s, 3).score,
                           "features": features(s).tolist(), "hint_ru": explain(s, h, "ru")["text"], "h": h})
        moves.append(h); s = apply_move(s, h)[0]
    out.append({"moves": moves, "final": s.to_dict(), "checks": checks})
json.dump(out, open(sys.argv[1], "w"))
