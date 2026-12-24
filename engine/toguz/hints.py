"""Explained hints: true and decisive (proposal Section 4.4, Decision 4).

1. The search scores every legal move at the root and picks the best one.
2. The engine's own simulation (`apply_move`) proposes concepts for that move:
       capture(n)        the move captures n korgools
       tuz(x)            the move makes a tuz in hole x
       block(c, c2)      before the move the opponent could capture c; afterwards at most c2 < c
3. TRUE: every concept is proved by a separate knowledge base. The rules are written again,
   independently of `apply_move`, as Horn clauses over facts read from the board and closed
   by forward chaining (first-order rules with the board as ground facts). A concept the
   knowledge base cannot prove is dropped.
4. DECISIVE: a proved concept is shown only if taking its effect away from the move's score
   would make the search prefer another move:  score(best) - value(concept) < score(second best).
   value(capture n) = n, value(tuz) = 6 (the tuz weight of the hand-written evaluation),
   value(block c, c2) = c - c2, all in korgools, the unit of the search scores.
5. A move with no true and decisive concept gets a sentence that claims nothing about the rules,
   only what the search found. A forced win is stated as such.
Templates in Kyrgyz, Russian and English turn the shown concepts into one sentence.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Set, Tuple
from .rules import State, N, apply_move, legal_moves, tuz_owner, is_over
from .search import Searcher, WIN_SCORE
from .evaluation import Learned

Fact = Tuple
TUZ_VALUE = 6


class KnowledgeBase:
    """Ground facts about a board plus Horn rules, closed under forward chaining.

    Rules (x = board index, p = mover, c = count):
      sow(p, h, n) ∧ n = 1                → last(start + 1)
      sow(p, h, n) ∧ n > 1                → last(start + n - 1 mod 18)
      last(x) ∧ side(x) ≠ p               → opponent_side(x)
      last(x) ∧ count(x, c0) ∧ drops(x,d) → after(x, c0 + d)      (c0 = 0 if x is the start hole)
      after(x, c) ∧ c even                → even(x, c)
      after(x, 3)                         → three(x)
      opponent_side(x) ∧ even(x,c) ∧ ¬tuz_square(x)                 → capture(c)
      opponent_side(x) ∧ three(x) ∧ ¬tuz_square(x) ∧ ¬has_tuz(p)
          ∧ x is not the 9th hole ∧ ¬mirror(x)                     → tuz(x)
    """

    def __init__(self, s: State, h: int):
        self.facts: Set[Fact] = set()
        p = s.to_move
        start = p * N + h
        n = s.holes[start]
        self.p, self.s = p, s
        self.facts |= {("mover", p), ("sow", p, h, n)}
        path = [(start + 1) % 18] if n == 1 else [(start + k) % 18 for k in range(n)]
        last = path[-1]
        self.facts.add(("last", last))
        self.facts.add(("drops", last, sum(1 for i in path if i == last)))
        self.facts.add(("count", last, 0 if last == start else s.holes[last]))
        if tuz_owner(s, last) != -1:
            self.facts.add(("tuz_square", last))
        if s.tuz[p] != -1:
            self.facts.add(("has_tuz", p))
        o = s.tuz[1 - p]
        if o != -1 and o % N == last % N:
            self.facts.add(("mirror", last))
        self._chain()

    def _chain(self) -> None:
        p, F = self.p, self.facts
        while True:
            new = set()
            for f in F:
                if f[0] == "last" and f[1] // N != p:
                    new.add(("opponent_side", f[1]))
                if f[0] == "count":
                    d = next((g[2] for g in F if g[0] == "drops" and g[1] == f[1]), None)
                    if d is not None:
                        new.add(("after", f[1], f[2] + d))
                if f[0] == "after":
                    if f[2] % 2 == 0 and f[2] > 0:
                        new.add(("even", f[1], f[2]))
                    if f[2] == 3:
                        new.add(("three", f[1]))
                if f[0] == "even" and ("opponent_side", f[1]) in F and ("tuz_square", f[1]) not in F:
                    new.add(("capture", f[2]))
                if (f[0] == "three" and ("opponent_side", f[1]) in F and ("tuz_square", f[1]) not in F
                        and ("has_tuz", p) not in F and f[1] % N != N - 1 and ("mirror", f[1]) not in F):
                    new.add(("tuz", f[1]))
            if new <= F:
                return
            F |= new

    def prove(self, claim: Fact) -> bool:
        return claim in self.facts

    def capture(self) -> int:
        return next((f[1] for f in self.facts if f[0] == "capture"), 0)


def kb_best_capture(s: State, side: int) -> int:
    """Largest capture `side` could make on this board, proved by the knowledge base."""
    v = State(s.holes[:], s.kazan[:], s.tuz[:], side, s.ply)
    base = side * N
    return max([KnowledgeBase(v, h).capture() for h in range(N)
                if v.holes[base + h] > 0 and tuz_owner(v, base + h) == -1] or [0])


def engine_best_capture(s: State, side: int) -> int:
    """Same quantity from the rules engine (used to propose the claim)."""
    v = State(s.holes[:], s.kazan[:], s.tuz[:], side, s.ply)
    return max([apply_move(v, h)[1].captured for h in legal_moves(v)] or [0])


def propose(s: State, h: int) -> List[Fact]:
    """Concepts proposed from the engine's own simulation."""
    t, mr = apply_move(s, h)
    out: List[Fact] = []
    if mr.captured:
        out.append(("capture", mr.captured))
    if mr.tuz_made != -1:
        out.append(("tuz", mr.tuz_made))
    q = 1 - s.to_move
    c0 = engine_best_capture(s, q)
    c1 = engine_best_capture(t, q) if not is_over(t) else 0
    if c0 >= 4 and c1 < c0:
        out.append(("block", c0, c1))
    return out


def prove(s: State, h: int, c: Fact) -> bool:
    if c[0] in ("capture", "tuz"):
        return KnowledgeBase(s, h).prove(c)
    if c[0] == "block":
        t, _ = apply_move(s, h)
        q = 1 - s.to_move
        return kb_best_capture(s, q) == c[1] and (kb_best_capture(t, q) if not is_over(t) else 0) == c[2]
    return False


def value(c: Fact) -> float:
    return {"capture": lambda: c[1], "tuz": lambda: TUZ_VALUE, "block": lambda: c[1] - c[2]}[c[0]]()


def decisive(c: Fact, h: int, scores: Dict[int, float]) -> bool:
    others = [v for m, v in scores.items() if m != h]
    if not others:
        return False
    return scores[h] - value(c) < max(others)


TEMPLATES = {
    "ky": {
        "move": "{hole}-уядан жүр.",
        "capture": "Акыркы коргоол каршылаштын {hole}-уясына түшүп, {n} болот: {n} коргоол утасың.",
        "tuz": "Акыркы коргоол каршылаштын {hole}-уясында 3 кылат: туз жасайсың!",
        "block": "Азыр каршылаш {c} коргоол ала алат; бул жүрүштөн кийин {c2} гана ала алат.",
        "block0": "Азыр каршылаш {c} коргоол ала алат; бул жүрүштөн кийин эч нерсе ала албайт.",
        "win": "Бул жүрүш менен жеңиш сенин колуңда.",
        "search": "Алдыга {d} жүрүш эсептегенде, бул эң жакшы жүрүш.",
    },
    "ru": {
        "move": "Ходите с {hole}-й уя.",
        "capture": "Последний коргоол падает в {hole}-ю уя соперника, там становится {n}: вы берёте {n}.",
        "tuz": "Последний коргоол делает 3 в {hole}-й уя соперника: вы получаете туз!",
        "block": "Сейчас соперник может взять {c}; после этого хода — только {c2}.",
        "block0": "Сейчас соперник может взять {c}; после этого хода он ничего не возьмёт.",
        "win": "С этим ходом победа за вами.",
        "search": "При расчёте на {d} хода вперёд это лучший ход.",
    },
    "en": {
        "move": "Play from hole {hole}.",
        "capture": "The last korgool lands in the opponent's hole {hole}, making {n}: you capture {n}.",
        "tuz": "The last korgool makes 3 in the opponent's hole {hole}: you get a tuz!",
        "block": "Right now the opponent could capture {c}; after this move, only {c2}.",
        "block0": "Right now the opponent could capture {c}; after this move, nothing.",
        "win": "With this move the win is yours.",
        "search": "Looking {d} moves ahead, this is the best move.",
    },
}


def render(c: Fact, s: State, h: int, T: Dict) -> str:
    if c[0] == "capture":
        last = next(f[1] for f in KnowledgeBase(s, h).facts if f[0] == "last")
        return T["capture"].format(hole=last % N + 1, n=c[1])
    if c[0] == "tuz":
        return T["tuz"].format(hole=c[1] % N + 1)
    return (T["block0"] if c[2] == 0 else T["block"]).format(c=c[1], c2=c[2])


def explain(s: State, h: int, scores: Optional[Dict[int, float]] = None, depth: int = 4, lang: str = "ky") -> Dict:
    T = TEMPLATES.get(lang, TEMPLATES["en"])
    proposed = propose(s, h)
    true = [c for c in proposed if prove(s, h, c)]
    shown = [c for c in true if scores is not None and decisive(c, h, scores)]
    shown.sort(key=value, reverse=True)
    shown = shown[:2]
    parts = [T["move"].format(hole=h + 1)]
    if scores is not None and scores.get(h, 0) >= WIN_SCORE / 2:
        parts.append(T["win"])
    parts += [render(c, s, h, T) for c in shown]
    if len(parts) == 1:
        parts.append(T["search"].format(d=depth))
    return {"move": h, "text": " ".join(parts), "shown": [list(c) for c in shown], "true": [list(c) for c in true],
            "dropped": [list(c) for c in proposed if c not in true], "verified": all(prove(s, h, c) for c in shown)}


def hint(s: State, depth: int = 4, lang: str = "ky", learned: Learned = None) -> Dict:
    ev = learned or Learned.load()
    res = Searcher(ev).search(s, depth)
    out = explain(s, res.move, res.scores, depth, lang)
    out.update({"score": res.score, "pv": res.pv, "win_prob": ev.prob(s) if hasattr(ev, "prob") else None})
    return out
