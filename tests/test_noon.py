"""The noon study: nothing later than 10:00 today is used, a missing hour is bridged, and the rule asks for what the page says."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import noon  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402


def made_up(days: int = 40, seed: int = 1) -> tuple[pd.DataFrame, pd.DataFrame]:
    index = pd.date_range(pd.Timestamp("2015-03-20", tz=EASTERN), periods=days * 24, freq="h").tz_convert("UTC")
    local, rng = index.tz_convert(EASTERN), np.random.default_rng(seed)
    x = pd.DataFrame({"local_day": pd.to_datetime(local.strftime("%Y-%m-%d")), "local_hour": local.hour, "iso": 5000.0 + 500 * np.sin(local.hour / 4)}, index=index)
    x["load"] = x["iso"] + 80 * rng.standard_normal(len(x)).cumsum() / 10 + 20 * rng.standard_normal(len(x))
    f = pd.DataFrame(x["iso"].to_numpy()[:, None] + 100 * np.array([-2, -1.5, -0.7, 0, 0.7, 1.5, 2]), index=index, columns=ls.LEVELS)
    return x, f


def numbers() -> dict:
    return {"shares": {h: np.array([0.1, 0.1, 0.1, 0.2, 0.5]) for h in range(12, 24)}, "widths": dict.fromkeys(range(12, 24), 0.8)}


def test_load_after_ten_changes_nothing_on_its_day():
    x, f = made_up()
    day = x["local_day"].iloc[24 * 20]
    before = noon.at_noon(x, f, numbers())
    later = x.copy()
    later.loc[(x["local_day"] == day) & (x["local_hour"] > noon.LAST_KNOWN), "load"] += 500
    pd.testing.assert_frame_equal(before, noon.at_noon(later, f, numbers()))
    known = x.copy()
    known.loc[(x["local_day"] == day) & (x["local_hour"] == noon.LAST_KNOWN), "load"] += 100
    moved = (noon.at_noon(known, f, numbers()) != before).any(axis=1)
    assert moved.any() and (x.loc[moved, "local_day"] == day).all() and (x.loc[moved, "local_hour"] >= noon.MADE_AT).all()


def test_hours_before_noon_stay_as_they_are():
    x, f = made_up()
    early = x["local_hour"] < noon.MADE_AT
    assert np.allclose(noon.at_noon(x, f, numbers())[early], f[early])


def test_a_missing_hour_takes_the_miss_of_the_hour_before():
    miss = pd.DataFrame([np.arange(24.0)], columns=range(24))
    miss[10] = np.nan
    assert noon.seen(miss)[0].tolist() == [2.5, 7.0, 9.0, 9.0]
    assert noon.seen(miss * np.nan)[0].tolist() == [0, 0, 0, 0]


def test_a_jump_counts_as_a_missing_hour():
    calm, most = pd.DataFrame(0.2, index=[0], columns=range(24)), (0.6, 0.8)
    assert (noon.without_jumps(calm, most) == 0.2).all(axis=None)
    for hour in (9, 10):
        bad = calm.copy()
        bad[hour] = -3.0
        assert (noon.without_jumps(bad, most) == 0.2).all(axis=None)
    grows = calm.copy()
    grows[9], grows[10] = 0.7, 1.2
    assert noon.without_jumps(grows, most)[[9, 10]].iloc[0].tolist() == [0.7, 1.2]
    grows[9] = np.nan
    assert noon.without_jumps(grows, most)[[9, 10]].iloc[0].tolist() == [0.2, 0.2]  # 1.0 in two hours is too much
    grows[10] = 0.9
    assert noon.without_jumps(grows, most)[[9, 10]].iloc[0].tolist() == [0.2, 0.9]


def test_the_operators_forecast_takes_the_mean_miss_of_today():
    x, f = made_up()
    day = x["local_day"] == x["local_day"].iloc[24 * 5]
    miss = (x["load"] - x["iso"])[day & (x["local_hour"] <= 10)].mean()
    middle = noon.on_operator(x, f, 0).iloc[:, ls.MIDDLE]
    assert np.allclose(middle[day], x.loc[day, "iso"] + miss)


@pytest.mark.parametrize("cut, statistic, worst, result", [(0.05, 2.3, 0.01, True), (0.049, 9.0, 0.01, False), (0.2, 2.2, 0.01, False), (0.2, 9.0, -0.001, False)])
def test_the_rule(cut, statistic, worst, result):
    r = {"all days": {"cut": [cut, 0, 0], "statistic": statistic}} | {s: {"cut": [0.1, 0, 0]} for s in noon.SEASONS}
    r["June to August"] = {"cut": [worst, 0, 0]}
    assert noon.passed(r) is result
