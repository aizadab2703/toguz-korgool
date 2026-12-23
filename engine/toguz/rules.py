"""Toguz Korgool rules (1949 tournament rules).

Board: 18 holes. Indices 0-8 are player 0's holes 1..9, 9-17 are player 1's holes 1..9.
Sowing goes in increasing index order (mod 18), i.e. counter-clockwise.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

N = 9
TOTAL = 162
WIN = 82


@dataclass
class State:
    holes: List[int] = field(default_factory=lambda: [9] * 18)
    kazan: List[int] = field(default_factory=lambda: [0, 0])
    tuz: List[int] = field(default_factory=lambda: [-1, -1])  # tuz[p] = board index owned by player p, -1 if none
    to_move: int = 0
    ply: int = 0

    def copy(self) -> "State":
        return State(self.holes[:], self.kazan[:], self.tuz[:], self.to_move, self.ply)

    def key(self) -> Tuple:
        return (tuple(self.holes), tuple(self.kazan), tuple(self.tuz), self.to_move)

    def to_dict(self) -> dict:
        return {"holes": self.holes, "kazan": self.kazan, "tuz": self.tuz, "to_move": self.to_move, "ply": self.ply}

    @staticmethod
    def from_dict(d: dict) -> "State":
        return State(list(d["holes"]), list(d["kazan"]), list(d["tuz"]), d["to_move"], d.get("ply", 0))


def side(i: int) -> int:
    return 0 if i < N else 1


def own_range(p: int) -> range:
    return range(p * N, p * N + N)


def tuz_owner(s: State, i: int) -> int:
    if s.tuz[0] == i:
        return 0
    if s.tuz[1] == i:
        return 1
    return -1


def legal_moves(s: State) -> List[int]:
    """Moves are hole numbers 0..8 relative to the side to move."""
    base = s.to_move * N
    return [h for h in range(N) if s.holes[base + h] > 0 and tuz_owner(s, base + h) == -1]


@dataclass
class MoveResult:
    last: int          # board index of the last korgool
    captured: int      # korgools captured from the last hole (even rule)
    tuz_made: int      # board index of the new tuz, or -1
    to_tuz: List[int]  # korgools dropped into tuz holes during sowing, per owner


def apply_move(s: State, h: int) -> Tuple[State, MoveResult]:
    p = s.to_move
    start = p * N + h
    if not (0 <= h < N) or s.holes[start] == 0 or tuz_owner(s, start) != -1:
        raise ValueError(f"illegal move {h + 1}")
    t = s.copy()
    n = t.holes[start]
    t.holes[start] = 0
    to_tuz = [0, 0]
    if n == 1:
        i = (start + 1) % 18
        stones, pos = 1, i
        positions = [i]
    else:
        positions = [(start + k) % 18 for k in range(n)]
    for i in positions:
        o = tuz_owner(t, i)
        if o != -1:
            t.kazan[o] += 1
            to_tuz[o] += 1
        else:
            t.holes[i] += 1
    last = positions[-1]
    captured = 0
    tuz_made = -1
    if side(last) != p and tuz_owner(t, last) == -1:
        c = t.holes[last]
        if c % 2 == 0:
            captured = c
            t.kazan[p] += c
            t.holes[last] = 0
        elif c == 3 and can_make_tuz(t, p, last):
            tuz_made = last
            t.tuz[p] = last
            t.kazan[p] += 3
            t.holes[last] = 0
    t.to_move = 1 - p
    t.ply += 1
    finish_if_stuck(t)
    return t, MoveResult(last, captured, tuz_made, to_tuz)


def can_make_tuz(s: State, p: int, i: int) -> bool:
    if s.tuz[p] != -1:
        return False
    if i % N == N - 1:  # not the 9th hole
        return False
    o = s.tuz[1 - p]
    if o != -1 and o % N == i % N:  # not the hole opposite... same number as opponent's tuz
        return False
    return True


def finish_if_stuck(s: State) -> None:
    """At syroo: if the side to move has no legal move, the opponent collects their own korgools."""
    if is_over(s):
        return
    if not legal_moves(s):
        q = 1 - s.to_move
        for i in own_range(q):
            if tuz_owner(s, i) == -1:
                s.kazan[q] += s.holes[i]
                s.holes[i] = 0
        s.to_move = -1  # game finished marker


def is_over(s: State) -> bool:
    return s.to_move == -1 or s.kazan[0] >= WIN or s.kazan[1] >= WIN or (s.kazan[0] == 81 and s.kazan[1] == 81)


def result(s: State) -> Optional[float]:
    """1.0 if player 0 won, 0.0 if player 1 won, 0.5 draw, None if not over."""
    if not is_over(s):
        return None
    if s.kazan[0] > s.kazan[1]:
        return 1.0
    if s.kazan[1] > s.kazan[0]:
        return 0.0
    return 0.5


def check_invariant(s: State) -> bool:
    return sum(s.holes) + sum(s.kazan) == TOTAL
