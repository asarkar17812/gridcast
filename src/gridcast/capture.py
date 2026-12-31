"""Keep the first version of the NYISO files that the daily forecast does not save.

NYISO takes a daily file offline after about ten days, and its archive then holds only the newest version.
A version that was replaced cannot be had again. The daily forecast keeps its own four files (load, load
forecast, weather, rooftop solar). This keeps the others, for work on prices:

- ``data/bronze/nyiso_first/<report>/<day>/<checksum>.csv``  each version as NYISO posted it, written once
- ``data/bronze/nyiso_first/manifest.jsonl``                 the list, oldest first. A day's first line is its first
                                                             version; a later line is a revision. ``last_modified`` is
                                                             NYISO's own time: if it is long after the day, the file
                                                             had been revised before it was first fetched here

A file that grows during its day is fetched once the day is over. None of this touches the daily forecast: it has
its own folder, list, lock and log, and nothing that makes a forecast imports this module.
"""
from __future__ import annotations

import shutil
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

import pandas as pd
import requests

from gridcast import live, second_copy
from gridcast.ingestion import bronze, nyiso

SOURCE = "nyiso_first"
POSTED_BEFORE = ("dam_lbmp",)  # whole at once, on the day before
GROWING = ("rt_lbmp", "rt_lbmp_5min", "load_5min", "rt_reserves", "events")
PORTAL_ONLY = ("lookahead",)
FIRST_COLUMN = (b"Time Stamp,", b"Timestamp,", b"RTC Execution Time,")
DAY = pd.Timedelta(days=1)
ONLINE = 10  # days for which NYISO shows a daily file
WAIT = 7  # days without a copy before anyone is told: time enough for the runs in between, and some left to act
ROOM = 5 * 10**9  # bytes that are left alone: the forecast is saved on the same disk


def home() -> Path:
    return bronze.BRONZE / SOURCE


@contextmanager
def only_one_run():
    """As ``live.only_one_run``, with a lock of its own so that neither ever waits for the other."""
    take, let_go = live._locks()
    home().mkdir(parents=True, exist_ok=True)
    with (home() / "run.lock").open("a+b") as f:
        f.seek(0)
        try:
            take(f)
        except OSError:
            raise RuntimeError("another capture is in progress") from None
        try:
            yield
        finally:
            f.seek(0)
            let_go(f)


def _versions() -> dict[str, list[dict]]:
    """The list by file, each with its first version first."""
    out: dict[str, list[dict]] = {}
    for row in bronze.read_manifest(SOURCE):
        out.setdefault(row["key"], []).append(row)
    return out


def _key(report: str, day: pd.Timestamp) -> str:
    return f"{report}/{day:%Y%m%d}"


def _check_room(folder: Path) -> None:
    if shutil.disk_usage(folder).free < ROOM:
        raise OSError(f"the disk of {folder} is nearly full")


# --- fetch --------------------------------------------------------------------


def _addresses(report: str, first: pd.Timestamp, last: pd.Timestamp) -> dict[pd.Timestamp, str]:
    if report not in PORTAL_ONLY:
        folder, stem = nyiso.REPORTS[report]
        return {day: f"{nyiso.BASE}/{folder}/{day:%Y%m%d}{stem}.csv" for day in pd.date_range(first, last)}
    query = {"postingName": nyiso.PORTAL_NAMES[report], "formats": "CSV", "startDate": f"{first:%Y-%m-%d}", "endDate": f"{last:%Y-%m-%d}"}
    out = {pd.Timestamp(p["fileDate"]): p["fileUrl"] for p in bronze.get(nyiso.PORTAL_LIST, query).json()}
    if any(not u.startswith(nyiso.PORTAL_FILES) for u in out.values()):
        raise ValueError("unexpected file host")
    return out


def _unchanged(row: dict) -> bool:
    """Whether NYISO last wrote the file when it had written our newest version. Asks for the date only, not for the file."""
    try:
        r = requests.head(row["url"], timeout=90, headers={"User-Agent": bronze.USER_AGENT})
    except requests.RequestException:
        return False  # the download tries again, and says what is wrong
    return r.ok and r.headers.get("Last-Modified") == row["last_modified"]


def _download(url: str) -> requests.Response:
    """Error pages can come with status 200: refuse anything that does not begin like one of these files."""
    r = bronze.get(url)
    if not r.content.replace(b'"', b"").startswith(FIRST_COLUMN) or b"\n" not in r.content:
        raise requests.RequestException(f"not a CSV: {url}")
    return r


def _write_new(path: Path, data: bytes) -> None:
    """Under a working name first, then under its own, which must be free: a saved file is never written again."""
    draft = path.with_suffix(".part")
    path.parent.mkdir(parents=True, exist_ok=True)
    draft.unlink(missing_ok=True)  # after a crash on Linux an old draft can be the finished file under a second name
    if not path.exists():
        live._write(draft, data)
        live._name_once(draft, path)


def _save(report: str, day: pd.Timestamp, reply: requests.Response, versions: list[dict]) -> bool:
    """Save a version that differs from the newest one here. The file first, then its line in the list."""
    body = reply.content
    sha = live.sha(body)
    if versions and versions[-1]["sha256"] == sha:
        return False
    path = home() / _key(report, day) / f"{sha[:12]}.csv"
    _write_new(path, body)
    if path.read_bytes() != body:
        raise OSError(f"{path.name} is damaged and was left alone")
    row = {
        "key": _key(report, day),
        "url": reply.url,
        "path": path.relative_to(bronze.ROOT).as_posix(),
        "sha256": sha,
        "bytes": len(body),
        "last_modified": reply.headers.get("Last-Modified") or reply.headers.get("Date"),  # the second can only look later
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    bronze.append_jsonl(bronze.manifest_path(SOURCE), row)
    return True


def run(clock: Callable[[], pd.Timestamp] | None = None) -> tuple[list[str], list[str]]:
    """Save every version that is online and not here yet. Returns the names saved and the problems found.

    Oldest days first, because they go offline first. A file that fails does not stop the others. A server that
    does not answer is not asked again in this run: each try can take minutes.
    """
    with only_one_run():
        _check_room(home())
        today = (clock or live.now)().tz_localize(None).normalize()
        first, last = today - ONLINE * DAY, today + DAY
        have, saved, problems, addresses, skipped = _versions(), [], [], {}, {}
        for report in (*POSTED_BEFORE, *GROWING, *PORTAL_ONLY):
            try:
                addresses[report] = _addresses(report, first, last)
            except Exception as exc:  # the portal is down or its list has a new layout
                problems.append(f"{report}: no list of files: {exc!r}")
        for day in pd.date_range(first, last):
            for report, links in addresses.items():
                if day >= today and report not in POSTED_BEFORE:
                    continue  # still growing
                name, versions, url = f"{report} {day:%Y-%m-%d}", have.get(_key(report, day), []), links.get(day)
                may_be_absent = versions or day > today  # an old file goes offline, and tomorrow's prices may not be out yet
                server = urlsplit(url or "").netloc
                if server in skipped:
                    skipped[server] += 1
                    continue
                try:
                    if url is None:
                        if not may_be_absent:
                            problems.append(f"{name}: not on the portal's list")
                    elif not (versions and _unchanged(versions[-1])) and _save(report, day, _download(url), versions):
                        saved.append(name + (" (revised)" if versions else ""))
                except (requests.ConnectionError, requests.Timeout):
                    skipped[server] = 1
                except Exception as exc:
                    if not live._is_404(exc):
                        problems.append(f"{name}: {exc!r}")
                    elif not may_be_absent:
                        problems.append(f"{name}: not online")
        problems += [f"{server} does not answer: {n} files not checked" for server, n in skipped.items()]
        return saved, problems


def at_risk(clock: Callable[[], pd.Timestamp] | None = None, wait: int = WAIT) -> list[str]:
    """Files without any copy after ``wait`` days, as long as they may still be online. Reads the list only, so it can tell even
    if no run gets through."""
    today, have = (clock or live.now)().tz_localize(None).normalize(), _versions()
    days = pd.date_range(today - (ONLINE - 1) * DAY, today - wait * DAY)
    return [f"{report} {day:%Y-%m-%d}" for day in days for report in (*POSTED_BEFORE, *GROWING, *PORTAL_ONLY) if _key(report, day) not in have]


# --- second copy --------------------------------------------------------------


def copy(folder: Path) -> tuple[int, list[str]]:
    """Bring a second copy up to date. Returns how many files were copied and the problems found.

    A version is copied once, after its checksum matches the list, and never replaced. The copy of the list is replaced
    only by one that continues it. What does not fit is reported and left alone, so damage here cannot spread.
    """
    with only_one_run():
        folder.mkdir(exist_ok=True)  # not its parents: a missing drive or folder is a problem to report
        _check_room(folder)
        copied, problems = 0, []
        for row in {r["path"]: r for r in bronze.read_manifest(SOURCE)}.values():
            here = bronze.ROOT / row["path"]
            name = here.relative_to(home()).as_posix()
            there = folder / name
            try:
                if there.exists():
                    if there.stat().st_size != row["bytes"]:
                        problems.append(f"the second copy of {name} is damaged and was left alone")
                    if not here.exists():
                        problems.append(f"{name} is missing here, but the second copy has it")
                elif not here.exists():
                    problems.append(f"{name} is missing here and has no second copy")
                elif live.sha(data := here.read_bytes()) != row["sha256"]:
                    problems.append(f"{name} does not match the list, so it was not copied")
                else:
                    _write_new(there, data)
                    copied += 1
            except OSError as exc:  # one file that another program holds must not cost the others their copy
                if not folder.exists():  # the drive is gone: said once, not for every file
                    raise
                problems.append(f"{name} could not be compared or copied: {exc!r}")
        listed = bronze.manifest_path(SOURCE)
        there = folder / listed.name
        data, old = (p.read_bytes() if p.exists() else b"" for p in (listed, there))
        if not data.startswith(old):
            problems.append(f"{listed.name} does not continue its second copy, which was left alone")
        elif data != old:
            second_copy._write_once_complete(there, data)
            copied += 1
        return copied, problems
