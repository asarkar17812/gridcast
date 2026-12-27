"""The width of the range: what is known in advance, the fits on made-up data with a known answer, and that no later day is used."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import older_years as o  # noqa: E402
import range_width as r  # noqa: E402
from gridcast import evening, today  # noqa: E402
from gridcast.load_score import LEVELS, MIDDLE  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)


class Here:
    """In place of a pool of processes."""

    map = staticmethod(map)


@pytest.fixture(scope="module")
def world() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Made-up hours from November 2011 to March 2014 with ranges for a miss of 100 MW."""
    rng = np.random.default_rng(0)
    index = pd.date_range("2011-11-01", "2014-04-01", freq="h", tz=EASTERN, inclusive="left").tz_convert("UTC")
    local = index.tz_convert(EASTERN)
    x = pd.DataFrame({"local_day": pd.to_datetime(local.strftime("%Y-%m-%d")), "local_hour": local.hour}, index=index)
    n = x["local_day"].rank(method="dense").to_numpy()
    x["iso"] = 5000 + 900 * np.sin(2 * np.pi * (n - 150) / 365) + 800 * np.sin(np.pi * x["local_hour"] / 24) + 700 * rng.random(int(n.max()))[n.astype(int) - 1]
    x["blend_tmean"] = 13 + 12 * np.sin(2 * np.pi * (n - 150) / 365)
    x["iso_day_max"] = x.groupby("local_day")["iso"].transform("max")
    x["load"] = x["iso"] + 100 * rng.normal(size=len(x))
    return x, pd.DataFrame(x["iso"].to_numpy()[:, None] + 100 * norm.ppf(LEVELS), index=index, columns=LEVELS)


def test_busyness_uses_only_the_days_before(world):
    x, _ = world
    b = r.busyness(x)
    day = pd.Timestamp("2013-06-10")
    peak = x.groupby("local_day")["iso"].max()
    assert b[day] == pytest.approx(peak[day] / peak[day - 365 * DAY : day - DAY].mean())
    later = x.copy()
    later.loc[later["local_day"] > day, "iso"] *= 3
    assert r.busyness(later)[:day].equals(b[:day])
    np.testing.assert_allclose(r.busy_term(pd.Series([1.0, 1.25, 1.40, 1.55, 2.0])), [0, 0, 1, 2, 2], atol=1e-9)


def test_disagreement_is_held_and_missing_bulletins_change_nothing():
    days = pd.date_range("2010-01-01", periods=400)
    one, rng = pd.Series(20.0, index=days), np.random.default_rng(1)
    two = one + 1.5 + rng.normal(size=400)
    two.iloc[-1] = 40.0  # far apart
    two.iloc[-3] = np.nan
    d = r.disagreement(one, two)
    assert d.iloc[-1] == 2 and d.iloc[-3] == 0
    assert (d.iloc[:20] == 0).all() and d.min() >= -1  # not enough days yet
    changed = two.copy()
    changed.iloc[300:] = 0.0
    assert r.disagreement(one, changed).iloc[:300].equals(d.iloc[:300])


def test_recent_misses_stop_two_days_before(world):
    x, f = world
    before, day = r.recent(x, f), pd.Timestamp("2013-06-10")
    wild = x.copy()
    wild.loc[wild["local_day"] >= day - DAY, "load"] += 5000
    after = r.recent(wild, f)
    assert after[:day].equals(before[:day]) and after[day + DAY] > before[day + DAY]
    wide = x.copy()
    wide.loc[wide["local_day"] >= day - 30 * DAY, "load"] = f.loc[wide["local_day"] >= day - 30 * DAY, 0.5] + 1e5
    assert r.recent(wide, f)[day] == 1  # held


def test_scaling_keeps_the_middle_and_the_order(world):
    _, f = world
    q = f.to_numpy()[:500]
    s = np.random.default_rng(2).uniform(0.1, 4, 500)
    made = r.scaled(q, s)
    np.testing.assert_allclose(made[:, MIDDLE], q[:, MIDDLE])
    np.testing.assert_allclose((made[:, 6] - made[:, 0]) / (q[:, 6] - q[:, 0]), np.clip(s, 0.3, 3))
    assert (np.diff(made, axis=1) > 0).all()
    np.testing.assert_allclose(r.scaled(q, np.ones(500)), q)


def test_the_fits_find_the_true_width():
    rng = np.random.default_rng(3)
    n = 60_000
    q, z = 5000 + 100 * np.tile(norm.ppf(LEVELS), (n, 1)), np.where(rng.random(n) < 0.3, rng.uniform(0, 2, n), 0.0)
    assert r.fit_one(5000 + 100 * (1 + 0.4 * z) * rng.normal(size=n), q, z) == pytest.approx(0.4, abs=0.03)
    assert r.fit_one(5000 + 100 * rng.normal(size=n), q, z) == pytest.approx(0, abs=0.03)
    assert r.fit_one(5000 + 100 * rng.normal(size=n), q, np.zeros(n)) == 0
    k = rng.integers(0, 18, n)
    right = r.by_hours(k, 0.6, 0.9) + 0.3 * z
    assert r.fit_three(5000 + 100 * right * rng.normal(size=n), q, k, z) == pytest.approx((0.6, 0.9, 0.3), abs=0.04)


def test_one_side_alone_moves_only_that_side():
    q = 5000 + 100 * np.tile(norm.ppf(LEVELS), (4, 1))
    low, high = r.half_of(q, 0), r.half_of(q, 1)
    np.testing.assert_allclose(low[:, :MIDDLE], q[:, :MIDDLE])
    assert (low[:, MIDDLE:] == 5000).all() and (high[:, : MIDDLE + 1] == 5000).all()


@pytest.mark.parametrize("ahead", [False, True])
def test_a_months_numbers_use_only_earlier_days(world, ahead):
    x, f = world
    keep = x["local_day"] >= "2012-11-01"
    x, f = x[keep], f[keep]
    if ahead:
        keep = x["local_hour"] >= 6
        x, f = x[keep], f[keep]
    term, first = (x["local_day"].dt.dayofyear % 5 == 0).to_numpy(dtype=float), pd.Period("2014-02", "M")
    made, numbers = r.walk(x, f, term, first, not ahead, ahead, Here)
    wild = x.copy()
    wild.loc[wild["local_day"] >= "2014-01-30", "load"] += 700  # the two days before February are not known either
    again, others = r.walk(wild, f, term, first, not ahead, ahead, Here)
    february = x["local_day"].dt.month == 2
    pd.testing.assert_frame_equal(again[february], made[february])
    assert numbers["2014-02"] == others["2014-02"] and numbers["2014-03"] != others["2014-03"]
    earlier = x["local_day"] < "2014-02-01"
    pd.testing.assert_frame_equal(made[earlier], f[earlier])


def test_the_same_day_forecast_agrees_with_the_forecasts_own_code(world):
    x, f = world
    made, day = r.same_day(x, f), pd.Timestamp("2013-07-10")
    pick = lambda d: (x.loc[x["local_day"] == d], f[x["local_day"] == d])  # noqa: E731

    def last_evening(d):
        (xb, fb), (xd, fd) = pick(d - DAY), pick(d)
        return fd.to_numpy() + (evening.shift(xd, None, evening.so_far(xb["load"], fb.to_numpy(), xb["local_hour"])) * (fd.iloc[:, -1] - fd.iloc[:, 0]).to_numpy() / 4)[:, None]

    xd, late = pick(day)[0], last_evening(day)
    known = today.so_far(xd["load"], late, xd["local_hour"]), today.late_yesterday(pick(day - DAY)[0]["load"], last_evening(day - DAY), pick(day - DAY)[0]["local_hour"])
    k = (xd["local_hour"] >= 6).to_numpy()
    np.testing.assert_allclose(made.loc[xd.index[k]].to_numpy(), today.forecast(xd[k], late[k], None, *known))


def test_the_peaks_past_misses_give_its_range(world):
    x, f = world
    p = r.peaks(x, f)
    day = pd.Timestamp("2013-07-10")
    k = x["local_day"] == day
    assert p.loc[day, "actual"] == x.loc[k, "load"].max() and p.loc[day, "middle"] == f.loc[k, 0.5].max()
    ways = r.peak_ranges(p, pd.Period("2013-07", "M"))
    a, b, c = ways.values()
    assert (b.loc[day].to_numpy() > a.loc[day].to_numpy()).all()  # the highest of 24 noisy hours lies above any one of them
    y = p.loc[c.index, "actual"].to_numpy()
    held = {name: np.mean((y >= q.iloc[:, 0]) & (y <= q.iloc[:, -1])) for name, q in (("a", a), ("c", c))}
    assert held["c"] == pytest.approx(0.9, abs=0.05) and held["a"] < held["c"]
    wild = p.copy()
    wild.loc["2013-06-29":, "actual"] += 5000
    pd.testing.assert_frame_equal(r.peak_ranges(wild, pd.Period("2013-07", "M"))["c. past misses of the peak"][:"2013-07-31"], c[:"2013-07-31"])


def case(cut, inside=(0.86, 0.88), low=0.12):
    return {"cut": cut, "before": {"inside 90%": inside[0]}, "after": {"inside 90%": inside[1]}, "outside 90% before": [0.14, low, 0.2]}


def test_the_pass_mark():
    names = ["all hours", "2013 to 2016", "2017 to 2019", "December to February", "March to May", "June to August", "September to November", *r.CUTS]
    assert len(names) == 11
    good = {n: case([0.01, 0.001, 0.02]) for n in names} | {"B 1.25 or more": case(None)}
    assert r.verdict("1. busy days", good)["passes"] and r.verdict("3. recent misses", good)["passes"]
    zero = good | {"December to February": case([0.0, 0.0, 0.0])}
    assert r.verdict("1. busy days", zero)["passes"] and not r.verdict("3. recent misses", zero)["passes"]
    assert not r.verdict("1. busy days", good | {"March to May": case([-0.003, -0.01, 0.0])})["passes"]
    assert not r.verdict("1. busy days", good | {"B 1.40 or more": case([0.01, 0.0, 0.0], low=0.09)})["passes"]
    assert not r.verdict("1. busy days", good | {"B 1.25 or more": case(None, inside=(0.89, 0.93))})["passes"]
    assert not r.verdict("4. 06:00, busy days", good | {"June to August": case([0.01, -0.001, 0.02])})["passes"]


def test_the_interval_of_a_share_counts_weeks_and_not_hours():
    index = pd.date_range("2013-01-07", periods=24 * 7 * 40, freq="h", tz=EASTERN).tz_convert("UTC")
    whole_weeks = np.repeat(np.arange(40) % 4 == 0, 24 * 7).astype(float)
    share, low, high = r.ratio(whole_weeks, np.ones(len(index)), index, 0.05)
    assert share == 0.25 and low < 0.15 and high > 0.35
    assert r.spells(pd.DatetimeIndex(["2013-07-01", "2013-07-02", "2013-07-04", "2013-07-09"])) == 2


def test_bulk_time_stamps_count_as_the_usual_hour():
    day = pd.Series(pd.to_datetime(["2019-07-04", "2019-07-05"]))
    posted = pd.Series(pd.to_datetime(["2020-01-28 10:40", "2019-07-05 11:30"]))
    assert o.unstamped(posted, day).tolist() == [pd.Timestamp("2019-07-04 08:00"), pd.Timestamp("2019-07-05 11:30")]


def test_a_missing_run_is_left_out_and_the_hours_between_are_filled():
    run = pd.Timestamp("2010-07-01", tz="UTC")
    times = pd.date_range(run + pd.Timedelta(hours=6), run + pd.Timedelta(hours=60), freq="3h")
    native = pd.DataFrame({"run": run, "valid_time": times, "temperature_2m": np.arange(len(times), dtype=float), "dew_point_2m": 10.0, "cloud_cover": 50.0, "wind_speed_10m": 3.0})
    made = o.day_ahead(native, "NYC")
    assert made["local_day"].unique().tolist() == [pd.Timestamp("2010-07-02")] and len(made) == 24
    assert np.allclose(np.diff(made["temperature_2m"]), 1 / 3)
    assert (made["available_at"] <= pd.Timestamp("2010-07-01 14:00", tz="UTC")).all()  # 10:00 New York time the day before
