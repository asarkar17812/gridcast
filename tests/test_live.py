import io
import json
import multiprocessing
import os
import zipfile

import numpy as np
import pandas as pd
import pytest
import requests

from gridcast import arrival, live
from gridcast.ingestion import bulletin
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

DAY = pd.Timestamp("2027-02-10")


def at(text):
    return lambda: pd.Timestamp(text, tz=EASTERN)


def flat(value):
    return lambda xt, yt, rows: np.tile(value + np.arange(len(LEVELS)) * 10.0, (len(rows), 1))


def freeze():
    versions = {p: live.version(p) for p in ("numpy", "pandas", "scipy", "lightgbm")} | {"python": live.platform.python_version()}
    (live.OUT / "frozen.json").write_text(json.dumps({s: live.code_checksums(s) for s in [*live.SETS, "timing"]} | {"versions": versions, "lock": live.sha(live.lock_file())}))


@pytest.fixture
def world(tmp_path, monkeypatch):
    """Everything except the network and the real models."""
    return build_world(tmp_path, monkeypatch.setattr)


def build_world(folder, put):
    put(live, "OUT", folder / "forecasts")
    put(live, "LIVE", folder / "live")
    put(live, "SETS", {"main": {"model": flat(5000.0)}, "other": {"extra": flat(4000.0)}})
    put(live, "FROZEN_FILES", {"main": ["baselines.py"], "other": ["panel.py"], "timing": ["timeutil.py"], "download": ["live.py"]})
    live.OUT.mkdir(exist_ok=True)
    freeze()
    hours = pd.date_range("2026-01-01 05:00", "2027-02-11 04:00", freq="h", tz="UTC")
    local = hours.tz_convert(EASTERN)
    x = pd.DataFrame({"load": 5000.0, "iso": 5000.0, "iso_older": 4990.0, "nyiso_tmax": 3.0, "solar": 1.0, "temp": 2.0, "local_hour": local.hour}, index=hours)
    x["local_day"] = pd.to_datetime(local.strftime("%Y-%m-%d"))
    x.loc[x["local_day"] == DAY, "load"] = np.nan
    x.attrs |= {"iso_edition": "2027-02-10", "failed_downloads": []}
    put(live, "inputs", lambda day, last_try=False: x.copy())
    put(live, "source_times", lambda day: {})
    put(arrival, "Record", OnTime)
    return x


class OnTime:
    """Stands in for GitHub's list of uploads: every ledger line arrived before its day."""

    problem, unreadable = None, []

    def before(self, line, moment):
        return True

    def only_saved(self, line, moment):
        return False


def test_a_day_is_saved_once_and_never_changed(world):
    first = live.run(clock=at("2027-02-09 09:35"))
    assert [(e["set"], e["by_10am"], e["frozen_code"], e["missing_inputs"]) for e in first] == [("main", True, True, []), ("other", True, True, [])]
    before = (live.OUT / "2027-02-10.main.csv").read_bytes()
    live.SETS["main"] = {"model": flat(9999.0)}
    assert live.run(clock=at("2027-02-09 13:00")) == []
    assert (live.OUT / "2027-02-10.main.csv").read_bytes() == before and len(live.ledger()) == 2


def test_no_forecast_after_the_day_has_begun(world):
    with pytest.raises(RuntimeError, match="already begun"):
        live.run(day=DAY, clock=at("2027-02-10 00:00"))
    assert live.ledger() == []


def test_tomorrow_is_tomorrow_in_new_york(world):
    assert live.run(clock=at("2027-02-09 23:59"))[0]["day"] == "2027-02-10"


def test_a_crash_between_ledger_and_file_is_finished_later(world, monkeypatch):
    real = live._name_once
    monkeypatch.setattr(live, "_name_once", lambda a, b: (_ for _ in ()).throw(OSError("power cut")))
    with pytest.raises(RuntimeError, match="power cut"):
        live.run(clock=at("2027-02-09 09:35"))
    assert not (live.OUT / "2027-02-10.main.csv").exists()
    monkeypatch.setattr(live, "_name_once", real)
    assert live.run(clock=at("2027-02-09 10:30")) == []
    text = (live.OUT / "2027-02-10.main.csv").read_bytes()
    assert live.sha(text) == live.ledger()[0]["forecast_sha256"]


def die(folder, point):
    """A run in a process of its own that is gone in the middle of a save, as when the power fails or the system kills it."""
    build_world(folder, setattr)
    gone, append, name, save = lambda *_: os._exit(9), live.bronze.append_jsonl, live._name_once, live.save

    def half_a_line(path, record):
        with path.open("ab") as f:
            f.write(json.dumps(record).encode()[:300])
        gone()

    def later(real, calls=[]):  # noqa: B006, the list is the counter
        return lambda *a: gone() if calls or calls.append(1) else real(*a)

    if point == "before the ledger line":
        live.bronze.append_jsonl = gone
    elif point == "in the ledger line":
        live.bronze.append_jsonl = half_a_line
    elif point == "after the ledger line":
        live._name_once = gone
    elif point == "between two names":
        live.os.unlink = gone
    elif point == "after the first set":
        live.save = later(save)
    live.run(clock=at("2027-02-09 09:35"))


@pytest.mark.parametrize("point", ["before the ledger line", "in the ledger line", "after the ledger line", "after the first set",
                                   pytest.param("between two names", marks=pytest.mark.skipif(os.name == "nt", reason="Windows renames in one step"))])
def test_a_killed_run_is_made_good_by_the_next(world, tmp_path, point):
    child = multiprocessing.get_context("spawn").Process(target=die, args=(tmp_path, point))
    child.start()
    child.join(60)
    assert child.exitcode == 9
    live.run(clock=at("2027-02-09 10:30"))  # the lock went with the process
    for name in live.SETS:
        saved = [e for e in live.ledger() if e["set"] == name and e["forecast_sha256"] == live.sha(live.file_of("2027-02-10", name).read_bytes())]
        assert len(saved) == 1
    lines = live.bronze.read_jsonl(live.OUT / "ledger.jsonl")
    assert [e["previous_line_sha256"] for _, e in lines] == [None, *(live.sha(line) for line, _ in lines[:-1])]
    before = {p.name: p.read_bytes() for p in live.OUT.iterdir()}
    assert live.run(clock=at("2027-02-09 13:00")) == [] and {p.name: p.read_bytes() for p in live.OUT.iterdir()} == before


def hold(folder, ready, end):
    live.LIVE = folder / "live"
    with live.only_one_run():
        ready.set()
        end.wait(60)


def test_a_run_in_another_process_is_noticed(world, tmp_path):
    spawn = multiprocessing.get_context("spawn")
    ready, end = spawn.Event(), spawn.Event()
    child = spawn.Process(target=hold, args=(tmp_path, ready, end))
    child.start()
    assert ready.wait(60)
    with pytest.raises(RuntimeError, match="another run"):
        live.run(clock=at("2027-02-09 09:35"))
    assert live.ledger() == []
    end.set()
    child.join(60)
    assert len(live.run(clock=at("2027-02-09 09:35"))) == 2


def test_a_saved_forecast_cannot_be_replaced(tmp_path):
    draft, final = tmp_path / "a.part", tmp_path / "a.csv"
    draft.write_text("new")
    final.write_text("saved")
    with pytest.raises(FileExistsError):
        live._name_once(draft, final)
    assert final.read_text() == "saved" and draft.exists()
    final.unlink()
    live._name_once(draft, final)
    assert final.read_text() == "new" and not draft.exists()


def test_each_step_of_a_save_is_on_disk_before_the_next(world, monkeypatch):
    done, sync, append, name = [], os.fsync, live.bronze.append_jsonl, live._name_once
    monkeypatch.setattr(os, "fsync", lambda f: (done.append("disk"), sync(f))[1])
    monkeypatch.setattr(live.bronze, "append_jsonl", lambda *a: (done.append("ledger"), append(*a))[1])
    monkeypatch.setattr(live, "_name_once", lambda *a: (done.append("name"), name(*a))[1])
    live.run(clock=at("2027-02-09 09:35"))
    one = ["disk", "disk", "ledger", "disk", "name"] + ["disk"] * (os.name != "nt")  # the inputs, the draft, the line, and on Linux the folder
    assert done == ["disk", *one, *one]  # the month's training table comes first


def test_a_second_name_left_by_a_crash_cannot_change_the_saved_forecast(world):
    live.run(clock=at("2027-02-09 09:35"))
    final = live.file_of("2027-02-10", "main")
    draft, before = final.with_suffix(".csv.part"), final.read_bytes()
    os.link(final, draft)
    changed = live.forecast(world, DAY, live.SETS["other"]).rename(columns=lambda c: c.replace("extra", "model"))
    with pytest.raises(FileExistsError):
        live.save(changed, "main", world, DAY, at("2027-02-09 10:30")(), [])
    assert final.read_bytes() == before
    draft.unlink()
    os.link(final, draft)
    live.finish_interrupted()
    assert final.read_bytes() == before and not draft.exists()


def test_a_download_that_a_power_cut_damaged_is_written_again(tmp_path, monkeypatch):
    monkeypatch.setattr(live.bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live.bronze, "BRONZE", tmp_path / "bronze")
    r = requests.Response()
    r.status_code, r._content, r.url = 200, b'"a"\n1\n', "x"
    path = tmp_path / live.bronze.store("nyiso", "load/1", ".csv", r)["path"]
    for damage in (b"", bytes(len(r.content))):
        path.write_bytes(damage)
        assert live.bronze.store("nyiso", "load/1", ".csv", r)["path"] == path.relative_to(tmp_path).as_posix()
        assert path.read_bytes() == r.content and len(live.bronze.read_manifest("nyiso")) == 1


def test_trouble_in_one_set_does_not_cost_the_other(world):
    def broken(xt, yt, rows):
        raise ValueError("boom")

    live.SETS["other"] = {"extra": broken}
    with pytest.raises(RuntimeError, match="other: ValueError"):
        live.run(clock=at("2027-02-09 09:35"))
    assert [e["set"] for e in live.ledger()] == ["main"]
    live.SETS["other"] = {"extra": flat(4000.0)}
    assert [e["set"] for e in live.run(clock=at("2027-02-09 13:00"))] == ["other"]


def test_changed_code_is_marked(world):
    (live.OUT / "frozen.json").write_text(json.dumps({"main": {"baselines.py": "0" * 64}, "other": live.code_checksums("other"), "timing": live.code_checksums("timing")}))
    assert [e["frozen_code"] for e in live.run(clock=at("2027-02-09 09:35"))] == [False, True]


def test_missing_operator_forecast_stops_the_run_and_other_gaps_are_noted(world, monkeypatch):
    gone = world.copy()
    gone.attrs |= world.attrs
    gone.loc[gone["local_day"] == DAY, "solar"] = np.nan
    monkeypatch.setattr(live, "inputs", lambda day, last_try=False: gone)
    assert live.run(clock=at("2027-02-09 11:00"))[0]["missing_inputs"] == ["solar forecast"]
    gone.loc[gone["local_day"] == DAY + pd.Timedelta(0), "iso"] = np.nan
    (live.OUT / "ledger.jsonl").unlink()
    for path in live.OUT.glob("*.csv"):
        path.unlink()
    with pytest.raises(RuntimeError, match="nothing to build on"):
        live.run(clock=at("2027-02-09 11:00"))


def test_it_waits_for_late_files_only_until_ten(world, monkeypatch):
    late = world.copy()
    late.attrs |= world.attrs | {"iso_edition": "2027-02-09"}
    times = iter(["2027-02-09 09:35"] * 3 + ["2027-02-09 09:58"] * 2 + ["2027-02-09 10:01"] * 9)
    slept = []
    monkeypatch.setattr(live, "inputs", lambda day, last_try=False: late)
    monkeypatch.setattr(live.time, "sleep", slept.append)
    entry = live.run(clock=lambda: pd.Timestamp(next(times), tz=EASTERN))[0]
    assert 1 <= len(slept) <= 3 and entry["missing_inputs"] == ["newest ISO edition"] and not entry["by_10am"]


def test_two_runs_cannot_overlap_and_a_left_over_lock_file_is_harmless(world):
    with live.only_one_run():
        with pytest.raises(RuntimeError, match="another run"):
            live.run(clock=at("2027-02-09 09:35"))
    assert (live.LIVE / "run.lock").exists()  # the file stays, the lock does not
    assert len(live.run(clock=at("2027-02-09 09:35"))) == 2


def test_the_training_table_is_fixed_for_the_month(world):
    a = live.training_table(world, DAY)
    assert a["local_day"].max() == pd.Timestamp("2027-01-29")  # days that ended two days before the month
    changed = world.copy()
    changed["load"] = 1.0
    assert live.training_table(changed, DAY).equals(a)


def test_each_ledger_line_vouches_for_the_one_before(world):
    live.SETS["third"], live.FROZEN_FILES["third"] = {"extra": flat(3000.0)}, ["battery.py"]
    live.run(clock=at("2027-02-09 09:35"))
    lines = (live.OUT / "ledger.jsonl").read_bytes().splitlines()
    assert json.loads(lines[0])["previous_line_sha256"] is None
    assert [json.loads(line)["previous_line_sha256"] for line in lines[1:]] == [live.sha(lines[0]), live.sha(lines[1])]


# ---- NOAA bulletins ----

BLOCK = """ {0:7s} NBM V5.1 NBS GUIDANCE    12/24/2026  0000 UTC
 DT /DEC  24  /DEC  25
 UTC  06 09 12
 FHR  06 09 12
 TMP  32 41-13
 DPT  30 -4-20
 SKY  10 50100
 WSP  10  5  0
"""


class Bucket:
    """Serves byte ranges of one bulletin, as NOAA's storage does."""

    def __init__(self, text):
        self.text, self.read = text, 0

    def get(self, address, headers, timeout):
        a, b = map(int, headers["Range"][6:].split("-"))
        r = requests.Response()
        r.status_code, r._content = 206, self.text[a : b + 1]
        self.read += len(r._content)
        return r


def test_a_station_is_found_without_reading_the_file():
    names = sorted([f"K{a}{b}{c}" for a in "ABCDEJLNXYZ" for b in "AFGJKN" for c in "ACKTY"] + ["CYUL", "KNYC"]) + ["CYWY", "PAIN"]
    text = "".join(BLOCK.format(n) + " PAD\n" * 40 for n in names).encode()
    for station in bulletin.STATIONS:
        bucket = Bucket(text)
        found = bulletin._find(bucket, "x", len(text), station, step=1500)
        assert found.decode().split()[0] == station and found.count(b"GUIDANCE") == 1 and bucket.read < len(text) / 3
    with pytest.raises(ValueError, match="not found"):
        bulletin._find(Bucket(text), "x", len(text), "KLGB", step=1500)


def test_fixed_width_values_without_spaces_are_read_correctly():
    table = bulletin.parse("".join(BLOCK.format(s) for s in bulletin.STATIONS).encode())
    one = table[table["station"] == "KNYC"]
    assert one["temperature_2m"].tolist() == pytest.approx([0, 5, -25]) and one["cloud_cover"].tolist() == [10, 50, 100]
    assert one["valid_time"].iloc[-1] == pd.Timestamp("2026-12-24 12:00", tz="UTC") and one["dew_point_2m"].iloc[1] == pytest.approx(-20)
    with pytest.raises(ValueError, match="incomplete"):
        bulletin.parse(BLOCK.format("KNYC").encode())


def test_a_lost_draft_does_not_cost_the_day(world, report, monkeypatch):
    real = live._name_once
    monkeypatch.setattr(live, "_name_once", lambda a, b: (_ for _ in ()).throw(OSError("power cut")))
    with pytest.raises(RuntimeError):
        live.run(clock=at("2027-02-09 09:35"))
    monkeypatch.setattr(live, "_name_once", real)
    for draft in live.OUT.glob("*.part"):
        draft.write_bytes(b"")
    live.SETS["main"] = {"model": flat(5020.0)}  # NYISO revised an input in between
    assert len(live.run(clock=at("2027-02-09 10:30"))) == 2 and live.file_of("2027-02-10", "main").exists()
    monkeypatch.setattr(report, "METHODS", {})
    assert report.check()["does not count"].tolist() == ["file does not match", "", "", "recorded before"]


def test_a_cut_off_line_is_skipped_and_the_next_one_starts_fresh(world):
    live.run(clock=at("2027-02-09 09:35"))
    path = live.OUT / "ledger.jsonl"
    whole = path.read_bytes()
    path.write_bytes(b"\xef\xbb\xbf" + whole[:-200])  # and a byte-order mark from an editor
    assert [e["set"] for e in live.ledger()] == ["main"]
    live.bronze.append_jsonl(path, {"day": "x"})
    assert [e["day"] for e in live.ledger()] == ["2027-02-10", "x"]


@pytest.mark.parametrize("moment, day", [("2027-03-13 23:20", "2027-03-14"), ("2027-11-07 00:20", "2027-11-08")])
def test_tomorrow_around_clock_changes(tmp_path, monkeypatch, moment, day):
    asked = []
    monkeypatch.setattr(live, "OUT", tmp_path)  # not the real folder, which will hold these days in 2027
    monkeypatch.setattr(live, "finish_interrupted", lambda: None)  # _run itself takes no lock
    monkeypatch.setattr(live, "SETS", {"main": {}})
    monkeypatch.setattr(live, "inputs", lambda d, last_try=False: asked.append(d) or (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        live._run(None, True, at(moment))
    assert asked == [pd.Timestamp(day)]


# ---- a NYISO site that misbehaves ----

LAST = pd.Timestamp("2027-01-06")


class Site:
    """Daily load files, monthly zips and the portal, each of which can fail."""

    def __init__(self, tmp_path, monkeypatch):
        self.now, self.trouble, self.online_from = pd.Timestamp("2027-01-06 09:31"), {}, pd.Timestamp("2026-12-28")
        monkeypatch.setattr(live.bronze, "ROOT", tmp_path)
        monkeypatch.setattr(live.bronze, "BRONZE", tmp_path / "bronze")
        monkeypatch.setattr(live.bronze, "get", self.get)
        monkeypatch.setattr(live.nyiso, "fetch_month", self.zip)

    def hours(self, day):
        return min(24, max(0, int((self.now - day) / pd.Timedelta(hours=1))))

    def csv(self, day, hours):
        rows = [f'"{day:%m/%d/%Y} {h:02d}:00:00","EST","N.Y.C.",61761,{5000 + h}' for h in range(hours)]
        return ("\n".join(['"Time Stamp","Time Zone","Name","PTID","Integrated Load"', *rows]) + "\n").encode()

    def reply(self, body, written=None):
        r = requests.Response()
        r.status_code, r._content, r.url = 200, body, "x"
        r.headers["Last-Modified"] = (written or self.now).tz_localize(EASTERN).tz_convert("UTC").strftime("%a, %d %b %Y %H:%M:%S GMT")
        return r

    def fail(self, code):
        r = requests.Response()
        r.status_code = code
        raise requests.HTTPError(str(code), response=r if code == 404 else None)

    def get(self, url, params=None):
        source = "portal" if "nysdi" in url else "site"
        kind = self.trouble.get(source)
        if kind == "down":
            raise requests.ConnectionError("down")
        if kind == "503":
            self.fail(503)
        if kind == "html":
            return self.reply(b"<html>Service unavailable</html>")
        if params:
            day = params["startDate"]
            return self.reply(json.dumps([{"fileDate": day, "fileUrl": live.nyiso.PORTAL_FILES + day}]).encode())
        day = pd.Timestamp(url.split("/")[-1][:8] if source == "site" else url[-10:])
        if source == "site" and (day < self.online_from or day > self.now):
            self.fail(404)
        done = min(self.now, day + pd.Timedelta(days=1, minutes=20))
        return self.reply(self.csv(day, self.hours(day)), done)

    def zip(self, report, month, refresh=False):
        self.fail(404)


@pytest.fixture
def site(tmp_path, monkeypatch):
    return Site(tmp_path, monkeypatch)


def known(site, last_try=False):
    f = live._daily_files("load", pd.Timestamp("2027-01-03"), LAST, last_try)
    return f.groupby("file_date").size().to_dict()


FULL = {pd.Timestamp("2027-01-03"): 24, pd.Timestamp("2027-01-04"): 24, pd.Timestamp("2027-01-05"): 24, LAST: 9}


def test_yesterdays_half_day_is_replaced_and_an_outage_is_bridged_by_the_portal(site):
    site.now = pd.Timestamp("2027-01-05 09:31")
    live._daily_files("load", pd.Timestamp("2027-01-03"), pd.Timestamp("2027-01-05"))
    site.now = pd.Timestamp("2027-01-06 09:31")
    for kind in ("503", "html", "down"):
        site.trouble = {"site": kind}
        assert known(site) == FULL


def test_with_every_server_down_the_run_is_repeated_later_and_the_last_try_uses_what_it_has(site):
    site.now = pd.Timestamp("2027-01-05 09:31")
    live._daily_files("load", pd.Timestamp("2027-01-03"), pd.Timestamp("2027-01-05"))
    site.now, site.trouble = pd.Timestamp("2027-01-06 09:31"), {"site": "down", "portal": "down"}
    with pytest.raises(requests.ConnectionError, match="server down"):
        known(site)
    assert known(site, last_try=True) == {pd.Timestamp("2027-01-03"): 24, pd.Timestamp("2027-01-04"): 24}


def monthly_zip(site, days):
    """January's zip as NYISO builds it: one CSV per day, stamped with the time it was written."""
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as z:
        for d in days:
            written = d + pd.Timedelta(days=1, minutes=20)
            z.writestr(zipfile.ZipInfo(f"{d:%Y%m%d}palIntegrated.csv", written.timetuple()[:6]), site.csv(d, 24))
    return body.getvalue()


def test_with_every_server_down_the_last_try_uses_the_monthly_file_on_disk_and_names_what_is_missing(site):
    live.bronze.store("nyiso", "load/202701", ".zip", site.reply(monthly_zip(site, [pd.Timestamp("2027-01-03"), pd.Timestamp("2027-01-04")])))
    site.trouble = {"site": "down", "portal": "down"}
    f = live._daily_files("load", pd.Timestamp("2027-01-03"), LAST, last_try=True)
    assert f.groupby("file_date").size().to_dict() == {pd.Timestamp("2027-01-03"): 24, pd.Timestamp("2027-01-04"): 24}
    assert f.attrs["absent"] == [pd.Timestamp("2027-01-05"), LAST]
    with pytest.raises(requests.ConnectionError, match="still without 2 day"):
        known(site)


def test_an_expired_daily_file_and_a_failed_monthly_one_do_not_pass_silently(site, monkeypatch):
    site.online_from, site.trouble = pd.Timestamp("2027-01-05"), {"portal": "down"}  # 3 and 4 January have left the site
    monkeypatch.setattr(live.nyiso, "fetch_month", lambda *a, **k: site.fail(503))
    with pytest.raises(requests.ConnectionError, match="still without 2 day"):
        known(site)
    assert known(site, last_try=True) == {pd.Timestamp("2027-01-05"): 24, LAST: 9}


def test_missing_past_days_are_recorded_in_the_ledger_but_not_waited_for(world, monkeypatch):
    holed = world.copy()
    holed.attrs = {**world.attrs, "holes": ["load of 2027-01-20"]}
    monkeypatch.setattr(live, "inputs", lambda day, last_try=False: holed.copy())
    monkeypatch.setattr(live.time, "sleep", lambda s: pytest.fail("waited"))
    live.run(clock=at("2027-02-09 09:35"))
    assert [e["missing_inputs"] for e in live.ledger()] == [["load of 2027-01-20"]] * 2


def test_an_error_page_is_not_stored_as_a_monthly_file(tmp_path, monkeypatch):
    fetch = live.nyiso.fetch_month
    site = Site(tmp_path, monkeypatch)
    site.trouble = {"site": "html"}
    with pytest.raises(requests.RequestException, match="not a zip"):
        fetch("load", "202701", refresh=True)
    assert live.bronze.read_manifest("nyiso") == []


def test_a_half_day_left_from_before_a_long_break_is_not_trusted(site):
    site.now = pd.Timestamp("2027-01-05 09:31")
    live._daily_files("load", pd.Timestamp("2027-01-03"), pd.Timestamp("2027-01-05"))
    site.now, site.online_from = pd.Timestamp("2027-01-18 09:31"), pd.Timestamp("2027-01-08")
    f = live._daily_files("load", pd.Timestamp("2027-01-03"), pd.Timestamp("2027-01-18"))
    assert (f[f["file_date"] < "2027-01-18"].groupby("file_date").size() == 24).all()


def test_a_reply_without_a_date_of_its_own_does_not_stop_later_runs(site):
    reply = site.reply(site.csv(LAST, 9))
    reply.headers = {"Date": "Wed, 06 Jan 2027 14:31:00 GMT"}
    row = live.bronze.store("nyiso", "daily/load/20270106", ".csv", reply)
    assert live._written(row) == pd.Timestamp("2027-01-06 09:31")


def test_an_error_page_is_never_stored(site):
    site.trouble = {"site": "html", "portal": "html"}
    with pytest.raises(requests.RequestException):
        known(site)
    assert live.bronze.read_manifest("nyiso") == []


def test_portal_posting_time_is_the_first_one_seen_and_offline_uses_the_disk(site):
    a = live._portal_files("iso_weather", LAST, LAST)
    site.now = pd.Timestamp("2027-01-15 15:00")
    b = live._portal_files("iso_weather", LAST, LAST)
    site.trouble = {"portal": "down"}
    c = live._portal_files("iso_weather", LAST, LAST, offline=True)
    assert a[0][1] == b[0][1] == c[0][1] == pd.Timestamp("2027-01-06 09:31")


def test_a_forecast_file_rewritten_after_ten_is_read_as_it_was_at_ten(tmp_path, monkeypatch):
    site = Site(tmp_path, monkeypatch)
    head = '"Time Stamp","N.Y.C.","NYISO"\n"01/07/2027 00:00",'
    for moment, value in (("2027-01-06 07:10", 4500), ("2027-01-06 11:30", 4400)):
        live.bronze.store("nyiso", "daily/load_forecast/20270107", ".csv", site.reply(f"{head}{value},15000\n".encode(), pd.Timestamp(moment)))
    assert live._as_posted("load_forecast", pd.Timestamp("2027-01-07")).query("zone == 'N.Y.C.'")["value"].tolist() == [4500]


def test_an_unreadable_bulletin_falls_back_to_the_one_before(monkeypatch):
    asked = []

    def fetch(cycle):
        asked.append(cycle)
        if len(asked) == 1:
            raise ValueError("KNYC not found")
        raise KeyboardInterrupt

    monkeypatch.setattr(live.bulletin, "fetch", fetch)
    with pytest.raises(KeyboardInterrupt):
        live._blend(LAST, LAST)
    assert asked[0] - asked[1] == pd.Timedelta(hours=6)


def test_nyiso_weather_and_solar_files_are_read_in_the_right_units_zone_and_hour(monkeypatch):
    site = {"Vintage Date": "07/15/2027", "Vintage": "Forecast", "Min Temp": 68, "Max Wet Bulb": 77, "Min Wet Bulb": 59}
    noon = {"Time Stamp": "07/15/2027 12:00", "Time Zone": "EDT"}
    files = {
        "iso_weather": pd.DataFrame([{"Station ID": "NYC", "Max Temp": 90, **site}, {"Station ID": "BUF", "Max Temp": 50, **site}]),
        "solar_forecast": pd.DataFrame([{"Zone Name": "N.Y.C.", "MW Value": 300.0, **noon}, {"Zone Name": "WEST", "MW Value": 900.0, **noon}]),
    }
    day = pd.Timestamp("2027-07-14")
    monkeypatch.setattr(live, "_portal_files", lambda report, *_: [(day, day + pd.Timedelta(hours=8), files[report])])
    weather, solar = live._iso_weather(day, day), live._solar(day, day)
    assert weather["site"].tolist() == ["NYC"] and weather[live.load_inputs.WX].iloc[0].tolist() == pytest.approx([32.22, 20, 25, 15], abs=0.01)
    assert solar["solar"].tolist() == [300] and solar["valid_time"].tolist() == [pd.Timestamp("2027-07-15 16:00", tz="UTC")]


# ---- the report ----

def test_the_report_blames_the_line_that_was_edited(world, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("live_report", os.path.join(os.path.dirname(__file__), "..", "scripts", "live_report.py"))
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    monkeypatch.setattr(report, "METHODS", {"main": {"model": "FROZEN MODEL"}})
    live.run(clock=at("2027-02-09 09:35"))
    assert (report.check()["does not count"] == "").all()
    path = live.OUT / "ledger.jsonl"
    path.write_bytes(path.read_bytes().replace(b"09:35:00", b"08:00:00", 1))
    assert report.check()["does not count"].str.contains("ledger line was changed").tolist() == [True, False]
    file = live.file_of("2027-02-10", "other")
    file.write_bytes(file.read_bytes().replace(b"\n", b"\r\n"))  # as git may do on Windows
    assert report.check()["does not count"].iloc[1] == ""
    file.write_bytes(file.read_bytes().replace(b"4000.0", b"4001.0", 1))
    assert report.check()["does not count"].iloc[1] == "file does not match"
    load = pd.Series([1.0, 2, 2, 3, 3, 3, 4])
    assert report.stuck(load).tolist() == [False, False, False, True, True, True, False]


def test_the_report_does_not_take_frozen_code_on_trust(world, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("live_report", os.path.join(os.path.dirname(__file__), "..", "scripts", "live_report.py"))
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    monkeypatch.setattr(report, "METHODS", {"main": {"model": "FROZEN MODEL"}})
    live.run(clock=at("2027-02-09 09:35"))
    path = live.OUT / "ledger.jsonl"
    first, last = path.read_text().splitlines()
    entry = json.loads(last)
    assert entry["frozen_code"]
    path.write_text(first + "\n" + json.dumps({**entry, "model_code_sha256": "0" * 64}) + "\n")
    assert report.check()["does not count"].tolist() == ["", "made with changed code"]
    path.write_text(first + "\n" + json.dumps({**entry, "timing_code_sha256": "0" * 64}) + "\n")
    assert report.check()["does not count"].tolist() == ["", "made with changed code"]
    for key in ("model_code_sha256", "timing_code_sha256"):
        path.write_text(first + "\n" + json.dumps({k: v for k, v in entry.items() if k != key}) + "\n")
        assert report.check()["does not count"].tolist() == ["", "no checksum of the code"]
    path.write_text(first + "\n" + json.dumps({**entry, "made_at": "2027-02-10T00:00:00-05:00"}) + "\n")
    assert report.check()["does not count"].tolist() == ["", "made after the day began"]
    path.write_text(first + "\n" + json.dumps({**entry, "versions": entry["versions"] | {"numpy": "9.9"}}) + "\n")
    assert report.check()["does not count"].tolist() == ["", "made with other package versions"]


@pytest.mark.filterwarnings("error::RuntimeWarning")  # one winter day: June to August has no hours, and must not be scored
def test_the_report_scores_what_the_rules_ask(world, monkeypatch, capsys):
    import importlib.util

    spec = importlib.util.spec_from_file_location("live_report", os.path.join(os.path.dirname(__file__), "..", "scripts", "live_report.py"))
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    # the middle level lies 30 above each value, so the errors are about 10, 20, 40, 80 and 160 MW
    live.SETS |= {"main": {"model": flat(4980.0), "strong_rule": flat(4990.0), "benchmark": flat(5010.0), "iso": flat(5050.0)}, "filter": {"filter": flat(5130.0)}}
    monkeypatch.setattr(live, "FROZEN_FILES", live.FROZEN_FILES | {"filter": ["panel.py"]})
    del live.SETS["other"]
    freeze()
    live.run(clock=at("2027-02-09 09:35"))
    monkeypatch.setattr(live, "now", at("2027-02-12 09:00"))
    hours = world.index[world["local_day"] == DAY]
    monkeypatch.setattr(report, "actual_load", lambda first, last: pd.Series(5000.0 + np.arange(len(hours)) % 2, index=hours))
    asked, compare = [], report.ls.compare

    def watched(x, tables, against):
        result = compare(x, tables, against)
        asked.append((against, result["all hours"]))
        return result

    monkeypatch.setattr(report.ls, "compare", watched)
    good = report.check()
    first = report.score(good, ("main",), "main question")
    report.score(good, ("main", "filter"), "second question", ("strong_rule", "model"))
    rule, model = "ISO, stronger simple rule", "FROZEN MODEL"
    assert [a for a, _ in asked] == [rule, rule, model]
    assert asked[0][1][model]["mae_gain"][0] == pytest.approx(0.5, abs=0.02) and asked[2][1]["BAYESIAN FILTER"]["mae_gain"][0] < 0
    assert "June-August" not in first[rule] and np.isfinite([v for t in first[rule].values() for s in t.values() for v in np.hstack(list(s.values()))]).all()
    printed = capsys.readouterr().out
    assert f"cuts against: {rule}" in printed and "no hours yet: June-August" in printed
    monkeypatch.setattr(report, "expected_high", lambda first, last: pd.Series([3.0, 9.0], index=[DAY, DAY + live.DAY]))
    final = report.final_score(good, pd.Timestamp("2028-03-01"))
    assert final["main"]["left_out"]["season"]["Dec-Feb"] == [89, 90] and final["main"]["left_out"]["expected high temperature"]["not known"] == [363, 363]
    assert (final["main"]["days_due"], final["main"]["days_counting"], final["main"]["june_to_august_not_counting"]) == (365, 1, 92)
    assert final["second"]["answers"]["filter better than model"] == "incomplete: 1 days count, 300 are needed"
    json.dumps(final, allow_nan=False)


def test_a_copy_with_only_the_ledger_says_so_but_one_lost_file_is_still_reported(world, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("live_report", os.path.join(os.path.dirname(__file__), "..", "scripts", "live_report.py"))
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    monkeypatch.setattr(report, "METHODS", {"main": {"model": "FROZEN MODEL"}})
    live.run(clock=at("2027-02-09 09:35"))
    assert not report.ledger_only()
    live.file_of("2027-02-10", "main").unlink()
    assert report.check()["does not count"].tolist() == ["file is missing", ""]
    live.file_of("2027-02-10", "other").unlink()
    assert report.ledger_only() and report.check()["does not count"].tolist() == ["", ""]
    path = live.OUT / "ledger.jsonl"
    path.write_bytes(path.read_bytes().replace(b"09:35:00", b"08:00:00", 1))
    assert "ledger line was changed" in report.check()["does not count"].iloc[0]  # the chain still works without the files


@pytest.fixture
def report():
    import importlib.util

    spec = importlib.util.spec_from_file_location("live_report", os.path.join(os.path.dirname(__file__), "..", "scripts", "live_report.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_answer_needs_300_days_and_both_intervals_above_zero(report):
    def result(mae_low, range_low):
        return {"ISO, stronger simple rule": {"all hours": {"FROZEN MODEL": {"mae_gain": [0.04, mae_low, 0.06], "pinball_gain": [0.05, range_low, 0.07]}}}}

    enough = {"enough_days": True, "days_counting": 300}
    assert report.answer(result(0.01, 0.01), "model", "strong_rule", enough) == "yes"
    assert report.answer(result(-0.01, 0.01), "model", "strong_rule", enough) == report.answer(result(0.01, -0.01), "model", "strong_rule", enough) == "not shown"
    assert report.answer(result(0.01, 0.01), "model", "strong_rule", {"enough_days": False, "days_counting": 299}).startswith("incomplete")


def test_days_are_counted_as_the_rules_say(report):
    days = pd.date_range("2026-12-30", "2027-12-31")
    table = pd.concat([pd.DataFrame({"day": days, "set": s, "does not count": ""}) for s in ("main", "filter")], ignore_index=True)
    table.loc[(table["set"] == "main") & table["day"].between("2027-05-25", "2027-06-10"), "does not count"] = "file is missing"
    table.loc[(table["set"] == "filter") & (table["day"] < "2027-02-20"), "does not count"] = "file is missing"
    main, second = (report.tally(table, sets, pd.Timestamp("2028-03-01")) for sets in (("main",), ("main", "filter")))
    assert (main["days_due"], main["days_counting"], main["days_not_counting"], main["june_to_august_not_counting"], main["enough_days"]) == (365, 348, 17, 10, True)
    assert (second["days_counting"], second["enough_days"]) == (298, False)
    assert report.tally(table, ("main",), pd.Timestamp("2027-01-10"))["days_due"] == 10


@pytest.mark.parametrize("day, hours", [("2027-02-10", 24), ("2027-03-14", 23), ("2027-11-07", 25)])
def test_a_file_must_hold_every_hour_and_level(report, day, hours):
    start = pd.Timestamp(day, tz=EASTERN)
    index = pd.date_range(start, start + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC").rename("valid_time_utc")
    f = pd.DataFrame({f"model_q{round(q * 100):02d}": 5000.0 + 10 * i for i, q in enumerate(live.load_score.LEVELS)}, index=index)
    ok = lambda table: report.whole(table.to_csv().encode(), day, ["model"])  # noqa: E731
    assert len(f) == hours and ok(f)
    assert not ok(f.iloc[1:]) and not ok(pd.concat([f, f.iloc[-1:]])) and not ok(f.drop(columns="model_q95"))
    assert not ok(f.assign(model_q50=np.nan)) and not ok(f.assign(model_q05=9999.0)) and not report.whole(b"", day, ["model"])


@pytest.mark.parametrize("today, labels", [("2027-01-15", ["SO FAR"]), ("2027-04-30", ["SO FAR"]), ("2027-05-01", ["INTERIM"]), ("2027-08-01", ["INTERIM", "SO FAR"])])
def test_only_the_finished_interim_period_may_be_quoted(report, today, labels):
    shown = report.looks(pd.DataFrame({"day": pd.date_range("2027-01-01", "2027-12-31")}), pd.Timestamp(today))
    assert [next(x for x in ("INTERIM", "SO FAR") if x in label) for label, _ in shown] == labels
    assert all(days["day"].max() == pd.Timestamp("2027-04-30") for label, days in shown if "INTERIM" in label)


def test_the_final_score_shows_nothing_if_the_load_cannot_be_had(report, monkeypatch, capsys):
    def down(*_):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(report, "actual_load", down)
    with pytest.raises(requests.ConnectionError):
        report.final_score(pd.DataFrame({"day": [DAY], "set": ["main"], "does not count": [""]}), pd.Timestamp("2028-03-01"))
    assert capsys.readouterr().out == ""


def test_removing_the_oldest_lines_is_noticed(world, report, monkeypatch):
    monkeypatch.setattr(report, "METHODS", {})
    live.run(clock=at("2027-02-09 09:35"))
    path = live.OUT / "ledger.jsonl"
    path.write_bytes(path.read_bytes().splitlines(keepends=True)[1])
    assert report.check()["does not count"].tolist() == ["ledger lines before it were removed"]


def test_a_day_recorded_twice_counts_once(world, report, monkeypatch):
    monkeypatch.setattr(report, "METHODS", {})
    live.run(clock=at("2027-02-09 09:35"))
    path = live.OUT / "ledger.jsonl"
    last = path.read_bytes().splitlines()[1]
    live.bronze.append_jsonl(path, json.loads(last) | {"previous_line_sha256": live.sha(last)})
    assert report.check()["does not count"].str.contains("recorded before").tolist() == [False, False, True]


def test_a_line_that_does_not_count_does_not_block_a_later_good_one(world, report, monkeypatch):
    monkeypatch.setattr(report, "METHODS", {})
    with monkeypatch.context() as m:
        m.setattr(live.platform, "python_version", lambda: "3.9.0")  # the wrong Python, noticed and repaired the same day
        live.run(clock=at("2027-02-09 09:35"))
    for file in live.OUT.glob("*.csv"):
        file.unlink()
    live.run(clock=at("2027-02-09 13:00"))
    assert report.check()["does not count"].tolist() == ["made with other package versions"] * 2 + [""] * 2


def test_the_saved_inputs_reach_back_to_the_fixed_history(world):
    live.run(clock=at("2027-02-09 09:35"))
    kept = pd.read_parquet(live.LIVE / "inputs" / "2027-02-10.other.parquet")
    assert kept["local_day"].min() == live.HISTORY_END - live.DAY and kept["local_day"].max() == DAY


def test_the_frozen_files_and_versions_are_still_the_ones_on_record():
    """An edit to a frozen file ends the 2027 record: this fails before the daily run does it."""
    root = live.Path(live.__file__).resolve().parents[2]
    frozen = json.loads((root / "forecasts" / "frozen.json").read_text(encoding="utf-8"))
    for name in ("main", "filter", "timing"):
        assert live.code_checksums(name) == frozen[name]
    assert live.sha(live.lock_file()) == frozen["lock"]
    pinned = dict(line.split("==") for line in (root / "requirements-lock.txt").read_text(encoding="utf-8").splitlines() if "==" in line)
    assert {k: v for k, v in frozen["versions"].items() if k != "python"} == {k: pinned[k] for k in ("numpy", "pandas", "scipy", "lightgbm")}


# ---- on GitHub in time, and which days are left out ----


@pytest.mark.parametrize("in_time, reason", [(True, ""), (False, "not on GitHub before the day began"), (None, "not known whether it was on GitHub in time")])
def test_a_test_day_counts_only_if_its_line_was_on_github_in_time(world, report, monkeypatch, in_time, reason):
    monkeypatch.setattr(report, "METHODS", {})
    asked = []
    monkeypatch.setattr(OnTime, "before", lambda self, line, moment: asked.append(moment) or in_time)
    live.run(clock=at("2027-02-09 09:35"))
    assert report.check()["does not count"].tolist() == [reason, reason]
    assert set(asked) == {pd.Timestamp("2027-02-10", tz=EASTERN)}
    monkeypatch.setattr(report, "TEST", (pd.Timestamp("2027-03-01"), report.TEST[1]))  # then it is a practice day
    assert report.check()["does not count"].tolist() == ["", ""]


@pytest.fixture
def march_2028(world, report, monkeypatch, tmp_path):
    """One saved day and everything the final score needs, on 2 March 2028."""
    live.SETS |= {"main": {"model": flat(4980.0), "strong_rule": flat(4990.0), "benchmark": flat(5010.0), "iso": flat(5050.0)}, "filter": {"filter": flat(5130.0)}}
    monkeypatch.setattr(live, "FROZEN_FILES", live.FROZEN_FILES | {"filter": ["panel.py"]})
    del live.SETS["other"]
    freeze()
    live.run(clock=at("2027-02-09 09:35"))
    hours = world.index[world["local_day"] == DAY]
    load = pd.Series(5000.0 + np.arange(len(hours)) % 2, index=hours)
    load.iloc[2:6] = 5000.0  # stuck: with its neighbour a run of five
    monkeypatch.setattr(report, "actual_load", lambda first, last: load)
    monkeypatch.setattr(report, "expected_high", lambda first, last: pd.Series([3.0], index=[DAY]))
    monkeypatch.setattr(report.bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    (tmp_path / "data" / "audit").mkdir(parents=True)
    kept, real = tmp_path / "data" / "audit" / "load_2027.json", live.Path(report.__file__).resolve().parents[1]
    monkeypatch.setattr(report, "Path", lambda _: real / "scripts" / "live_report.py")
    return kept


def test_the_final_score_waits_for_githubs_list_and_is_made_once(march_2028, report, monkeypatch, capsys):
    monkeypatch.setattr(OnTime, "problem", "GitHub is down")
    with pytest.raises(SystemExit, match="made once"):
        report.main(["--score"])
    monkeypatch.setattr(OnTime, "problem", None)
    monkeypatch.setattr(OnTime, "before", lambda self, line, moment: None)
    with pytest.raises(SystemExit, match="waits for uploads"):
        report.main(["--score"])
    assert not march_2028.exists() and "better than" not in capsys.readouterr().out
    monkeypatch.setattr(OnTime, "before", lambda self, line, moment: True)
    with pytest.raises(SystemExit) as end:
        report.main(["--score"])
    kept = json.loads(march_2028.read_text())
    assert end.value.code is None and kept["scored_on"] == "2028-03-02" and len(kept["code"]) == 3 and "model better than strong_rule? incomplete" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="made only once"):
        report.main(["--score"])


def test_after_thirty_days_the_saved_list_decides(march_2028, report, monkeypatch):
    monkeypatch.setattr(OnTime, "problem", "GitHub's list is gone")
    monkeypatch.setattr(live, "now", at("2028-03-30 12:00"))
    with pytest.raises(SystemExit, match="waits"):
        report.main(["--score"])
    monkeypatch.setattr(live, "now", at("2028-03-31 12:00"))
    with pytest.raises(SystemExit):
        report.main(["--score"])
    assert march_2028.exists()


def test_nothing_is_shown_if_the_result_cannot_be_kept(march_2028, report, monkeypatch, capsys):
    monkeypatch.setattr(report.os, "replace", lambda a, b: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError):
        report.main(["--score"])
    assert "better than" not in capsys.readouterr().out and not march_2028.exists()


def test_changed_scoring_code_makes_no_final_score(march_2028, report, monkeypatch):
    real = live.code_checksums
    monkeypatch.setattr(live, "code_checksums", lambda name: {**real(name), "load_score.py": "0"})
    with pytest.raises(SystemExit, match="not the frozen ones"):
        report.main(["--score"])
    assert not march_2028.exists()


def test_what_does_not_count_is_not_scored(march_2028, report, monkeypatch):
    """The day after is in the ledger but does not count and has no file; five hours of the first day are stuck."""
    good = report.check()
    table = pd.concat([good, good.assign(day=DAY + live.DAY, **{"does not count": "file is missing"})], ignore_index=True)
    table.attrs = good.attrs
    monkeypatch.setattr(report, "check", lambda: table)
    monkeypatch.setattr(live, "now", at("2027-02-13 09:00"))
    report.main(["--score"])
    final = report.final_score(table, pd.Timestamp("2028-03-01"))
    assert final["main"]["days_counting"] == 1 and final["main"]["scores"]["ISO, stronger simple rule"]["all hours"]["FROZEN MODEL"]["hours"] == 24 - 5


def test_the_days_left_out_are_described(report):
    days = pd.date_range("2027-01-01", "2027-12-31")
    counts = pd.Series(~((days.month == 7) & (days.day <= 10)), index=days)
    hours = pd.date_range("2027-01-01 05:00", "2028-01-01 04:00", freq="h", tz="UTC")
    local = hours.tz_convert(EASTERN)
    load = pd.Series(np.where((local.month == 7) & (local.day <= 10) & (local.hour == 17), 9999.0, 5000.0 + local.dayofyear), index=hours)
    out = report.left_out(counts, load, pd.Series(np.arange(364.0), index=days[:364]))
    assert out["month"]["July"] == [10, 31] and out["month"]["June"] == [0, 30] and out["season"] == {"Dec-Feb": [0, 90], "Mar-May": [0, 92], "Jun-Aug": [10, 92], "Sep-Nov": [0, 91]}
    peaks = out["highest load of the day"]
    assert peaks["highest quarter"][0] == peaks["highest 5%"][0] == 10 and sum(peaks[k][1] for k in peaks if "quarter" in k) == 365
    assert out["expected high temperature"]["not known"] == [0, 1] and out["expected high temperature"]["third quarter"][0] == 9
    assert set(report.left_out(counts)) == {"month", "season"}


def test_the_expected_high_is_the_one_forecast_the_day_before(report, monkeypatch):
    asked, d = [], pd.Timestamp("2027-07-01")
    rows = [(d - live.DAY, d, "forecast", 30.0), (d - live.DAY, d, "forecast", 32.0), (d - live.DAY, d + live.DAY, "forecast", 99.0), (d, d, "actual", 99.0), (d, d + live.DAY, "forecast", 20.0)]
    monkeypatch.setattr(live, "_iso_weather", lambda a, b: asked.append((a, b)) or pd.DataFrame(rows, columns=["file_date", "date", "kind", "tmax"]))
    assert report.expected_high(d, d + live.DAY).to_dict() == {d: 31.0, d + live.DAY: 20.0} and asked == [(d - live.DAY, d)]

    def portal_gone(a, b, offline=False):
        if not offline:
            raise requests.ConnectionError("gone")
        return pd.DataFrame(rows, columns=["file_date", "date", "kind", "tmax"])

    monkeypatch.setattr(live, "_iso_weather", portal_gone)
    assert report.expected_high(d, d + live.DAY)[d] == 31.0


# ---- what each line says about sources and packages ----


def test_source_times_name_the_file_that_was_used(tmp_path, monkeypatch):
    site = Site(tmp_path, monkeypatch)
    day = pd.Timestamp("2027-01-07")
    put = lambda source, key, written: live.bronze.store(source, key, ".csv", site.reply(f"{key}{written}".encode(), pd.Timestamp(written)))  # noqa: E731
    put("nyiso", "daily/load/20270106", "2027-01-06 09:19")
    put("nyiso", "daily/load_forecast/20270107", "2027-01-06 07:10")
    put("nyiso", "daily/load_forecast/20270107", "2027-01-06 11:30")  # rewritten after ten: the run reads the one before
    put("nyiso", "portal/iso_weather/20270106", "2027-01-06 08:01")
    put(live.weather.SOURCE, "nbm_text/2027010600", "2027-01-06 10:40")  # too late
    put(live.weather.SOURCE, "nbm_text/2027010518", "2027-01-05 14:20")
    times = live.source_times(day)
    assert {k: v and v["published"] for k, v in times.items()} == {
        "load": "2027-01-06T14:19:00+00:00", "ISO load forecast": "2027-01-06T12:10:00+00:00", "NYISO weather forecast": "2027-01-06T13:01:00+00:00",
        "solar forecast": None, "National Weather Service blend": "2027-01-05T19:20:00+00:00"}
    assert times["load"]["retrieved"].endswith("+00:00")
    put("nyiso", "load/202702", "2027-02-01 09:00")  # only the monthly file can be had
    assert live.source_times(pd.Timestamp("2027-02-02"))["load"]["published"] == "2027-02-01T14:00:00+00:00"


def test_each_line_holds_source_times_and_packages_and_trouble_there_costs_nothing(world, monkeypatch):
    def broken(day):
        raise KeyError("last_modified")

    monkeypatch.setattr(live, "source_times", broken)
    entry = live.run(clock=at("2027-02-09 09:35"))[0]
    assert "KeyError" in entry["sources"]["error"] and entry["lock_sha256"] == live.sha(live.lock_file()) and entry["system"]
    with monkeypatch.context() as m:
        m.setattr(live.bronze, "ROOT", live.LIVE)  # no package list there
        assert live.lock_file() == b"" and live.unlike_lock() == {}
    monkeypatch.setattr(live, "lock_file", lambda: b"# list\nnumpy==0.1\nno-such-package==1.0\n")
    assert live.unlike_lock() == {"numpy": live.version("numpy"), "no-such-package": None}


@pytest.mark.parametrize("content", [b"colorama==0.4.6 ; sys_platform == \"win32\"\n", "numpy==2.2.6\n".encode("utf-16"), "# caf\xe9\n".encode("latin-1"), None])
def test_an_unreadable_package_list_costs_nothing(world, monkeypatch, content):
    def read():
        if content is None:
            raise PermissionError("in use")
        return content

    monkeypatch.setattr(live, "lock_file", read)
    entries = live.run(clock=at("2027-02-09 09:35"))
    assert len(entries) == 2 and set(entries[0]) >= {"lock_sha256", "unlike_lock"}


def test_a_weather_file_with_a_new_layout_costs_the_source_and_not_the_day(monkeypatch):
    """On the last try only: before that the run stops, so that a repair or a later file can still help."""
    day, tried = pd.Timestamp("2027-01-07"), []

    def changed(first, last, offline=False):
        tried.append(offline)
        raise KeyError("Max Temp")

    hours = pd.date_range("2027-01-01 05:00", periods=24 * 7, freq="h", tz="UTC")
    local = hours.tz_convert(EASTERN).tz_localize(None)
    load = pd.DataFrame({"zone": "N.Y.C.", "valid_time": hours, "value": 5000.0})
    files = pd.DataFrame({"zone": "N.Y.C.", "valid_time": hours, "value": 5000.0, "file_date": day, "file_mtime": day - pd.Timedelta(hours=17), "local_time": local})
    load.attrs["absent"] = files.attrs["absent"] = []
    empty = {k: pd.DataFrame({c: pd.Series([], dtype="datetime64[ns]") for c in cols}) for k, cols in {"iso_files": list(files), "iso_weather": ["file_date"], "solar": ["file_date"], "blend": ["local_day"]}.items()}
    panel = pd.DataFrame({"load": [1.0], "local_day": [pd.Timestamp("2026-11-30")], "local_hour": [0], "decision_time": [pd.Timestamp("2026-11-29 15:00")]}, index=pd.DatetimeIndex(["2026-11-30 05:00"], tz="UTC"))
    monkeypatch.setattr(live.load_inputs, "load_silver", lambda: (panel, empty))
    monkeypatch.setattr(live, "_daily_files", lambda report, *a: load if report == "load" else files)
    monkeypatch.setattr(live, "_iso_weather", changed)
    monkeypatch.setattr(live, "_solar", lambda *a, **k: pd.DataFrame({"file_date": [day]}))
    monkeypatch.setattr(live, "_blend", lambda *a, **k: pd.DataFrame({"local_day": [day]}))
    built = []
    monkeypatch.setattr(live.load_inputs, "build", lambda p, tables: built.append(tables) or p)
    with pytest.raises(KeyError):
        live.inputs(day)
    x = live.inputs(day, last_try=True)
    assert tried == [False, False, True] and x.attrs["failed_downloads"] == ["iso_weather: KeyError"] and built[0]["iso_weather"].empty
