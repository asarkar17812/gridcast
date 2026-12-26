import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import load_inputs, load_models, load_next, load_score
from gridcast.timeutil import EASTERN
from test_load import _world

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import holiday_check  # noqa: E402


def _calendar_rows(first, last):
    """One row per hour with the frozen calendar's columns."""
    days = pd.date_range(first, last)
    c = load_inputs._calendar(days)
    hours = pd.date_range(days[0].tz_localize(EASTERN), (days[-1] + pd.Timedelta(days=1)).tz_localize(EASTERN), freq="h", inclusive="left").tz_convert("UTC")
    x = pd.DataFrame({"local_day": pd.to_datetime(hours.tz_convert(EASTERN).strftime("%Y-%m-%d"))}, index=hours)
    return x.join(c, on="local_day").assign(iso=5000.0)


def test_weekend_holidays_are_found_on_their_own_date():
    days = pd.date_range("2016-01-01", "2028-12-31")
    found = {f"{d:%Y-%m-%d}" for d in days[load_next.weekend_holiday(days)]}
    assert {"2026-07-04", "2027-07-04", "2027-06-19", "2027-12-25", "2028-01-01", "2023-11-11"} <= found
    assert not {"2016-06-19", "2026-07-03", "2027-07-05", "2025-07-04"} & found  # not yet federal; observed; a Friday
    assert len(found) == 19


@pytest.mark.parametrize("day", ["2026-07-04", "2027-07-04", "2027-12-25"])  # Saturday, Sunday, and a Saturday inside the Christmas week
def test_a_mark_changes_only_the_date_itself(day):
    x = _calendar_rows(pd.Timestamp(day) - pd.Timedelta(days=6), pd.Timestamp(day) + pd.Timedelta(days=6))
    kept = x.copy()
    y = load_next.mark(x, 0.4)
    own = x["local_day"] == day
    assert (x.loc[own, "holiday"] == 0).all()  # the fault
    assert (y.loc[own, "holiday"] == 0.4).all() and (y.loc[own, "after_holiday"] == 0).all()
    pd.testing.assert_frame_equal(y[~own], x[~own])
    pd.testing.assert_frame_equal(y.drop(columns=["holiday", "after_holiday"]), x.drop(columns=["holiday", "after_holiday"]))
    pd.testing.assert_frame_equal(x, kept)


def test_a_year_without_weekend_holidays_and_strength_zero_leave_everything_as_it_is():
    x = _calendar_rows("2025-01-01", "2025-12-31")
    pd.testing.assert_frame_equal(load_next.mark(x, 1.0), x)
    x = _calendar_rows("2026-06-20", "2026-07-20")
    pd.testing.assert_frame_equal(load_next.mark(x, 0.0), x)


def test_training_and_forecast_rows_are_both_marked():
    x, seen = _calendar_rows("2026-07-01", "2026-07-07"), []
    spy = lambda xt, yt, now: seen.append((xt, now)) or np.zeros((len(now), 7))  # noqa: E731
    load_next.with_marks(spy, 1.0)(x, pd.Series(1.0, x.index), x)
    for f in seen[0]:
        assert sorted(f.loc[f["holiday"] > 0, "local_day"].dt.day.unique()) == [3, 4]


@pytest.fixture(scope="module")
def fitted():
    """Made-up inputs from June 2025 on, forecasting the days around Saturday 4 July 2026."""
    p, tables = _world("2025-06-01", 410)
    x = load_inputs.build(p, tables)
    day = x["local_day"]
    train, now = day < "2026-06-29", (day >= "2026-07-02") & (day < "2026-07-07")
    return x[train].drop(columns="load"), x.loc[train, "load"], x[now].drop(columns="load")


def test_strength_zero_gives_the_frozen_forecast_exactly(fitted):
    assert np.array_equal(load_next.final(*fitted, strength=0.0), load_models.final(*fitted))


def test_a_full_mark_changes_the_forecast_of_that_day_only(fitted):
    xt, yt, x = fitted  # the training days hold no weekend holiday, so the fits are the same
    change = np.abs(load_next.final(xt, yt, x, strength=1.0) - load_models.final(xt, yt, x)).max(axis=1)
    own = (x["local_day"] == "2026-07-04").to_numpy()
    assert change[own].max() > 0 and change[~own].max() == 0


def _made_up_days(weekend_fall, seed=0):
    """2005 to 2019 with a known response: a marked day costs 10% of load, a weekend holiday ``weekend_fall``."""
    days, rng = pd.date_range("2005-02-01", "2019-12-31"), np.random.default_rng(seed)
    season = -np.cos(2 * np.pi * (days.dayofyear - 20) / 365.25)
    d = pd.DataFrame({"temp": 13 + 12 * season + rng.normal(0, 4, len(days))}, index=days)
    d["dew"] = d["temp"] - 8 + rng.normal(0, 2, len(days))
    c = load_inputs._calendar(days)
    y = 8.7 + 0.015 * np.maximum(d["temp"] - 16, 0) - 0.12 * (c["weekday"] >= 5) - 0.10 * c["holiday"]
    return d, y - weekend_fall * load_next.weekend_holiday(days) + rng.normal(0, 0.02, len(days))


@pytest.mark.parametrize("truth", [0.0, 0.05])
def test_a_known_fall_is_recovered_from_made_up_data(truth):
    found = holiday_check.fall(*_made_up_days(truth), draws=300)
    value, low, high = found["fall on weekend holidays, %"]
    assert low < 100 * truth < high and abs(value - 100 * truth) < 1.5 and (low > 0) == (truth > 0)
    assert found["fall on marked days, %"][0] == pytest.approx(10, abs=0.5) and found["ratio"][0] == pytest.approx(10 * truth, abs=0.15)
    assert holiday_check.choose(found) == pytest.approx(10 * truth, abs=0.11)


def test_scores_by_kind_of_day_cover_every_day_once():
    x = _calendar_rows("2025-12-01", "2026-12-31")
    kinds = holiday_check.kinds(x)
    first = kinds.groupby(x["local_day"]).first()
    assert first["2026-07-04"] == "weekend holiday" and first["2026-07-03"] == "holiday as observed"
    assert first["2026-07-05"] == "ordinary weekend" and first["2026-07-06"] == "ordinary weekday"
    assert first["2026-11-12"] == "day after" and first["2026-12-28"] == "24 December to 2 January"
    assert kinds.notna().all()
