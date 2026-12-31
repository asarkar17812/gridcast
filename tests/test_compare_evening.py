"""Scoring the evening forecast: which days count, the simple rule of 21:00, and two made-up years with a known answer."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening_run, live
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_evening as ce  # noqa: E402
import live_report  # noqa: E402
from test_compare_2027 import weeks, world, years  # noqa: E402, F401
from test_evening import Reply, load_csv  # noqa: E402
from test_live import at  # noqa: E402

DAY = pd.Timedelta(days=1)


def line_for(day, text, made_at, model=None, before=None):
    entry = {"day": f"{day:%Y-%m-%d}", "made_at": pd.Timestamp(made_at, tz=EASTERN).isoformat(), "forecast_sha256": live.sha(text), "load_sha256": "kept",
             "model_code_sha256": ce.MODEL if model is None else model, "missing": [], "previous_line_sha256": before and live.sha(before)}
    return json.dumps(entry).encode()


def test_the_page_names_this_script_and_its_model_files():
    page = (Path(__file__).resolve().parents[1] / "docs" / "evening_forecast.md").read_text(encoding="utf-8")
    assert live.sha(Path(ce.__file__).read_bytes().replace(b"\r\n", b"\n")) in page and ce.MODEL == evening_run.model_checksums()


# --- which evening forecasts count --------------------------------------------


@pytest.fixture
def few(tmp_path, monkeypatch):
    """Six evenings in February 2027, one of them good, the others each with one fault."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    (evening_run.home() / "forecasts").mkdir(parents=True)
    lines, last = [], None

    def add(day, made_at, model=None, file=b"forecast", named=b"forecast"):
        nonlocal last
        if file is not None:
            evening_run.file_of(day).write_bytes(file)
        last = line_for(pd.Timestamp(day), named, made_at, model, last)
        lines.append(last)

    add("2027-02-01", "2027-01-31 21:10")
    add("2027-02-02", "2027-02-01 20:59")
    add("2027-02-03", "2027-02-03 00:00")
    add("2027-02-04", "2027-02-03 21:10", model={"evening.py": "another"})
    add("2027-02-05", "2027-02-04 21:10", named=b"what the draft held")  # the file is the one a later run saved
    add("2027-02-05", "2027-02-04 22:10")
    add("2027-02-06", "2027-02-05 23:59", file=None)
    evening_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    return lines


def test_a_day_counts_by_its_first_line_that_fits(few):
    good, bad = ce.evening_days()
    assert sorted(f"{d:%m-%d}" for d in good) == ["02-01", "02-05"] and json.loads(good[pd.Timestamp("2027-02-05")][0])["made_at"].startswith("2027-02-04T22:10")
    assert bad == {"2027-02-02": "made before 21:00", "2027-02-03": "made after the day began", "2027-02-04": "made with other model files", "2027-02-06": "file is missing"}


def test_a_changed_line_does_not_count(few):
    few[0] = few[0].replace(b'"missing": []', b'"missing": ["x"]')
    evening_run.ledger_path().write_bytes(b"\n".join(few) + b"\n")
    assert ce.evening_days()[1]["2027-02-01"].startswith("ledger line was changed")


# --- the simple rule made at 21:00 --------------------------------------------


def test_the_kept_load_file_is_read_by_its_checksum(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(evening_run, "load_file", lambda today: Reply(load_csv(75.0)))
    _, sha = evening_run.todays_load(pd.Timestamp("2027-01-11"))
    load = ce.kept_load(sha)
    assert len(load) == 22 and load.iloc[9] == 5084 and ce.kept_load("another") is None  # 75 MW above a forecast that rises by 1 MW an hour
    monkeypatch.setattr(evening_run, "load_file", lambda today: Reply(load_csv(75.0).replace(b"61761,5080.0", b"61761,abc")))
    _, other = evening_run.todays_load(pd.Timestamp("2027-01-11"))
    again = ce.kept_load(other)
    assert again.dtype == float and np.isnan(again.iloc[5]) and again.iloc[6] == 5081  # a value that is no number is no load, as in the run
    kept = {row["sha256"]: row["path"] for _, row in bronze.read_jsonl(evening_run.home() / "manifest.jsonl")}
    (tmp_path / kept[sha]).write_bytes(b"damaged")  # by its name: two files are kept, and the disk lists them in any order
    assert ce.kept_load(sha) is None


def test_the_rule_moves_by_a_quarter_of_todays_miss_less_the_mornings(monkeypatch):
    day = pd.Timestamp("2027-01-12")
    hours = ce.evening.local_day_hours(day - DAY)
    saved = pd.DataFrame({"iso_forecast": 5000.0}, index=hours)
    load = pd.Series(np.where(hours.tz_convert(EASTERN).hour <= 19, 5100.0, 9999.0), index=hours)
    monkeypatch.setattr(evening_run, "saved_forecast", lambda d: (saved, {}) if d == day - DAY else None)
    monkeypatch.setattr(evening_run, "saved_inputs", lambda d, entry: pd.DataFrame({"miss_morning": [20.0, 20.0]}))
    monkeypatch.setattr(ce, "kept_load", lambda sha: load)
    assert ce.rule_shift(day, {"load_sha256": "kept"}, {}) == pytest.approx(0.25 * (100 - 20))
    monkeypatch.setattr(evening_run, "saved_inputs", lambda d, entry: pd.DataFrame({"other": [1.0]}))
    assert ce.rule_shift(day, {"load_sha256": "kept"}, {}) is None  # no morning miss on record: the rule stays as it was
    monkeypatch.setattr(ce, "kept_load", lambda sha: None)
    assert ce.rule_shift(day, {}, {}) is None
    assert ce.rule_shift(day + DAY, {"load_sha256": "kept"}, {}) is None  # today has no forecast of 10:00


def test_a_file_the_rule_needs_and_cannot_read_is_lost(monkeypatch):
    day = pd.Timestamp("2027-01-12")
    monkeypatch.setattr(ce, "kept_load", lambda sha: "a file" if sha == "kept" else None)
    monkeypatch.setattr(evening_run, "saved_inputs", lambda d, entry: "inputs")
    monkeypatch.setattr(evening_run, "saved_forecast", lambda d: "forecast")
    had, without = {"load_sha256": "kept", "missing": []}, {"missing": ["today's load: ConnectionError"]}
    assert not ce.lost_file(day, had, {}) and not ce.lost_file(day, without, {})
    assert ce.lost_file(day, {"load_sha256": "another", "missing": []}, {})
    monkeypatch.setattr(evening_run, "saved_forecast", lambda d: None)
    assert ce.lost_file(day, had, {}) and not ce.lost_file(day, without, {})
    monkeypatch.setattr(evening_run, "saved_forecast", lambda d: "forecast")
    monkeypatch.setattr(evening_run, "saved_inputs", lambda d, entry: None)
    assert ce.lost_file(day, had, {})
    assert not ce.lost_file(day, without, {})  # a run without a load file left the rule as it was at 10:00, which needs none of these


# --- the answers --------------------------------------------------------------


@pytest.mark.parametrize("look, gain, answer, still_open", [
    (1, (0.03, 0.05), "the evening forecast stays", False), (1, (0.01, 0.10), "runs on", True), (1, (-0.001, 0.05), "no gain: the evening forecast is dropped", False),
    (2, (0.01, 0.10), "not shown: the evening forecast is dropped", False), (2, (0.03, 0.05), "the evening forecast stays", False),
])
def test_the_answers(look, gain, answer, still_open):
    losses, day = weeks(ce.c.LOOKS[look][2], **{ce.EVENING: gain, ce.LATE: (0.0, 0.0)})
    said = ce.judge(losses.rename(columns={ce.c.AVERAGE: ce.AVERAGE}), day, look)
    assert answer in said["answer"] and said["open"] is still_open and said["B"]["answer"].startswith("better" if gain[0] > 0.02 else "not shown")
    assert said["B"]["statistic"] == pytest.approx(ce.c.statistic(losses[ce.EVENING].to_numpy(), losses[ce.LATE].to_numpy(), 0.0, 1.3))  # the factor, in B as well
    named = losses.rename(columns={ce.c.AVERAGE: ce.AVERAGE})
    assert ce.judge(named, day, look, 299)["B"] == {"holds": False, "answer": f"incomplete: 299 days in {2026 + look} on which the rule can be made, 300 are needed"}
    assert ce.judge(named, day, look, 300)["B"] == said["B"] and ce.judge(named, day, look, 299)["A"] == said["A"]
    named.loc[3, ce.LATE] = np.nan  # a week on which the rule cannot be made is left out of B, and only of B
    one_less = ce.judge(named, day, look)
    assert one_less["B"]["weeks"] == said["B"]["weeks"] - 1 and one_less["A"] == said["A"]


# --- two whole years ----------------------------------------------------------


@pytest.fixture(scope="module")
def evenings(years):  # noqa: F811
    """An evening forecast for every day of 2027 and 2028: the forecast of 10:00 moved 20 MW towards the load."""
    (evening_run.home() / "forecasts").mkdir(parents=True)
    lines, last = [], None
    for path in sorted(live.OUT.glob("*.main.csv")):
        day = pd.Timestamp(path.name[:10])
        saved = pd.read_csv(path, index_col=0, parse_dates=True)
        table = pd.DataFrame({"local_hour": saved["local_hour"]} | {f"evening_q{round(q * 100):02d}": saved[f"model_q{round(q * 100):02d}"] - 20 for q in LEVELS}, index=saved.index)
        text = table.round(2).to_csv(lineterminator="\n").encode()
        evening_run.file_of(f"{day:%Y-%m-%d}").write_bytes(text)
        last = line_for(day, text, f"{day - DAY:%Y-%m-%d} 21:10", before=last)
        lines.append(last)
    evening_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    return lines


@pytest.fixture
def both(world, evenings, monkeypatch):  # noqa: F811
    for kept in (world / "data" / "audit").glob("evening_*"):
        kept.unlink()
    load = live_report.actual_load(pd.Timestamp("2027-01-01"), pd.Timestamp("2028-12-31"))
    monkeypatch.setattr(ce, "kept_load", lambda sha: load)
    monkeypatch.setattr(ce, "morning_miss", lambda x: 0.0)
    monkeypatch.setattr(ce, "first_public", lambda: ({line: pd.Timestamp(json.loads(line)["made_at"]) + pd.Timedelta(minutes=5) for line in evenings}, None))
    return world


def test_a_whole_year_gives_the_known_answer_once(both, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2028-02-29 23:00"))
    with pytest.raises(SystemExit, match="Not before 01 March 2028"):
        ce.score(1)
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    assert capsys.readouterr().out == ""
    ce.score(1)
    kept = json.loads((both / "data" / "audit" / "evening_2027.json").read_text())
    assert "the evening forecast stays" in kept["answer"] and kept["A"]["weeks"] == 51 and kept["B"]["holds"] and kept["evening forecasts that do not count"] == {}
    assert kept["days without any evening forecast"] == [] and kept["days on which the simple rule of 21:00 could not be moved"] == 0 and kept["days of the daily forecast that do not count"] == 0
    assert kept[ce.LOST] == []
    seen = kept["deciding nothing"]
    assert seen["days"] == 357 == kept["days whose line was public before they began"] and seen["hours"] == 357 * 24
    s = seen["scores"]
    assert s[ce.AVERAGE]["mae"] - s[ce.EVENING]["mae"] == pytest.approx(20, abs=0.5)
    assert s[ce.EARLY]["mae"] - s[ce.LATE]["mae"] == pytest.approx(15, abs=1.5)  # a quarter of the 60 MW by which NYISO runs high
    cases = seen["cut against the forecast of 10:00 by case"]
    assert all(cases[k][0] > 0 for k in ("December to February", "June to August", "peak below 7,000 MW")) and cases["9,000 MW or more"] is None
    assert seen["better in all cases"] is False  # no day of high load, so no proof there
    with pytest.raises(SystemExit, match="made only once"):
        ce.score(1)
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    with pytest.raises(SystemExit, match="ended at the first look"):
        ce.score(2)


def test_only_days_that_count_for_both_are_scored(both, monkeypatch):
    table = live_report.check()
    lost = table.assign(**{"does not count": table["does not count"].mask(table["day"] == "2027-05-04", "file is missing")})
    lost.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: lost)
    text = evening_run.file_of("2027-06-01").read_bytes()
    evening_run.file_of("2027-06-01").write_bytes(text + b"\n")
    try:
        made = ce.result(1, pd.Timestamp("2028-03-02"))
    finally:
        evening_run.file_of("2027-06-01").write_bytes(text)
    assert made["deciding nothing"]["days"] == 355 and made["evening forecasts that do not count"] == {"2027-06-01": "file does not match"}


def test_no_result_is_written_while_github_cannot_be_asked(both, monkeypatch):
    saved = {evenings_line: pd.Timestamp(json.loads(evenings_line)["made_at"]) + pd.Timedelta(minutes=5) for evenings_line in bronze.read_jsonl(evening_run.ledger_path())[0][:1]}
    monkeypatch.setattr(ce, "first_public", lambda: (saved, "GitHub's list of the pushes could not be read"))
    with pytest.raises(SystemExit, match="could not be read. Try again later"):
        ce.result(1, pd.Timestamp("2028-03-30"))
    made = ce.result(1, pd.Timestamp("2028-03-31"))  # after thirty days the list saved here decides
    assert made["days whose line was public before they began"] == 0 and made["GitHub's list of pushes could not be read, so only the list saved here was used"] is True
    assert "the evening forecast stays" in made["answer"]


def test_what_is_left_out_is_named(both, monkeypatch):
    lines = bronze.read_jsonl(evening_run.ledger_path())
    without = lambda e: {k: v for k, v in e.items() if k != "load_sha256"}  # noqa: E731  no run could fetch the day's load
    days = {pd.Timestamp(e["day"]): (line, without(e)) for line, e in lines if not "2027-03-01" <= e["day"] <= "2027-03-20"}
    monkeypatch.setattr(ce, "evening_days", lambda: (days, {}))
    monkeypatch.setattr(evening_run, "ledger", lambda: [e for _, e in days.values()])
    monkeypatch.setattr(ce, "kept_load", lambda sha: None)
    made = ce.result(1, pd.Timestamp("2028-03-02"))
    assert made["deciding nothing"]["days"] == 337 and len(made["days without any evening forecast"]) == 20
    assert made["days on which the simple rule of 21:00 could not be moved"] == 337 and made[ce.LOST] == []


def test_a_day_with_a_lost_file_is_left_out_of_question_b(both, monkeypatch):
    good, bad = ce.evening_days()
    week = pd.date_range("2027-07-05", "2027-08-31")  # 58 days: one too many
    for d in week:
        good[d] = (good[d][0], good[d][1] | {"load_sha256": "lost"})
    load = live_report.actual_load(pd.Timestamp("2027-01-01"), pd.Timestamp("2028-12-31"))
    monkeypatch.setattr(ce, "evening_days", lambda: (good, bad))
    monkeypatch.setattr(ce, "kept_load", lambda sha: None if sha == "lost" else load)
    made = ce.result(1, pd.Timestamp("2028-03-02"))
    assert made[ce.LOST] == [f"{d:%Y-%m-%d}" for d in week] and made["days on which the simple rule of 21:00 could not be moved"] == 0
    assert made["A"]["weeks"] == 51 and "the evening forecast stays" in made["answer"]
    assert made["B"] == {"holds": False, "answer": "incomplete: 299 days in 2027 on which the rule can be made, 300 are needed"}
    s = made["deciding nothing"]["scores"]
    assert s[ce.EVENING]["hours"] == 357 * 24 and s[ce.LATE]["hours"] == 299 * 24 and s[ce.EARLY]["mae"] - s[ce.LATE]["mae"] == pytest.approx(15, abs=1.5)


def test_the_second_look_reads_two_years(both, monkeypatch):
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    (both / "data" / "audit" / "evening_2027.json").write_text(json.dumps({"open": True}))
    ce.score(2)
    kept = json.loads((both / "data" / "audit" / "evening_2028.json").read_text())
    assert kept["A"]["weeks"] == 104 and kept["deciding nothing"]["days"] == 728 and "stays" in kept["answer"] and "first_years_share" in kept["A"]


def test_the_interim_look_decides_and_keeps_nothing(both, capsys):
    with pytest.raises(SystemExit, match="Not before 01 May 2027"):
        ce.interim(pd.Timestamp("2027-04-30"))
    ce.interim(pd.Timestamp("2027-05-01"))
    shown = capsys.readouterr().out
    assert shown.startswith("INTERIM, 01 January to 30 April 2027: it decides nothing. 120 days") and '"answer"' not in shown and '"A"' not in shown
    assert not list((both / "data" / "audit").glob("evening_*")) and '"days of the daily forecast that do not count": 0' in shown


def test_the_interim_look_does_not_drop_days_unseen(both, monkeypatch):
    table = live_report.check()
    unknown = table.assign(**{"does not count": table["does not count"].mask(table["day"] < "2027-03-01", live_report.UNKNOWN)})
    unknown.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: unknown)
    with pytest.raises(SystemExit, match="cannot be read in full"):
        ce.interim(pd.Timestamp("2027-05-01"))
