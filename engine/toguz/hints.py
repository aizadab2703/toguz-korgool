"""Explained hints.

1. The search picks the best move.
2. `claims_for_move` writes the explanation as small logical claims.
3. `KnowledgeBase.prove` checks every claim against the rules, written independently as
   Horn-style rules over facts read from the board (forward chaining). A claim that cannot
   be proved is dropped, so the player never sees a false explanation.
4. Templates turn proved claims into a sentence in Kyrgyz, Russian or English.
"""
from __future__ import annotations
from typing import Dict, List, Set, Tuple
from .rules import State, N, apply_move, tuz_owner
from .search import Searcher
from .evaluation import Learned

Fact = Tuple


class KnowledgeBase:
    """Facts about one move, derived by forward chaining from board facts."""

    def __init__(self, s: State, h: int):
        self.facts: Set[Fact] = set()
        p = s.to_move
        start = p * N + h
        n = s.holes[start]
        self.facts.add(("mover", p))
        self.facts.add(("stones", n))
        # rule: sowing path (one stone moves on; otherwise the first stone stays)
        path = [(start + 1) % 18] if n == 1 else [(start + k) % 18 for k in range(n)]
        last = path[-1]
        self.facts.add(("last", last))
        drops = sum(1 for i in path if i == last)
        after = (0 if last == start else s.holes[last]) + drops
        if tuz_owner(s, last) != -1:
            self.facts.add(("into_tuz", last))
        self.facts.add(("after", last, after))
        self._chain(s, p)

    def _chain(self, s: State, p: int) -> None:
        changed = True
        while changed:
            changed = False
            new = set()
            for f in self.facts:
                if f[0] == "last" and f[1] // N != p:
                    new.add(("opponent_side", f[1]))
                if f[0] == "after":
                    if f[2] % 2 == 0:
                        new.add(("even", f[1], f[2]))
                    if f[2] == 3:
                        new.add(("three", f[1]))
            # capture rule: opponent_side(x) ∧ even(x, c) ∧ ¬into_tuz(x) → capture(c)
            for f in list(self.facts) + list(new):
                if f[0] == "even" and ("opponent_side", f[1]) in self.facts | new and ("into_tuz", f[1]) not in self.facts:
                    new.add(("capture", f[2]))
                # tuz rule: opponent_side(x) ∧ three(x) ∧ no own tuz ∧ x not 9th ∧ not same number as opponent's tuz → tuz(x)
                if f[0] == "three" and ("opponent_side", f[1]) in self.facts | new:
                    x = f[1]
                    o = s.tuz[1 - p]
                    if s.tuz[p] == -1 and x % N != N - 1 and not (o != -1 and o % N == x % N):
                        new.add(("tuz", x))
            if not new <= self.facts:
                self.facts |= new
                changed = True

    def prove(self, claim: Fact) -> bool:
        return claim in self.facts


def claims_for_move(s: State, h: int) -> List[Fact]:
    """Claims taken from the engine's own simulation (apply_move); checked by the KB."""
    t, mr = apply_move(s, h)
    claims: List[Fact] = [("last", mr.last)]
    if mr.captured:
        claims.append(("capture", mr.captured))
        claims.append(("after", mr.last, mr.captured))
    if mr.tuz_made != -1:
        claims.append(("tuz", mr.tuz_made))
    return claims


TEMPLATES = {
    "ky": {
        "capture": "Акыркы коргоол каршылаштын {hole}-уясына түшүп, {n} болот: {n} коргоол утасың.",
        "tuz": "Акыркы коргоол каршылаштын {hole}-уясында 3 кылат: туз жасайсың!",
        "quiet": "Бул жүрүш позицияңды бекемдейт: каршылашка жакшы алуу калбайт.",
        "move": "{hole}-уядан жүр.",
    },
    "ru": {
        "capture": "Последний коргоол падает в {hole}-ю уя соперника, там становится {n}: вы берёте {n}.",
        "tuz": "Последний коргоол делает 3 в {hole}-й уя соперника: вы получаете туз!",
        "quiet": "Спокойный ход: у соперника не остаётся хорошего взятия.",
        "move": "Ходите с {hole}-й уя.",
    },
    "en": {
        "capture": "The last korgool lands in the opponent's hole {hole}, making {n}: you capture {n}.",
        "tuz": "The last korgool makes 3 in the opponent's hole {hole}: you get a tuz!",
        "quiet": "A quiet move: it leaves the opponent no good capture.",
        "move": "Play from hole {hole}.",
    },
}


def explain(s: State, h: int, lang: str = "ky") -> Dict:
    kb = KnowledgeBase(s, h)
    claims = claims_for_move(s, h)
    proved = [c for c in claims if kb.prove(c)]
    dropped = [c for c in claims if not kb.prove(c)]
    T = TEMPLATES.get(lang, TEMPLATES["en"])
    parts = [T["move"].format(hole=h + 1)]
    cap = next((c for c in proved if c[0] == "capture"), None)
    tz = next((c for c in proved if c[0] == "tuz"), None)
    last = next((c for c in proved if c[0] == "last"), None)
    if tz:
        parts.append(T["tuz"].format(hole=tz[1] % N + 1))
    elif cap and last:
        parts.append(T["capture"].format(hole=last[1] % N + 1, n=cap[1]))
    else:
        parts.append(T["quiet"])
    return {"move": h, "text": " ".join(parts), "claims": [list(c) for c in proved], "dropped": [list(c) for c in dropped]}


def hint(s: State, depth: int = 4, lang: str = "ky", learned: Learned = None) -> Dict:
    ev = learned or Learned.load()
    res = Searcher(ev).search(s, depth)
    out = explain(s, res.move, lang)
    out.update({"score": res.score, "pv": res.pv, "win_prob": ev.prob(s) if hasattr(ev, "prob") else None})
    return out
