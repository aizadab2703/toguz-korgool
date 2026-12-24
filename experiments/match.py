"""Engine matches with the C search (proposal Section 8.1).

200 openings (4 random plies) x both colours = 400 games per comparison.
  python experiments/match.py --a mlp --b hand --depth 3
  python experiments/match.py --a mlp --b hand --ms 50          # equal time per move
Evaluations: hand | linear | mlp.
"""
import argparse, json, math, os, random, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, "engine", "csrc", "tk")
def setup(a, b):
    """Map evaluation names to C eval codes; any name other than hand/linear is weights/<name>.txt (an MLP)."""
    codes, lines, slot = {}, "", 0
    for name in (a, b):
        if name in codes:
            continue
        if name in ("hand", "greedy", "random"):      # greedy = depth 1 with kazan gain; random = depth 0 (random mover)
            codes[name] = 0
        elif name == "linear":
            codes[name] = 1; lines += f"weights 0 {os.path.join(ROOT, 'engine', 'weights', 'linear.txt')}\n"
        else:
            codes[name] = 2 + slot; lines += f"weights {slot} {os.path.join(ROOT, 'engine', 'weights', name + '.txt')}\n"; slot += 1
    return codes, lines


def run_games(a, b, depth_a, depth_b, ms, openings):
    """Each opening is played twice: A as player 0, then A as player 1."""
    EV, inp = setup(a, b)
    for op in openings:
        o = " ".join(map(str, op))
        inp += f"clear\nplay {depth_a} {EV[a]} {depth_b} {EV[b]} {ms} 0 {len(op)} {o}\n"
        inp += f"clear\nplay {depth_b} {EV[b]} {depth_a} {EV[a]} {ms} 0 {len(op)} {o}\n"
    out = [l for l in subprocess.run([BIN], input=inp, capture_output=True, text=True, check=True).stdout.split("\n") if l and l != "ok"]
    scores = []
    for i, l in enumerate(out):
        r = float(l.split()[2])
        scores.append(r if i % 2 == 0 else 1 - r)
    return scores


def summarize(scores):
    n = len(scores); p = sum(scores) / n
    se = math.sqrt(max(p * (1 - p), 1e-9) / n)
    elo = lambda x: -400 * math.log10(1 / min(max(x, 1e-3), 1 - 1e-3) - 1)
    z = (p - 0.5) / math.sqrt(0.25 / n)
    return {"games": n, "score": p, "ci95": [p - 1.96 * se, p + 1.96 * se], "elo": elo(p),
            "elo_ci95": [elo(p - 1.96 * se), elo(p + 1.96 * se)], "p_value_two_sided": math.erfc(abs(z) / math.sqrt(2)),
            "wins": sum(1 for s in scores if s == 1), "draws": sum(1 for s in scores if s == 0.5), "losses": sum(1 for s in scores if s == 0)}


def match(a, b, depth=3, depth_b=None, ms=0, pairs=200, seed=1, workers=2):
    rng = random.Random(seed)
    openings = [[rng.randrange(9) for _ in range(4)] for _ in range(pairs)]
    chunks = [openings[i::workers] for i in range(workers)]
    with ThreadPoolExecutor(workers) as ex:
        parts = list(ex.map(lambda c: run_games(a, b, depth, depth_b or depth, ms, c), chunks))
    return summarize([s for p in parts for s in p])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="mlp"); ap.add_argument("--b", default="hand")
    ap.add_argument("--depth", type=int, default=3); ap.add_argument("--ms", type=int, default=0)
    ap.add_argument("--pairs", type=int, default=200)
    ap.add_argument("--out")
    x = ap.parse_args()
    r = match(x.a, x.b, x.depth, ms=x.ms, pairs=x.pairs)
    r.update({"a": x.a, "b": x.b, "depth": x.depth, "ms_per_move": x.ms})
    print(json.dumps(r, indent=1))
    if x.out:
        json.dump(r, open(x.out, "w"), indent=1)
