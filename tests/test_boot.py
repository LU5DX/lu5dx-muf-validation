"""The score (area under the ROC curve) and its resampling by days."""

import numpy as np
import pytest

from mufval import boot


def direct_auc(score, heard):
    pos, neg = score[heard], score[~heard]
    wins = (pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()
    return wins / (pos.size * neg.size)


def whole(score, heard, day, days):
    k, p, n = boot.kernel(score, heard, day, days)
    return boot.auc_of(np.ones((1, days)), k, p, n)[0]


def test_matches_the_definition_with_ties():
    rng = np.random.default_rng(7)
    days = 12
    day = rng.integers(0, days, 600)
    score = rng.integers(0, 15, 600).astype(float)          # few values, so many ties
    heard = rng.random(600) < 0.3 + 0.03 * score
    assert whole(score, heard, day, days) == pytest.approx(direct_auc(score, heard))


def test_perfect_and_reversed_separation():
    day = np.array([0, 0, 1, 1, 2, 2])
    heard = np.array([True, False, True, False, True, False])
    score = np.array([9.0, 1.0, 8.0, 2.0, 7.0, 3.0])
    assert whole(score, heard, day, 3) == pytest.approx(1.0)
    assert whole(-score, heard, day, 3) == pytest.approx(0.0)


def test_a_constant_factor_does_not_change_the_score():
    rng = np.random.default_rng(3)
    day = rng.integers(0, 8, 300)
    score = rng.random(300)
    heard = rng.random(300) < score
    assert whole(score, heard, day, 8) == pytest.approx(whole(1.3 * score, heard, day, 8))


def test_a_resample_is_the_score_of_the_days_drawn():
    rng = np.random.default_rng(5)
    days = 6
    day = rng.integers(0, days, 400)
    score = rng.random(400)
    heard = rng.random(400) < 0.2 + 0.6 * score
    k, p, n = boot.kernel(score, heard, day, days)
    weights = np.array([[2.0, 0.0, 1.0, 1.0, 0.0, 2.0]])
    repeated = np.concatenate([np.flatnonzero(day == d) for d, w in enumerate(weights[0]) for _ in range(int(w))])
    assert boot.auc_of(weights, k, p, n)[0] == pytest.approx(direct_auc(score[repeated], heard[repeated]))


def test_draw_takes_as_many_days_as_there_are():
    weights = boot.draw(30, 50, np.random.default_rng(1))
    assert weights.shape == (50, 30) and np.all(weights.sum(axis=1) == 30)


def test_no_score_without_both_kinds_of_hour():
    day = np.array([0, 1, 2])
    k, p, n = boot.kernel(np.array([1.0, 2.0, 3.0]), np.array([True, True, True]), day, 3)
    assert np.isnan(boot.auc_of(np.ones((1, 3)), k, p, n)[0])


def test_interval_needs_enough_resamples():
    assert all(np.isnan(v) for v in boot.interval(np.arange(10.0)))
    low, high = boot.interval(np.linspace(0.0, 1.0, 1001))
    assert low == pytest.approx(0.025) and high == pytest.approx(0.975)
