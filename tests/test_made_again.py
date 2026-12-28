"""A saved forecast made again from its saved files is the saved forecast, and a lost file is named."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening, evening_gains, evening_run, noon, noon_run, today, today_run
from gridcast.load_score import LEVELS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import made_again as ma  # noqa: E402
from test_evening import DAY, FRESH, evening_of, with_fresh  # noqa: E402, F401
from test_live import at  # noqa: E402
from test_today import EARLY, morning_of  # noqa: E402, F401

TEXT = f"{DAY:%Y-%m-%d}"


def line_of(program, day=TEXT):
    return next(e for e in program.ledger() if e["day"] == day and "morning_inputs_sha256" in e)


def saved_levels(program, prefix):
    return pd.read_csv(program.file_of(TEXT), index_col=0, parse_dates=True)[[f"{prefix}_q{round(q * 100):02d}" for q in LEVELS]].to_numpy()


def test_the_saved_forecasts_are_made_again_exactly(morning_of):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    out = ma.check()
    e, s = out["evening forecast"], out["same-day forecast"]
    assert e["days made again"] == 1 and s["days made again"] == 1 and e["days that differ by more than 0.01 MW"] == s["days that differ by more than 0.01 MW"] == []
    assert e["largest difference from the saved forecast, MW"] <= 0.005 and s["largest difference from the saved forecast, MW"] <= 0.005
    assert list(e["days with a file that cannot be read"]) == ["2027-01-11"] and s["days with a file that cannot be read"] == {}  # that evening's line was written by hand and names nothing
    assert np.abs(saved_levels(evening_run, "evening")[:, 3] - 5000).min() > 1  # the saved forecast is not the forecast of 10:00, so the check is not empty
    assert np.abs(saved_levels(today_run, "today")[:, 3] - saved_levels(evening_run, "evening")[6:, 3]).min() > 1


def test_with_the_bulletins_of_seven_and_of_four_they_are_made_again_exactly_too(evening_of, monkeypatch):  # noqa: F811
    from test_today import csv_for
    from test_evening import TODAY, Reply

    monkeypatch.setattr(evening_run, "from_noaa", with_fresh("Tue, 12 Jan 2027 01:10:00 GMT"))
    evening_run.run(at("2027-01-11 21:10"))
    middle = pd.read_csv(evening_run.file_of(TEXT))["evening_q50"].to_numpy()
    files = {DAY: csv_for(DAY, lambda h: middle[h] + 75 if h <= 4 else None), TODAY: csv_for(TODAY, lambda h: 5000 + h)}
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(files[day]))
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: (EARLY, "https://example.org/e", "Tue, 12 Jan 2027 10:10:00 GMT") if f"{run:%Y%m%d%H}" == "2027011209" else None)
    entry = today_run.run(at("2027-01-12 06:10"))
    assert line_of(evening_run)["newer_bulletin_run"] == "2027-01-12 00:00 UTC" and entry["newer_bulletin_run"] == "2027-01-12 09:00 UTC" and entry["older_bulletin_sha256"] == line_of(evening_run)["newer_bulletin_sha256"]
    out = ma.check()
    for name in ("evening forecast", "same-day forecast"):
        assert out[name]["days made again"] == 1 and out[name]["largest difference from the saved forecast, MW"] <= 0.005 and out[name]["days with a file that cannot be read"] == {}


def test_rain_snow_and_sun_are_made_again_as_well(evening_of, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ma.rss, "WEIGHTS", dict.fromkeys(ma.rss.WEIGHTS, 0.2))  # the tests' evening has none; this one has
    evening_run.run(at("2027-01-11 21:10"))
    out = ma.check()["evening forecast"]
    assert out["days made again"] == 1 and out["largest difference from the saved forecast, MW"] <= 0.005
    monkeypatch.setattr(ma.rss, "WEIGHTS", dict.fromkeys(ma.rss.WEIGHTS, 0.0))
    assert ma.check()["evening forecast"]["days that differ by more than 0.01 MW"] == [TEXT]  # without them it is another forecast


def test_a_forecast_made_with_another_model_is_named(morning_of, monkeypatch):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    monkeypatch.setattr(today, "WEIGHTS", dict(today.WEIGHTS, today=0.5))
    monkeypatch.setattr(evening_gains, "GAINS", evening_gains.GAINS * 0.5)
    out = ma.check()
    assert out["evening forecast"]["days that differ by more than 0.01 MW"] == [TEXT] and out["same-day forecast"]["days that differ by more than 0.01 MW"] == [TEXT]


def test_the_evenings_past_loads_are_read_again_from_the_files_the_line_names(evening_of):  # noqa: F811
    evening_run.run(at("2027-01-11 21:10"))
    entry = line_of(evening_run)
    seen = ma.seen_again(DAY, entry)
    assert list(seen.index) == evening_gains.KNOWN and (seen[[k for k in evening_gains.KNOWN if k.startswith("D-1")]] == 1.0).all()
    assert seen["D-2, hour 5"] == pytest.approx(0.4) and [round(seen[f"D-{k}, mean"], 6) for k in range(3, 8)] == [-0.2, 0.1, 0.0, 0.3, -0.1]  # each day from its own file
    assert ma.seen_again(DAY, {k: v for k, v in entry.items() if k != "morning_forecasts_sha256"}) is None  # a run that had nothing from the load
    with pytest.raises(ma.Lost, match="names no 2027-01-09"):
        ma.seen_again(DAY, entry | {"earlier_load_sha256": {k: v for k, v in entry["earlier_load_sha256"].items() if k != "2027-01-09"}})
    with pytest.raises(ma.Lost, match="is not the file with checksum"):
        ma.seen_again(DAY, entry | {"morning_forecasts_sha256": entry["morning_forecasts_sha256"] | {"2027-01-08": "0" * 64}})


def test_a_value_that_is_no_number_is_read_again_as_the_run_read_it(evening_of, monkeypatch):  # noqa: F811
    from test_evening import TODAY, Reply, load_csv, loads

    text = load_csv(75.0).replace(b"61761,5080.0", b"61761,abc")  # today's hour of 05:00
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(text) if day == TODAY else loads()(day))
    entry = evening_run.run(at("2027-01-11 23:10"))
    assert entry["missing"] == ["today's load: 19 of 20 hours"] and entry["load_sha256"]
    out = ma.check()["evening forecast"]
    assert out["days made again"] == 1 and out["largest difference from the saved forecast, MW"] <= 0.005 and out["days with a file that cannot be read"] == {}
    kept = ma.city_load(ma.kept_row(entry["load_sha256"], "evening"))
    assert kept.dtype == float and kept.isna().sum() == 1


def test_a_line_from_before_the_hourly_gains_is_made_again_the_earlier_way(evening_of):  # noqa: F811
    evening_run.run(at("2027-01-11 21:10"))
    entry = line_of(evening_run)
    earlier = entry | {"model_code_sha256": {k: v for k, v in entry["model_code_sha256"].items() if not k.startswith("evening_gains")}}
    made = ma.evening_again(DAY, earlier).to_numpy()[:, 3] - 5000 - np.arange(24)
    np.testing.assert_allclose(made, 75 * np.clip(evening.WEIGHTS["today"] - 3 * evening.WEIGHTS["cold dry"], -1, 1))  # one weight on the mean of today's misses
    assert np.abs(ma.evening_again(DAY, entry).to_numpy()[:, 3] - 5000 - np.arange(24) - made).max() > 1


def test_a_lost_file_is_named_and_not_made_up(morning_of):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    e, s = line_of(evening_run), line_of(today_run)
    next((evening_run.home() / "load").rglob("*.csv")).write_bytes(b"damaged")
    with pytest.raises(ma.Lost, match="no kept file"):
        ma.evening_again(DAY, e)
    assert TEXT in ma.check()["evening forecast"]["days with a file that cannot be read"]
    next(p for p in (today_run.home() / "bulletin").rglob("*.txt")).unlink()  # the same-day run's newer bulletin is gone
    with pytest.raises(ma.Lost):
        ma.today_again(DAY, s)
    with pytest.raises(ma.Lost, match="names no"):
        ma.evening_again(DAY, {"day": TEXT})


def test_a_morning_without_weather_news_is_made_again_without_it(morning_of, monkeypatch):  # noqa: F811
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: None)  # no bulletin comes this morning
    entry = today_run.run(at("2027-01-12 07:10"))
    assert "older_bulletin_sha256" not in entry and "newer_bulletin_sha256" not in entry
    np.testing.assert_allclose(ma.today_again(DAY, entry).to_numpy().round(2), saved_levels(today_run, "today"), atol=0.005)


# --- the noon forecast --------------------------------------------------------


@pytest.fixture
def noon_of(morning_of, monkeypatch):  # noqa: F811
    """12:00 on 12 January 2027, after a real evening and a real same-day forecast, with the load up to 11:00 out."""
    from test_evening import Reply
    from test_today import csv_for

    today_run.run(at("2027-01-12 06:10"))
    night, morning = (pd.read_csv(program.file_of(TEXT)).set_index("local_hour")[f"{prefix}_q50"] for program, prefix in ((evening_run, "evening"), (today_run, "today")))
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(csv_for(day, lambda h: night[h] + 20 if h < 6 else morning[h] + 30 + 2 * h if h <= 11 else None)))
    return noon_run.run(at("2027-01-12 12:10"))


def test_the_noon_forecast_is_made_again_exactly(noon_of):
    out = ma.check()["noon forecast"]
    assert noon_of["missing"] == [] and out["days made again"] == 1 and out["days with a file that cannot be read"] == {} and out["largest difference from the saved forecast, MW"] <= 0.005
    assert np.abs(saved_levels(noon_run, "noon")[:, 3] - saved_levels(today_run, "today")[7:, 3]).min() > 1  # it did move, so the check is not empty


def test_a_noon_forecast_without_the_night_is_made_again_without_it(noon_of):
    alone = ma.noon_again(DAY, {k: v for k, v in noon_of.items() if k != "evening_forecast_sha256"}).to_numpy()
    assert alone.shape == (11, 7) and np.abs(alone - ma.noon_again(DAY, noon_of).to_numpy()).max() > 0.01


def test_another_noon_model_and_a_lost_load_file_are_named(noon_of, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(noon, "CAP", 0.1)
        assert ma.check()["noon forecast"]["days that differ by more than 0.01 MW"] == [TEXT]
    next((noon_run.home() / "load").rglob("*.csv")).unlink()
    out = ma.check()["noon forecast"]
    assert out["days made again"] == 0 and out["days with a file that cannot be read"][TEXT].startswith("no kept file")
