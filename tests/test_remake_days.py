"""Making saved days again: a true copy passes, and every way of being wrong is noticed. Nothing here needs Windows."""
import json
import runpy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import live
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

ROOT = Path(__file__).resolve().parents[1]


def flat(value):
    return lambda xt, yt, rows: np.tile(value + rows["local_hour"].to_numpy()[:, None] + np.arange(len(LEVELS)) * 10.0, 1)


@pytest.fixture
def remake(tmp_path, monkeypatch):
    """The command with nine saved days, 28 January to 5 February 2027, as ``live.save`` leaves them."""
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    monkeypatch.setattr(live, "LIVE", tmp_path / "live")
    monkeypatch.setattr(live, "SETS", {"main": {"model": flat(5000.0)}, "filter": {"filter": flat(4000.0)}})
    monkeypatch.setattr(live, "FROZEN_FILES", {"main": ["baselines.py"], "filter": ["panel.py"], "timing": ["timeutil.py"]})
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(bronze, "SILVER", tmp_path / "silver")
    monkeypatch.setattr(live, "unlike_lock", dict)
    (live.LIVE / "inputs").mkdir(parents=True)
    live.OUT.mkdir()
    bronze.SILVER.mkdir()
    (tmp_path / "data" / "audit").mkdir(parents=True)
    command = runpy.run_path(str(ROOT / "scripts" / "remake_days.py"))
    versions = {p: live.version(p) for p in ("numpy", "pandas", "scipy", "lightgbm")} | {"python": live.platform.python_version()}
    (live.OUT / "frozen.json").write_text(json.dumps({s: live.code_checksums(s) for s in ("main", "filter", "timing")} | {"versions": versions}))
    hours = pd.date_range("2027-01-28", "2027-02-06", freq="h", inclusive="left", tz=EASTERN).tz_convert("UTC")
    local = hours.tz_convert(EASTERN)
    x = pd.DataFrame({"load": 5000.0, "iso": 5000.0, "local_hour": local.hour, "local_day": pd.to_datetime(local.strftime("%Y-%m-%d"))}, index=hours)
    x.assign(local_day=x["local_day"] - pd.Timedelta(days=30)).to_parquet(bronze.SILVER / "load_inputs.parquet")
    (tmp_path / "data" / "audit" / "load_frozen.txt").write_text(f"noted\n{live.sha((bronze.SILVER / 'load_inputs.parquet').read_bytes())} *data/silver/load_inputs.parquet\n")
    lines = []
    for month in ("2027-01", "2027-02"):
        x.iloc[:24].to_parquet(live.LIVE / f"train_{month}.parquet")
    for day in x["local_day"].unique():
        for name in live.SETS:
            text, snapshot, training = f"{day:%Y-%m-%d}", live.LIVE / "inputs" / f"{day:%Y-%m-%d}.{name}.parquet", live.LIVE / f"train_{day:%Y-%m}.parquet"
            x[x["local_day"] <= day].to_parquet(snapshot)
            table = live.forecast(x, day, live.SETS[name]).round(2).to_csv(lineterminator="\n").encode()
            live.file_of(text, name).write_bytes(table)
            lines.append({"day": text, "set": name, "forecast_sha256": live.sha(table), "inputs_sha256": live.sha(snapshot.read_bytes()), "training_sha256": live.sha(training.read_bytes())})
    write(lines)
    return command["saved_days"]


def write(lines):
    """A ledger in which every line holds the checksum of the one before it."""
    text = []
    for e in lines:
        text.append(json.dumps(e | {"previous_line_sha256": live.sha(text[-1].encode()) if text else None}))
    (live.OUT / "ledger.jsonl").write_bytes(("\n".join(text) + "\n").encode())


def rewrite(change):
    write(change(live.ledger()))


def shifted(day, name, mw):
    """Move one level of a saved forecast, in the file and in the ledger."""
    path = live.file_of(day, name)
    f = pd.read_csv(path, index_col=0)
    f[f.columns[-1]] += mw
    path.write_bytes(f.round(2).to_csv(lineterminator="\n").encode())
    rewrite(lambda lines: [{**e, "forecast_sha256": live.sha(path.read_bytes())} if (e["day"], e["set"]) == (day, name) else e for e in lines])


def test_true_copies_pass_and_nothing_is_written(remake, tmp_path, capsys):
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert remake(False) == 0
    said = capsys.readouterr().out
    assert said.count("same file byte for byte") == 14 and "2027-01-30" in said and "2027-01-29" not in said  # 5 February days and two before
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_the_newest_seven_must_reach_a_second_month(remake):
    days = runpy.run_path(str(ROOT / "scripts" / "remake_days.py"))
    many = [f"2027-03-{d:02d}" for d in range(1, 11)] + ["2027-02-27", "2027-02-28"]
    assert days["deciding"](many) == sorted(many)[1:]  # ten days of March, so an eleventh is needed
    assert not days["enough"](many[:10]) and days["enough"](many) and not days["enough"](many[-3:])
    rewrite(lambda lines: lines[-10:])
    assert remake(False) == 2


def test_the_nightly_look_takes_only_the_newest_days_and_asks_for_no_second_month(remake, capsys):
    rewrite(lambda lines: lines[-10:])  # five days of February
    assert remake(False, 3) == 0
    said = capsys.readouterr().out
    assert said.count("same file byte for byte") == 6 and "2027-02-03" in said and "2027-02-02" not in said and "move" not in said
    shifted("2027-02-04", "filter", 50.0)
    assert remake(False, 3) == 1 and "ABOVE THE LIMIT" in capsys.readouterr().out
    rewrite(lambda lines: [e for e in lines if e["set"] == "main"])
    assert remake(False, 3) == 1  # a set without any saved day


@pytest.mark.parametrize("kept", [[], ["2027-02-05"], ["2027-01-28", "2027-01-29"]])
def test_every_set_needs_its_own_days(remake, kept):
    """Trouble with one set never stops the other from being saved, so a day may lack one."""
    rewrite(lambda lines: [e for e in lines if e["set"] == "main" or e["day"] in kept])
    assert remake(False) == 2


def test_days_of_one_set_reach_further_back_if_it_has_gaps(remake):
    rewrite(lambda lines: [e for e in lines if e["set"] == "main" or e["day"] not in ("2027-02-04", "2027-02-05")])
    assert remake(False) == 0
    shifted("2027-01-28", "filter", 50.0)  # now among the filter's newest seven, not among the main model's
    assert remake(False) == 1


@pytest.mark.parametrize("shift, code", [(0.9, 0), (1.1, 1)])
def test_the_limit_is_one_megawatt_on_average(remake, shift, code, capsys):
    for name in live.SETS:
        shifted("2027-02-03", name, shift)
    assert remake(False) == code
    assert ("ABOVE THE LIMIT" in capsys.readouterr().out) == bool(code)


def test_files_that_are_not_the_ledgers_are_refused(remake, capsys):
    with live.file_of("2027-02-03", "main").open("ab") as f:
        f.write(b"\n")
    (live.LIVE / "inputs" / "2027-02-04.filter.parquet").unlink()
    assert remake(False) == 1
    said = capsys.readouterr().out
    assert "2027-02-03 main    CANNOT BE CHECKED: 2027-02-03.main.csv differs from the ledger" in said and "2027-02-04 filter  CANNOT BE CHECKED: 2027-02-04" in said and "is missing" in said


def test_a_day_recorded_twice_counts_by_the_line_its_files_match(remake):
    rewrite(lambda lines: [*lines[:-1], {**lines[-1], "forecast_sha256": "of a lost draft"}, lines[-1]])
    assert remake(False) == 0


def test_a_changed_ledger_is_noticed(remake, capsys):
    path = live.OUT / "ledger.jsonl"
    path.write_bytes(path.read_bytes().replace(b'"day": "2027-02-02"', b'"day": "2027-02-02", "more": 1', 1))
    assert remake(False) == 1
    assert "the ledger was changed or cut after its line for 2027-02-02" in capsys.readouterr().out


@pytest.mark.parametrize("change", ["another", "missing"])
def test_another_history_is_named(remake, change, capsys):
    path = bronze.SILVER / "load_inputs.parquet"
    path.write_bytes(b"another") if change == "another" else path.unlink()
    monthly = remake.__globals__["history"]
    remake.__globals__["history"] = lambda: pd.DataFrame({"local_day": pd.to_datetime([])})
    assert remake(False) == 1 and remake.__globals__["tested_year"](2026) == 1
    remake.__globals__["history"] = monthly
    assert capsys.readouterr().out.count("PROBLEM: load_inputs.parquet is") == 2


def test_other_code_or_versions_are_refused(remake, monkeypatch, capsys):
    monkeypatch.setattr(live, "unlike_lock", lambda: {"requests": "1.0"})
    frozen = json.loads((live.OUT / "frozen.json").read_text())
    (live.OUT / "frozen.json").write_text(json.dumps(frozen | {"timing": {}, "versions": frozen["versions"] | {"numpy": "0.1"}}))
    assert remake(False) == 1
    said = capsys.readouterr().out
    assert "the code of 'timing' is not the frozen one" in said and "instead of 0.1" in said and "requests 1.0" in said


def test_the_image_cannot_take_in_source_data():
    """Everything is left out unless it is named. Of data and forecasts only what git may publish is named, file by file."""
    lines = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    published = [line for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines() if line.startswith("!data/audit/")]
    named = [line for line in lines if line.startswith(("!data", "!forecasts"))]
    assert [line for line in lines if line and not line.startswith("#")][0] == "*"
    assert published and named == ["!data/README.md", *published, "!forecasts/README.md", "!forecasts/frozen.json", "!forecasts/combined_files.json", "!forecasts/ledger.jsonl"]
    assert not any("*" in line for line in named)
