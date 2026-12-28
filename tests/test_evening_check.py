"""The check that runs on GitHub every evening. It must notice a lost day, and must not cry wolf."""
import datetime as dt
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from gridcast import arrival, live
from gridcast.ingestion import bronze

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "evening_check.py"
FROZEN = json.loads((ROOT / "forecasts" / "frozen.json").read_text(encoding="utf-8"))


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load("evening_check")


def at(text):
    return pd.Timestamp(text, tz="America/New_York").to_pydatetime()


def line(day, name, previous=None, **changes):
    code = {s: live.sha(json.dumps(FROZEN[s], sort_keys=True).encode()) for s in (name, "timing")}
    e = {"day": day, "set": name, "made_at": f"{pd.Timestamp(day) - pd.Timedelta(days=1):%Y-%m-%d}T09:31:07-05:00", "by_10am": True, "missing_inputs": [], "methods": [],
         "frozen_code": True, "model_code_sha256": code[name], "timing_code_sha256": code["timing"], "forecast_sha256": "", "versions": FROZEN["versions"]} | changes
    return json.dumps(e | {"previous_line_sha256": live.sha(previous) if previous else None}).encode()


def ledger(*entries):
    """Lines that fit each other. Each entry: day, set, and what is wrong with it."""
    out = []
    for day, name, changes in entries:
        out.append(line(day, name, out[-1] if out else None, **changes))
    return b"".join(x + b"\n" for x in out)


BOTH = ("2027-02-10", "main", {}), ("2027-02-10", "filter", {})


def schedule():
    """Hour and minute of every run that the workflow asks GitHub for, in New York time."""
    text = (ROOT / ".github" / "workflows" / "evening_check.yml").read_text(encoding="utf-8")
    times = re.findall(r'cron: "(\d+) (\d+) \* \* \*", timezone: America/New_York', text)
    assert len(times) == text.count("cron:")
    return [(int(h), int(m)) for m, h in times]


@pytest.mark.parametrize("now, day", [
    ("2027-02-09 10:59", "2027-02-09"), ("2027-02-09 11:00", "2027-02-10"), ("2027-02-09 23:59", "2027-02-10"),
    ("2027-02-10 00:40", "2027-02-10"),  # started hours late: the day that has begun, and no false alarm for the next
    ("2027-03-13 18:23", "2027-03-14"), ("2027-03-14 18:23", "2027-03-15"), ("2027-11-06 22:23", "2027-11-07"), ("2027-11-07 18:23", "2027-11-08"),
    ("2027-12-31 18:23", "2028-01-01"),
])
def test_which_day_is_due(now, day):
    assert f"{check.due(at(now))}" == day == f"{check.due(at(now).astimezone(dt.timezone.utc))}"


def test_a_complete_day_passes_and_a_missing_one_does_not(tmp_path, capsys):
    path = tmp_path / "ledger.jsonl"
    path.write_bytes(ledger(*BOTH))
    assert check.main(["--ledger", str(path)], at("2027-02-09 18:23")) == 0
    said = capsys.readouterr().out
    assert "::error" not in said and "both on record" in said
    assert check.main(["--ledger", str(path)], at("2027-02-10 18:23")) == 1
    said = capsys.readouterr().out
    assert said.count("::error") == 2 and "no main forecast for 2027-02-11" in said and "until midnight" in said
    assert check.main(["--ledger", str(path)], at("2027-02-11 01:00")) == 1 and "nothing can be made good" in capsys.readouterr().out
    assert check.main(["--ledger", str(path)], at("2027-02-10 00:40")) == 0  # a run that started after midnight says what it cannot know
    said = capsys.readouterr().out
    assert "cannot tell whether they were in time" in said and "on record" not in said


def test_the_advice_fits_the_trouble(tmp_path, capsys):
    path = tmp_path / "ledger.jsonl"
    path.write_bytes(ledger(("2027-02-10", "main", {"frozen_code": False}), BOTH[1]))
    check.main(["--ledger", str(path)], at("2027-02-09 18:23"))
    said = capsys.readouterr().out
    assert "changes nothing" in said and "forecast_tomorrow.py" not in said  # it would find the file and do nothing
    path.write_bytes(ledger(BOTH[0]))
    check.main(["--ledger", str(path)], at("2027-02-09 18:23"))
    said = capsys.readouterr().out
    assert "changes nothing" not in said and "forecast_tomorrow.py --upload-ledger" in said


@pytest.mark.parametrize("time, words", [("11:23", "again at 13:00, 17:00, 21:00, 22:05, 22:50, 23:40."), ("21:58", "again at 22:05, 22:50, 23:40."), ("22:50", "again at 23:40."), ("23:41", "look now")])
def test_the_advice_names_only_tries_that_are_still_to_come(time, words, tmp_path, capsys):
    path = tmp_path / "ledger.jsonl"
    path.write_bytes(ledger())
    assert check.main(["--ledger", str(path)], at(f"2027-02-09 {time}")) == 1
    assert words in capsys.readouterr().out


def test_the_later_tries_are_those_of_the_daily_task():
    page = (ROOT / "docs" / "daily_run.md").read_text(encoding="utf-8")
    command = page[:page.index("-TaskName 'Gridcast daily load forecast' -Action")]
    times = re.findall(r"'(\d+:\d+)'", command[command.rindex("$times = "):command.rindex(" | ForEach-Object")])
    assert tuple(t for t in times if int(t.split(":")[0]) >= check.DUE) == check.LATER


@pytest.mark.parametrize("season", ["2027-02-09", "2027-07-09"])
def test_a_missing_day_is_reported_even_if_the_schedule_is_read_as_another_time_zone(season, tmp_path, capsys):
    """If GitHub took the times as UTC, the earlier checks would ask for today, but the later ones must still ring."""
    path, day = tmp_path / "ledger.jsonl", pd.Timestamp(season)
    path.write_bytes(ledger(*[(season, s, {"made_at": f"{day - pd.Timedelta(days=1):%Y-%m-%d}T09:31:07-05:00"}) for s in ("main", "filter")]))
    for zone, silent in (("America/New_York", 0), ("UTC", 5 if season == "2027-02-09" else 4)):
        seen = [check.main(["--ledger", str(path)], pd.Timestamp(f"{season} {h}:{m}", tz=zone).to_pydatetime()) for h, m in schedule()]
        assert seen == [0] * silent + [1] * (len(seen) - silent)


def test_each_set_is_missed_by_itself():
    for there, missing in ((BOTH[0], "no filter"), (BOTH[1], "no main")):
        found = check.problems(ledger(there), FROZEN, dt.date(2027, 2, 10))
        assert len(found) == 1 and found[0].startswith(missing)


WRONG = {
    "made with changed code": [{"frozen_code": False}, {"model_code_sha256": "0" * 64}, {"timing_code_sha256": "0" * 64}],
    "no checksum of the code": [{"model_code_sha256": None}, {"timing_code_sha256": None}],
    "made with other package versions": [{"versions": FROZEN["versions"] | {"numpy": "2.3.0"}}],
    "made after the day began": [{"made_at": "2027-02-10T00:00:00-05:00"}],
}


@pytest.mark.parametrize("reason, changes", [(r, c) for r, some in WRONG.items() for c in some])
def test_a_forecast_that_would_not_count_is_reported_as_the_official_report_does(reason, changes, tmp_path, monkeypatch):
    text = ledger(("2027-02-10", "main", changes), BOTH[1])
    found = check.problems(text, FROZEN, dt.date(2027, 2, 10))
    assert len(found) == 1 and "main" in found[0] and reason in found[0]
    # one good line afterwards is enough, here and there
    again = ledger(("2027-02-10", "main", changes), BOTH[1], BOTH[0])
    assert check.problems(again, FROZEN, dt.date(2027, 2, 10)) == []
    assert official(text, tmp_path, monkeypatch) == {"filter"} and official(again, tmp_path, monkeypatch) == {"main", "filter"}


def official(text, folder, monkeypatch):
    """The sets of 10 February 2027 that count by scripts/live_report.py, in a public copy of the ledger."""
    class OnTime:
        problem, unreadable = None, []
        before = staticmethod(lambda line, moment: True)
        only_saved = staticmethod(lambda line, moment: False)

    monkeypatch.setattr(live, "OUT", folder)
    monkeypatch.setattr(arrival, "Record", OnTime)
    shutil.copy(ROOT / "forecasts" / "frozen.json", folder)
    (folder / "ledger.jsonl").write_bytes(text)
    t = load("live_report").check()
    return set(t[t["does not count"] == ""]["set"])


def test_a_line_that_the_next_one_does_not_fit_is_reported(tmp_path, monkeypatch):
    main, filter_ = ledger(*BOTH).splitlines()
    text = main.replace(b'"by_10am": true', b'"by_10am": false') + b"\n" + filter_ + b"\n"
    assert check.problems(text, FROZEN, dt.date(2027, 2, 10)) == ["the main forecast for 2027-02-10 would not count: the line after it does not fit it"]
    assert official(text, tmp_path, monkeypatch) == {"filter"}


def test_a_ledger_without_its_beginning_is_reported(tmp_path, monkeypatch):
    text = b"\n".join(ledger(("2027-02-09", "main", {}), *BOTH).splitlines()[1:]) + b"\n"
    assert check.problems(text, FROZEN, dt.date(2027, 2, 10)) == ["the main forecast for 2027-02-10 would not count: ledger lines before it were removed"]
    assert official(text, tmp_path, monkeypatch) == {"filter"}


def test_a_line_that_was_cut_off_is_skipped():
    assert check.problems(ledger(*BOTH) + b'{"day": "2027-02-10", "se', FROZEN, dt.date(2027, 2, 10)) == []


def test_the_real_ledger_passes_for_its_newest_day():
    text = (ROOT / "forecasts" / "ledger.jsonl").read_bytes()
    newest = max(e["day"] for _, e in bronze.read_jsonl(ROOT / "forecasts" / "ledger.jsonl"))
    assert check.problems(text, FROZEN, dt.date.fromisoformat(newest)) == []


def test_it_needs_nothing_but_python(tmp_path):
    """As on GitHub: no package installed, only the two folders that the workflow checks out."""
    for folder in ("scripts", "forecasts"):
        (tmp_path / folder).mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts")
    shutil.copy(ROOT / "forecasts" / "frozen.json", tmp_path / "forecasts")
    (tmp_path / "forecasts" / "ledger.jsonl").write_bytes(b"")
    blocked = "import sys; sys.modules.update(dict.fromkeys(['pandas', 'numpy', 'requests', 'gridcast'])); import runpy; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
    r = subprocess.run([sys.executable, "-c", blocked, str(tmp_path / "scripts" / SCRIPT.name)], capture_output=True, text=True)
    assert r.returncode == 1 and r.stdout.count("::error") == 2, r.stderr


def test_the_workflow_runs_this_script_from_the_check_hour_on():
    text = (ROOT / ".github" / "workflows" / "evening_check.yml").read_text(encoding="utf-8")
    assert [h for h, _ in schedule()] == list(range(check.DUE, 23)) and all(m for _, m in schedule())  # GitHub is busiest on the hour
    assert "run: python3 scripts/evening_check.py" in text and "contents: read" in text
