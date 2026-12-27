"""School and religious days off: the right dates, and an effect is found only where there is one."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import school_days as s  # noqa: E402


@pytest.mark.parametrize("day", ["2005-10-04", "2008-09-30", "2013-09-05", "2016-10-03", "2019-09-30", "2023-09-16", "2024-10-03", "2025-09-23", "2026-09-12"])
def test_the_jewish_new_year_falls_on_the_known_days(day):
    assert s.rosh_hashanah(int(day[:4])) == pd.Timestamp(day)


def test_each_day_gets_its_group():
    group = s.group_of(pd.date_range("2025-01-01", "2025-12-31"))
    of = lambda g: [f"{d:%m-%d}" for d in group.index[group == g]]  # noqa: E731
    assert of("religious days off") == ["04-18", "09-23", "09-24", "10-02"]
    assert of("Passover and Easter") == ["04-14", "04-21"]  # it began on Sunday 13 April and ended on Sunday 20 April
    assert of("Presidents' week") == ["02-19", "02-20", "02-21"]  # the Tuesday is marked as the day after a holiday
    assert not (s.group_of(pd.date_range("2013-01-01", "2013-12-31")) == "Presidents' week").any()


def misses(effect):
    days = pd.date_range("2005-02-01", "2019-12-31")
    rng = np.random.default_rng(0)
    slow = pd.Series(rng.normal(0, 0.3, len(days)), days).rolling(60, min_periods=1).sum()
    return slow + rng.normal(0, 1, len(days)) + effect * (s.group_of(days) == "religious days off")


def test_only_the_group_with_an_effect_earns_a_mark():
    e = s.effects(misses(-2.0))
    result = {g: s.judge(e[e["group"] == g]) for g in s.GROUPS}
    assert [r["earns a mark"] for r in result.values()] == [True, False, False]
    assert result["religious days off"]["2005 to 2019"]["effect, %"] == pytest.approx(-2, abs=0.5)
    assert not s.judge(s.effects(misses(0.0)).query("group == 'religious days off'"))["earns a mark"]


def test_a_day_is_measured_on_the_hours_that_both_have():
    hours = pd.date_range("2025-01-06 05:00", periods=72, freq="h", tz="UTC")
    ahead = pd.Series(5000.0 + 100 * (np.arange(72) % 24), hours)
    load = ahead * 1.01
    load.iloc[3], load.iloc[24:30] = np.nan, np.nan
    miss = s.daily_miss(load, ahead)
    assert list(miss.index) == [pd.Timestamp("2025-01-06"), pd.Timestamp("2025-01-08")] and np.allclose(miss, 100 * np.log(1.01))
