"""Puzzle search (syllabus weeks 2-3; proposal Tier 2 'Search'): BFS vs A* on generated puzzles.
Both must return solutions of the same (shortest) length; A* should expand fewer nodes."""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.puzzles import generate, solve
ps = generate(40, seed=3, max_moves=2)
rows, same = [], 0
tb = ta = 0.0
for p in ps:
    t = time.time(); b = solve(p.state, p.goal, 3, astar=False); tb += time.time() - t
    t = time.time(); a = solve(p.state, p.goal, 3, astar=True); ta += time.time() - t
    same += (b[0] is None and a[0] is None) or (b[0] is not None and a[0] is not None and len(b[0]) == len(a[0]))
    rows.append((b[1], a[1]))
nb, na = sum(r[0] for r in rows), sum(r[1] for r in rows)
out = {"puzzles": len(ps), "same_solution_length": same, "nodes_bfs": nb, "nodes_astar": na,
       "node_reduction": 1 - na / nb, "seconds_bfs": round(tb, 2), "seconds_astar": round(ta, 2)}
json.dump(out, open(os.path.join(ROOT, "experiments", "results", "puzzle_search.json"), "w"), indent=1); print(out)
