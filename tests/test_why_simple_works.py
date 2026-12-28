"""Why a simple correction works: the arithmetic, the bound on what past misses can foresee, and the clock, each on made-up series with a known answer."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import why_simple_works as why  # noqa: E402

HOURS = pd.date_range("2024-01-01", periods=24 * 400, freq="h", tz="UTC")


def table(miss, load=5000.0):
    return pd.DataFrame({"day": HOURS.tz_localize(None).normalize(), "hour": HOURS.hour, "miss": miss, "load": load}, index=HOURS)


@pytest.mark.parametrize("c", [-20.0, 10.0, 30.0, 60.0, 90.0])
def test_the_formula_gives_what_a_correction_saves(c):
    miss = np.random.default_rng(1).normal(30, 150, 400_000)
    assert why.from_median_and_density(miss, c, half=40) == pytest.approx(why.saved(miss, c), abs=0.35)


def test_a_correction_more_than_twice_the_steady_error_does_harm():
    miss = np.random.default_rng(2).normal(30, 150, 400_000)
    assert why.saved(miss, 30) > why.saved(miss, 50) > 0 > why.saved(miss, 75)


@pytest.mark.parametrize("rho", [0.0, 0.5, 0.8])
def test_the_share_that_can_be_foreseen_is_that_of_a_known_process(rho):
    shock, v = np.random.default_rng(3).normal(0, 100, 20_000), np.zeros(20_000)
    for t in range(1, len(v)):
        v[t] = rho * v[t - 1] + shock[t]
    out = why.predictable(pd.Series(v, pd.date_range("1950-01-01", periods=len(v))))
    assert out["one day ahead"][0] == pytest.approx(rho**2, abs=0.03)
    assert out["two days ahead"][0] == pytest.approx(rho**4, abs=0.03)
    for k, true in (("one day ahead", rho**2), ("two days ahead", rho**4)):
        value, low, high = out[k]
        assert low < value < high and high - low < 0.1 and low - 0.02 < true < high + 0.02


def test_a_planted_late_clock_is_found():
    angle = 2 * np.pi * np.arange(len(HOURS)) / 24
    load = pd.Series(5000 - 800 * np.cos(angle) - 300 * np.cos(2 * angle - 1), HOURS)
    ahead = lambda minutes: 5000 - 800 * np.cos(angle - 2 * np.pi * minutes / 1440) - 300 * np.cos(2 * (angle - 2 * np.pi * minutes / 1440) - 1)  # noqa: E731
    for minutes in (0, 12, -7):
        out = why.clock(load - ahead(minutes) * 0.99, load, pd.Series(HOURS.hour, HOURS))
        assert out["minutes"] == pytest.approx(minutes, abs=0.6)
        assert out["level, % of load"] == pytest.approx(1.0, abs=0.01)


def test_a_steady_error_keeps_its_worth_in_other_weeks_and_luck_does_not():
    rng = np.random.default_rng(4)
    steady = table(60 + rng.normal(0, 100, len(HOURS)))
    out = why.hindsight(steady.assign(month=steady["day"].dt.month, year=steady["day"].dt.year))
    assert out["24 numbers"]["learnt from the other weeks"] == pytest.approx(why.saved(steady["miss"].to_numpy(), 60), abs=0.5)
    noise = table(rng.normal(0, 100, len(HOURS)))
    out = why.hindsight(noise.assign(month=noise["day"].dt.month, year=noise["day"].dt.year))["24 for each month and year"]
    assert out["in hindsight"] > 1 and out["learnt from the other weeks"] < 0


def test_finer_numbers_are_worth_what_they_are_when_known_beforehand():
    rng, z = np.random.default_rng(6), table(np.nan)
    z = z.assign(month=z["day"].dt.month, year=z["day"].dt.year)
    level = z.groupby(["hour", "month", "year"]).ngroup().map(dict(enumerate(rng.normal(0, 50, 24 * 14))))
    z["miss"] = level + rng.normal(0, 150, len(z))
    known = why.saved(z["miss"].to_numpy(), level.to_numpy())
    out = why.hindsight(z)["24 for each month and year"]
    assert out["learnt from the other weeks"] < known < out["in hindsight"]
    assert out["if known beforehand"] == pytest.approx(known, abs=0.7)


def test_the_faded_misses_know_nothing_after_the_morning_of_the_day_before():
    x = table(np.random.default_rng(5).normal(0, 100, len(HOURS)))
    day = pd.Timestamp("2024-09-15")
    changed = x.assign(miss=x["miss"].where(x["day"] < day - pd.Timedelta(days=1), 1e6))
    a, b = (why.faded(z)[x["day"] == day] for z in (x, changed))
    assert a.notna().all()
    pd.testing.assert_series_equal(a, b)


def test_the_closed_years_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(why, "HOME", tmp_path)
    pd.DataFrame({"load|N.Y.C.": 1.0, "forecast|N.Y.C.": 1.0, "local_day": pd.Timestamp("2021-07-01"), "local_hour": 0}, HOURS[:3]).to_parquet(tmp_path / "history.parquet")
    with pytest.raises(SystemExit):
        why.city()
    assert not {m[:4] for m in why.months()} & {"2021", "2022"}


def test_the_saved_figures_hold_no_closed_year():
    d = json.loads(why.AUDIT.read_text(encoding="utf-8"))
    assert not {"2021", "2022"} & set(d["by year"])
    assert not [m for m in d["clock and level"]["median zone by month, minutes"] if m[:4] in ("2021", "2022")]
