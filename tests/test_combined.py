"""The combined forecast: made at three hours from saved files only, saved once, and of record only if it was public in time."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import combined, combined_run, evening_gains, evening_run, live, mild_day, of_record, rain_snow_sun, today, today_run
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import combined_forecast  # noqa: E402
from test_evening import DAY, TODAY, evening_of  # noqa: E402, F401
from test_live import at  # noqa: E402
from test_today import morning_of  # noqa: E402, F401
from test_upload import place  # noqa: E402, F401

TEN, EVENING, SIX = of_record.HOURS
TEXT, REPOSITORY = f"{DAY:%Y-%m-%d}", Path(__file__).resolve().parents[1]
MIX = {"mix_model.py": "a", "config.json": "b"}
TODAYS = {"mild days": mild_day.WEIGHTS, "rain, snow and sun": dict.fromkeys(rain_snow_sun.WEIGHTS, 0.0), "weather news": evening_gains.WEATHER, "same day": today.WEIGHTS, "known": evening_gains.KNOWN,
          "gains": {str(h): list(row) for h, row in enumerate(evening_gains.GAINS)}}


def mix_of(day, **line):
    """A saved mix for ``day``: the frozen model's forecast of 10:00, made of two parts that are 30 MW lower and a third that is 60 MW higher."""
    saved, entry = evening_run.saved_forecast(day)
    q = pd.DataFrame({f"{part}_q{round(level * 100):02d}": saved[f"model_q{round(level * 100):02d}"] + add for part, add in (("mix", 0), ("weather", -40), ("network", -20), ("series", 60)) for level in LEVELS}, index=saved.index)
    path = combined_run.mix_home() / "forecasts" / f"{day:%Y-%m-%d}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(q.rename_axis("valid_time_utc").to_csv(lineterminator="\n").encode())
    bronze.append_jsonl(combined_run.mix_home() / "ledger.jsonl", {"day": f"{day:%Y-%m-%d}", "forecast_sha256": live.sha(path.read_bytes()), "morning_forecast_sha256": entry["forecast_sha256"], "model_sha256": MIX} | line)


@pytest.fixture
def ready(morning_of, monkeypatch):  # noqa: F811
    """12 January 2027, 06:10: everything that the combined forecasts of that day start from is saved."""
    today_run.run(at("2027-01-12 06:10"))
    mix_of(DAY)
    (live.OUT / "combined_files.json").write_text(json.dumps({"combined": combined_run.model_checksums(), "mix": MIX}))
    return morning_of[0]


def chain():
    out = []
    for when in ("2027-01-11 10:20", "2027-01-11 21:20", "2027-01-12 06:20"):
        new, failed = combined_run.run(at(when))
        assert not failed
        out += new
    return out


def middle(made, day=DAY):
    return combined_run.saved(day, made)[0]["combined_q50"].to_numpy()


def seen_at(**times):
    """GitHub's times for the lines of the combined ledger, by the hour of making."""
    return {line: times[e["made"][:2].join(("h", ""))] for line, e in bronze.read_jsonl(combined_run.ledger_path()) if f"h{e['made'][:2]}" in times}, None


# --- the formula ------------------------------------------------------------------


def test_with_todays_numbers_and_todays_average_it_is_todays_forecast(ready, monkeypatch):
    monkeypatch.setattr(combined, "NUMBERS", TODAYS)
    chain()
    for made in (EVENING, SIX):
        mine, theirs = combined_run.saved(DAY, made)[0], combined_run.frozen(DAY, made)[0]
        q = theirs[[f"{combined_run.PREFIX[made]}_q{round(level * 100):02d}" for level in LEVELS]].to_numpy()
        np.testing.assert_allclose(mine[combined_run.COLUMNS].to_numpy(), q, atol=0.03)  # each program rounds to 0.01 MW and builds on rounded files
        assert np.abs(mine["combined_q50"] - evening_run.saved_forecast(DAY)[0]["model_q50"].reindex(mine.index)).min() > 1  # so it is not simply the forecast of 10:00


def test_the_great_holidays_are_the_days_themselves_and_the_weekdays_they_are_observed_on():
    days = pd.Series(pd.date_range("2026-12-01", "2027-12-31"))
    assert days[combined.great_holiday(days)].dt.strftime("%m-%d").tolist() == ["12-25", "01-01", "07-04", "07-05", "11-25", "12-24", "12-25", "12-31"]  # 4 July 2027 is a Sunday; Christmas 2027 and New Year 2028 are Saturdays
    assert not combined.great_holiday(pd.Series(pd.to_datetime(["2026-11-19", "2026-11-27", "2027-05-31", "2027-07-06"]))).any()
    from pandas.tseries.holiday import USFederalHolidayCalendar
    every = pd.Series(pd.date_range("2011-01-01", "2030-12-31"))
    observed = every[every.isin(USFederalHolidayCalendar().holidays("2010-12-01", "2031-01-31"))]
    great = observed[((observed.dt.month == 1) & (observed.dt.day < 3)) | (observed.dt.month == 12) | (observed.dt.month == 7) | ((observed.dt.month == 11) & (observed.dt.day > 21))]
    assert combined.great_holiday(great).all() and not combined.great_holiday(observed.drop(great.index)).any()


def test_on_days_the_pretrained_model_cannot_read_the_two_other_parts_are_used():
    x = pd.DataFrame({"local_day": pd.to_datetime(["2027-01-12"] * 2 + ["2027-01-13"] * 2 + ["2027-07-05"] * 2), "temp": [1.0, 2, 3, None, 20, 21]})
    mix, weather, network = (np.full((6, 7), v) for v in (100.0, 80.0, 90.0))
    assert combined.start(x, mix, weather, network)[:, 0].tolist() == [100, 100, 85, 85, 85, 85]


def test_the_run_uses_them_and_says_so(ready, monkeypatch):
    monkeypatch.setattr(combined, "great_holiday", lambda days: pd.Series(True, index=days.index))
    entry = combined_run.run(at("2027-01-11 10:20"))[0][0]
    lower = middle(TEN)
    assert entry["starts_from"] == "the mix without its pretrained model"
    monkeypatch.setattr(combined, "great_holiday", lambda days: pd.Series(False, index=days.index))
    q = combined_run.forecast(DAY, TEN, entry)["combined_q50"].to_numpy()
    np.testing.assert_allclose(q - lower, 30, atol=0.02)


def test_the_numbers_have_every_term_and_stay_small():
    n = combined.NUMBERS
    assert set(n["mild days"]) == set(mild_day.WEIGHTS) and set(n["rain, snow and sun"]) == set(rain_snow_sun.WEIGHTS) and set(n["weather news"]) == set(evening_gains.WEATHER) and set(n["same day"]) == set(today.WEIGHTS)
    assert n["known"] == evening_gains.KNOWN and sorted(n["gains"], key=int) == [str(h) for h in range(24)] and {len(v) for v in n["gains"].values()} == {1 + len(n["known"])}
    assert np.abs(np.array(list(n["gains"].values()))).max() < 1


def test_the_forecast_of_six_is_refused_for_earlier_hours():
    with pytest.raises(ValueError, match="from 06:00 on"):
        combined.at_six(pd.DataFrame({"local_hour": [5, 6]}), np.ones((2, 7)), None, 0.0, 0.0)


# --- the run -------------------------------------------------------------------------


def test_each_forecast_is_made_once_from_saved_files_and_nothing_else_is_touched(ready, monkeypatch):
    others = lambda: {p: p.read_bytes() for p in ready.rglob("*") if p.is_file() and "combined" not in p.parts}  # noqa: E731
    monkeypatch.setattr(evening_run, "load_file", None)  # a download would fail
    monkeypatch.setattr(evening_run, "from_noaa", None)
    before, lines = others(), chain()
    assert [(e["day"], e["made"]) for e in lines] == [(TEXT, TEN), (TEXT, EVENING), (TEXT, SIX)] and others() == before
    raw = bronze.read_jsonl(combined_run.ledger_path())
    assert [e["previous_line_sha256"] for _, e in raw] == [None, live.sha(raw[0][0]), live.sha(raw[1][0])]
    assert combined_run.run(at("2027-01-12 07:00")) == ([], {})
    assert list(combined_run.saved(DAY, TEN)[0].columns) == ["local_hour", *combined_run.COLUMNS]  # nothing of NYISO's
    assert len(middle(TEN)) == 24 and len(middle(SIX)) == 18 and np.abs(middle(EVENING) - middle(TEN)).max() > 1 and np.abs(middle(SIX) - middle(EVENING)[6:]).max() > 1


def test_every_saved_forecast_comes_out_again_and_a_lost_file_is_named(ready, monkeypatch):
    chain()
    assert combined_run.again() == {f"{TEXT} {made}": 0.0 for made in of_record.HOURS}
    monkeypatch.setattr(combined, "NUMBERS", combined.NUMBERS | {"gains": {h: [2 * v for v in row] for h, row in combined.NUMBERS["gains"].items()}, "same day": {k: 2 * v for k, v in combined.NUMBERS["same day"].items()}})
    apart = combined_run.again()
    assert apart[f"{TEXT} {TEN}"] == 0 and apart[f"{TEXT} {EVENING}"] > 1 and apart[f"{TEXT} {SIX}"] > 1
    next((evening_run.home() / "load").rglob("*.csv")).write_bytes(b"damaged")
    assert "no kept file" in combined_run.again()[f"{TEXT} {EVENING}"]


def test_the_misses_are_taken_from_the_combined_forecasts_where_there_are_any(ready):
    theirs = evening_run.saved_forecast(TODAY)[0]
    higher = pd.DataFrame({c: theirs[c.replace("combined", "model")] + 150 for c in combined_run.COLUMNS}, index=theirs.index).rename_axis("valid_time_utc")
    combined_run.save(higher, {}, TODAY, TEN, at("2027-01-10 10:20")())  # as if the combined forecast of that day had been 150 MW higher
    line = chain()[1]
    assert line["past_frozen_days"] == [f"{d:%Y-%m-%d}" for d in pd.date_range(DAY - 7 * combined_run.DAY, TODAY - combined_run.DAY)]
    assert line["past_forecasts_sha256"][f"{TODAY:%Y-%m-%d}"] == combined_run.saved(TODAY, TEN)[1]["forecast_sha256"]
    against_higher = middle(EVENING)
    combined_run.file_of(f"{TODAY:%Y-%m-%d}", TEN).unlink()  # now that day's misses are taken from the frozen model's forecast
    combined_run.file_of(TEXT, EVENING).unlink()
    combined_run.run(at("2027-01-11 22:20"))
    assert combined_run.ledger()[-1]["past_frozen_days"][-1] == f"{TODAY:%Y-%m-%d}" and (middle(EVENING) - against_higher).mean() > 10


def test_without_what_it_starts_from_it_waits_and_a_later_run_makes_it_good(ready):
    ledger = combined_run.mix_home() / "ledger.jsonl"
    text = ledger.read_bytes()
    ledger.unlink()
    new, failed = combined_run.run(at("2027-01-11 21:20"))
    assert new == [] and [str(e) for e in failed.values()] == ["the mix is not saved yet", "the combined forecast of 10:00 is not saved"] and all(isinstance(e, combined_run.NotYet) for e in failed.values())
    ledger.write_bytes(text)
    new, failed = combined_run.run(at("2027-01-11 21:45"))
    assert [e["made"] for e in new] == [TEN, EVENING] and not failed


@pytest.mark.parametrize("line, words", [({"model_sha256": {"mix_model.py": "z"}}, "not made by the files fixed"), ({"morning_forecast_sha256": "0" * 64}, "another forecast of 10:00")])
def test_a_mix_made_otherwise_is_refused(ready, line, words):
    (combined_run.mix_home() / "ledger.jsonl").unlink()
    mix_of(DAY, **line)
    new, failed = combined_run.run(at("2027-01-11 10:20"))
    assert new == [] and words in str(failed[f"{TEXT} {TEN}"])


def test_other_files_than_the_fixed_ones_make_nothing(ready, monkeypatch):
    monkeypatch.setattr(combined_run, "model_checksums", lambda: {"combined.py": "other"})
    new, failed = combined_run.run(at("2027-01-11 10:20"))
    assert new == [] and "not those fixed" in str(failed[f"{TEXT} {TEN}"])


def test_what_is_due_follows_the_clock(ready):
    due = lambda t: [(f"{d:%d}", made) for d, made in combined_run.due(at(t)())]  # noqa: E731
    assert due("2027-01-11 05:59") == [] and due("2027-01-11 06:05") == [("11", SIX)] and due("2027-01-11 09:30") == [("11", SIX), ("12", TEN)]
    assert due("2027-01-11 10:00") == [("12", TEN)] and due("2027-01-11 21:00") == [("12", TEN), ("12", EVENING)]


def test_a_forecast_that_would_not_count_is_not_saved(ready):
    times = iter([at("2027-01-11 23:59")(), at("2027-01-12 00:00")(), at("2027-01-12 00:00")()])
    new, failed = combined_run.run(lambda: next(times))
    assert new == [] and "too late" in str(failed[f"{TEXT} {TEN}"]) and not combined_run.ledger_path().exists()
    assert combined_run.too_late(DAY, SIX) == pd.Timestamp("2027-01-12 10:00", tz=EASTERN)


def test_a_save_that_was_cut_off_is_completed(ready):
    chain()
    path = combined_run.file_of(TEXT, EVENING)
    path.rename(path.with_suffix(".csv.part"))
    assert combined_run.run(at("2027-01-11 21:50")) == ([], {}) and path.exists() and len(combined_run.ledger()) == 3


def test_a_damaged_forecast_is_made_again_while_it_is_due_and_the_damaged_one_is_kept(ready):
    combined_run.run(at("2027-01-11 10:20"))
    path = combined_run.file_of(TEXT, TEN)
    good = path.read_bytes()
    path.write_bytes(b"x")
    new, failed = combined_run.run(at("2027-01-11 10:50"))
    assert len(new) == 1 and not failed and path.read_bytes() == good and path.with_name(f"{path.name}.1.aside").read_bytes() == b"x"
    assert of_record.choose(TEXT, TEN, NEXT_DAY, seen_at(h10="2027-01-11T16:00:00Z"))["model"] == "combined"


def test_a_ledger_that_does_not_continue_the_public_one_is_put_right(ready):
    combined_run.run(at("2027-01-11 10:20"))
    public, path, notes = combined_run.ledger_path().read_bytes(), combined_run.ledger_path(), []
    assert combined_run.run(at("2027-01-11 10:50"), public, notes) == ([], {}) and combined_run.run(at("2027-01-11 10:50"), b"", notes) == ([], {}) and notes == []
    path.write_bytes(public[:-40])  # damaged after its upload
    assert combined_run.run(at("2027-01-11 10:50"), public, notes) == ([], {}) and path.read_bytes() == public and "did not continue" in notes[0]
    assert (path.parent / "ledger.jsonl.1.aside").read_bytes() == public[:-40]
    path.unlink()  # a folder restored without it
    combined_run.run(at("2027-01-11 21:20"), public, notes)
    assert path.read_bytes().startswith(public) and [e["made"] for e in combined_run.ledger()] == [TEN, EVENING]


# --- the forecast of record -----------------------------------------------------------


NEXT_DAY = pd.Timestamp("2027-01-13 08:00", tz=EASTERN)


def test_public_in_time_it_is_the_one_of_record(ready):
    chain()
    seen = seen_at(h10="2027-01-11T15:21:00Z", h21="2027-01-12T04:59:59Z", h06="2027-01-12T14:59:59Z")  # one second before midnight, and before 10:00
    for made in of_record.HOURS:
        choice = of_record.choose(TEXT, made, NEXT_DAY, seen)
        assert choice["model"] == "combined" and choice["file"] == f"{TEXT}.{made[:2]}.csv" and "why" not in choice
        assert of_record.levels(choice)[0.5].to_numpy() == pytest.approx(middle(made))


def test_public_too_late_or_never_the_frozen_one_stands_in(ready):
    chain()
    seen = seen_at(h10="2027-01-12T05:00:00Z", h06="2027-01-12T15:00:00Z")
    out = {made: of_record.choose(TEXT, made, NEXT_DAY, seen) for made in of_record.HOURS}
    assert {c["model"] for c in out.values()} == {"frozen"}
    assert [out[made]["why"] for made in of_record.HOURS] == ["its line reached GitHub too late", "its line never reached GitHub", "its line reached GitHub too late"]
    assert [out[made]["file"] for made in of_record.HOURS] == [f"{TEXT}.main.csv", f"{TEXT}.csv", f"{TEXT}.csv"]
    assert out[TEN]["forecast_sha256"] == evening_run.saved_forecast(DAY)[1]["forecast_sha256"] and of_record.levels(out[TEN]).shape == (24, 7) and of_record.levels(out[SIX]).shape == (18, 7)


def test_while_it_can_still_come_or_github_cannot_be_asked_there_is_no_answer(ready):
    with pytest.raises(of_record.NotKnownYet, match="can still come"):
        of_record.choose(TEXT, TEN, at("2027-01-11 11:00")(), ({}, None))
    chain()
    with pytest.raises(of_record.NotKnownYet, match="not on GitHub yet"):
        of_record.choose(TEXT, TEN, at("2027-01-11 11:00")(), ({}, None))
    with pytest.raises(of_record.NotKnownYet, match="no answer"):
        of_record.choose(TEXT, TEN, NEXT_DAY, ({}, "no answer"))
    assert of_record.choose(TEXT, TEN, at("2027-01-11 11:00")(), seen_at(h10="2027-01-11T15:21:00Z"))["model"] == "combined"  # known as soon as it is public
    assert of_record.choose(TEXT, TEN, NEXT_DAY, (seen_at(h10="2027-01-11T15:21:00Z")[0], "no answer"))["model"] == "combined"  # the list saved here shows it


@pytest.mark.parametrize("harm, words", [("file", "missing or is not the one"), ("code", "other files"), ("line", "record was changed")])
def test_a_damaged_record_is_not_of_record(ready, harm, words):
    chain()
    seen, lines = seen_at(h10="2027-01-11T15:21:00Z"), combined_run.ledger_path().read_bytes().splitlines(keepends=True)
    if harm == "file":
        combined_run.file_of(TEXT, TEN).write_bytes(b"x")
    elif harm == "code":
        (live.OUT / "combined_files.json").write_text(json.dumps({"combined": {}, "mix": MIX, "earlier": [{"x": "y"}]}))
    else:
        first = json.loads(lines[0]) | {"missing": ["x"]}
        combined_run.ledger_path().write_bytes(b"".join([json.dumps(first).encode() + b"\n", *lines[1:]]))
        seen = seen_at(h10="2027-01-11T15:21:00Z")
    choice = of_record.choose(TEXT, TEN, NEXT_DAY, seen)
    assert choice["model"] == "frozen" and words in choice["why"]


def test_a_file_without_all_its_hours_is_not_of_record(ready):
    chain()
    path, sha = combined_run.file_of(TEXT, TEN), combined_run.ledger()[0]["forecast_sha256"]
    path.write_bytes(b"\n".join(path.read_bytes().splitlines()[:-1]) + b"\n")
    text = combined_run.ledger_path().read_text().replace(sha, live.sha(path.read_bytes()))
    combined_run.ledger_path().write_text(text.splitlines()[0] + "\n")
    assert "lacks hours" in of_record.choose(TEXT, TEN, NEXT_DAY, seen_at(h10="2027-01-11T15:21:00Z"))["why"]


def test_a_repaired_list_of_files_keeps_the_days_made_before(ready):
    chain()
    (live.OUT / "combined_files.json").write_text(json.dumps({"combined": {"combined.py": "repaired"}, "mix": MIX, "earlier": [combined_run.model_checksums()]}))
    assert of_record.choose(TEXT, TEN, NEXT_DAY, seen_at(h10="2027-01-11T15:21:00Z"))["model"] == "combined"


def test_a_past_answer_cannot_change_because_something_is_missing_here(ready, monkeypatch):
    chain()
    late, path = seen_at(h10="2027-01-12T09:00:00Z")[0], combined_run.ledger_path()
    with pytest.raises(of_record.NotKnownYet, match="gaps"):  # dated late by a list that may have lost an earlier push
        of_record.choose(TEXT, TEN, NEXT_DAY, (late, "gaps"))
    with pytest.raises(of_record.NotKnownYet, match="not on GitHub yet"):  # GitHub's list is a little behind
        of_record.choose(TEXT, TEN, at("2027-01-12 00:20")(), ({}, None))
    assert of_record.choose(TEXT, TEN, at("2027-01-12 01:20")(), ({}, None))["why"] == "its line never reached GitHub"
    path.unlink()
    with pytest.raises(of_record.NotKnownYet, match="missing in the ledger here"):
        of_record.choose(TEXT, TEN, NEXT_DAY, (late, None))


def test_the_list_of_uploads_must_reach_back_to_the_start(ready, monkeypatch):
    push = {"id": 1, "timestamp": "2027-01-11T15:21:00Z", "activity_type": "push", "after": "a"}
    monkeypatch.setattr(of_record.evening_upload, "first_seen", lambda **k: ({b"x": push["timestamp"]}, None))
    monkeypatch.setattr(of_record.evening_upload, "listed", lambda **k: [push])
    assert "does not reach back" in of_record.uploads()[1]
    monkeypatch.setattr(of_record.evening_upload, "saved", lambda place: [push | {"activity_type": "branch_creation"}])
    assert of_record.uploads()[1] is None
    monkeypatch.setattr(of_record.evening_upload, "first_seen", lambda **k: 1 / 0)
    assert "could not be read" in of_record.uploads()[1]


def test_with_neither_there_is_none(ready):
    choice = of_record.choose("2027-01-20", TEN, pd.Timestamp("2027-01-21", tz=EASTERN), ({}, None))
    assert choice["model"] is None and choice["why"] == "there is no combined forecast"
    with pytest.raises(ValueError, match="one of"):
        of_record.choose(TEXT, "12:00")


def test_the_two_days_when_the_clocks_change():
    assert [len(of_record.hours_of(pd.Timestamp(d), made)) for d in ("2027-03-14", "2027-11-07") for made in (TEN, SIX)] == [23, 18, 25, 18]


# --- the program ------------------------------------------------------------------------


def test_the_program_says_how_it_went(ready, monkeypatch, tmp_path_factory):
    run = combined_run.run
    monkeypatch.setattr(live, "now", at("2027-01-11 10:20"))
    monkeypatch.setattr(combined_run, "run", lambda **k: run(live.now, **k))
    monkeypatch.setattr(combined_forecast, "public_ledger", lambda: None)
    asked, copy = [], tmp_path_factory.mktemp("copy")
    monkeypatch.setattr(combined_forecast.evening_upload, "ledger", lambda **k: asked.append(k["branch"]))
    monkeypatch.setattr(combined_forecast.evening_upload, "keep", lambda **k: asked.append(k["place"]))
    assert combined_forecast.main(["--upload-ledger", "--copy-to", str(copy)]) == 0 and asked == ["combined-record", combined_run.home()]
    assert (copy / "forecasts" / f"{TEXT}.10.csv").exists() and f"saved {TEXT} of 10:00" in (combined_run.home() / "run.log").read_text()
    assert combined_forecast.main([]) == 0 and "nothing is due" in (combined_run.home() / "run.log").read_text() and combined_forecast.main(["--again"]) == 0

    class Closed:
        def write(self, text):
            raise OSError("no space left")

    with monkeypatch.context() as m:
        m.setattr(sys, "stdout", Closed())
        assert combined_forecast.main(["--upload-ledger"]) == 0 and asked[-2] == "combined-record"  # a screen that fails stops no upload
    monkeypatch.setattr(combined_forecast.evening_upload, "ledger", lambda **k: 1 / 0)
    assert combined_forecast.main(["--upload-ledger"]) == 2
    (combined_run.mix_home() / "ledger.jsonl").unlink()
    combined_run.file_of(TEXT, TEN).unlink()
    assert combined_forecast.main([]) == 1 and "NOT MADE" in (combined_run.home() / "run.log").read_text()


def test_the_files_of_this_repository_are_the_fixed_ones(monkeypatch):
    fixed = json.loads((REPOSITORY / "forecasts" / "combined_files.json").read_text(encoding="utf-8"))
    assert fixed["combined"] == combined_run.model_checksums()
    mix = combined_forecast.fix_files.__globals__["HERE"] / "mix_forecast.py"
    assert all(sha in mix.read_text(encoding="utf-8") for sha in fixed["mix"].values()) and len(fixed["mix"]) == 4


def test_the_public_ledger_is_read_from_its_branch(place, monkeypatch):  # noqa: F811
    here, there = place
    monkeypatch.setattr(bronze, "ROOT", here)
    assert combined_forecast.public_ledger() == b""  # the branch is not there yet
    path = combined_run.ledger_path()
    path.parent.mkdir(parents=True)
    combined_forecast.evening_upload.ledger(here, branch=combined_forecast.BRANCH, path=path, note=combined_forecast.NOTE)
    assert combined_forecast.public_ledger() == b""  # only its first page
    path.write_bytes(b"one\ntwo\n")
    assert "2 combined ledger lines" in combined_forecast.evening_upload.ledger(here, branch=combined_forecast.BRANCH, path=path, note=combined_forecast.NOTE)
    assert combined_forecast.public_ledger() == b"one\ntwo\n"
    monkeypatch.setattr(bronze, "ROOT", here / "nowhere")
    assert combined_forecast.public_ledger() is None
