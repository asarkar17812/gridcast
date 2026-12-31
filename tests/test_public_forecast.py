"""Gridcast's own forecasts are published, and nothing of NYISO's: only seven named columns ever leave a saved file."""
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening, evening_run, live, noon_run, today_run
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import public_forecast as pf  # noqa: E402
from test_upload import git, git_calls, place  # noqa: E402, F401

OFFSETS = 50.0 * np.arange(-3, 4)
SECRET = 7777.25  # what stands in for NYISO's numbers in the saved files: it must never get out


def hours_of(day: str, first: int = 0) -> pd.DatetimeIndex:
    hours = evening.local_day_hours(pd.Timestamp(day))  # 23 or 25 of them when the clocks change
    return hours[hours.tz_convert(EASTERN).hour >= first]


def save_ten(day: str, level: float = 5000.0) -> None:
    """A forecast of 10:00 as the daily run saves it: Gridcast's levels beside NYISO's forecast and the two simple rules."""
    hours = hours_of(day)
    local = hours.tz_convert(EASTERN).hour
    table = pd.DataFrame({"local_hour": local, "iso_forecast": SECRET}, index=hours).rename_axis("valid_time_utc")
    for name in ("model", "strong_rule", "benchmark", "iso"):
        for q, o in zip(LEVELS, OFFSETS):
            table[f"{name}_q{round(q * 100):02d}"] = level + local + o if name == "model" else SECRET + o
    live.file_of(day, "main").write_bytes(table.to_csv(lineterminator="\n").encode())
    bronze.append_jsonl(live.OUT / "ledger.jsonl", {"day": day, "set": "main", "made_at": f"{pd.Timestamp(day) - pd.Timedelta(hours=14, minutes=30):%Y-%m-%dT%H:%M:%S}-05:00",
                                                     "forecast_sha256": live.sha(live.file_of(day, "main").read_bytes())})


def save_later(program, prefix: str, day: str, made_at: str, first: int = 0, level: float = 5100.0) -> None:
    """An evening or same-day forecast as its run saves it."""
    hours = hours_of(day, first)
    local = hours.tz_convert(EASTERN).hour
    table = pd.DataFrame({"local_hour": local} | {f"{prefix}_q{round(q * 100):02d}": level + local + o for q, o in zip(LEVELS, OFFSETS)}, index=hours).rename_axis("valid_time_utc")
    path = program.file_of(day)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(table.round(2).to_csv(lineterminator="\n").encode())
    bronze.append_jsonl(program.ledger_path(), {"day": day, "made_at": made_at, "forecast_sha256": live.sha(path.read_bytes())})


@pytest.fixture
def saved(tmp_path, monkeypatch):
    """A computer on which the three runs have saved forecasts for 1 and 2 January 2027."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    live.OUT.mkdir()
    save_ten("2027-01-01")
    save_ten("2027-01-02", 5200.0)
    save_later(evening_run, "evening", "2027-01-02", "2027-01-01T21:10:30-05:00")
    save_later(today_run, "today", "2027-01-01", "2027-01-01T06:10:20-05:00", first=6)
    return tmp_path


def at(text):
    return lambda: pd.Timestamp(text, tz=EASTERN)


def everything(folder: Path, under: str = "") -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and p.relative_to(folder).as_posix().startswith(under)}


def test_only_gridcasts_seven_levels_are_copied_out_of_a_saved_forecast(saved):
    new, problems = pf.publish_all(at("2027-01-01 21:25"))
    assert problems == [] and [(e["day"], e["made"]) for e in new] == [("2027-01-01", "06:00"), ("2027-01-01", "10:00"), ("2027-01-02", "10:00"), ("2027-01-02", "21:00")]
    ten = json.loads((pf.home() / "days" / "2027-01-02.10.json").read_text())
    assert set(ten) == {"day", "made", "made_at", "unit", "levels", "hours", "record_sha256"} and ten["day"] == "2027-01-02" and ten["made"] == "10:00" and ten["unit"] == "MW"
    assert ten["levels"] == [0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95] and len(ten["hours"]) == 24 and ten["made_at"] == "2027-01-01T09:30:00-05:00"
    assert ten["hours"][0] == {"start": "2027-01-02T05:00:00Z", "hour": 0, "mw": [5050.0, 5100.0, 5150.0, 5200.0, 5250.0, 5300.0, 5350.0]} and ten["hours"][23]["mw"][3] == 5223.0
    assert ten["record_sha256"] == live.sha(live.file_of("2027-01-02", "main").read_bytes())  # the checksum its public record has for the saved file
    out = everything(saved, "data/public/")

    def numbers(value):
        if isinstance(value, dict):
            return [n for v in value.values() for n in numbers(v)]
        if isinstance(value, list):
            return [n for v in value for n in numbers(v)]
        return [value] if isinstance(value, (int, float)) and not isinstance(value, bool) else []

    def keys(value):
        if isinstance(value, dict):
            return set(value) | {k for v in value.values() for k in keys(v)}
        return {k for v in value for k in keys(v)} if isinstance(value, list) else set()

    allowed = {"day", "made", "made_at", "unit", "levels", "hours", "record_sha256", "start", "hour", "mw", "updated_at", "forecasts",
               "published_at", "file", "file_sha256", "code_sha256", "previous_line_sha256"}
    for name, data in out.items():  # nothing of NYISO's forecast or of the rules built from it, by name or by value, in any file written
        if name.endswith((".json", ".jsonl")):
            for line in data.decode().splitlines():
                assert keys(json.loads(line)) <= allowed, name
                assert all(n < 6000 for n in numbers(json.loads(line))), name  # the stand-ins for NYISO's numbers are all above 7,600
        assert not any(word in data.decode() for word in ("iso_", "strong", "benchmark", "load")), name
    assert sorted(n for n in out if n.endswith(".json")) == ["data/public/days/2027-01-01.06.json", "data/public/days/2027-01-01.10.json", "data/public/days/2027-01-02.10.json",
                                                             "data/public/days/2027-01-02.21.json", "data/public/latest.json"]


def test_the_same_day_forecast_is_published_from_six_and_the_evening_forecast_whole(saved):
    pf.publish_all(at("2027-01-01 21:25"))
    morning, evening = (json.loads((pf.home() / "days" / name).read_text()) for name in ("2027-01-01.06.json", "2027-01-02.21.json"))
    assert morning["made"] == "06:00" and [h["hour"] for h in morning["hours"]] == list(range(6, 24)) and morning["hours"][0]["start"] == "2027-01-01T11:00:00Z"
    assert evening["made"] == "21:00" and len(evening["hours"]) == 24 and evening["hours"][5]["mw"][3] == 5105.0 and evening["made_at"] == "2027-01-01T21:10:30-05:00"


def test_the_noon_forecast_is_published_from_one_o_clock_and_only_as_its_record_has_it(saved):
    save_later(noon_run, "noon", "2027-01-01", "2027-01-01T12:10:20-05:00", first=13, level=5150.0)
    new, problems = pf.publish_all(at("2027-01-01 12:20"))
    assert problems == [] and ("2027-01-01", "12:00") in [(e["day"], e["made"]) for e in new]
    noon = json.loads((pf.home() / "days" / "2027-01-01.12.json").read_text())
    assert noon["made"] == "12:00" and [h["hour"] for h in noon["hours"]] == list(range(13, 24)) and noon["hours"][0] == {"start": "2027-01-01T18:00:00Z", "hour": 13, "mw": [5013.0, 5063.0, 5113.0, 5163.0, 5213.0, 5263.0, 5313.0]}
    assert noon["record_sha256"] == live.sha(noon_run.file_of("2027-01-01").read_bytes()) and noon["made_at"] == "2027-01-01T12:10:20-05:00"
    latest = json.loads((pf.home() / "latest.json").read_text())
    assert [(f["day"], f["made"]) for f in latest["forecasts"]][-3:] == [("2027-01-01", "10:00"), ("2027-01-01", "06:00"), ("2027-01-01", "12:00")]
    save_later(noon_run, "noon", "2027-01-02", "2027-01-02T12:10:20-05:00", first=13)
    path = noon_run.file_of("2027-01-02")
    path.write_bytes(path.read_bytes() + b"\n")  # changed after it was recorded
    assert pf.publish_all(at("2027-01-02 12:20")) == ([], ["2027-01-02, 12:00: its file is not the one its record names"])


def test_a_forecast_is_published_once_and_each_line_vouches_for_the_one_before(saved):
    first, _ = pf.publish_all(at("2027-01-01 21:25"))
    before = everything(saved, "data/public/days/")
    assert pf.publish_all(at("2027-01-01 22:25")) == ([], []) and everything(saved, "data/public/days/") == before
    save_later(today_run, "today", "2027-01-02", "2027-01-02T06:10:20-05:00", first=6)
    new, _ = pf.publish_all(at("2027-01-02 06:20"))
    assert [(e["day"], e["made"]) for e in new] == [("2027-01-02", "06:00")] and new[0]["file"] == "days/2027-01-02.06.json" and new[0]["published_at"] == "2027-01-02T06:20:00-05:00"
    lines = bronze.read_jsonl(pf.ledger_path())
    assert len(lines) == 5 and all(e["previous_line_sha256"] == (live.sha(lines[i - 1][0]) if i else None) for i, (_, e) in enumerate(lines))
    assert all(e["file_sha256"] == live.sha((pf.home() / e["file"]).read_bytes()) for _, e in lines)
    assert {k: v for k, v in everything(saved, "data/public/days/").items() if k in before} == before  # nothing published earlier was touched


def test_latest_holds_yesterday_today_and_tomorrow(saved):
    pf.publish_all(at("2027-01-01 21:25"))
    latest = json.loads((pf.home() / "latest.json").read_text())
    assert latest["updated_at"] == "2027-01-01T21:25:00-05:00" and latest["levels"] == list(LEVELS) and latest["unit"] == "MW"
    assert [(f["day"], f["made"]) for f in latest["forecasts"]] == [("2027-01-02", "10:00"), ("2027-01-02", "21:00"), ("2027-01-01", "10:00"), ("2027-01-01", "06:00")]
    assert latest["forecasts"][0] == json.loads((pf.home() / "days" / "2027-01-02.10.json").read_text())  # the same objects as the daily files
    pf.publish_all(at("2027-01-03 06:20"))  # two days on, nothing new is saved: 1 January has dropped out
    latest = json.loads((pf.home() / "latest.json").read_text())
    assert [(f["day"], f["made"]) for f in latest["forecasts"]] == [("2027-01-02", "10:00"), ("2027-01-02", "21:00")] and latest["updated_at"] == "2027-01-03T06:20:00-05:00"
    before = (pf.home() / "latest.json").read_bytes()
    pf.publish_all(at("2027-01-03 06:50"))
    assert (pf.home() / "latest.json").read_bytes() == before  # it is written again only when its forecasts change


def test_a_file_that_is_not_the_one_its_record_names_is_not_published(saved):
    path = live.file_of("2027-01-02", "main")
    path.write_bytes(path.read_bytes().replace(b"5200", b"5900"))  # changed after it was recorded
    new, problems = pf.publish_all(at("2027-01-01 21:25"))
    assert ("2027-01-02", "10:00") not in [(e["day"], e["made"]) for e in new] and problems == ["2027-01-02, 10:00: its file is not the one its record names"]
    assert not (pf.home() / "days" / "2027-01-02.10.json").exists() and len(new) == 3  # the others are published all the same


def test_a_forecast_with_a_gap_or_crossing_levels_is_refused(saved):
    table, entry = evening_run.saved_forecast(pd.Timestamp("2027-01-02"))
    for wrong in (table.assign(model_q50=np.nan), table.assign(model_q95=table["model_q05"] - 1), table.iloc[:0]):
        with pytest.raises(ValueError, match="empty, has a gap or its levels cross"):
            pf.public("2027-01-02", "10", wrong, entry)
    with pytest.raises(KeyError):  # a file without Gridcast's own columns gives nothing, whatever else it holds
        pf.public("2027-01-02", "10", table.drop(columns="model_q50"), entry)


def test_it_touches_nothing_but_its_own_folder(saved):
    before = everything(saved)
    pf.publish_all(at("2027-01-01 21:25"))
    after = everything(saved)
    assert all(after[name] == data for name, data in before.items()) and all(name.startswith("data/public/") for name in set(after) - set(before))


def test_on_the_days_the_clocks_change_every_hour_is_there(saved):
    for day, count in (("2027-03-14", 23), ("2027-11-07", 25)):
        save_ten(day)
        table, entry = evening_run.saved_forecast(pd.Timestamp(day))
        hours = pf.public(day, "10", table, entry)["hours"]
        assert len(hours) == count and len({h["start"] for h in hours}) == count
        assert [h["hour"] for h in hours][:4] == ([0, 1, 3, 4] if count == 23 else [0, 1, 1, 2])


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_the_second_copy_takes_the_newer_latest_file_and_replaces_no_forecast(saved, tmp_path):
    copy = tmp_path / "another disk"
    pf.publish_all(at("2027-01-01 09:40"))
    first = (pf.home() / "latest.json").read_bytes()
    copied, problems = pf.second_copy(copy)
    here = sorted(path.relative_to(pf.home()).as_posix() for path in pf.home().rglob("*") if path.is_file() and path.name != "run.lock")  # the lock is not copied
    assert problems == [] and copied == len(here) and sorted(path.relative_to(copy).as_posix() for path in copy.rglob("*") if path.is_file()) == here
    assert (copy / "latest.json").read_bytes() == first and "latest.json" in here and "ledger.jsonl" in here
    pf.publish_all(at("2027-01-04 06:20"))  # the days in latest.json have moved on
    newer = (pf.home() / "latest.json").read_bytes()
    assert newer != first
    copied, problems = pf.second_copy(copy)
    assert problems == [] and (copy / "latest.json").read_bytes() == newer and not (copy / "latest.json.part").exists()
    assert pf.second_copy(copy) == (0, [])
    kept = sorted((copy / "days").iterdir())[0]
    kept.write_bytes(b"{}\n")  # a forecast in the copy that is not the published one stays as it is, and the run says so
    assert pf.second_copy(copy) == (0, [f"days/{kept.name} in the copy differs and was left alone"]) and kept.read_bytes() == b"{}\n"


def test_forecasts_go_to_their_own_branch_and_a_published_one_is_never_replaced(place, monkeypatch, git_calls):  # noqa: F811
    here, there = place
    monkeypatch.setattr(bronze, "ROOT", here)
    monkeypatch.setattr(live, "OUT", here / "forecasts")
    (here / ".gitignore").write_bytes(b"forecasts/*.csv\ndata/public/\ndata/evening/\ndata/today/\n")
    (here / "forecasts" / "ledger.jsonl").write_bytes(b"")
    save_ten("2027-01-02", 5200.0)
    git(here, "commit", "--quiet", "-am", "the daily run saved a day")
    git(here, "push", "--quiet", "origin", "main")
    main = git(there, "rev-parse", "main")
    assert pf.upload(here) == "branch public-forecast started" and git(there, "ls-tree", "-r", "--name-only", "public-forecast").split() == ["README.md"]
    pf.publish_all(at("2027-01-01 09:40"))
    assert pf.upload(here) == "1 forecast uploaded" and pf.upload(here) is None
    names = git(there, "ls-tree", "-r", "--name-only", "public-forecast").split()
    assert names == ["README.md", "days/2027-01-02.10.json", "latest.json", "ledger.jsonl"]
    shown = git(there, "show", "public-forecast:days/2027-01-02.10.json")
    assert json.loads(shown)["hours"][0]["mw"][3] == 5200.0 and "7777" not in shown and "iso" not in git(there, "show", "public-forecast:latest.json")
    save_later(evening_run, "evening", "2027-01-02", "2027-01-01T21:10:30-05:00")
    pf.publish_all(at("2027-01-01 21:25"))
    assert pf.upload(here) == "1 forecast uploaded" and git(there, "rev-list", "--count", "public-forecast") == "3"
    pf.publish_all(at("2027-01-04 06:20"))  # only latest.json changes: its days have moved on
    git_calls.clear()
    assert pf.upload(here) == "latest.json uploaded" and git_calls.count("hash-object") == 1  # git is started for what is new, not for every forecast of the year
    (pf.home() / "days" / "2027-01-02.10.json").write_bytes(b"{}\n")
    with pytest.raises(RuntimeError, match="is not the uploaded one"):
        pf.upload(here)
    assert git(there, "rev-parse", "main") == main == git(here, "rev-parse", "main") and git(here, "branch", "--list", "public-forecast") == ""
    assert git(here, "status", "--porcelain") == ""  # no saved forecast and nothing of data/ is tracked or changed here
