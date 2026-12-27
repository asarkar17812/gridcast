"""The evening forecast: its formula, what it may know at 21:00, and that keeping it never touches the daily forecast."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import requests

from gridcast import evening, evening_run, live, mild_day
from gridcast import rain_snow_sun as rss
from gridcast.ingestion import bronze, bulletin
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import all_cases  # noqa: E402
from test_four_ideas import world as made_up_years  # noqa: E402, F401
from test_live import at  # noqa: E402

DAY, TODAY = pd.Timestamp("2027-01-12"), pd.Timestamp("2027-01-11")
OFFSETS = 50.0 * np.arange(-3, 4)  # a quarter of the 90% range is 75 MW


def text_of(run: str, temperature: int) -> bytes:
    """A bulletin for the three stations as NOAA writes it, started at ``run`` (UTC), with one temperature in degrees F."""
    start = pd.Timestamp(run)
    ahead = range(6, 73, 3)
    cell = lambda f: "".join(f"{f(h):>3}" for h in ahead)  # noqa: E731
    six = lambda f: cell(lambda h: f(h) if (start.hour + h) % 6 == 0 else "")  # noqa: E731
    rows = {"FHR": cell(lambda h: f"{h:02d}"), "TMP": cell(lambda h: temperature), "DPT": cell(lambda h: 20), "WSP": cell(lambda h: 10), "SKY": cell(lambda h: 50),
            "P06": six(lambda h: 15), "S06": six(lambda h: 0), "SOL": cell(lambda h: 0)}
    block = lambda name: f" {name}    NBM  NBS GUIDANCE    {start.month:>2}/{start.day:02d}/{start.year}  {start.hour:02d}00 UTC\n" + "".join(f" {k} {v}\n" for k, v in rows.items())  # noqa: E731
    return "".join(block(name) for name in ("KJFK", "KLGA", "KNYC")).encode()


FIRST, NEWER = text_of("2027-01-11 00:00", 41), text_of("2027-01-11 18:00", 32)  # nine degrees F colder, which is five degrees C


def hours_of(day):
    return evening.local_day_hours(day)


def inputs_from(text: bytes) -> pd.DataFrame:
    """The inputs that the forecast of 10:00 would have had from this bulletin, on a cold day on which nothing else stirs."""
    hours, table = hours_of(DAY), bulletin.parse(text)
    x = pd.DataFrame(dict(local_day=DAY, local_hour=hours.tz_convert(EASTERN).hour, iso_day_max=6500.0, blend_tmean=5.0, blend_tmean_1=5.0, blend_tmean_2=5.0, wind=4.0, site_spread=1.0, load=np.nan), index=hours)
    for column, name in (("temperature_2m", "temp"), ("cloud_cover", "cloud")):
        by_station = table.pivot(index="valid_time", columns="station", values=column)
        x[name] = by_station.reindex(by_station.index.union(hours)).interpolate("time").reindex(hours).mean(axis=1)
    return x


def load_csv(above: float) -> bytes:
    """NYISO's file for today at 21:00 or later: load above the forecast of 10:00 from 09:00 to 19:59, nonsense before and after."""
    lines = ['"Time Stamp","Time Zone","Name","PTID","Integrated Load"']
    for h in range(22):
        value = 5000 + above if 9 <= h <= 19 else 9999
        lines += [f'"01/11/2027 {h:02d}:00:00","EST","N.Y.C.",61761,{value}', f'"01/11/2027 {h:02d}:00:00","EST","WEST",61752,1500']
    return ("\n".join(lines) + "\n").encode()


class Reply:
    def __init__(self, content):
        self.content, self.url, self.headers = content, "https://example.org/load.csv", {"Last-Modified": "Mon, 11 Jan 2027 02:05:00 GMT"}


@pytest.fixture
def evening_of(tmp_path, monkeypatch):
    """A computer on the evening of 11 January 2027: the daily forecast has saved today and tomorrow, and the news is out."""
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(bronze, "BRONZE", tmp_path / "data" / "bronze")
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    monkeypatch.setattr(live, "LIVE", tmp_path / "data" / "live")
    (live.LIVE / "inputs").mkdir(parents=True)
    live.OUT.mkdir()
    kept = bronze.BRONZE / "weather" / "nbm_text" / "2027011100"
    kept.mkdir(parents=True)
    (kept / "a.txt").write_bytes(FIRST)
    bronze.append_jsonl(bronze.manifest_path("weather"), {"key": "nbm_text/2027011100", "path": (kept / "a.txt").relative_to(tmp_path).as_posix(), "sha256": live.sha(FIRST)})
    for day in (TODAY, DAY):
        hours, text = hours_of(day), f"{day:%Y-%m-%d}"
        table = pd.DataFrame({"local_hour": hours.tz_convert(EASTERN).hour} | {f"model_q{round(q * 100):02d}": 5000.0 + o for q, o in zip(LEVELS, OFFSETS)}, index=hours).rename_axis("valid_time_utc")
        live.file_of(text, "main").write_bytes(table.to_csv(lineterminator="\n").encode())
        inputs_from(FIRST).to_parquet(live.LIVE / "inputs" / f"{text}.main.parquet")
        bronze.append_jsonl(live.OUT / "ledger.jsonl", {"day": text, "set": "main", "forecast_sha256": live.sha(live.file_of(text, "main").read_bytes()),
                                                         "inputs_sha256": live.sha((live.LIVE / "inputs" / f"{text}.main.parquet").read_bytes())})
    asked = []
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: asked.append(run) or ((NEWER, "https://example.org/b", None) if f"{run:%Y%m%d%H}" == "2027011118" else None))
    monkeypatch.setattr(evening_run, "load_file", lambda today: Reply(load_csv(75.0)))
    monkeypatch.setattr(evening_run, "upload_time", lambda run: (found := evening_run.from_noaa(run)) and found[2])  # NOAA's time for the file it would send
    monkeypatch.setattr(rss, "WEIGHTS", dict.fromkeys(rss.WEIGHTS, 0.0))  # rain, snow and sun have their own tests
    return tmp_path, asked


def everything_else(folder: Path) -> dict[str, bytes]:
    """Every file that does not belong to the evening forecast."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and "data/evening" not in p.relative_to(folder).as_posix()}


def moved(folder: Path) -> np.ndarray:
    made = pd.read_csv(evening_run.file_of(f"{DAY:%Y-%m-%d}"), index_col=0)
    return made["evening_q50"].to_numpy() - 5000.0


# --- the formula --------------------------------------------------------------


def test_each_piece_of_news_moves_the_forecast_by_its_weight():
    x, q = inputs_from(FIRST).drop(columns="load"), np.tile(5000.0 + OFFSETS, (24, 1))
    sky, w = rss.hourly(rss.read(FIRST), DAY), evening.WEIGHTS
    plain = mild_day.forecast(x, q) + (rss.shift(x, sky) * 75)[:, None]
    np.testing.assert_allclose(evening.forecast(x, q, sky, None, float("nan")), plain)  # no news, no change
    np.testing.assert_allclose(evening.forecast(x, q, sky, None, 1.0) - plain, 75 * w["today"])  # today one quarter above: a cold day
    colder = evening.change(evening.station_weather(bulletin.parse(NEWER)), evening.station_weather(bulletin.parse(FIRST)), DAY)
    np.testing.assert_allclose(colder["dry"], -5.0)
    np.testing.assert_allclose(evening.forecast(x, q, sky, colder, float("nan")) - plain, 75 * -3 * w["cold dry"])  # five degrees count as three terms' worth
    warm = x.assign(blend_tmean=25.0)
    base = mild_day.forecast(warm, q) + (rss.shift(warm, sky) * 75)[:, None]
    wet = float(colder["wet"].iloc[0])
    np.testing.assert_allclose(evening.forecast(warm, q, sky, colder, 0.5) - base, 75 * np.clip(-3 * w["warm dry"] + max(wet / 0.75, -3) * w["warm wet"] + 0.5 * (w["today"] + w["today, warm"]), -1, 1))
    assert w["warm dry"] > 0 > w["cold dry"] and w["today"] > 0  # heat adds load in summer and takes it away in winter; a miss carries over


def test_todays_load_counts_from_nine_to_seven():
    q, hour = np.tile(5000.0 + OFFSETS, (24, 1)), np.arange(24)
    load = np.where((hour >= 9) & (hour <= 19), 5075.0, 9999.0)
    assert evening.so_far(load, q, hour) == pytest.approx(1.0)
    load[10:15] = np.nan  # hours NYISO has not published
    assert evening.so_far(load, q, hour) == pytest.approx(1.0)
    load[12], load[9:12] = 9999.0, np.nan  # one wild hour among the three left counts as three quarters at most
    assert evening.so_far(load, q, hour) == pytest.approx((3 + 5 * 1) / 6)
    assert np.isnan(evening.so_far(np.full(24, np.nan), q, hour))


def test_it_is_the_forecast_that_was_tried_on_past_years(made_up_years):  # noqa: F811
    """``so_far`` for one day is what the screen computes for all days at once."""
    x, base, _, _ = made_up_years
    day = pd.Timestamp("2025-01-15")
    today = x["local_day"] == day - pd.Timedelta(days=1)
    one = evening.so_far(x.loc[today, "load"].to_numpy(), base[today].to_numpy(), x.loc[today, "local_hour"].to_numpy())
    np.testing.assert_allclose(all_cases.load_terms(x, base, evening.MADE_AT).loc[x["local_day"] == day, "today"], one)


# --- keeping it ---------------------------------------------------------------


def test_it_is_saved_once_from_nine_in_the_evening_and_never_changed(evening_of, monkeypatch):
    folder, asked = evening_of
    with pytest.raises(RuntimeError, match="not before 21:00"):
        evening_run.run(at("2027-01-11 20:59"))
    assert not evening_run.home().joinpath("forecasts").exists()
    entry = evening_run.run(at("2027-01-11 21:10"))
    assert entry["day"] == "2027-01-12" and entry["missing"] == [] and entry["load_hours"] == 11 and entry["newer_bulletin_run"] == "2027-01-11 18:00 UTC"
    # one quarter above all day, and a bulletin five degrees colder on a cold day
    np.testing.assert_allclose(moved(folder), 75 * (evening.WEIGHTS["today"] - 3 * evening.WEIGHTS["cold dry"]), atol=0.006)
    before = evening_run.file_of("2027-01-12").read_bytes()
    assert live.sha(before) == entry["forecast_sha256"] and entry["model_code_sha256"] == evening_run.model_checksums() and len(entry["reading_code_sha256"]) == 5
    monkeypatch.setattr(evening_run, "load_file", lambda today: Reply(load_csv(300.0)))
    assert evening_run.run(at("2027-01-11 22:10")) is None and evening_run.file_of("2027-01-12").read_bytes() == before and len(evening_run.ledger()) == 1
    assert [f"{run:%d %H}" for run in asked] == ["12 00", "11 18"]  # the bulletin of 19:00 was asked for first, and NOAA did not have it


# --- the bulletin of 19:00 ----------------------------------------------------

FRESH = text_of("2027-01-12 00:00", 38)  # it starts at 19:00 New York time, and is 1.67 degrees C colder than the first


def with_fresh(written):
    """NOAA's copy also has the bulletin of 19:00, with this upload time."""
    return lambda run: {"2027011200": (FRESH, "https://example.org/f", written), "2027011118": (NEWER, "https://example.org/b", None)}.get(f"{run:%Y%m%d%H}")


def test_the_bulletin_of_seven_in_the_evening_is_used_if_noaa_uploaded_it_by_nine(evening_of, monkeypatch):
    folder, _ = evening_of
    monkeypatch.setattr(evening_run, "from_noaa", with_fresh("Tue, 12 Jan 2027 02:00:00 GMT"))  # 21:00 in New York, to the second
    entry = evening_run.run(at("2027-01-11 21:10"))
    assert entry["newer_bulletin_run"] == "2027-01-12 00:00 UTC" and entry["newer_bulletin_sha256"] == live.sha(FRESH) and entry["missing"] == []
    np.testing.assert_allclose(moved(folder), 75 * (evening.WEIGHTS["today"] + (38 - 41) * 5 / 9 / 0.75 * evening.WEIGHTS["cold dry"]), atol=0.006)
    kept = evening_run._kept("bulletin/2027011200")
    assert len(kept) == 1 and kept[0]["last_modified"] == "Tue, 12 Jan 2027 02:00:00 GMT" and evening_run._kept("bulletin/2027011118") == []


@pytest.mark.parametrize("written", ["Tue, 12 Jan 2027 02:00:01 GMT", None, "not a time"])
def test_uploaded_after_nine_it_does_not_count_and_the_six_hourly_bulletin_is_used(evening_of, monkeypatch, written):
    folder, _ = evening_of
    monkeypatch.setattr(evening_run, "from_noaa", with_fresh(written))
    entry = evening_run.run(at("2027-01-11 21:10"))
    assert entry["newer_bulletin_run"] == "2027-01-11 18:00 UTC" and entry["missing"] == [] and evening_run._kept("bulletin/2027011200") == []
    np.testing.assert_allclose(moved(folder), 75 * (evening.WEIGHTS["today"] - 3 * evening.WEIGHTS["cold dry"]), atol=0.006)


def test_a_kept_bulletin_counts_by_the_upload_time_kept_with_it(evening_of, monkeypatch):
    nine = pd.Timestamp("2027-01-12 02:00", tz="UTC")
    monkeypatch.setattr(evening_run, "from_noaa", with_fresh("Tue, 12 Jan 2027 01:10:00 GMT"))
    assert evening_run.fresh_bulletin(nine) == (FRESH, pd.Timestamp("2027-01-12 00:00", tz="UTC"))
    monkeypatch.setattr(evening_run, "from_noaa", with_fresh("Tue, 12 Jan 2027 05:00:00 GMT"))  # NOAA uploaded it again in the night
    assert evening_run.fresh_bulletin(nine) == (FRESH, pd.Timestamp("2027-01-12 00:00", tz="UTC")) and len(evening_run._kept("bulletin/2027011200")) == 1
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: (NEWER, "https://example.org/b", "Sun, 11 Jul 2027 23:40:00 GMT"))
    assert evening_run.fresh_bulletin(pd.Timestamp("2027-07-12 01:00", tz="UTC")) is None  # the text is another bulletin's
    asked = []
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: asked.append(run))
    evening_run.fresh_bulletin(pd.Timestamp("2027-07-13 01:00", tz="UTC"))
    assert asked == [pd.Timestamp("2027-07-12 23:00", tz="UTC")]  # in summer 19:00 is 23 UTC


def test_the_upload_time_is_asked_for_first_and_a_late_bulletin_is_not_fetched(evening_of, monkeypatch):
    times, texts = [], []
    monkeypatch.setattr(evening_run, "upload_time", lambda run: times.append(run) or "Tue, 12 Jan 2027 02:30:00 GMT")
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: texts.append(run) or with_fresh(None)(run))
    entry = evening_run.run(at("2027-01-11 21:10"))
    midnight = pd.Timestamp("2027-01-12 00:00", tz="UTC")
    assert times == [midnight] and midnight not in texts and entry["newer_bulletin_run"] == "2027-01-11 18:00 UTC"


def test_if_noaa_cannot_be_asked_for_the_bulletin_of_seven_the_six_hourly_one_is_used_at_the_last_try(evening_of, monkeypatch):
    folder, _ = evening_of

    def time_of(run):
        raise requests.ConnectionError("no answer for this one")

    monkeypatch.setattr(evening_run, "upload_time", time_of)
    for time in ("21:10", "22:10"):  # the next run may get it, so nothing is saved yet
        with pytest.raises(RuntimeError, match="the next run tries again: a newer bulletin: ConnectionError"):
            evening_run.run(at(f"2027-01-11 {time}"))
    entry = evening_run.run(at("2027-01-11 23:10"))
    assert entry["newer_bulletin_run"] == "2027-01-11 18:00 UTC" and entry["missing"] == ["the bulletin of 19:00: ConnectionError"]  # what took its place is named too
    np.testing.assert_allclose(moved(folder), 75 * (evening.WEIGHTS["today"] - 3 * evening.WEIGHTS["cold dry"]), atol=0.006)


def test_if_only_the_copy_of_the_bulletin_of_seven_cannot_be_written_the_six_hourly_one_is_used(evening_of, monkeypatch):
    folder, _ = evening_of
    keep = evening_run._keep

    def held(key, *rest):
        if key == "bulletin/2027011200":
            raise PermissionError("another program holds the file")
        return keep(key, *rest)

    monkeypatch.setattr(evening_run, "_keep", held)
    monkeypatch.setattr(evening_run, "from_noaa", with_fresh("Tue, 12 Jan 2027 01:10:00 GMT"))
    with pytest.raises(PermissionError):
        evening_run.run(at("2027-01-11 21:10"))
    entry = evening_run.run(at("2027-01-11 23:10"))
    assert entry["newer_bulletin_run"] == "2027-01-11 18:00 UTC" and entry["missing"] == ["the bulletin of 19:00: PermissionError"] and entry["load_hours"] == 11


@pytest.mark.parametrize("held, named", [("first_bulletin", "the bulletin behind the forecast of 10:00"), ("saved_forecast", "today's forecast of 10:00")])
def test_a_file_that_cannot_be_read_does_not_cost_the_forecast_at_the_last_try(evening_of, monkeypatch, held, named):
    whole = getattr(evening_run, held)

    def read(day, *rest):
        if held == "saved_forecast" and day == DAY:
            return whole(day, *rest)  # tomorrow's forecast of 10:00 is what the evening forecast is made of
        raise PermissionError("another program holds the file")

    monkeypatch.setattr(evening_run, held, read)
    with pytest.raises(PermissionError):
        evening_run.run(at("2027-01-11 21:10"))
    entry = evening_run.run(at("2027-01-11 23:10"))
    assert named in entry["missing"] and evening_run.file_of("2027-01-12").exists()


def test_a_file_that_cannot_be_written_does_not_cost_the_forecast_at_the_last_try(evening_of, monkeypatch):
    folder, _ = evening_of

    def held(*_, **__):
        raise PermissionError("another program holds the file")

    monkeypatch.setattr(evening_run, "_keep", held)
    with pytest.raises(PermissionError):
        evening_run.run(at("2027-01-11 21:10"))
    assert not evening_run.ledger_path().exists()
    entry = evening_run.run(at("2027-01-11 23:10"))
    assert entry["missing"] == ["a newer bulletin: PermissionError", "today's load: PermissionError"] and "load_sha256" not in entry and "newer_bulletin_sha256" not in entry
    np.testing.assert_allclose(moved(folder), 0, atol=0.006)  # the forecast of 10:00 with its two corrections, without news


def test_in_time_means_within_two_hours_of_the_start():
    run = pd.Timestamp("2027-01-12 00:00", tz="UTC")
    assert evening_run.in_time(run, "Tue, 12 Jan 2027 00:40:00 GMT") and evening_run.in_time(run, "2027-01-12T02:00:00+00:00")
    assert not evening_run.in_time(run, "Tue, 12 Jan 2027 02:00:01 GMT") and not evening_run.in_time(run, None) and not evening_run.in_time(run, "soon")


def test_keeping_it_touches_nothing_of_the_daily_forecast(evening_of):
    folder, _ = evening_of
    before = everything_else(folder)
    evening_run.run(at("2027-01-11 21:10"))
    assert everything_else(folder) == before and evening_run.file_of("2027-01-12").exists()
    assert {p.relative_to(folder).parts[:2] for p in folder.rglob("*") if p.is_file()} - {tuple(Path(k).parts[:2]) for k in before} == {("data", "evening")}


def test_tomorrow_must_not_have_begun(evening_of):
    with pytest.raises(RuntimeError, match="not before 21:00"):  # after midnight "tomorrow" is the 13th, and its evening has not come
        evening_run.run(at("2027-01-12 00:05"))
    clock = iter([pd.Timestamp("2027-01-11 23:59", tz=EASTERN), pd.Timestamp("2027-01-12 00:00", tz=EASTERN)])
    with pytest.raises(RuntimeError, match="already begun"):
        evening_run.run(lambda: next(clock))
    assert not evening_run.ledger_path().exists()


def make_trouble(folder, monkeypatch, trouble):
    def down(*_):
        raise requests.ConnectionError("down")

    if trouble == "no newer bulletin":
        monkeypatch.setattr(evening_run, "from_noaa", lambda run: None)
    elif trouble == "NOAA is down":
        monkeypatch.setattr(evening_run, "from_noaa", down)
    elif trouble == "NYISO is down":
        monkeypatch.setattr(evening_run, "load_file", down)
    elif trouble == "no load since nine":
        monkeypatch.setattr(evening_run, "load_file", lambda today: Reply(load_csv(75.0).split(b'"01/11/2027 09')[0]))
    elif trouble == "load up to three":
        monkeypatch.setattr(evening_run, "load_file", lambda today: Reply(load_csv(75.0).split(b'"01/11/2027 16')[0]))
    elif trouble == "the first bulletin is lost":
        next((folder / "data" / "bronze").rglob("a.txt")).write_bytes(b"damaged")
    else:
        live.file_of("2027-01-11", "main").unlink()


@pytest.mark.parametrize("trouble, missing, expected", [
    ("no newer bulletin", ["a newer bulletin"], "today"),
    ("NOAA is down", ["a newer bulletin: ConnectionError"], "today"),
    ("NYISO is down", ["today's load: ConnectionError"], "cold"),
    ("no load since nine", ["today's load: 0 of 11 hours"], "cold"),
    ("load up to three", ["today's load: 7 of 11 hours"], "both"),
])
def test_what_may_still_come_is_waited_for_until_eleven(evening_of, monkeypatch, trouble, missing, expected):
    folder, _ = evening_of
    make_trouble(folder, monkeypatch, trouble)
    for time in ("21:10", "22:10"):
        with pytest.raises(RuntimeError, match="the next run tries again"):
            evening_run.run(at(f"2027-01-11 {time}"))
    assert not evening_run.ledger_path().exists() and not evening_run.file_of("2027-01-12").exists()
    entry = evening_run.run(at("2027-01-11 23:10"))
    assert entry["missing"] == missing
    w = evening.WEIGHTS
    part = {"today": w["today"], "cold": -3 * w["cold dry"], "both": w["today"] - 3 * w["cold dry"]}[expected]
    np.testing.assert_allclose(moved(folder), 75 * part, atol=0.006)


def test_an_outage_that_passes_costs_nothing(evening_of, monkeypatch):
    folder, _ = evening_of
    with monkeypatch.context() as m:
        make_trouble(folder, m, "NOAA is down")
        with pytest.raises(RuntimeError, match="the next run tries again"):
            evening_run.run(at("2027-01-11 21:10"))
    assert evening_run.run(at("2027-01-11 22:10"))["missing"] == []


@pytest.mark.parametrize("trouble, missing, expected", [
    ("the first bulletin is lost", ["the bulletin behind the forecast of 10:00"], "today"),
    ("today has no forecast", ["today's forecast of 10:00"], "cold"),
])
def test_what_will_not_come_is_not_waited_for_and_is_named(evening_of, monkeypatch, trouble, missing, expected):
    folder, _ = evening_of
    make_trouble(folder, monkeypatch, trouble)
    entry = evening_run.run(at("2027-01-11 21:10"))
    assert entry["missing"] == missing
    part = {"today": evening.WEIGHTS["today"], "cold": -3 * evening.WEIGHTS["cold dry"]}[expected]
    np.testing.assert_allclose(moved(folder), 75 * part, atol=0.006)


def test_noaas_sign_for_a_missing_value_is_no_weather(evening_of):
    lines = NEWER.decode().split("\n")
    k = [i for i, t in enumerate(lines) if t.startswith(" TMP")][2]  # Central Park is the third station
    lines[k] = lines[k][:5] + "-99" + lines[k][8:]
    holed = evening.station_weather(bulletin.parse("\n".join(lines).encode()))
    whole = evening.station_weather(bulletin.parse(NEWER))
    assert len(holed) == len(whole) - 1 and holed["temp"].min() == whole["temp"].min()
    lines[k] = lines[k][:5] + "-99" * 23
    assert evening.station_weather(bulletin.parse("\n".join(lines).encode())).empty


def test_the_second_copy_keeps_everything_and_replaces_nothing(evening_of, tmp_path_factory):
    evening_run.run(at("2027-01-11 21:10"))
    folder = tmp_path_factory.mktemp("copy")
    copied, problems = evening_run.copy(folder)
    kept = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
    assert problems == [] and copied == len(kept) == 5 and "forecasts/2027-01-12.csv" in kept and "ledger.jsonl" in kept and not any("lock" in k for k in kept)
    assert evening_run.copy(folder) == (0, [])
    (folder / "forecasts" / "2027-01-12.csv").write_bytes(b"another forecast")
    bronze.append_jsonl(evening_run.ledger_path(), {"day": "2027-01-13"})
    copied, problems = evening_run.copy(folder)
    assert copied == 1 and problems == ["forecasts/2027-01-12.csv in the copy differs and was left alone"]
    assert (folder / "forecasts" / "2027-01-12.csv").read_bytes() == b"another forecast" and (folder / "ledger.jsonl").read_bytes() == evening_run.ledger_path().read_bytes()


@pytest.mark.parametrize("trouble", ["no forecast", "another forecast", "no inputs"])
def test_without_the_forecast_of_ten_there_is_no_evening_forecast(evening_of, trouble):
    if trouble == "no forecast":
        live.file_of("2027-01-12", "main").unlink()
    elif trouble == "another forecast":
        live.file_of("2027-01-12", "main").write_bytes(live.file_of("2027-01-12", "main").read_bytes() + b"\n")
    else:
        (live.LIVE / "inputs" / "2027-01-12.main.parquet").unlink()
    with pytest.raises(evening_run.NothingToBuildOn):
        evening_run.run(at("2027-01-11 21:10"))
    assert not evening_run.ledger_path().exists() and not evening_run.file_of("2027-01-12").exists()


def test_each_line_vouches_for_the_one_before_and_a_stopped_save_is_finished(evening_of, monkeypatch):
    table, parts = evening_run.make(DAY)
    first = evening_run.save(table, parts, DAY, pd.Timestamp("2027-01-11 21:10", tz=EASTERN))
    with monkeypatch.context() as m:
        m.setattr(live, "_name_once", lambda draft, final: (_ for _ in ()).throw(OSError("power cut")))
        with pytest.raises(OSError):
            evening_run.save(table, parts, DAY + pd.Timedelta(days=1), pd.Timestamp("2027-01-12 21:10", tz=EASTERN))
    lines = bronze.read_jsonl(evening_run.ledger_path())
    assert lines[1][1]["previous_line_sha256"] == live.sha(lines[0][0]) and first["previous_line_sha256"] is None
    assert not evening_run.file_of("2027-01-13").exists()
    evening_run.finish_interrupted()
    assert live.sha(evening_run.file_of("2027-01-13").read_bytes()) == lines[1][1]["forecast_sha256"]
    with pytest.raises(OSError):  # a saved forecast is never replaced
        evening_run.save(table, parts, DAY, pd.Timestamp("2027-01-11 22:10", tz=EASTERN))
    assert json.loads(lines[0][0])["day"] == "2027-01-12"


def test_an_earlier_days_draft_that_cannot_be_finished_does_not_cost_tonights_forecast(evening_of, monkeypatch):
    table, parts = evening_run.make(DAY)
    rename = live._name_once

    def held(draft, final):
        if "2027-01-09" in final.name:
            raise PermissionError("another program holds the draft")
        return rename(draft, final)

    monkeypatch.setattr(live, "_name_once", held)
    with pytest.raises(PermissionError):
        evening_run.save(table, parts, pd.Timestamp("2027-01-09"), pd.Timestamp("2027-01-08 21:10", tz=EASTERN))  # a save that stopped, days ago
    entry = evening_run.run(at("2027-01-11 21:10"))
    assert entry["day"] == "2027-01-12" and evening_run.file_of("2027-01-12").exists() and not evening_run.file_of("2027-01-09").exists()
    with pytest.raises(PermissionError):  # asked by itself, it still says so
        evening_run.finish_interrupted()
    monkeypatch.setattr(live, "_name_once", rename)
    assert evening_run.run(at("2027-01-11 22:10")) is None and evening_run.file_of("2027-01-09").exists()  # the next run finishes it


def test_only_the_bulletin_behind_the_saved_inputs_is_the_first(evening_of):
    x = inputs_from(FIRST)
    assert evening_run.first_bulletin(DAY, x)[1] == pd.Timestamp("2027-01-11 00:00", tz="UTC")
    assert evening_run.first_bulletin(DAY, x.assign(temp=x["temp"] + 0.01)) is None
