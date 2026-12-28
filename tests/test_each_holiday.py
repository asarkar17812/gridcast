"""Holidays and days off school one by one: every day gets its right name, and the frozen model is only borrowed."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import holiday_kinds as hk
from gridcast import load_models, school_calendar
from gridcast.load_models import linear
from gridcast.load_models import weather as weather_part

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def of(day: str) -> str:
    return hk.kinds(pd.DatetimeIndex([day])).iloc[0]


@pytest.mark.parametrize("day, kind", [
    ("2026-12-25", "Christmas Day"), ("2011-12-26", "Christmas Day"), ("2011-12-25", "weekend, 24 December to 2 January"), ("2026-12-24", "Christmas Eve"),
    ("2026-12-28", "26 to 30 December"), ("2027-01-01", "New Year's Day"), ("2026-11-27", "day after Thanksgiving"), ("2026-06-19", "Juneteenth"), ("2019-06-19", ""),
    ("2026-11-11", "Veterans Day"), ("2026-10-13", "day after a holiday"), ("2018-02-20", "midwinter recess"), ("2018-03-30", "Good Friday"), ("2019-09-30", "Jewish high holy days"),
    ("2025-10-20", "other religious or cultural day"), ("2026-07-15", ""),
])
def test_each_day_has_its_own_name(day, kind):
    assert of(day) == kind


def test_every_year_has_every_federal_holiday_once():
    named = hk.kinds(pd.date_range("2008-01-02", "2027-12-30"))
    for k in hk.BIG[1:] + tuple(o for o in hk.OFFICE if o != "Juneteenth"):
        assert (named[named == k].groupby(lambda d: d.year).size() == 1).all(), k


def test_schools_are_closed_on_weekdays_only_and_not_in_the_years_left_out():
    off = school_calendar.days_off()
    assert (off.index.dayofweek < 5).all() and off.index.is_unique and off.index.is_monotonic_increasing
    assert not ((off.index >= "2020-09-01") & (off.index < "2022-09-01")).any()
    assert {pd.Timestamp("2013-02-18"), pd.Timestamp("2013-02-19")} <= set(off.index) and pd.Timestamp("2013-02-20") not in off.index  # shortened after Hurricane Sandy


def test_the_frozen_way_is_the_frozen_model_and_the_trees_keep_the_frozen_marks():
    assert all(hk.with_kinds(p, "frozen") is f for p, f in load_models.PARTS.items())
    assert hk.with_kinds("boosted trees", "own marks") is load_models.PARTS["boosted trees"]


def test_the_model_is_given_back_unchanged_even_after_an_error():
    before = linear.mean_inputs, weather_part.design

    def fails(*_):
        assert linear.mean_inputs is not before[0] and weather_part.design is not before[1]
        raise ValueError("on purpose")

    with pytest.raises(ValueError, match="on purpose"):
        hk.with_kinds("linear", "own marks", parts={"linear": fails})(None, None, None)
    assert (linear.mean_inputs, weather_part.design) == before


def test_a_mark_is_one_on_its_own_days_only(monkeypatch):
    days = pd.date_range("2026-12-01", "2026-12-31")
    x = pd.DataFrame({"local_day": days})
    monkeypatch.setattr(linear, "mean_inputs", lambda x, d: pd.DataFrame(index=x.index))
    got = {}
    hk.with_kinds("linear", "own marks", parts={"linear": lambda *_: got.update(z=linear.mean_inputs(x, None))})(None, None, None)
    z = got["z"].set_index(days)
    assert list(z.columns) == [f"is {k}" for k in hk.KINDS]
    assert list(z.index[z["is Christmas Day"] == 1]) == [pd.Timestamp("2026-12-25")] and (z.sum(axis=1) <= 1).all()


def test_the_effect_of_a_kind_is_found_and_ordinary_days_have_none():
    days = pd.date_range("2009-01-01", "2016-12-31")
    rng = np.random.default_rng(0)
    warm = 12 - 12 * np.cos(2 * np.pi * days.dayofyear / 365.25) + rng.normal(0, 3, len(days))
    r = pd.DataFrame({"temp": warm, "dew": warm - 6, "temp before": warm}, index=days)
    fall = -0.15 * (hk.kinds(days) == "Christmas Day") - 0.10 * (days.dayofweek == 6) + 0.004 * np.maximum(warm - 20, 0)
    b, each, sunday = hk.effects(r, pd.DataFrame({h: 8.5 + fall + rng.normal(0, 0.01, len(days)) for h in range(2)}, index=days))
    assert np.allclose(b.loc["Christmas Day"], -0.15, atol=0.015) and np.allclose(b.loc["Columbus Day"], 0, atol=0.015)
    assert np.allclose(sunday, -0.10, atol=0.005) and (each["kind"] != "").all()


def test_a_second_judgement_is_refused(monkeypatch):
    import each_holiday
    monkeypatch.setattr(each_holiday, "kept", lambda: {each_holiday.CHOSEN_JUDGED: {}})
    with pytest.raises(SystemExit, match="judged already"):
        each_holiday.judge()
