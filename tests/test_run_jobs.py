"""The programs that run where a computer is started for each group of jobs: the order, the copy to a bucket, and the alarm."""
import hashlib
import importlib.util
import json
import os
import sys
import types
from pathlib import Path

import pandas as pd
import pytest

from gridcast import live
from gridcast.ingestion import bronze

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- the order ----


@pytest.fixture
def jobs(monkeypatch, tmp_path):
    """The real program, with stand-ins for the programs it runs: they note how they were started and end with the code asked for."""
    module = load("run_jobs")
    (tmp_path / "scripts").mkdir()
    monkeypatch.setattr(module, "ROOT", tmp_path)
    for name in {step.split()[0] for step in [*module.STEPS, "to_amazon"]}:
        (tmp_path / "scripts" / f"{name}.py").write_text(
            "import json, os, pathlib, sys, time\n"
            f"with open('ran.jsonl', 'a') as f: f.write(json.dumps(['{name}', *sys.argv[1:]]) + '\\n')\n"
            f"code = json.loads(os.environ['CODES']).get('{name}', 0)\n"
            f"print('{name} says', code, flush=True)\n"
            "if code == 'hang': time.sleep(60)\n"
            f"if '{name}' == 'to_amazon' and '--alarm' in sys.argv: pathlib.Path('mail.txt').write_text(sys.stdin.read())\n"
            "sys.exit(code)\n")
    monkeypatch.setenv("CODES", "{}")
    module.ran = lambda: [json.loads(line) for line in (tmp_path / "ran.jsonl").read_text().splitlines()]
    return module


def test_every_program_exists_and_every_group_names_only_known_ones(capsys):
    module = load("run_jobs")
    assert all((SCRIPTS / f"{name}.py").exists() for name in [*module.STEPS, "to_amazon"])
    assert {name for programs in module.JOBS.values() for name in programs} == set(module.STEPS)
    assert module.main(["--list"]) == 0 and "forecast_tomorrow, mix_forecast" in capsys.readouterr().out


def test_every_option_is_one_the_program_knows():
    module = load("run_jobs")
    for name, (options, folder, _, _) in module.STEPS.items():
        text = (SCRIPTS / f"{name}.py").read_text(encoding="utf-8")
        assert all(f'"{option}"' in text for option in [*options, *(["--copy-to"] if folder else [])] if option.startswith("--")), name


def test_the_programs_run_in_order_each_with_its_own_copy(jobs, tmp_path):
    assert jobs.main(["morning", "--copy-to", str(tmp_path / "copy"), "--bucket", "private/mine"]) == 0
    ran = jobs.ran()
    assert [r[0] for r in ran] == ["forecast_tomorrow", "mix_forecast", "combined_forecast", "public_forecast", "public_combined", "time_stamps", "to_amazon"]
    assert ran[0][1:] == ["--official", "--upload-ledger", "--copy-to", str(tmp_path / "copy" / "forecasts")] and ran[-1][1:] == ["--bucket", "private/mine"]


def test_a_failure_holds_up_only_what_needs_it(jobs, monkeypatch, capsys):
    monkeypatch.setenv("CODES", '{"forecast_tomorrow": 1, "time_stamps": 2}')
    assert jobs.main(["morning"]) == 1
    assert [r[0] for r in jobs.ran()] == ["forecast_tomorrow", "combined_forecast", "public_forecast", "public_combined", "time_stamps"] and "mix_forecast left out" in capsys.readouterr().out


def test_a_forecast_that_was_only_not_uploaded_still_gives_a_mix(jobs, monkeypatch):
    monkeypatch.setenv("CODES", '{"forecast_tomorrow": 2}')
    assert jobs.main(["morning"]) == 2 and "mix_forecast" in [r[0] for r in jobs.ran()]


def test_a_program_that_hangs_is_stopped(jobs, monkeypatch, capsys):
    monkeypatch.setenv("CODES", '{"forecast_tomorrow": "hang"}')
    options, folder, _, needs = jobs.STEPS["forecast_tomorrow"]
    monkeypatch.setitem(jobs.STEPS, "forecast_tomorrow", (options, folder, 0.05, needs))
    assert jobs.main(["morning"]) == jobs.STOPPED
    assert [r[0] for r in jobs.ran()] == ["forecast_tomorrow", "combined_forecast", "public_forecast", "public_combined", "time_stamps"]
    said = capsys.readouterr().out
    assert "forecast_tomorrow says hang" in said and "took too long" in said


def test_a_missing_python_is_a_failure_and_not_a_crash(jobs, monkeypatch):
    monkeypatch.setenv("GRIDCAST_MIX_PYTHON", "/no/such/python")
    assert jobs.main(["morning"]) == 1 and [r[0] for r in jobs.ran()] == ["forecast_tomorrow", "combined_forecast", "public_forecast", "public_combined", "time_stamps"]


def test_forecasts_are_made_again_once_a_night_and_a_difference_sends_the_alarm(jobs, monkeypatch, tmp_path):
    assert jobs.main(["again", "--alarm", "topic"]) == 0 and not (tmp_path / "mail.txt").exists()
    assert jobs.ran() == [["remake_days", "--newest", "3"], ["made_again"]] and [job for job, programs in jobs.JOBS.items() if "made_again" in programs] == ["again"]
    monkeypatch.setenv("CODES", '{"made_again": 1}')
    assert jobs.main(["again", "--alarm", "topic"]) == 1 and "made_again says 1" in (tmp_path / "mail.txt").read_text()


def test_the_combined_forecasts_are_published_after_the_frozen_ones_and_stamped_the_same_day():
    module = load("run_jobs")
    for job, programs in module.JOBS.items():
        if "combined_forecast" in programs:
            order = [programs.index(name) for name in ("combined_forecast", "public_forecast", "public_combined", "time_stamps")]
            assert order == sorted(order), job


def test_the_alarm_is_sent_only_when_the_check_finds_something(jobs, monkeypatch, tmp_path):
    assert jobs.main(["check", "--alarm", "topic"]) == 0 and not (tmp_path / "mail.txt").exists()
    monkeypatch.setenv("CODES", '{"check_records": 1}')
    assert jobs.main(["check", "--alarm", "topic"]) == 1 and "check_records says 1" in (tmp_path / "mail.txt").read_text()


# ---- the bucket ----


class Bucket:
    """What to_amazon.py uses of Amazon's storage, kept in memory. It refuses a file whose checksum doesn't fit, as Amazon does."""

    def __init__(self):
        self.objects, self.clock = {}, 0.0

    def get_paginator(self, _):
        return types.SimpleNamespace(paginate=lambda Bucket, Prefix: [{"Contents": [{"Key": k, "Size": len(d), "LastModified": t} for k, (d, t, _) in self.objects.items() if k.startswith(Prefix)]}, {}])

    def put_object(self, Bucket, Key, Body, ChecksumSHA256):
        import base64

        assert base64.b64decode(ChecksumSHA256) == hashlib.sha256(Body).digest()
        self.objects[Key] = Body, pd.Timestamp.now(tz="UTC"), ChecksumSHA256

    def head_object(self, Bucket, Key, ChecksumMode):
        return {"ChecksumSHA256": self.objects[Key][2]}


@pytest.fixture
def amazon(monkeypatch):
    monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=lambda name: pytest.fail("no real Amazon in a test")))
    return load("to_amazon")


@pytest.fixture
def project(tmp_path):
    (tmp_path / "data" / "live").mkdir(parents=True)
    (tmp_path / "forecasts").mkdir()
    (tmp_path / "data" / "live" / "run.log").write_text("one\n")
    (tmp_path / "data" / "live" / "run.lock").write_text("")
    (tmp_path / "data" / "live" / "x.csv.part").write_text("half")
    (tmp_path / "forecasts" / "2027-02-10.main.csv").write_text("a,1\n")
    for path in tmp_path.rglob("*"):
        os.utime(path, (1, 1))
    return tmp_path


def test_only_new_and_changed_files_go_to_the_bucket(amazon, project):
    s3 = Bucket()
    assert amazon.copy(s3, "b", "mine", project) == (2, []) and set(s3.objects) == {"mine/data/live/run.log", "mine/forecasts/2027-02-10.main.csv"}
    assert amazon.copy(s3, "b", "mine", project) == (0, []) and amazon.check(s3, "b", "mine", project) == (2, [])
    with (project / "data" / "live" / "run.log").open("a") as f:
        f.write("two\n")
    assert amazon.copy(s3, "b", "mine", project) == (1, []) and s3.objects["mine/data/live/run.log"][0].split() == [b"one", b"two"]


def test_lost_and_silently_damaged_files_are_told(amazon, project):
    s3 = Bucket()
    amazon.copy(s3, "b", "mine", project)
    saved = project / "forecasts" / "2027-02-10.main.csv"
    saved.write_text("a,2\n")  # as long as before, and with the old time: a copy by size and time alone does not see it
    os.utime(saved, (1, 1))
    assert amazon.copy(s3, "b", "mine", project) == (0, []) and "differs" in amazon.check(s3, "b", "mine", project)[1][0]
    saved.unlink()
    assert "gone here" in amazon.copy(s3, "b", "mine", project)[1][0] and "mine/forecasts/2027-02-10.main.csv" in s3.objects


def test_one_file_that_cannot_be_sent_does_not_stop_the_others(amazon, project):
    s3 = Bucket()
    put = s3.put_object

    def fails_for_the_log(**k):
        if k["Key"].endswith("run.log"):
            raise RuntimeError("no connection")
        put(**k)

    s3.put_object = fails_for_the_log
    copied, problems = amazon.copy(s3, "b", "mine", project)
    assert copied == 1 and len(problems) == 1 and "no connection" in problems[0]


def test_an_alarm_says_what_to_do_and_the_page_it_names_has_that_part(amazon):
    sent = []
    amazon.alarm(types.SimpleNamespace(publish=lambda **k: sent.append(k)), "topic", "- daily: no main forecast for 2027-02-11")
    assert sent[0]["Message"].startswith("- daily: no main forecast") and "docs/amazon.md#if-an-e-mail-comes" in sent[0]["Message"]
    assert "\n## If an e-mail comes\n" in (SCRIPTS.parent / "docs" / "amazon.md").read_text(encoding="utf-8")


# ---- the look over all records ----


@pytest.fixture
def check(tmp_path, monkeypatch):
    """The real check on a small record, with a git whose GitHub has what ``there`` says."""
    module = load("check_records")
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    live.OUT.mkdir()
    ledger = live.OUT / "ledger.jsonl"
    module.there = {}

    class Git:
        def __init__(self, root):
            pass

        def line(self, command, *rest):
            if command == "ls-tree":
                return rest[-1] if module.there[rest[-2].split("/")[-1]] is not None else ""
            return "main" if command == "rev-parse" else "abc" if rest[-1].split("/")[-1] in module.there else ""

        def __call__(self, command, *rest):
            return module.there[rest[-1].split(":")[0].split("/")[-1]] if command == "cat-file" else b""

    monkeypatch.setattr(module, "Git", Git)

    def add(day, name="main"):
        text = f"{day},{name}\n".encode()
        live.file_of(day, name).write_bytes(text)
        lines = bronze.read_jsonl(ledger)
        bronze.append_jsonl(ledger, {"day": day, "set": name, "forecast_sha256": live.sha(text), "previous_line_sha256": live.sha(lines[-1][0]) if lines else None})
        module.there["main"] = ledger.read_bytes()

    module.add = add
    module.daily = lambda hour: module.look_at(module.records()["daily"], Git(None), pd.Timestamp(f"2027-02-10 {hour}:30", tz=live.EASTERN))
    for day in ("2027-02-10", "2027-02-11"):
        for name in live.SETS:
            add(day, name)
    return module


def test_a_whole_record_has_no_problem(check):
    assert check.daily(12) == [] and check.daily(9) == []


def test_a_missing_forecast_is_told_once_it_is_due(check):
    due = pd.Timestamp("2027-02-11 12:00", tz=live.EASTERN)
    found = check.look_at(check.records()["daily"], check.Git(None), due)
    assert found == [f"no {name} forecast for 2027-02-12" for name in live.SETS]
    assert check.look_at(check.records()["daily"], check.Git(None), due.replace(hour=9)) == []


def test_damage_and_a_missing_upload_are_told(check):
    live.file_of("2027-02-10", "main").write_text("other")
    live.file_of("2027-02-11", "main").unlink()
    assert sorted(check.daily(12)) == ["2027-02-10.main.csv is not the one its line names", "2027-02-11.main.csv is missing"]
    check.there["main"] = check.there["main"].splitlines(keepends=True)[0]
    assert "GitHub does not have the same lines" in check.daily(12)
    lines = (live.OUT / "ledger.jsonl").read_bytes().splitlines(keepends=True)
    (live.OUT / "ledger.jsonl").write_bytes(b"".join([lines[0], *lines[2:]]))
    assert any("does not fit" in text for text in check.daily(12))


def test_the_ledger_may_be_ahead_of_the_code_but_no_other_file_may_change(check):
    class Git(check.Git):
        changed = b" M forecasts/ledger.jsonl\n"

        def __call__(self, command, *rest):
            return self.changed if command == "status" else super().__call__(command, *rest)

    git = Git(None)
    assert check.code(git) == []
    git.changed += b" M src/gridcast/live.py\n"
    assert check.code(git) == ["changed here: src/gridcast/live.py"]


def test_a_published_file_must_be_the_one_its_line_names(check):
    record = check.records()["published forecasts"]
    (check.public_forecast.home() / "days").mkdir(parents=True)
    path = check.public_forecast.home() / "days" / "2027-02-10.10.json"
    path.write_bytes(b"{}\n")
    bronze.append_jsonl(record.ledger, {"day": "2027-02-10", "file": "days/2027-02-10.10.json", "file_sha256": live.sha(b"{}\n"), "previous_line_sha256": None})
    check.there["public-forecast"] = record.ledger.read_bytes()
    look = lambda: check.look_at(record, check.Git(None), pd.Timestamp("2027-02-10 12:00", tz=live.EASTERN))  # noqa: E731
    assert look() == []
    path.write_bytes(b"[]\n")
    assert look() == ["2027-02-10.10.json is not the one its line names"]


def test_the_list_of_the_forecasts_of_record_may_name_either_branch_or_no_file(check):
    combined, frozen, record = check.public_combined, check.public_forecast, check.records()["forecasts of record"]
    lines = [(combined.BRANCH, combined.home()), (frozen.BRANCH, frozen.home()), (None, None)]
    for made, (branch, home) in zip(("10:00", "21:00", "06:00"), lines):
        file = f"days/2027-02-10.{made[:2]}.json" if home else None
        if home:
            (home / "days").mkdir(parents=True)
            (home / file).write_text(branch)
        before = bronze.read_jsonl(record.ledger)
        bronze.append_jsonl(record.ledger, {"day": "2027-02-10", "made": made, "branch": branch, "file": file, "file_sha256": live.sha(branch.encode()) if home else None,
                                            "previous_line_sha256": live.sha(before[-1][0]) if before else None})
    check.there[combined.BRANCH] = record.ledger.read_bytes()
    look = lambda: check.look_at(record, check.Git(None), pd.Timestamp("2027-02-10 12:00", tz=live.EASTERN))  # noqa: E731
    assert look() == []
    (frozen.home() / "days" / "2027-02-10.21.json").unlink()
    assert look() == ["2027-02-10.21.json is missing"]


def test_a_forecast_of_record_that_is_not_noted_is_told_after_eight_hours(check, monkeypatch):
    monkeypatch.setattr(check.operator_and_rule, "waiting", lambda now: [])
    monkeypatch.setattr(check.public_forecast, "waiting", lambda: [])
    at = lambda time: check.not_published(pd.Timestamp(time, tz=live.EASTERN))  # noqa: E731
    told = [f"it is not noted which forecast of {made} for 2027-01-01 was the one of record" for made in ("10:00", "21:00", "06:00")]
    assert at("2027-01-01 07:59") == [] and at("2027-01-01 08:20") == told[:2] and at("2027-01-01 22:20") == told


def test_a_record_that_has_only_its_page_on_github_is_no_problem(check):
    check.there["score-record"] = None
    look = lambda: check.look_at(check.records()["score"], check.Git(None), pd.Timestamp("2027-01-01 12:00", tz=live.EASTERN))  # noqa: E731
    assert look() == []
    bronze.append_jsonl(check.records()["score"].ledger, {"day": "2027-01-01", "previous_line_sha256": None})
    assert look() == ["GitHub does not have the same lines"]


def test_a_day_without_a_score_is_told_after_a_week(check):
    at = lambda day: check.scoring(pd.Timestamp(f"{day} 12:00", tz=live.EASTERN))  # noqa: E731
    assert at("2027-01-08") == [] and at("2027-01-09") == ["no score for 2027-01-01 yet"]
    bronze.append_jsonl(check.records()["score"].ledger, {"day": "2027-01-01"})
    assert at("2027-01-09") == [] and at("2027-01-10") == ["no score for 2027-01-02 yet"]


def test_each_of_the_three_combined_forecasts_is_told_apart(check):
    record = check.records()["combined"]
    record.ledger.parent.mkdir(parents=True)
    bronze.append_jsonl(record.ledger, {"day": "2027-02-10", "made": "10:00", "forecast_sha256": "x", "previous_line_sha256": None})
    check.there["combined-record"] = record.ledger.read_bytes()
    found = check.look_at(record, check.Git(None), pd.Timestamp("2027-02-10 09:00", tz=live.EASTERN))
    assert [text for text in found if text.startswith("no ")] == ["no 21:00 forecast for 2027-02-10", "no 06:00 forecast for 2027-02-10"]


def test_a_day_without_a_noon_forecast_is_told_that_evening_only(check):
    at = lambda time: check.look_at(check.records()["noon"], check.Git(None), pd.Timestamp(time, tz=live.EASTERN))  # noqa: E731
    assert at("2027-02-10 12:20") == [] and at("2027-02-10 22:20") == ["no forecast for 2027-02-10"] and at("2027-02-11 08:20") == []


def test_a_file_that_nyiso_shows_for_ten_days_is_told_after_three_without_a_copy(check, monkeypatch, tmp_path):
    monkeypatch.setattr(bronze, "BRONZE", tmp_path / "bronze")
    now = pd.Timestamp("2027-02-10 08:20", tz=live.EASTERN)
    capture = check.capture
    (tmp_path / "bronze").mkdir()
    reports = (*capture.POSTED_BEFORE, *capture.GROWING, *capture.PORTAL_ONLY)
    for day in pd.date_range("2027-01-31", "2027-02-07"):
        for report in reports:
            if (report, day.day) != ("events", 7):
                bronze.append_jsonl(bronze.manifest_path(capture.SOURCE), {"key": f"{report}/{day:%Y%m%d}"})
    assert check.first_files(now - pd.Timedelta(days=1)) == []
    assert check.first_files(now) == ["no copy yet of events 2027-02-07. NYISO shows them for about 10 days"]
    assert any(text.startswith("NYISO's first files: no copy yet") for text in check.look_over(now))


def test_a_check_that_fails_is_a_problem_and_the_others_go_on(check, monkeypatch):
    monkeypatch.setattr(check, "stamping", lambda: (_ for _ in ()).throw(OSError("disk")))
    found = check.look_over(pd.Timestamp("2027-02-10 12:00", tz=live.EASTERN))
    assert any(text.startswith("stamps: could not be checked") for text in found) and "mix: no forecast for 2027-02-11" in found


def test_todays_trouble_in_the_logs_is_only_a_note(check, tmp_path):
    (tmp_path / "data" / "live").mkdir(parents=True)
    (tmp_path / "data" / "live" / "run.log").write_text("2027-02-09 09:30:00  FAILED: old\n2027-02-10 09:30:00  UPLOAD: no connection\n2027-02-10 10:30:00  saved\n")
    assert check.notes(pd.Timestamp("2027-02-10 12:00", tz=live.EASTERN)) == ["live: 2027-02-10 09:30:00  UPLOAD: no connection"]
