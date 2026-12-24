"""Exact endgame solver (Tier 1: endgame tables).

When few korgools remain on the board, the rest of the game is solved exactly.
Because every korgool ends in some kazan, the final result only depends on how
the remaining board korgools are split, so the value of a position is:

    best net gain = (korgools the side to move will still collect) - (korgools the opponent will)

This value does not depend on the current kazan totals, which keeps the table
small: it is keyed by holes, tuz squares and side to move only. The 82-korgool
early finish never changes the winner (82 is a strict majority of 162), so
maximising the net gain is the same as playing for the win and then the margin.

Tables are filled by retrograde-style memoised solving: `build(k)` enumerates
reachable small positions on demand and stores every solved node, and
`save`/`load` keep the table as JSON for the app and the API.
"""
from __future__ import annotations
import json
from typing import Dict, Optional, Tuple
from .rules import State, legal_moves, apply_move, is_over

LIMIT = 8           # positions with at most this many korgools on board are solved exactly
Key = Tuple[Tuple[int, ...], Tuple[int, int], int]
TABLE: Dict[Key, Tuple[int, int]] = {}   # key -> (net gain for side to move, best move or -1)
_OPEN: set = set()                       # positions on the current path (a repeat is scored as 0)


def on_board(s: State) -> int:
    return sum(s.holes)


def _key(s: State) -> Key:
    return (tuple(s.holes), (s.tuz[0], s.tuz[1]), s.to_move)


def _neutral(s: State) -> State:
    """Same board, kazans reset to a level that can't end the game early."""
    return State(s.holes[:], [0, 0], s.tuz[:], s.to_move, s.ply)


def solve(s: State) -> Tuple[int, int]:
    """Exact (net gain for the side to move, best move) from this position on."""
    k = _key(s)
    hit = TABLE.get(k)
    if hit is not None:
        return hit
    if k in _OPEN:
        return (0, -1)
    _OPEN.add(k)
    p = s.to_move
    best, best_move = None, -1
    for m in legal_moves(s):
        t, _ = apply_move(_neutral(s), m)
        gain = t.kazan[p] - t.kazan[1 - p]           # collected on this move (incl. stuck finish)
        if t.to_move == -1 or on_board(t) == 0:
            v = gain
        else:
            v = gain - solve(t)[0] if t.to_move != p else gain + solve(t)[0]
        if best is None or v > best:
            best, best_move = v, m
    if best is None:                                  # no move: opponent takes their own row
        best = 0
    _OPEN.discard(k)
    TABLE[k] = (best, best_move)
    return TABLE[k]


def final_margin(s: State) -> Optional[int]:
    """Exact final kazan margin for the side to move, or None if too many korgools remain."""
    if is_over(s) or on_board(s) > LIMIT:
        return None
    p = s.to_move
    return s.kazan[p] - s.kazan[1 - p] + solve(s)[0]


def probe(s: State) -> Optional[float]:
    """Search-compatible score: ±1000-based win/loss like the searcher's terminal scores, 0 for a draw."""
    m = final_margin(s)
    if m is None:
        return None
    if m == 0:
        return 0.0
    return (1000.0 + abs(m)) * (1 if m > 0 else -1)


def save(path: str) -> None:
    json.dump([[list(h), list(t), mv, v, b] for (h, t, mv), (v, b) in TABLE.items()], open(path, "w"))


def load(path: str) -> None:
    for h, t, mv, v, b in json.load(open(path)):
        TABLE[(tuple(h), (t[0], t[1]), mv)] = (v, b)
