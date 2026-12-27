"""Mixing by probability, checked on distributions whose answer is known."""
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import optimize, stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import disagreement as study  # noqa: E402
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


def test_longer_tails_widen_only_what_reaches_beyond_the_outer_levels():
    parts = [normal([5000], [100]), normal([5000], [100]), normal([5800], [100])]
    short, usual, long = (p.mixed(parts, 1, 1, tail)[0] for tail in (0.5, 1, 2))
    np.testing.assert_allclose(p.mixed([parts[0]] * 3, 1, 1, 2), parts[0], atol=1e-3)
    assert short[-1] == pytest.approx(usual[-1], abs=1) and usual[0] > long[0]


@pytest.mark.parametrize("level", range(7))
def test_chance_below_gives_each_level_back(level):
    q = normal([5000, 6000], [100, 300])
    np.testing.assert_allclose(p.chance_below(q, q)[:, level], ls.LEVELS[level], atol=1e-6)


# --- the study -------------------------------------------------------------------


def made_up(pooled: bool, n: int = 12_000):
    """Three normal parts that lie apart to a changing degree, and a load drawn from their mix by probability or from the one level by level."""
    rng = np.random.default_rng(3)
    apart, sd = rng.gamma(1, 100, n), rng.uniform(80, 150, (n, 3))
    means = 5000 + apart[:, None] * rng.normal(size=(n, 3))
    parts = [normal(means[:, k], sd[:, k]) for k in range(3)]
    which = rng.integers(0, 3, n)
    y = means[np.arange(n), which] + sd[np.arange(n), which] * rng.normal(size=n) if pooled else means.mean(1) + sd.mean(1) * rng.normal(size=n)
    return y, parts


@pytest.mark.parametrize("pooled", [True, False])
def test_the_search_finds_the_way_the_load_was_made(pooled):
    surface = study.surface(*made_up(pooled), factors=np.array([0.9, 0.95, 1.0, 1.05, 1.1]), workers=1)
    factor, share = study.best([surface])
    assert abs(factor - 1) <= 0.05 and abs(share - pooled) <= 0.1
    assert surface.loc[1.0, 0.0] == pytest.approx(1)


def test_a_best_factor_at_the_end_of_the_search_is_refused():
    surface = study.surface(*made_up(True, 2000), factors=np.array([0.5, 0.6]), workers=1)
    with pytest.raises(SystemExit):
        study.best([surface])


def test_chances_are_small_without_a_gain_and_near_one_with_a_large_one():
    rng = np.random.default_rng(4)
    old = rng.uniform(4000, 6000, 98)
    none, large = study.chances(old * (0.99 + rng.normal(0, 0.02, 98)), old, [0.0, 0.05], draws=2000)
    assert none[1] < 0.06 and none[0] <= none[1] and large[0] > 0.95


def outcome(cut=0.01, narrow=0.005, inside=(0.83, 0.88), busy=0.002, chance=0.6, statistic=3.0):
    kind = lambda v: {"cut": [v, 0, 0], "inside 50, 80, 90%, before and after": [[0, 0, inside[0]], [0, 0, inside[1]]]}  # noqa: E731
    by = {g: {"all days": kind(cut), "far apart": kind(0.02), "June to August": kind(0.001), "B of 1.25 or more": kind(busy)} for g in "abc"}
    return {"with numbers from the other groups": {"n": by}, "against narrowing only": {"n": {g: {"cut": [narrow, 0, 0]} for g in "abc"}}, "together": {"n": {"statistic": statistic}},
            "chance of an answer": {"n": {"at the average cut": [0.1, chance]}}}


@pytest.mark.parametrize("change, fails", [({}, None), ({"cut": -0.01}, "1"), ({"statistic": 2.4}, "1"), ({"narrow": -0.001}, "2"), ({"inside": (0.88, 0.95)}, "3"), ({"busy": -0.001}, "4"), ({"chance": 0.49}, "5")])
def test_marks(change, fails):
    found = study.marks("n", outcome(**change))
    assert found["worth a test"] is (fails is None)
    assert [k[0] for k, v in found.items() if not v and k != "worth a test"] == ([fails] if fails else [])


def test_one_factor_a_day_is_found_too():
    rng = np.random.default_rng(5)
    apart, middle = rng.uniform(-1, 3, 20_000), np.full(20_000, 5000.0)
    parts = [normal(middle, np.full(20_000, 100.0))] * 3
    y = middle + 95 * np.exp(0.1 * apart) * rng.normal(size=20_000)
    factor, slope = study.best([study.surface(y, parts, apart, np.array([0.8, 0.85, 0.9, 0.95, 1.0, 1.05]), workers=1)], study.SLOPES)
    assert factor == 0.95 and slope == pytest.approx(0.1, abs=0.02)
