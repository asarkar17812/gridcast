"""Scoring the forecasts of record: which of the two forecasts each day takes, and a made-up year with a known answer."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

from gridcast import combined_run, evening_run, live, of_record, today_run
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_combined as cc  # noqa: E402
import live_report  # noqa: E402
from test_compare_2027 import world, years  # noqa: E402, F401
from test_compare_evening import both, evenings  # noqa: E402, F401
from test_compare_today import mornings, three  # noqa: E402, F401
from test_live import at  # noqa: E402

DAY = pd.Timedelta(days=1)
LATE, LOST = "2027-05-04", "2027-06-01"  # a line of 10:00 that reached GitHub after midnight, and an evening file that is gone


@pytest.fixture(scope="module")
def combined(years, evenings, mornings):  # noqa: F811
    """A combined forecast at each hour of 2027, 10 MW nearer to the load than the frozen model's of the same hour: the frozen ones run 60, 40 and
    20 MW high."""
    (live.OUT / "combined_files.json").write_text(json.dumps({"combined": {"combined.py": "x"}, "mix": {}}))
    (combined_run.home() / "forecasts").mkdir(parents=True)
    lines, last, seen = [], None, {}
    for day in pd.date_range("2027-01-01", "2027-12-31"):
        text = f"{day:%Y-%m-%d}"
        for made, path, when in ((of_record.HOURS[0], live.file_of(text, "main"), f"{day - DAY:%Y-%m-%d} 10:20"), (of_record.HOURS[1], evening_run.file_of(text), f"{day - DAY:%Y-%m-%d} 21:12"),
                                 (of_record.HOURS[2], today_run.file_of(text), f"{text} 06:12")):
            when, saved = pd.Timestamp(when, tz=live.EASTERN).isoformat(), pd.read_csv(path, index_col=0, parse_dates=True)
            table = pd.DataFrame({"local_hour": saved["local_hour"]} | {f"combined_q{round(q * 100):02d}": saved[f"{combined_run.PREFIX[made]}_q{round(q * 100):02d}"] - 10 for q in LEVELS}, index=saved.index)
            out = table.round(2).to_csv(lineterminator="\n").encode()
            combined_run.file_of(text, made).write_bytes(out)
            last = json.dumps({"day": text, "made": made, "made_at": when, "forecast_sha256": live.sha(out), "model_sha256": {"combined.py": "x"}, "previous_line_sha256": last and live.sha(last)}).encode()
            lines.append(last)
            seen[last] = f"{text}T23:00:00-05:00" if (text, made) == (LATE, of_record.HOURS[0]) else when
    combined_run.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    combined_run.file_of(LOST, of_record.HOURS[1]).unlink()
    return seen


@pytest.fixture
def year(three, both, combined, monkeypatch):  # noqa: F811
    for kept in (three / "data" / "audit").glob("combined_*"):
        kept.unlink()
    monkeypatch.setattr(of_record, "uploads", lambda: (combined, None))
    monkeypatch.setattr(cc.c, "not_as_fixed", lambda: [])
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    return three


def test_a_whole_year_gives_the_known_answers_once(year, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2028-02-29 23:00"))
    with pytest.raises(SystemExit, match="Not before 01 March 2028"):
        cc.score(1)
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    with monkeypatch.context() as m:
        m.setattr(cc.c, "not_as_fixed", lambda: ["the code of 'main' is not the frozen one"])
        with pytest.raises(SystemExit, match="not the frozen one"):
            cc.score(1)
    with monkeypatch.context() as m:
        m.setattr(cc.os, "replace", lambda *_: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            cc.score(1, with_gaps=True)
    with pytest.raises(SystemExit, match=rf"(?s)lost or damaged.*21:00.*{LOST}.*add --with-gaps"):  # it may still be on the second copy
        cc.score(1)
    assert capsys.readouterr().out == "" and not (year / "data" / "audit" / "combined_2027.json").exists()  # nothing is shown that is not on disk
    cc.score(1, with_gaps=True)
    kept = json.loads((year / "data" / "audit" / "combined_2027.json").read_text())

    main = kept["10:00"]
    s = main["scores"]["all hours"]
    assert main["answer"] == "yes" and main["days"] == 365
    assert s["FROZEN MODEL"]["mae"] - s[cc.RECORD]["mae"] == pytest.approx(10 * 364 / 365, abs=0.01)  # one day is the frozen model's
    assert s[cc.RULE]["mae"] - s["FROZEN MODEL"]["mae"] == pytest.approx(30, abs=0.1)
    stood_in = main["days on which the frozen model's forecast stood in"]
    assert stood_in == {"days": 1, "by month": {"2027-05": 1}, "why": {LATE: "its line reached GitHub too late"}}
    beside = main["the combined forecast against the frozen model's"]
    assert beside["days"] == 364 and beside["scores"][cc.FROZEN]["mae"] - beside["scores"][cc.RECORD]["mae"] == pytest.approx(10, abs=0.01)

    later = kept["21:00"]
    s = later["deciding nothing"]["scores"]
    assert "the evening forecast stays" in later["answer"] and later["A"]["weeks"] == 51 and later["days on which the frozen model's forecast stood in"]["by month"] == {"2027-06": 1}
    assert s["forecast of 10:00"]["mae"] - s["evening forecast"]["mae"] == pytest.approx(20, abs=0.1) and s["evening forecast"]["mae"] == pytest.approx(30, abs=1.5)

    first = kept["06:00"]
    s = first["deciding nothing"]["scores"]
    assert "the same-day forecast stays" in first["answer"] and first["days on which the frozen model's forecast stood in"]["days"] == 0
    assert s["evening forecast"]["mae"] - s["same-day forecast"]["mae"] == pytest.approx(20 + 10 / 357, abs=0.1) and s["same-day forecast"]["mae"] == pytest.approx(10, abs=1.5)
    assert first["deciding nothing"]["hours"] == 357 * 17 == first["hours that began after the line of the forecast of record was public"]  # saved and public at 06:12: from 07:00
    assert first["cut against the evening forecast on those hours"][1] > 0 and kept["combined forecasts whose files are lost"] == {"21:00": [LOST]}
    assert {"compare_combined.py", "of_record.py", "live_report.py"} <= set(kept["code"])
    with pytest.raises(SystemExit, match="made only once"):
        cc.score(1)
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    with pytest.raises(SystemExit, match="ended at the first look"):
        cc.score(2)


def test_an_hour_counts_only_after_the_forecast_of_record_was_saved(year, combined, monkeypatch):
    real = of_record.choose
    late = lambda day, made, **k: real(day, made, **k) | ({"made_at": "2027-08-10T09:30:00-04:00"} if (f"{day:%Y-%m-%d}", made) == ("2027-08-10", "06:00") else {})  # noqa: E731
    monkeypatch.setattr(of_record, "choose", late)
    made = cc.same_day(cc.c.START, cc.c.LOOKS[1][0], cc.load_of(1, live_report.check()), (combined, None), 1)
    assert made["deciding nothing"]["hours"] == 357 * 17 - 3  # 07:00, 08:00 and 09:00


def test_only_files_whose_line_was_in_time_are_looked_for(year, combined):
    line = next(line for line in combined if json.loads(line)["day"] == LOST and json.loads(line)["made"] == "21:00")
    whole = pd.Timestamp("2027-01-01"), pd.Timestamp("2027-12-31")
    assert cc.lost(*whole, combined) == {"21:00": [LOST]} and cc.lost(whole[0], pd.Timestamp("2027-05-31"), combined) == {}
    assert cc.lost(*whole, combined | {line: "2027-06-01T00:00:00-04:00"}) == {}


def test_no_result_while_github_cannot_be_asked(year, combined, monkeypatch):
    monkeypatch.setattr(of_record, "uploads", lambda: ({}, "the uploads could not be read"))
    with pytest.raises(SystemExit, match="could not be read. Try again later"):
        cc.result(1, pd.Timestamp("2028-03-30"), [])
    made = cc.result(1, pd.Timestamp("2028-03-31"), [])  # after thirty days the lists saved here decide, and here there is none
    assert made["10:00"]["days on which the frozen model's forecast stood in"]["days"] == 365 and made["10:00"]["the combined forecast against the frozen model's"] is None
    assert made["10:00"]["scores"]["all hours"][cc.RECORD]["mae"] == made["10:00"]["scores"]["all hours"]["FROZEN MODEL"]["mae"]


def test_a_day_that_cannot_be_settled_is_waited_for_and_then_the_frozen_models(year, combined):
    day = pd.Timestamp("2027-07-01")
    extra = combined | {json.dumps({"day": "2027-07-01", "made": "10:00", "x": 1}).encode(): "2027-06-30T12:00:00-04:00"}  # GitHub has a line that is missing here
    line = next(line for line in combined if json.loads(line)["day"] == "2027-07-01" and json.loads(line)["made"] == "10:00")
    del extra[line]
    with pytest.raises(SystemExit, match="2027-07-01, 10:00: GitHub has a line"):
        cc.choices([day], "10:00", (extra, None))
    found = cc.choices([day], "10:00", (extra, None), decided=True)[day]
    assert found["model"] == "frozen" and "GitHub has a line" in found["why"] and len(of_record.levels(found)) == 24


def test_the_daily_scores_other_choice_is_named(year, combined, monkeypatch):
    days = list(pd.date_range("2027-01-01", "2027-01-03"))
    chosen = cc.choices(days, "10:00", (combined, None))
    cc.daily_score.home().mkdir(parents=True, exist_ok=True)
    sums = [chosen[days[0]]["forecast_sha256"], "another", None]
    cc.daily_score.ledger_path().write_text("".join(json.dumps({"day": f"{d:%Y-%m-%d}"} | ({"record_sha256": s} if s else {})) + "\n" for d, s in zip(days, sums)))
    try:
        assert cc.unlike_daily_score(chosen) == ["2027-01-02"]
    finally:
        cc.daily_score.ledger_path().unlink()


def test_too_few_days_give_no_answer(year, combined, monkeypatch):
    table = live_report.check()
    few = table.assign(**{"does not count": table["does not count"].mask(table["day"] < "2027-03-10", "made with changed code")})
    few.attrs = table.attrs
    days = cc.counting(few, *live_report.TEST)
    assert cc.ten(days, cc.load_of(1, table), (combined, None))["answer"] == "incomplete: 297 days count, 300 are needed"


def test_the_interim_look_keeps_nothing(year, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2027-04-30 12:00"))
    with pytest.raises(SystemExit, match="Not before 01 May 2027"):
        cc.interim(pd.Timestamp("2027-04-30"))
    monkeypatch.setattr(live, "now", at("2027-05-02 12:00"))
    cc.interim(pd.Timestamp("2027-05-02"))
    shown = capsys.readouterr().out
    assert "it decides nothing" in shown and '"answer"' not in shown and not list((year / "data" / "audit").glob("combined_*"))
    assert json.loads(shown.split("\n", 1)[1])["10:00"]["days"] == 120
