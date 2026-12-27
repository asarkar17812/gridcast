"""The four ideas may use only what was known at 10:00 the day before, and must find an effect that is there."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import four_ideas as f  # noqa: E402
from test_load_experiments import archive  # noqa: E402

DAY = pd.Timestamp("2025-01-15")


@pytest.fixture(scope="module")
def world():
    x, base = archive()
    base = base.set_axis(f.ls.LEVELS, axis=1)
    rng = np.random.default_rng(0)
    day = x.groupby("local_day").ngroup().to_numpy()
    cold = 2 + 6 * rng.random(day.max() + 1)[day]
    x = x.assign(blend_tmean=cold, blend_tmean_1=cold, blend_tmean_2=cold, temp=cold, wet=cold - 2, cloud=50.0, wind=8 * rng.random(day.max() + 1)[day], site_spread=1.0)
    apart = rng.normal(size=day.max() + 1)[day]
    table = pd.DataFrame({"source": "ecmwf_ifs", "valid_time": x.index, "local_day": x["local_day"].to_numpy(), "available_at": pd.NaT, "temperature_2m": cold + apart, "dew_point_2m": cold - 5, "cloud_cover": 50.0})
    table["available_at"] = pd.to_datetime(table["available_at"], utc=True)
    hours = pd.DataFrame({"p06": 100 * rng.random(len(x)), "s06": 0.0, "sol": 10 * rng.random(len(x))}, index=x.index)
    x["load"] = base[0.5] - 60 * apart + 15 * (x["wind"] - 4) + rng.normal(0, 20, len(x))  # colder than the blend thinks, or windy, means more load
    return x, base, table, hours


def ideas(x, base, table, hours):
    parts = {"one": base, "two": base + 40}
    return {"1": f.moved(base, x, f.second_weather(x, table)), "2": f.moved(base, x, f.rain_snow_sun(x, hours)), "3": f.recent_weights(parts, x)[0], "4": f.smooth(base, x, 1)[0]}


def test_nothing_later_than_the_decision_changes_a_forecast(world, monkeypatch):
    monkeypatch.setattr(f, "FEATURES", 50)
    x, base, table, hours = world
    before = ideas(x, base, table, hours)
    assert not before["4"].equals(base)  # a learner that does nothing would pass the rest without a test
    dirty = x.copy()
    dirty.loc[x.index >= pd.Timestamp("2025-01-14 09:00", tz="America/New_York"), "load"] = 1e5
    later = x["local_day"] > DAY
    dirty.loc[later, ["temp", "wet", "cloud", "blend_tmean"]] = 40.0
    after = ideas(dirty, base, table.assign(temperature_2m=table["temperature_2m"].mask(later.to_numpy(), 99.0)), hours.mask(later, 77.0))
    rows = x.index[x["local_day"] == DAY]
    for name in before:
        pd.testing.assert_frame_equal(before[name].loc[rows], after[name].loc[rows])
        assert not before[name].loc[x.index[later]].equals(after[name].loc[x.index[later]])


def test_an_effect_that_is_there_is_found(world, monkeypatch):
    monkeypatch.setattr(f, "PENALTY", 1.0)  # two months of data do not outweigh the real one
    x, base, table, _ = world
    made = f.moved(base, x, f.second_weather(x, table))
    january = x.index[x["local_day"].dt.year == 2025]
    error = lambda q: (q.loc[january, 0.5] - x.loc[january, "load"]).abs().mean()  # noqa: E731
    assert error(made) < 0.8 * error(base) and (made - base).loc[x["local_day"].dt.year == 2024].abs().to_numpy().max() == 0


def test_a_run_that_came_too_late_is_not_used(world):
    x, _, table, _ = world
    late = table.assign(available_at=pd.DatetimeIndex(f.weather.decision_time(pd.DatetimeIndex(table["local_day"]))) + pd.Timedelta(minutes=1))
    assert f.second_weather(x, late).isna().all().all()


def test_the_better_forecast_gets_the_larger_weight(world):
    x, base, _, _ = world
    y = pd.DataFrame(np.tile(x["load"].to_numpy()[:, None], 7) + np.arange(-3, 4) * 20.0, index=x.index, columns=f.ls.LEVELS)
    out, weights = f.recent_weights({"good": y, "bad": y + 300}, x)
    assert np.allclose(weights.iloc[0], 0.5) and weights["good"].iloc[-1] > 0.99 and np.allclose(weights.sum(axis=1), 1)
    assert np.allclose(out.iloc[-24:], y.iloc[-24:], atol=3)


def test_rain_in_a_bulletin_covers_the_six_hours_before_its_time(tmp_path, monkeypatch):
    run = pd.Timestamp("2025-01-14 01:00")
    times = pd.date_range("2025-01-15 03:00", "2025-01-16 12:00", freq="3h")
    six = times.hour.isin([0, 6, 12, 18])
    (tmp_path / "2025").mkdir()
    pd.DataFrame({"runtime": run, "ftime": times, "p06": np.where(six, times.hour + 1.0, np.nan), "s06": np.where(six, 0.0, np.nan), "sol": times.hour.astype(float)}).to_csv(tmp_path / "2025" / "a.csv", index=False)
    monkeypatch.setattr(f.pd, "read_parquet", lambda *a, **k: pd.DataFrame({"local_day": [DAY], "run_time": [run.tz_localize("UTC")]}))
    h = f.bulletin_hours(tmp_path, pd.DatetimeIndex([DAY]))
    of = lambda text: h.loc[pd.Timestamp(text, tz="UTC"), "p06"]  # noqa: E731
    assert len(h) == 24 and of("2025-01-15 05:00") == 7 and of("2025-01-15 06:00") == 13 and of("2025-01-15 11:00") == 13 and of("2025-01-15 23:00") == 1
    assert h.loc[pd.Timestamp("2025-01-15 13:00", tz="UTC"), "sol"] == 13
