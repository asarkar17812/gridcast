"""The practice days of December 2026, scored like the days of the test: for the record page only.

    python scripts/practice_score.py                  every practice day that has ended and is not in the file yet
    python scripts/practice_score.py --saved FOLDER   read the saved forecasts and their ledger from FOLDER, not from forecasts/

From 25 to 31 December 2026 the forecast of 10:00 was saved each day as practice for the 2027 test. This works out each such
day's mean miss of the frozen model, of the operator's forecast and of the stronger simple rule, with the daily score's own code
(scripts/daily_score.py: `load_of` reads NYISO's load, `misses` leaves out the same hours), and writes them to
data/audit/practice_days_2026.json. A day in the file is not changed afterwards.

These are not lines of the daily score. They enter no mean, no question and no test: forecasts/README.md says so under "The
daily score". The file holds no forecast, no load and no hourly figure, and a day with fewer than 12 usable hours has no means.
The load files are kept under data/practice, apart from the daily score's own folder.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import daily_score as ds  # noqa: E402
from gridcast import live  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
FIRST, LAST = pd.Timestamp("2026-12-25"), ds.FIRST - DAY  # from the record's first day to the day before the test
NOTE = ("Practice days, which do not count in the 2027 test: the forecast of 10:00 as it was saved before each day from 25 to 31 December 2026. For each day the usable hours and the mean "
        "miss of the middle forecast in MW, for the frozen model (gridcast), NYISO's forecast as published (operator) and the stronger simple rule (simple_rule), worked out as the daily "
        "score of 2027 is. A day with fewer than 12 usable hours has no means. These days enter no average and no question of the test. Made by scripts/practice_score.py.")


def home() -> Path:
    return bronze.ROOT / "data" / "practice"


def path() -> Path:
    return bronze.ROOT / "data" / "audit" / "practice_days_2026.json"


def load_of(day: pd.Timestamp, months: dict) -> tuple[pd.Series, str]:
    """The daily score's own reader of NYISO's load, keeping its files here and not in the score's folder."""
    theirs, ds.home = ds.home, home
    try:
        return ds.load_of(day, months)
    finally:
        ds.home = theirs


def recorded(saved: Path) -> dict[str, str]:
    """Each day's checksum of the saved forecast of 10:00, by the day's first line in the daily ledger."""
    first = {}
    for _, line in bronze.read_jsonl(saved / "ledger.jsonl"):
        if line.get("set") == "main":
            first.setdefault(line["day"], line["forecast_sha256"])
    return first


def score(day: pd.Timestamp, saved: Path, checksum: str, now: pd.Timestamp, fetch) -> dict | None:
    """The day's entry, or None while not every hour of the day is out. After five days the hours without a value are left out,
    as in the daily score."""
    file = saved / f"{day:%Y-%m-%d}.main.csv"
    if live.sha(file.read_bytes().replace(b"\r\n", b"\n")) != checksum:
        raise ValueError(f"{file.name} is not the file that the daily ledger names")
    forecast = pd.read_csv(file, index_col=0, parse_dates=True)
    own = fetch(day)[0]
    around = []
    for other in (day - DAY, day + DAY):  # only to see a stuck meter across midnight
        try:
            around.append(fetch(other)[0])
        except Exception:
            pass
    load = pd.concat([own, *around])
    load = load[~load.index.duplicated()].sort_index()
    if load.reindex(forecast.index).isna().any() and now < (day + DAY).tz_localize(EASTERN) + ds.PATIENCE:
        return None
    hours, miss = ds.misses(forecast, load)
    if miss:
        miss.pop("frozen")  # on these days the frozen model's forecast was Gridcast's forecast of record, so the two are one number
    return {"day": f"{day:%Y-%m-%d}", "hours": hours, "mean_miss_mw": miss} | ({} if miss else {"why": f"fewer than {ds.ENOUGH_HOURS} usable hours"})


def run(saved: Path, now: pd.Timestamp, fetch=None) -> tuple[list[dict], list[str]]:
    """Add the practice days that can be scored now. Returns the file's days and what the others wait for."""
    days = json.loads(path().read_text(encoding="utf-8"))["days"] if path().exists() else []
    done, first, waits, months, kept = {d["day"] for d in days}, recorded(saved), [], {}, {}

    def once(day: pd.Timestamp) -> tuple[pd.Series, str]:  # each file is asked for once in a run
        if day not in kept:
            kept[day] = (fetch or load_of)(day, months)
        return kept[day]

    for day in pd.date_range(FIRST, min(LAST, now.tz_localize(None).normalize() - DAY)):
        text = f"{day:%Y-%m-%d}"
        if text in done:
            continue
        if text not in first:
            waits.append(f"{text}: no forecast was saved")
            continue
        try:
            entry = score(day, saved, first[text], now, once)
        except (OSError, ValueError, KeyError, requests.RequestException) as exc:
            waits.append(f"{text}: {type(exc).__name__}: {exc}"[:200])
            continue
        if entry is None:
            waits.append(f"{text}: not every hour of the day is out yet")
        else:
            days.append(entry)
    days.sort(key=lambda d: d["day"])
    path().parent.mkdir(parents=True, exist_ok=True)
    path().write_text(json.dumps({"note": NOTE, "days": days}, indent=1) + "\n", encoding="utf-8", newline="\n")
    return days, waits


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--saved", type=Path, default=None, help="the folder with the saved forecasts and their ledger")
    saved = a.parse_args().saved or live.OUT
    days, waits = run(saved, live.now())
    print(f"{len(days)} practice day{'s' if len(days) != 1 else ''} in {path().relative_to(bronze.ROOT).as_posix()}: " + ", ".join(f"{d['day']} ({d['hours']} hours)" for d in days))
    for wait in waits:
        print("  waiting:", wait)
