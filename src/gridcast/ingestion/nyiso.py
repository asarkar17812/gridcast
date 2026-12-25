"""NYISO public market data: monthly zips of daily CSVs from the legacy archive.

The legacy archive has holes (19 days of July 2026 hourly real-time prices), and
so does the newer OASIS portal, in different places. ``missing_days`` finds days
absent from the monthly zips and ``fetch_portal_day`` gets them from the portal.
Where both hold a value they agree. The portal API is undocumented: it is what
https://oasis.nyiso.com itself calls.
"""
from __future__ import annotations

import io
import json
import zipfile
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import pandas as pd
import requests

from gridcast.ingestion import bronze
from gridcast.timeutil import EASTERN, eastern_to_utc

BASE = "https://mis.nyiso.com/public/csv"
PORTAL_LIST = "https://oasis-api.prod.nysdi.com/postings"
PORTAL_FILES = "https://oasis-postings.prod.nysdi.com/"
PORTAL_NAMES = {
    "load": "INT_RT_ACT_LOAD",
    "dam_lbmp": "DAM_LBMP_ZONE",
    "rt_lbmp": "RT_TW_LBMP_ZONE",
    "load_forecast": "ISO_LF",
    "lookahead": "EXT_RTO_CTS_PRICE",  # portal only, history starts 2025-12-06
    "iso_weather": "LF_WEATHER",  # portal only: the weather forecast behind the ISO load forecast
    "solar_forecast": "BTM_DA_FORECAST",  # portal only: rooftop solar by zone and hour, posted on D-1
}
SOURCE = "nyiso"
# report -> (archive folder, file stem)
REPORTS = {
    "load": ("palIntegrated", "palIntegrated"),
    "dam_lbmp": ("damlbmp", "damlbmp_zone"),
    "rt_lbmp": ("rtlbmp", "rtlbmp_zone"),
    "load_forecast": ("isolf", "isolf"),
    "rt_lbmp_5min": ("realtime", "realtime_zone"),
    "load_5min": ("pal", "pal"),
    "rt_reserves": ("rtasp", "rtasp"),
    "events": ("RealTimeEvents", "RealTimeEvents"),
}
VALUE_COLUMN = {
    "load": "Integrated Load",
    "load_5min": "Load",
    "dam_lbmp": "LBMP ($/MWHr)",
    "rt_lbmp": "LBMP ($/MWHr)",
    "rt_lbmp_5min": "LBMP ($/MWHr)",
}


def month_url(report: str, month: str) -> str:
    folder, stem = REPORTS[report]
    return f"{BASE}/{folder}/{month}01{stem}_csv.zip"


def fetch_month(report: str, month: str, refresh: bool = False) -> dict:
    key = f"{report}/{month}"
    have = bronze.latest(SOURCE, key)
    if have and not refresh:
        return have
    reply = bronze.get(month_url(report, month))
    if not reply.content.startswith(b"PK"):  # error pages can come with status 200
        raise requests.RequestException(f"not a zip: {key}")
    return bronze.store(SOURCE, key, ".zip", reply)


def fetch(reports: list[str], start: str, end: str, refresh: bool = False) -> list[dict]:
    """Download every month from start to end (YYYY-MM, inclusive), 6 at a time.

    The current month is still growing, so it is always re-fetched.
    """
    months = [p.strftime("%Y%m") for p in pd.period_range(start, end, freq="M")]
    current = datetime.now().strftime("%Y%m")
    jobs = [(r, m, refresh or m >= current) for r in reports for m in months]
    with ThreadPoolExecutor(6) as pool:
        return list(pool.map(lambda j: fetch_month(*j), jobs))


def missing_days(frame: pd.DataFrame, start: str, end: str) -> list[pd.Timestamp]:
    """Finished days in the months start to end (YYYY-MM) with no daily file."""
    last = min(pd.Period(end, "M").end_time.normalize(), pd.Timestamp.now(EASTERN).tz_localize(None).normalize() - pd.Timedelta(days=1))
    days = pd.date_range(pd.Period(start, "M").start_time, last, freq="D")
    return list(days.difference(pd.DatetimeIndex(frame["file_date"].unique())))


def fetch_portal_day(report: str, day: pd.Timestamp) -> dict | None:
    """One daily CSV from the OASIS portal, or None if the portal lacks it too."""
    key = f"portal/{report}/{day:%Y%m%d}"
    have = bronze.latest(SOURCE, key)
    if have:
        return have
    date = f"{day:%Y-%m-%d}"
    query = {"postingName": PORTAL_NAMES[report], "formats": "CSV", "startDate": date, "endDate": date}
    urls = [p["fileUrl"] for p in bronze.get(PORTAL_LIST, query).json() if p["fileDate"] == date]
    if not urls:
        return None
    if not urls[0].startswith(PORTAL_FILES):
        raise ValueError(f"unexpected file host: {urls[0]}")
    return bronze.store(SOURCE, key, ".csv", bronze.get(urls[0]))


def fetch_portal_range(report: str, start: str, end: str) -> list[dict]:
    """Every finished daily CSV the portal lists between two dates, 4 at a time."""
    query = {"postingName": PORTAL_NAMES[report], "formats": "CSV", "startDate": start, "endDate": end}
    today = f"{pd.Timestamp.now(EASTERN):%Y-%m-%d}"
    jobs = {p["fileDate"]: p["fileUrl"] for p in bronze.get(PORTAL_LIST, query).json() if p["fileDate"] < today}
    if any(not u.startswith(PORTAL_FILES) for u in jobs.values()):
        raise ValueError("unexpected file host")

    have = {r["key"]: r for r in bronze.read_manifest(SOURCE)}

    def one(item):
        key = f"portal/{report}/{item[0].replace('-', '')}"
        return have.get(key) or bronze.store(SOURCE, key, ".csv", bronze.get(item[1]))

    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(one, sorted(jobs.items())))


def portal_posted(report: str, start: str, end: str) -> pd.Series:
    """When each daily file was posted, New York wall-clock time, indexed by file date.

    The portal's older files were re-uploaded in December 2025, so the header on
    the file itself is useless; its listing keeps the original time. Where the
    listing has none (118 days around the move) the upload time is used. Older
    listings carry the offset -04:56, a historical New York offset wrongly
    attached to what is already New York clock time, so there it is ignored.
    """
    query = {"postingName": PORTAL_NAMES[report], "formats": "CSV", "startDate": start, "endDate": end}
    key = f"portal_listing/{report}/{start}_{end}".replace("-", "")
    row = bronze.latest(SOURCE, key) or bronze.store(SOURCE, key, ".json", bronze.get(PORTAL_LIST, query))
    out = {}
    for p in json.loads((bronze.ROOT / row["path"]).read_bytes()):
        stamp = (p["lastModified"] or p["s3LastModified"]).split("[")[0]
        wall = pd.Timestamp(stamp[:19]) if stamp.endswith("-04:56") else pd.Timestamp(stamp).tz_convert(EASTERN).tz_localize(None)
        out[pd.Timestamp(p["fileDate"])] = wall
    return pd.Series(out).sort_index()


def _members(row: dict):
    """Yield (file date, last written in New York wall-clock time, rows) per daily CSV."""
    path = bronze.ROOT / row["path"]
    if path.suffix == ".csv":
        written = pd.Timestamp(parsedate_to_datetime(row["last_modified"])).tz_convert(EASTERN).tz_localize(None)
        yield pd.Timestamp(row["key"].rsplit("/", 1)[1]), written, pd.read_csv(path)
        return
    with zipfile.ZipFile(path) as z:
        for info in sorted(z.infolist(), key=lambda i: i.filename):
            frame = pd.read_csv(io.BytesIO(z.read(info)))
            yield pd.to_datetime(info.filename[:8], format="%Y%m%d"), datetime(*info.date_time), frame


def parse_month(report: str, row: dict) -> pd.DataFrame:
    """Long format: one row per source row, nothing dropped or de-duplicated.

    ``occurrence`` counts earlier rows in the same file with the same zone and
    wall-clock stamp. It is 1 legitimately once a year, in the autumn hour.
    """
    parts = []
    for file_date, mtime, raw in _members(row):
        if report == "load_forecast":
            raw["row"] = range(len(raw))
            occ = raw.groupby("Time Stamp").cumcount()
            frame = raw.assign(occurrence=occ).melt(
                id_vars=["Time Stamp", "row", "occurrence"], var_name="zone", value_name="value"
            )
            frame["ptid"] = pd.NA
        else:
            frame = pd.DataFrame(
                {
                    "Time Stamp": raw["Time Stamp"],
                    "zone": raw["Name"],
                    "ptid": raw["PTID"],
                    "value": raw[VALUE_COLUMN[report]],
                }
            )
            if "Time Zone" in raw:
                frame["tz_label"] = raw["Time Zone"]
            frame["occurrence"] = frame.groupby(["zone", "Time Stamp"]).cumcount()
        frame["file_date"] = file_date
        frame["file_mtime"] = mtime
        parts.append(frame)
    out = pd.concat(parts, ignore_index=True)
    out["local_time"] = pd.to_datetime(out.pop("Time Stamp"), format="mixed")
    if "tz_label" in out:  # load files label the offset explicitly: trust the label
        offset = out["tz_label"].map({"EST": 5, "EDT": 4})
        out["valid_time"] = (out["local_time"] + pd.to_timedelta(offset, unit="h")).dt.tz_localize("UTC")
    else:
        out["valid_time"] = eastern_to_utc(out["local_time"], out["occurrence"])
    out["source_sha"] = row["sha256"][:12]
    out["archive"] = "portal" if row["path"].endswith(".csv") else "legacy"
    return out


def load(report: str, start: str, end: str) -> pd.DataFrame:
    months = [p.strftime("%Y%m") for p in pd.period_range(start, end, freq="M")]
    rows = [bronze.latest(SOURCE, f"{report}/{m}") for m in months]
    missing = [m for m, r in zip(months, rows) if r is None]
    if missing:
        raise FileNotFoundError(f"{report}: not downloaded: {missing}")
    return pd.concat([parse_month(report, r) for r in rows], ignore_index=True)
