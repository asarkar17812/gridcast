"""The operator's forecast and the simple rule are published for past days only, on their own branch, and nothing else leaves a saved file."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening, live
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import operator_and_rule as oar  # noqa: E402
import public_forecast as pf  # noqa: E402
from test_upload import git, place  # noqa: E402, F401

OFFSETS = 50.0 * np.arange(-3, 4)
OWN, SECRET = 9000.0, 7777.25  # Gridcast's own levels, and what stands for everything else in a saved file: neither may get out here


def save_ten(day: str, operator: float = 5000.0) -> None:
    """A forecast of 10:00 as the daily run saves it. NYISO's middle is ``operator`` plus the hour, the simple rule's 100.6 above it."""
    hours = evening.local_day_hours(pd.Timestamp(day))  # 23 or 25 of them when the clocks change
    local = hours.tz_convert(EASTERN).hour
    table = pd.DataFrame({"local_hour": local, "iso_forecast": operator + local}, index=hours).rename_axis("valid_time_utc")
    for name in ("model", "strong_rule", "benchmark", "iso"):
        for q, o in zip(LEVELS, OFFSETS):
            table[f"{name}_q{round(q * 100):02d}"] = OWN + local + o if name == "model" else SECRET + o
    table["iso_q50"], table["strong_rule_q50"] = operator + local, operator + local + 100.6
    live.file_of(day, "main").write_bytes(table.to_csv(lineterminator="\n").encode())
    bronze.append_jsonl(live.OUT / "ledger.jsonl", {"day": day, "set": "main", "made_at": f"{pd.Timestamp(day) - pd.Timedelta(hours=14, minutes=30):%Y-%m-%dT%H:%M:%S}-05:00",
                                                     "forecast_sha256": live.sha(live.file_of(day, "main").read_bytes())})


@pytest.fixture
def saved(tmp_path, monkeypatch):
    """A computer whose daily run has saved the forecasts of 10:00 for 1, 2 and 3 January 2027."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    live.OUT.mkdir()
    for day, level in (("2027-01-01", 5000.0), ("2027-01-02", 5200.0), ("2027-01-03", 5400.0)):
        save_ten(day, level)
    return tmp_path


def at(text):
    return lambda: pd.Timestamp(text, tz=EASTERN)


def everything(folder: Path, under: str = "") -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and p.relative_to(folder).as_posix().startswith(under)}


def test_only_the_two_middle_forecasts_are_copied_out_of_a_saved_file(saved):
    new, problems = oar.publish_all(at("2027-01-02 00:15"))
    assert [e["day"] for e in new] == ["2027-01-01"] and problems == []
    day = json.loads((oar.home() / "days" / "2027-01-01.json").read_text(encoding="utf-8"))
    assert list(day) == ["day", "unit", "hours", "record_sha256"] and day["unit"] == "MW" and len(day["hours"]) == 24
    assert day["hours"][0] == {"start": "2027-01-01T05:00:00Z", "hour": 0, "operator": 5000, "simple_rule": 5101}
    assert day["hours"][23] == {"start": "2027-01-02T04:00:00Z", "hour": 23, "operator": 5023, "simple_rule": 5124}
    assert day["record_sha256"] == live.sha(live.file_of("2027-01-01", "main").read_bytes())
    for name, data in everything(saved, "data/others/").items():  # by its numbers, since a checksum may hold any digits
        numbers = [v for hour in json.loads(data).get("hours", []) for v in (hour["operator"], hour["simple_rule"])] if name.endswith(".json") else []
        assert all(4900 < v < 5200 for v in numbers), name  # neither Gridcast's levels near 9,000 nor anything else near 7,777
        assert b"q05" not in data and b"benchmark" not in data and b"model" not in data and b"load" not in data, name


def test_a_day_is_published_only_after_it_has_ended_and_only_once(saved):
    assert oar.publish_all(at("2027-01-01 23:59")) == ([], []) and oar.waiting(at("2027-01-01 23:59")()) == []  # the first day has not ended
    assert oar.waiting(at("2027-01-02 00:00")()) == ["2027-01-01"]
    first, _ = oar.publish_all(at("2027-01-02 09:40"))
    assert [e["day"] for e in first] == ["2027-01-01"] and first[0]["previous_line_sha256"] is None and first[0]["file"] == "days/2027-01-01.json"
    before = everything(saved, "data/others/days/")
    later, problems = oar.publish_all(at("2027-01-04 00:15"))
    assert [e["day"] for e in later] == ["2027-01-02", "2027-01-03"] and problems == [] and oar.publish_all(at("2027-01-05 00:15")) == ([], [])
    assert {k: v for k, v in everything(saved, "data/others/days/").items() if k in before} == before  # nothing published earlier was touched
    lines = bronze.read_jsonl(oar.ledger_path())
    assert [e["day"] for _, e in lines] == ["2027-01-01", "2027-01-02", "2027-01-03"] and all(e["previous_line_sha256"] == live.sha(raw) for (raw, _), (_, e) in zip(lines, lines[1:]))
    assert all(e["file_sha256"] == live.sha((oar.home() / e["file"]).read_bytes()) for _, e in lines)


def test_a_file_that_is_not_the_one_its_record_names_or_has_a_gap_is_not_published(saved):
    path = live.file_of("2027-01-01", "main")
    path.write_bytes(path.read_bytes().replace(b"5000.0", b"5001.0", 1))
    table = pd.read_csv(live.file_of("2027-01-02", "main"), index_col=0)
    table.loc[table.index[5], "strong_rule_q50"] = np.nan
    live.file_of("2027-01-02", "main").write_bytes(table.to_csv(lineterminator="\n").encode())
    record = [json.loads(line) for line in (live.OUT / "ledger.jsonl").read_text().splitlines()]
    record[1]["forecast_sha256"] = live.sha(live.file_of("2027-01-02", "main").read_bytes())  # the record names the file with the gap
    (live.OUT / "ledger.jsonl").write_text("".join(json.dumps(line) + "\n" for line in record))
    new, problems = oar.publish_all(at("2027-01-04 00:15"))
    assert [e["day"] for e in new] == ["2027-01-03"]
    assert problems[0] == "2027-01-01: its file is not the one its record names" and problems[1].startswith("2027-01-02: ValueError('a forecast is empty or has a gap')")


def test_it_touches_nothing_but_its_own_folder(saved):
    before = everything(saved)
    oar.publish_all(at("2027-01-04 00:15"))
    after = everything(saved)
    assert all(after[name] == data for name, data in before.items()) and all(name.startswith("data/others/") for name in set(after) - set(before))


def test_on_the_days_the_clocks_change_every_hour_is_there(saved):
    save_ten("2027-03-14")
    save_ten("2027-11-07")
    oar.publish_all(at("2027-11-08 00:15"))
    spring, autumn = (json.loads((oar.home() / "days" / f"{day}.json").read_text(encoding="utf-8"))["hours"] for day in ("2027-03-14", "2027-11-07"))
    assert len(spring) == 23 and [h["hour"] for h in spring][:4] == [0, 1, 3, 4] and len(autumn) == 25 and [h["hour"] for h in autumn][:4] == [0, 1, 1, 2]
    assert len({h["start"] for h in autumn}) == 25


def test_the_file_of_a_finished_test_has_one_day_on_each_line_and_reads_back():
    hours = pd.date_range("2026-01-01 05:00", periods=48, freq="h", tz="UTC")
    days = [{"day": f"2026-01-0{n + 1}", "hours": oar.hours_of(hours[24 * n : 24 * n + 24], {"operator": np.full(24, 5000.4), "simple_rule": np.full(24, 5100.5)})} for n in range(2)]
    text = oar.written({"note": "a note", "year": 2026, "unit": "MW", "days": days})
    back = json.loads(text)
    assert list(back) == ["note", "year", "unit", "days"] and len(text.splitlines()) == 4 and back["days"] == days
    assert days[0]["hours"][0] == {"start": "2026-01-01T05:00:00Z", "hour": 0, "operator": 5000, "simple_rule": 5100}
    with pytest.raises(ValueError, match="empty or has a gap"):
        oar.hours_of(hours[:24], {"operator": np.full(23, 5000.0), "simple_rule": np.full(24, 5100.0)})


def test_they_go_to_a_branch_of_their_own_and_a_published_day_is_never_replaced(place, monkeypatch):  # noqa: F811
    here, there = place
    monkeypatch.setattr(bronze, "ROOT", here)
    monkeypatch.setattr(live, "OUT", here / "forecasts")
    (here / ".gitignore").write_bytes(b"forecasts/*.csv\ndata/others/\ndata/public/\n")
    (here / "forecasts" / "ledger.jsonl").write_bytes(b"")
    save_ten("2027-01-02", 5200.0)
    git(here, "commit", "--quiet", "-am", "the daily run saved a day")
    git(here, "push", "--quiet", "origin", "main")
    main = git(there, "rev-parse", "main")
    assert oar.upload(here) == "branch operator-and-rule started" and git(there, "ls-tree", "-r", "--name-only", "operator-and-rule").split() == ["README.md"]
    assert "NYISO" in git(there, "show", "operator-and-rule:README.md")
    oar.publish_all(at("2027-01-03 00:15"))
    (oar.home() / "others_by_hour_2026.json").write_text(oar.written({"note": "a note", "year": 2026, "unit": "MW", "days": []}), encoding="utf-8", newline="\n")
    assert oar.upload(here) == "1 day and 1 other file uploaded" and oar.upload(here) is None
    assert git(there, "ls-tree", "-r", "--name-only", "operator-and-rule").split() == ["README.md", "days/2027-01-02.json", "ledger.jsonl", "others_by_hour_2026.json"]
    shown = json.loads(git(there, "show", "operator-and-rule:days/2027-01-02.json"))
    assert shown["hours"][0]["operator"] == 5200 and shown["hours"][0]["simple_rule"] == 5301
    assert git(there, "rev-parse", "main") == main and git(there, "branch", "--list", "public-forecast") == ""  # nothing else was touched
    (oar.home() / "others_by_hour_2026.json").write_text("{}\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="is not the uploaded one"):
        oar.upload(here)
    assert pf.BRANCH == "public-forecast" and oar.BRANCH == "operator-and-rule"
