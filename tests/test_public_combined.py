"""The combined forecasts are published as they were saved, and the list of the forecast of record follows of_record.choose and nothing else."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

from gridcast import combined_run, live, of_record
from gridcast.ingestion import bronze

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import public_combined as pc  # noqa: E402
import public_forecast as pf  # noqa: E402
from test_combined import TEXT, chain, ready, seen_at  # noqa: E402, F401
from test_evening import DAY, evening_of  # noqa: E402, F401
from test_live import at  # noqa: E402
from test_today import morning_of  # noqa: E402, F401
from test_upload import git, place  # noqa: E402, F401

TEN, EVENING, SIX = of_record.HOURS
IN_TIME = dict(h10="2027-01-11T15:25:00Z", h21="2027-01-12T02:25:00Z", h06="2027-01-12T11:25:00Z")  # 10:25 and 21:25 the day before, 06:25 on the day


@pytest.fixture
def from_the_day(ready, monkeypatch):  # noqa: F811
    """The made-up computer has forecasts for 12 January only, so the list begins there."""
    monkeypatch.setattr(pc, "FIRST", DAY)
    return ready


def test_the_seven_levels_of_each_combined_forecast_are_published_once(ready):  # noqa: F811
    chain()
    new, problems = pc.publish_all(at("2027-01-12 06:25"))
    assert [(e["day"], e["made"], e["file"]) for e in new] == [(TEXT, TEN, f"days/{TEXT}.10.json"), (TEXT, EVENING, f"days/{TEXT}.21.json"), (TEXT, SIX, f"days/{TEXT}.06.json")] and problems == []
    for made, hours in ((TEN, 24), (EVENING, 24), (SIX, 18)):
        shown = json.loads((pc.home() / pc.name_of(TEXT, made)).read_text(encoding="utf-8"))
        saved, entry = combined_run.saved(DAY, made)
        assert list(shown) == ["day", "made", "made_at", "unit", "levels", "hours", "record_sha256"] and shown["made"] == made and len(shown["hours"]) == hours
        assert shown["record_sha256"] == entry["forecast_sha256"] and shown["made_at"] == entry["made_at"]
        assert [h["mw"][3] for h in shown["hours"]] == [round(float(v), 1) for v in saved["combined_q50"]] and list(shown["hours"][0]) == ["start", "hour", "mw"]
        assert shown["hours"][0]["hour"] == (6 if made == SIX else 0) and all(len(h["mw"]) == 7 and h["mw"] == sorted(h["mw"]) for h in shown["hours"])
    lines = bronze.read_jsonl(pc.ledger_path())
    assert lines[0][1]["previous_line_sha256"] is None and all(e["previous_line_sha256"] == live.sha(raw) for (raw, _), (_, e) in zip(lines, lines[1:]))
    assert all(e["file_sha256"] == live.sha((pc.home() / e["file"]).read_bytes()) for _, e in lines)
    assert [(f["day"], f["made"]) for f in json.loads((pc.home() / "latest.json").read_text())["forecasts"]] == [(TEXT, TEN), (TEXT, EVENING), (TEXT, SIX)]
    before = {p: p.read_bytes() for p in (pc.home() / "days").iterdir()}
    assert pc.publish_all(at("2027-01-12 07:25")) == ([], []) and {p: p.read_bytes() for p in (pc.home() / "days").iterdir()} == before


def test_the_list_names_the_combined_forecast_once_its_time_has_passed(from_the_day):
    chain()
    pc.publish_all(at("2027-01-12 06:25"))
    seen = seen_at(**IN_TIME)
    assert pc.note_all(at("2027-01-11 23:59"), seen) == ([], None) and not pc.record_path().exists()  # the day has not begun
    first, waits = pc.note_all(at("2027-01-12 06:30"), seen)
    assert [(e["day"], e["made"], e["model"]) for e in first] == [(TEXT, TEN, "combined"), (TEXT, EVENING, "combined")] and waits is None  # the forecast of 06:00 may be public until 10:00
    later, _ = pc.note_all(at("2027-01-12 10:00"), seen)
    assert [(e["made"], e["model"]) for e in later] == [(SIX, "combined")] and pc.note_all(at("2027-01-12 12:00"), seen) == ([], None)
    lines = bronze.read_jsonl(pc.record_path())
    assert [e["made"] for _, e in lines] == [TEN, EVENING, SIX] and all(e["previous_line_sha256"] == live.sha(raw) for (raw, _), (_, e) in zip(lines, lines[1:]))
    for _, e in lines:
        assert set(e) == {"day", "made", "model", "branch", "file", "file_sha256", "record_sha256", "decided_at", "previous_line_sha256"}  # no reason: nothing stood in
        assert e["branch"] == "public-forecast-combined" and e["file_sha256"] == live.sha((pc.home() / e["file"]).read_bytes())
        assert e["record_sha256"] == combined_run.saved(DAY, e["made"])[1]["forecast_sha256"]


def test_when_the_frozen_model_stood_in_the_list_says_why_and_names_its_published_file(from_the_day):
    chain()
    pc.publish_all(at("2027-01-12 06:25"))
    late = seen_at(**(IN_TIME | {"h21": "2027-01-12T05:00:01Z"}))  # the evening forecast's line came one second after midnight in New York
    new, waits = pc.note_all(at("2027-01-12 00:30"), late)
    assert [(e["made"], e["model"]) for e in new] == [(TEN, "combined")] and "why" not in new[0]  # each hour by itself
    assert waits == f"{TEXT}, 21:00: the forecast of record is not published yet"  # the frozen model's evening forecast is not on its branch yet
    pf.publish_all(at("2027-01-12 00:40"))
    (evening,), _ = pc.note_all(at("2027-01-12 00:45"), late)
    assert (evening["model"], evening["why"], evening["branch"], evening["file"]) == ("frozen", "its line reached GitHub too late", "public-forecast", f"days/{TEXT}.21.json")
    assert evening["file_sha256"] == live.sha((pf.home() / "days" / f"{TEXT}.21.json").read_bytes()) and evening["record_sha256"] == combined_run.frozen(DAY, EVENING)[1]["forecast_sha256"]
    assert evening["previous_line_sha256"] == live.sha(bronze.read_jsonl(pc.record_path())[0][0])


def test_a_frozen_forecast_that_was_never_published_is_named_without_a_file(from_the_day):
    chain()
    never = seen_at(h21=IN_TIME["h21"])
    assert pc.note_all(at("2027-01-12 05:59"), never)[0] == []
    new, _ = pc.note_all(at("2027-01-12 06:00"), never)  # six hours after the day began
    assert (new[0]["model"], new[0]["why"], new[0]["branch"], new[0]["file"], new[0]["file_sha256"]) == ("frozen", "its line never reached GitHub", None, None, None)
    assert new[0]["record_sha256"] == combined_run.frozen(DAY, TEN)[1]["forecast_sha256"]


def test_while_github_cannot_be_asked_nothing_is_noted_and_the_order_is_kept(from_the_day):
    chain()
    pc.publish_all(at("2027-01-12 06:25"))
    new, waits = pc.note_all(at("2027-01-12 10:30"), ({}, "GitHub's list of the pushes could not be read"))
    assert new == [] and waits == f"{TEXT}, 10:00: GitHub's list of the pushes could not be read" and not pc.record_path().exists()
    assert [e["made"] for e in pc.note_all(at("2027-01-12 10:35"), seen_at(**IN_TIME))[0]] == [TEN, EVENING, SIX]


def test_no_line_is_written_for_a_day_before_the_test(ready):  # noqa: F811
    assert pc.FIRST == pd.Timestamp("2027-01-01") and pc.due(at("2026-12-31 23:00")()) == []
    assert pc.due(at("2027-01-01 00:00")()) == [("2027-01-01", TEN), ("2027-01-01", EVENING)]
    assert pc.due(at("2027-01-02 10:00")()) == [("2027-01-01", TEN), ("2027-01-01", EVENING), ("2027-01-01", SIX), ("2027-01-02", TEN), ("2027-01-02", EVENING), ("2027-01-02", SIX)]


def test_they_go_to_their_own_branch_where_the_lists_only_grow(place, monkeypatch):  # noqa: F811
    here, there = place
    monkeypatch.setattr(bronze, "ROOT", here)
    (here / ".gitignore").write_bytes(b"data/public_combined/\ndata/public/\n")
    git(here, "add", ".gitignore")
    git(here, "commit", "--quiet", "-m", "ignore the published files")
    git(here, "push", "--quiet", "origin", "main")
    main = git(there, "rev-parse", "main")
    (pc.home() / "days").mkdir(parents=True)
    (pc.home() / "days" / "2027-01-01.10.json").write_bytes(b'{"day":"2027-01-01"}\n')
    pc.ledger_path().write_bytes(b'{"day":"2027-01-01","made":"10:00"}\n')
    (pc.home() / "latest.json").write_bytes(b'{"forecasts":[]}\n')
    assert pc.upload(here) == "branch public-forecast-combined started, 1 forecast uploaded"
    assert git(there, "ls-tree", "-r", "--name-only", "public-forecast-combined").split() == ["README.md", "days/2027-01-01.10.json", "latest.json", "ledger.jsonl"]
    pc.record_path().write_bytes(b'{"day":"2027-01-01","made":"10:00","model":"combined"}\n')
    assert pc.upload(here) == "the lists uploaded" and pc.upload(here) is None
    with pc.record_path().open("ab") as f:
        f.write(b'{"day":"2027-01-01","made":"21:00","model":"frozen"}\n')
    assert pc.upload(here) == "the lists uploaded" and len(git(there, "show", "public-forecast-combined:record.jsonl").splitlines()) == 2
    assert "the one of record" in git(there, "show", "public-forecast-combined:README.md") and git(there, "rev-parse", "main") == main
    pc.record_path().write_bytes(b'{"day":"2027-01-01","made":"10:00","model":"frozen"}\n')  # a line that was public is changed
    with pytest.raises(RuntimeError, match="record.jsonl here is not the uploaded one"):
        pc.upload(here)


def test_the_nightly_check_makes_the_combined_forecasts_again_too(ready):  # noqa: F811
    import made_again
    chain()
    out = made_again.check()["combined forecast"]
    assert out["days made again"] == 3 and out["largest difference from the saved forecast, MW"] <= 0.01
    assert out["days that differ by more than 0.01 MW"] == [] and out["days with a file that cannot be read"] == {}
    path = combined_run.file_of(TEXT, EVENING)
    path.write_bytes(path.read_bytes().replace(b"\n", b"\n ", 1))  # the saved file is no longer the one its line names
    lost = made_again.check()["combined forecast"]
    assert lost["days made again"] == 1 and len(lost["days with a file that cannot be read"]) == 2  # the forecast of 06:00 started from it
