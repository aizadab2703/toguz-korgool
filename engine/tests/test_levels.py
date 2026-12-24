import random
from toguz.glicko import Rating, update, expected, predict, elo_gap_for
from toguz.levels import Controller, SoftmaxPlayer
from toguz.evaluation import hand
from toguz.rules import State, legal_moves


def test_glicko_direction_and_uncertainty():
    a, b = Rating(1500, 200), Rating(1500, 50)
    win, loss = update(a, b, 1), update(a, b, 0)
    assert win.r > 1500 > loss.r and win.rd < 200
    assert abs(expected(Rating(1500, 30), Rating(1500, 30)) - 0.5) < 1e-12
    assert abs(predict(a, b) + predict(b, a) - 1) < 1e-12


def test_gap_for_sixty_percent():
    assert 65 < elo_gap_for(0.6) < 75


def test_controller_moves_with_the_learner():
    levels = {k: Rating(400 + 200 * k, 40) for k in range(8)}
    c = Controller(levels, 0.6)
    k0 = c.choose_level()
    for _ in range(10):
        c.record(c.choose_level(), 1)
    assert c.choose_level() > k0                      # winning learner meets stronger levels
    for _ in range(20):
        c.record(c.choose_level(), 0)
    assert c.choose_level() < k0 + 3


def test_softmax_player_legal():
    p = SoftmaxPlayer(1, 3.0, hand, random.Random(1))
    assert p.choose(State()) in legal_moves(State())
