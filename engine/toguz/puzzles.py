"""Puzzle generation with search (weeks 2-3).

Goal: reach a target kazan gain or make a tuz in as few OWN moves as possible, assuming the
opponent replies with the engine's best move (so each own move has one successor).
BFS gives the shortest solution; A* uses an admissible heuristic to expand fewer nodes.
"""
from __future__ import annotations
import heapq
import itertools
import random
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple
from .rules import State, legal_moves, apply_move, is_over
from .search import Searcher
from .evaluation import baseline

MAX_CAPTURE_PER_MOVE = 40


@dataclass
class Puzzle:
    state: State
    goal: str           # "tuz" or "capture:<n>"
    solution: List[int]
    nodes: int


def reply(s: State) -> Optional[State]:
    if is_over(s):
        return None
    m = Searcher(baseline).search(s, 1).move
    return apply_move(s, m)[0]


def goal_reached(start: State, s: State, goal: str) -> bool:
    p = start.to_move
    if goal == "tuz":
        return s.tuz[p] != -1 and start.tuz[p] == -1
    need = int(goal.split(":")[1])
    return s.kazan[p] - start.kazan[p] >= need


def heuristic(start: State, s: State, goal: str) -> int:
    """Admissible lower bound on own moves still needed.
    0 if the goal is already met; 1 if some legal move reaches it now; otherwise at least 2.
    (If no single move from s reaches the goal, a solution from s needs two or more own moves.)"""
    if goal_reached(start, s, goal):
        return 0
    if is_over(s) or s.to_move != start.to_move:
        return 1
    for h in legal_moves(s):
        if goal_reached(start, apply_move(s, h)[0], goal):
            return 1
    return 2


def solve(start: State, goal: str, max_moves: int = 3, astar: bool = False) -> Tuple[Optional[List[int]], int, int]:
    """Returns (shortest solution, nodes expanded, number of shortest solutions)."""
    counter = itertools.count()
    frontier = [(0, next(counter), start, [])]
    nodes = 0
    found: List[List[int]] = []
    best_len = None
    while frontier:
        f, _, s, path = heapq.heappop(frontier)
        if best_len is not None and len(path) > best_len:
            break
        nodes += 1
        if path and goal_reached(start, s, goal):
            best_len = len(path)
            found.append(path)
            continue
        if len(path) >= max_moves or is_over(s):
            continue
        for h in legal_moves(s):
            t, _ = apply_move(s, h)
            if goal_reached(start, t, goal):
                nxt = t
            else:
                nxt = reply(t)
                if nxt is None:
                    continue
            g = len(path) + 1
            pri = g + (heuristic(start, nxt, goal) if astar else 0)
            heapq.heappush(frontier, (pri, next(counter), nxt, path + [h]))
    if not found:
        return None, nodes, 0
    return found[0], nodes, len(found)


def generate(n: int = 20, seed: int = 0, max_moves: int = 2) -> List[Puzzle]:
    """Play random games and keep positions where a tuz or a big capture has a UNIQUE shortest solution."""
    rng = random.Random(seed)
    out: List[Puzzle] = []
    tries = 0
    while len(out) < n and tries < n * 200:
        tries += 1
        s = State()
        for _ in range(rng.randint(6, 40)):
            ms = legal_moves(s)
            if not ms or is_over(s):
                break
            s = apply_move(s, rng.choice(ms))[0]
        if is_over(s):
            continue
        for goal in ("tuz", "capture:16"):
            sol, nodes, count = solve(s, goal, max_moves, astar=True)
            if sol and count == 1 and len(sol) >= 1:
                out.append(Puzzle(s, goal, sol, nodes))
                break
    return out
