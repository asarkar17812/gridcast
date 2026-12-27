"""Scoring the same-day forecast: which days and hours count, the simple rule of 06:00, and two made-up years with a known answer."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening_run, live, today_run
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_today as ct  # noqa: E402
import live_report  # noqa: E402
from test_compare_2027 import weeks, world, years  # noqa: E402, F401
from test_compare_evening import evenings  # noqa: E402, F401
from test_evening import Reply  # noqa: E402
from test_live import at  # noqa: E402
from test_today import csv_for  # noqa: E402

DAY = pd.Timedelta(days=1)
PER_DAY = 17  # the hours from 07:00, for a forecast saved at 06:10


def line_for(day, text, made_at, model=None, before=None):
    entry = {"day": f"{day:%Y-%m-%d}", "made_at": pd.Timestamp(made_at, tz=EASTERN).isoformat(), "forecast_sha256": live.sha(text), "load_sha256": "kept",
             "model_code_sha256": ct.MODEL if model is None else model, "missing": [], "previous_line_sha256": before and live.sha(before)}
    return json.dumps(entry).encode()


def test_the_model_files_are_the_ones_on_the_page():
    page = (Path(__file__).resolve().parents[1] / "docs" / "today_forecast.md").read_text(encoding="utf-8")
    assert ct.MODEL == today_run.model_checksums() and all(sha in page for sha in ct.MODEL.values())
    assert ct.MODEL["evening.py"] == ct.ce.MODEL["evening.py"]
    assert live.sha(Path(ct.__file__).read_bytes().replace(b"\r\n", b"\n")) in page  # the script as the page names it


# --- which same-day forecasts count -------------------------------------------


@pytest.fixture
def few(tmp_path, monkeypatch):
    """Seven mornings in February 2027, two of them good, the others each with one fault."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    (today_run.home() / "forecasts").mkdir(parents=True)
    lines, last = [], None

    def add(day, made_at, model=None, file=b"forecast", named=b"forecast"):
        nonlocal last
        if file is not None:
            today_run.file_of(day).write_bytes(file)
        last = line_for(pd.Timestamp(day), named, made_at, model, last)
        lines.append(last)

    add("2027-02-01", "2027-02-01 06:10")
    add("2027-02-02", "2027-02-02 05:59")
    add("2027-02-03", "2027-02-03 10:00")
    add("2027-02-04", "2027-02-03 21:10")
    add("2027-02-05", "2027-02-05 06:10", model={"today.py": "another"})
    add("2027-02-06", "2027-02-06 06:10", named=b"what the draft held")  # the file is the one a later run saved
    add("2027-02-06", "2027-02-06 09:59")
    add("2027-02-07", "2027-02-07 06:10", file=None)
    today_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    return lines


def test_a_day_counts_by_its_first_line_that_fits(few):
    good, bad = ct.today_days()
    assert sorted(f"{d:%m-%d}" for d in good) == ["02-01", "02-06"] and json.loads(good[pd.Timestamp("2027-02-06")][0])["made_at"].startswith("2027-02-06T09:59")
    assert bad == {"2027-02-02": "made before 06:00", "2027-02-03": "made from 10:00", "2027-02-04": "made on another day", "2027-02-05": "made with other model files",
                   "2027-02-07": "file is missing"}


def test_a_changed_line_does_not_count(few):
    few[0] = few[0].replace(b'"missing": []', b'"missing": ["x"]')
    today_run.ledger_path().write_bytes(b"\n".join(few) + b"\n")
    assert ct.today_days()[1]["2027-02-01"].startswith("ledger line was changed")


# --- the simple rule made at 06:00 --------------------------------------------


def test_the_kept_load_file_is_read_by_its_checksum(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    day = pd.Timestamp("2027-01-12")
    monkeypatch.setattr(evening_run, "load_file", lambda d: Reply(csv_for(day, lambda h: 5000 + h if h <= 5 else None)))
    _, sha = today_run.load_of(day)
    load = ct.kept_load(sha)
    assert len(load) == 6 and load.iloc[4] == 5004 and ct.kept_load("another") is None
    assert ct.ce.kept_load(sha) is None  # the evening run keeps its own files
    next((tmp_path / "data" / "today" / "load").rglob("*.csv")).write_bytes(b"damaged")
    assert ct.kept_load(sha) is None


@pytest.mark.parametrize("day, night", [("2027-01-12", 5), ("2027-03-14", 4), ("2027-11-07", 6)])
def test_the_rule_knows_the_hours_that_start_by_four(day, night):
    hours = ct.ce.evening.local_day_hours(pd.Timestamp(day))
    local = hours.tz_convert(EASTERN).hour
    saved = pd.DataFrame({"iso_forecast": 5000.0}, index=hours)
    load = pd.Series(np.where(local <= 4, 5100.0, 9999.0), index=hours)
    assert int((local <= 4).sum()) == night and ct.night_miss(saved, load) == pytest.approx(100.0)
    assert ct.night_miss(saved, load[local >= 3]) == pytest.approx(100.0)  # the hours it has
    assert ct.night_miss(saved, load[local >= 5]) is None and ct.night_miss(saved, None) is None


# --- the answers --------------------------------------------------------------


@pytest.mark.parametrize("look, gain, answer, still_open", [
    (1, (0.03, 0.05), "the same-day forecast stays", False), (1, (0.01, 0.10), "runs on", True), (1, (-0.001, 0.05), "no gain: the same-day forecast is dropped", False),
    (2, (0.01, 0.10), "not shown: the same-day forecast is dropped", False), (2, (0.03, 0.05), "the same-day forecast stays", False),
])
def test_the_answers(look, gain, answer, still_open):
    losses, day = weeks(ct.c.LOOKS[look][2], **{ct.TODAY: gain, ct.RULE: (0.0, 0.0)})
    said = ct.judge(losses.rename(columns={ct.c.AVERAGE: ct.EVENING}), day, look)
    assert answer in said["answer"] and said["open"] is still_open and said["B"]["answer"].startswith("better" if gain[0] > 0.02 else "not shown")
    assert said["A"]["statistic"] == pytest.approx(ct.c.statistic(losses[ct.TODAY].to_numpy(), losses[ct.c.AVERAGE].to_numpy(), 0.0, 1.3))  # the factor of the page
    assert said["B"]["statistic"] == pytest.approx(ct.c.statistic(losses[ct.TODAY].to_numpy(), losses[ct.RULE].to_numpy(), 0.0, 1.3))  # the factor, in B as well
    named = losses.rename(columns={ct.c.AVERAGE: ct.EVENING})
    assert ct.judge(named, day, look, 299)["B"] == {"holds": False, "answer": f"incomplete: 299 days in {2026 + look} on which the rule can be made, 300 are needed"}
    assert ct.judge(named, day, look, 300)["B"] == said["B"] and ct.judge(named, day, look, 299)["A"] == said["A"]
    named.loc[3, ct.RULE] = np.nan  # a week on which the rule cannot be made is left out of B, and only of B
    one_less = ct.judge(named, day, look)
    assert one_less["B"]["weeks"] == said["B"]["weeks"] - 1 and one_less["A"] == said["A"]


# --- one day by hand, with real files -----------------------------------------


def test_one_day_by_hand(tmp_path, monkeypatch):
    """Every hour and every method has its own values, so that a mix-up of files, hours or columns shows."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    day, text = pd.Timestamp("2027-01-12"), "2027-01-12"
    hours = ct.ce.evening.local_day_hours(day)
    h = hours.tz_convert(EASTERN).hour.to_numpy()
    iso_at = lambda k: 6000.0 if k == 3 else 5000.0 + 7 * k  # noqa: E731  the peak is at 03:00, before the same-day forecast begins
    iso, steps = pd.Series([iso_at(k) for k in h], index=hours), np.arange(-3, 4)

    def table(**methods):
        data = {"local_hour": h}
        for prefix, (above, step) in methods.items():
            data |= {f"{prefix}_q{round(q * 100):02d}": iso + above + step * i for q, i in zip(LEVELS, steps)}
        return pd.DataFrame(data, index=hours).rename_axis("valid_time_utc")

    for folder in (live.OUT, evening_run.home() / "forecasts", today_run.home() / "forecasts"):
        folder.mkdir(parents=True)
    table(model=(1, 20.0), strong_rule=(40, 30.0)).assign(iso_forecast=iso).to_csv(live.file_of(text, "main"))
    table(evening=(5, 25.0)).to_csv(evening_run.file_of(text))
    table(today=(2, 15.0))[h >= 6].to_csv(today_run.file_of(text))
    files = {day: csv_for(day, lambda k: iso_at(k) + 10 * (k + 1) if k <= 5 else None), day - DAY: csv_for(day - DAY, lambda k: 9000)}
    monkeypatch.setattr(evening_run, "load_file", lambda d: Reply(files[d]))
    today_run.load_of(day - DAY)  # yesterday's file is kept as well, and must not be the one read
    _, sha = today_run.load_of(day)
    entry = {"made_at": "2027-01-12T06:10:00-05:00", "load_sha256": sha, "load_hours": 5}

    info, f, unmoved, lost = ct.forecasts([day], {day: (b"line", entry)})
    later = iso[h >= 6].to_numpy()[:, None]
    assert (unmoved, lost) == ([], []) and len(info) == 18 and (info["peak"] == 6000).all()
    np.testing.assert_allclose(f[ct.RULE].to_numpy(), later + 30 + 30.0 * steps)  # the night ran 10 to 50 MW above NYISO's forecast: 30 on average
    np.testing.assert_allclose(f[ct.EVENING].to_numpy(), later + 5 + 25.0 * steps)
    np.testing.assert_allclose(f[ct.TODAY].to_numpy(), later + 2 + 15.0 * steps)

    out, losses, _ = ct.measured(info, f, iso - 7)
    assert out["hours"] == 17 and losses.index.min() == pd.Timestamp("2027-01-12 07:00", tz=EASTERN)
    assert [out["scores"][k]["mae"] for k in (ct.TODAY, ct.EVENING, ct.RULE)] == pytest.approx([9, 12, 37])
    assert [out["scores"][k]["width_90"] for k in (ct.TODAY, ct.EVENING, ct.RULE)] == pytest.approx([90, 150, 180])

    _, f, unmoved, lost = ct.forecasts([day], {day: (b"line", {"made_at": entry["made_at"]})})  # the run had no load at all
    assert (unmoved, lost) == ([text], []) and np.allclose(f[ct.RULE].to_numpy(), later + 30.0 * steps)
    next((today_run.home() / "load" / "20270112").glob("*.csv")).unlink()  # the run had it, and it is gone
    info, f, unmoved, lost = ct.forecasts([day], {day: (b"line", entry)})
    assert (unmoved, lost) == ([], [text]) and f[ct.RULE].isna().all().all()
    out, losses, d = ct.measured(info, f, iso - 7)
    assert out["scores"][ct.RULE] is None and out["scores"][ct.TODAY]["mae"] == pytest.approx(9) and out["cuts with 95% intervals from resampled weeks"][f"against the {ct.RULE}"]["range loss"] is None


def test_githubs_times_are_asked_for_the_branch_of_the_same_day_forecast(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    asked = {}
    monkeypatch.setattr(ct.evening_upload, "first_seen", lambda **how: (asked.update(how) or {b"line": "2027-01-12T11:16:02Z"}, None))
    seen, problem = ct.first_public()
    assert asked == {"branch": "today-record", "place": today_run.home()} and problem is None
    hours = pd.date_range("2027-01-12 06:00", periods=3, freq="h", tz=EASTERN).tz_convert("UTC")
    assert list(ct.after(pd.Series([seen[b"line"], seen[b"line"], None], index=hours))) == [False, True, False]  # public at 06:16 New York time
    assert list(ct.after(pd.Series(hours, index=hours))) == [False, False, False]  # an hour that began in the very second does not count


# --- two whole years ----------------------------------------------------------


@pytest.fixture(scope="module")
def mornings(years, evenings):  # noqa: F811
    """A same-day forecast for every day of 2027 and 2028, saved at 06:10: the evening forecast moved another 20 MW towards the load."""
    (today_run.home() / "forecasts").mkdir(parents=True)
    lines, last = [], None
    for path in sorted((evening_run.home() / "forecasts").glob("*.csv")):
        day = pd.Timestamp(path.name[:10])
        saved = pd.read_csv(path, index_col=0, parse_dates=True)
        saved = saved[saved["local_hour"] >= 6]
        table = pd.DataFrame({"local_hour": saved["local_hour"]} | {f"today_q{round(q * 100):02d}": saved[f"evening_q{round(q * 100):02d}"] - 20 for q in LEVELS}, index=saved.index)
        text = table.round(2).to_csv(lineterminator="\n").encode()
        today_run.file_of(f"{day:%Y-%m-%d}").write_bytes(text)
        last = line_for(day, text, f"{day:%Y-%m-%d} 06:10", before=last)
        lines.append(last)
    today_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    return lines


@pytest.fixture
def three(world, mornings, monkeypatch):  # noqa: F811
    for kept in (world / "data" / "audit").glob("today_*"):
        kept.unlink()
    load = live_report.actual_load(pd.Timestamp("2027-01-01"), pd.Timestamp("2028-12-31"))
    monkeypatch.setattr(ct, "kept_load", lambda sha: load + 10)  # as first published, the night ran 10 MW higher
    monkeypatch.setattr(ct, "first_public", lambda: ({line: pd.Timestamp(json.loads(line)["made_at"]) + pd.Timedelta(minutes=55) for line in mornings}, None))
    return world


def test_a_whole_year_gives_the_known_answer_once(three, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2028-02-29 23:00"))
    with pytest.raises(SystemExit, match="Not before 01 March 2028"):
        ct.score(1)
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    with monkeypatch.context() as m:
        m.setattr(live, "code_checksums", lambda which: {"load_score.py": "another"})
        with pytest.raises(SystemExit, match="not the frozen one"):
            ct.score(1)

    def full(*_):
        raise OSError("the disk is full")

    with monkeypatch.context() as m:
        m.setattr(ct.os, "replace", full)
        with pytest.raises(OSError, match="full"):
            ct.score(1)
    assert capsys.readouterr().out == "" and not (three / "data" / "audit" / "today_2027.json").exists()  # nothing is shown that is not on disk
    ct.score(1)
    kept = json.loads((three / "data" / "audit" / "today_2027.json").read_text())
    assert "the same-day forecast stays" in kept["answer"] and kept["A"]["weeks"] == 51 and kept["same-day forecasts that do not count"] == {}
    assert not kept["B"]["holds"] and kept["B"]["answer"].startswith("not shown")  # a rule that knows the night is 10 MW off, the forecast 20
    assert kept["days without any same-day forecast"] == [] and kept[ct.NO_NIGHT] == 0 and kept[ct.LOST] == []
    assert kept["days on which the forecast of 10:00 or the evening forecast does not count"] == 0
    seen = kept["deciding nothing"]
    assert seen["days"] == 357 and seen["hours"] == 357 * PER_DAY  # nothing before 07:00
    assert kept["hours that began after their line was public"] == 357 * (PER_DAY - 1) and kept["cut against the evening forecast on those hours"][0] > 0  # public at 07:05
    s = seen["scores"]
    assert s[ct.EVENING]["mae"] - s[ct.TODAY]["mae"] == pytest.approx(20, abs=0.5) and s[ct.RULE]["mae"] == pytest.approx(10, abs=0.1)
    cases = seen["cut against the evening forecast by case"]
    assert all(cases[k][0] > 0 for k in ("December to February", "June to August", "peak below 7,000 MW")) and cases["9,000 MW or more"] is None
    assert seen["better in all cases"] is False  # no day of high load, so no proof there
    assert set(kept["code"]) == {"compare_today.py", "compare_evening.py", "compare_2027.py", "live_report.py"}
    with pytest.raises(SystemExit, match="made only once"):
        ct.score(1)
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    with pytest.raises(SystemExit, match="ended at the first look"):
        ct.score(2)


def test_only_days_that_count_for_all_three_are_scored(three, monkeypatch):
    table = live_report.check()
    lost = table.assign(**{"does not count": table["does not count"].mask(table["day"] == "2027-05-04", "file is missing")})
    lost.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: lost)
    evening, morning = evening_run.file_of("2027-06-01"), today_run.file_of("2027-07-01")
    texts = evening.read_bytes(), morning.read_bytes()
    evening.write_bytes(texts[0] + b"\n")
    morning.write_bytes(texts[1] + b"\n")
    try:
        made = ct.result(1, pd.Timestamp("2028-03-02"))
    finally:
        evening.write_bytes(texts[0])
        morning.write_bytes(texts[1])
    assert made["deciding nothing"]["days"] == 354 and made["same-day forecasts that do not count"] == {"2027-07-01": "file does not match"}
    assert made["days on which the forecast of 10:00 or the evening forecast does not count"] == 2


def test_an_hour_that_began_before_the_forecast_was_saved_does_not_count(three, monkeypatch):
    good, bad = ct.today_days()
    line, entry = good[pd.Timestamp("2027-08-10")]
    good[pd.Timestamp("2027-08-10")] = (line, entry | {"made_at": "2027-08-10T08:00:00-04:00"})  # saved on the hour: the hour from 08:00 had begun
    monkeypatch.setattr(ct, "today_days", lambda: (good, bad))
    made = ct.result(1, pd.Timestamp("2028-03-02"))
    assert made["deciding nothing"]["hours"] == 357 * PER_DAY - 2 and made["hours that began after their line was public"] == 357 * (PER_DAY - 1) - 1


def test_no_result_is_written_while_github_cannot_be_asked(three, monkeypatch):
    monkeypatch.setattr(ct, "first_public", lambda: ({}, "GitHub's list of the pushes could not be read"))
    with pytest.raises(SystemExit, match="could not be read. Try again later"):
        ct.result(1, pd.Timestamp("2028-03-30"))
    made = ct.result(1, pd.Timestamp("2028-03-31"))  # after thirty days the list saved here decides
    assert made["hours that began after their line was public"] == 0 and made["GitHub's list of pushes could not be read, so only the list saved here was used"] is True
    assert "cut against the evening forecast on those hours" not in made and "the same-day forecast stays" in made["answer"]


def test_what_is_left_out_is_named(three, monkeypatch):
    lines = bronze.read_jsonl(today_run.ledger_path())
    without = lambda e: {k: v for k, v in e.items() if k != "load_sha256"}  # noqa: E731  no run could fetch the night's load
    days = {pd.Timestamp(e["day"]): (line, without(e)) for line, e in lines if not "2027-03-01" <= e["day"] <= "2027-03-20"}
    monkeypatch.setattr(ct, "today_days", lambda: (days, {}))
    monkeypatch.setattr(today_run, "ledger", lambda: [e for _, e in days.values()])
    made = ct.result(1, pd.Timestamp("2028-03-02"))
    assert made["deciding nothing"]["days"] == 337 and len(made["days without any same-day forecast"]) == 20
    assert made[ct.NO_NIGHT] == 337 and made[ct.LOST] == []
    assert made["B"]["holds"] and made["deciding nothing"]["scores"][ct.RULE]["mae"] == pytest.approx(60, abs=1.5)  # the rule stays at NYISO's forecast, which runs 60 MW high


def test_a_day_whose_load_file_is_lost_is_left_out_of_question_b(three, monkeypatch):
    good, bad = ct.today_days()
    week = pd.date_range("2027-07-05", "2027-08-31")  # 58 days: one too many
    for d in week:
        good[d] = (good[d][0], good[d][1] | {"load_sha256": "lost"})
    load = live_report.actual_load(pd.Timestamp("2027-01-01"), pd.Timestamp("2028-12-31"))
    monkeypatch.setattr(ct, "today_days", lambda: (good, bad))
    monkeypatch.setattr(ct, "kept_load", lambda sha: None if sha == "lost" else load + 10)
    made = ct.result(1, pd.Timestamp("2028-03-02"))
    assert made[ct.LOST] == [f"{d:%Y-%m-%d}" for d in week] and made[ct.NO_NIGHT] == 0
    assert made["A"]["weeks"] == 51 and "the same-day forecast stays" in made["answer"]
    assert made["B"] == {"holds": False, "answer": "incomplete: 299 days in 2027 on which the rule can be made, 300 are needed"}
    s = made["deciding nothing"]["scores"]
    assert s[ct.TODAY]["hours"] == 357 * PER_DAY and s[ct.RULE]["hours"] == 299 * PER_DAY and s[ct.RULE]["mae"] == pytest.approx(10, abs=0.1)  # not 60 on the lost days


def test_too_few_days_give_no_answer(three, monkeypatch):
    lines = bronze.read_jsonl(today_run.ledger_path())
    days = {pd.Timestamp(e["day"]): (line, e) for line, e in lines if e["day"] >= "2027-03-10"}
    monkeypatch.setattr(ct, "today_days", lambda: (days, {}))
    made = ct.result(1, pd.Timestamp("2028-03-02"))
    assert made["answer"] == "incomplete: 292 days in 2027, 300 are needed" and "A" not in made and made["open"] is False
    monkeypatch.setattr(ct, "today_days", lambda: ({}, {}))
    assert ct.result(1, pd.Timestamp("2028-03-02"))["answer"] == "incomplete: 0 days in 2027, 300 are needed"


def test_the_second_look_reads_two_years(three, monkeypatch):
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    (three / "data" / "audit" / "today_2027.json").write_text(json.dumps({"open": True}))
    whole = ct.c.scored_load
    monkeypatch.setattr(ct.c, "scored_load", lambda *a: (s := whole(*a))[s.index < pd.Timestamp("2027-12-10", tz="UTC")])  # the final score's load ends early
    ct.score(2)
    kept = json.loads((three / "data" / "audit" / "today_2028.json").read_text())
    assert kept["A"]["weeks"] == 104 and kept["deciding nothing"]["days"] == 728 and "stays" in kept["answer"] and "first_years_share" in kept["A"]
    assert kept["deciding nothing"]["hours"] == 728 * PER_DAY  # the rest of December 2027 comes from the load as published later


def test_the_interim_look_decides_and_keeps_nothing(three, capsys):
    with pytest.raises(SystemExit, match="Not before 01 May 2027"):
        ct.interim(pd.Timestamp("2027-04-30"))
    ct.interim(pd.Timestamp("2027-05-01"))
    shown = capsys.readouterr().out
    assert shown.startswith(f"INTERIM, 01 January to 30 April 2027: it decides nothing. 120 days, {120 * PER_DAY} hours.") and '"answer"' not in shown and '"A"' not in shown
    assert not list((three / "data" / "audit").glob("today_*")) and '"days on which the forecast of 10:00 or the evening forecast does not count": 0' in shown


def test_the_interim_look_does_not_drop_days_unseen(three, monkeypatch):
    table = live_report.check()
    unknown = table.assign(**{"does not count": table["does not count"].mask(table["day"] < "2027-03-01", live_report.UNKNOWN)})
    unknown.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: unknown)
    with pytest.raises(SystemExit, match="cannot be read in full"):
        ct.interim(pd.Timestamp("2027-05-01"))
