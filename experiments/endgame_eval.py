"""Endgame tables experiment: same engine (hand eval, depth 3) with and without exact endgame solving,
playing out 40 endgame positions (9-12 korgools on board) with both colours."""
import json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over, result
from toguz.search import Searcher
from toguz.evaluation import hand

def positions(n, lo=11, hi=16, seed=7):
    rng, out = random.Random(seed), []
    while len(out) < n:
        s = State()
        target = rng.randint(lo, hi)
        while not is_over(s) and sum(s.holes) > target:
            s, _ = apply_move(s, rng.choice(legal_moves(s)))
        if not is_over(s) and legal_moves(s) and abs(s.kazan[0] - s.kazan[1]) <= 6:
            out.append(s)
    return out

def play(s, engines):
    s = s.copy()
    while not is_over(s):
        e = engines[s.to_move]
        e.tt.clear()
        m = e.search(s, 3).move
        s, _ = apply_move(s, m)
    return result(s)

ps = positions(40, 9, 12)
score = 0.0
for s in ps:
    for tb_side in (0, 1):
        eng = [Searcher(hand), Searcher(hand)]
        eng[tb_side] = Searcher(hand, endgame=True)
        r = play(s, eng)
        score += r if tb_side == 0 else 1 - r
games = 2 * len(ps)
out = {"games": games, "score_with_tables": score / games}
os.makedirs(os.path.join(os.path.dirname(__file__), "results"), exist_ok=True)
json.dump(out, open(os.path.join(os.path.dirname(__file__), "results", "endgame_tables.json"), "w"), indent=1)
print(out)
