import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from peak_timing import STARTS, choose, interval, schedules, score_days  # noqa: E402


def inputs(first, end):
    local = pd.date_range(first, end, freq="h", tz=EASTERN, inclusive="left")
    midnight = local.tz_localize(None).normalize()
    deadline = (midnight - pd.Timedelta(hours=14)).tz_localize(EASTERN).tz_convert("UTC")
    x = pd.DataFrame({"decision_time": deadline, "load": 100., "iso": 100.}, index=local.tz_convert("UTC"))
    x.loc[local.hour == 6, "iso"] = 150.
    x.loc[local.hour == 21, "load"] = 150.
    return x, x.load.copy()


@pytest.mark.parametrize("first,end,n", [
    ("2025-03-09", "2025-03-10", 23), ("2025-11-02", "2025-11-03", 25),
    ("2026-03-09", "2026-03-10", 24), ("2026-11-02", "2026-11-03", 24),
])
def test_calendar_cutoff_and_common_hour_alignment(first, end, n):
    x, median = inputs(first, end)
    day = score_days(x, median.iloc[::-1], first, end).iloc[0]
    assert day.hours == n
    assert (day.iso_start, day.model_start, day.gain) == (5, 20, 9.5)
    # Outcomes cannot change either schedule.
    x["load"] = x.iso
    reversed_day = score_days(x, median, first, end).iloc[0]
    assert (reversed_day.iso_start, reversed_day.model_start, reversed_day.gain) == (5, 20, -9.5)
    x.loc[x.index[0], "decision_time"] += pd.Timedelta(minutes=1)
    assert score_days(x, median, first, end).empty


def test_whole_days_excluded_for_missing_duplicate_or_invalid_hours():
    first, end = "2025-05-03", "2025-05-08"
    x, median = inputs(first, end)
    # May 5 and 6 share the known bad run of load readings.
    assert score_days(x, median, first, end).index.day.tolist() == [3, 4, 7]
    median = pd.concat([median.iloc[1:], median.iloc[[24]]])
    x.loc[x.index[-1], "iso"] = np.nan
    assert score_days(x, median, first, end).empty


def test_power_energy_and_charge_times_for_all_starts():
    hour = np.arange(24)
    net = schedules(hour)
    np.testing.assert_array_equal(STARTS, np.arange(5, 21))
    for row, start in zip(net, STARTS):
        np.testing.assert_array_equal(np.flatnonzero(row < 0), [start, start + 1])
        np.testing.assert_array_equal(np.flatnonzero(row > 0), [3, 4, 22, 23])
        np.testing.assert_allclose(row[row < 0], -9.5)
        np.testing.assert_allclose(row[row > 0], 5 / .95)
        levels = 10 + np.cumsum(np.where(row > 0, row * .95, row / .95))
        assert (levels.min(), levels.max(), levels[-1]) == pytest.approx((0, 20, 10))


def test_charging_can_determine_the_winning_start_and_realized_peak():
    x, median = inputs("2025-01-01", "2025-01-02")
    # Charging at 22 makes it the largest forecast hour, so all starts tie.
    median.iloc[22] = 147.
    assert STARTS[choose(median.to_numpy(), schedules(np.arange(24)))] == 5
    median.iloc[22] = 100.
    x.iloc[22, x.columns.get_loc("load")] = 140.
    day = score_days(x, median, "2025-01-01", "2025-01-02").iloc[0]
    assert day.gain == pytest.approx(150 - (140 + 5 / .95))
    x.iloc[22, x.columns.get_loc("load")] = 160.
    tied = score_days(x, median, "2025-01-01", "2025-01-02").iloc[0]
    assert tied.iso_start != tied.model_start and tied.gain == 0


def test_weekly_resampling_keeps_saturday_sunday_paired():
    gains = pd.Series([9., -3., -1.], index=pd.date_range("2025-01-04", periods=3))
    assert interval(gains) == pytest.approx([-1., 3.])
