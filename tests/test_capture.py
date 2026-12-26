"""The first copy of a NYISO file is saved once and never changed, and nothing outside the capture's own folders is touched."""
import importlib.util
import json
import os
from collections import namedtuple
from pathlib import Path

import pandas as pd
import pytest
import requests

from gridcast import capture, live
from gridcast.ingestion import bronze, nyiso
from gridcast.timeutil import EASTERN

NOW = pd.Timestamp("2026-12-26 11:30", tz=EASTERN)
TODAY = pd.Timestamp("2026-12-26")
DAY = pd.Timedelta(days=1)
# the first line of each file as NYISO writes it: some have quotes, some end in \r\n
FIRST_LINE = {
    "dam_lbmp": b"Time Stamp,Name,PTID,LBMP ($/MWHr),Marginal Cost Losses ($/MWHr),Marginal Cost Congestion ($/MWHr)\r\n",
    "rt_lbmp": b'"Time Stamp","Name","PTID","LBMP ($/MWHr)","Marginal Cost Losses ($/MWHr)","Marginal Cost Congestion ($/MWHr)"\n',
    "rt_lbmp_5min": b'"Time Stamp","Name","PTID","LBMP ($/MWHr)","Marginal Cost Losses ($/MWHr)","Marginal Cost Congestion ($/MWHr)"\n',
    "load_5min": b'"Time Stamp","Time Zone","Name","PTID","Load"\r\n',
    "rt_reserves": b"Time Stamp,Time Zone,Name,PTID,10 Min Spinning Reserve ($/MWHr)\r\n",
    "events": b"Timestamp,Message\n",
    "lookahead": b"RTC Execution Time,RTC End Time Stamp,RTC Timestep,Gen Name,Gen PTID,Gen LBMP,External RTO CTS Price\r\n",
}
GROWING = [r for r in FIRST_LINE if r != "dam_lbmp"]


def url_of(report, day):
    if report == "lookahead":
        return f"{nyiso.PORTAL_FILES}EXT_RTO_CTS_PRICE/CSV/{day:%Y/%m/%d}/ext_rto_cts_price-{day:%Y%m%d}.csv"
    folder, stem = nyiso.REPORTS[report]
    return f"{nyiso.BASE}/{folder}/{day:%Y%m%d}{stem}.csv"


class Servers:
    """NYISO's two servers, below everything that the capture and the download code do themselves."""

    def __init__(self):
        self.files, self.down, self.asked, self.sent = {}, set(), [], []

    def post(self, report, day, text="1\n", modified="Sat, 26 Dec 2026 05:00:00 GMT"):
        self.files[url_of(report, day)] = FIRST_LINE[report] + text.encode(), modified

    def _reply(self, url, params):
        self.asked.append(url)
        if any(url.startswith(s) for s in self.down):
            raise requests.ConnectionError("down")
        r = requests.Response()
        r.url = url
        if url == nyiso.PORTAL_LIST:
            assert params["postingName"] == "EXT_RTO_CTS_PRICE" and params["formats"] == "CSV"
            listed = [u for u in self.files if u.startswith(nyiso.PORTAL_FILES)]
            dates = {u: f"{pd.Timestamp(u[-12:-4]):%Y-%m-%d}" for u in listed}
            body, modified = json.dumps([{"fileDate": d, "fileUrl": u} for u, d in dates.items() if params["startDate"] <= d <= params["endDate"]]).encode(), None
        else:
            body, modified = self.files.get(url, (None, None))
        r.status_code, r._content = (404, b"") if body is None else (200, body)
        if modified:
            r.headers["Last-Modified"] = modified
        return r

    def get(self, url, params=None, **_):
        r = self._reply(url, params)
        self.sent.append(url)
        return r

    def head(self, url, **_):
        r = self._reply(url, None)
        r._content = b""
        return r


@pytest.fixture
def servers(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(bronze, "BRONZE", tmp_path / "data" / "bronze")
    monkeypatch.setattr(bronze.time, "sleep", lambda s: None)
    s = Servers()
    monkeypatch.setattr(requests, "get", s.get)
    monkeypatch.setattr(requests, "head", s.head)
    for day in pd.date_range(TODAY - 10 * DAY, TODAY):
        for report in FIRST_LINE:
            s.post(report, day, f"{day:%Y%m%d}\n")
    s.post("dam_lbmp", TODAY + DAY, "tomorrow\n")
    return s


def run(now=NOW):
    return capture.run(lambda: now)


def rows(report=None, day=None):
    return [r for r in bronze.read_manifest("nyiso_first") if report is None or r["key"] == f"{report}/{day:%Y%m%d}"]


def on_disk(folder):
    """Every file with its content and the time it was last written."""
    return {p.relative_to(folder).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(folder.rglob("*")) if p.is_file()}


def csvs(folder):
    return {k: v for k, v in on_disk(folder).items() if k.endswith(".csv")}


# --- what is saved -------------------------------------------------------------


def test_every_finished_day_still_online_is_saved_exactly_as_posted(servers):
    saved, problems = run()
    assert problems == [] and len(saved) == 7 * 10 + 2  # ten finished days, and the day-ahead prices of today and tomorrow
    for r in rows():
        body = (bronze.ROOT / r["path"]).read_bytes()
        assert servers.files[r["url"]] == (body, r["last_modified"]) and live.sha(body) == r["sha256"] and len(body) == r["bytes"]
    assert len(rows()) == len(csvs(bronze.BRONZE)) == 72


@pytest.mark.parametrize("report", GROWING)
def test_a_day_that_is_not_over_is_left_for_later(servers, report):
    run()
    assert rows(report, TODAY) == [] and len(rows(report, TODAY - DAY)) == 1


def test_day_ahead_prices_that_are_not_out_yet_are_no_problem(servers):
    del servers.files[url_of("dam_lbmp", TODAY + DAY)]
    saved, problems = run()
    assert problems == [] and "dam_lbmp 2026-12-27" not in saved


def test_the_saved_files_can_be_read_with_the_projects_own_reader(servers):
    day = TODAY - DAY
    servers.files[url_of("rt_lbmp", day)] = FIRST_LINE["rt_lbmp"] + b'"12/25/2026 00:00","N.Y.C.",61761,10.5,0.1,0.2\n', "Sat, 26 Dec 2026 04:57:00 GMT"
    run()
    table = nyiso.parse_month("rt_lbmp", rows("rt_lbmp", day)[0])
    assert table["value"].tolist() == [10.5] and table["file_mtime"].tolist() == [pd.Timestamp("2026-12-25 23:57")]


# --- the first copy stays ------------------------------------------------------


def test_a_repeat_run_writes_nothing_and_downloads_nothing(servers):
    run()
    before, servers.sent = on_disk(bronze.BRONZE), []
    assert run() == ([], [])
    assert on_disk(bronze.BRONZE) == before and servers.sent == [nyiso.PORTAL_LIST]


def test_a_revision_is_saved_next_to_the_first_copy_which_stays_as_it_was(servers):
    day = TODAY - DAY
    run()
    before = csvs(bronze.BRONZE)
    servers.post("rt_lbmp", day, "corrected\n", "Sat, 26 Dec 2026 15:00:00 GMT")
    assert run() == (["rt_lbmp 2026-12-25 (revised)"], [])
    after = csvs(bronze.BRONZE)
    assert {k: after[k] for k in before} == before and len(after) == len(before) + 1
    first, second = rows("rt_lbmp", day)
    assert b"20261225" in (bronze.ROOT / first["path"]).read_bytes() and b"corrected" in (bronze.ROOT / second["path"]).read_bytes()


def test_a_return_to_the_first_version_is_listed_without_writing_its_file_again(servers):
    day = TODAY - DAY
    run()
    first = servers.files[url_of("rt_lbmp", day)]
    servers.post("rt_lbmp", day, "wrong\n", "Sat, 26 Dec 2026 15:00:00 GMT")
    run()
    before = csvs(bronze.BRONZE)
    servers.files[url_of("rt_lbmp", day)] = first[0], "Sat, 26 Dec 2026 16:00:00 GMT"
    run()
    versions = rows("rt_lbmp", day)
    assert csvs(bronze.BRONZE) == before and len(versions) == 3 and versions[2]["path"] == versions[0]["path"]


def test_a_file_written_again_with_the_same_content_is_no_new_version(servers):
    run()
    before = on_disk(bronze.BRONZE)
    servers.post("rt_lbmp", TODAY - DAY, "20261225\n", "Sat, 26 Dec 2026 15:00:00 GMT")
    assert run() == ([], []) and on_disk(bronze.BRONZE) == before


def test_files_that_have_gone_offline_stay_and_are_no_problem(servers):
    run()
    before = csvs(bronze.BRONZE)
    servers.files.clear()
    assert run() == ([], []) and csvs(bronze.BRONZE) == before


# --- trouble -------------------------------------------------------------------


class Crash(BaseException):
    pass


def crash_after(function, calls):
    left = [calls]

    def wrapped(*a, **k):
        out = function(*a, **k)
        left[0] -= 1
        if left[0] == 0:
            raise Crash
        return out

    return wrapped


@pytest.mark.parametrize("module, name", [(live, "_write"), (live, "_name_once"), (bronze, "append_jsonl")])
@pytest.mark.parametrize("calls", [1, 40])
def test_a_run_that_died_is_completed_by_the_next(servers, monkeypatch, module, name, calls):
    with monkeypatch.context() as m:
        m.setattr(module, name, crash_after(getattr(module, name), calls))
        with pytest.raises(Crash):
            run()
    finished = csvs(bronze.BRONZE)
    assert run()[1] == []
    after = csvs(bronze.BRONZE)
    assert {k: after[k] for k in finished} == finished and len(after) == len(rows()) == 72
    assert all(live.sha((bronze.ROOT / r["path"]).read_bytes()) == r["sha256"] for r in rows())
    assert not list(bronze.BRONZE.rglob("*.part"))


@pytest.mark.skipif(os.name == "nt", reason="only elsewhere a finished file can have its draft as a second name")
def test_a_draft_that_is_the_finished_file_under_a_second_name_does_not_empty_it(servers, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(os, "link", crash_after(os.link, 1))
        with pytest.raises(Crash):
            run()
    finished = csvs(bronze.BRONZE)
    assert len(finished) == 1 and run()[1] == []
    after = csvs(bronze.BRONZE)
    assert {k: after[k] for k in finished} == finished and not list(bronze.BRONZE.rglob("*.part"))


def test_a_cut_off_list_loses_no_file(servers):
    run()
    path = bronze.manifest_path("nyiso_first")
    path.write_bytes(path.read_bytes()[:-30])
    before = csvs(bronze.BRONZE)
    saved, problems = run()
    assert len(saved) == 1 and problems == [] and csvs(bronze.BRONZE) == before and len(rows()) == 72


@pytest.mark.parametrize("page", [b"<html>Service unavailable</html>\n", b"", b"Time Stamp,Name"])
def test_an_error_page_is_refused_and_the_other_files_are_saved(servers, page):
    servers.files[url_of("events", TODAY - DAY)] = page, "Sat, 26 Dec 2026 05:00:00 GMT"
    saved, problems = run()
    assert len(saved) == 71 and len(problems) == 1 and "events 2026-12-25" in problems[0] and "not a CSV" in problems[0]


def test_a_damaged_file_is_reported_and_left_alone(servers):
    run()
    day = TODAY - DAY
    damaged = bronze.ROOT / rows("rt_lbmp", day)[0]["path"]
    damaged.write_bytes(b"")
    first = servers.files[url_of("rt_lbmp", day)][0]
    servers.post("rt_lbmp", day, "other\n", "Sat, 26 Dec 2026 15:00:00 GMT")
    run()
    servers.files[url_of("rt_lbmp", day)] = first, "Sat, 26 Dec 2026 16:00:00 GMT"
    problems = run()[1]
    assert len(problems) == 1 and "damaged" in problems[0] and damaged.read_bytes() == b""


@pytest.mark.parametrize("server, lost, problem", [(nyiso.BASE, 62, "mis.nyiso.com"), (nyiso.PORTAL_FILES, 10, "oasis-postings"), (nyiso.PORTAL_LIST, 10, "lookahead")])
def test_a_server_that_is_down_costs_only_its_own_files_and_is_not_asked_again(servers, server, lost, problem):
    servers.down = {server}
    saved, problems = run()
    assert len(saved) == 72 - lost and len(problems) == 1 and problem in problems[0]
    assert sum(u.startswith(server) for u in servers.asked) <= 4  # the tries of one download
    servers.down = set()
    saved, problems = run()
    assert len(saved) == lost and problems == []


def test_the_portal_must_not_send_the_capture_elsewhere(servers, monkeypatch):
    monkeypatch.setattr(nyiso, "PORTAL_FILES", "https://example.org/")
    servers.files["https://elsewhere.example/ext_rto_cts_price-20261225.csv"] = b"", None
    monkeypatch.setattr(servers, "_reply", lambda url, params, old=servers._reply: _elsewhere(url) if url == nyiso.PORTAL_LIST else old(url, params))
    saved, problems = run()
    assert len(saved) == 62 and len(problems) == 1 and "unexpected file host" in problems[0]


def _elsewhere(url):
    r = requests.Response()
    r.url, r.status_code, r._content = url, 200, b'[{"fileDate": "2026-12-25", "fileUrl": "https://elsewhere.example/ext_rto_cts_price-20261225.csv"}]'
    return r


def test_nothing_is_saved_on_a_disk_that_is_nearly_full(servers, monkeypatch):
    monkeypatch.setattr(capture.shutil, "disk_usage", lambda p: namedtuple("usage", "total used free")(10**12, 10**12 - 10**9, 10**9))
    with pytest.raises(OSError, match="nearly full"):
        run()
    assert csvs(bronze.BRONZE) == {}


def test_two_runs_at_once_are_refused(servers):
    with capture.only_one_run():
        with pytest.raises(RuntimeError, match="in progress"):
            run()
    assert run()[1] == []


def test_a_finished_file_still_missing_after_a_week_is_at_risk(servers):
    for age in (6, 7, 9, 10):
        del servers.files[url_of("rt_lbmp", TODAY - age * DAY)]
    problems = run()[1]
    assert len(problems) == 4  # all are named in the log
    assert capture.at_risk(lambda: NOW) == ["rt_lbmp 2026-12-17", "rt_lbmp 2026-12-19"]  # the oldest is offline: nothing left to do


# --- the daily forecast is not touched ------------------------------------------


def test_nothing_outside_its_own_folders_is_touched(servers, tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    monkeypatch.setattr(live, "LIVE", tmp_path / "data" / "live")
    for name in ("forecasts/ledger.jsonl", "data/live/run.log", "data/bronze/nyiso/manifest.jsonl", "data/bronze/nyiso/daily/load/20261225/a.csv"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(b"theirs\n")
    before = on_disk(tmp_path)
    run()
    capture.copy(tmp_path / "copy")
    after = on_disk(tmp_path)
    assert {k: v for k, v in after.items() if not k.startswith(("data/bronze/nyiso_first/", "copy/"))} == before


def test_the_forecasts_lock_does_not_stop_a_capture_nor_the_other_way_round(servers, tmp_path, monkeypatch):
    monkeypatch.setattr(live, "LIVE", tmp_path / "data" / "live")
    with live.only_one_run():
        assert run()[1] == []
    with capture.only_one_run(), live.only_one_run():
        pass


# --- second copy ---------------------------------------------------------------


@pytest.fixture
def folder(servers, tmp_path):
    run()
    return tmp_path / "copy"


def test_the_second_copy_holds_every_file_and_the_list_and_grows(servers, folder):
    assert capture.copy(folder) == (73, [])  # the files and their list
    assert csvs(folder).keys() == csvs(bronze.BRONZE / "nyiso_first").keys()
    assert (folder / "manifest.jsonl").read_bytes() == bronze.manifest_path("nyiso_first").read_bytes()
    before = csvs(folder)
    assert capture.copy(folder) == (0, []) and csvs(folder) == before
    servers.post("rt_lbmp", TODAY - DAY, "corrected\n", "Sat, 26 Dec 2026 15:00:00 GMT")
    run()
    assert capture.copy(folder) == (2, [])
    assert {k: v for k, v in csvs(folder).items() if k in before} == before


def test_damage_here_does_not_reach_the_second_copy(servers, folder):
    path = bronze.ROOT / rows("rt_lbmp", TODAY - DAY)[0]["path"]
    good = path.read_bytes()
    path.write_bytes(b"x" * len(good))
    copied, problems = capture.copy(folder)
    assert copied == 72 and len(problems) == 1 and "does not match the list" in problems[0]
    assert not (folder / "rt_lbmp" / "20261225" / path.name).exists()


def test_lost_and_damaged_files_are_reported_and_nothing_is_replaced(servers, folder):
    capture.copy(folder)
    here = [bronze.ROOT / rows("rt_lbmp", TODAY - k * DAY)[0]["path"] for k in (1, 2, 3)]
    there = [folder / p.relative_to(bronze.BRONZE / "nyiso_first") for p in here]
    here[0].unlink()
    there[1].write_bytes(b"short")
    here[2].unlink(), there[2].unlink()
    copied, problems = capture.copy(folder)
    assert copied == 0 and len(problems) == 3
    assert any("missing here, but the second copy has it" in p for p in problems)
    assert any("second copy" in p and "damaged" in p for p in problems) and there[1].read_bytes() == b"short"
    assert any("missing here and has no second copy" in p for p in problems)


def test_a_list_that_starts_again_never_replaces_the_copy_of_the_old_one(servers, folder):
    capture.copy(folder)
    old = (folder / "manifest.jsonl").read_bytes()
    bronze.manifest_path("nyiso_first").unlink()
    servers.post("events", TODAY - DAY, "other\n")
    run()
    problems = capture.copy(folder)[1]
    assert (folder / "manifest.jsonl").read_bytes() == old and any("does not continue" in p for p in problems)


def test_a_missing_drive_is_an_error_and_not_a_new_folder(folder):
    with pytest.raises(OSError):
        capture.copy(folder / "no" / "drive")


# --- the script ----------------------------------------------------------------


@pytest.fixture
def script(servers, monkeypatch):
    spec = importlib.util.spec_from_file_location("capture_nyiso", Path(__file__).resolve().parents[1] / "scripts" / "capture_nyiso.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.boxes = []
    monkeypatch.setattr(module, "warn", module.boxes.append)
    monkeypatch.setattr(live, "now", lambda: NOW)
    return module


def log():
    return (bronze.BRONZE / "nyiso_first" / "run.log").read_text(encoding="utf-8")


def test_the_script_saves_copies_and_logs(script, tmp_path):
    assert script.main(["--copy-to", str(tmp_path / "copy")]) == 0 and script.boxes == []
    assert "72 files saved" in log() and "73 files copied" in log()
    assert script.main(["--copy-to", str(tmp_path / "copy")]) == 0 and "nothing new" in log()


def test_the_script_reports_a_failure_without_a_box_while_there_is_time(script, servers):
    del servers.files[url_of("rt_lbmp", TODAY - DAY)]
    assert script.main([]) == 1 and script.boxes == [] and "rt_lbmp 2026-12-25" in log()


def test_the_script_warns_when_a_file_is_about_to_be_lost_even_if_the_run_cannot_start(script, servers, monkeypatch):
    del servers.files[url_of("rt_lbmp", TODAY - 7 * DAY)]
    assert script.main([]) == 1 and len(script.boxes) == 1 and "rt_lbmp 2026-12-19" in script.boxes[0]
    monkeypatch.setattr(capture.shutil, "disk_usage", lambda p: namedtuple("usage", "total used free")(1, 1, 0))
    assert script.main([]) == 1 and len(script.boxes) == 2 and "nearly full" in log()


def test_trouble_with_the_second_copy_alone_has_its_own_code(script, tmp_path):
    assert script.main(["--copy-to", str(tmp_path / "no" / "drive")]) == 2 and "SECOND COPY" in log()
