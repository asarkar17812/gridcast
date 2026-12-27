"""The mix of three methods: what it reads, how it is put together, and that recording it never touches another forecast."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening_upload, live
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN
from test_live import at
from test_upload import git, place  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mix_forecast as m  # noqa: E402

DAY = pd.Timestamp("2027-02-05")
OFFSETS = np.arange(-3, 4) * 20.0
PAGE = (m.HERE.parent / "docs" / "mix_2027.md")


def test_the_model_is_the_one_the_rule_names():
    page, wanted = PAGE.read_text(encoding="utf-8"), (m.HERE.parent / "requirements-mix.txt").read_text(encoding="utf-8")
    for name, sha in m.MODEL.items():
        assert m.plain(m.HERE / name) == sha, f"{name} is part of the model, which is fixed: docs/mix_2027.md"
    assert all(sha in page for sha in [*m.MODEL.values(), *m.WEIGHTS.values(), m.NOVEMBER, m.model.methods.REVISION])
    for path in (m.HERE / "mix_forecast.py", m.HERE / "compare_mix.py", m.HERE.parent / "requirements-mix.txt"):
        assert m.plain(path) in page, f"note the change to {path.name} and its new checksum in docs/mix_2027.md"
    assert all(f"\n{p}=={v}\n" in wanted for p, v in m.VERSIONS.items())


# --- what was known, and the mix -------------------------------------------------------


@pytest.fixture
def morning(tmp_path, monkeypatch):
    """10:15 on 4 February 2027: the forecast of 10:00 for the 5th is saved with its two tables. Two hours of load were of no use."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    monkeypatch.setattr(live, "LIVE", tmp_path / "data" / "live")
    (live.LIVE / "inputs").mkdir(parents=True)
    live.OUT.mkdir()
    hours = pd.date_range("2026-10-01", "2027-02-06", freq="h", inclusive="left", tz=EASTERN).tz_convert("UTC")
    local = hours.tz_convert(EASTERN)
    x = pd.DataFrame({"load": 5000.0 + np.arange(len(hours)) % 24, "iso": 5000.0, "temp": np.arange(len(hours)) * 0.01, "wet": 1.0, "weekday": local.dayofweek, "holiday": 0,
                      "local_day": pd.to_datetime(local.strftime("%Y-%m-%d")), "local_hour": local.hour}, index=hours)
    train = x[x["local_day"] < "2027-01-30"].drop(x.index[[500, 501]])
    late = (x["local_day"] == DAY) | ((x["local_day"] == DAY - m.DAY) & (x["local_hour"] > 8))
    inputs = x[x["local_day"] >= "2026-11-29"].assign(load=lambda t: t["load"].where(~late))
    paths = live.LIVE / "inputs" / "2027-02-05.main.parquet", live.LIVE / "train_2027-02.parquet"
    inputs.to_parquet(paths[0])
    train.to_parquet(paths[1])
    rows = x[x["local_day"] == DAY]
    saved = pd.DataFrame({"local_hour": rows["local_hour"]} | {f"model_q{round(q * 100):02d}": rows["iso"] + o for q, o in zip(LEVELS, OFFSETS)}).rename_axis("valid_time_utc")
    live.file_of("2027-02-05", "main").write_bytes(saved.to_csv(lineterminator="\n").encode())
    bronze.append_jsonl(live.OUT / "ledger.jsonl", {"day": "2027-02-05", "set": "main", "forecast_sha256": live.sha(live.file_of("2027-02-05", "main").read_bytes())}
                        | {key: live.sha(path.read_bytes()) for key, path in zip(("inputs_sha256", "training_sha256"), paths)})
    by = lambda mw: lambda x, train, day, folder: (x.loc[x["local_day"] == day, "iso"] + mw).to_numpy()[:, None] + OFFSETS  # noqa: E731
    monkeypatch.setattr(m.model, "MAKERS", {m.model.WEATHER: by(3), m.model.NETWORK: by(6), m.model.SERIES: by(12)})
    monkeypatch.setattr(m, "not_as_fixed", lambda: [])
    return x, inputs, train


def test_the_past_is_put_together_from_the_two_tables_of_the_day(morning):
    x, inputs, train = morning
    k = m.model.known(inputs, train, DAY)
    assert k.index.equals(x.index) and k["load"].isna().sum() == 2 + 15 + 24
    assert k["load"].last_valid_index().tz_convert(EASTERN) == pd.Timestamp("2027-02-04 08:00", tz=EASTERN)
    for name in ("temp", "wet", "weekday", "holiday", "local_hour", "local_day"):  # also for the two hours that the training table lacks
        assert (k[name] == x[name]).all() or np.allclose(k[name], x[name])


def test_days_missing_between_the_two_tables_stop_it(morning):
    _, inputs, train = morning
    with pytest.raises(ValueError, match="days are missing"):
        m.model.known(inputs[inputs["local_day"] >= "2027-02-02"], train, DAY)
    with pytest.raises(ValueError, match="hold no load"):
        m.model.known(inputs.drop(columns="load"), train, DAY)


@pytest.mark.parametrize("fault", [lambda q: q[:-1], lambda q: np.where(q == q.max(), np.nan, q), lambda q: q[:, ::-1]])
def test_a_part_that_is_not_whole_makes_no_mix(morning, monkeypatch, fault):
    good = m.model.MAKERS[m.model.SERIES]
    monkeypatch.setitem(m.model.MAKERS, m.model.SERIES, lambda *a: fault(good(*a)))
    with pytest.raises(ValueError, match="series: forecast is missing or its levels cross"):
        m.run(at("2027-02-04 10:15"))
    assert not m.ledger_path().exists() and not list((m.home()).glob("forecasts/*"))


# --- recording it --------------------------------------------------------------------------


def everything_else(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and "data/mix/" not in p.relative_to(folder).as_posix()}


def test_it_is_saved_once_and_touches_nothing_else(morning, tmp_path):
    before = everything_else(tmp_path)
    entry = m.run(at("2027-02-04 10:15"))
    main = live.ledger()[0]
    assert entry["day"] == "2027-02-05" and entry["previous_line_sha256"] is None and entry["morning_forecast_sha256"] == main["forecast_sha256"]
    assert all(entry[k] == main[k] for k in ("inputs_sha256", "training_sha256")) and set(entry["model_sha256"]) == set(m.MODEL | m.WEIGHTS)
    text = m.file_of("2027-02-05").read_bytes()
    made = pd.read_csv(m.file_of("2027-02-05"), index_col=0, parse_dates=True)
    assert live.sha(text) == entry["forecast_sha256"] and len(made) == 24 and list(made.columns[1:8]) == m.model.columns("mix")
    assert (made["mix_q50"] == 5007).all() and (made["weather_q50"] == 5003).all() and (made["mix_q95"] == 5067).all()
    assert m.run(at("2027-02-04 11:15")) is None and m.file_of("2027-02-05").read_bytes() == text and len(m.ledger()) == 1
    assert everything_else(tmp_path) == before


def test_a_run_started_together_with_the_daily_one_waits_for_it(morning, monkeypatch):
    path, waited = live.OUT / "ledger.jsonl", []
    kept = path.read_bytes()
    path.write_bytes(b"")
    monkeypatch.setattr(m.time, "sleep", lambda s: waited.append(s) or (len(waited) == 3 and path.write_bytes(kept)))
    assert m.run(at("2027-02-04 10:15"), patience=5)["day"] == "2027-02-05" and waited == [60] * 3
    with pytest.raises(RuntimeError, match="2027-02-06 is not saved yet"):
        m.run(at("2027-02-05 10:15"), patience=5)
    assert len(waited) == 8


def test_it_waits_for_the_forecast_of_ten_and_never_comes_late(morning, monkeypatch):
    with pytest.raises(RuntimeError, match="2027-02-06 is not saved yet, the next run tries again"):
        m.run(at("2027-02-05 10:15"))
    times = iter([at("2027-02-04 23:59")(), at("2027-02-05 00:00")()])
    with pytest.raises(RuntimeError, match="has already begun"):
        m.run(lambda: next(times))
    monkeypatch.setattr(m, "not_as_fixed", lambda: ["torch missing instead of 2.16.0"])
    with pytest.raises(RuntimeError, match="nothing is made: torch missing"):
        m.run(at("2027-02-04 10:15"))
    assert not m.ledger_path().exists()


def test_tables_that_the_daily_ledger_does_not_name_are_refused(morning):
    path = live.LIVE / "train_2027-02.parquet"
    kept = path.read_bytes()
    path.write_bytes(kept + b" ")
    with pytest.raises(RuntimeError, match="train_2027-02.parquet is not the file named in the daily ledger"):
        m.run(at("2027-02-04 10:15"))
    path.unlink()
    with pytest.raises(RuntimeError, match="train_2027-02.parquet is missing"):
        m.run(at("2027-02-04 10:15"))


def test_a_save_that_was_cut_short_is_completed(morning, monkeypatch):
    whole = live._name_once
    monkeypatch.setattr(live, "_name_once", lambda draft, final: (_ for _ in ()).throw(OSError("power cut")))
    with pytest.raises(OSError):
        m.run(at("2027-02-04 10:15"))
    monkeypatch.setattr(live, "_name_once", whole)
    assert not m.file_of("2027-02-05").exists() and m.run(at("2027-02-04 11:15")) is None
    assert live.sha(m.file_of("2027-02-05").read_bytes()) == m.ledger()[0]["forecast_sha256"] and len(m.ledger()) == 1


def test_a_trial_writes_no_file_and_no_line(morning, tmp_path, capsys):
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert m.main(["--try", "2027-02-05"]) == 0
    assert "mix +7.0 MW, weather +3.0 MW, network +6.0 MW, series +12.0 MW" in capsys.readouterr().out
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_it_runs_without_a_console_and_keeps_a_second_copy(morning, tmp_path, monkeypatch):
    noisy = m.model.MAKERS[m.model.SERIES]
    monkeypatch.setitem(m.model.MAKERS, m.model.SERIES, lambda *a: sys.stderr.write("Loading weights") and noisy(*a))
    monkeypatch.setattr(live, "now", at("2027-02-04 10:15"))
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    assert m.main(["--copy-to", str(tmp_path / "copy")]) == 0
    assert (tmp_path / "copy" / "forecasts" / "2027-02-05.csv").read_bytes() == m.file_of("2027-02-05").read_bytes()
    assert (tmp_path / "copy" / "ledger.jsonl").exists() and "saved 2027-02-05" in (m.home() / "run.log").read_text()
    monkeypatch.setattr(live, "now", at("2027-02-05 10:15"))
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    assert m.main([]) == 1 and "Traceback" not in (m.home() / "run.log").read_text()  # waiting is no fault in the program


def test_the_upload_comes_before_the_copy_and_needs_no_log(morning, tmp_path, monkeypatch, capsys):
    done = []
    monkeypatch.setattr(live, "now", at("2027-02-04 10:15"))
    monkeypatch.setattr(evening_upload, "ledger", lambda **k: done.append("upload"))
    monkeypatch.setattr(evening_upload, "keep", lambda **k: None)
    monkeypatch.setattr(m.evening_run, "copy", lambda *a: done.append("copy") or (0, ["the disk is full"]))
    (m.home() / "run.log").mkdir(parents=True)  # a log that cannot be opened
    assert m.main(["--upload-ledger", "--copy-to", str(tmp_path / "copy")]) == 2 and done == ["upload", "copy"]
    assert m.file_of("2027-02-05").exists() and "run.log could not be written" in capsys.readouterr().out


def test_a_program_that_cannot_be_loaded_says_so_in_the_log(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mix_forecast.py").write_bytes((m.HERE / "mix_forecast.py").read_bytes())  # without the files that it imports
    assert subprocess.run([sys.executable, str(tmp_path / "scripts" / "mix_forecast.py")], capture_output=True).returncode == 1
    text = (tmp_path / "data" / "mix" / "run.log").read_text()
    assert "FAILED: the program could not be loaded" in text and "No module named 'mix_model'" in text


def test_november_is_never_called_the_same_without_the_file_of_the_rule(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    m.home().mkdir(parents=True)
    hours = pd.date_range("2026-11-01", periods=24, freq="h", tz=EASTERN).tz_convert("UTC")
    made = pd.DataFrame({"local_hour": range(24)} | {f"{name}_q50": 5000.0 for name in (m.model.MIX, *m.model.PARTS)}, index=hours)
    path = m.home() / "mix_november_2026.parquet"
    assert m.compared(made) == 1 and not path.exists() and "NOT COMPARED" in capsys.readouterr().out
    made.to_parquet(path)
    assert m.compared(made) == 1 and "not the file named in the rule" in capsys.readouterr().out
    monkeypatch.setattr(m, "NOVEMBER", live.sha(path.read_bytes()))
    assert m.compared(made) == 0 and m.compared(made.assign(mix_q50=5002.0)) == 1 and "NOT the same forecasts" in capsys.readouterr().out


def test_changes_from_the_rule_are_named(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    said = m.not_as_fixed()  # the tests run with Gridcast's own packages, where PyTorch is missing
    assert "torch missing instead of 2.16.0" in said and "model.safetensors is missing: run --get-model" in said
    assert not any("mix_model.py" in s or "is not the frozen one" in s for s in said)
    (m.home() / "model").mkdir(parents=True)
    (m.home() / "model" / "config.json").write_bytes(b"{}")
    monkeypatch.setattr(live, "code_checksums", lambda s: {"trees.py": "changed"})
    said = m.not_as_fixed()
    assert "config.json is not the file named in the rule" in said and sum("is not the frozen one" in s for s in said) == 2


def test_only_the_ledger_goes_to_its_own_branch(place, monkeypatch):  # noqa: F811
    here, there = place
    monkeypatch.setattr(bronze, "ROOT", here)
    main = git(there, "rev-parse", "main")
    (m.home() / "forecasts").mkdir(parents=True)
    m.file_of("2027-01-12").write_text("private")
    m.ledger_path().write_bytes(json.dumps({"day": "2027-01-12"}).encode() + b"\n")
    assert evening_upload.ledger(here, branch=m.BRANCH, path=m.ledger_path(), note=m.NOTE) == "1 mix ledger line uploaded"
    assert git(there, "ls-tree", "-r", "--name-only", m.BRANCH).split() == ["README.md", "ledger.jsonl"] and git(there, "rev-parse", "main") == main
