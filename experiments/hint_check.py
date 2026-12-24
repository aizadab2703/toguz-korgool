"""Logic checker evaluation (proposal Section 6.5, Tier 1 'Logic'): over positions from varied games,
the search (TD-Leaf network, depth 3) picks a move and the hint pipeline explains it.
Reports how many proposed concepts the knowledge base proves, how many are decisive,
and the share of shown sentences confirmed by the checker (target 100%)."""
import json, os, random, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over
from toguz.search import Searcher
from toguz.net import MLP
from toguz.hints import explain, propose, prove

net = MLP.from_json(json.load(open(os.path.join(ROOT, "engine", "weights", "mlp_tdleaf.json"))))
rng = random.Random(11)
positions = []
while len(positions) < 300:
    s = State()
    for _ in range(rng.randint(2, 80)):
        if is_over(s): break
        s, _ = apply_move(s, rng.choice(legal_moves(s)))
    if not is_over(s) and len(legal_moves(s)) > 1:
        positions.append(s)

kinds, proposed, proved, shown, verified, all_moves_agree, all_moves = collections.Counter(), 0, 0, 0, 0, 0, 0
for s in positions:
    res = Searcher(net).search(s, 3)
    out = explain(s, res.move, res.scores, 3, "ky")
    proposed += len(out["true"]) + len(out["dropped"]); proved += len(out["true"])
    shown += len(out["shown"]); verified += sum(prove(s, res.move, tuple(c)) for c in out["shown"])
    kinds.update(c[0] for c in out["shown"]) if out["shown"] else kinds.update(["search_only"])
    for h in legal_moves(s):                       # the KB against the engine on every legal move, not only the best
        ps = propose(s, h); all_moves += len(ps); all_moves_agree += sum(prove(s, h, c) for c in ps)
out = {"positions": len(positions), "proposed_concepts_best_move": proposed, "proved_by_kb": proved,
       "shown_true_and_decisive": shown, "shown_confirmed_share": verified / max(shown, 1),
       "kb_engine_agreement_all_moves": all_moves_agree / max(all_moves, 1), "concepts_checked_all_moves": all_moves,
       "hints_by_kind": dict(kinds), "true_but_not_decisive": proved - shown}
json.dump(out, open(os.path.join(ROOT, "experiments", "results", "hint_check.json"), "w"), indent=1); print(out)
