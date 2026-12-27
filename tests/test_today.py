"""The same-day forecast: its formula, what it may know at 06:00, and that keeping it never touches the other two forecasts."""
import numpy as np
import pandas as pd
import pytest
import requests

from gridcast import evening_run, evening_upload, live, today, today_run
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN
from test_evening import DAY, NEWER, TODAY, Reply, evening_of, inputs_from, text_of  # noqa: F401
from test_evening_upload import BRANCH as EVENING_BRANCH
from test_evening_upload import evening as repositories  # noqa: F401
from test_live import at
from test_upload import git, place  # noqa: F401

MORNING, COLDER = text_of("2027-01-12 00:00", 32), text_of("2027-01-12 00:00", 23)  # as the bulletin of 18 UTC, and five degrees C colder
W = today.WEIGHTS


def csv_for(day: pd.Timestamp, value) -> bytes:
    """NYISO's file for a day: the hours it holds so far, with the load ``value(hour)`` gives, or none where it gives None."""
    lines = ['"Time Stamp","Time Zone","Name","PTID","Integrated Load"']
    for h in range(24):
        if (v := value(h)) is not None:
            lines += [f'"{day:%m/%d/%Y} {h:02d}:00:00","EST","N.Y.C.",61761,{v}', f'"{day:%m/%d/%Y} {h:02d}:00:00","EST","WEST",61752,1500']
    return ("\n".join(lines) + "\n").encode()


@pytest.fixture
def morning_of(evening_of, monkeypatch):  # noqa: F811
    """06:00 on 12 January 2027: both evening forecasts are saved, and the night's load and a newer bulletin are out."""
    folder, _ = evening_of
    saved = evening_run.saved_forecast(TODAY)[0]
    table = pd.DataFrame({"local_hour": saved["local_hour"]} | {f"evening_q{round(q * 100):02d}": saved[f"model_q{round(q * 100):02d}"] for q in LEVELS}, index=saved.index)
    evening_run.save(table.rename_axis("valid_time_utc"), {"missing": []}, TODAY, pd.Timestamp("2027-01-10 21:10", tz=EASTERN))
    evening_run.run(at("2027-01-11 21:10"))
    middle = pd.read_csv(evening_run.file_of("2027-01-12"))["evening_q50"].to_numpy()  # by hour: the evening forecast differs from hour to hour
    files = {DAY: csv_for(DAY, lambda h: middle[h] + 75 if h <= 4 else 9999 if h == 5 else None),  # one quarter above all night; 05:00 is not known yet by the rule
             TODAY: csv_for(TODAY, lambda h: 5000 + h + (150 if h >= 20 else 0))}  # two quarters above late yesterday
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(files[day]))
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: (MORNING, "https://example.org/b", None) if f"{run:%Y%m%d%H}" == "2027011200" else None)
    return folder, middle


def expected(hour: np.ndarray, weather: float = 0.0) -> np.ndarray:
    """One quarter above all night, two quarters above late yesterday, on a cold day: the move in MW."""
    return 75 * np.clip(W["today"] + W["today, next hours"] * np.clip(1 - (hour - 6) / 8, 0, None) + 2 * W["late yesterday"] + weather, -2, 2)


def everything_else(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and "data/today" not in p.relative_to(folder).as_posix()}


def moved(middle):
    made = pd.read_csv(today_run.file_of("2027-01-12"), index_col=0)
    return made["local_hour"].to_numpy(), made["today_q50"].to_numpy() - middle[made["local_hour"].to_numpy()]


# --- the formula --------------------------------------------------------------


def test_a_miss_counts_only_in_its_hours():
    q, hour = np.tile(5000.0 + 50.0 * np.arange(-3, 4), (24, 1)), np.arange(24)
    load = np.where(hour <= 4, 5075.0, 9999.0)
    assert today.so_far(load, q, hour) == pytest.approx(1.0)
    assert today.late_yesterday(np.where(hour >= 20, 5150.0, 9999.0), q, hour) == pytest.approx(2.0)
    assert np.isnan(today.so_far(np.full(24, np.nan), q, hour))
    load[2] = 9999.0  # one wild hour counts as three quarters at most
    assert today.so_far(load, q, hour) == pytest.approx((4 + 3) / 5)


def test_it_covers_the_hours_from_six_and_moves_them_by_its_weights():
    x = inputs_from(NEWER).drop(columns="load")
    q = np.tile(5000.0 + 50.0 * np.arange(-3, 4), (24, 1))
    with pytest.raises(ValueError, match="from 06:00"):
        today.forecast(x, q, None, 1.0, 2.0)
    late = x["local_hour"].to_numpy() >= 6
    made = today.forecast(x[late], q[late], None, 1.0, 2.0)
    np.testing.assert_allclose(made[:, 3] - 5000, expected(x.loc[late, "local_hour"].to_numpy()))
    np.testing.assert_allclose(today.forecast(x[late], q[late], None, float("nan"), float("nan")), q[late])  # no news, no change
    fade = np.clip(1 - (x.loc[late, "local_hour"].to_numpy() - 6) / 8, 0, None)
    wild = 75 * np.clip((W["today"] + W["late yesterday"]) * 3 + W["today, next hours"] * np.minimum(30 * fade, 3), -2, 2)  # each term counts as three at most
    np.testing.assert_allclose(today.forecast(x[late], q[late], None, 30.0, 30.0)[:, 3] - 5000, wild)
    assert W["today"] > 0 and W["today, next hours"] > 0  # a miss carries over, most to the next hours


# --- keeping it ---------------------------------------------------------------


def test_it_is_saved_once_from_six_and_never_changed(morning_of, monkeypatch):
    folder, middle = morning_of
    with pytest.raises(RuntimeError, match="not before 06:00"):
        today_run.run(at("2027-01-12 05:59"))
    entry = today_run.run(at("2027-01-12 06:10"))
    assert entry["day"] == "2027-01-12" and entry["missing"] == [] and entry["load_hours"] == 5 and entry["newer_bulletin_run"] == "2027-01-12 00:00 UTC"
    assert entry["used"] == ["today's load", "late yesterday", "a newer bulletin"] and len({entry[k] for k in ("evening_forecast_sha256", "yesterday_evening_forecast_sha256", "morning_inputs_sha256")}) == 3
    hour, move = moved(middle)
    assert list(hour) == list(range(6, 24))
    np.testing.assert_allclose(move, expected(hour), atol=0.006)
    before = today_run.file_of("2027-01-12").read_bytes()
    assert live.sha(before) == entry["forecast_sha256"] and entry["model_code_sha256"] == today_run.model_checksums()
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(csv_for(day, lambda h: 9000)))
    assert today_run.run(at("2027-01-12 06:40")) is None and today_run.file_of("2027-01-12").read_bytes() == before and len(today_run.ledger()) == 1


def test_keeping_it_touches_nothing_of_the_other_two_forecasts(morning_of):
    folder, _ = morning_of
    before = everything_else(folder)
    today_run.run(at("2027-01-12 06:10"))
    assert everything_else(folder) == before and today_run.file_of("2027-01-12").exists()


def test_it_is_not_made_when_too_much_of_the_day_is_over(morning_of):
    with pytest.raises(RuntimeError, match="not from 10:00"):
        today_run.run(at("2027-01-12 10:05"))
    assert not today_run.ledger_path().exists()


def test_a_colder_bulletin_this_morning_raises_a_cold_day(morning_of, monkeypatch):
    _, middle = morning_of
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: (COLDER, "https://example.org/b", None) if f"{run:%Y%m%d%H}" == "2027011200" else None)
    today_run.run(at("2027-01-12 06:10"))
    hour, move = moved(middle)
    np.testing.assert_allclose(move, expected(hour, -3 * W["cold dry"]), atol=0.006)


EARLY = text_of("2027-01-12 09:00", 29)  # the bulletin of 04:00, 1.67 degrees C colder than the evening forecast's


def test_the_bulletin_of_four_is_used_if_noaa_uploaded_it_by_six(morning_of, monkeypatch):
    folder, middle = morning_of
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: (EARLY, "https://example.org/e", "Tue, 12 Jan 2027 11:00:00 GMT") if f"{run:%Y%m%d%H}" == "2027011209" else None)
    entry = today_run.run(at("2027-01-12 06:10"))
    assert entry["newer_bulletin_run"] == "2027-01-12 09:00 UTC" and entry["newer_bulletin_sha256"] == live.sha(EARLY) and entry["older_bulletin_sha256"] == live.sha(NEWER) and entry["missing"] == []
    hour, move = moved(middle)
    np.testing.assert_allclose(move, expected(hour, (29 - 32) * 5 / 9 / 0.75 * W["cold dry"]), atol=0.006)
    kept = evening_run._kept("bulletin/2027011209", today_run.home())
    assert len(kept) == 1 and kept[0]["last_modified"] == "Tue, 12 Jan 2027 11:00:00 GMT" and evening_run._kept("bulletin/2027011209") == []  # kept here, not with the evening forecast


def test_uploaded_after_six_it_does_not_count_and_the_six_hourly_bulletin_is_used(morning_of, monkeypatch):
    folder, middle = morning_of
    replies = {"2027011209": (EARLY, "https://example.org/e", "Tue, 12 Jan 2027 11:00:01 GMT"), "2027011200": (COLDER, "https://example.org/b", None)}
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: replies.get(f"{run:%Y%m%d%H}"))
    entry = today_run.run(at("2027-01-12 06:10"))
    assert entry["newer_bulletin_run"] == "2027-01-12 00:00 UTC" and entry["missing"] == []
    hour, move = moved(middle)
    np.testing.assert_allclose(move, expected(hour, -3 * W["cold dry"]), atol=0.006)


def test_if_noaa_cannot_be_asked_for_the_bulletin_of_four_the_six_hourly_one_is_used_at_the_last_try(morning_of, monkeypatch):
    folder, middle = morning_of

    def time_of(run):
        raise requests.ConnectionError("no answer for this one")

    monkeypatch.setattr(evening_run, "upload_time", time_of)
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: (COLDER, "https://example.org/b", None) if f"{run:%Y%m%d%H}" == "2027011200" else None)
    for time in ("06:10", "06:40"):
        with pytest.raises(RuntimeError, match="the next run tries again: a newer bulletin: ConnectionError"):
            today_run.run(at(f"2027-01-12 {time}"))
    entry = today_run.run(at("2027-01-12 07:10"))
    assert entry["newer_bulletin_run"] == "2027-01-12 00:00 UTC" and entry["missing"] == ["the bulletin of 04:00: ConnectionError"]  # what took its place is named too
    hour, move = moved(middle)
    np.testing.assert_allclose(move, expected(hour, -3 * W["cold dry"]), atol=0.006)


def test_yesterdays_evening_forecast_held_by_another_program_does_not_cost_the_forecast_at_the_last_try(morning_of, monkeypatch):
    whole = today_run.evening_forecast

    def read(day):
        if day == DAY:
            return whole(day)  # today's evening forecast is what the same-day forecast is made of
        raise PermissionError("another program holds the file")

    monkeypatch.setattr(today_run, "evening_forecast", read)
    with pytest.raises(PermissionError):
        today_run.run(at("2027-01-12 06:10"))
    entry = today_run.run(at("2027-01-12 07:10"))
    assert entry["missing"] == ["yesterday's evening forecast"] and "yesterday_load_sha256" not in entry and entry["used"] == ["today's load", "a newer bulletin"]


def test_a_file_that_cannot_be_written_does_not_cost_the_forecast_at_the_last_try(morning_of, monkeypatch):
    folder, middle = morning_of
    keep = evening_run._keep

    def held(key, *rest):
        if key.startswith("bulletin/"):
            raise PermissionError("another program holds the file")
        return keep(key, *rest)

    monkeypatch.setattr(evening_run, "_keep", held)
    with pytest.raises(PermissionError):
        today_run.run(at("2027-01-12 06:10"))
    entry = today_run.run(at("2027-01-12 07:10"))
    assert entry["missing"] == ["a newer bulletin: PermissionError"] and entry["used"] == ["today's load", "late yesterday"] and "newer_bulletin_sha256" not in entry  # the six-hourly copy could not be written either
    hour, move = moved(middle)
    np.testing.assert_allclose(move, expected(hour), atol=0.006)


def test_the_older_bulletin_is_the_one_the_evening_forecast_used(morning_of, monkeypatch):
    line = next(e for e in evening_run.ledger() if e["day"] == "2027-01-12")
    six = pd.Timestamp("2027-01-11 18:00", tz="UTC")
    assert line["newer_bulletin_run"] == "2027-01-11 18:00 UTC" and today_run.older_bulletin(DAY, line) == (NEWER, six)
    without = {k: v for k, v in line.items() if not k.startswith("newer_bulletin")}  # an evening forecast that had no newer bulletin
    assert today_run.older_bulletin(DAY, without) == (NEWER, six)  # then the six-hourly one that was six hours old at 21:00
    next((evening_run.home() / "bulletin" / "2027011118").glob("*.txt")).unlink()
    assert today_run.older_bulletin(DAY, line) is None and today_run.older_bulletin(DAY, without) is None  # its copy is gone, and NOAA has none here


def test_without_a_bulletin_newer_than_the_evening_forecasts_there_is_no_weather_news_and_no_waiting(morning_of, monkeypatch):
    folder, middle = morning_of
    midnight = pd.Timestamp("2027-01-12 00:00", tz="UTC")
    monkeypatch.setattr(today_run, "older_bulletin", lambda day, entry: (MORNING, midnight))  # the evening forecast had the bulletin of 19:00, which is 00 UTC
    entry = today_run.run(at("2027-01-12 06:10"))  # the bulletin of 04:00 is not there, and the six-hourly one is that same bulletin
    assert entry["missing"] == ["a bulletin newer than the evening forecast's"] and "newer_bulletin_run" not in entry and entry["used"] == ["today's load", "late yesterday"]
    hour, move = moved(middle)
    np.testing.assert_allclose(move, expected(hour), atol=0.006)


@pytest.mark.parametrize("trouble, missing", [
    ("NOAA is down", ["a newer bulletin: ConnectionError"]), ("no bulletin yet", ["a newer bulletin"]),
    ("NYISO is down", ["today's load: ConnectionError", "yesterday's load: ConnectionError"]), ("the night is not out", ["today's load: 3 of 5 hours"]),
    ("the night is not out at all", ["today's load: 0 of 5 hours"]),
])
def test_what_may_still_come_is_waited_for_until_seven(morning_of, monkeypatch, trouble, missing):
    folder, middle = morning_of

    def down(*_):
        raise requests.ConnectionError("down")

    if trouble == "NOAA is down":
        monkeypatch.setattr(evening_run, "from_noaa", down)
    elif trouble == "no bulletin yet":
        monkeypatch.setattr(evening_run, "from_noaa", lambda run: None)
    elif trouble == "NYISO is down":
        monkeypatch.setattr(evening_run, "load_file", down)
    else:
        last = 2 if trouble == "the night is not out" else -1
        files = {DAY: csv_for(DAY, lambda h: middle[h] + 75 if h <= last else 9999 if h == 5 else None), TODAY: csv_for(TODAY, lambda h: 5000 + h + (150 if h >= 20 else 0))}
        monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(files[day]))
    with pytest.raises(RuntimeError, match="the next run tries again"):
        today_run.run(at("2027-01-12 06:40"))
    assert not today_run.ledger_path().exists()
    assert today_run.run(at("2027-01-12 07:10"))["missing"] == missing


def test_with_nothing_new_at_all_no_forecast_is_made_and_a_later_run_can_still_make_one(morning_of, monkeypatch):
    def down(*_):
        raise requests.ConnectionError("down")

    with monkeypatch.context() as m:
        m.setattr(evening_run, "load_file", down)
        m.setattr(evening_run, "from_noaa", down)
        for time in ("07:10", "08:30"):  # a copy of the evening forecast is not saved, at any hour
            with pytest.raises(RuntimeError, match="the next run tries again"):
                today_run.run(at(f"2027-01-12 {time}"))
    assert not today_run.ledger_path().exists()
    assert today_run.run(at("2027-01-12 08:31"))["missing"] == []


def test_a_run_that_ends_after_ten_saves_nothing(morning_of):
    clock = iter([pd.Timestamp("2027-01-12 09:59:50", tz=EASTERN), pd.Timestamp("2027-01-12 10:00:20", tz=EASTERN)])
    with pytest.raises(RuntimeError, match="not from 10:00"):
        today_run.run(lambda: next(clock))
    assert not today_run.ledger_path().exists()


def test_a_short_file_of_yesterday_is_named(morning_of, monkeypatch):
    _, middle = morning_of
    files = {DAY: csv_for(DAY, lambda h: middle[h] + 75 if h <= 4 else None), TODAY: csv_for(TODAY, lambda h: 5000 + h + (150 if h >= 20 else 0) if h <= 20 else None)}
    monkeypatch.setattr(evening_run, "load_file", lambda day: Reply(files[day]))
    with pytest.raises(RuntimeError, match="the next run tries again: yesterday's load: 1 of 4 late hours"):
        today_run.run(at("2027-01-12 06:10"))


@pytest.mark.parametrize("day, hours", [("2027-03-14", 4), ("2027-11-07", 6), ("2027-01-12", 5)])
def test_the_night_has_as_many_hours_as_the_clock_gives_it(day, hours):
    local = evening_run.evening.local_day_hours(pd.Timestamp(day)).tz_convert(EASTERN).hour
    assert int((local <= today.LAST_KNOWN).sum()) == hours


@pytest.mark.parametrize("trouble", ["no evening forecast", "another evening forecast", "no inputs"])
def test_without_last_evenings_forecast_there_is_none(morning_of, trouble):
    if trouble == "no evening forecast":
        evening_run.file_of("2027-01-12").unlink()
    elif trouble == "another evening forecast":
        evening_run.file_of("2027-01-12").write_bytes(evening_run.file_of("2027-01-12").read_bytes() + b"\n")
    else:
        (live.LIVE / "inputs" / "2027-01-12.main.parquet").unlink()
    with pytest.raises(evening_run.NothingToBuildOn):
        today_run.run(at("2027-01-12 06:10"))
    assert not today_run.ledger_path().exists()


def test_without_yesterdays_evening_forecast_the_late_hours_are_no_news(morning_of):
    _, middle = morning_of
    evening_run.file_of("2027-01-11").unlink()
    entry = today_run.run(at("2027-01-12 06:10"))
    assert entry["missing"] == ["yesterday's evening forecast"]
    hour, move = moved(middle)
    np.testing.assert_allclose(move, expected(hour) - 75 * 2 * W["late yesterday"], atol=0.006)


def test_its_ledger_goes_to_a_branch_of_its_own(repositories, tmp_path):  # noqa: F811
    here, there = repositories
    path = tmp_path / "ledger.jsonl"
    path.write_bytes(b"one\n")
    assert evening_upload.ledger(here, branch="today-record", path=path, note=b"the same-day record\n") == "1 today ledger line uploaded"
    assert git(there, "ls-tree", "-r", "--name-only", "today-record").split() == ["README.md", "ledger.jsonl"]
    assert git(there, "branch", "--list", EVENING_BRANCH) == "" and git(here, "status", "--porcelain") == ""
    assert evening_upload.ledger(here, branch="today-record", path=path, note=b"x") is None
