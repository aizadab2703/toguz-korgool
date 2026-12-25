"""CSP solvers on class tournaments (proposal Tier 2 'CSP'). For 8 to 16 pupils with the minimum number
of rounds (n-1; n when there are absences), with and without two absences, compare four solvers: assignments tried, time, and whether the
schedule passes an independent check. Budget: 50,000 assignments (or local-search steps)."""
import json, os, random, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.csp import Tournament, solve
out = {}
for n in (8, 10, 12, 14, 16):
    row = {}
    for method in ("backtracking", "mrv_fc", "mac", "min_conflicts"):
        res = []
        for seed in range(4):
            rng = random.Random(100 * n + seed)
            absences = {rng.randrange(n): {rng.randrange(n)} for _ in range(2)} if seed % 2 else None
            t = Tournament(n, absences=absences)
            t0 = time.time(); a, nodes = solve(t, method, seed=seed, max_nodes=50000); dt = time.time() - t0
            res.append({"solved": a is not None and t.check(a), "nodes": nodes, "seconds": round(dt, 3)})
        row[method] = {"solved": f"{sum(r['solved'] for r in res)}/4", "mean_nodes": round(sum(r['nodes'] for r in res) / 4),
                       "mean_seconds": round(sum(r['seconds'] for r in res) / 4, 3)}
    out[f"n={n}"] = row
    print(n, row, flush=True)
json.dump(out, open(os.path.join(ROOT, "experiments", "results", "csp_tournament.json"), "w"), indent=1)
