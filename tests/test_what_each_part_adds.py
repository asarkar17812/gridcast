"""What each part of the forecast adds: hidden inputs leave no trace, and the shares of the parts sum to the whole gain."""
import sys
from itertools import permutations
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "scripts"), str(Path(__file__).resolve().parent)]
import what_each_part_adds as parts  # noqa: E402
from gridcast import load_inputs  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from test_load import _world  # noqa: E402

ALWAYS = {"local_day", "local_hour", "decision_time", "load", "iso", "iso_day_mean", "iso_day_max", "iso_day_min"}
OF = {
    parts.PAST: [*parts.ZERO, "miss_abs_7d", "miss_abs_28d", "load_last_week"],
    parts.NEWEST: ["miss_morning", "miss_day2", "load_latest"],
    parts.OTHER: ["iso_older", "iso_state"],
    parts.CALENDAR: ["weekday", "holiday", "after_holiday", "bridge", "year_sin", "year_cos"],
}


@pytest.fixture(scope="module")
def x():
    p, tables = _world("2023-11-01", 200)
    return load_inputs.build(p, tables)


def columns(x):
    rest = set(x) - ALWAYS - {c for group in OF.values() for c in group}
    return OF | {parts.WEATHER: sorted(rest)}


def test_every_input_belongs_to_one_group_and_the_rest_is_weather(x):
    assert all(c.startswith(("temp", "dew", "wet", "cloud", "wind", "site", "solar", "blend_", "nyiso_", "actual2_", "gap_")) for c in columns(x)[parts.WEATHER])


@pytest.mark.parametrize("group", parts.INPUTS)
def test_what_is_hidden_leaves_no_trace_and_the_rest_stays(x, group):
    bad, own = x.copy(), columns(x)[group]
    bad[own] = np.random.default_rng(0).normal(0, 1e4, (len(x), len(own)))
    for model in parts.MODELS:
        pd.testing.assert_frame_equal(parts.hide(bad, frozenset({group}), model), parts.hide(x, frozenset({group}), model))
    others = [c for c in x if c not in own]
    pd.testing.assert_frame_equal(parts.hide(x, frozenset({group}))[others], x[others])


def test_with_everything_hidden_the_models_know_the_hour_and_nyisos_forecast_only(x):
    bad = x.copy()
    for own in columns(x).values():
        bad[own] = 7.0
    for model in parts.MODELS:
        z = parts.hide(x, frozenset(parts.INPUTS), model)
        pd.testing.assert_frame_equal(parts.hide(bad, frozenset(parts.INPUTS), model), z)
        left = z.drop(columns=[*ALWAYS, "iso_older", "iso_state"]).groupby(z["local_hour"]).nunique()
        assert left.max().max() <= 1


def test_hidden_weather_follows_the_season_only_if_asked(x):
    season = lambda z: parts.hide(x, frozenset({parts.WEATHER}), climate=z)["blend_tmean"].nunique()  # noqa: E731
    assert season(True) > 100 and season(False) == 1


def test_every_model_forecasts_with_every_combination_hidden(x):
    x = x[x["local_day"] >= x["local_day"].min() + 35 * parts.DAY]
    last = x["local_day"] > x["local_day"].max() - 5 * parts.DAY
    block, y = x.drop(columns="load"), x.loc[~last, "load"]
    for name, fit_predict in parts.MODELS.items():
        for known in (parts.every(parts.INPUTS) if name == "linear" else [frozenset(), frozenset({parts.WEATHER}), frozenset({parts.PAST})]):
            hidden = frozenset(parts.INPUTS) - known
            q = fit_predict(parts.hide(block[~last], hidden, name), y, parts.hide(block[last], hidden, name))
            assert np.isfinite(q).all() and (np.diff(q, axis=1) >= 0).all(), (name, known)


def test_shares_are_the_mean_over_every_order_and_sum_to_the_whole_gain():
    names, rng = ("a", "b", "c", "d"), np.random.default_rng(1)
    loss = {s: rng.uniform(1, 2, 6) for s in parts.every(names)}
    out = parts.shared_out(names, loss)
    by_hand = {n: np.zeros(6) for n in names}
    for order in permutations(names):
        for k, n in enumerate(order):
            by_hand[n] += (loss[frozenset(order[:k])] - loss[frozenset(order[: k + 1])]) / 24
    for n in names:
        np.testing.assert_allclose(out[n]["average"], by_hand[n])
        np.testing.assert_allclose(out[n]["added last"], loss[frozenset(names) - {n}] - loss[frozenset(names)])
    np.testing.assert_allclose(sum(out[n]["average"] for n in names), loss[frozenset()] - loss[frozenset(names)])


def test_two_parts_that_say_the_same_share_the_gain_and_an_idle_one_gets_none():
    known = lambda s: 5.0 if s & {"a", "same as a"} else 8.0  # noqa: E731
    names = ("a", "same as a", "idle")
    out = parts.shared_out(names, {s: np.array([known(s)]) for s in parts.every(names)})
    assert [float(out[n]["average"][0]) for n in names] == pytest.approx([1.5, 1.5, 0])
    assert float(out["a"]["by itself"][0]) == 3 and float(out["a"]["added last"][0]) == 0


def test_figures_agree_with_the_frozen_scoring_code():
    index = pd.date_range("2025-01-01 05:00", periods=24 * 200, freq="h", tz="UTC")
    rng = np.random.default_rng(2)
    old = rng.gamma(2, 50, len(index))
    new = old * rng.uniform(0.6, 1.2, len(index))
    keep = np.asarray(index.month != 3)
    w = parts.Weeks(index, keep)
    f = w.figure(w.sums(old) - w.sums(new), w.sums(old))
    assert f["share"] == pytest.approx(ls.gain(new[keep], old[keep], index[keep]))
    assert f["MW"][0] == pytest.approx((old - new)[keep].mean())


def test_the_middle_of_one_with_the_range_of_another():
    a, b = np.array([[1, 2, 3, 4, 5, 6, 7.0]]), np.array([[70, 80, 90, 100, 120, 140, 160.0]])
    assert parts.around(a, b).tolist() == [[-26, -16, -6, 4, 24, 44, 64]]
