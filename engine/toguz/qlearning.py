"""Q-learning for level choice (syllabus weeks 7-8: MDPs and reinforcement learning).

The same decision as `extras.AdaptiveDifficulty` (state = level and the last game's form,
action = level down / stay / up), but learned from interaction only: the agent never sees the
transition probabilities or rewards, it only plays simulated games and observes what happens.

  Q(s, a) ← Q(s, a) + α [ r + γ max_a' Q(s', a') − Q(s, a) ]

with ε-greedy exploration and a step size α = 1 / visits(s, a)^0.6 that decays per state-action pair. Value iteration on the known model gives the reference policy; we compare
the learned policy with it (agreement, and the value of each policy under the true model).
"""
from __future__ import annotations
import random
from typing import Dict, Tuple
from .extras import AdaptiveDifficulty, LEVELS

State = Tuple[int, int]
ACTIONS = (-1, 0, 1)


def step(mdp: AdaptiveDifficulty, s: State, a: int, rng: random.Random) -> Tuple[State, float]:
    """Simulate one game: the environment, sampled from the MDP's model (hidden from the learner)."""
    l2 = min(LEVELS, max(1, s[0] + a))
    r, c = rng.random(), 0.0
    for form, p, _ in mdp.outcomes(l2):
        c += p
        if r <= c:
            break
    return (l2, form), mdp.reward(s, a, form)


def q_learning(mdp: AdaptiveDifficulty, episodes: int = 3000, length: int = 30, alpha: float = None,
               eps: float = 0.2, seed: int = 0) -> Dict[State, Dict[int, float]]:
    rng = random.Random(seed)
    Q = {s: {a: 0.0 for a in ACTIONS} for s in mdp.states}
    N = {s: {a: 0 for a in ACTIONS} for s in mdp.states}
    for ep in range(episodes):
        s = (rng.randint(1, LEVELS), rng.choice((-1, 0, 1)))
        e = max(0.02, eps * (1 - ep / episodes))
        for _ in range(length):
            a = rng.choice(ACTIONS) if rng.random() < e else max(Q[s], key=Q[s].get)
            s2, r = step(mdp, s, a, rng)
            N[s][a] += 1
            lr = alpha if alpha is not None else 1 / N[s][a] ** 0.6   # decaying step size (Robbins-Monro)
            Q[s][a] += lr * (r + mdp.gamma * max(Q[s2].values()) - Q[s][a])
            s = s2
    return Q


def greedy(Q) -> Dict[State, int]:
    return {s: max(q, key=q.get) for s, q in Q.items()}


def policy_value(mdp: AdaptiveDifficulty, policy: Dict[State, int], iters: int = 300) -> float:
    """Mean value over states of a fixed policy under the true model (policy evaluation)."""
    V = {s: 0.0 for s in mdp.states}
    for _ in range(iters):
        V = {s: sum(p * (mdp.reward(s, policy[s], f) + mdp.gamma * V[(min(LEVELS, max(1, s[0] + policy[s])), f)])
                    for f, p, _ in mdp.outcomes(min(LEVELS, max(1, s[0] + policy[s])))) for s in mdp.states}
    return sum(V.values()) / len(V)
