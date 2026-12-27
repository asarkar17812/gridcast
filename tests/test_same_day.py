"""A forecast made on the day itself may use only what is known at its hour, and leaves the hours before it alone."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import same_day as s  # noqa: E402
from test_all_cases import runs_for  # noqa: E402
from test_four_ideas import world  # noqa: E402, F401

DAY = pd.Timestamp("2025-01-15")


def test_nothing_later_than_its_hour_changes_a_forecast(world):  # noqa: F811
    x, base, _, _ = world
    for hour in s.MADE_AT.values():
        before = s.forecasts(x, base, runs_for(x), hour)
        rows = x.index[x["local_day"] == DAY]
        made = pd.Timestamp("2025-01-15", tz="America/New_York") + pd.Timedelta(hours=hour)
        dirty = x.copy()
        dirty.loc[x.index + pd.Timedelta(hours=2) > made, "load"] = 1e5  # load not yet known when the forecast is made
        late = made.tz_convert("UTC") - pd.Timedelta(hours=6) + pd.Timedelta(minutes=1)  # bulletins too new to count
        pd.testing.assert_frame_equal(before.loc[rows], s.forecasts(dirty, base, runs_for(x, late), hour).loc[rows])
        early = rows[x.loc[rows, "local_hour"] < hour]
        pd.testing.assert_frame_equal(before.loc[early], base.loc[early])  # the hours that are over stay as they were
        assert np.abs((before - base).loc[rows.difference(early)].to_numpy()).max() > 0
        known = x.copy()
        known.loc[(x["local_day"] == DAY) & (x["local_hour"] == hour - 2), "load"] += 500  # the last hour that is known does count
        assert not before.loc[rows].equals(s.forecasts(known, base, runs_for(x), hour).loc[rows])
        yesterday = x.copy()
        yesterday.loc[(x["local_day"] == DAY - pd.Timedelta(days=1)) & (x["local_hour"] == 23), "load"] += 500
        assert not before.loc[rows].equals(s.forecasts(yesterday, base, runs_for(x), hour).loc[rows])
        newer = s.forecasts(x, base, runs_for(x, late - pd.Timedelta(hours=7)), hour)
        assert not before.loc[rows].equals(newer.loc[rows])  # the bulletin that does count is used


def test_the_simple_rule_carries_todays_miss_over(world):  # noqa: F811
    x, base, _, _ = world
    x = x.assign(load=x["iso"] + 100.0)
    rule = s.simple_rule(x, base, 10)
    np.testing.assert_allclose(rule[0.5], x["iso"] + 100)
    np.testing.assert_allclose(rule[0.95] - rule[0.05], base[0.95] - base[0.05])
    later = x.assign(load=x["load"].mask(x["local_hour"] > 8, 9e5))
    pd.testing.assert_frame_equal(rule, s.simple_rule(later, base, 10))


def test_the_next_hours_fade_over_eight(world):  # noqa: F811
    x, base, _, _ = world
    t = s.load_terms(x, base, 6).loc[x["local_day"] == DAY]
    hour = x.loc[t.index, "local_hour"].to_numpy()
    share = (t["today, next hours"] / t["today"]).to_numpy()
    np.testing.assert_allclose(share[hour == 6], 1)
    np.testing.assert_allclose(share[hour == 10], 0.5)
    np.testing.assert_allclose(share[hour >= 14], 0, atol=1e-12)
