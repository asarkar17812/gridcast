"""Make and keep the noon forecast (noon.py): one a day, from 12:00, for the hours from 13:00 on, saved once and never changed.

It has its own folder, list, lock, log and ledger, all under ``data/noon``, and writes nowhere else. It reads this morning's
forecast, last evening's for the hours before 06:00, and NYISO's load file for today. This morning's forecast is the combined one
(combined_run.py), or the frozen model's (today_run.py) on a day without it, and the ledger line says which. Nothing that makes another
forecast imports this module, so trouble here cannot reach them.

- ``data/noon/forecasts/YYYY-MM-DD.csv``  the forecast for the hours from 13:00, written once
- ``data/noon/ledger.jsonl``              when it was made, from what, and its checksum; each line holds the checksum of the one before
- ``data/noon/load``                      NYISO's load files as they were fetched, by checksum

Only today's hours up to 10:00 are used, whenever the run takes place. A run before 12:00 or from 16:00 is refused. Before 12:40 a
run that lacks one of these hours, or does not believe one, saves nothing, so that the next one can fetch the file again. From
12:40 it saves with what it has and names what was missing. If fewer than three of the five hours from 06:00 to 10:00 have a reading that is
believed, it saves nothing at any hour: the meter or the file is in trouble then, and what the night says is in the forecast of 06:00
already.
"""
from __future__ import annotations

import platform
from importlib.metadata import version
from pathlib import Path
from types import ModuleType
from typing import Callable

import numpy as np
import pandas as pd
import requests

from gridcast import evening_run, live, noon, today_run
from gridcast import load_score as ls
from gridcast.evening_run import NothingToBuildOn
from gridcast.ingestion import bronze
from gridcast.timeutil import EASTERN

MODEL = ("noon.py", "noon.json")  # a forecast counts only if these are the files its page names
LAST_TRY = pd.Timedelta(hours=12, minutes=40)  # from this time of day a run no longer waits for what is missing
TOO_LATE = 16  # from this hour none is made
COMBINED, FROZEN = "combined", "frozen"  # the forecast of 06:00 it started from, and the numbers in noon.json that go with it
ENOUGH = 3  # of the five hours from 06:00 to 10:00, this many need a reading that is believed


def home() -> Path:
    return bronze.ROOT / "data" / "noon"


def file_of(day: str) -> Path:
    return home() / "forecasts" / f"{day}.csv"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def ledger() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


def model_checksums() -> dict[str, str]:
    return evening_run.checksums(MODEL)


# --- read from the forecasts of 06:00, and only read ----------------------------


def morning_forecast(day: pd.Timestamp) -> tuple[pd.DataFrame, dict] | None:
    """The frozen model's forecast of 06:00 for ``day`` and its ledger line, if the file is the one a line names."""
    path = today_run.file_of(f"{day:%Y-%m-%d}")
    if not path.exists():
        return None
    sha = live.sha(path.read_bytes())
    for entry in today_run.ledger():
        if entry["day"] == f"{day:%Y-%m-%d}" and entry["forecast_sha256"] == sha:
            return pd.read_csv(path, index_col=0, parse_dates=True), entry
    return None


def levels(saved: pd.DataFrame, prefix: str) -> pd.DataFrame:
    return saved[[f"{prefix}_q{round(level * 100):02d}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1).astype(float)


def _combined() -> ModuleType:
    """combined_run, imported only when it is needed: a fault in its files may cost the better start, but not the noon forecast."""
    from gridcast import combined_run

    return combined_run


def files(model: str, day: str) -> tuple[tuple[Path, str], tuple[Path, str]]:
    """The file of 06:00 and that of the evening before, each with what its columns' names begin with. Both may be missing."""
    if model == COMBINED:
        theirs = _combined()
        return (theirs.file_of(day, theirs.SIX), "combined"), (theirs.file_of(day, theirs.EVENING), "combined")
    return (today_run.file_of(day), "today"), (evening_run.file_of(day), "evening")


def beginning(day: pd.Timestamp, last_try: bool = False) -> tuple[str, pd.DataFrame, dict, str] | None:
    """Which forecast of 06:00 there is for ``day``, its levels, its ledger line, and why it is not the combined one, which comes first.
    Before the last try trouble in reading that one goes on, so that a file another program holds for a moment does not bring in the
    frozen one."""
    try:
        found = _combined().saved(day, _combined().SIX)
        why = "" if found is not None else "its file is not one that its ledger names" if files(COMBINED, f"{day:%Y-%m-%d}")[0][0].exists() else "none was saved"
    except Exception as exc:
        if not last_try:
            raise
        found, why = None, f"it could not be read: {type(exc).__name__}"
    if found is not None:
        return COMBINED, levels(found[0], "combined"), found[1], why
    found = morning_forecast(day)
    return None if found is None else (FROZEN, levels(found[0], "today"), found[1], why)


def night_before(day: pd.Timestamp, model: str, entry: dict, hours: pd.DatetimeIndex) -> pd.DataFrame | None:
    """Last evening's forecast for the hours of ``day`` before ``hours``: the one that the forecast of 06:00 started from."""
    found = _combined().saved(day, _combined().EVENING) if model == COMBINED else today_run.evening_forecast(day)
    if found is None or found[1]["forecast_sha256"] != entry.get("evening_forecast_sha256"):
        return None
    return levels(found[0][found[0].index < hours[0]], "combined" if model == COMBINED else "evening")


def load_of(day: pd.Timestamp) -> tuple[pd.Series, str]:
    """New York City's hourly load in NYISO's file for ``day`` as it is now, and the checksum of the copy kept here."""
    reply = evening_run.load_file(day)
    row = evening_run._keep(f"load/{day:%Y%m%d}", ".csv", reply.content, reply.url, reply.headers.get("Last-Modified") or reply.headers.get("Date"), home())
    return evening_run.city_load(row), row["sha256"]


# --- forecast and record --------------------------------------------------------


def from_load(model: str, saved: pd.DataFrame, night: pd.DataFrame | None, load: pd.Series) -> tuple[pd.DataFrame, np.ndarray, int | None]:
    """The noon forecast from the levels of the forecast of 06:00, last evening's for the hours before it, and today's load; the eleven
    misses that were known; and the hour whose reading was not believed, if any. ``model`` says whose forecasts they are."""
    numbers, both = noon.NUMBERS[model], saved if night is None else pd.concat([night, saved])
    q, local = both.to_numpy(), both.index.tz_convert(EASTERN).hour.to_numpy()
    miss = noon.misses(load.reindex(both.index).to_numpy(), q, local)
    whole, wrong = noon.believed(miss, numbers["largest jumps"])
    rows = local >= noon.FIRST_HOUR
    return pd.DataFrame(noon.forecast(q[rows], local[rows], noon.known(whole), numbers), index=both.index[rows], columns=ls.LEVELS), miss, wrong


def make(day: pd.Timestamp, last_try: bool = False) -> tuple[pd.DataFrame, dict]:
    """The noon forecast for ``day`` and what it was made from. At the last try trouble with last evening's forecast may not cost it."""
    found = beginning(day, last_try)
    if found is None:
        raise NothingToBuildOn(f"no saved forecast of 06:00 for {day:%Y-%m-%d}")
    model, saved, entry, why = found
    parts, missing = {"starts_from": model} | ({"why_not_the_combined": why} if why else {}) | {"morning_forecast_sha256": entry["forecast_sha256"]}, []
    night = evening_run.or_none(lambda: night_before(day, model, entry, saved.index), last_try)
    if night is None:
        missing.append("last evening's forecast")
    else:
        parts["evening_forecast_sha256"] = entry["evening_forecast_sha256"]
    try:
        load, sha = load_of(day)
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise RuntimeError(f"today's load: {type(exc).__name__}, the next run tries again") from exc
    q, miss, wrong = from_load(model, saved, night, load)
    there = np.isfinite(miss)
    good = [h for h in range(6, noon.LAST_KNOWN + 1) if there[h] and h != wrong]
    if len(good) < ENOUGH:  # a meter that is stuck for hours can make the one good reading after it look wrong
        raise RuntimeError(f"only {len(good)} of the hours from 06:00 to 10:00 have a load that counts, the next run tries again")
    first = 0 if night is not None else 6
    needed = {int(h) for h in (saved.index if night is None else night.index.append(saved.index)).tz_convert(EASTERN).hour if first <= h <= noon.LAST_KNOWN}  # ten on the night the clocks go forward
    missing += [f"the load of {h:02d}:00" for h in sorted(needed) if not there[h]]
    if wrong is not None:
        missing.append(f"the load of {wrong:02d}:00, not believed")
    if not np.isfinite(q.to_numpy()).all() or (np.diff(q.to_numpy(), axis=1) < 0).any():
        raise ValueError("forecast is missing or its levels cross")
    table = pd.DataFrame({"local_hour": q.index.tz_convert(EASTERN).hour} | {f"noon_q{round(level * 100):02d}": q[level].to_numpy() for level in ls.LEVELS}, index=q.index)
    return table.rename_axis("valid_time_utc"), parts | {"load_sha256": sha, "load_hours": int(there.sum()), "missing": missing}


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
    """Make and save today's noon forecast if it is not there yet. Returns the new ledger line."""
    with evening_run.only_one_run(home()):
        now = clock()
        day = now.tz_localize(None).normalize()
        finish_interrupted(f"{day:%Y-%m-%d}")
        if file_of(f"{day:%Y-%m-%d}").exists():
            return None
        if now.hour < noon.MADE_AT:
            raise RuntimeError(f"not before {noon.MADE_AT}:00: today's load up to 10:00 is not out yet")
        if now.hour >= TOO_LATE:
            raise RuntimeError(f"not from {TOO_LATE}:00: too much of today is over")
        last_try = now.tz_localize(None) - day >= LAST_TRY
        table, parts = make(day, last_try)
        if parts["missing"] and not last_try:
            raise RuntimeError(f"not complete yet, the next run tries again: {', '.join(parts['missing'])}")
        made_at = clock()
        if made_at.hour >= TOO_LATE or made_at.tz_localize(None).normalize() != day:
            raise RuntimeError(f"not from {TOO_LATE}:00: too much of today is over")
        return save(table, parts, day, made_at)


def copy(folder: Path) -> tuple[int, list[str]]:
    """Bring a second copy of ``data/noon`` up to date, as ``evening_run.copy`` does for the evening forecast."""
    return evening_run.copy(folder, home())
