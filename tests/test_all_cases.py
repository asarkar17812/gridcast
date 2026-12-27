"""Later forecasts may use only what is known when they are made, and the cases are the ones the plan names."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import all_cases as a  # noqa: E402
from test_four_ideas import world  # noqa: E402, F401

DAY = pd.Timestamp("2025-01-15")


def runs_for(x, change=None):
    """A bulletin every six hours from 01 UTC, each with its own weather for the next three days."""
    rng, out = np.random.default_rng(0), {}
    for run in pd.date_range(x.index.min().normalize() - pd.Timedelta(days=2), x.index.max(), freq="6h") + pd.Timedelta(hours=1):
        times = pd.date_range(run + pd.Timedelta(hours=5), periods=24, freq="3h")
        out[run] = pd.DataFrame({"temp": 5 + rng.normal(size=24), "wet": 3 + rng.normal(size=24), "cloud": 50 + 20 * rng.normal(size=24)}, index=times)
        if change is not None and run >= change:
            out[run] += 30
    return out


def used(x):
    days = pd.DatetimeIndex(x["local_day"].unique())
    return pd.Series((days - pd.Timedelta(days=1) + pd.Timedelta(hours=1)).tz_localize("UTC"), index=days)


def test_a_later_forecast_uses_nothing_later_than_its_hour(world):  # noqa: F811
    x, base, _, _ = world
    before = a.additions(base, x, runs_for(x), used(x))
    rows = x.index[x["local_day"] == DAY]
    for name, (hour, _) in a.MADE_AT.items():
        made = pd.Timestamp("2025-01-14", tz="America/New_York") + pd.Timedelta(hours=hour)
        dirty = x.copy()
        dirty.loc[x.index + pd.Timedelta(hours=2) > made, "load"] = 1e5  # load not yet known when the forecast is made
        late = made.tz_convert("UTC") - pd.Timedelta(hours=6) + pd.Timedelta(minutes=1)  # bulletins too new to count
        after = a.additions(base, dirty, runs_for(x, late), used(x))[name]
        pd.testing.assert_frame_equal(before[name].loc[rows], after.loc[rows])
        assert np.abs(before[name].loc[rows].to_numpy()).max() > 0
        earlier = a.additions(base, x, runs_for(x, late - pd.Timedelta(hours=7)), used(x))[name]
        assert not before[name].loc[rows].equals(earlier.loc[rows])  # the bulletin that does count is used


def test_todays_load_reaches_the_hour_the_plan_names(world):  # noqa: F811
    x, base, _, _ = world
    for hour, last in ((17, 15), (21, 19)):
        changed = x.copy()
        k = (x["local_day"] == DAY - pd.Timedelta(days=1)) & (x["local_hour"] == last)
        changed.loc[k, "load"] += 500
        assert not a.load_terms(changed, base, hour).loc[x["local_day"] == DAY].equals(a.load_terms(x, base, hour).loc[x["local_day"] == DAY])
        changed = x.copy()
        k = (x["local_day"] == DAY - pd.Timedelta(days=1)) & ((x["local_hour"] > last) | (x["local_hour"] < 9))
        changed.loc[k, "load"] += 500
        pd.testing.assert_frame_equal(a.load_terms(changed, base, hour).loc[x["local_day"] == DAY], a.load_terms(x, base, hour).loc[x["local_day"] == DAY])


def test_the_ten_cases_cover_every_hour_once_in_each_way(world):  # noqa: F811
    x = world[0].assign(iso_day_max=np.linspace(6000, 9500, len(world[0])))
    c = a.cases(x)
    assert len(c) == 12
    for group in (list(dict.fromkeys(a.SEASONS.values())), list(a.LEVELS)):
        assert (sum(c[n].astype(int) for n in group) == 1).all()
