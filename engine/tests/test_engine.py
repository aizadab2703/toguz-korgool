import random
import pytest
from toguz.rules import State, apply_move, legal_moves, is_over, check_invariant, result
from toguz.search import Searcher, plain_minimax, SearchStats
from toguz.evaluation import baseline, Learned
from toguz.hints import explain, KnowledgeBase, propose, prove, decisive
from toguz.agents import LADDER, Agent
from toguz.puzzles import solve
from toguz.extras import AdaptiveDifficulty, SkillTracker, schedule_round_robin
from toguz.learn import generate, train, split_by_game, log_loss


def st(holes, kazan=(0, 0), tuz=(-1, -1), to_move=0):
    return State(list(holes), list(kazan), list(tuz), to_move)


def test_start_position():
    s = State()
    assert sum(s.holes) == 162 and legal_moves(s) == list(range(9))


def test_first_stone_stays_and_even_capture():
    # hole 9 (index 8) has 9: stones go 8..16; last on index 16 (opp hole 8) -> 9+1=10 even -> capture 10
    s = State()
    t, mr = apply_move(s, 8)
    assert t.holes[8] == 1 and mr.last == 16 and mr.captured == 10 and t.kazan[0] == 10 and t.holes[16] == 0


def test_single_stone_moves_on():
    h = [0] * 18; h[0] = 1; h[9] = 5
    t, mr = apply_move(st(h, (78, 78)), 0)
    assert t.holes[0] == 0 and t.holes[1] == 1 and mr.last == 1


def test_tuz_made():
    h = [0] * 18; h[7] = 3; h[9] = 2; h[12] = 5
    t, mr = apply_move(st(h, (75, 75)), 7)  # sows 7, 8, 9 -> index 9 becomes 3
    assert mr.tuz_made == 9 and t.tuz[0] == 9 and t.holes[9] == 0 and t.kazan[0] == 78


def test_no_tuz_in_ninth_hole():
    h = [0] * 18; h[7] = 11; h[17] = 2; h[12] = 4
    t, mr = apply_move(st(h, (70, 72)), 7)  # last korgool on index 17 = opponent hole 9
    assert mr.last == 17 and mr.tuz_made == -1 and t.holes[17] == 3


def test_stones_into_tuz_go_to_owner():
    h = [0] * 18; h[0] = 4; h[12] = 0; h[13] = 3
    s = st(h, (70, 72), tuz=(-1, 2))  # player 1 owns index 2
    t, _ = apply_move(s, 0)  # 0,1,2,3 -> stone at index 2 goes to player 1
    assert t.kazan[1] == 73 and t.holes[2] == 0


def test_same_number_tuz_forbidden():
    h = [0] * 18; h[7] = 3; h[9] = 2; h[1] = 4
    s = st(h, (70, 70), tuz=(-1, 0))  # opponent tuz on their... index 0 = hole 1 of player 0
    t, mr = apply_move(s, 7)  # would make tuz at index 9 = opp hole 1 -> same number -> forbidden
    assert mr.tuz_made == -1


def test_random_games_keep_162():
    rng = random.Random(3)
    for _ in range(200):
        s = State()
        while not is_over(s):
            s = apply_move(s, rng.choice(legal_moves(s)))[0]
            assert check_invariant(s)
        assert result(s) in (0.0, 0.5, 1.0)


def test_alphabeta_equals_minimax():
    rng = random.Random(5)
    for _ in range(25):
        s = State()
        for _ in range(rng.randint(0, 30)):
            if is_over(s): break
            s = apply_move(s, rng.choice(legal_moves(s)))[0]
        if is_over(s):
            continue
        ab = Searcher(baseline, use_tt=False).search(s, 3)
        mm = plain_minimax(s, 3, baseline, SearchStats())
        assert abs(ab.score - mm) < 1e-9


def test_pruning_saves_nodes():
    s = State()
    ab = Searcher(baseline, use_tt=False); ab.search(s, 4)
    st_ = SearchStats(); plain_minimax(s, 4, baseline, st_)
    assert ab.stats.nodes < 0.5 * st_.nodes


def test_hint_claims_all_proved():
    rng = random.Random(7)
    for _ in range(150):
        s = State()
        for _ in range(rng.randint(0, 60)):
            if is_over(s): break
            s = apply_move(s, rng.choice(legal_moves(s)))[0]
        if is_over(s):
            continue
        scores = {h: float(rng.randint(-20, 20)) for h in legal_moves(s)}
        for h in legal_moves(s):
            out = explain(s, h, scores, 4, "ky")
            assert out["dropped"] == [], out          # the knowledge base agrees with the engine on every concept
            assert out["verified"]
            assert all(decisive(tuple(c), h, scores) for c in out["shown"])


def test_agents_play_legal_moves():
    s = State()
    for spec in LADDER[:5]:
        a = Agent(spec, Learned(), seed=1)
        assert a.choose(s) in legal_moves(s)


def test_puzzle_astar_matches_bfs():
    h = [0] * 18; h[7] = 3; h[9] = 2; h[12] = 5; h[3] = 6
    s = st(h, (60, 60))
    b = solve(s, "tuz", 2, astar=False); a = solve(s, "tuz", 2, astar=True)
    assert b[0] == a[0] == [7]


def test_mdp_policy_and_hmm_and_csp():
    mdp = AdaptiveDifficulty(skill=3).solve()
    assert mdp.next_level(7, -1) < 7
    tr = SkillTracker()
    for q in ["best", "best", "good", "best"]:
        b = tr.update("tuz", q)
    assert tr.summary("tuz")["most_likely"] == "high"
    sched = schedule_round_robin([f"s{i}" for i in range(7)])
    seen = set()
    for rnd in sched:
        ps = [p for g in rnd for p in g]
        assert len(ps) == len(set(ps))
        seen |= {frozenset(g) for g in rnd}
    assert len(seen) == 28


def test_training_learns_something():
    X, y, g = generate(30, seed=1, depth=1)
    tr, va, te = split_by_game(g)
    m = train(X[tr], y[tr], epochs=20)
    import numpy as np
    p = 1 / (1 + np.exp(-(X[te] @ m.w + m.b)))
    assert log_loss(p, y[te]) < log_loss(np.full(te.sum(), 0.5), y[te])
