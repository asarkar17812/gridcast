"""Scoring the noon forecast: which days and hours count, the simple rule brought up to date at noon, and two made-up years with a known answer."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import combined_run, evening_run, live, noon, noon_run, today_run
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_noon as cn  # noqa: E402
import live_report  # noqa: E402
from test_compare_2027 import weeks, world, years  # noqa: E402, F401
from test_compare_evening import evenings  # noqa: E402, F401
from test_compare_today import mornings  # noqa: E402, F401
from test_evening import Reply  # noqa: E402
from test_live import at  # noqa: E402
from test_today import csv_for  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PER_DAY = 11  # the hours from 13:00
STEPS = np.arange(-3, 4)


def line_for(day, text, made_at, model=None, before=None, morning=b"", starts_from="frozen"):
    entry = {"day": f"{day:%Y-%m-%d}", "made_at": pd.Timestamp(made_at, tz=EASTERN).isoformat(), "forecast_sha256": live.sha(text), "load_sha256": "kept",
             "starts_from": starts_from, "morning_forecast_sha256": live.sha(morning),
             "model_code_sha256": cn.MODEL if model is None else model, "missing": [], "previous_line_sha256": before and live.sha(before)}
    return json.dumps(entry).encode()


def test_the_model_files_are_the_ones_on_the_page():
    page = (ROOT / "docs" / "noon_2027.md").read_text(encoding="utf-8")
    assert cn.MODEL == noon_run.model_checksums() and all(sha in page for sha in cn.MODEL.values())
    assert live.sha(Path(cn.__file__).read_bytes().replace(b"\r\n", b"\n")) in page  # the script as the page names it


def test_the_page_shows_the_numbers_of_the_file():
    page = (ROOT / "docs" / "noon_2027.md").read_text(encoding="utf-8")
    for name in ("combined", "frozen"):
        for hour, shares in noon.NUMBERS[name]["shares"].items():
            assert f"| {hour}:00 | " + " | ".join(f"{v:.4f}" for v in shares) + f" | {noon.NUMBERS[name]['widths'][hour]:.2f} |" in page
    for name, numbers in noon.NUMBERS.items():
        one, two = numbers["largest jumps"]
        assert f"{one} and {two} for the {'simple rule' if name == 'rule' else name + ' forecast'}" in page


# --- which noon forecasts count -------------------------------------------------


def test_a_day_counts_by_its_first_line_that_fits(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    morning = pd.DataFrame({f"today_q{round(q * 100):02d}": [5000.0] for q in LEVELS}, index=pd.DatetimeIndex(["2027-02-01 18:00+00:00"])).to_csv().encode()
    for folder in (noon_run.home() / "forecasts", today_run.home() / "forecasts"):
        folder.mkdir(parents=True)
    lines, last = [], None
    for day, made_at, model, named, there in (
        ("2027-02-01", "2027-02-01 12:10", None, b"forecast", True), ("2027-02-02", "2027-02-02 11:59", None, b"forecast", True), ("2027-02-03", "2027-02-03 16:00", None, b"forecast", True),
        ("2027-02-04", "2027-02-05 12:10", None, b"forecast", True), ("2027-02-05", "2027-02-05 12:10", {"noon.py": "another"}, b"forecast", True),
        ("2027-02-06", "2027-02-06 12:10", None, b"what the draft held", True), ("2027-02-06", "2027-02-06 15:59", None, b"forecast", True), ("2027-02-07", "2027-02-07 12:10", None, b"forecast", False),
        ("2027-02-08", "2027-02-08 12:10", None, b"forecast", True),
    ):
        if there:
            noon_run.file_of(day).write_bytes(b"forecast")
        today_run.file_of(day).write_bytes(morning + b"\n" * (day == "2027-02-08"))  # on the last day it was changed later
        last = line_for(pd.Timestamp(day), named, made_at, model, last, morning)
        lines.append(last)
    noon_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    good, bad = cn.noon_days()
    assert sorted(f"{d:%m-%d}" for d in good) == ["02-01", "02-06"] and json.loads(good[pd.Timestamp("2027-02-06")][0])["made_at"].startswith("2027-02-06T15:59")
    assert bad == {"2027-02-02": "made before 12:00", "2027-02-03": "made from 16:00", "2027-02-04": "made on another day", "2027-02-05": "made with other model files", "2027-02-07": "file is missing",
                   "2027-02-08": "the forecast of 06:00 it started from is not the one its line names"}
    lines[0] = lines[0].replace(b'"missing": []', b'"missing": ["x"]')
    noon_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    assert cn.noon_days()[1]["2027-02-01"].startswith("ledger line was changed")


# --- the answers ------------------------------------------------------------------


@pytest.mark.parametrize("look, gain, answer, still_open", [
    (1, (0.03, 0.05), "the noon forecast stays", False), (1, (0.01, 0.10), "runs on", True), (1, (-0.001, 0.05), "no gain: the noon forecast is dropped", False),
    (2, (0.01, 0.10), "not shown: the noon forecast is dropped", False), (2, (0.03, 0.05), "the noon forecast stays", False),
])
def test_the_answers(look, gain, answer, still_open):
    losses, day = weeks(cn.c.LOOKS[look][2], **{cn.NOON: gain, cn.RULE: (0.0, 0.0)})
    named = losses.rename(columns={cn.c.AVERAGE: cn.MORNING})
    said = cn.judge(named, day, look)
    assert answer in said["answer"] and said["open"] is still_open and said["B"]["answer"].startswith("better" if gain[0] > 0.02 else "not shown")
    for question, old in (("A", cn.MORNING), ("B", cn.RULE)):  # the factor of the page in both
        assert said[question]["statistic"] == pytest.approx(cn.c.statistic(named[cn.NOON].to_numpy(), named[old].to_numpy(), 0.0, 1.3))
    assert cn.judge(named, day, look, 299)["B"] == {"holds": False, "answer": f"incomplete: 299 days in {2026 + look} on which the rule can be made, 300 are needed"}
    named.loc[3, cn.RULE] = np.nan  # a week on which the rule cannot be made is left out of B, and only of B
    assert cn.judge(named, day, look)["B"]["weeks"] == said["B"]["weeks"] - 1 and cn.judge(named, day, look)["A"] == said["A"]


# --- one day by hand, with real files ------------------------------------------------


def test_one_day_by_hand(tmp_path, monkeypatch):
    """Every hour and every method has its own values, so that a mix-up of files, hours or columns shows."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    day, text = pd.Timestamp("2027-01-12"), "2027-01-12"
    hours = cn.ce.evening.local_day_hours(day)
    h = hours.tz_convert(EASTERN).hour.to_numpy()
    iso = pd.Series(5000.0 + 7 * h, index=hours)

    def table(**methods):
        data = {"local_hour": h}
        for prefix, (above, step) in methods.items():
            data |= {f"{prefix}_q{round(q * 100):02d}": iso + above + step * i for q, i in zip(LEVELS, STEPS)}
        return pd.DataFrame(data, index=hours).rename_axis("valid_time_utc")

    for folder in (live.OUT, today_run.home() / "forecasts", noon_run.home() / "forecasts"):
        folder.mkdir(parents=True)
    table(model=(1, 20.0), strong_rule=(40, 30.0)).assign(iso_forecast=iso).to_csv(live.file_of(text, "main"))
    table(today=(2, 15.0))[h >= 6].to_csv(today_run.file_of(text))
    table(noon=(3, 10.0))[h >= 13].to_csv(noon_run.file_of(text))
    # a quarter of the rule's range is 45 MW: its misses are 1 all night, 0.8 from 06:00, 0.6 at 09:00 and 0.4 at 10:00, and 11:00 is not known yet
    miss = lambda k: 1.0 if k <= 5 else 0.8 if k <= 8 else {9: 0.6, 10: 0.4}.get(k, 9.0)  # noqa: E731
    monkeypatch.setattr(evening_run, "load_file", lambda d: Reply(csv_for(d, lambda k: 5000 + 7 * k + 40 + 45 * miss(k) if k <= 11 else None)))
    noon_run.load_of(day - cn.ct.DAY)  # another file that is kept, and must not be the one read
    _, sha = noon_run.load_of(day)
    entry = {"day": text, "made_at": "2027-01-12T12:10:00-05:00", "load_sha256": sha, "starts_from": "frozen", "morning_forecast_sha256": live.sha(today_run.file_of(text).read_bytes())}

    info, f, lost = cn.forecasts([day], {day: (b"line", entry)})
    later, rule = iso[h >= 13].to_numpy(), noon.NUMBERS["rule"]
    assert lost == [] and len(info) == PER_DAY and (info["peak"] == 5161).all()
    np.testing.assert_allclose(f[cn.NOON].to_numpy(), later[:, None] + 3 + 10.0 * STEPS)
    np.testing.assert_allclose(f[cn.MORNING].to_numpy(), later[:, None] + 2 + 15.0 * STEPS)
    by_hand = [[v + 40 + 45 * (a[0] + a[1] + 0.8 * a[2] + 0.6 * a[3] + 0.4 * a[4]) + rule["widths"][str(k)] * 30 * i for i in STEPS]
               for k, v, a in ((k, 5000.0 + 7 * k, rule["shares"][str(k)]) for k in range(13, 24))]
    np.testing.assert_allclose(f[cn.RULE].to_numpy(), by_hand)
    np.testing.assert_allclose(f[cn.TRUSTING].to_numpy(), by_hand)  # no reading jumps on this day

    six = combined_run.file_of(text, "06:00")  # a noon forecast that started from the combined one is compared with that one
    six.parent.mkdir(parents=True)
    table(combined=(5, 12.0))[h >= 6].to_csv(six)
    other = entry | {"starts_from": "combined", "morning_forecast_sha256": live.sha(six.read_bytes())}
    np.testing.assert_allclose(cn.forecasts([day], {day: (b"line", other)})[1][cn.MORNING].to_numpy(), later[:, None] + 5 + 12.0 * STEPS)
    assert cn.starts([day], {day: (b"line", other)}) == {"combined": 1}

    out, losses, _ = cn.measured(info, f, iso - 7)
    assert out["hours"] == PER_DAY and losses.index.min() == pd.Timestamp("2027-01-12 13:00", tz=EASTERN)
    assert [out["scores"][k]["mae"] for k in (cn.NOON, cn.MORNING)] == pytest.approx([10, 9]) and out["scores"][cn.NOON]["width_90"] == pytest.approx(60)
    later_saved = info.assign(saved=pd.Timestamp("2027-01-12 13:00", tz=EASTERN))
    assert cn.measured(later_saved, f, iso)[0]["hours"] == PER_DAY - 1  # saved on the hour: the hour from 13:00 had begun

    next((noon_run.home() / "load" / "20270112").glob("*.csv")).unlink()
    info, f, lost = cn.forecasts([day], {day: (b"line", entry)})
    assert lost == [text] and f[cn.RULE].isna().all().all() and cn.measured(info, f, iso)[0]["scores"][cn.RULE] is None


def test_the_rule_that_believes_every_jump_differs_only_where_one_is_refused():
    hours = cn.ce.evening.local_day_hours(pd.Timestamp("2027-07-12"))
    h = hours.tz_convert(EASTERN).hour.to_numpy()
    saved = pd.DataFrame({f"strong_rule_q{round(q * 100):02d}": 8000.0 + 100 * i for q, i in zip(LEVELS, STEPS)}, index=hours)  # a quarter of the range is 150 MW
    later, one = hours[h >= 13], noon.NUMBERS["rule"]["largest jumps"][0]
    for jump, alike in ((one - 0.1, True), (one + 0.1, False)):
        load = pd.Series(8000.0 + h + np.where(h == 10, 150 * jump, 0), index=hours)
        both = [cn.rule_at_noon(saved, load, later, largest).to_numpy()[:, 3] for largest in (None, (np.inf, np.inf))]
        assert np.allclose(*both) is alike and both[1][0] - 8000 > 150


def test_githubs_times_are_asked_for_the_branch_of_the_noon_forecast(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    asked = {}
    monkeypatch.setattr(cn.evening_upload, "first_seen", lambda **how: (asked.update(how) or {b"line": "2027-01-12T17:16:02Z"}, None))
    assert cn.first_public() == ({b"line": pd.Timestamp("2027-01-12T17:16:02Z")}, None) and asked == {"branch": "noon-record", "place": noon_run.home()}


# --- two whole years ----------------------------------------------------------------


@pytest.fixture(scope="module")
def noons(years, evenings, mornings):  # noqa: F811
    """A noon forecast for every day of 2027 and 2028, saved at 12:10: the forecast of 06:00 moved another 10 MW towards the load."""
    (noon_run.home() / "forecasts").mkdir(parents=True)
    lines, last = [], None
    for path in sorted((today_run.home() / "forecasts").glob("*.csv")):
        day, saved = pd.Timestamp(path.name[:10]), pd.read_csv(path, index_col=0, parse_dates=True)
        saved = saved[saved["local_hour"] >= 13]
        table = pd.DataFrame({"local_hour": saved["local_hour"]} | {f"noon_q{round(q * 100):02d}": saved[f"today_q{round(q * 100):02d}"] - 10 for q in LEVELS}, index=saved.index)
        text = table.round(2).to_csv(lineterminator="\n").encode()
        noon_run.file_of(f"{day:%Y-%m-%d}").write_bytes(text)
        last = line_for(day, text, f"{day:%Y-%m-%d} 12:10", before=last, morning=path.read_bytes())
        lines.append(last)
    noon_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    return lines


@pytest.fixture
def four(world, noons, monkeypatch):  # noqa: F811
    for kept in (world / "data" / "audit").glob("noon_*"):
        kept.unlink()
    load = live_report.actual_load(pd.Timestamp("2027-01-01"), pd.Timestamp("2028-12-31"))
    monkeypatch.setattr(cn, "kept_load", lambda sha: load)
    monkeypatch.setattr(cn, "first_public", lambda: ({line: pd.Timestamp(json.loads(line)["made_at"]) + pd.Timedelta(minutes=55) for line in noons}, None))
    return world


def test_a_whole_year_gives_the_known_answer_once(four, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2028-02-29 23:00"))
    with pytest.raises(SystemExit, match="Not before 01 March 2028"):
        cn.score(1)
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    for name, wrong, said in ((live, ("code_checksums", lambda which: {"load_score.py": "another"}), "not the frozen one"), (noon_run, ("model_checksums", lambda: {}), "not the ones on the page")):
        with monkeypatch.context() as m:
            m.setattr(name, *wrong)
            with pytest.raises(SystemExit, match=said):
                cn.score(1)
    assert capsys.readouterr().out == "" and not (four / "data" / "audit" / "noon_2027.json").exists()
    cn.score(1)
    kept = json.loads((four / "data" / "audit" / "noon_2027.json").read_text())
    assert "the noon forecast stays" in kept["answer"] and kept["A"]["weeks"] == 51 and kept["noon forecasts that do not count"] == {} and kept["days without any noon forecast"] == [] == kept[cn.LOST]
    seen = kept["deciding nothing"]
    assert kept[cn.STARTS] == {"frozen": 357} and seen["days"] == 357 and seen["hours"] == 357 * PER_DAY
    assert kept["hours that began after their line was public"] == 357 * (PER_DAY - 1) and kept["cut against the forecast of 06:00 on those hours"][0] > 0  # public at 13:05
    assert seen["scores"][cn.MORNING]["mae"] - seen["scores"][cn.NOON]["mae"] == pytest.approx(10, abs=0.8)
    assert 0 < seen["scores"][cn.RULE]["mae"] < 40  # the rule ran 90 MW high, and saw it
    assert seen["better in all cases"] is False and seen["cut against the forecast of 06:00 by case"]["9,000 MW or more"] is None
    assert set(kept["code"]) == {"compare_noon.py", "compare_today.py", "compare_evening.py", "compare_2027.py", "live_report.py"}
    with pytest.raises(SystemExit, match="made only once"):
        cn.score(1)
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    with pytest.raises(SystemExit, match="ended at the first look"):
        cn.score(2)


def test_only_days_that_count_for_all_four_are_scored(four):
    paths = [program.file_of(day) for program, day in ((evening_run, "2027-06-01"), (today_run, "2027-07-01"), (noon_run, "2027-08-02"))]
    texts = [path.read_bytes() for path in paths]
    try:
        for path, text in zip(paths, texts):
            path.write_bytes(text + b"\n")
        made = cn.result(1, pd.Timestamp("2028-03-02"))
    finally:
        for path, text in zip(paths, texts):
            path.write_bytes(text)
    assert made["deciding nothing"]["days"] == 354 and made["noon forecasts that do not count"] == {"2027-07-01": "the forecast of 06:00 it started from is not the one its line names", "2027-08-02": "file does not match"}
    assert made["same-day forecasts that do not count"] == {"2027-07-01": "file does not match"}


def test_no_result_is_written_while_github_cannot_be_asked(four, monkeypatch):
    monkeypatch.setattr(cn, "first_public", lambda: ({}, "GitHub's list of the pushes could not be read"))
    with pytest.raises(SystemExit, match="could not be read. Try again later"):
        cn.result(1, pd.Timestamp("2028-03-30"))
    made = cn.result(1, pd.Timestamp("2028-03-31"))  # after thirty days the list saved here decides
    assert made["hours that began after their line was public"] == 0 and "the noon forecast stays" in made["answer"]


def test_missing_days_and_lost_files_are_named(four, monkeypatch):
    lines = bronze.read_jsonl(noon_run.ledger_path())
    lost = [f"{d:%Y-%m-%d}" for d in pd.date_range("2027-07-05", "2027-08-31")]
    days = {pd.Timestamp(e["day"]): (line, e | ({"load_sha256": "lost"} if e["day"] in lost else {})) for line, e in lines if not "2027-03-01" <= e["day"] <= "2027-03-20"}
    load = live_report.actual_load(pd.Timestamp("2027-01-01"), pd.Timestamp("2028-12-31"))
    monkeypatch.setattr(cn, "noon_days", lambda: (days, {}))
    monkeypatch.setattr(noon_run, "ledger", lambda: [e for _, e in days.values()])
    monkeypatch.setattr(cn, "kept_load", lambda sha: None if sha == "lost" else load)
    made = cn.result(1, pd.Timestamp("2028-03-02"))
    assert made["deciding nothing"]["days"] == 337 and len(made["days without any noon forecast"]) == 20 and made[cn.LOST] == lost
    assert "the noon forecast stays" in made["answer"] and made["B"]["answer"].startswith("incomplete: 279 days in 2027")
    monkeypatch.setattr(cn, "noon_days", lambda: ({d: v for d, v in days.items() if d >= pd.Timestamp("2027-03-21")}, {}))
    assert cn.result(1, pd.Timestamp("2028-03-02"))["answer"] == "incomplete: 281 days in 2027, 300 are needed"


def test_the_second_look_reads_two_years(four, monkeypatch):
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    (four / "data" / "audit" / "noon_2027.json").write_text(json.dumps({"open": True}))
    cn.score(2)
    kept = json.loads((four / "data" / "audit" / "noon_2028.json").read_text())
    assert kept["A"]["weeks"] == 104 and kept["deciding nothing"]["days"] == 728 and "stays" in kept["answer"] and "first_years_share" in kept["A"]


def test_the_interim_look_decides_and_keeps_nothing(four, capsys):
    with pytest.raises(SystemExit, match="Not before 01 May 2027"):
        cn.interim(pd.Timestamp("2027-04-30"))
    cn.interim(pd.Timestamp("2027-05-01"))
    shown = capsys.readouterr().out
    assert shown.startswith(f"INTERIM, 01 January to 30 April 2027: it decides nothing. 120 days, {120 * PER_DAY} hours.") and '"answer"' not in shown and '"A"' not in shown
    assert not list((four / "data" / "audit").glob("noon_*"))
