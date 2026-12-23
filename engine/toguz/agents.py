"""The agents ladder: eight characters from a rule-based reflex agent to deep alpha-beta search."""
from __future__ import annotations
import random
from dataclasses import dataclass
from typing import Callable, Optional
from .rules import State, legal_moves, apply_move
from .search import Searcher, softmax_pick
from .evaluation import baseline, Learned


@dataclass
class AgentSpec:
    id: str
    name_ky: str
    name_en: str
    level: int
    depth: int
    temperature: float   # softmax temperature over root scores; 0 = always best
    eval_name: str       # "baseline" | "learned" | "reflex"
    tuz_bonus: float = 0.0
    blurb_ky: str = ""


LADDER = [
    AgentSpec("bala", "Бала", "Bala", 1, 0, 0, "reflex", blurb_ky="Жаңы үйрөнүп жатат"),
    AgentSpec("chaban", "Чабан", "Chaban", 2, 1, 4.0, "baseline", blurb_ky="Шашпайт"),
    AgentSpec("apa", "Апа", "Apa", 3, 2, 2.5, "learned", tuz_bonus=3.0, blurb_ky="Тузду жакшы көрөт"),
    AgentSpec("akyn", "Акын", "Akyn", 4, 3, 1.5, "learned", blurb_ky="Кооз комбинация"),
    AgentSpec("baatyr", "Баатыр", "Baatyr", 5, 4, 0.7, "learned", blurb_ky="Чабуулчул"),
    AgentSpec("manaschy", "Манасчы", "Manaschy", 6, 5, 0.3, "learned", blurb_ky="Терең ойлойт"),
    AgentSpec("ustat", "Устат", "Ustat", 7, 6, 0.0, "learned", blurb_ky="Чемпион деңгээли"),
]
BY_ID = {a.id: a for a in LADDER}


class Agent:
    def __init__(self, spec: AgentSpec, learned: Optional[Learned] = None, seed: Optional[int] = None):
        self.spec = spec
        self.rng = random.Random(seed)
        lr = learned or Learned.load()
        if spec.eval_name == "baseline":
            ev: Callable = baseline
        else:
            ev = lr
        if spec.tuz_bonus:
            base = ev
            ev = lambda s, b=base: b(s) + spec.tuz_bonus * ((s.tuz[s.to_move] != -1) - (s.tuz[1 - s.to_move] != -1)) if s.to_move in (0, 1) else b(s)
        self.evaluate = ev

    def choose(self, s: State) -> int:
        moves = legal_moves(s)
        if self.spec.eval_name == "reflex":
            return reflex_move(s, self.rng)
        res = Searcher(self.evaluate).search(s, self.spec.depth)
        return softmax_pick(res.scores, self.spec.temperature, self.rng)


def reflex_move(s: State, rng: random.Random) -> int:
    """Week-1 style rule agent: take the biggest capture or a tuz, otherwise a random move."""
    best, best_gain = [], 0
    for h in legal_moves(s):
        _, mr = apply_move(s, h)
        g = mr.captured + (3 if mr.tuz_made != -1 else 0)
        if g > best_gain:
            best, best_gain = [h], g
        elif g == best_gain:
            best.append(h)
    return rng.choice(best)
