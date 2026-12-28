"""The days around a holiday: windows on the right days, columns that say what they claim, and an effect found only where there is one."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import holiday_windows as hw
from gridcast import load_inputs, load_models

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import holiday_windows as study  # noqa: E402


def span(name: str, year: int) -> tuple[str, str, int]:
    days = pd.date_range(f"{year}-01-10", f"{year + 1}-01-09")
    w = hw.windows(days)
    w = w[w == name]
    return f"{w.index[0]:%m-%d}", f"{w.index[-1]:%m-%d}", len(w)


@pytest.mark.parametrize("name, year, first, last, days", [
    ("Memorial Day", 2025, "05-22", "05-26", 5), ("Independence Day", 2025, "06-28", "07-06", 9), ("Independence Day", 2026, "06-27", "07-05", 9),  # as AAA gives them
    ("Thanksgiving", 2025, "11-25", "12-01", 7), ("year end", 2025, "12-20", "01-01", 13), ("Labor Day", 2025, "08-28", "09-01", 5),
    ("Independence Day", 2010, "07-03", "07-11", 9),  # a Sunday, kept on Monday
])
def test_the_windows_are_the_travel_periods(name, year, first, last, days):
    assert span(name, year) == (first, last, days)


def test_the_marked_days_are_those_of_the_frozen_calendar():
    days = pd.date_range("2003-01-01", "2027-12-30")
    frozen = load_inputs._calendar(days)
    assert (hw.marked(days) == frozen[["holiday", "after_holiday", "bridge"]].max(axis=1).to_numpy().astype(bool)).all()


def frame() -> tuple[pd.DataFrame, pd.DataFrame]:
    days = pd.date_range("2026-06-20", "2026-07-10")
    storms = pd.DataFrame({"rain": 0.0, "snow": 0.0}, index=days)
    storms.loc[["2026-06-24", "2026-07-01"], "rain"] = 1.5
    return pd.DataFrame({"local_day": days, "blend_tmean": 25.0}, index=days), storms


def test_each_way_adds_its_own_columns():
    x, storms = frame()
    one, each, wet, full = (pd.DataFrame(hw.columns(x, way, storms), index=x.index) for way in hw.WAYS[:4])
    assert list(one.index[one["window, weekend"] == 1].strftime("%m-%d")) == ["06-27", "06-28", "07-05"]  # 3 July, the holiday kept, and the day after it have frozen marks
    assert list(each.columns) == [f"window {w}" for w in hw.WINDOWS] and each["window Independence Day"].sum() == 7
    assert list(wet.columns) == ["rain", "snow"] and wet["rain"].sum() == 3.0
    assert full["rain in a window"]["2026-07-01"] == 1.5 and full["rain in a window"]["2026-06-24"] == 0
    assert full["heat in a window"]["2026-07-03"] == 7.0 and full["heat in a window"]["2026-06-24"] == 0  # the holiday itself counts here
    storms.loc["2026-06-27", "rain"] = 0.5  # a Saturday
    x = x.assign(weekday=x.index.dayofweek, holiday=(x.index == "2026-07-03").astype(float))
    off = pd.DataFrame(hw.columns(x, "storms and days off", storms), index=x.index)
    assert off["rain on a day off"].sum() == 0.5 and off["rain"].sum() == 3.5  # rain on two Wednesdays counts once, on the Saturday twice


def test_a_day_without_a_bulletin_counts_as_dry():
    x, storms = frame()
    z = hw.columns(x, "storms", storms.drop(pd.Timestamp("2026-07-01")))
    assert np.isfinite(z["rain"]).all() and z["rain"].sum() == 1.5


def test_an_effect_is_found_only_where_there_is_one(monkeypatch):
    days = pd.date_range("2005-02-01", "2016-12-31")
    rng = np.random.default_rng(0)
    warm = 12 - 12 * np.cos(2 * np.pi * days.dayofyear / 365.25) + rng.normal(0, 3, len(days))
    rain = pd.Series(rng.random(len(days)) < 0.1, days)
    none = pd.Series(False, days)
    park = pd.DataFrame({"rain": rain * 1.2, "snow": 0.0, "high": 60.0, "an inch of rain": rain, "an inch of snow": none, "two inches of rain": none, "six inches of snow": none,
                         "90 degrees": none, "95 degrees": none})
    monkeypatch.setattr(study, "park", lambda: park)
    r = pd.DataFrame({"temp": warm, "dew": warm - 6, "temp before": warm}, index=days)
    e = study.described(days, r["temp"])
    true = -3 * e["Thanksgiving, Monday to Friday"] + 2 * e["an inch of rain, more in a window"]
    for h in range(24):
        r[f"load {h}"] = np.exp(8.5 + true / 100 + rng.normal(0, 0.01, len(days)))
    t = study.table(r)
    assert t["Thanksgiving, Monday to Friday"]["whole day, %"][0] == pytest.approx(-3, abs=0.2)
    assert t["an inch of rain, more in a window"]["whole day, %"][0] == pytest.approx(2, abs=0.3)
    assert abs(t["an inch of rain"]["whole day, %"][0]) < 0.2 and abs(t["Independence Day, weekend"]["whole day, %"][0]) < 0.3
    assert "an inch of snow" not in t


def test_the_judged_years_are_apart_and_a_second_judgement_is_refused(monkeypatch):
    year = lambda spans: {y for a, b in spans for y in range(int(a[:4]), int(b[:4]) + 1)}  # noqa: E731
    judged, others = year(study.HELD_BACK), year(study.DEVELOPED) | year(study.SEEN)
    assert not judged & others and not (judged | others) & {2020, 2021, 2022}
    monkeypatch.setattr(study, "kept", lambda: {study.JUDGED: {}})
    with pytest.raises(SystemExit, match="judged already"):
        study.judge()


def test_no_part_of_the_frozen_model_is_replaced():
    assert set(study.eh.PARTS) == set(load_models.PARTS)
