import re

import numpy as np
import pandas as pd
import pytest

from gridcast import load_inputs, load_models, load_score
from gridcast.panel import decision_time
from gridcast.timeutil import EASTERN

DAY = pd.Timedelta(days=1)


def _world(start="2024-02-20", days=60, seed=0):
    """A small, complete set of tables with realistic posting times. Spans the spring clock change."""
    rng = np.random.default_rng(seed)
    first = pd.Timestamp(start)
    hours = pd.date_range(first.tz_localize(EASTERN), (first + days * DAY).tz_localize(EASTERN), freq="h", inclusive="left").tz_convert("UTC")
    local = hours.tz_convert(EASTERN)
    p = pd.DataFrame({"load": 5000 + 800 * np.sin(local.hour / 24 * 2 * np.pi) + rng.normal(0, 60, len(hours))}, index=hours)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    p["decision_time"] = decision_time(p["local_day"]).to_numpy()
    p["decision_time"] = p["decision_time"].dt.tz_localize("UTC")
    wall = pd.Series(local.tz_localize(None))
    iso = [
        pd.DataFrame({"zone": z, "file_date": p["local_day"].to_numpy() - age * DAY, "local_time": wall, "valid_time": hours, "value": p["load"].to_numpy() * k + rng.normal(0, 40, len(hours)) + 10 * age})
        for z, k in (("N.Y.C.", 1), ("NYISO", 3)) for age in (0, 1, 2)
    ]
    iso = pd.concat(iso, ignore_index=True)
    iso["file_mtime"] = iso["file_date"] - DAY + pd.Timedelta("07:30:00")
    dates = pd.date_range(first - DAY, periods=days + 1)
    wx = [
        {"site": s, "date": d + off * DAY, "kind": "actual" if off < 0 else "forecast", "file_date": d, "posted": d + pd.Timedelta("08:57:00"), **dict(zip(load_inputs.WX, rng.normal([12, 4, 8, 2], 3)))}
        for d in dates for off in (-3, -2, -1, 0, 1) for s in load_inputs.SITES
    ]
    sun = pd.DataFrame({"valid_time": hours, "solar": rng.uniform(0, 100, len(hours)), "file_date": p["local_day"].to_numpy()})
    sun["posted"] = sun["file_date"] - DAY + pd.Timedelta("08:51:00")
    blend = [
        pd.DataFrame({"site": s, "local_day": p["local_day"].to_numpy(), "valid_time": hours, "temperature_2m": rng.normal(8, 3, len(hours)), "dew_point_2m": rng.normal(2, 1, len(hours)), "cloud_cover": 50.0, "wind_speed_10m": 3.0})
        for s in load_inputs.SITES
    ]
    blend = pd.concat(blend, ignore_index=True)
    blend["available_at"] = (blend["local_day"] - DAY + pd.Timedelta("03:00:00")).dt.tz_localize("UTC")
    return p, {"iso_files": iso, "iso_weather": pd.DataFrame(wx), "solar": sun, "blend": blend}


def test_no_input_for_a_day_changes_when_everything_after_its_decision_is_corrupted():
    p, tables = _world()
    clean = load_inputs.build(p, tables).drop(columns="load")
    for day in ("2024-03-10", "2024-03-11", "2024-04-05"):  # clock change, the day after, plain
        day = pd.Timestamp(day)
        dirty = load_inputs.build(*load_inputs.cut_after(p, tables, load_inputs.weather.decision_time(day))).drop(columns="load")
        known = clean["local_day"] <= day
        pd.testing.assert_frame_equal(clean[known], dirty[known])
        assert not clean[~known].equals(dirty[~known])


def test_late_files_are_not_used():
    p, tables = _world()
    day = pd.Timestamp("2024-04-05")
    normal = load_inputs.build(p, tables)
    f, w, s = tables["iso_files"], tables["iso_weather"], tables["solar"]
    f.loc[f["file_date"] == day, "file_mtime"] = day + pd.Timedelta("05:00:00")
    w.loc[w["file_date"] == day - DAY, "posted"] = day - DAY + pd.Timedelta("10:01:00")
    s.loc[s["file_date"] == day, "posted"] = day - DAY + pd.Timedelta("12:00:00")
    late = load_inputs.build(p, tables)
    rows = late["local_day"] == day
    assert np.array_equal(late.loc[rows, "iso"], normal.loc[rows, "iso_older"])  # yesterday's edition instead
    assert late.loc[rows, ["nyiso_tmax", "gap_tmax", "solar"]].isna().all().all()
    assert late.loc[~rows, "solar"].equals(normal.loc[~rows, "solar"])


def test_weather_file_dated_the_day_before_describes_the_right_days():
    p, tables = _world()
    w, day = tables["iso_weather"], pd.Timestamp("2024-04-05")
    row = load_inputs.build(p, tables).query("local_day == @day").iloc[0]
    edition = w[w["file_date"] == day - DAY]
    pick = lambda date, kind: edition[(edition["date"] == date) & (edition["kind"] == kind)]["tmax"].mean()  # noqa: E731
    assert row["nyiso_tmax"] == pytest.approx(pick(day, "forecast"))
    assert row["nyiso_eve_tmax"] == pytest.approx(pick(day - DAY, "forecast"))
    assert row["actual2_tmax"] == pytest.approx(pick(day - 2 * DAY, "actual"))


def test_wet_bulb_matches_published_example():
    # Stull (2011): 20 C at 50% relative humidity gives 13.7 C; the dew point there is 9.3 C
    assert load_inputs.wet_bulb(pd.Series([20.0]), pd.Series([9.26]))[0] == pytest.approx(13.7, abs=0.05)


def _inputs(days=420):
    hours = pd.date_range("2023-11-01 04:00", periods=24 * days, freq="h", tz="UTC")
    local, rng = hours.tz_convert(EASTERN), np.random.default_rng(1)
    x = pd.DataFrame({"iso": 5000.0, "iso_day_max": 6000.0, "miss_hour_28d": 50.0, "local_hour": local.hour}, index=hours)
    x["local_day"] = pd.to_datetime(local.strftime("%Y-%m-%d"))
    x["load"] = 5050 + rng.normal(0, 100, len(x))
    return x


def test_model_never_receives_the_load_or_later_training_days():
    x, seen = _inputs(), []

    def spy(xt, yt, now):
        assert "load" not in xt and "load" not in now
        seen.append((xt["local_day"].max(), now["local_day"].min(), now["local_day"].max()))
        return np.sort(np.random.default_rng(0).normal(5000, 100, (len(now), 7)), axis=1)

    load_score.rolling_forecast(spy, x, 2024)
    assert all(first - last == pd.Timedelta(days=3) for last, first, _ in seen)
    assert len(seen) == 12 and all(a.month == b.month for _, a, b in seen)


def test_benchmark_is_calibrated_on_steady_data_and_does_not_correct_bias_twice():
    x = _inputs()
    f = load_score.rolling_forecast(load_score.debiased_iso, x, 2024)
    s = load_score.summary(x.loc[f.index, "load"], f)
    assert np.allclose(f[0.5], 5050) and abs(s["cover_90"] - 0.9) < 0.02 and abs(s["cover_50"] - 0.5) < 0.03


def test_crossing_or_missing_quantiles_are_rejected():
    x = _inputs()
    with pytest.raises(ValueError, match="cross"):
        load_score.rolling_forecast(lambda a, b, c: np.tile(np.arange(7)[::-1], (len(c), 1)), x, 2024)
    with pytest.raises(ValueError, match="finite"):
        load_score.rolling_forecast(lambda a, b, c: np.full((len(c), 7), np.nan), x, 2024)


def test_pinball_and_gain_by_hand():
    q = np.array([[0, 0, 0, 0, 0, 0, 0.0]])
    assert load_score.pinball(np.array([10.0]), q)[0] == pytest.approx(10 * load_score.LEVELS.mean())
    assert load_score.pinball(np.array([-10.0]), q)[0] == pytest.approx(10 * (1 - load_score.LEVELS).mean())
    i = pd.date_range("2024-01-01", periods=24 * 70, freq="h", tz="UTC")
    assert load_score.gain(np.full(len(i), 8.0), np.full(len(i), 10.0), i) == pytest.approx([0.2, 0.2, 0.2])


def test_the_frozen_night_is_neither_trained_on_nor_scored():
    hours = pd.date_range("2025-05-06 00:00", periods=24, freq="h", tz="UTC")
    x = pd.DataFrame({"load": 5000.0}, index=hours)
    dropped = hours[~load_score.usable(x)].tz_convert(EASTERN)
    assert (dropped[0].strftime("%d %H"), dropped[-1].strftime("%d %H"), len(dropped)) == ("05 23", "06 09", 11)


def test_benchmark_ranges_widen_with_the_square_of_the_forecast_peak():
    x = _inputs()
    late = x["local_day"] >= "2024-12-01"
    x.loc[late, "iso_day_max"] = 12000.0
    f = load_score.rolling_forecast(load_score.debiased_iso, x, 2024)
    width = (f[0.95] - f[0.05]).groupby(x.loc[f.index, "local_hour"].to_numpy())
    plain = load_score.rolling_forecast(load_score.debiased_iso, _inputs(), 2024)
    base = plain[0.95] - plain[0.05]
    assert np.allclose((f[0.95] - f[0.05])[late[f.index]], 4 * base[late[f.index]]) and width.ngroups == 24


def test_a_model_that_peeks_at_other_rows_is_caught():
    x = _inputs()
    honest = lambda a, b, c: np.repeat(c["iso"].to_numpy()[:, None], 7, axis=1)  # noqa: E731
    peeking = lambda a, b, c: np.repeat((c["iso"] + np.arange(len(c)).mean()).to_numpy()[:, None], 7, axis=1)  # noqa: E731
    assert load_score.alone(honest, x, "2024-06") == 0 and load_score.alone(peeking, x, "2024-06") > 1


def test_listing_times_with_the_historical_offset_are_new_york_clock_time(monkeypatch, tmp_path):
    from gridcast.ingestion import bronze, nyiso

    rows = [
        {"fileDate": "2024-07-02", "lastModified": "2024-07-02T08:01:04-04:56", "s3LastModified": "2025-12-16T22:29:50+00:00"},
        {"fileDate": "2026-07-02", "lastModified": "2026-07-02T08:01:04-04:00[America/New_York]", "s3LastModified": "2026-07-02T12:01:05+00:00"},
        {"fileDate": "2026-01-02", "lastModified": None, "s3LastModified": "2026-01-02T13:01:05+00:00"},
    ]
    (tmp_path / "l.json").write_text(__import__("json").dumps(rows))
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(bronze, "latest", lambda *a: {"path": "l.json"})
    assert nyiso.portal_posted("iso_weather", "2024-01-01", "2026-12-31").dt.strftime("%H:%M").tolist() == ["08:01"] * 3


# ---- the models ----

@pytest.fixture(scope="module")
def fitted():
    p, tables = _world("2023-02-01", 430)
    x = load_inputs.build(p, tables)
    day = x["local_day"]
    train, now = day < "2024-03-05", (day >= "2024-03-08") & (day < "2024-03-20")  # includes the clock change
    return x[train].drop(columns="load"), x.loc[train, "load"], x[now].drop(columns="load")


@pytest.mark.parametrize("name", load_models.PARTS)
def test_each_day_is_forecast_on_its_own(fitted, name):
    xt, yt, x = fitted
    whole = load_models.PARTS[name](xt, yt, x)
    one = (x["local_day"] == "2024-03-10").to_numpy()
    assert whole.shape == (len(x), 7) and np.isfinite(whole).all() and (np.diff(whole, axis=1) >= 0).all()
    assert np.allclose(load_models.PARTS[name](xt, yt, x[one]), whole[one], atol=1e-6)


def test_final_model_survives_missing_inputs(fitted):
    """Weather, solar or this morning's load can be late: the forecast must stay usable."""
    xt, yt, x = fitted
    normal = load_models.final(xt, yt, x)
    for lost in (r"^(nyiso|gap|actual2)_", r"^(blend|temp|dew|wet|cloud|wind|site)", r"^(solar|miss_morning|load_latest)"):
        y = x.copy()
        y[[c for c in y if re.match(lost, c)]] = np.nan
        q = load_models.final(xt, yt, y)
        assert np.isfinite(q).all() and (np.diff(q, axis=1) >= 0).all()
        assert np.abs(q[:, 3] - normal[:, 3]).max() < 0.1 * x["iso"].mean()


def test_weeks_run_monday_to_sunday_whatever_hour_a_slice_starts_with():
    i = pd.date_range("2024-01-01 05:00", periods=24 * 70, freq="h", tz="UTC")  # Monday 00:00 in New York
    rng = np.random.default_rng(3)
    old, new = rng.uniform(5, 15, len(i)), rng.uniform(4, 14, len(i))
    cut = 24 * 3  # start on Thursday: only the first week may shrink
    a = load_score.gain(np.r_[np.zeros(cut), new[cut:]], np.r_[np.zeros(cut), old[cut:]], i)
    assert load_score.gain(new[cut:], old[cut:], i[cut:]) == pytest.approx(a)
