"""Basic rule checks: run with `python -m pytest engine` or `python engine/test_rules.py`."""
import os, sys, random
sys.path.insert(0, os.path.dirname(__file__))
from rules import new, play, legal, over

def test_start_position():
    s = new()
    assert sum(s['b']) == 162 and legal(s) == list(range(9))

def test_korgools_are_conserved():
    random.seed(0)
    for _ in range(200):
        s = new()
        while not over(s):
            s = play(s, random.choice(legal(s)))
            assert sum(s['b']) + sum(s['k']) == 162

def test_single_korgool_moves_to_next_hole():
    s = new(); s['b'][0] = 1; s['b'][1] = 0
    t = play(s, 0)
    assert t['b'][0] == 0 and t['b'][1] == 1

def test_even_capture():
    s = new(); s['b'][3] = 15; s['b'][17] = 15  # last korgool lands on opponent hole 9 -> 16
    t = play(s, 3)
    assert t['k'][0] == 16 and t['b'][17] == 0

if __name__ == '__main__':
    for name, f in list(globals().items()):
        if name.startswith('test_'): f(); print('ok', name)
