"""Make and keep the evening forecast (evening_gains.py): one a day for tomorrow, from 21:00, saved once and never changed.

It has its own folder, list, lock, log and ledger, all under ``data/evening``, and writes nowhere else. From the daily
forecast of 10:00 it only reads: the saved forecasts for tomorrow and for the seven days before, tomorrow's saved inputs and
the weather bulletin they were made with. Nothing that makes the daily forecast imports this module, so trouble here cannot
reach it.

- ``data/evening/forecasts/YYYY-MM-DD.csv``  the forecast, written once
- ``data/evening/ledger.jsonl``              when it was made, from what, and its checksum; each line holds the checksum of the one before
- ``data/evening/load``, ``bulletin``        the load files of the last seven days and the newer bulletin as they were fetched, by checksum

A run later in the evening gives the same forecast as one at 21:00 if NYISO has not changed the load of the last seven days up
to 19:00 today and NOAA has not replaced the bulletin, because later hours and newer bulletins are left out: the bulletin of
19:00 counts only if NOAA uploaded it by 21:00. A run before 21:00, or after tomorrow has begun, is refused. Before 23:00 a
run that lacks the newer bulletin or some of the load saves nothing, so that the next one can try again; from 23:00 it saves
with what it has and names what was missing.
"""
from __future__ import annotations

import os
import platform
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import requests

from gridcast import evening, evening_gains, live, rain_snow_sun
from gridcast import load_score as ls
from gridcast.ingestion import bronze, bulletin, nyiso, weather
from gridcast.timeutil import EASTERN

DAY = pd.Timedelta(days=1)
MODEL = ("evening_gains.py", "evening_gains.json", "evening.py", "rain_snow_sun.py", "mild_day.py")  # a forecast counts only if these are the files its page names
READING = ("load_inputs.py", "timeutil.py", "ingestion/bulletin.py", "ingestion/nyiso.py", "ingestion/weather.py")  # the wet bulb, the hours of a day, and how files are read
CYCLE = pd.Timedelta(hours=6)
LAST_TRY = 23  # from this hour a run no longer waits for what is missing
SHORT = 30  # seconds for the one try to get the load of an earlier day
SILENT = pd.Timedelta(hours=2)  # a load file of today that is older was left behind


class NothingToBuildOn(RuntimeError):
    """The forecast of 10:00 or its inputs are not there, so there is nothing to bring up to date."""


def home() -> Path:
    return bronze.ROOT / "data" / "evening"


def file_of(day: str) -> Path:
    return home() / "forecasts" / f"{day}.csv"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def ledger() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


def checksums(files: tuple[str, ...]) -> dict[str, str]:
    here = Path(__file__).resolve().parent
    return {f: live.sha((here / f).read_bytes().replace(b"\r\n", b"\n")) for f in files}


def model_checksums() -> dict[str, str]:
    return checksums(MODEL)


@contextmanager
def only_one_run(place: Path | None = None):
    """A lock of its own, so that this and the daily forecast never wait for each other."""
    take, let_go = live._locks()
    place = place or home()
    place.mkdir(parents=True, exist_ok=True)
    with (place / "run.lock").open("a+b") as f:
        f.seek(0)
        try:
            take(f)
        except OSError:
            raise RuntimeError("another run is in progress") from None
        try:
            yield
        finally:
            f.seek(0)
            let_go(f)


# --- what is kept here --------------------------------------------------------


def _kept(key: str, place: Path | None = None) -> list[dict]:
    """The downloads listed under ``key``, oldest first, here or in another program's folder."""
    return [entry for _, entry in bronze.read_jsonl((place or home()) / "manifest.jsonl") if entry["key"] == key]


def _keep(key: str, suffix: str, body: bytes, url: str, written: str | None, place: Path | None = None) -> dict:
    """Write a download once under its checksum, then list it. The same content is not listed twice."""
    sha, place = live.sha(body), place or home()
    for row in _kept(key, place):
        if row["sha256"] == sha and (bronze.ROOT / row["path"]).exists():
            return row
    path = place / key / f"{sha[:12]}{suffix}"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        draft = path.with_suffix(".part")
        draft.unlink(missing_ok=True)
        live._write(draft, body)
        live._name_once(draft, path)
    row = {"key": key, "url": url, "path": path.relative_to(bronze.ROOT).as_posix(), "sha256": sha, "bytes": len(body), "last_modified": written,
           "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    bronze.append_jsonl(place / "manifest.jsonl", row)
    return row


# --- read from the daily forecast, and only read ------------------------------


def saved_forecast(day: pd.Timestamp) -> tuple[pd.DataFrame, dict] | None:
    """The forecast of 10:00 for ``day`` and its ledger line, if the file is the one that line names."""
    path = live.file_of(f"{day:%Y-%m-%d}", "main")
    if not path.exists():
        return None
    sha = live.sha(path.read_bytes())
    for entry in live.ledger():
        if entry["day"] == f"{day:%Y-%m-%d}" and entry["set"] == "main" and entry["forecast_sha256"] == sha:
            return pd.read_csv(path, index_col=0, parse_dates=True), entry
    return None


def levels(saved: pd.DataFrame) -> np.ndarray:
    return saved[[f"model_q{round(level * 100):02d}" for level in ls.LEVELS]].to_numpy(dtype=float)


def saved_inputs(day: pd.Timestamp, entry: dict) -> pd.DataFrame | None:
    """The inputs of ``day`` that its ledger line names, without the load column."""
    for path in (live.LIVE / "inputs" / f"{day:%Y-%m-%d}.main.parquet", live.LIVE / "inputs" / f"{day:%Y-%m-%d}.parquet"):
        if path.exists() and live.sha(path.read_bytes()) == entry["inputs_sha256"]:
            x = pd.read_parquet(path)
            return x[x["local_day"] == day].drop(columns="load", errors="ignore")
    return None


def same_weather(text: bytes, x: pd.DataFrame) -> bool:
    """Is this the bulletin behind the saved inputs? Its temperature and cloud, hour by hour, must be the saved ones."""
    table = bulletin.parse(text).dropna(subset=["temperature_2m"])  # the daily run leaves out times without a temperature, too
    for column, saved in (("temperature_2m", "temp"), ("cloud_cover", "cloud")):
        by_station = table.pivot(index="valid_time", columns="station", values=column)
        hours = by_station.reindex(by_station.index.union(x.index)).interpolate("time", limit_area="inside").reindex(x.index).mean(axis=1)
        if not np.allclose(hours, x[saved], atol=1e-6, equal_nan=True):
            return False
    return True


def first_bulletin(day: pd.Timestamp, x: pd.DataFrame) -> tuple[bytes, pd.Timestamp] | None:
    """The bulletin that the forecast of 10:00 used, from the copies the daily run keeps. Their content must be the one noted."""
    rows = bronze.read_manifest(weather.SOURCE)
    for back in range(8):
        run = (day - DAY).tz_localize("UTC") - back * CYCLE
        for row in reversed([r for r in rows if r["key"] == f"nbm_text/{run:%Y%m%d%H}"]):
            path = bronze.ROOT / row["path"]
            try:
                if path.exists() and live.sha(text := path.read_bytes()) == row["sha256"] and same_weather(text, x):
                    return text, bulletin.parse(text)["run"].iloc[0]
            except (ValueError, KeyError):  # not readable: an older one may be the one that was used
                continue
    return None


# --- fetched in the evening ---------------------------------------------------


def from_noaa(run: pd.Timestamp) -> tuple[bytes, str, str | None] | None:
    """The three stations' text of one bulletin from NOAA's public copy, its address and when NOAA wrote it. None if there is none."""
    with bulletin._session() as session:
        address = bulletin.url(run)
        head = session.head(address, headers={"User-Agent": bronze.USER_AGENT}, timeout=30)
        if head.status_code in (403, 404):
            return None
        head.raise_for_status()
        try:
            text = b"".join(bulletin._find(session, address, int(head.headers["Content-Length"]), s) for s in bulletin.STATIONS)
        except (ValueError, KeyError):  # a station is not in the file, or the reply does not say how long the file is
            return None
        return text, address, head.headers.get("Last-Modified")


def upload_time(run: pd.Timestamp) -> str | None:
    """NOAA's time for the upload of the bulletin started at ``run``, in one small request. None if NOAA has no such file."""
    with bulletin._session() as session:
        head = session.head(bulletin.url(run), headers={"User-Agent": bronze.USER_AGENT}, timeout=30)
        if head.status_code in (403, 404):
            return None
        head.raise_for_status()
        return head.headers.get("Last-Modified")


def in_time(run: pd.Timestamp, written: str | None) -> bool:
    """Was the bulletin started at ``run`` uploaded no later than two hours after its start? ``written`` is NOAA's time for the file."""
    try:
        when = pd.to_datetime(written, utc=True)
    except (ValueError, TypeError):
        return False
    return bool(pd.notna(when) and when <= run + evening.FRESH)


def fresh_bulletin(at: pd.Timestamp, place: Path | None = None) -> tuple[bytes, pd.Timestamp] | None:
    """The bulletin that starts two hours before ``at`` (UTC), if NOAA uploaded it by ``at``. A copy kept under ``place`` counts
    by the upload time kept with it; one fetched now is kept there. None if there is none, or it came too late."""
    run = at - evening.FRESH
    key = f"bulletin/{run:%Y%m%d%H}"
    for row in reversed(_kept(key, place)):
        path = bronze.ROOT / row["path"]
        if in_time(run, row.get("last_modified")) and path.exists() and live.sha(text := path.read_bytes()) == row["sha256"]:
            return text, run
    if not in_time(run, upload_time(run)):  # asked first: a bulletin that came too late is not fetched at all
        return None
    found = from_noaa(run)
    if found is None or not in_time(run, found[2]):
        return None
    try:
        if bulletin.parse(found[0])["run"].iloc[0] != run:
            return None
    except (ValueError, KeyError):
        return None
    _keep(key, ".txt", *found, place)
    return found[0], run


def or_none(read: Callable, last_try: bool):
    """What ``read`` gives. At the last try a read that fails, whatever the reason, counts as nothing there, so that a file
    another program holds cannot cost the forecast. Before it the error goes on, and the next run reads again."""
    try:
        return read()
    except Exception:
        if not last_try:
            raise
        return None


def fresh_or_none(at: pd.Timestamp, last_try: bool, place: Path | None = None, trouble: list | None = None) -> tuple[bytes, pd.Timestamp] | None:
    """``fresh_bulletin``. If it fails, the error goes on, so that the next run asks again. At the last try it counts as no
    fresh bulletin, the six-hourly one has to do, and what went wrong is put into ``trouble`` to be named in the record."""
    try:
        return fresh_bulletin(at, place)
    except Exception as exc:
        if not last_try:
            raise
        if trouble is not None:
            trouble.append(type(exc).__name__)
        return None


def newer_bulletin(day: pd.Timestamp, after: pd.Timestamp, last_try: bool = False, trouble: list | None = None) -> tuple[bytes, pd.Timestamp] | None:
    """The bulletin of 19:00 on the day before ``day``, if NOAA uploaded it by 21:00. Without it, the newest six-hourly bulletin
    that is six hours old at 21:00. Either counts only if it started after ``after``."""
    at = (day - DAY + pd.Timedelta(hours=evening.MADE_AT)).tz_localize(EASTERN).tz_convert("UTC")
    fresh = fresh_or_none(at, last_try, None, trouble)
    if fresh is not None and fresh[1] > after:
        return fresh
    run = (at - evening.OLD).floor("6h")
    while run > after:
        key = f"bulletin/{run:%Y%m%d%H}"
        have = [r for r in _kept(key) if (bronze.ROOT / r["path"]).exists() and live.sha((bronze.ROOT / r["path"]).read_bytes()) == r["sha256"]]
        if have:
            text = (bronze.ROOT / have[-1]["path"]).read_bytes()
        elif (found := from_noaa(run)) is not None:
            text = found[0]
        else:
            run -= CYCLE
            continue
        try:
            if bulletin.parse(text)["run"].iloc[0] == run:
                if not have:
                    _keep(key, ".txt", *found)
                return text, run
        except (ValueError, KeyError):
            pass
        run -= CYCLE
    return None


def load_file(today: pd.Timestamp) -> requests.Response:
    """NYISO's file of today's hourly load, which grows through the day."""
    return _from_either(today, live._csv)


def load_file_once(day: pd.Timestamp) -> requests.Response:
    """NYISO's file of a day's hourly load, asked for once and not for long. For the days whose load matters less, so that a
    NYISO that does not answer cannot hold the run up until tomorrow has begun."""
    return _from_either(day, _short)


def _short(url: str) -> requests.Response:
    reply = requests.get(url, timeout=SHORT, headers={"User-Agent": bronze.USER_AGENT})
    reply.raise_for_status()
    if not reply.content.startswith(b'"') or b"\n" not in reply.content:  # error pages can come with status 200
        raise requests.RequestException(f"not a CSV: {url}")
    return reply


def _from_either(day: pd.Timestamp, ask: Callable[[str], requests.Response]) -> requests.Response:
    """The file from NYISO's archive. If the archive has none or no longer writes it, the same file from NYISO's newer site, which is asked
    once and not for long. Trouble there changes nothing: then it is the archive's file, or the archive's error."""
    trouble = reply = None
    try:
        reply = ask(f"{nyiso.BASE}/{nyiso.REPORTS['load'][0]}/{day:%Y%m%d}{nyiso.REPORTS['load'][1]}.csv")
        if not _left_behind(reply, day):
            return reply
    except requests.RequestException as exc:
        trouble = exc
    try:
        date = f"{day:%Y-%m-%d}"
        query = {"postingName": nyiso.PORTAL_NAMES["load"], "formats": "CSV", "startDate": date, "endDate": date}
        listing = requests.get(nyiso.PORTAL_LIST, params=query, timeout=SHORT, headers={"User-Agent": bronze.USER_AGENT})
        listing.raise_for_status()
        other = _short(next(p["fileUrl"] for p in listing.json() if p["fileDate"] == date and p["fileUrl"].startswith(nyiso.PORTAL_FILES)))
        if reply is None or _written(other) > _written(reply):
            return other
    except (requests.RequestException, StopIteration, ValueError, KeyError, TypeError):
        pass
    if reply is None:
        raise trouble
    return reply


def _written(reply: requests.Response) -> pd.Timestamp:
    """When NYISO wrote the file. A reply that does not say so counts as written just now."""
    try:
        return pd.to_datetime(reply.headers["Last-Modified"], utc=True)
    except (KeyError, ValueError):
        return live.now()


def _left_behind(reply: requests.Response, day: pd.Timestamp) -> bool:
    """Did NYISO stop writing this file before its day was over? It writes the file of today every hour."""
    return _written(reply) < min((day + DAY).tz_localize(EASTERN), live.now() - SILENT)


def city_load(row: dict) -> pd.Series:
    """New York City's hourly load in a kept file of NYISO's, by the start of the hour. A value that is no number is no load.
    Every program that reads a kept load file reads it here, so that a forecast is made again and scored from what its run saw."""
    table = nyiso.parse_month("load", row)
    city = table[table["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    return pd.to_numeric(city, errors="coerce")


def load_of(day: pd.Timestamp, last_hour: int = 23, patient: bool = True) -> tuple[pd.Series, str]:
    """New York City's load for the hours of ``day`` that start by ``last_hour``, from NYISO's file for that day as it is now,
    and the checksum of the file. Not ``patient``: one short try."""
    reply = load_file(day) if patient else load_file_once(day)
    row = _keep(f"load/{day:%Y%m%d}", ".csv", reply.content, reply.url, reply.headers.get("Last-Modified") or reply.headers.get("Date"))
    city = city_load(row)
    local = city.index.tz_convert(EASTERN)
    return city[(local.normalize().tz_localize(None) == day) & (local.hour <= last_hour)], row["sha256"]


def todays_load(today: pd.Timestamp) -> tuple[pd.Series, str]:
    """New York City's load for the hours of today that start by 19:00, and the checksum of the file they come from."""
    return load_of(today, evening_gains.LAST_HOUR)


def frame_of(saved: pd.DataFrame, load: pd.Series) -> pd.DataFrame:
    """A day's load beside its forecast of 10:00, hour by hour."""
    hours, q = saved.index, levels(saved)
    return pd.DataFrame({"load": load.reindex(hours).to_numpy(), "middle": q[:, q.shape[1] // 2], "low": q[:, 0], "high": q[:, -1]}, index=hours)


def known_from(frames: list[pd.DataFrame], day: pd.Timestamp) -> pd.Series | None:
    """Tomorrow's row of ``evening_gains.known`` from the days' frames. None if more than ``evening_gains.MOST_MISSING`` of
    today's hours up to 19:00 have no miss, or today is not among the frames: then the load is not used."""
    table = pd.concat(sorted(frames, key=lambda frame: frame.index[0]))
    table = table.reindex(pd.date_range(table.index[0], table.index[-1], freq="h"))  # a day that is not there leaves empty hours, which end a run of equal values
    local = table.index.tz_convert(EASTERN)
    days = local.normalize().tz_localize(None)
    miss = evening_gains.misses(table["load"], table["middle"], table["low"], table["high"])
    mine = (days == day - DAY) & (local.hour <= evening_gains.LAST_HOUR) & table["middle"].notna().to_numpy()  # 19 hours when the clocks go forward, 21 when they go back
    if not mine.any() or int(miss[mine].isna().sum()) > evening_gains.MOST_MISSING:
        return None
    by_day = evening_gains.by_day(miss, days, local.hour)
    return evening_gains.known(by_day.reindex(pd.date_range(day - evening_gains.DAYS * DAY, day))).loc[day]


def past_misses(day: pd.Timestamp, last_try: bool, parts: dict, missing: list) -> pd.Series | None:
    """Tomorrow's row of ``evening_gains.known``: how far the load was from the forecast of 10:00 on each of the seven days
    before ``day``, today up to 19:00. A day whose forecast or load cannot be had is named in ``missing`` and has no hours.
    ``parts`` gets the checksums of what was used. None if the load cannot be used: nothing at all, or too little of today.

    Today comes first and is waited for as long as NYISO's server allows. Yesterday is waited for too, except at the last
    try. The five days before get one short try each, so that the last try ends well before midnight."""
    today, frames, forecasts, earlier = day - DAY, [], {}, {}
    for back in range(1, evening_gains.DAYS + 1):
        one = day - back * DAY
        text, mine = f"{one:%Y-%m-%d}", one == today
        before = or_none(lambda: saved_forecast(one), last_try)
        if before is None:
            missing.append("today's forecast of 10:00" if mine else f"the forecast of 10:00 for {text}")
            continue
        try:
            load, sha = load_of(one, evening_gains.LAST_HOUR if mine else 23, patient=mine or (back == 2 and not last_try))
            frame = frame_of(before[0], load)
        except Exception as exc:
            if not last_try and not isinstance(exc, (requests.RequestException, ValueError, KeyError)):
                raise
            missing.append(f"today's load: {type(exc).__name__}" if mine else f"the load of {text}: {type(exc).__name__}")
            continue
        frames.append(frame)
        hours, forecasts[text] = frame.index, before[1]["forecast_sha256"]
        had, needed = int(frame["load"].notna().sum()), int((hours.tz_convert(EASTERN).hour <= evening_gains.LAST_HOUR).sum()) if mine else len(hours)
        if mine:
            parts |= {"load_sha256": sha, "load_hours": had}  # named only once it has been used, so that the line says what the forecast holds
        else:
            earlier[text] = sha
        if had < needed:
            missing.append(f"today's load: {had} of {needed} hours" if mine else f"the load of {text}: {had} of {needed} hours")
    if not frames:
        return None
    parts |= {"earlier_load_sha256": earlier, "morning_forecasts_sha256": forecasts}
    seen = known_from(frames, day)
    if seen is None and today in [frame.index[0].tz_convert(EASTERN).tz_localize(None).normalize() for frame in frames]:
        missing.append("today's load: too few hours for it to be used")
    return seen


# --- forecast and record ------------------------------------------------------


def make(day: pd.Timestamp, last_try: bool = False) -> tuple[pd.DataFrame, dict]:
    """The evening forecast for ``day`` and what it was made from. What could not be had is named, and counts as no news.
    At the last try nothing that goes wrong with the news may cost the forecast: it is named as missing, whatever it was."""
    found = saved_forecast(day)
    if found is None:
        raise NothingToBuildOn(f"no saved forecast of 10:00 for {day:%Y-%m-%d}")
    saved, entry = found
    x = saved_inputs(day, entry)
    if x is None or list(x.index) != list(saved.index):
        raise NothingToBuildOn(f"the inputs of the forecast of 10:00 for {day:%Y-%m-%d} are not there")
    parts, missing = {"morning_forecast_sha256": entry["forecast_sha256"], "morning_inputs_sha256": entry["inputs_sha256"]}, []

    sky, changed, first = pd.DataFrame(columns=list(rain_snow_sun.FIELDS.values()), index=x.index[:0], dtype=float), None, or_none(lambda: first_bulletin(day, x), last_try)
    if first is None:
        missing.append("the bulletin behind the forecast of 10:00")
    else:
        parts["first_bulletin_sha256"], sky = live.sha(first[0]), rain_snow_sun.hourly(rain_snow_sun.read(first[0]), day)
        trouble = []
        try:
            newer = newer_bulletin(day, first[1], last_try, trouble)
            missing += [f"the bulletin of 19:00: {t}" for t in trouble]  # the six-hourly one was used in its place
            if newer is None:
                missing.append("a newer bulletin")
            else:
                news = evening.change(evening.station_weather(bulletin.parse(newer[0])), evening.station_weather(bulletin.parse(first[0])), day)
                parts |= {"newer_bulletin_sha256": live.sha(newer[0]), "newer_bulletin_run": f"{newer[1]:%Y-%m-%d %H:%M} UTC"}
                changed = news
        except requests.RequestException as exc:
            missing.append(f"a newer bulletin: {type(exc).__name__}")
        except Exception as exc:  # a file that cannot be written, say
            if not last_try:
                raise
            missing.append(f"a newer bulletin: {type(exc).__name__}")

    seen, load_parts, load_missing = None, {}, []
    try:
        seen = past_misses(day, last_try, load_parts, load_missing)
        parts |= load_parts
        missing += load_missing
    except Exception as exc:  # whatever it is, at the last try the load of the last days may not cost the forecast
        if not last_try:
            raise
        missing.append(f"the load of the last days: {type(exc).__name__}")

    q = evening_gains.forecast(x, levels(saved), sky, changed, seen)
    if not np.isfinite(q).all() or (np.diff(q, axis=1) < 0).any():
        raise ValueError("forecast is missing or its levels cross")
    table = pd.DataFrame({"local_hour": x["local_hour"].to_numpy()} | {f"evening_q{round(level * 100):02d}": column for level, column in zip(ls.LEVELS, q.T)}, index=x.index)
    return table.rename_axis("valid_time_utc"), parts | {"missing": missing}


def save(table: pd.DataFrame, parts: dict, day: pd.Timestamp, made_at: pd.Timestamp) -> dict:
    """Write the forecast once. Draft first, then the ledger line, then the final name, each forced to disk."""
    final = file_of(f"{day:%Y-%m-%d}")
    final.parent.mkdir(parents=True, exist_ok=True)
    text = table.round(2).to_csv(lineterminator="\n").encode()
    lines = bronze.read_jsonl(ledger_path())
    entry = {"day": f"{day:%Y-%m-%d}", "made_at": made_at.isoformat(timespec="seconds"), **parts, "forecast_sha256": live.sha(text),
             "model_code_sha256": model_checksums(), "reading_code_sha256": checksums(READING), "run_code_sha256": live.sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
             "versions": {p: version(p) for p in ("numpy", "pandas", "scipy")} | {"python": platform.python_version()},
             "previous_line_sha256": live.sha(lines[-1][0]) if lines else None}
    draft = final.with_suffix(".csv.part")
    draft.unlink(missing_ok=True)
    live._write(draft, text)
    bronze.append_jsonl(ledger_path(), entry)
    live._name_once(draft, final)
    return entry


def finish_interrupted(being_made: str | None = None) -> None:
    """Complete a save that stopped between the ledger line and the final name. An earlier day's draft that cannot be read or
    renamed now is left for the next run, so that it cannot cost the forecast of ``being_made``."""
    for entry in ledger():
        final = file_of(entry["day"])
        draft = final.with_suffix(".csv.part")
        try:
            if not final.exists() and draft.exists() and live.sha(draft.read_bytes()) == entry["forecast_sha256"]:
                live._name_once(draft, final)
        except OSError:
            if being_made is None or entry["day"] == being_made:
                raise


def run(clock: Callable[[], pd.Timestamp] = live.now) -> dict | None:
    """Make and save tomorrow's evening forecast if it is not there yet. Returns the new ledger line."""
    with only_one_run():
        now = clock()
        day = now.tz_localize(None).normalize() + DAY
        finish_interrupted(f"{day:%Y-%m-%d}")
        if file_of(f"{day:%Y-%m-%d}").exists():
            return None
        if now.hour < evening.MADE_AT:
            raise RuntimeError(f"not before {evening.MADE_AT}:00: today's load up to 19:00 is not out yet")
        table, parts = make(day, now.hour >= LAST_TRY)
        late = [m for m in parts["missing"] if m.startswith(("a newer bulletin", "today's load:", "the load of"))]
        if late and now.hour < LAST_TRY:
            raise RuntimeError(f"not complete yet, the next run tries again: {', '.join(late)}")
        made_at = clock()
        if made_at >= day.tz_localize(EASTERN):
            raise RuntimeError(f"{day:%Y-%m-%d} has already begun: a forecast now would not count")
        return save(table, parts, day, made_at)


# --- second copy --------------------------------------------------------------


def copy(folder: Path, source: Path | None = None) -> tuple[int, list[str]]:
    """Bring a second copy of ``data/evening`` up to date. Returns how many files were copied and the problems found.

    Today's load as first published cannot be fetched again, so the copy belongs on another disk. Nothing in it is ever
    replaced, except the lists and the log by longer ones that begin with the old."""
    source = source or home()

    def one(path: Path) -> tuple[int, str | None]:
        target = folder / path.relative_to(source)
        try:
            data = path.read_bytes()
            if target.exists():
                old = target.read_bytes()
                if old == data:
                    return 0, None
                if not (path.suffix in (".jsonl", ".log") and data.startswith(old)):
                    return 0, f"{target.relative_to(folder).as_posix()} in the copy differs and was left alone"
            target.parent.mkdir(parents=True, exist_ok=True)
            draft = target.with_name(target.name + ".part")
            live._write(draft, data)
            os.replace(draft, target)
            return 1, None
        except OSError as exc:
            return 0, f"{path.relative_to(source).as_posix()}: {exc!r}"

    every = (Path(inside) / name for inside, _, names in os.walk(source) for name in names)
    # every file is read each time, and a network disk takes a moment for each: many at once, or a year of stamps takes minutes
    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(one, sorted(p for p in every if p.name != "run.lock" and p.suffix != ".part")))
    return sum(n for n, _ in results), [problem for _, problem in results if problem]
