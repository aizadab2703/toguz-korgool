import random
import numpy as np
from toguz.rules import State, legal_moves, apply_move, is_over
from toguz.expectimax import softmax_probs, one_ply_values, fit_temperature, best_move
from toguz.extras import AdaptiveDifficulty
from toguz.qlearning import q_learning, greedy
from toguz.csp import Tournament, solve
from toguz.hmm import HMM, default_skill_model
from toguz.ngram import NGram
from toguz.styles import kmeans


def test_softmax_model_and_temperature_fit():
    s = State()
    p = softmax_probs(one_ply_values(s), 2.0)
    assert abs(sum(p.values()) - 1) < 1e-9
    rng = random.Random(0); sample = []; st = State()
    while len(sample) < 300:
        if is_over(st): st = State()
        pr = softmax_probs(one_ply_values(st), 3.0); r = rng.random(); c = 0
        for m, q in pr.items():
            c += q
            if r <= c: break
        sample.append((st, m)); st, _ = apply_move(st, m)
    assert 1.5 < fit_temperature(sample) < 6.0
    assert best_move(State(), 2, 3.0)[0] in legal_moves(State())


def test_q_learning_matches_value_iteration():
    mdp = AdaptiveDifficulty(skill=2.0).solve()
    ql = greedy(q_learning(mdp, episodes=3000, seed=1))
    assert sum(ql[s] == mdp.policy[s] for s in mdp.policy) / len(mdp.policy) >= 0.85


def test_csp_solvers_give_valid_schedules():
    for method in ("mrv_fc", "mac", "backtracking"):
        t = Tournament(8)
        a, _ = solve(t, method)
        assert a is not None and t.check(a)
    t = Tournament(8, absences={0: {1}})
    a, _ = solve(t, "mac")
    assert a is not None and t.check(a) and a.get((0, 1)) != 1


def test_hmm_forward_backward_and_em():
    m = default_skill_model(); rng = np.random.default_rng(0)
    seqs = [m.sample(40, rng)[1] for _ in range(30)]
    a, c = m.forward(seqs[0]); b = m.backward(seqs[0], c)
    assert np.allclose((a * b).sum(1), 1.0)
    learner = HMM.random(3, 4, rng)
    hist = learner.baum_welch(seqs, iters=15)
    assert all(y >= x - 1e-6 * abs(x) for x, y in zip(hist, hist[1:]))
    assert len(learner.viterbi(seqs[0])) == len(seqs[0])


def test_ngram_is_a_distribution():
    g = NGram(3).fit([[1, 2, 3, 1, 2, 3], [9, 9, 1]])
    assert abs(sum(g.prob([1, 2], w) for w in range(1, 10)) - 1) < 1e-9
    assert g.prob([1, 2], 3) > g.prob([1, 2], 7)


def test_kmeans_separates_blobs():
    rng = np.random.default_rng(1)
    X = np.vstack([rng.normal(0, 0.1, (50, 2)), rng.normal(5, 0.1, (50, 2))])
    lab, C, _ = kmeans(X, 2)
    assert len(set(lab[:50])) == 1 and len(set(lab[50:])) == 1 and lab[0] != lab[50]
