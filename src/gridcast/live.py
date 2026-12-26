"""One real load forecast a day, saved before the day begins and never changed.

The model, its inputs and the benchmarks are the frozen ones that were scored on
2026. This module only brings the inputs up to date, using what was published by
10:00 New York time on the day before, and keeps the record:

- ``forecasts/YYYY-MM-DD.main.csv``  the forecast, written once
- ``forecasts/ledger.jsonl``    when it was made, from what, and its checksum;
                                each line also holds the checksum of the line before
- ``data/live/``                the exact inputs and monthly training tables

A run later in the day gives the same forecast as one at 10:00, because later
publications are ignored. A run after the day has begun is refused.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import requests

from gridcast import assimilation, load_inputs, load_models, load_score
from gridcast.ingestion import bronze, bulletin, nyiso, weather
from gridcast.panel import decision_time
from gridcast.timeutil import EASTERN

DAY = pd.Timedelta(days=1)
HISTORY_END = pd.Timestamp("2026-11-30")  # last day of the tables the frozen model was tested on
FIRST_TRAINING_DAY = pd.Timestamp("2023-02-01")
OUT, LIVE = bronze.ROOT / "forecasts", bronze.ROOT / "data" / "live"
# Each set is saved to its own file, so trouble in one never costs us another.
SETS: dict[str, dict[str, Callable]] = {
    "main": {
        "model": load_models.final,
        "benchmark": load_score.debiased_iso,
        "strong_rule": load_score.strong_iso,
        "iso": load_score.published_iso,
    },
    "filter": {"filter": assimilation.daily},
}
FROZEN_FILES = {
    "main": ["load_models/__init__.py", "load_models/linear.py", "load_models/trees.py", "load_models/weather.py", "load_inputs.py", "load_score.py", "baselines.py"],
    "filter": ["assimilation.py", "assimilation_posterior.json", "load_inputs.py", "load_score.py", "baselines.py"],
    # which hour is which, and when a value counts as published: a change here would change what the models see
    "timing": ["panel.py", "timeutil.py"],
    # not frozen: repairs are allowed if they are noted, and every ledger line shows which version ran
    "download": ["live.py", "ingestion/bronze.py", "ingestion/bulletin.py", "ingestion/nyiso.py", "ingestion/weather.py"],
}


def now() -> pd.Timestamp:
    return pd.Timestamp.now(EASTERN)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def code_checksums(name: str) -> dict[str, str]:
    """Line endings are normalised so that a checkout on another system still matches."""
    here = Path(__file__).resolve().parent
    return {f: sha((here / f).read_bytes().replace(b"\r\n", b"\n")) for f in FROZEN_FILES[name]}


def lock_file() -> bytes:
    """The exact package versions this project is run with, line endings normalised. Empty if it is lost: that must not cost a day."""
    path = bronze.ROOT / "requirements-lock.txt"
    return path.read_bytes().replace(b"\r\n", b"\n") if path.exists() else b""


def unlike_lock() -> dict[str, str | None]:
    """Packages installed here in another version than the lock file names, or not at all."""
    out = {}
    for name, wanted in (line.split("==") for line in lock_file().decode().splitlines() if "==" in line):
        try:
            found = version(name)
        except PackageNotFoundError:
            found = None
        if found != wanted:
            out[name] = found
    return out


# --- bring the inputs up to date ----------------------------------------------


def _csv(url: str) -> requests.Response:
    """Error pages can come with status 200: refuse to store anything that is not one of NYISO's CSVs."""
    r = bronze.get(url)
    if not r.content.startswith(b'"') or b"\n" not in r.content:
        raise requests.RequestException(f"not a CSV: {url}")
    return r


def _written(row: dict) -> pd.Timestamp:
    """When NYISO last wrote the stored file, New York wall-clock time."""
    return pd.to_datetime(row["last_modified"], utc=True).tz_convert(EASTERN).tz_localize(None)


def _daily_files(report: str, first: pd.Timestamp, last: pd.Timestamp, last_try: bool = False) -> pd.DataFrame:
    """Every daily file dated first..last: the site's own daily CSV, else the monthly zip, else the portal.

    A load file fetched while its day was still running is only good enough for
    the last day. If the monthly zip cannot be fetched, the one on disk is used.
    If a day still cannot be had because a server is down, this raises unless it
    is the last try. ``attrs["absent"]`` lists the days it had to leave out.
    """
    folder, stem = nyiso.REPORTS[report]
    dates, down = pd.date_range(first, last), []

    def whole(row: dict | None, date: pd.Timestamp) -> bool:
        return row is not None and (report == "load_forecast" or date == last or _written(row) >= date + DAY)

    def daily(date: pd.Timestamp) -> dict | None:
        key = f"daily/{report}/{date:%Y%m%d}"
        row = bronze.latest(nyiso.SOURCE, key)
        if whole(row, date) and date < last - 4 * DAY:
            return row  # settled
        try:
            row = bronze.store(nyiso.SOURCE, key, ".csv", _csv(f"{nyiso.BASE}/{folder}/{date:%Y%m%d}{stem}.csv"))
        except requests.RequestException as exc:  # offline after ten days or so, or the site is down
            if not _is_404(exc):
                down.append(date)
        return row if whole(row, date) else None

    with ThreadPoolExecutor(4) as pool:
        rows = dict(zip(dates, pool.map(daily, dates)))
    parts = [_as_posted(report, d) if report == "load_forecast" else nyiso.parse_month(report, r) for d, r in rows.items() if r]
    absent = [d for d, r in rows.items() if r is None]
    for month in sorted({f"{d:%Y%m}" for d in absent}):
        try:
            row = nyiso.fetch_month(report, month, refresh=True)
        except requests.RequestException as exc:
            if not _is_404(exc):
                down.extend(d for d in absent if f"{d:%Y%m}" == month)
            row = bronze.latest(nyiso.SOURCE, f"{report}/{month}")
            if row is None:
                continue
        zipped = nyiso.parse_month(report, row)
        zipped = zipped[zipped["file_date"].isin(absent)]
        if report == "load":  # the zip can hold a day that is still being filled
            zipped = zipped[(zipped["file_mtime"] >= zipped["file_date"] + DAY) | (zipped["file_date"] == last)]
        parts.append(zipped)
        absent = [d for d in absent if d not in set(zipped["file_date"])]
    for date in list(absent):
        row = _portal_day(report, date)
        if whole(row, date):
            parts.append(nyiso.parse_month(report, row))
            absent.remove(date)
    if not last_try and set(absent) & set(down):
        raise requests.ConnectionError(f"{report}: server down, still without {len(absent)} day(s)")
    out = pd.concat(parts, ignore_index=True)
    out.attrs["absent"] = sorted(absent)
    return out


def _is_404(exc: Exception) -> bool:
    response = getattr(exc, "response", None)
    return response is not None and response.status_code == 404


def _portal_day(report: str, date: pd.Timestamp) -> dict | None:
    """The same daily file from the portal; asked again if the stored copy was made during the day."""
    key, day = f"portal/{report}/{date:%Y%m%d}", f"{date:%Y-%m-%d}"
    try:
        listing = bronze.get(nyiso.PORTAL_LIST, {"postingName": nyiso.PORTAL_NAMES[report], "formats": "CSV", "startDate": day, "endDate": day}).json()
        urls = [p["fileUrl"] for p in listing if p["fileDate"] == day and p["fileUrl"].startswith(nyiso.PORTAL_FILES)]
        return bronze.store(nyiso.SOURCE, key, ".csv", _csv(urls[0])) if urls else None
    except (requests.RequestException, ValueError):
        return bronze.latest(nyiso.SOURCE, key)


def _as_posted(report: str, date: pd.Timestamp) -> pd.DataFrame:
    """The version that was out at 10:00 on the day before the file's date, if we have one, else the newest.

    NYISO rarely rewrites a forecast file later in the day; the run must not notice.
    """
    return nyiso.parse_month(report, _posted_row(bronze.read_manifest(nyiso.SOURCE), report, date))


def _posted_row(manifest: list[dict], report: str, date: pd.Timestamp) -> dict | None:
    rows = [r for r in manifest if r["key"] == f"daily/{report}/{date:%Y%m%d}"]
    in_time = [r for r in rows if _written(r) <= date - DAY + pd.Timedelta(hours=10)]
    return max(in_time or rows, key=_written, default=None)


def _portal_files(report: str, first: pd.Timestamp, last: pd.Timestamp, offline: bool = False) -> list[tuple[pd.Timestamp, pd.Timestamp, pd.DataFrame]]:
    """(file date, posting time in New York, rows) for every portal file dated first..last.

    The posting time is the one seen at the first download, so a later re-upload
    of old files cannot make them look late. Offline, what is on disk is used.
    """
    prefix = f"portal/{report}/"
    have = {pd.Timestamp(r["key"][len(prefix) :]): r for r in bronze.read_manifest(nyiso.SOURCE) if r["key"].startswith(prefix)}
    if not offline:
        query = {"postingName": nyiso.PORTAL_NAMES[report], "formats": "CSV", "startDate": f"{first:%Y-%m-%d}", "endDate": f"{last:%Y-%m-%d}"}
        todo = {pd.Timestamp(p["fileDate"]): p["fileUrl"] for p in bronze.get(nyiso.PORTAL_LIST, query).json()}
        if any(not u.startswith(nyiso.PORTAL_FILES) for u in todo.values()):
            raise ValueError("unexpected file host")
        new = [d for d in todo if d not in have]
        with ThreadPoolExecutor(4) as pool:
            have |= dict(zip(new, pool.map(lambda d: bronze.store(nyiso.SOURCE, f"{prefix}{d:%Y%m%d}", ".csv", _csv(todo[d])), new)))
    return [(d, _written(have[d]), pd.read_csv(bronze.ROOT / have[d]["path"])) for d in sorted(have) if first <= d <= last]


def _iso_weather(first, last, offline=False) -> pd.DataFrame:
    parts = []
    for date, posted, raw in _portal_files("iso_weather", first, last, offline):
        raw = raw[raw["Station ID"].isin(load_inputs.SITES)]
        f = pd.DataFrame({"site": raw["Station ID"], "date": pd.to_datetime(raw["Vintage Date"]), "kind": raw["Vintage"].str.lower()})
        for name, column in zip(load_inputs.WX, ["Max Temp", "Min Temp", "Max Wet Bulb", "Min Wet Bulb"]):
            f[name] = (raw[column] - 32) * 5 / 9
        parts.append(f.assign(file_date=date, posted=posted))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _solar(first, last, offline=False) -> pd.DataFrame:
    parts = []
    for date, posted, raw in _portal_files("solar_forecast", first, last, offline):
        raw = raw[raw["Zone Name"] == "N.Y.C."]
        offset = pd.to_timedelta(raw["Time Zone"].map({"EST": 5, "EDT": 4}), unit="h")
        f = pd.DataFrame({"valid_time": (pd.to_datetime(raw["Time Stamp"]) + offset).dt.tz_localize("UTC"), "solar": raw["MW Value"]})
        parts.append(f.assign(file_date=date, posted=posted))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _blend(first: pd.Timestamp, last: pd.Timestamp, offline: bool = False) -> pd.DataFrame:
    """National Weather Service blend for local days first..last at the three sites, from NOAA's own bulletins."""
    days = pd.date_range(first, last)

    def one(day: pd.Timestamp) -> list[dict]:
        """The 00 UTC bulletin of the day before, and older ones only if it is missing or was late."""
        rows, run = [], (day - DAY).tz_localize("UTC")
        for back in range(8):
            cycle = run - back * pd.Timedelta(hours=6)
            try:
                row = bronze.latest(weather.SOURCE, f"nbm_text/{cycle:%Y%m%d%H}") if offline else bulletin.fetch(cycle)
            except (ValueError, KeyError):  # unreadable: use the one before
                row = None
            if row:
                rows.append(row)
                if bulletin.uploaded(row) <= weather.decision_time(day):
                    break
        return rows

    with ThreadPoolExecutor(4) as pool:
        rows = {r["key"]: r for found in pool.map(one, days) for r in found}
    native, uploads = [], {}
    for row in rows.values():
        table = bulletin.parse((bronze.ROOT / row["path"]).read_bytes()).assign(sha=row["sha256"])
        native.append(table)
        uploads[table["run"].iloc[0]] = bulletin.uploaded(row)
    native = pd.concat(native, ignore_index=True)
    parts = [
        weather.nbm_day_ahead(native[native["station"] == "K" + site].drop(columns="station"), days, uploads).assign(site=site)
        for site in load_inputs.SITES
    ]
    keep = ["site", "local_day", "valid_time", "available_at", "temperature_2m", "dew_point_2m", "cloud_cover", "wind_speed_10m"]
    return pd.concat(parts, ignore_index=True)[keep]


def inputs(day: pd.Timestamp, history_end: pd.Timestamp = HISTORY_END, last_try: bool = False) -> pd.DataFrame:
    """All model inputs up to and including ``day``, as known at 10:00 the day before.

    A failed download raises, so that the run can be repeated later in the day.
    On the last try a source that is down is used as far as it is on disk.
    """
    p, tables = load_inputs.load_silver()
    first, eve = history_end + DAY, day - DAY
    p = p.loc[p["local_day"] <= history_end, ["load", "local_day", "local_hour", "decision_time"]]
    old = {
        "iso_files": tables["iso_files"][tables["iso_files"]["file_date"] <= history_end],
        "iso_weather": tables["iso_weather"][tables["iso_weather"]["file_date"] < history_end],
        "solar": tables["solar"][tables["solar"]["file_date"] <= history_end],
        "blend": tables["blend"][tables["blend"]["local_day"] <= history_end],
    }
    load = _daily_files("load", first, eve, last_try)
    holes = [f"load of {d:%Y-%m-%d}" for d in load.attrs["absent"] if d < eve]  # gaps() watches the newest files
    load = load[load["zone"] == "N.Y.C."].drop_duplicates("valid_time", keep="first").set_index("valid_time")["value"]
    iso = _daily_files("load_forecast", first, day, last_try)
    holes += [f"ISO forecast of {d:%Y-%m-%d}" for d in iso.attrs["absent"] if d < day]
    new = {"iso_files": iso[iso["zone"].isin(["N.Y.C.", "NYISO"])][list(old["iso_files"])]}
    sources = {
        "iso_weather": lambda **k: _iso_weather(history_end, eve, **k),
        "solar": lambda **k: _solar(first, day, **k),
        "blend": lambda **k: _blend(first, day, **k),
    }
    failed = []
    for name, fetch in sources.items():
        try:
            new[name] = fetch()
        except Exception as exc:  # the server is down, or a file has a new layout
            if not last_try:
                raise
            failed.append(f"{name}: {type(exc).__name__}")
            try:
                new[name] = fetch(offline=True)
            except Exception:  # what is on disk cannot be read either: the models can do without this source
                new[name] = pd.DataFrame()
    hours = pd.date_range(first.tz_localize(EASTERN), (day + DAY).tz_localize(EASTERN), freq="h", inclusive="left").tz_convert("UTC")
    local = hours.tz_convert(EASTERN)
    q = pd.DataFrame({"load": load.reindex(hours).to_numpy(), "local_day": pd.to_datetime(local.strftime("%Y-%m-%d")), "local_hour": local.hour}, index=hours)
    q["decision_time"] = decision_time(q["local_day"]).to_numpy()
    q["decision_time"] = q["decision_time"].dt.tz_localize("UTC")
    q.loc[hours + pd.Timedelta(hours=2) > weather.decision_time(day), "load"] = np.nan  # not published by 10:00
    joined = {k: pd.concat([old[k], new[k]], ignore_index=True) if len(new[k]) else old[k] for k in old}
    x = load_inputs.build(pd.concat([p, q]).rename_axis("valid_time"), joined)
    today = new["iso_files"][new["iso_files"]["local_time"].dt.normalize() == day]
    in_time = today[today["file_mtime"] <= eve + pd.Timedelta(hours=10)]
    x.attrs["iso_edition"], x.attrs["failed_downloads"], x.attrs["holes"] = str(in_time["file_date"].max())[:10], failed, holes
    return x


def source_times(day: pd.Timestamp) -> dict[str, dict]:
    """For the newest file of each source: when its publisher wrote it and when it was first fetched here, both in UTC.

    The load file is rewritten every hour. Only its hours published by 10:00 are read, even if the file is newer.
    """
    manifest, eve = bronze.read_manifest(nyiso.SOURCE), day - DAY
    last = {r["key"]: r for r in manifest}
    blend = {r["key"]: r for r in bronze.read_manifest(weather.SOURCE)}
    runs = [blend.get(f"nbm_text/{eve - back * pd.Timedelta(hours=6):%Y%m%d%H}") for back in range(8)]
    rows = {
        "load": last.get(f"daily/load/{eve:%Y%m%d}") or last.get(f"portal/load/{eve:%Y%m%d}") or last.get(f"load/{eve:%Y%m}"),
        "ISO load forecast": _posted_row(manifest, "load_forecast", day) or last.get(f"portal/load_forecast/{day:%Y%m%d}") or last.get(f"load_forecast/{day:%Y%m}"),
        "NYISO weather forecast": last.get(f"portal/iso_weather/{eve:%Y%m%d}"),
        "solar forecast": last.get(f"portal/solar_forecast/{day:%Y%m%d}"),
        "National Weather Service blend": next((r for r in runs if r and bulletin.uploaded(r) <= weather.decision_time(day)), None),
    }
    utc = lambda text: pd.to_datetime(text, utc=True).isoformat(timespec="seconds")  # noqa: E731
    return {name: {"published": utc(r["last_modified"]), "retrieved": utc(r["retrieved_at"])} if r else None for name, r in rows.items()}


def gaps(x: pd.DataFrame, day: pd.Timestamp) -> list[str]:
    """Which inputs for ``day`` are not there (yet)."""
    row = x[x["local_day"] == day]
    eve = x[(x["local_day"] == day - DAY) & (x["local_hour"] <= 8)]
    checks = {
        "ISO load forecast": row["iso"].notna().all(),
        "newest ISO edition": x.attrs.get("iso_edition") == f"{day:%Y-%m-%d}",
        "load up to 08:00": eve["load"].notna().all(),
        "load of the past week": x.loc[x["local_day"].between(day - 9 * DAY, day - 2 * DAY), "load"].notna().all(),
        "NYISO weather forecast": row["nyiso_tmax"].notna().all(),
        "solar forecast": row["solar"].notna().all(),
        "National Weather Service blend": row["temp"].notna().all(),
    }
    return [name for name, fine in checks.items() if not fine]


# --- forecast and record ------------------------------------------------------


def training_table(x: pd.DataFrame, day: pd.Timestamp, folder: Path = None) -> pd.DataFrame:
    """The month's training rows, fixed the first time a day of that month is forecast."""
    path = (folder or LIVE) / f"train_{day:%Y-%m}.parquet"
    if not path.exists():
        start = day.replace(day=1)
        rows = (x["local_day"] >= FIRST_TRAINING_DAY) & (x["local_day"] < start - 2 * DAY) & load_score.usable(x)
        path.parent.mkdir(parents=True, exist_ok=True)
        _write(path.with_suffix(".part"), x[rows].to_parquet())  # forced to disk: an empty table would stop every later run
        os.replace(path.with_suffix(".part"), path)
    return pd.read_parquet(path)


def forecast(x: pd.DataFrame, day: pd.Timestamp, models: dict[str, Callable], folder: Path = None) -> pd.DataFrame:
    """Quantiles of every method for the hours of ``day``."""
    train, now_rows = training_table(x, day, folder), x[x["local_day"] == day]
    xt, yt, rows = train.drop(columns="load"), train["load"], now_rows.drop(columns="load")
    out = pd.DataFrame({"local_hour": rows["local_hour"], "iso_forecast": rows["iso"]}, index=rows.index)
    for name, fit_predict in models.items():
        if fit_predict is assimilation.daily:  # no refit: it carries its state forward through every past day
            q = np.asarray(fit_predict(x[x["local_day"] >= FIRST_TRAINING_DAY], day), dtype=float)
        else:
            q = np.asarray(fit_predict(xt.copy(), yt.copy(), rows.copy()), dtype=float)
        if not np.isfinite(q).all() or (np.diff(q, axis=1) < 0).any():
            raise ValueError(f"{name}: forecast is missing or its levels cross")
        for level, column in zip(load_score.LEVELS, q.T):
            out[f"{name}_q{round(level * 100):02d}"] = column
    return out.rename_axis("valid_time_utc")


def ledger() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(OUT / "ledger.jsonl")]


def file_of(day: str, name: str) -> Path:
    return OUT / f"{day}.{name}.csv"


def _write(path: Path, data: bytes) -> None:
    with path.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def save(table: pd.DataFrame, name: str, x: pd.DataFrame, day: pd.Timestamp, made_at: pd.Timestamp, missing: list[str]) -> dict:
    """Write the forecast once. Draft first, then the ledger line, then the final name, each forced to disk."""
    OUT.mkdir(exist_ok=True)
    (LIVE / "inputs").mkdir(parents=True, exist_ok=True)
    final, training = file_of(f"{day:%Y-%m-%d}", name), LIVE / f"train_{day:%Y-%m}.parquet"
    # With the month's training table, these rows are everything the forecast was made from. They go back to the
    # end of the fixed history because the filter reads every day since then, as NYISO shows it today.
    snapshot = LIVE / "inputs" / f"{day:%Y-%m-%d}.{name}.parquet"
    _write(snapshot, x[x["local_day"] >= HISTORY_END - DAY].to_parquet())  # on disk before the ledger names its checksum
    text = table.round(2).to_csv(lineterminator="\n").encode()
    lines, frozen = bronze.read_jsonl(OUT / "ledger.jsonl"), json.loads((OUT / "frozen.json").read_text())
    try:
        packages = {"lock_sha256": sha(lock_file()), "unlike_lock": unlike_lock()}
    except Exception as exc:  # a list that cannot be read is worth a note, not a day
        packages = {"lock_sha256": "", "unlike_lock": {"error": type(exc).__name__}}
    entry = {
        "day": f"{day:%Y-%m-%d}",
        "set": name,
        "made_at": made_at.isoformat(timespec="seconds"),
        "by_10am": bool(made_at <= weather.decision_time(day)),
        "missing_inputs": missing,
        "sources": x.attrs.get("sources"),
        "methods": sorted({c.rsplit("_q", 1)[0] for c in table if "_q" in c}),
        "frozen_code": all(code_checksums(s) == frozen.get(s) for s in (name, "timing")),
        "model_code_sha256": sha(json.dumps(code_checksums(name), sort_keys=True).encode()),
        "timing_code_sha256": sha(json.dumps(code_checksums("timing"), sort_keys=True).encode()),
        "download_code_sha256": sha(json.dumps(code_checksums("download"), sort_keys=True).encode()),
        "forecast_sha256": sha(text),
        "inputs_sha256": sha(snapshot.read_bytes()),
        "training_sha256": sha(training.read_bytes()),
        "versions": {p: version(p) for p in ("numpy", "pandas", "scipy", "lightgbm")} | {"python": platform.python_version()},
        **packages,
        "system": f"{platform.system()} {platform.machine()}",
        "previous_line_sha256": sha(lines[-1][0]) if lines else None,
    }
    draft = final.with_suffix(".csv.part")
    draft.unlink(missing_ok=True)  # after a crash on Linux an old draft can be the finished file under a second name
    _write(draft, text)
    bronze.append_jsonl(OUT / "ledger.jsonl", entry)
    _name_once(draft, final)
    return entry


def _name_once(draft: Path, final: Path) -> None:
    """Give a draft its final name. Fails if a file of that name exists: a saved forecast is never replaced."""
    if os.name == "nt":
        os.rename(draft, final)
        return
    os.link(draft, final)  # elsewhere os.rename would replace the file without a word
    os.unlink(draft)
    folder = os.open(final.parent, os.O_RDONLY)  # there a new name survives a power cut only once its folder is on disk too
    try:
        os.fsync(folder)
    finally:
        os.close(folder)


def finish_interrupted() -> None:
    """Complete a save that stopped between the ledger line and the final name."""
    for entry in ledger():
        final = file_of(entry["day"], entry["set"])
        draft = final.with_suffix(".csv.part")
        if not final.exists() and draft.exists() and sha(draft.read_bytes()) == entry["forecast_sha256"]:
            _name_once(draft, final)
        elif final.exists() and draft.exists() and os.path.samefile(draft, final):
            os.unlink(draft)  # the second name that a crash left


def _locks() -> tuple[Callable, Callable]:
    """Take a lock on an open file without waiting, and let go of it. Loaded here because each system has its own module."""
    if os.name == "nt":
        import msvcrt

        return lambda f: msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1), lambda f: msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    import fcntl

    return lambda f: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB), lambda f: fcntl.flock(f, fcntl.LOCK_UN)


@contextmanager
def only_one_run():
    """Two runs at once could both write. The system frees the lock when a run ends, however it ends."""
    take, let_go = _locks()
    LIVE.mkdir(parents=True, exist_ok=True)
    with (LIVE / "run.lock").open("a+b") as f:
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


def run(day: pd.Timestamp | None = None, wait: bool = True, clock: Callable[[], pd.Timestamp] = now) -> list[dict]:
    """Make and save tomorrow's forecasts that are not there yet. Returns the new ledger entries.

    Before 10:00 it waits for files that are not out yet. If a download fails it
    raises, and the next scheduled run tries again; from 20:00 it makes do.
    """
    with only_one_run():
        return _run(day, wait, clock)


def _run(day: pd.Timestamp | None, wait: bool, clock: Callable[[], pd.Timestamp]) -> list[dict]:
    day = day or clock().tz_localize(None).normalize() + DAY
    finish_interrupted()
    todo = [name for name in SETS if not file_of(f"{day:%Y-%m-%d}", name).exists()]
    if not todo:
        return []
    while True:
        x = inputs(day, last_try=clock().hour >= 20)
        missing = gaps(x, day) + x.attrs["failed_downloads"]
        if not missing or not wait or clock() >= weather.decision_time(day):
            break
        time.sleep(120)  # before 10:00 a late file may still arrive
    missing = missing + x.attrs.get("holes", [])  # worth recording, but no reason to wait
    try:
        x.attrs["sources"] = source_times(day)
    except Exception as exc:  # a note for the record, never worth losing a day for
        x.attrs["sources"] = {"error": repr(exc)}
    if "ISO load forecast" in missing:
        raise RuntimeError(f"no ISO load forecast for {day:%Y-%m-%d}: nothing to build on")
    done, problems = [], []
    for name in todo:
        try:
            table, made_at = forecast(x, day, SETS[name]), clock()
            if made_at >= day.tz_localize(EASTERN):
                raise RuntimeError(f"{day:%Y-%m-%d} has already begun: a forecast now would not count")
            done.append(save(table, name, x, day, made_at, missing))
        except Exception as exc:  # the other sets still deserve their chance
            problems.append((name, exc))
    if problems:
        raise RuntimeError("; ".join(f"{name}: {exc!r}" for name, exc in problems)) from problems[0][1]
    return done
