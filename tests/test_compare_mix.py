"""The mix of three methods on 2027: which recorded days count, how it is judged, and one whole year with a known result."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import evening_upload, live
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "scripts"), str(Path(__file__).resolve().parent)]
import compare_mix as m  # noqa: E402
import test_compare_2027 as before  # noqa: E402
from test_live import at  # noqa: E402

c, r, years, weeks = m.c, m.record, before.years, before.weeks
BY = {"weather": 10, "network": 20, "series": 30}  # MW by which each part runs lower than the average, which is 60 MW high


# --- the judgement ------------------------------------------------------------------------


@pytest.mark.parametrize("look, gain, summer, answer, still_open", [
    (1, (0.05, 0.05), 0, "the mix may replace it", False), (1, (0.01, 0.10), 0, "not shown, and the comparison runs on", True), (1, (-0.001, 0.05), 0, "no gain", False),
    (1, (0.05, 0.05), 1, "but not in June to August, and the comparison runs on", True), (2, (0.05, 0.05), 1, "but not in June to August: the mix is dropped", False),
    (2, (0.01, 0.10), 0, "not shown: the mix is dropped", False), (2, (0.03, 0.05), 0, "the mix may replace it", False),
])
def test_the_answers(look, gain, summer, answer, still_open):
    losses, day = weeks(c.LOOKS[look][2], **{m.MIX: gain})
    if summer:
        losses.loc[day.dt.month.isin([6, 7, 8]), m.MIX] = losses[c.AVERAGE] * 1.001
    said = m.judge(losses, day, look)
    assert answer in said["answer"] and said["open"] is still_open


def test_too_few_days_are_named():
    year = pd.date_range("2027-01-04", "2027-12-26")
    assert m.enough(year, year, 1) == []
    lacking = m.enough(year, year[~year.month.isin([7, 8])][:240], 1)
    assert "240 days with the mix in 2027" in lacking[0] and "30 days with the mix in June to August 2027" in lacking[1]
    assert len(m.enough(year, year, 2)) == 3  # the second look asks for days of 2028


# --- a whole year, recorded every morning ---------------------------------------------------


def line_for(main, text, last, **other):
    made_at = pd.Timestamp(main["day"]).tz_localize(EASTERN) - pd.Timedelta(hours=13, minutes=44)
    entry = {"day": main["day"], "made_at": made_at.isoformat(), "inputs_sha256": main["inputs_sha256"], "training_sha256": main["training_sha256"], "forecast_sha256": live.sha(text),
             "model_sha256": r.MODEL | r.WEIGHTS, "versions": r.VERSIONS, "previous_line_sha256": last and live.sha(last)}
    return json.dumps(entry | other).encode()


@pytest.fixture(scope="module")
def mornings(years):  # noqa: F811
    """A mix for every day of 2027 and 2028."""
    (r.home() / "forecasts").mkdir(parents=True)
    lines, last = [], None
    for main in live.ledger():
        saved = pd.read_csv(live.file_of(main["day"], "main"), index_col=0, parse_dates=True)
        q = lambda by: {level: saved[f"model_q{round(level * 100):02d}"] - by for level in LEVELS}  # noqa: E731
        table = pd.DataFrame({"local_hour": saved["local_hour"]} | {f"{name}_q{round(level * 100):02d}": v for name, by in ({"mix": 20} | BY).items() for level, v in q(by).items()}, index=saved.index)
        text = table.round(2).to_csv(lineterminator="\n").encode()
        r.file_of(main["day"]).write_bytes(text)
        last = line_for(main, text, last)
        lines.append(last)
    return lines


@pytest.fixture
def world(years, mornings, monkeypatch):  # noqa: F811
    for path in (years / "data" / "audit").glob("compare_*"):
        path.unlink()
    put(mornings, monkeypatch)
    return years


def put(lines, monkeypatch, late=(), problem=None):
    """The ledger as it lies here, and GitHub's time for each line: a minute after it was made, or for the days ``late`` at midnight."""
    r.ledger_path().write_bytes(b"\n".join(lines) + b"\n")
    when = lambda e: f"{e['day']}T00:00:00-05:00" if e["day"] in late else str(pd.Timestamp(e["made_at"]) + pd.Timedelta(minutes=1))  # noqa: E731
    seen = {line: when(json.loads(line)) for line in lines}
    monkeypatch.setattr(evening_upload, "first_seen", lambda branch, place: (seen, problem) if (branch, place) == ("mix-record", r.home()) else ({}, "another branch"))


def answer(look=1):
    return json.loads(m.kept(look).read_text())


def test_a_whole_year_gives_the_known_answer_once(world, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2028-02-29 23:00"))
    with pytest.raises(SystemExit, match="Not before 01 March 2028"):
        m.score(1)
    assert not m.kept(1).exists() and capsys.readouterr().out == ""
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    m.score(1)
    kept = answer()
    assert kept["days"] == kept["days with the mix"] == 357 and kept["hours"] == 357 * 24 and kept["claim"]["weeks"] == 51 and kept["days that keep the average"] == kept["lost"] == {}
    assert "the mix may replace it" in kept["answer"] and kept["open"] is False and kept["packages of the mix"] == [r.VERSIONS]
    mae = {name: v["scores"]["mae"] for name, v in kept["deciding nothing"].items()}
    assert mae[c.AVERAGE] - mae[m.MIX] == pytest.approx(20, abs=1.5) and mae[c.AVERAGE] - mae[m.WEATHER] == pytest.approx(10, abs=1.5)
    assert mae[c.AVERAGE] - mae[m.WITHOUT] == pytest.approx(40 / 3, abs=1.5)
    assert "the mix may replace it" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="made only once"):
        m.score(1)
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    with pytest.raises(SystemExit, match="ended at the first look"):
        m.score(2)
    m.kept(1).write_text(json.dumps(kept | {"open": True}))
    m.score(2)
    assert answer(2)["claim"]["weeks"] == 104 and answer(2)["days"] == 728 and answer(2)["open"] is False


def test_a_day_without_a_mix_that_counts_keeps_the_average(world, mornings, monkeypatch):
    lines, mains = list(mornings), live.ledger()
    change = {"2027-03-02": {"model_sha256": {}}, "2027-03-03": {"inputs_sha256": "other"}, "2027-03-04": {"made_at": "2027-03-04T00:00:00-05:00"}}
    last, new = None, []
    for main, line in zip(mains, lines):
        if main["day"] == "2027-03-01":
            continue  # a morning on which the program failed
        new.append(line_for(main, r.file_of(main["day"]).read_bytes(), last, **change.get(main["day"], {})))
        last = new[-1]
    i = next(k for k, line in enumerate(new) if json.loads(line)["day"] == "2027-03-06")
    new[i] = new[i].replace(b"T10:16", b"T10:15")
    put(new, monkeypatch, late=("2027-03-05",))
    m.score(1)
    assert answer()["days that keep the average"] == {
        "not recorded": ["2027-03-01"], "made with another model": ["2027-03-02"], "made from other inputs than the forecast of 10:00": ["2027-03-03"],
        "made after the day began": ["2027-03-04"], "not on GitHub before the day began": ["2027-03-05"], "ledger line was changed, or lines after it were removed": ["2027-03-06"]}
    assert answer()["days"] == 357 and answer()["days with the mix"] == 351
    beside = answer()["deciding nothing"]
    assert beside[m.MIX]["hours"] - beside[m.WEATHER]["hours"] == 6 * 24
    days = [pd.Timestamp("2027-03-01"), pd.Timestamp("2027-03-07")]
    _, f, whole = m.forecasts(days, m.recorded()[0])
    assert (f[m.MIX] - f[c.AVERAGE]).groupby(whole).mean()[0.5].round(6).to_dict() == {False: 0.0, True: -20.0}


def test_lost_files_are_listed_before_anything_is_written(world, monkeypatch):
    path = r.file_of("2027-06-01")
    kept = path.read_bytes()
    path.write_bytes(kept + b" ")
    try:
        with pytest.raises(SystemExit, match="(?s)Nothing is written yet, and no loss was computed.*the mix: file does not match.*2027-06-01"):
            m.score(1)
        assert not m.kept(1).exists()
        m.score(1, with_gaps=True)
        assert answer()["days with the mix"] == 356 and answer()["lost"] == {"the mix: file does not match": ["2027-06-01"]}
    finally:
        path.write_bytes(kept)


def test_a_later_line_counts_if_the_file_is_the_one_it_names(world, mornings, monkeypatch):
    first = json.loads(mornings[0]) | {"forecast_sha256": "of a draft that was never finished"}
    lines = [json.dumps(first).encode()]
    for main in live.ledger()[:5]:
        lines.append(line_for(main, r.file_of(main["day"]).read_bytes(), lines[-1]))
    put(lines, monkeypatch)
    assert [e["why not"] for e in m.recorded()[0].values()] == [""] * 5


def test_a_day_recorded_twice_counts_by_the_first_line_that_meets_every_condition(world, mornings, monkeypatch):
    """The forecast of 10:00 was made again with the same numbers: its inputs file has other bytes, and the mix came out the same."""
    lines = []
    for main in live.ledger()[:5]:
        text = r.file_of(main["day"]).read_bytes()
        for other in [{"inputs_sha256": "of the first try"}] * (main["day"] == "2027-01-03") + [{}]:
            lines.append(line_for(main, text, lines[-1] if lines else None, **other))
    put(lines, monkeypatch)
    assert len(lines) == 6 and [e["why not"] for e in m.recorded()[0].values()] == [""] * 5
    put(lines[:3], monkeypatch)
    assert m.recorded()[0][pd.Timestamp("2027-01-03")]["why not"] == "made from other inputs than the forecast of 10:00"


@pytest.mark.parametrize("damage, lacking", [(lambda lines: [], 731), (lambda lines: lines[:300], 431), (lambda lines: [*lines[:100], lines[100][:40], *lines[101:]], 1)])
def test_a_ledger_that_lacks_a_public_line_stops_it(world, mornings, monkeypatch, damage, lacking):
    put(mornings, monkeypatch)
    r.ledger_path().write_bytes(b"".join(line + b"\n" for line in damage(mornings)))
    for job in (m.days, lambda: m.score(1), lambda: m.score(1, with_gaps=True)):
        with pytest.raises(SystemExit, match=f"lacks {lacking} lines? that (is|are) on GitHub.*Bring back"):
            job()
    assert not m.kept(1).exists()


def test_it_waits_for_github_thirty_days(world, mornings, monkeypatch):
    put(mornings, monkeypatch, problem="GitHub's list could not be read")
    with pytest.raises(SystemExit, match="Try again later"):
        m.score(1)
    monkeypatch.setattr(live, "now", at("2028-03-31 12:00"))
    m.score(1)
    assert answer()["GitHub's list of uploads could not be read, so only the list saved here was used"] is True


def test_the_state_of_the_record_shows_no_score(world, mornings, monkeypatch, capsys):
    put(mornings[:100], monkeypatch, late=("2027-02-02",))
    monkeypatch.setattr(m.live_report, "actual_load", lambda *a: pytest.fail("the load was read"))
    m.days()
    said = capsys.readouterr().out
    assert "731 days since 1 January 2027 with a forecast of 10:00 so far, 99 of them" in said and "not on GitHub before the day began: 2027-02-02" in said and "MW" not in said
