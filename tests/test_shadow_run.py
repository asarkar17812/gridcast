"""The practice run: it stays out of the official folder, and its comparison notices what differs."""
import importlib.util
import json
import shutil
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import live
from gridcast.ingestion import bronze

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "shadow_run.py"
DAY = pd.Timestamp("2027-02-10")


@pytest.fixture
def script(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("shadow_run", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    home = tmp_path / "home"
    (home / "forecasts").mkdir(parents=True)
    (home / "forecasts" / "frozen.json").write_text("{}")
    monkeypatch.setattr(live, "OUT", home / "forecasts")
    monkeypatch.setattr(live, "LIVE", home / "live")
    monkeypatch.setattr(live, "SETS", {"main": {"model": lambda xt, yt, rows: np.tile(np.arange(7.0), (len(rows), 1))}})
    monkeypatch.setattr(live, "FROZEN_FILES", {"main": [], "timing": [], "download": []})
    monkeypatch.setattr(bronze, "ROOT", home)
    monkeypatch.setattr(bronze, "BRONZE", tmp_path / "bronze")
    monkeypatch.setattr(module, "FROZEN", home / "forecasts" / "frozen.json")
    return module


def table():
    hours = pd.date_range("2027-02-08 05:00", periods=72, freq="h", tz="UTC", name="valid_time")
    local = hours.tz_convert(live.EASTERN)
    return pd.DataFrame({"load": 5000.0, "iso": 5000.0, "local_hour": local.hour, "local_day": pd.to_datetime(local.strftime("%Y-%m-%d"))}, index=hours)


def saved(folder, x, system, change=0.0, day=DAY):
    """One forecast in ``folder``, as the daily run leaves it."""
    out, home = live.OUT, live.LIVE
    live.OUT, live.LIVE = folder / "forecasts", folder / "data" / "live"
    live.LIVE.mkdir(parents=True, exist_ok=True)
    live.OUT.mkdir(parents=True, exist_ok=True)
    (live.OUT / "frozen.json").write_text("{}")
    if not (live.LIVE / "train_2027-02.parquet").exists():  # fixed at the month's first forecast
        x.iloc[:24].to_parquet(live.LIVE / "train_2027-02.parquet")
    f = live.forecast(x, day, live.SETS["main"])
    f["model_q50"] += change
    live.save(f, "main", x, day, pd.Timestamp(f"{day - pd.Timedelta(days=1):%Y-%m-%d} 09:35", tz=live.EASTERN), [])
    path = live.OUT / "ledger.jsonl"
    path.write_text("".join(json.dumps(e | {"system": system}) + "\n" for e in live.ledger()))
    live.OUT, live.LIVE = out, home


def test_the_official_folders_are_refused(script, tmp_path):
    official = tmp_path / "official"
    for folder in (live.OUT, live.OUT.parent, live.OUT / "x", live.OUT.parent / "data", live.LIVE, official, official / "forecasts"):
        with pytest.raises(SystemExit, match="overlaps"):
            script.own_folder(folder, official)


def test_a_ledger_from_another_system_is_refused_and_left_alone(script, tmp_path):
    ledger = tmp_path / "shadow" / "forecasts" / "ledger.jsonl"
    ledger.parent.mkdir(parents=True)
    for line in ('{"day": "2026-12-25"}\n', '{"system": "Solaris sparc"}\n'):
        ledger.write_text(line)
        with pytest.raises(SystemExit, match="must not add to it"):
            script.own_folder(tmp_path / "shadow", tmp_path / "official")
        assert ledger.read_text() == line
    ledger.write_text(json.dumps({"system": script.HERE}) + "\n")
    script.own_folder(tmp_path / "shadow", tmp_path / "official")
    assert live.OUT == ledger.parent


def test_a_copy_of_the_downloads_that_was_cut_off_starts_again(script, tmp_path, monkeypatch):
    source = tmp_path / "from"
    for name in ("nyiso", "weather"):
        (source / name).mkdir(parents=True)
        (source / name / "a.csv").write_text(name)
        (source / name / "manifest.jsonl").write_text('{"key": "a"}\n' * 50)

    def full(path, data):
        path.write_bytes(data[:100])
        raise OSError("disk full")

    real, copy = live._write, script.shutil.copytree
    monkeypatch.setattr(live, "_write", full)
    with pytest.raises(OSError):
        script.seed(source)
    assert not bronze.manifest_path("nyiso").exists()
    monkeypatch.setattr(live, "_write", real)

    def meanwhile(*a, **k):
        copy(*a, **k)
        with (source / "nyiso" / "manifest.jsonl").open("a") as f:
            f.write('{"key": "downloaded while copying"}\n')

    monkeypatch.setattr(script.shutil, "copytree", meanwhile)
    script.seed(source)
    assert len(bronze.read_manifest("nyiso")) == 50 == len(bronze.read_manifest("weather"))  # nothing listed whose file may be missing
    (bronze.BRONZE / "nyiso" / "a.csv").write_text("newer")
    script.seed(source)
    assert (bronze.BRONZE / "nyiso" / "a.csv").read_text() == "newer"


@pytest.mark.parametrize("load, change, code, words", [
    (5000.0, 0.0, 0, "inputs equal; training table equal; forecasts within 0.0000 MW, same file byte for byte"),
    (5000.0 + 1e-11, 0.0, 3, "inputs equal up to rounding: load"),
    (5000.0 + 1e-11, 0.0, 3, "The newest 1 of 1 shared days agree without a break. The rule for a move asks for 7: NOT MET yet."),
    (5000.0 + 1e-8, 0.0, 1, "inputs DIFFERENT: load"),
    (5000.1, 0.0, 1, "inputs DIFFERENT: load (72, up to 0.1)"),
    (np.nan, 0.0, 1, "inputs DIFFERENT: load"),
    (5000.0, 0.9, 0, "forecasts within 0.9000 MW;"),
    (5000.0, 1.1, 1, "forecasts within 1.1000 MW;"),
])
def test_the_comparison_notices_what_differs(script, tmp_path, load, change, code, words, capsys):
    saved(tmp_path / "official", table(), "Windows AMD64")
    saved(tmp_path / "shadow", table().assign(load=load), script.HERE, change)
    shutil.move(tmp_path / "shadow" / "data" / "live", tmp_path / "shadow" / "live")
    script.own_folder(tmp_path / "shadow", tmp_path / "official")
    assert script.compare(tmp_path / "official") == code and words in capsys.readouterr().out


def pair(script, tmp_path, mine=None):
    """The same day saved officially and by the shadow, which may have had other inputs."""
    saved(tmp_path / "official", table(), "Windows AMD64")
    saved(tmp_path / "shadow", table() if mine is None else mine, script.HERE)
    shutil.move(tmp_path / "shadow" / "data" / "live", tmp_path / "shadow" / "live")
    script.own_folder(tmp_path / "shadow", tmp_path / "official")
    return tmp_path / "official"


def test_tables_are_compared_whole(script):
    x = table()
    hole = x.copy()
    hole.iloc[:9, 0] = np.nan
    for a, b in ((x, hole), (hole, x), (x, x.iloc[:48]), (x.iloc[24:], x), (x.assign(extra=1.0), x), (x, x.assign(extra=1.0)), (x, x.shift(72, freq="h")), (x, pd.concat([x, x.iloc[:1]]))):
        assert script.verdict(a, b)[0] == 1
    assert script.verdict(hole, hole.copy()) == (0, "equal")
    rounded = hole.assign(iso=hole["iso"] + 1e-11)
    assert script.verdict(rounded, hole)[0] == 3 and script.verdict(rounded, x)[0] == 1


@pytest.mark.parametrize("side, path", [("official", "forecasts/2027-02-10.main.csv"), ("official", "data/live/inputs/2027-02-10.main.parquet"), ("official", "data/live/train_2027-02.parquet"),
                                        ("shadow", "forecasts/2027-02-10.main.csv"), ("shadow", "live/inputs/2027-02-10.main.parquet"), ("shadow", "live/train_2027-02.parquet")])
def test_files_that_do_not_match_their_own_ledger_are_not_compared(script, tmp_path, side, path, capsys):
    official = pair(script, tmp_path)
    assert script.compare(official) == 0
    file = tmp_path / side / path
    file.write_bytes(file.read_bytes() + b" ")
    assert script.compare(official) == 1 and f"{side} {file.name}" in capsys.readouterr().out


def test_an_unfinished_day_and_a_missing_set_are_said_and_are_no_success(script, tmp_path, monkeypatch, capsys):
    official = pair(script, tmp_path)
    final = live.file_of("2027-02-10", "main")
    final.rename(final.with_suffix(".away"))
    assert script.compare(official) == 2 and "not finished yet" in capsys.readouterr().out
    final.with_suffix(".away").rename(final)
    with (official / "forecasts" / "ledger.jsonl").open("a") as f:
        f.write(json.dumps({"day": "2027-02-10", "set": "filter"}) + "\n{cut off")
    assert script.compare(official) == 2
    said = capsys.readouterr().out
    assert "the shadow lacks 2027-02-10 filter" in said and "cannot be read" in said


@pytest.mark.parametrize("days, bad, gone, words, code", [
    (7, None, None, "The newest 7 of 7 shared days agree without a break. The rule for a move asks for 7: met here.", 0),
    (6, None, None, "The newest 6 of 6 shared days agree without a break. The rule for a move asks for 7: NOT MET yet.", 0),
    (8, 7, None, "The newest 0 of 8 shared days", 1),  # the newest day fails: the count starts again
    (8, 1, None, "The newest 6 of 8 shared days", 1),
    (8, 0, None, "The newest 7 of 8 shared days agree without a break. The rule for a move asks for 7: met here.", 1),  # an older one is still reported
    (8, None, 3, "Days in between that only the official run made: 2027-02-13", 0),
])
def test_the_rule_asks_for_the_newest_shared_days_without_a_break(script, tmp_path, days, bad, gone, words, code, capsys):
    for n in range(days):
        day = DAY + pd.Timedelta(days=n)
        x = table().shift(n, freq="D")
        x["local_day"] += pd.Timedelta(days=n)
        saved(tmp_path / "official", x, "Windows AMD64", day=day)
        if n != gone:
            saved(tmp_path / "shadow", x, script.HERE, 1.1 if n == bad else 0.0, day)
    shutil.move(tmp_path / "shadow" / "data" / "live", tmp_path / "shadow" / "live")
    script.own_folder(tmp_path / "shadow", tmp_path / "official")
    assert script.compare(tmp_path / "official") == code
    assert words in capsys.readouterr().out


def test_the_mix_is_made_in_the_shadows_own_folder(script, tmp_path, monkeypatch):
    """With a stand-in for mix_forecast.py, whose packages the daily run does not have."""
    said, made = [], {"day": "2027-02-10"}
    mix = types.SimpleNamespace(home=lambda: tmp_path / "official", PATIENCE=20, get_model=lambda: [], log=said.append)
    mix.run = lambda patience: (mix.home(), live.OUT, live.LIVE) == tuple(tmp_path / "shadow" / n for n in ("mix", "forecasts", "live")) and patience == 20 and made
    monkeypatch.setitem(sys.modules, "mix_forecast", mix)
    assert script.main(["--shadow", str(tmp_path / "shadow"), "--official", str(tmp_path / "official"), "--mix"]) == 0 and said == ["saved 2027-02-10"]
    made = None
    assert script.mix(tmp_path / "shadow") == 0 and said[1:] == ["already saved, nothing to do"]

    def fails(patience):
        raise RuntimeError("no forecast of 10:00")

    mix.run = fails
    assert script.mix(tmp_path / "shadow") == 1 and "no forecast of 10:00" in said[-1]


def test_the_official_second_copy_never_receives_a_shadow_day(script, tmp_path):
    copy, places = tmp_path / "copy", ["--shadow", str(tmp_path / "shadow"), "--official", str(tmp_path / "official")]
    copy.mkdir()
    (copy / "ledger.jsonl").write_text('{"system": "Solaris sparc"}\n')
    with pytest.raises(SystemExit, match="must not add to it"):
        script.main([*places, "--copy-to", str(copy)])
    with pytest.raises(SystemExit, match="overlaps"):
        script.main([*places, "--copy-to", str(tmp_path / "official" / "copy")])
    assert not (tmp_path / "shadow").exists() and len(list(copy.iterdir())) == 1


def test_a_shadow_run_keeps_a_second_copy_and_says_if_only_that_failed(script, tmp_path, monkeypatch):
    monkeypatch.setattr("gridcast.second_copy.HISTORY", {})
    places = ["--shadow", str(tmp_path / "shadow"), "--official", str(tmp_path / "official"), "--copy-to"]
    home = live.OUT, live.LIVE

    def run():
        x = table()
        live.LIVE.mkdir(parents=True, exist_ok=True)
        x.iloc[:24].to_parquet(live.LIVE / "train_2027-02.parquet")
        return [live.save(live.forecast(x, DAY, live.SETS["main"]), "main", x, DAY, pd.Timestamp("2027-02-09 09:35", tz=live.EASTERN), [])]

    monkeypatch.setattr(live, "run", run)
    assert script.main([*places, str(tmp_path / "copy")]) == 0
    assert sorted(p.relative_to(tmp_path / "copy").as_posix() for p in (tmp_path / "copy").rglob("*.*")) == ["2027-02-10.main.csv", "inputs/2027-02-10.main.parquet", "ledger.jsonl", "train_2027-02.parquet"]
    monkeypatch.setattr(live, "run", lambda: [])
    live.OUT, live.LIVE = home  # as in a new process
    assert script.main([*places, str(tmp_path / "no such disk" / "copy")]) == 2


def test_a_shadow_run_stops_before_it_saves_on_an_unfit_disk(script, tmp_path, monkeypatch):
    monkeypatch.setattr(script.storage, "broken_promises", lambda folder: ["two runs can hold the lock at once"])
    monkeypatch.setattr(live, "run", lambda: pytest.fail("must not run"))
    assert script.main(["--shadow", str(tmp_path / "shadow"), "--official", str(tmp_path / "official")]) == 1
    assert "two runs can hold the lock at once" in (tmp_path / "shadow" / "live" / "run.log").read_text(encoding="utf-8")


def test_nothing_to_compare_is_not_a_success(script, tmp_path):
    script.own_folder(tmp_path / "shadow", tmp_path / "official")
    assert script.compare(tmp_path / "official") == 2


def test_two_shadow_runs_do_not_prepare_the_folder_at_once(script, tmp_path, monkeypatch):
    monkeypatch.setattr(live, "run", lambda: pytest.fail("must not run"))
    monkeypatch.setattr(script, "seed", lambda folder: pytest.fail("must not copy"))
    here = live.LIVE
    live.LIVE = tmp_path / "shadow" / "live"
    with live.only_one_run():
        live.LIVE = here
        assert script.main(["--shadow", str(tmp_path / "shadow"), "--official", str(tmp_path / "official"), "--seed", str(tmp_path)]) == 1
    assert "another run is in progress" in (tmp_path / "shadow" / "live" / "run.log").read_text(encoding="utf-8")


def test_a_replay_sees_only_files_fetched_by_the_official_minute(script, tmp_path, monkeypatch):
    x = table()
    x.loc[x["local_day"] == DAY, "load"] = np.nan
    official = tmp_path / "official"
    saved(official, x, "Windows AMD64")
    rows = [{"key": "early", "retrieved_at": "2027-02-09T14:35:00+00:00"}, {"key": "late", "retrieved_at": "2027-02-09T14:35:01+00:00"}]
    monkeypatch.setattr(bronze, "read_manifest", lambda source: rows)
    seen = []

    def inputs(day, last_try=False):
        seen.append([r["key"] for r in bronze.read_manifest("nyiso")])
        out = x.copy()
        out.attrs |= {"iso_edition": "2027-02-10", "failed_downloads": ["all"], "holes": []}
        return out

    monkeypatch.setattr(live, "inputs", inputs)
    monkeypatch.setattr(live, "source_times", lambda day: {})
    monkeypatch.setattr(live, "gaps", lambda x, day: [])
    monkeypatch.setattr(live, "training_table", lambda x, day, folder=None: x.iloc[:24])
    monkeypatch.setattr(script.requests.adapters.HTTPAdapter, "send", None)
    monkeypatch.setattr(bronze.time, "sleep", None)
    before = {p: p.read_bytes() for p in official.rglob("*") if p.is_file()}
    assert script.main(["--replay", "2027-02-10", "--official", str(official), "--shadow", str(tmp_path / "none")]) == 0
    assert seen == [["early"]] and {p: p.read_bytes() for p in official.rglob("*") if p.is_file()} == before
