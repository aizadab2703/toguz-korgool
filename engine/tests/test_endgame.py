import random
from toguz.rules import State, legal_moves, apply_move, is_over
from toguz import endgame as eg


def brute(s, memo=None, open_=None):
    """Plain full-depth negamax on the real game (real kazans), returns final margin for side to move."""
    if is_over(s):
        p = s.to_move if s.to_move in (0, 1) else 0
        return None
    memo = {} if memo is None else memo
    open_ = set() if open_ is None else open_
    k = s.key()
    if k in memo:
        return memo[k]
    if k in open_:
        return s.kazan[s.to_move] - s.kazan[1 - s.to_move]
    open_.add(k)
    p = s.to_move
    best = None
    for m in legal_moves(s):
        t, _ = apply_move(s, m)
        if is_over(t):
            # finish: every remaining board korgool counted as the engine would (none should remain unless 82)
            v = t.kazan[p] - t.kazan[1 - p]
        else:
            r = brute(t, memo, open_)
            v = -r if t.to_move != p else r
        best = v if best is None or v > best else best
    open_.discard(k)
    memo[k] = best
    return best


def small_positions(n, limit, seed=1):
    rng = random.Random(seed)
    out = []
    while len(out) < n:
        s = State()
        while not is_over(s) and sum(s.holes) > limit:
            s, _ = apply_move(s, rng.choice(legal_moves(s)))
        if not is_over(s) and legal_moves(s):
            out.append(s)
    return out


def test_endgame_matches_brute_force_sign():
    for s in small_positions(40, 6):
        eg.TABLE.clear()
        m = eg.final_margin(s)
        b = brute(s)
        # brute force stops when someone reaches 82, so margins can differ, but the winner cannot
        assert (m > 0) == (b > 0) and (m < 0) == (b < 0), (s, m, b)
