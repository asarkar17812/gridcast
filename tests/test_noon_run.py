"""The noon forecast: its formula, which readings it believes, what it may know at 12:00, and that keeping it touches no other forecast."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import requests

from gridcast import combined_run, evening_run, evening_upload, live, noon, noon_run, today_run
from gridcast.ingestion import bronze
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN
from test_evening import DAY, Reply
from test_evening_upload import evening as repositories  # noqa: F401
from test_live import at
from test_today import csv_for
from test_upload import git, place  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import made_again  # noqa: E402
import noon as study  # noqa: E402

TEXT = f"{DAY:%Y-%m-%d}"  # 12 January 2027
STEPS = np.arange(-3, 4)
FROZEN = noon.NUMBERS["frozen"]


def expected(hour, z, quarter=60.0, middle=None, numbers=FROZEN):
    """The seven levels by hand: a range of four quarters, moved and narrowed."""
    out = []
    for h in hour:
        a = numbers["shares"][str(h)]
        u = min(max(a[0] + sum(s * v for s, v in zip(a[1:], z)), -3), 3)
        m = 5000.0 + 10 * h if middle is None else middle[h]
        out.append([m + u * quarter + numbers["widths"][str(h)] * quarter * 4 / 6 * i for i in STEPS])  # seven levels evenly apart: 240 MW is the range, 60 a quarter
    return np.array(out)


def write(program, table, line, made=()):
    path = program.file_of(TEXT, *made)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(table.round(2).to_csv(lineterminator="\n").encode())
    entry = {"day": TEXT, "forecast_sha256": live.sha(path.read_bytes())} | line
    bronze.append_jsonl(program.ledger_path(), entry)
    return entry


def levels(prefix, hours, step, above=0.0):
    local = hours.tz_convert(EASTERN).hour
    middle = 5000.0 + 10 * local + above
    return pd.DataFrame({"local_hour": local} | {f"{prefix}_q{round(q * 100):02d}": middle + step * i for q, i in zip(LEVELS, STEPS)}, index=hours).rename_axis("valid_time_utc")


def save_both(day=DAY):
    """Last evening's forecast, which is 100 MW lower and has a range half as wide, and this morning's."""
    hours = evening_run.evening.local_day_hours(day)
    before = write(evening_run, levels("evening", hours, 20.0, -100.0), {"made_at": "2027-01-11T21:10:00-05:00"})
    write(today_run, levels("today", hours[hours.tz_convert(EASTERN).hour >= 6], 40.0), {"made_at": "2027-01-12T06:10:00-05:00", "evening_forecast_sha256": before["forecast_sha256"]})


def save_combined():
    """The combined forecasts of the same day: 30 MW higher than the frozen model's of 06:00, with a range a quarter wider, and as much
    below it the evening before."""
    hours = evening_run.evening.local_day_hours(DAY)
    before = write(combined_run, levels("combined", hours, 50.0, -30.0), {"made": "21:00", "made_at": "2027-01-11T21:12:00-05:00"}, ["21:00"])
    write(combined_run, levels("combined", hours[hours.tz_convert(EASTERN).hour >= 6], 50.0, 30.0), {"made": "06:00", "made_at": "2027-01-12T06:12:00-05:00", "evening_forecast_sha256": before["forecast_sha256"]}, ["06:00"])


def reading(h):
    """Half a quarter above last evening's forecast all night, then one above this morning's, and 1.2 and 1.5 at 09:00 and 10:00."""
    return 4900 + 10 * h + 15 if h <= 5 else 5000 + 10 * h + 60 * {9: 1.2, 10: 1.5}.get(h, 1.0)


Z = [0.5, 1.0, 1.2, 1.5]


@pytest.fixture
def noon_of(tmp_path, monkeypatch):
    """12:00 on 12 January 2027, with the load up to 10:00 out, and an hour more that is not known yet by the rule."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    save_both()
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(csv_for(day, lambda h: reading(h) if h <= 10 else 9999 if h == 11 else None)))
    return tmp_path


def saved_levels():
    made = pd.read_csv(noon_run.file_of(TEXT), index_col=0, parse_dates=True)
    return made["local_hour"].to_numpy(), made[[f"noon_q{round(q * 100):02d}" for q in LEVELS]].to_numpy()


def with_load(monkeypatch, value):
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(csv_for(day, lambda h: value(h) if h <= 10 else None)))


# --- the numbers and the formula ------------------------------------------------


def test_the_numbers_are_whole():
    assert set(noon.NUMBERS) == {"combined", "frozen", "rule"}
    for numbers in noon.NUMBERS.values():
        assert 1 < numbers["largest jumps"][0] < numbers["largest jumps"][1] < 3
        assert list(numbers["shares"]) == list(numbers["widths"]) == [str(h) for h in range(13, 24)]
        assert all(len(a) == 5 and a[4] > 0.4 for a in numbers["shares"].values()) and all(0.3 < c <= 1.2 for c in numbers["widths"].values())


def test_the_formula_by_hand():
    q = 5000.0 + 10 * np.arange(13, 24)[:, None] + 40.0 * STEPS
    np.testing.assert_allclose(noon.forecast(q, np.arange(13, 24), Z, FROZEN), expected(range(13, 24), Z))
    np.testing.assert_allclose(noon.forecast(q, np.arange(13, 24), [0, 0, -9, 9], FROZEN)[:, 3], q[:, 3] + 180)  # no move beyond three quarters
    with pytest.raises(ValueError, match="from 13:00"):
        noon.forecast(q, np.arange(12, 23), Z, FROZEN)


def test_a_miss_is_held_within_three_and_a_reading_that_cannot_be_is_none():
    q, hour = np.tile(5000.0 + 40.0 * STEPS, (24, 1)), np.arange(24)
    load = 5060.0 + hour
    miss = noon.misses(load, q, hour)
    assert len(miss) == 11 and miss[4] == pytest.approx(64 / 60)
    load[[2, 3, 7, 8]] = [5600.0, np.nan, 0.0, 9000.0]
    load[10] = load[9]
    miss = noon.misses(load, q, hour)
    assert miss[2] == 3.0 and np.isnan(miss[[3, 7, 8, 10]]).all() and np.isfinite(miss[[0, 1, 2, 4, 5, 6, 9]]).all()  # zero, almost twice the forecast, and a repeated value


def test_nothing_after_ten_is_read():
    q, hour = np.tile(5000.0 + 40.0 * STEPS, (24, 1)), np.arange(24)
    load = 5060.0 + hour
    np.testing.assert_array_equal(noon.misses(np.where(hour > 10, 7000.0, load), q, hour), noon.misses(np.where(hour > 10, np.nan, load), q, hour))


@pytest.mark.parametrize("nine, ten, want, wrong", [
    (1.0, 1.2, (1.0, 1.2), None), (np.nan, 1.2, (1.0, 1.2), None), (1.1, np.nan, (1.1, 1.1), None), (np.nan, np.nan, (1.0, 1.0), None),
    (1.0, 3.0, (1.0, 1.0), 10), (1.0, -3.0, (1.0, 1.0), 10), (-3.0, 1.0, (1.0, 1.0), 9), (3.0, 1.1, (1.0, 1.1), 9), (np.nan, -3.0, (1.0, 1.0), 10),
])
def test_a_reading_that_jumps_is_not_believed(nine, ten, want, wrong):
    out, hour = noon.believed(np.array([1.0] * 9 + [nine, ten]), FROZEN["largest jumps"])
    assert (out[9], out[10]) == want and hour == wrong and (out[:9] == 1.0).all()


def test_hours_without_a_reading_take_the_miss_before():
    out, _ = noon.believed(np.array([np.nan, 0.2, np.nan, 0.4, 0.4, 0.4, 0.5, 0.5, np.nan, 0.6, 0.7]), FROZEN["largest jumps"])
    np.testing.assert_allclose(out, [0, 0.2, 0.2, 0.4, 0.4, 0.4, 0.5, 0.5, 0.5, 0.6, 0.7])
    np.testing.assert_allclose(noon.known(out), [1.6 / 6, 0.5, 0.6, 0.7])


@pytest.mark.parametrize("day, hours", [("2027-01-12", 24), ("2027-03-14", 23), ("2027-11-07", 25)])
def test_it_is_the_forecast_of_the_study(day, hours):
    """The same numbers give the same forecast by scripts/noon.py, also on the days the clocks change."""
    index = evening_run.evening.local_day_hours(pd.Timestamp(day))
    rng, local = np.random.default_rng(3), index.tz_convert(EASTERN).hour
    x = pd.DataFrame({"local_day": pd.Timestamp(day), "local_hour": local, "load": 5000.0 + rng.normal(0, 60, len(index)).cumsum()}, index=index)
    f = pd.DataFrame(5000.0 + 40.0 * STEPS + rng.normal(0, 30, (len(index), 1)), index=index, columns=LEVELS)
    assert len(index) == hours
    for live_numbers in noon.NUMBERS.values():
        numbers = {"shares": {h: np.array(live_numbers["shares"].get(str(h), [0.0] * 5)) for h in range(12, 24)}, "widths": {int(h): c for h, c in live_numbers["widths"].items()}}
        z, _ = noon.believed(noon.misses(x["load"].to_numpy(), f.to_numpy(), local), live_numbers["largest jumps"])
        late = local >= 13
        np.testing.assert_allclose(noon.forecast(f.to_numpy()[late], local[late], noon.known(z), live_numbers), study.at_noon(x, f, numbers, tuple(live_numbers["largest jumps"]))[late], atol=1e-9)


# --- keeping it -----------------------------------------------------------------


def test_it_is_saved_once_from_noon_and_never_changed(noon_of, monkeypatch):
    with pytest.raises(RuntimeError, match="not before 12:00"):
        noon_run.run(at("2027-01-12 11:59"))
    entry = noon_run.run(at("2027-01-12 12:10"))
    assert entry["starts_from"] == "frozen"  # there is no combined forecast on this day
    assert entry["day"] == TEXT and entry["missing"] == [] and entry["load_hours"] == 11 and entry["made_at"] == "2027-01-12T12:10:00-05:00"
    assert entry["morning_forecast_sha256"] == live.sha(today_run.file_of(TEXT).read_bytes()) and entry["evening_forecast_sha256"] == live.sha(evening_run.file_of(TEXT).read_bytes())
    hour, made = saved_levels()
    assert list(hour) == list(range(13, 24))
    np.testing.assert_allclose(made, expected(hour, Z), atol=0.006)
    before = noon_run.file_of(TEXT).read_bytes()
    assert live.sha(before) == entry["forecast_sha256"] and entry["model_code_sha256"] == noon_run.model_checksums() and set(noon_run.model_checksums()) == {"noon.py", "noon.json"}
    with_load(monkeypatch, lambda h: 6000 + h)
    assert noon_run.run(at("2027-01-12 12:25")) is None and noon_run.file_of(TEXT).read_bytes() == before and len(noon_run.ledger()) == 1


def test_keeping_it_touches_nothing_of_the_other_forecasts(noon_of):
    everything = lambda: {p.relative_to(noon_of).as_posix(): p.read_bytes() for p in noon_of.rglob("*") if p.is_file() and "data/noon" not in p.relative_to(noon_of).as_posix()}  # noqa: E731
    before = everything()
    noon_run.run(at("2027-01-12 12:10"))
    assert everything() == before and noon_run.file_of(TEXT).exists()


def test_it_is_not_made_when_too_much_of_the_day_is_over(noon_of):
    with pytest.raises(RuntimeError, match="not from 16:00"):
        noon_run.run(at("2027-01-12 16:00"))
    assert not noon_run.ledger_path().exists()


@pytest.mark.parametrize("value, z, missing", [
    (lambda h: None if h == 10 else reading(h), [0.5, 1.0, 1.2, 1.2], ["the load of 10:00"]),
    (lambda h: None if h >= 9 else reading(h), [0.5, 1.0, 1.0, 1.0], ["the load of 09:00", "the load of 10:00"]),
    (lambda h: 0 if h >= 9 else reading(h), [0.5, 1.0, 1.0, 1.0], ["the load of 09:00", "the load of 10:00"]),
    (lambda h: reading(min(h, 9)), [0.5, 1.0, 1.2, 1.2], ["the load of 10:00"]),
    (lambda h: reading(h) * (1.05 if h == 10 else 1), [0.5, 1.0, 1.2, 1.2], ["the load of 10:00, not believed"]),
    (lambda h: reading(h) * (0.95 if h == 9 else 1), [0.5, 1.0, 1.0, 1.5], ["the load of 09:00, not believed"]),
])
def test_what_is_missing_or_not_believed_is_waited_for_until_twenty_to_one(noon_of, monkeypatch, value, z, missing):
    with_load(monkeypatch, value)
    for time in ("12:10", "12:25"):
        with pytest.raises(RuntimeError, match="the next run tries again"):
            noon_run.run(at(f"2027-01-12 {time}"))
    assert not noon_run.ledger_path().exists()
    assert noon_run.run(at("2027-01-12 12:40"))["missing"] == missing
    np.testing.assert_allclose(saved_levels()[1], expected(range(13, 24), z), atol=0.006)


def stuck_until_ten(h):
    """A meter that has stood still since the evening before and is right again at 10:00."""
    return reading(10) if h == 10 else 5900


@pytest.mark.parametrize("trouble", [None, lambda h: reading(h) if h <= 5 else None, lambda h: reading(h) if h <= 7 else None, stuck_until_ten,
                                     lambda h: None if h in (6, 7) else reading(h) * (1.05 if h == 10 else 1)],
                         ids=["NYISO is down", "only the night is out", "two hours are out", "the meter was stuck", "two are missing and one is not believed"])
def test_with_fewer_than_three_good_hours_since_six_no_forecast_is_made_and_a_later_run_can_still_make_one(noon_of, monkeypatch, trouble):
    def down(*_):
        raise requests.ConnectionError("down")

    with monkeypatch.context() as m:
        m.setattr(evening_run, "load_file", lambda day: Reply(csv_for(day, lambda h: trouble(h) if h <= 10 else None)) if trouble else down())
        for time in ("12:10", "12:40", "15:10"):
            with pytest.raises(RuntimeError, match="the next run tries again"):
                noon_run.run(at(f"2027-01-12 {time}"))
    assert not noon_run.ledger_path().exists()
    assert noon_run.run(at("2027-01-12 15:11"))["missing"] == []


def test_without_this_mornings_forecast_there_is_none(noon_of):
    path = today_run.file_of(TEXT)
    path.write_bytes(path.read_bytes() + b"\n")  # not the file the ledger names
    with pytest.raises(noon_run.NothingToBuildOn, match="no saved forecast of 06:00"):
        noon_run.run(at("2027-01-12 12:40"))
    path.unlink()
    with pytest.raises(noon_run.NothingToBuildOn):
        noon_run.run(at("2027-01-12 12:40"))


def test_the_combined_forecast_comes_first_with_numbers_of_its_own(noon_of, monkeypatch):
    save_combined()
    high = {9: 1.2, 10: 1.5}
    with_load(monkeypatch, lambda h: 4970 + 10 * h + 75 * 0.5 if h <= 5 else 5030 + 10 * h + 75 * high.get(h, 1.0))  # a quarter of its range is 75 MW
    entry = noon_run.run(at("2027-01-12 12:10"))
    six, last = (combined_run.file_of(TEXT, made) for made in ("06:00", "21:00"))
    assert entry["starts_from"] == "combined" and entry["missing"] == [] and entry["load_hours"] == 11 and "why_not_the_combined" not in entry
    assert entry["morning_forecast_sha256"] == live.sha(six.read_bytes()) and entry["evening_forecast_sha256"] == live.sha(last.read_bytes())
    want = expected(range(13, 24), Z, 75.0, {h: 5030.0 + 10 * h for h in range(24)}, noon.NUMBERS["combined"])
    np.testing.assert_allclose(saved_levels()[1], want, atol=0.006)
    np.testing.assert_allclose(made_again.noon_again(DAY, entry), want, atol=1e-9)  # and it can be made again from what its line names


@pytest.mark.parametrize("trouble, why", [("changed", "its file is not one that its ledger names"), ("no line", "its file is not one that its ledger names"), ("missing", "none was saved")])
def test_the_frozen_forecast_stands_in_if_the_combined_one_is_not_as_recorded(noon_of, trouble, why):
    save_combined()
    path = combined_run.file_of(TEXT, "06:00")
    if trouble == "changed":
        path.write_bytes(path.read_bytes() + b"\n")
    elif trouble == "no line":
        combined_run.ledger_path().unlink()
    else:
        path.unlink()
    entry = noon_run.run(at("2027-01-12 12:10"))
    assert entry["starts_from"] == "frozen" and entry["morning_forecast_sha256"] == live.sha(today_run.file_of(TEXT).read_bytes())
    assert entry["why_not_the_combined"] == why
    np.testing.assert_allclose(saved_levels()[1], expected(range(13, 24), Z), atol=0.006)


def test_a_combined_forecast_that_cannot_be_read_now_is_waited_for_until_twenty_to_one(noon_of, monkeypatch):
    save_combined()
    whole = combined_run.saved

    def held(*_):
        raise PermissionError("another program holds the file")

    with monkeypatch.context() as m:
        m.setattr(combined_run, "saved", held)
        with pytest.raises(PermissionError):
            noon_run.run(at("2027-01-12 12:10"))
        assert not noon_run.ledger_path().exists()
        table, parts = noon_run.make(DAY, last_try=True)
        assert parts["starts_from"] == "frozen" and len(table) == 11 and parts["why_not_the_combined"] == "it could not be read: PermissionError"
    assert combined_run.saved is whole and noon_run.run(at("2027-01-12 12:25"))["starts_from"] == "combined"


def test_a_fault_in_the_combined_models_own_files_does_not_cost_the_noon_forecast(noon_of, monkeypatch):
    """combined.py reads its numbers when it is imported, so a damaged file there stops every import of it."""
    save_combined()

    def damaged():
        raise ValueError("combined.json cannot be read")

    monkeypatch.setattr(noon_run, "_combined", damaged)
    with pytest.raises(ValueError, match="cannot be read"):
        noon_run.run(at("2027-01-12 12:10"))
    entry = noon_run.run(at("2027-01-12 12:40"))
    assert entry["starts_from"] == "frozen" and entry["why_not_the_combined"] == "it could not be read: ValueError" and entry["missing"] == []


def test_the_combined_model_is_imported_only_when_it_is_needed():
    code = "import sys; from gridcast import noon_run; print('gridcast.combined_run' in sys.modules)"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True, cwd=Path(noon_run.__file__).parents[1]).stdout.strip() == "False"


def test_the_evening_forecast_of_the_other_model_is_never_mixed_in(noon_of):
    save_combined()
    combined_run.file_of(TEXT, "21:00").unlink()
    entry = noon_run.run(at("2027-01-12 12:40"))
    assert entry["starts_from"] == "combined" and entry["missing"] == ["last evening's forecast"] and "evening_forecast_sha256" not in entry


def test_without_last_evenings_the_night_counts_as_no_miss(noon_of):
    evening_run.file_of(TEXT).unlink()
    with pytest.raises(RuntimeError, match="last evening's forecast"):
        noon_run.run(at("2027-01-12 12:10"))
    entry = noon_run.run(at("2027-01-12 12:40"))
    assert entry["missing"] == ["last evening's forecast"] and entry["load_hours"] == 5 and "evening_forecast_sha256" not in entry
    np.testing.assert_allclose(saved_levels()[1], expected(range(13, 24), [0.0, *Z[1:]]), atol=0.006)


@pytest.mark.parametrize("day, known", [("2027-03-14", 10), ("2027-11-07", 11)])
def test_on_the_days_the_clocks_change_nothing_is_called_missing(tmp_path, monkeypatch, day, known):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setitem(globals(), "TEXT", day)
    save_both(pd.Timestamp(day))
    hours = evening_run.evening.local_day_hours(pd.Timestamp(day))
    load = pd.Series([reading(h) + 0.5 * i for i, h in enumerate(hours.tz_convert(EASTERN).hour)], index=hours)
    monkeypatch.setattr(noon_run, "load_of", lambda d: (load, "kept"))
    table, parts = noon_run.make(pd.Timestamp(day))
    assert parts["missing"] == [] and parts["load_hours"] == known and list(table["local_hour"]) == list(range(13, 24))


def test_a_save_that_was_cut_short_is_finished(noon_of, monkeypatch):
    whole = live._name_once

    def cut_short(draft, final):
        if final == noon_run.file_of(TEXT):
            raise OSError("the lights went out")
        whole(draft, final)

    with monkeypatch.context() as m:
        m.setattr(live, "_name_once", cut_short)
        with pytest.raises(OSError, match="lights"):
            noon_run.run(at("2027-01-12 12:10"))
    assert not noon_run.file_of(TEXT).exists() and len(noon_run.ledger()) == 1
    assert noon_run.run(at("2027-01-12 12:25")) is None and live.sha(noon_run.file_of(TEXT).read_bytes()) == noon_run.ledger()[0]["forecast_sha256"]


# --- the command, its copy and its upload ------------------------------------------


def test_the_command_says_how_it_went(noon_of, monkeypatch, capsys):
    import noon_forecast

    def it_is(time):  # run() took live.now as its clock when it was defined, so both are set
        monkeypatch.setattr(live, "now", at(f"{TEXT} {time}"))
        monkeypatch.setattr(noon_run.run, "__defaults__", (live.now,))

    it_is("11:00")
    assert noon_forecast.main([]) == 1 and "not before 12:00" in capsys.readouterr().out
    it_is("16:00")
    assert noon_forecast.main([]) == 1 and "not from 16:00" in capsys.readouterr().out
    it_is("12:10")
    assert noon_forecast.main(["--try", TEXT]) == 0 and "against the forecast of 06:00" in capsys.readouterr().out and not noon_run.ledger_path().exists()
    assert noon_forecast.main(["--copy-to", str(noon_of / "another disk")]) == 0 and "saved 2027-01-12" in capsys.readouterr().out
    assert (noon_of / "another disk" / "forecasts" / f"{TEXT}.csv").read_bytes() == noon_run.file_of(TEXT).read_bytes()
    assert noon_forecast.main([]) == 0 and "already saved" in capsys.readouterr().out


def test_its_ledger_goes_to_a_branch_of_its_own(repositories, tmp_path):  # noqa: F811
    import noon_forecast

    here, there = repositories
    path = tmp_path / "ledger.jsonl"
    path.write_bytes(json.dumps({"day": TEXT}).encode() + b"\n")
    assert evening_upload.ledger(here, branch=noon_forecast.BRANCH, path=path, note=noon_forecast.NOTE) == "1 noon ledger line uploaded"
    assert git(there, "ls-tree", "-r", "--name-only", "noon-record").split() == ["README.md", "ledger.jsonl"] and git(here, "status", "--porcelain") == ""
    assert "docs/noon_2027.md" in git(there, "show", "noon-record:README.md")
    assert evening_upload.ledger(here, branch=noon_forecast.BRANCH, path=path, note=noon_forecast.NOTE) is None
