"""Make and keep the same-day forecast (today.py): one a day, from 06:00, for the hours from 06:00 on, saved once and never changed.

It has its own folder, list, lock, log and ledger, all under ``data/today``, and writes nowhere else. It reads last evening's
forecast for today and yesterday's, the inputs of the forecast of 10:00 for today, and the bulletin the evening run kept.
Nothing that makes the other two forecasts imports this module, so trouble here cannot reach them.

- ``data/today/forecasts/YYYY-MM-DD.csv``  the forecast for the hours from 06:00, written once
- ``data/today/ledger.jsonl``              when it was made, from what, and its checksum; each line holds the checksum of the one before
- ``data/today/load``, ``bulletin``        NYISO's load files and the newer bulletin as they were fetched, by checksum

Only today's hours up to 04:00 are used, and no bulletin that NOAA uploaded after 06:00, whenever the run takes place. A run
before 06:00 or from 10:00 is refused. Before 07:00 a run that lacks a bulletin or some of the load saves nothing, so that the
next one can try again; from 07:00 it saves with what it has and names what was missing. A run that could get nothing new at
all saves nothing at any hour: a copy of the evening forecast is no forecast of its own.
"""
from __future__ import annotations

import platform
from importlib.metadata import version
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import requests

from gridcast import evening, evening_run, live, today
from gridcast import load_score as ls
from gridcast.evening_run import NothingToBuildOn
from gridcast.ingestion import bronze, bulletin, nyiso
from gridcast.timeutil import EASTERN

DAY = pd.Timedelta(days=1)
MODEL = ("today.py", "evening.py")  # a forecast counts only if these are the files its page names
LAST_TRY, TOO_LATE = 7, 10  # from the first hour a run no longer waits for what is missing; from the second none is made
LATE_HOURS = today.LATE[1] - today.LATE[0] + 1


def home() -> Path:
    return bronze.ROOT / "data" / "today"


def file_of(day: str) -> Path:
    return home() / "forecasts" / f"{day}.csv"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def ledger() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


def model_checksums() -> dict[str, str]:
    return evening_run.checksums(MODEL)


# --- read from the evening forecast, and only read ----------------------------


def evening_forecast(day: pd.Timestamp) -> tuple[pd.DataFrame, dict] | None:
    """The evening forecast for ``day`` and its ledger line, if the file is the one a line names."""
    path = evening_run.file_of(f"{day:%Y-%m-%d}")
    if not path.exists():
        return None
    sha = live.sha(path.read_bytes())
    for entry in evening_run.ledger():
        if entry["day"] == f"{day:%Y-%m-%d}" and entry["forecast_sha256"] == sha:
            return pd.read_csv(path, index_col=0, parse_dates=True), entry
    return None


def levels(saved: pd.DataFrame) -> np.ndarray:
    return saved[[f"evening_q{round(level * 100):02d}" for level in ls.LEVELS]].to_numpy(dtype=float)


# --- fetched in the morning ---------------------------------------------------


def load_of(day: pd.Timestamp) -> tuple[pd.Series, str]:
    """New York City's hourly load in NYISO's file for ``day`` as it is now, and the checksum of the copy kept here."""
    reply = evening_run.load_file(day)
    row = evening_run._keep(f"load/{day:%Y%m%d}", ".csv", reply.content, reply.url, reply.headers.get("Last-Modified") or reply.headers.get("Date"), home())
    table = nyiso.parse_month("load", row)
    return table[table["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index(), row["sha256"]


def known_at(day: pd.Timestamp, hour: int) -> pd.Timestamp:
    """The start of the newest six-hourly bulletin that is six hours old at ``hour`` on ``day``."""
    return ((day + pd.Timedelta(hours=hour)).tz_localize(EASTERN).tz_convert("UTC") - evening.OLD).floor("6h")


def older_bulletin(day: pd.Timestamp, entry: dict) -> tuple[bytes, pd.Timestamp] | None:
    """The newer bulletin of the evening forecast for ``day``, whose ledger line is ``entry``: the copy the evening run kept.
    If that forecast had none, the six-hourly bulletin that was six hours old at 21:00 the evening before."""
    if "newer_bulletin_sha256" not in entry:
        run = known_at(day - DAY, evening.MADE_AT)
        return (text, run) if (text := bulletin_of(run)) is not None else None
    run = pd.Timestamp(entry["newer_bulletin_run"].removesuffix(" UTC"), tz="UTC")
    for row in reversed(evening_run._kept(f"bulletin/{run:%Y%m%d%H}", evening_run.home())):
        path = bronze.ROOT / row["path"]
        if row["sha256"] == entry["newer_bulletin_sha256"] and path.exists() and live.sha(text := path.read_bytes()) == row["sha256"]:
            return text, run
    return None


def newer_bulletin(day: pd.Timestamp, last_try: bool = False, trouble: list | None = None) -> tuple[bytes, pd.Timestamp] | None:
    """The bulletin of 04:00 on ``day``, if NOAA uploaded it by 06:00. Without it, the newest six-hourly bulletin that is six
    hours old at 06:00."""
    at = (day + pd.Timedelta(hours=today.MADE_AT)).tz_localize(EASTERN).tz_convert("UTC")
    fresh = evening_run.fresh_or_none(at, last_try, home(), trouble)
    if fresh is not None:
        return fresh
    run = known_at(day, today.MADE_AT)
    return (text, run) if (text := bulletin_of(run)) is not None else None


def bulletin_of(run: pd.Timestamp) -> bytes | None:
    """The bulletin started at ``run``: the copy the evening run kept, or the one kept here, or NOAA's, which is then kept here."""
    key = f"bulletin/{run:%Y%m%d%H}"
    for place in (evening_run.home(), home()):
        for row in reversed(evening_run._kept(key, place)):
            path = bronze.ROOT / row["path"]
            if path.exists() and live.sha(text := path.read_bytes()) == row["sha256"]:
                return text
    found = evening_run.from_noaa(run)
    if found is None:
        return None
    try:
        if bulletin.parse(found[0])["run"].iloc[0] != run:
            return None
    except (ValueError, KeyError):
        return None
    evening_run._keep(key, ".txt", *found, home())
    return found[0]


# --- forecast and record ------------------------------------------------------


def make(day: pd.Timestamp, last_try: bool = False) -> tuple[pd.DataFrame, dict]:
    """The same-day forecast for ``day`` and what it was made from. What could not be had is named, and counts as no news.
    At the last try nothing that goes wrong with the news may cost the forecast: it is named as missing, whatever it was."""
    found, official = evening_forecast(day), evening_run.saved_forecast(day)
    if found is None:
        raise NothingToBuildOn(f"no saved evening forecast for {day:%Y-%m-%d}")
    saved, entry = found
    x = evening_run.saved_inputs(day, official[1]) if official else None
    if x is None or list(x.index) != list(saved.index):
        raise NothingToBuildOn(f"the inputs of the forecast of 10:00 for {day:%Y-%m-%d} are not there")
    hours = saved.index
    local = hours.tz_convert(EASTERN).hour
    parts = {"evening_forecast_sha256": entry["forecast_sha256"], "morning_forecast_sha256": official[1]["forecast_sha256"], "morning_inputs_sha256": official[1]["inputs_sha256"]}
    missing, used, wrong = [], [], (requests.RequestException, ValueError, KeyError) if not last_try else Exception

    so_far, needed = float("nan"), int((local <= today.LAST_KNOWN).sum())  # four hours on the night the clocks go forward, six when they go back
    try:
        load, sha = load_of(day)
        known = load.reindex(hours).where(local <= today.LAST_KNOWN)
        miss, had = today.so_far(known.to_numpy(), levels(saved), local), int(known.notna().sum())
        parts |= {"load_sha256": sha, "load_hours": had}  # named only once it has been used, so that the line says what the forecast holds
        so_far = miss
        if had < needed:
            missing.append(f"today's load: {had} of {needed} hours")
        if had:
            used.append("today's load")
    except wrong as exc:
        missing.append(f"today's load: {type(exc).__name__}")

    late, before = float("nan"), evening_run.or_none(lambda: evening_forecast(day - DAY), last_try)
    if before is None:
        missing.append("yesterday's evening forecast")
    else:
        parts["yesterday_evening_forecast_sha256"] = before[1]["forecast_sha256"]
        try:
            load, sha = load_of(day - DAY)
            then = before[0].index
            hour = then.tz_convert(EASTERN).hour
            miss = today.late_yesterday(load.reindex(then).to_numpy(), levels(before[0]), hour)
            had = int(load.reindex(then)[hour >= today.LATE[0]].notna().sum())
            parts["yesterday_load_sha256"] = sha
            late = miss
            if had < LATE_HOURS:
                missing.append(f"yesterday's load: {had} of {LATE_HOURS} late hours")
            if had:
                used.append("late yesterday")
        except wrong as exc:
            missing.append(f"yesterday's load: {type(exc).__name__}")

    changed, trouble = None, []
    try:
        old, new = older_bulletin(day, entry), newer_bulletin(day, last_try, trouble)
        missing += [f"the bulletin of 04:00: {t}" for t in trouble]  # the six-hourly one was looked at in its place
        if old is None or new is None:
            missing.append("a newer bulletin")
        elif new[1] <= old[1]:  # the bulletin of 04:00 came too late, and the six-hourly one is the evening forecast's own
            missing.append("a bulletin newer than the evening forecast's")
        else:
            news = evening.change(evening.station_weather(bulletin.parse(new[0])), evening.station_weather(bulletin.parse(old[0])), day)
            parts |= {"older_bulletin_sha256": live.sha(old[0]), "newer_bulletin_sha256": live.sha(new[0]), "newer_bulletin_run": f"{new[1]:%Y-%m-%d %H:%M} UTC"}
            changed = news
            used.append("a newer bulletin")
    except wrong as exc:
        missing.append(f"a newer bulletin: {type(exc).__name__}")

    rows = local >= today.MADE_AT
    q = today.forecast(x[rows], levels(saved)[rows], changed, so_far, late)
    if not np.isfinite(q).all() or (np.diff(q, axis=1) < 0).any():
        raise ValueError("forecast is missing or its levels cross")
    table = pd.DataFrame({"local_hour": local[rows]} | {f"today_q{round(level * 100):02d}": column for level, column in zip(ls.LEVELS, q.T)}, index=hours[rows])
    return table.rename_axis("valid_time_utc"), parts | {"used": used, "missing": missing}


def save(table: pd.DataFrame, parts: dict, day: pd.Timestamp, made_at: pd.Timestamp) -> dict:
    """Write the forecast once. Draft first, then the ledger line, then the final name, each forced to disk."""
    final = file_of(f"{day:%Y-%m-%d}")
    final.parent.mkdir(parents=True, exist_ok=True)
    text = table.round(2).to_csv(lineterminator="\n").encode()
    lines = bronze.read_jsonl(ledger_path())
    entry = {"day": f"{day:%Y-%m-%d}", "made_at": made_at.isoformat(timespec="seconds"), **parts, "forecast_sha256": live.sha(text),
             "model_code_sha256": model_checksums(), "reading_code_sha256": evening_run.checksums(evening_run.READING),
             "run_code_sha256": live.sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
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
    """Make and save today's same-day forecast if it is not there yet. Returns the new ledger line."""
    with evening_run.only_one_run(home()):
        now = clock()
        day = now.tz_localize(None).normalize()
        finish_interrupted(f"{day:%Y-%m-%d}")
        if file_of(f"{day:%Y-%m-%d}").exists():
            return None
        if now.hour < today.MADE_AT:
            raise RuntimeError(f"not before 0{today.MADE_AT}:00: today's load up to 04:00 is not out yet")
        if now.hour >= TOO_LATE:
            raise RuntimeError(f"not from {TOO_LATE}:00: too much of today is over")
        table, parts = make(day, now.hour >= LAST_TRY)
        late = [m for m in parts["missing"] if m.startswith(("a newer bulletin", "today's load:", "yesterday's load:"))]
        if late and (now.hour < LAST_TRY or not parts["used"]):
            raise RuntimeError(f"not complete yet, the next run tries again: {', '.join(late)}")
        if not parts["used"]:
            raise RuntimeError(f"nothing new to go on, so no forecast is made: {', '.join(parts['missing'])}")
        made_at = clock()
        if made_at.hour >= TOO_LATE or made_at.tz_localize(None).normalize() != day:
            raise RuntimeError(f"not from {TOO_LATE}:00: too much of today is over")
        return save(table, parts, day, made_at)


def copy(folder: Path) -> tuple[int, list[str]]:
    """Bring a second copy of ``data/today`` up to date, as ``evening_run.copy`` does for the evening forecast."""
    return evening_run.copy(folder, home())
