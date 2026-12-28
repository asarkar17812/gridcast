"""The practice days of December 2026, scored for the record page: the daily score's figures, written once, and nothing of 2027."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import live
from gridcast.ingestion import bronze

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import daily_score as ds  # noqa: E402
import practice_score as ps  # noqa: E402
from test_live import at  # noqa: E402

DAY = pd.Timedelta(days=1)


def hours_of(day: str) -> pd.DatetimeIndex:
    start = pd.Timestamp(day).tz_localize("America/New_York")
    return pd.date_range(start, start + DAY, freq="h", inclusive="left").tz_convert("UTC")


def use(hours: pd.DatetimeIndex) -> np.ndarray:
    """A made-up load that never repeats from hour to hour, so that no meter looks stuck."""
    return 5000.0 + 37.0 * np.arange(len(hours)) + 11.0 * (hours.day.to_numpy() % 5)


@pytest.fixture
def saved(tmp_path, monkeypatch):
    """A computer whose daily run saved the forecast of 10:00 for 25 to 31 December 2026 and for 1 January 2027. The frozen model
    runs 60 MW high, the operator's forecast 110 low and the stronger simple rule 90 high."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    folder = tmp_path / "forecasts"
    folder.mkdir()
    for day in pd.date_range("2026-12-25", "2027-01-01"):
        hours = hours_of(f"{day:%Y-%m-%d}")
        table = pd.DataFrame({"model_q05": use(hours) - 200, "model_q50": use(hours) + 60, "model_q95": use(hours) + 300, "iso_q50": use(hours) - 110, "strong_rule_q50": use(hours) + 90}, index=hours)
        table.index.name = "valid_time_utc"
        file = folder / f"{day:%Y-%m-%d}.main.csv"
        table.to_csv(file)
        bronze.append_jsonl(folder / "ledger.jsonl", {"day": f"{day:%Y-%m-%d}", "set": "main", "forecast_sha256": live.sha(file.read_bytes().replace(b"\r\n", b"\n"))})
        bronze.append_jsonl(folder / "ledger.jsonl", {"day": f"{day:%Y-%m-%d}", "set": "filter", "forecast_sha256": "another file"})
    asked = []

    def fetch(day, months):
        asked.append(day)
        hours = hours_of(f"{day:%Y-%m-%d}")
        return pd.Series(use(hours), index=hours), f"file of {day:%Y-%m-%d}"

    return folder, fetch, asked


def test_a_practice_day_gets_the_three_means_of_the_daily_score_and_nothing_else(saved):
    folder, fetch, _ = saved
    days, waits = ps.run(folder, at("2026-12-28 06:25")(), fetch)
    assert [d["day"] for d in days] == ["2026-12-25", "2026-12-26", "2026-12-27"] and waits == []
    assert days[0] == {"day": "2026-12-25", "hours": 24, "mean_miss_mw": {"gridcast": 60.0, "operator": 110.0, "simple_rule": 90.0}}
    written = json.loads(ps.path().read_text(encoding="utf-8"))
    assert list(written) == ["note", "days"] and written["days"] == days and "do not count in the 2027 test" in written["note"]
    text = ps.path().read_text(encoding="utf-8")
    assert "q50" not in text and "sha256" not in text and all(v < 1000 for d in days for v in d["mean_miss_mw"].values())  # misses, not loads of some 5,000 MW


def test_a_day_is_written_once_and_no_day_of_the_test_ever_gets_in(saved):
    folder, fetch, asked = saved
    first, _ = ps.run(folder, at("2026-12-27 06:25")(), fetch)
    assert [d["day"] for d in first] == ["2026-12-25", "2026-12-26"]  # the 27th has not ended
    other = lambda day, months: (fetch(day, months)[0] + 500.0, "a corrected file")  # noqa: E731
    later, waits = ps.run(folder, at("2027-01-09 06:25")(), other)
    assert later[:2] == first and [d["day"] for d in later] == [f"2026-12-{n}" for n in range(25, 32)] and waits == []
    assert later[2]["mean_miss_mw"] == {"gridcast": 440.0, "operator": 610.0, "simple_rule": 410.0}  # only the new days saw the other load
    assert pd.Timestamp("2027-01-01") not in asked or all(d["day"] < "2027" for d in later)  # the first day of the test is read at most to see a stuck meter
    assert ps.LAST == pd.Timestamp("2026-12-31") and ps.FIRST == pd.Timestamp("2026-12-25")


def test_a_day_waits_for_every_hour_and_after_five_days_goes_without_the_missing_ones(saved):
    folder, fetch, _ = saved

    def short(day, months):  # NYISO has not published the last fourteen hours of the 26th
        load, name = fetch(day, months)
        return (load.iloc[:10] if day == pd.Timestamp("2026-12-26") else load), name

    days, waits = ps.run(folder, at("2026-12-28 06:25")(), short)
    assert [d["day"] for d in days] == ["2026-12-25", "2026-12-27"] and waits == ["2026-12-26: not every hour of the day is out yet"]
    days, waits = ps.run(folder, at("2027-01-02 06:25")(), short)  # more than five days after the 26th ended
    late = [d for d in days if d["day"] == "2026-12-26"][0]
    assert late == {"day": "2026-12-26", "hours": 10, "mean_miss_mw": None, "why": "fewer than 12 usable hours"} and [d["day"] for d in days] == sorted(d["day"] for d in days)


def test_a_file_that_is_not_the_recorded_one_is_not_scored(saved):
    folder, fetch, _ = saved
    (folder / "2026-12-26.main.csv").write_bytes((folder / "2026-12-27.main.csv").read_bytes())
    (folder / "2026-12-27.main.csv").unlink()
    days, waits = ps.run(folder, at("2026-12-28 06:25")(), fetch)
    assert [d["day"] for d in days] == ["2026-12-25"]
    assert waits[0] == "2026-12-26: ValueError: 2026-12-26.main.csv is not the file that the daily ledger names" and waits[1].startswith("2026-12-27: FileNotFoundError")


def test_the_load_files_are_kept_apart_from_the_daily_scores_folder(saved, monkeypatch):
    seen = []
    monkeypatch.setattr(ds, "load_of", lambda day, months: seen.append(ds.home()) or ("a load", "a checksum"))
    theirs = ds.home
    assert ps.load_of(pd.Timestamp("2026-12-25"), {}) == ("a load", "a checksum")
    assert seen == [bronze.ROOT / "data" / "practice"] and ds.home is theirs and ds.home() == bronze.ROOT / "data" / "score"


def test_the_published_file_holds_only_practice_days_and_their_three_means():
    path = ROOT / "data" / "audit" / "practice_days_2026.json"
    if not path.exists():
        pytest.skip("the file is not here yet, or this is the container")
    written = json.loads(path.read_text(encoding="utf-8"))
    assert list(written) == ["note", "days"] and [d["day"] for d in written["days"]] == sorted({d["day"] for d in written["days"]})
    for day in written["days"]:
        assert "2026-12-25" <= day["day"] <= "2026-12-31" and set(day) <= {"day", "hours", "mean_miss_mw", "why"}
        assert day["mean_miss_mw"] is None or (set(day["mean_miss_mw"]) == {"gridcast", "operator", "simple_rule"} and day["hours"] >= 12)
