"""The two candidates with a fresher bulletin: each is the forecast it changes, but for its weights and its newer bulletin."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening, fresher, mild_day, today
from gridcast import rain_snow_sun as rss
from gridcast.ingestion import bulletin
from test_evening import DAY, FIRST, NEWER, OFFSETS, inputs_from

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
utc = lambda text: pd.Timestamp(text, tz="UTC")  # noqa: E731


@pytest.fixture
def day():
    """A cold day and the same day made warm, its forecast of 10:00, rain and sun, and a newer bulletin five degrees colder."""
    x, q = inputs_from(FIRST).drop(columns="load"), np.tile(5000.0 + OFFSETS, (24, 1))
    colder = evening.change(evening.station_weather(bulletin.parse(NEWER)), evening.station_weather(bulletin.parse(FIRST)), DAY)
    return x, x.assign(blend_tmean=25.0), q, rss.hourly(rss.read(FIRST), DAY), colder


def test_with_the_same_weights_a_candidate_is_the_forecast_it_changes(day, monkeypatch):
    x, warm, q, sky, colder = day
    monkeypatch.setattr(fresher, "EVENING", evening.WEIGHTS)
    monkeypatch.setattr(fresher, "SAME_DAY", today.WEIGHTS)
    for rows, news, so_far in ((x, colder, 0.5), (warm, colder, -2.0), (x, None, float("nan")), (warm, None, 30.0)):
        np.testing.assert_array_equal(fresher.evening_forecast(rows, q, sky, news, so_far), evening.forecast(rows, q, sky, news, so_far))
        late = rows["local_hour"].to_numpy() >= 6
        np.testing.assert_array_equal(fresher.same_day_forecast(rows[late], q[late], news, so_far, 1.5), today.forecast(rows[late], q[late], news, so_far, 1.5))


def test_its_own_weights_move_each_candidate(day):
    x, warm, q, sky, colder = day
    e, s = fresher.EVENING, fresher.SAME_DAY
    plain = mild_day.forecast(x, q) + (rss.shift(x, sky) * 75)[:, None]
    np.testing.assert_allclose(fresher.evening_forecast(x, q, sky, None, float("nan")), plain)  # no news, no change
    np.testing.assert_allclose(fresher.evening_forecast(x, q, sky, None, 1.0) - plain, 75 * e["today"])
    np.testing.assert_allclose(fresher.evening_forecast(x, q, sky, colder, float("nan")) - plain, 75 * np.clip(-3 * e["cold dry"], -1, 1))  # five degrees count as three
    assert not np.allclose(fresher.evening_forecast(x, q, sky, colder, 1.0), evening.forecast(x, q, sky, colder, 1.0))  # other weights, another forecast

    hour = x["local_hour"].to_numpy()
    late = hour >= 6
    with pytest.raises(ValueError, match="from 06:00"):
        fresher.same_day_forecast(x, q, None, 1.0, 2.0)
    made = fresher.same_day_forecast(x[late], q[late], None, 1.0, 2.0)[:, 3] - 5000
    fade = np.clip(1 - (hour[late] - 6) / 8, 0, None)
    np.testing.assert_allclose(made, 75 * (s["today"] + s["today, next hours"] * fade + 2 * s["late yesterday"]))
    np.testing.assert_allclose(fresher.same_day_forecast(x[late], q[late], colder, float("nan"), float("nan"))[:, 3] - 5000, 75 * -3 * s["cold dry"])
    np.testing.assert_allclose(fresher.same_day_forecast(x[late], q[late], None, 30.0, 30.0)[:, 3] - 5000, 75 * np.clip(3 * (s["today"] + s["late yesterday"]) + s["today, next hours"] * np.minimum(30 * fade, 3), -2, 2))


def test_the_weights_are_those_of_the_forecasts_they_change_by_name_and_sign():
    assert list(fresher.EVENING) == list(evening.WEIGHTS) and list(fresher.SAME_DAY) == list(today.WEIGHTS)
    for w in (fresher.EVENING, fresher.SAME_DAY):
        assert w["warm dry"] > 0 > w["cold dry"] and w["today"] > 0  # heat adds load in summer and takes it away in winter; a miss carries over
    assert abs(fresher.SAME_DAY["cold dry"]) > abs(today.WEIGHTS["cold dry"]) and fresher.SAME_DAY["warm dry"] > today.WEIGHTS["warm dry"]  # fresher news counts for more


def test_which_bulletin_it_is_and_when_it_counts():
    import fresher_bulletin as screen

    assert fresher.start(pd.Timestamp("2027-01-11"), 21) == utc("2027-01-12 00:00") and fresher.start(pd.Timestamp("2027-07-11"), 21) == utc("2027-07-11 23:00")
    assert fresher.start(pd.Timestamp("2027-01-12"), 6) == utc("2027-01-12 09:00") and fresher.start(pd.Timestamp("2027-07-12"), 6) == utc("2027-07-12 08:00")
    assert fresher.start(pd.Timestamp("2027-03-14"), 6) == utc("2027-03-14 08:00") and fresher.start(pd.Timestamp("2027-11-07"), 6) == utc("2027-11-07 09:00")  # the two clock changes
    started = utc("2027-01-12 09:00")
    assert fresher.counts(started, utc("2027-01-12 11:00:00")) and not fresher.counts(started, utc("2027-01-12 11:00:01"))
    assert fresher.AGE == screen.AGE and all(fresher.start(d, h) == screen.made(d, h) - screen.AGE for d in pd.date_range("2027-03-12", "2027-03-16") for h in (6, 21))  # as it was screened


def test_no_daily_run_uses_the_candidates():
    for path in [*(ROOT / "src" / "gridcast").rglob("*.py"), *(ROOT / "scripts" / name for name in ("forecast_tomorrow.py", "evening_forecast.py", "today_forecast.py"))]:
        assert path.name == "fresher.py" or "fresher" not in path.read_text(encoding="utf-8"), path.name


def test_the_page_names_these_files_and_these_weights():
    page = (ROOT / "docs" / "fresher_bulletin_2027.md").read_text(encoding="utf-8")
    for name in ("fresher.py", "evening.py", "today.py", "mild_day.py", "rain_snow_sun.py", "load_inputs.py", "timeutil.py", "ingestion/bulletin.py", "ingestion/weather.py"):
        text = (ROOT / "src" / "gridcast" / name).read_bytes().replace(b"\r\n", b"\n")
        assert __import__("hashlib").sha256(text).hexdigest() in page, name
    rows = {"warm dry": "warmer, on warm days", "cold dry": "warmer, on cold days", "warm wet": "more humid", "warm cloud": "cloudier", "today": "Today's load so far",
            "today, warm": "The same on warm days", "today, next hours": "The same for the next hours", "late yesterday": "Late yesterday"}
    for key, label in rows.items():
        line = next(row for row in page.splitlines() if row.startswith("|") and label in row)
        cells = [cell.strip() for cell in line.strip("|").split("|")][1:]
        want = [f"{w[key]:.3f}" if key in w else "" for w in (evening.WEIGHTS, fresher.EVENING, today.WEIGHTS, fresher.SAME_DAY)]
        assert cells == want, key
