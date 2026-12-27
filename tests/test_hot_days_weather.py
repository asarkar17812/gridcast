"""Offline tests of scripts/hot_days_weather.py, on made-up weather and load."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hot_days_weather as hot  # noqa: E402

DAYS = pd.date_range("2015-04-22", "2016-08-31")


@pytest.fixture
def rng():
    return np.random.default_rng(1)


def test_a_mean_of_earlier_days_ends_two_days_before():
    z = pd.Series(np.arange(40.0), index=pd.date_range("2015-05-01", periods=40))
    assert hot.usual(z).iloc[30] == np.arange(8, 29).mean()  # D-22 to D-2
    assert hot.usual(z).iloc[:8].isna().all() and hot.usual(z).iloc[8] == 3


def test_the_past_week_ends_three_days_before():
    truth = pd.DataFrame({"dry": 20 + np.arange(30.0)}, index=pd.date_range("2015-07-01", periods=30))
    assert hot.past_week(truth).iloc[20] == np.arange(11, 18).mean()
    changed = truth.copy()
    changed.iloc[18:] = 99
    assert hot.past_week(changed).iloc[20] == hot.past_week(truth).iloc[20]


def test_hours_come_from_the_one_run_of_the_day():
    day = pd.Timestamp("2015-07-02")
    run = pd.Timestamp("2015-07-01 06:00", tz="UTC")
    steps = pd.date_range(run + pd.Timedelta(hours=6), periods=19, freq="3h")
    rows = [{"station": s, "run_time": r, "valid_time": t, "tmp": 20 + k + 100 * (r != run), "dpt": 10.0} for r in (run, run + pd.Timedelta(hours=6)) for s in ("KNYC", "KLGA", "KJFK") for k, t in enumerate(steps)]
    h = hot.hourly(pd.DataFrame(rows), {day: run})
    assert len(h) == 24 and h.index[0] == pd.Timestamp("2015-07-02 04:00", tz="UTC")
    assert h["dry"].to_numpy().max() < 60 and np.allclose(np.diff(h["dry"]["KNYC"]), 1 / 3)
    assert len(hot.daily(h)) == 1


def test_a_day_with_a_missing_hour_has_no_mean():
    index = pd.date_range("2015-07-02 04:00", periods=24, freq="h", tz="UTC")
    three = pd.DataFrame(1.0, index=index, columns=pd.MultiIndex.from_product([["dry", "wet"], hot.CITY]))
    three["local_day"] = pd.Timestamp("2015-07-02")
    assert hot.daily(three)["dry"].iloc[0] == 1
    three.iloc[5, 0] = np.nan
    assert np.isnan(hot.daily(three)["dry"].iloc[0])


def test_the_blend_finds_the_better_source_and_never_looks_ahead(rng):
    truth = pd.Series(24 + rng.normal(size=len(DAYS)), index=DAYS)
    anchor, good = truth + rng.normal(size=len(DAYS)), truth + 0.3 * rng.normal(size=len(DAYS))
    first = pd.Timestamp("2015-06-01")
    news = hot.blend(truth, anchor, {"good": good}, first)
    late = DAYS >= pd.Timestamp("2016-06-01")
    left = lambda f: ((truth - f) - hot.usual(truth - f))[late].std()  # noqa: E731
    assert left(anchor + news) < 0.6 * left(anchor)
    other = truth.copy()
    other[DAYS >= pd.Timestamp("2016-06-28")] += 50  # known only after the fit of July 2016 and two days before 30 June
    again = hot.blend(other, anchor, {"good": good}, first)
    same = DAYS < pd.Timestamp("2016-06-30")
    pd.testing.assert_series_equal(news[same], again[same])


def test_a_missing_source_brings_no_news(rng):
    truth = pd.Series(24 + rng.normal(size=len(DAYS)), index=DAYS)
    anchor, good = truth + rng.normal(size=len(DAYS)), truth.copy()
    good[pd.Timestamp("2016-07-10")] = np.nan
    assert hot.blend(truth, anchor, {"good": good}, pd.Timestamp("2015-06-01"))[pd.Timestamp("2016-07-10")] == 0


def test_a_summer_is_never_in_its_own_fit(rng):
    days = pd.DatetimeIndex([d for y in range(2009, 2020) for d in pd.date_range(f"{y}-06-01", f"{y}-08-31")])
    z = pd.DataFrame(rng.normal(size=(len(days), 2)), index=days)
    y = pd.Series(z[0] + 0.1 * rng.normal(size=len(days)), index=days)
    changed = y.where(days.year != 2013, 1000.0)
    pd.testing.assert_series_equal(hot.left_out(z, y)[days.year == 2013], hot.left_out(z, changed)[days.year == 2013])
    forward = hot.left_out(z, y, forward=True)
    assert forward[days.year < 2012].isna().all() and forward[days.year >= 2012].notna().all()
    later = y.where(days.year < 2014, 1000.0)
    pd.testing.assert_series_equal(forward[days.year == 2014], hot.left_out(z, later, forward=True)[days.year == 2014])


def _summers(rng, effect: float):
    days = pd.DatetimeIndex([d for y in range(2009, 2020) for d in pd.date_range(f"{y}-06-01", f"{y}-08-31")])
    news = rng.normal(size=len(days))
    miss = effect * news + 2 * rng.normal(size=len(days))
    m = pd.DataFrame({"iso": 7000.0, "miss": miss, "load": 7000 * np.exp(miss / 100)}, index=days)
    base = pd.DataFrame({"noise": rng.normal(size=len(days))}, index=days)
    return m, base, pd.DataFrame({"news": news}, index=days)


def test_the_mark_passes_a_real_effect_and_not_an_empty_one(rng):
    m, base, news = _summers(rng, 1.0)
    before = hot.left_out(base, m["miss"])
    r = hot.judge(m, before, hot.left_out(base.join(news), m["miss"]))
    assert r["passes"] and 0.8 < r["slope"][0] < 1.2 and r["days"] == 11 * 92
    m, base, news = _summers(rng, 0.0)
    before = hot.left_out(base, m["miss"])
    assert not hot.judge(m, before, hot.left_out(base.join(news), m["miss"]))["passes"]


def test_ranges_follow_a_warning_that_is_real(rng):
    days = pd.DatetimeIndex([d for y in range(2009, 2020) for d in pd.date_range(f"{y}-06-01", f"{y}-08-31")])
    s, above = pd.Series(rng.normal(size=len(days)), index=days), pd.Series(rng.uniform(0, 3, len(days)), index=days)
    miss = rng.normal(size=len(days)) * np.exp(0.5 + 0.2 * above + 0.4 * s)
    m = pd.DataFrame({"iso": 7000.0, "miss": miss, "load": 7000 * np.exp(miss / 100)}, index=days)
    r = hot.judge_ranges(m, pd.Series(0.0, index=days), above, s, draws=100)
    assert r["passes"] and abs(r["g"][0] - 0.4) < 0.1 and abs(r["inside 90%"][1] - 0.9) < 0.03


def test_the_terms_of_another_summer_keep_their_calendar_day():
    days = pd.date_range("2019-06-01", "2019-06-03")
    whole = {"a": pd.DataFrame({"x": np.arange(4018.0)}, index=pd.date_range("2009-01-01", periods=4018))}
    moved = hot.rotated({"a": whole["a"].reindex(days)}, days, 1, whole)["a"]
    assert (moved.index == days).all() and moved["x"].iloc[0] == whole["a"].loc["2009-06-01", "x"]


def test_nothing_after_the_decision_enters_the_base():
    days = pd.date_range("2015-05-01", "2015-08-31")
    rng = np.random.default_rng(0)
    m = pd.DataFrame({"miss": rng.normal(size=len(days)), "morning": rng.normal(size=len(days))}, index=days)
    w = {k: pd.DataFrame(rng.normal(20, 3, (len(days), 2)), index=days, columns=["dry", "wet"]) for k in ("GFS", "NYISO")}
    d, changed = pd.Timestamp("2015-07-15"), m.copy()
    changed.loc[d - hot.DAY :, "miss"] = 99  # the whole of D-1 is not known, its morning is
    changed.loc[d:, "morning"] = 99
    pd.testing.assert_series_equal(hot.base_terms(m, w).loc[d], hot.base_terms(changed, w).loc[d])


def test_a_warning_scales_the_range_and_leaves_the_middle():
    base = pd.DataFrame([[1.0, 2, 3, 4, 5, 6, 7]], columns=hot.ls.LEVELS)
    q = hot.scaled(base, np.array([2.0]))[0]
    assert q[hot.ls.MIDDLE] == 4 and q[0] == -2 and q[-1] == 10


def test_the_strength_of_a_warning_is_learned_from_earlier_days_only(rng):
    days = pd.date_range("2024-05-01", "2025-07-31")
    x = pd.DataFrame({"local_day": days, "load": 0.0}, index=(days + pd.Timedelta(hours=12)).tz_localize("UTC"))
    s, heat = pd.Series(rng.normal(size=len(days)), index=days), pd.Series(1.0, index=days)
    size = 100 * np.exp(0.5 * s.to_numpy())
    x["load"] = 7000 + size * rng.normal(size=len(days))
    from scipy.stats import norm
    base = pd.DataFrame(7000 + 100 * norm.ppf(hot.ls.LEVELS) * np.ones((len(days), 1)), index=x.index, columns=hot.ls.LEVELS)
    new, used = hot.warned(base, x, s, heat)
    assert 0.3 < used["2025-07"] < 0.7
    late = x.copy()
    late.loc[late["local_day"] >= "2025-06-29", "load"] = 99999.0  # the fit of July ends on 28 June, as in the frozen model
    again, _ = hot.warned(base, late, s, heat)
    pd.testing.assert_frame_equal(new, again)
    assert (new[x["local_day"].dt.year == 2024] == base[x["local_day"].dt.year == 2024]).all().all()


def test_a_halved_weather_error_is_a_cut_of_three_quarters(rng):
    days = pd.date_range("2024-05-01", "2025-08-31")
    before, weight = pd.Series(rng.normal(size=len(days)), index=days), pd.Series(1.0, index=days)
    weight.iloc[:10] = 0  # days without heat do not count
    out = hot.weighted_cut(before / 2, before, weight, pd.Timestamp("2024-12-31"))
    assert out["days"] == len(days) - 10
    assert out["cut"] == pytest.approx([0.75] * 3) and out["first half"] == pytest.approx(0.75) == out["second half"]


def test_percent_per_degree_is_recovered_beside_what_is_held(rng):
    days = pd.date_range("2015-06-01", periods=700)
    held = np.c_[np.ones(700), rng.normal(size=700)]
    z = pd.DataFrame({"told": held[:, 1] + rng.normal(size=700), "rest": rng.normal(size=700)}, index=days)
    y = 1.0 * z["told"] + 3.0 * z["rest"] + 5 * held[:, 1] + rng.normal(size=700)
    out = hot.per_degree(y, z, held, draws=200)
    for name, true in (("told", 1.0), ("rest", 3.0)):
        assert out[name][1] < true < out[name][2] and out[name][0] == pytest.approx(true, abs=0.15)


def test_the_best_blend_of_the_known_sources_uses_nothing_after_two_days_before(rng):
    make = lambda: pd.DataFrame(rng.normal(22, 3, (len(DAYS), 2)), index=DAYS, columns=list(hot.KINDS))  # noqa: E731
    truth, anchor, own, d = make(), make(), make(), pd.Timestamp("2016-07-15")
    late = truth.copy()
    late.loc[d - hot.DAY :] = 99
    a, b = (hot.more_from_known(t, anchor, {"NYISO": own}, "wet") for t in (truth, late))
    assert len(a) == 6
    for k in a:
        assert a[k].loc[d] == b[k].loc[d]
    assert a["D-2"].loc[d] - anchor["wet"].loc[d] == pytest.approx((truth["wet"] - anchor["wet"]).loc[d - 2 * hot.DAY])


def test_leaving_out_a_week_at_a_time_is_centred_on_the_whole(rng):
    from scipy.stats import norm
    z, week = rng.normal(size=1400), np.repeat(np.arange(14), 100)
    y = 100 * np.exp(0.4 * z) * rng.normal(size=1400)
    base = pd.DataFrame(100 * norm.ppf(hot.ls.LEVELS) * np.ones((1400, 1)), columns=hot.ls.LEVELS)
    g, low, high = hot.without_a_week(base, y, z, week)
    assert low < 0.4 < high and g == pytest.approx((low + high) / 2) and high - low < 0.4
