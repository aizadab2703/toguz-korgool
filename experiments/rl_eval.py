"""MDP vs reinforcement learning for level choice (proposal Tier 2).
For learners of skill 2, 3.5 and 5 (levels 1-7): value iteration on the known model vs Q-learning from
simulated play only. Reported: share of states where the policies agree, and each policy's value under
the true model, with a fixed 'stay' policy as the baseline."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
from toguz.extras import AdaptiveDifficulty
from toguz.qlearning import q_learning, greedy, policy_value
out = {}
for skill in (2.0, 3.5, 5.0):
    mdp = AdaptiveDifficulty(skill=skill).solve()
    vi = dict(mdp.policy)
    res = {"value_iteration": policy_value(mdp, vi), "stay_baseline": policy_value(mdp, {s: 0 for s in mdp.states})}
    for eps_n in (500, 3000, 10000):
        ql = greedy(q_learning(mdp, episodes=eps_n, seed=1))
        res[f"q_learning_{eps_n}_episodes"] = {"value": policy_value(mdp, ql),
                                               "agreement_with_vi": sum(ql[s] == vi[s] for s in vi) / len(vi)}
    out[f"skill={skill}"] = res
    print(skill, json.dumps(res))
json.dump(out, open(os.path.join(ROOT, "experiments", "results", "rl_level_choice.json"), "w"), indent=1)
