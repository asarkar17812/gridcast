"""Time-stamps of the records: only a checksum leaves this computer, a stamp is kept once, and nothing of the forecasts is touched."""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest
import requests

from gridcast import evening_run, live, noon_run, today_run
from gridcast.ingestion import bronze
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import time_stamps as ts  # noqa: E402
from test_upload import git, git_calls, place  # noqa: E402, F401


def reply_for(checksum: str, time: str = "20270101154500Z", status: int = 0) -> bytes:
    """An authority's reply in the shape RFC 3161 gives it, cut down to what is read here: the status, and in the stamp the
    checksum followed by a serial number and the time."""
    stamp = bytes.fromhex(checksum) + b"\x02\x01\x07" + b"\x18" + bytes([len(time)]) + time.encode()
    body = b"\x30\x03\x02\x01" + bytes([status]) + b"\x04" + bytes([len(stamp)]) + stamp
    return b"\x30" + bytes([len(body)]) + body


@pytest.fixture
def records(tmp_path, monkeypatch):
    """A computer with a daily, an evening and a same-day record, and authorities that answer at once."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    live.OUT.mkdir()
    for path, days in ((live.OUT / "ledger.jsonl", ("2027-01-01", "2027-01-02")), (evening_run.ledger_path(), ("2027-01-02",)), (today_run.ledger_path(), ("2027-01-02",))):
        for day in days:
            bronze.append_jsonl(path, {"day": day, "forecast_sha256": live.sha(day.encode())})
    asked = []
    clock = {"time": "20270101154500Z"}

    def get(url, checksum):
        asked.append((url, checksum))
        return reply_for(checksum, clock["time"])

    return tmp_path, asked, clock, get


def at(text):
    return lambda: pd.Timestamp(text, tz=EASTERN)


def test_only_the_checksum_is_sent(monkeypatch):
    sent = []

    class Answer:
        content = b"signed"

        def raise_for_status(self):
            pass

    monkeypatch.setattr(requests, "post", lambda url, **how: sent.append((url, how)) or Answer())
    checksum = live.sha(b"a line of a record")
    assert ts.ask("http://authority.example", checksum) == b"signed"
    url, how = sent[0]
    assert how["data"] == bytes.fromhex("30390201013031300d060960864801650304020105000420") + bytes.fromhex(checksum) + bytes.fromhex("0101ff") and len(how["data"]) == 59
    assert set(how) == {"data", "headers", "timeout"} and how["headers"]["Content-Type"] == "application/timestamp-query" and "?" not in url


def test_a_reply_is_read_only_if_it_is_a_granted_stamp_of_this_checksum():
    checksum = live.sha(b"line")
    assert ts.time_in(reply_for(checksum), checksum) == pd.Timestamp("2027-01-01 15:45", tz="UTC")
    assert ts.time_in(reply_for(checksum, "20270101154500.518Z"), checksum) == pd.Timestamp("2027-01-01 15:45:00.518", tz="UTC")
    assert ts.time_in(reply_for(checksum, status=1), checksum) == pd.Timestamp("2027-01-01 15:45", tz="UTC")  # granted with changes
    for wrong, why in ((reply_for(checksum, status=2), "did not grant"), (reply_for(live.sha(b"other")), "not about this checksum"), (reply_for(checksum)[:-5], "did not grant|cannot be read"),
                       (b"<html>busy</html>", "did not grant|cannot be read"), (b"", "cannot be read")):
        with pytest.raises(ValueError, match=why):
            ts.time_in(wrong, checksum)


def test_the_newest_line_of_each_record_is_stamped_once_by_each_authority(records):
    folder, asked, clock, get = records
    new, problems = ts.stamp_all(get, at("2027-01-01 10:45"))
    newest = live.sha(bronze.read_jsonl(live.OUT / "ledger.jsonl")[-1][0])
    assert problems == [] and len(new) == 6 and {s["record"] for s in new} == {"daily", "evening", "today"}  # no score record and no rules yet: nothing to stamp there
    mine = [s for s in new if s["record"] == "daily"]
    assert [s["authority"] for s in mine] == ["digicert", "sectigo"] and all(s["line_sha256"] == newest and s["day"] == "2027-01-02" and s["time"] == "2027-01-01T15:45:00+00:00" for s in mine)
    assert (ts.home() / "daily" / f"{newest}.digicert.tsr").read_bytes() == reply_for(newest) and ts.stamps() == new
    assert {url for url, _ in asked} == set(ts.AUTHORITIES.values()) and len(asked) == 6
    assert ts.stamp_all(get) == ([], []) and len(asked) == 6  # a line is not stamped twice
    bronze.append_jsonl(live.OUT / "ledger.jsonl", {"day": "2027-01-03"})
    new, _ = ts.stamp_all(get)
    assert [s["day"] for s in new] == ["2027-01-03", "2027-01-03"] and len(ts.stamps()) == 8


def test_trouble_with_one_authority_does_not_cost_the_other_and_is_made_good_later(records):
    folder, asked, clock, get = records

    def half(url, checksum):
        if "digicert" in url:
            raise requests.ConnectionError("no answer")
        return get(url, checksum)

    new, problems = ts.stamp_all(half)
    assert {s["authority"] for s in new} == {"sectigo"} and len(new) == 3 and len(problems) == 3 and problems[0].startswith("daily, digicert: ConnectionError")
    new, problems = ts.stamp_all(lambda url, checksum: b"<html>busy</html>")  # an answer that is no stamp is not kept
    assert new == [] and len(problems) == 3 and not list(ts.home().rglob("*digicert*"))
    new, problems = ts.stamp_all(get)
    assert {s["authority"] for s in new} == {"digicert"} and problems == [] and len(ts.stamps()) == 6


def test_the_combined_record_has_three_forecasts_a_day_each_stamped_by_its_own_time(records):
    from gridcast import combined_run
    folder, _, clock, get = records
    for made in ("10:00", "21:00"):
        bronze.append_jsonl(combined_run.ledger_path(), {"day": "2027-01-02", "made": made})
    ts.stamp_all(get)  # 1 January, 10:45 in New York
    bronze.append_jsonl(combined_run.ledger_path(), {"day": "2027-01-02", "made": "06:00"})
    bronze.append_jsonl(combined_run.ledger_path(), {"day": "2027-01-03", "made": "10:00"})
    clock["time"] = "20270102123000Z"  # 07:30 in New York on 2 January: too late for that day's forecast of 06:00, in time for the next day's of 10:00
    ts.stamp_all(get)
    combined = ts.check()["records"]["combined"]
    assert combined["lines"] == 4 and combined["days stamped in time"] == ["2027-01-02 of 10:00", "2027-01-02 of 21:00", "2027-01-03 of 10:00"]
    assert combined["days not stamped in time"] == ["2027-01-02 of 06:00"]


def test_it_touches_nothing_but_its_own_folder(records):
    folder, _, _, get = records
    before = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
    ts.stamp_all(get)
    after = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
    assert all(after[name] == data for name, data in before.items()) and all(name.startswith("data/stamps/") for name in set(after) - set(before))


def test_the_check_says_which_days_were_stamped_in_time(records):
    folder, _, clock, get = records
    ts.stamp_all(get)  # 1 January, 10:45 in New York: before 2 January begins, and before 07:00 on the 2nd
    out = ts.check()
    assert out["stamps"] == 6 and out["stamps that cannot be read again"] == []
    daily = out["records"]["daily"]
    assert daily["lines"] == 2 and daily["lines with a stamp of their own"] == 1 and daily["days stamped in time"] == ["2027-01-02"]
    assert daily["days not stamped in time"] == ["2027-01-01"]  # its day had begun: a later line's stamp dates it, but not before midnight
    assert out["records"]["evening"]["days stamped in time"] == ["2027-01-02"] and out["records"]["today"]["days stamped in time"] == ["2027-01-02"]
    bronze.append_jsonl(today_run.ledger_path(), {"day": "2027-01-03"})
    bronze.append_jsonl(evening_run.ledger_path(), {"day": "2027-01-03"})
    clock["time"] = "20270103113000Z"  # 06:30 in New York on 3 January: in time for the same-day forecast, too late for the evening forecast
    ts.stamp_all(get)
    out = ts.check()
    assert out["records"]["today"]["days stamped in time"] == ["2027-01-02", "2027-01-03"] and out["records"]["evening"]["days not stamped in time"] == ["2027-01-03"]
    bronze.append_jsonl(noon_run.ledger_path(), {"day": "2027-01-03", "missing": []})
    clock["time"] = "20270103175000Z"  # 12:50 in New York: before 13:00, from where the noon forecast is judged
    ts.stamp_all(get)
    bronze.append_jsonl(noon_run.ledger_path(), {"day": "2027-01-04", "missing": []})
    clock["time"] = "20270104180500Z"  # 13:05
    ts.stamp_all(get)
    noons = ts.check()["records"]["noon"]
    assert noons["days stamped in time"] == ["2027-01-03"] and noons["days not stamped in time"] == ["2027-01-04"]
    next((ts.home() / "today").glob("*.tsr")).write_bytes(b"damaged")
    assert len(ts.check()["stamps that cannot be read again"]) == 1


def test_the_rules_get_a_line_of_checksums_and_a_change_shows(records, monkeypatch):
    folder, _, _, get = records
    monkeypatch.setattr(ts, "RULES", ("forecasts/README.md", "scripts/score.py"))
    (folder / "scripts").mkdir()
    (folder / "forecasts" / "README.md").write_bytes(b"The rules.\r\n")
    (folder / "scripts" / "score.py").write_bytes(b"x = 1\n")
    assert ts.rules_changed() is None
    first = ts.snapshot(at("2026-12-30 20:00"))
    assert first["files"] == {"forecasts/README.md": live.sha(b"The rules.\n"), "scripts/score.py": live.sha(b"x = 1\n")} and first["previous_line_sha256"] is None  # line endings do not count
    assert ts.snapshot() is None and ts.rules_changed() == []
    (folder / "forecasts" / "README.md").write_bytes(b"The rules.\nA repair, with its date.\n")
    assert ts.rules_changed() == ["forecasts/README.md"]
    second = ts.snapshot(at("2027-02-01 09:00"))
    lines = bronze.read_jsonl(live.OUT / "rules.jsonl")
    assert len(lines) == 2 and second["previous_line_sha256"] == live.sha(lines[0][0]) and ts.rules_changed() == []
    new, _ = ts.stamp_all(get)
    assert [s["day"] for s in new if s["record"] == "rules"] == [second["taken_at"]] * 2  # the newest line of the rules is stamped like any record's


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not all((ROOT / name).exists() for name in (*ts.RULES, "forecasts/rules.jsonl")), reason="only part of the project is here, as in the container")
def test_the_list_of_the_rules_is_up_to_date():
    """After a change to the rules of the 2027 test or to the code that applies them: python scripts/time_stamps.py --rules"""
    lines = bronze.read_jsonl(ROOT / "forecasts" / "rules.jsonl")
    now = {name: live.sha((ROOT / name).read_bytes().replace(b"\r\n", b"\n")) for name in ts.RULES}
    assert sorted(name for name in ts.RULES if lines[-1][1]["files"].get(name) != now[name]) == []
    assert all(entry["previous_line_sha256"] == (live.sha(lines[i - 1][0]) if i else None) for i, (_, entry) in enumerate(lines))  # no line was changed or taken out


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_stamps_go_to_their_own_branch_and_nothing_there_is_replaced(place, monkeypatch, git_calls):  # noqa: F811
    here, there = place
    monkeypatch.setattr(bronze, "ROOT", here)
    monkeypatch.setattr(live, "OUT", here / "forecasts")
    (here / ".gitignore").write_bytes(b"forecasts/*.csv\ndata/stamps/\n")
    (here / "forecasts" / "ledger.jsonl").write_bytes(b'{"day": "2027-01-02"}\n')
    git(here, "commit", "--quiet", "-am", "the stamps' folder is private, and the record has a line")
    git(here, "push", "--quiet", "origin", "main")
    main = git(there, "rev-parse", "main")
    assert ts.upload(here) == "branch time-stamps started" and git(there, "ls-tree", "-r", "--name-only", "time-stamps").split() == ["README.md"]
    assert ts.upload(here) is None
    get = lambda url, checksum: reply_for(checksum)  # noqa: E731
    ts.stamp_all(get)
    assert ts.upload(here) == "2 stamps uploaded" and ts.upload(here) is None
    names = git(there, "ls-tree", "-r", "--name-only", "time-stamps").split()
    assert len(names) == 4 and "stamps.jsonl" in names and sum(n.startswith("daily/") and n.endswith(".tsr") for n in names) == 2
    listed = [json.loads(line) for line in git(there, "show", "time-stamps:stamps.jsonl").splitlines()]
    assert listed == ts.stamps() and git(there, "rev-list", "--count", "time-stamps") == "2"
    with (here / "forecasts" / "ledger.jsonl").open("ab") as f:
        f.write(b'{"day": "2027-01-03"}\n')
    git(here, "commit", "--quiet", "-am", "the daily run added a line")
    git(here, "push", "--quiet", "origin", "main")
    main = git(there, "rev-parse", "main")
    ts.stamp_all(get)
    git_calls.clear()
    assert ts.upload(here) == "2 stamps uploaded" and len(git(there, "ls-tree", "-r", "--name-only", "time-stamps").split()) == 6
    assert git_calls.count("hash-object") == 3  # the two new stamps and the longer list: by the end of a year ten thousand stamps are kept
    next((ts.home() / "daily").glob("*.tsr")).write_bytes(b"another reply")  # a kept stamp is never replaced on the branch
    with pytest.raises(RuntimeError, match="is not the uploaded one"):
        ts.upload(here)
    assert git(there, "rev-parse", "main") == main == git(here, "rev-parse", "main") and git(here, "status", "--porcelain") == "" and git(here, "branch", "--list", "time-stamps") == ""
