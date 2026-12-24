"""Game search: negamax minimax with alpha-beta pruning, move ordering, transposition table,
and a softmax (expectimax-style) move picker for human-like levels."""
from __future__ import annotations
import math
import random
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple
from .rules import State, legal_moves, apply_move, is_over, result

INF = 1e9
WIN_SCORE = 100000.0


@dataclass
class SearchStats:
    nodes: int = 0
    tt_hits: int = 0
    cutoffs: int = 0


@dataclass
class SearchResult:
    move: Optional[int]
    score: float
    pv: List[int]
    depth: int
    stats: SearchStats
    scores: Dict[int, float] = field(default_factory=dict)


class Searcher:
    def __init__(self, evaluate: Callable[[State], float], use_tt: bool = True, ordering: bool = True, endgame: bool = False):
        self.evaluate = evaluate
        self.endgame = endgame
        self.use_tt = use_tt
        self.ordering = ordering
        self.tt: Dict[Tuple, tuple] = {}
        self.stats = SearchStats()

    def _terminal(self, s: State, mover: int, ply: int) -> float:
        r = result(s)
        if r == 0.5:
            return 0.0
        mover_won = (r == 1.0 and mover == 0) or (r == 0.0 and mover == 1)
        return (WIN_SCORE - ply) if mover_won else -(WIN_SCORE - ply)

    def _order(self, s: State, moves: List[int], hint: Optional[int]) -> List[int]:
        if not self.ordering:
            return moves
        def gain(h):
            t, mr = apply_move(s, h)
            return mr.captured + (10 if mr.tuz_made != -1 else 0)
        ordered = sorted(moves, key=gain, reverse=True)
        if hint is not None and hint in ordered:
            ordered.remove(hint)
            ordered.insert(0, hint)
        return ordered

    def negamax(self, s: State, depth: int, alpha: float, beta: float, ply: int, mover: int) -> Tuple[float, List[int]]:
        """Score from the point of view of `mover` (the player to move in s)."""
        self.stats.nodes += 1
        if is_over(s):
            return self._terminal(s, mover, ply), []
        if self.endgame and ply > 0:
            from . import endgame as eg
            m = eg.final_margin(s)
            if m is not None:
                self.stats.tb_hits = getattr(self.stats, "tb_hits", 0) + 1
                return (0.0 if m == 0 else (WIN_SCORE - ply) * (1 if m > 0 else -1)), []
        if depth == 0:
            return self.evaluate(s), []
        key = s.key()
        hint = None
        alpha0 = alpha
        if self.use_tt and key in self.tt:
            d, v, m, flag = self.tt[key]
            hint = m
            if d >= depth:
                if flag == 0 or (flag == 1 and v >= beta) or (flag == 2 and v <= alpha):
                    self.stats.tt_hits += 1
                    return v, [m] if m is not None else []
        best, best_pv, best_m = -INF, [], None
        for h in self._order(s, legal_moves(s), hint):
            t, _ = apply_move(s, h)
            if is_over(t):
                v = self._terminal(t, mover, ply + 1)
                pv = []
            else:
                v, pv = self.negamax(t, depth - 1, -beta, -alpha, ply + 1, t.to_move)
                v = -v
            if v > best:
                best, best_pv, best_m = v, [h] + pv, h
            alpha = max(alpha, v)
            if alpha >= beta:
                self.stats.cutoffs += 1
                break
        if self.use_tt:
            flag = 2 if best <= alpha0 else (1 if best >= beta else 0)
            self.tt[key] = (depth, best, best_m, flag)
        return best, best_pv

    def search(self, s: State, depth: int, time_limit: Optional[float] = None) -> SearchResult:
        """Iterative deepening; also returns the root score of every move (for hints and softmax)."""
        start = time.time()
        res = None
        for d in range(1, depth + 1):
            scores = {}
            best, best_pv, best_m = -INF, [], None
            for h in self._order(s, legal_moves(s), res.move if res else None):
                t, _ = apply_move(s, h)
                if is_over(t):
                    v, pv = self._terminal(t, s.to_move, 1), []
                else:
                    v, pv = self.negamax(t, d - 1, -INF, INF, 1, t.to_move)
                    v = -v
                scores[h] = v
                if v > best:
                    best, best_pv, best_m = v, [h] + pv, h
            res = SearchResult(best_m, best, best_pv, d, self.stats, scores)
            if time_limit and time.time() - start > time_limit:
                break
        return res


def plain_minimax(s: State, depth: int, evaluate, stats: SearchStats) -> float:
    """Reference minimax without pruning (used only in tests to check alpha-beta)."""
    stats.nodes += 1
    mover = s.to_move
    if is_over(s) or depth == 0:
        if is_over(s):
            return Searcher(evaluate)._terminal(s, mover, 0)
        return evaluate(s)
    best = -INF
    for h in legal_moves(s):
        t, _ = apply_move(s, h)
        if is_over(t):
            v = Searcher(evaluate)._terminal(t, mover, 0)
        else:
            v = -plain_minimax(t, depth - 1, evaluate, stats)
        best = max(best, v)
    return best


def softmax_pick(scores: Dict[int, float], temperature: float, rng: random.Random) -> int:
    """Human-like choice: P(move) ∝ exp(score / T). T=0 → best move."""
    if temperature <= 0:
        return max(scores, key=scores.get)
    m = max(scores.values())
    ws = {h: math.exp(max(-50.0, (v - m) / temperature)) for h, v in scores.items()}
    z = sum(ws.values())
    r = rng.random() * z
    for h, w in ws.items():
        r -= w
        if r <= 0:
            return h
    return h
