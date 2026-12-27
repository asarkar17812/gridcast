"""Mixing by probability, checked on distributions whose answer is known."""
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import optimize, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pooled_mix as p  # noqa: E402
from gridcast import load_score as ls  # noqa: E402


def normal(mean, sd):
    return np.asarray(mean, float)[:, None] + np.asarray(sd, float)[:, None] * stats.norm.ppf(ls.LEVELS)


def test_equal_parts_stay_as_they_are():
    q = np.sort(np.random.default_rng(0).normal(5000, 200, (50, 7)), axis=1)
    np.testing.assert_allclose(p.mixed([q, q, q], 1, 1), q, atol=1e-4)
    np.testing.assert_allclose(p.mixed([q, q, q], 1, 0.4), q, atol=1e-4)


def test_normal_parts_give_the_levels_of_the_true_mixture():
    means, sds = np.array([[5000, 5100, 5600], [5000, 5000, 4000]]), np.array([[90, 120, 100], [80, 200, 150]])
    made = p.mixed([normal(means[:, k], sds[:, k]) for k in range(3)], 1, 1)
    for i in range(2):
        true = [optimize.brentq(lambda v: stats.norm.cdf(v, means[i], sds[i]).mean() - level, 2000, 8000) for level in ls.LEVELS]
        np.testing.assert_allclose(made[i], true, atol=1e-3)


def test_share_zero_is_the_recorded_mix_and_a_factor_only_changes_widths():
    rng = np.random.default_rng(1)
    parts = [np.sort(rng.normal(5000, 200, (40, 7)), axis=1) for _ in range(3)]
    np.testing.assert_allclose(p.mixed(parts, 1, 0), np.mean(parts, axis=0))
    half, whole = p.mixed(parts, 0.5, 0), np.mean(parts, axis=0)
    np.testing.assert_allclose(half[:, 3], whole[:, 3])
    np.testing.assert_allclose(np.diff(half, axis=1), np.diff(whole, axis=1) / 2)


def test_the_range_widens_with_disagreement_and_towards_the_part_that_differs():
    width = []
    for apart in (0, 100, 300, 600):
        q = p.mixed([normal([5000], [100]), normal([5000], [100]), normal([5000 + apart], [100])], 1, 1)[0]
        assert (np.diff(q) > 0).all()
        width.append(q[-1] - q[0])
        if apart:
            assert q[-1] - q[3] > q[3] - q[0]
    assert (np.diff(width) > 0).all()


def test_it_does_not_matter_in_which_order_the_parts_come_or_how_the_load_is_counted():
    rng = np.random.default_rng(2)
    parts = [np.sort(rng.normal(5000, 200, (40, 7)), axis=1) for _ in range(3)]
    made = p.mixed(parts, 0.9, 0.7)
    np.testing.assert_allclose(p.mixed(parts[::-1], 0.9, 0.7), made)
    np.testing.assert_allclose(p.mixed([1.5 * q + 100 for q in parts], 0.9, 0.7), 1.5 * made + 100, atol=1e-3)


def test_two_equal_levels_do_no_harm():
    q = np.array([[5000.0, 5000, 5000, 5000, 5000, 5000, 5000]])
    made = p.mixed([q, q + 50, normal([5000], [100])], 0.9, 1)
    assert np.isfinite(made).all() and (np.diff(made) >= -1e-6).all()


@pytest.mark.parametrize("level", range(7))
def test_chance_below_gives_each_level_back(level):
    q = normal([5000, 6000], [100, 300])
    np.testing.assert_allclose(p.chance_below(q, q)[:, level], ls.LEVELS[level], atol=1e-6)
