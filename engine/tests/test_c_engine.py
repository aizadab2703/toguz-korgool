"""The C search must play by exactly the same rules and find the same scores as the Python engine."""
import os, random, subprocess
from toguz.rules import State, legal_moves, apply_move, is_over
from toguz.search import Searcher
from toguz.evaluation import hand

BIN = os.path.join(os.path.dirname(__file__), "..", "csrc", "tk")


def line(s):
    return " ".join(map(str, s.holes + s.kazan + s.tuz + [s.to_move]))


def test_c_matches_python_search():
    rng = random.Random(11)
    states = []
    for _ in range(40):
        s = State()
        for _ in range(rng.randint(0, 80)):
            if is_over(s): break
            s = apply_move(s, rng.choice(legal_moves(s)))[0]
        if not is_over(s):
            states.append(s)
    inp = "".join(f"clear\nlabel 4 0 {line(s)}\n" for s in states)
    out = subprocess.run([BIN], input=inp, capture_output=True, text=True).stdout.split("\n")
    vals = [l for l in out if l and l != "ok"]
    for s, l in zip(states, vals):
        v = float(l.split()[0])
        py = Searcher(hand).search(s, 4).score
        assert abs(v - py) < 1e-6, (s, v, py)
