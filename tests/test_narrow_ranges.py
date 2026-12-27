"""Narrower ranges: the factor, the fit on made-up data with a known answer, and that a month's factors use only earlier days."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import narrow_ranges as n  # noqa: E402
import same_day as s  # noqa: E402
from gridcast.load_score import LEVELS, MIDDLE  # noqa: E402
from test_all_cases import runs_for  # noqa: E402
from test_four_ideas import world  # noqa: E402, F401

DECEMBER = pd.Period("2024-12", "M")  # the made-up world begins in November 2024


def test_the_factor_runs_from_near_to_far_over_eight_hours():
    np.testing.assert_allclose(n.scale([0, 4, 8, 17], 0.5, 1.0), [0.5, 0.75, 1.0, 1.0])
    np.testing.assert_allclose(n.scale([0, 4, 8], 1.0, 1.0), 1.0)


def test_narrowing_keeps_the_middle_and_the_order():
    rng = np.random.default_rng(0)
    q = 5000 + np.cumsum(10 + 40 * rng.random((50, 7)), axis=1)
    k = rng.integers(0, 18, 50)
    made = n.narrowed(q, k, 0.4, 0.9)
    np.testing.assert_allclose(made[:, MIDDLE], q[:, MIDDLE])
    np.testing.assert_allclose(made[:, -1] - made[:, 0], n.scale(k, 0.4, 0.9) * (q[:, -1] - q[:, 0]))
    assert (np.diff(made, axis=1) > 0).all()
    np.testing.assert_allclose(n.narrowed(q, k, 1.0, 1.0), q)


def test_the_fit_finds_how_much_too_wide_the_ranges_are():
    rng = np.random.default_rng(1)
    k = np.tile(np.arange(18), 3000)
    middle = 5000 + 300 * rng.random(len(k))
    q = middle[:, None] + 100 * norm.ppf(LEVELS)  # ranges for an error of 100 MW
    assert n.best(middle + 50 * rng.normal(size=len(k)), q, k) == (0.5, 0.5)  # the error is 50 MW at every hour
    spread = 50 * n.scale(k, 1.0, 2.0)  # 50 MW at 06:00, 100 MW from 14:00 on
    assert n.best(middle + spread * rng.normal(size=len(k)), q, k) == (0.5, 1.0)
    assert n.best(middle + 100 * rng.normal(size=len(k)), q, k) == (1.0, 1.0)  # ranges that are right stay


def test_in_the_scored_months_the_forecast_is_the_one_screened(world):  # noqa: F811
    x, base, _, _ = world
    runs = runs_for(x)
    earlier, screened = s.forecasts(x, base, runs, 6, n.months(x, DECEMBER)), s.forecasts(x, base, runs, 6)
    year = x["local_day"].dt.year
    pd.testing.assert_frame_equal(earlier[year == 2025], screened[year == 2025])
    december = (year == 2024) & (x["local_day"].dt.month == 12) & (x["local_hour"] >= 6)
    assert np.abs((earlier - base)[december].to_numpy()).max() > 0 and screened[year == 2024].equals(base[year == 2024])  # only here 2024 is forecast as well


def test_a_months_factors_use_only_earlier_days(world):  # noqa: F811
    x, base, _, _ = world
    f = s.forecasts(x, base, runs_for(x), 6, n.months(x, DECEMBER))
    before, pairs = n.narrow(x, f, DECEMBER)
    january = x["local_day"].dt.year == 2025
    assert list(pairs) == ["2025-01"] and pairs["2025-01"] != (1.0, 1.0)
    late, early = january & (x["local_hour"] >= 6), january & (x["local_hour"] < 6)
    np.testing.assert_allclose(before[late].to_numpy(), n.narrowed(f[late].to_numpy(), x.loc[late, "local_hour"].to_numpy() - 6, *pairs["2025-01"]))
    pd.testing.assert_frame_equal(before[early], f[early])  # the hours before 06:00 stay
    pd.testing.assert_frame_equal(before[~january], f[~january])  # and so does a month that is not scored

    dirty = x.copy()
    dirty.loc[x["local_day"] >= pd.Timestamp("2024-12-30"), "load"] = 1e5  # from two days before the month on, nothing is known
    after, same = n.narrow(dirty, f, DECEMBER)
    assert same == pairs
    pd.testing.assert_frame_equal(before, after)

    wild = x.copy()
    days = (x["local_day"] >= "2024-12-01") & (x["local_day"] <= "2024-12-29")
    wild.loc[days, "load"] += 400 * np.random.default_rng(2).normal(size=int(days.sum()))  # December was much harder to forecast
    wider = n.narrow(wild, f, DECEMBER)[1]["2025-01"]
    assert wider[0] > pairs["2025-01"][0] and wider[1] > pairs["2025-01"][1]

    november = x.copy()
    november.loc[x["local_day"] < "2024-12-01", "load"] = 1e5  # days before the first month are not used
    assert n.narrow(november, f, DECEMBER)[1] == pairs


def test_the_share_inside_counts_the_edges():
    q = np.tile(np.arange(7.0), (4, 1))
    assert n.inside(np.array([0.0, 1.0, 2.0, 3.0]), q) == {"50%": 0.5, "80%": 0.75, "90%": 1.0}
