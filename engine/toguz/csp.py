"""Constraint satisfaction (syllabus week 8): a class toguz korgool tournament.

A teacher wants a round-robin for a class: every pair of pupils plays once.
  Variables:  one per pair (a, b).
  Domain:     the rounds 0 .. R-1. R = n - 1 (the minimum) with no absences. With n even and n - 1 rounds
              every pupil plays every round, so any absence makes that impossible; one extra round is added then.
  Constraints:
    - binary: two pairs that share a pupil are in different rounds (a pupil plays once per round);
    - unary:  pupils marked unavailable in a round cannot play in it (absences);
    - global: at most `boards` games per round (the class has a limited number of boards).

Solvers, all from scratch:
  backtracking   chronological, variables in fixed order, no inference
  mrv_fc         minimum remaining values + forward checking
  mac            MRV + maintaining arc consistency with AC-3 after every assignment
  min_conflicts  local search: start from a random complete assignment, repeatedly move a
                 conflicted variable to the value with fewest conflicts (10% random moves)
"""
from __future__ import annotations
import itertools
import random
import time
from collections import deque
from typing import Dict, List, Optional, Set, Tuple

Pair = Tuple[int, int]


class Tournament:
    def __init__(self, n: int, boards: Optional[int] = None, absences: Optional[Dict[int, Set[int]]] = None, extra_rounds: int = 0):
        self.n = n + (n % 2)                       # a bye for odd classes
        self.R = self.n - 1 + (1 if absences else 0) + extra_rounds
        self.boards = boards or self.n // 2
        self.vars: List[Pair] = list(itertools.combinations(range(self.n), 2))
        absences = absences or {}
        self.domains: Dict[Pair, List[int]] = {
            v: [r for r in range(self.R) if r not in absences.get(v[0], set()) and r not in absences.get(v[1], set())]
            for v in self.vars}
        self.neighbours: Dict[Pair, List[Pair]] = {v: [u for u in self.vars if u != v and set(u) & set(v)] for v in self.vars}

    def consistent(self, v: Pair, r: int, assign: Dict[Pair, int]) -> bool:
        if any(assign.get(u) == r for u in self.neighbours[v]):
            return False
        return sum(1 for x in assign.values() if x == r) < self.boards

    def conflicts(self, v: Pair, r: int, assign: Dict[Pair, int]) -> int:
        c = sum(1 for u in self.neighbours[v] if assign.get(u) == r)
        load = sum(1 for u, x in assign.items() if x == r and u != v)
        return c + max(0, load + 1 - self.boards)

    def check(self, assign: Dict[Pair, int]) -> bool:
        if len(assign) != len(self.vars):
            return False
        return all(assign[v] in self.domains[v] and self.conflicts(v, assign[v], assign) == 0 for v in self.vars)


def ac3(t: Tournament, domains: Dict[Pair, List[int]], queue=None) -> bool:
    """Make every arc (x, y) between neighbouring pairs consistent: x = r needs some y ≠ r. Returns False on a wipe-out."""
    queue = deque(queue if queue is not None else [(x, y) for x in t.vars for y in t.neighbours[x]])
    while queue:
        x, y = queue.popleft()
        if len(domains[y]) == 1 and domains[y][0] in domains[x]:     # revise(x, y) for the ≠ constraint
            domains[x] = [r for r in domains[x] if r != domains[y][0]]
            if not domains[x]:
                return False
            queue.extend((z, x) for z in t.neighbours[x] if z != y)
    return True


def solve(t: Tournament, method: str = "mac", seed: int = 0, max_nodes: int = 200000) -> Tuple[Optional[Dict[Pair, int]], int]:
    """Returns (assignment or None, nodes = assignments tried)."""
    rng = random.Random(seed)
    nodes = 0
    if method == "min_conflicts":
        return min_conflicts(t, rng, max_steps=max_nodes)

    def select(assign, domains):
        left = [v for v in t.vars if v not in assign]
        if method == "backtracking":
            return left[0]
        return min(left, key=lambda v: (len(domains[v]), -len(t.neighbours[v])))   # MRV, degree tie-break

    def bt(assign, domains):
        nonlocal nodes
        if len(assign) == len(t.vars):
            return dict(assign)
        v = select(assign, domains)
        for r in list(domains[v]):
            if nodes >= max_nodes:
                return None
            nodes += 1
            if not t.consistent(v, r, assign):
                continue
            assign[v] = r
            new = {u: list(d) for u, d in domains.items()}
            new[v] = [r]
            ok = True
            if method in ("mrv_fc", "mac"):
                for u in t.neighbours[v]:
                    if u not in assign:
                        new[u] = [x for x in new[u] if x != r]
                        if not new[u]:
                            ok = False
                            break
                if ok and sum(1 for x in assign.values() if x == r) >= t.boards:   # round full: remove r elsewhere
                    for u in t.vars:
                        if u not in assign:
                            new[u] = [x for x in new[u] if x != r]
                            if not new[u]:
                                ok = False
                                break
            if ok and method == "mac":
                ok = ac3(t, new, [(u, v) for u in t.neighbours[v] if u not in assign])
            if ok:
                res = bt(assign, new)
                if res:
                    return res
            del assign[v]
        return None

    doms = {v: list(d) for v, d in t.domains.items()}
    if method == "mac" and not ac3(t, doms):
        return None, 0
    return bt({}, doms), nodes


def min_conflicts(t: Tournament, rng: random.Random, max_steps: int = 200000, noise: float = 0.1) -> Tuple[Optional[Dict[Pair, int]], int]:
    """Local search with random-walk noise (with probability `noise` a random value, to escape plateaus) and incremental counts: cnt[p][r] = games of pupil p in round r, load[r] = games in round r."""
    assign = {v: rng.choice(t.domains[v]) for v in t.vars}
    cnt = [[0] * t.R for _ in range(t.n)]
    load = [0] * t.R
    for (a, b), r in assign.items():
        cnt[a][r] += 1; cnt[b][r] += 1; load[r] += 1

    def conf(v, r):
        a, b = v
        own = 1 if assign[v] == r else 0
        return (cnt[a][r] - own) + (cnt[b][r] - own) + max(0, load[r] - own + 1 - t.boards)

    for step in range(max_steps):
        bad = [v for v in t.vars if conf(v, assign[v]) > 0]
        if not bad:
            return assign, step
        v = rng.choice(bad)
        r0 = assign[v]
        r1 = rng.choice(t.domains[v]) if rng.random() < noise else min(t.domains[v], key=lambda r: (conf(v, r), rng.random()))
        a, b = v
        cnt[a][r0] -= 1; cnt[b][r0] -= 1; load[r0] -= 1
        cnt[a][r1] += 1; cnt[b][r1] += 1; load[r1] += 1
        assign[v] = r1
    return None, max_steps


def rounds(t: Tournament, assign: Dict[Pair, int]) -> List[List[Pair]]:
    out = [[] for _ in range(t.R)]
    for v, r in sorted(assign.items(), key=lambda x: x[1]):
        out[r].append(v)
    return out
