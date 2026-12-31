"""Free records of past power outages in New York City, and the weather forecasts of those days, as files in data/research/outages.

    python scripts/outage_data.py homes      customers without power in the five boroughs, every 15 minutes since November 2014 (EAGLE-I, Oak Ridge National Laboratory, CC BY 4.0)
    python scripts/outage_data.py reports    reports to 311 of homes without electricity, since March 2014 (NYC Open Data)
    python scripts/outage_data.py weather    the station forecasts of 2014 to 2026 at four airports and Central Park: GFS MOS up to 2018, the National Blend from 2019
    python scripts/outage_data.py alerts     the National Weather Service's watches, warnings and advisories for the boroughs, with the time each was sent
    python scripts/outage_data.py            all four

A file that is here already is left alone. EAGLE-I is one file of about a gigabyte a year for the whole country, of which only the five
counties of the city are kept. The Iowa archive, which holds the forecasts and alerts, asks frequent callers to slow down, so that part
is asked for one file at a time and takes about a quarter of an hour. Nothing here reads NYISO's data.
"""
from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src")]
from gridcast.ingestion import bronze  # noqa: E402

HOME = bronze.ROOT / "data" / "research" / "outages"
IEM = "https://mesonet.agron.iastate.edu"
OPEN_DATA = "https://data.cityofnewyork.us/resource"
# https://doi.org/10.6084/m9.figshare.24237376, version 4: the number of each year's file
EAGLE = {2014: 42547717, 2015: 42547822, 2016: 42547825, 2017: 42547828, 2018: 42547879, 2019: 42547885, 2020: 42547894, 2021: 42547891, 2022: 42547897, 2023: 44574907, 2024: 53581661, 2025: 62164877}
COUNTIES = ("36005", "36047", "36061", "36081", "36085")
REPORTS = {"reports_2014_2019": "76ig-c548", "reports_since_2020": "erm2-nwe9"}
STATIONS = ("KLGA", "KJFK", "KNYC", "KEWR")
YEARS = range(2014, 2027)
BLEND = 2019  # the first whole year of the National Blend's station bulletins in the archive
ZONES = {"NYZ072": "1", "NYZ073": "2", "NYZ074": "5", "NYZ075": "3", "NYZ076": "4", "NYZ176": "4", "NYZ178": "4", "NYC005": "2", "NYC047": "3", "NYC061": "1", "NYC081": "4", "NYC085": "5"}


def keep(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_bytes(body)
    part.replace(path)
    print(f"{path.name}: {len(body):,} bytes", flush=True)


def ask(url: str, params: dict) -> bytes:
    """One answer, asked for again after a pause if the server is busy."""
    for attempt in range(12):
        try:
            reply = requests.get(url, params=params, headers={"User-Agent": bronze.USER_AGENT}, timeout=240)
        except (requests.ConnectionError, requests.Timeout):
            time.sleep(8 * (attempt + 1))
            continue
        if reply.status_code not in (429, 500, 502, 503, 504):
            reply.raise_for_status()
            return reply.content
        time.sleep(8 * (attempt + 1))
    raise requests.HTTPError(f"no answer from {url}")


def eagle(year: int) -> None:
    path = HOME / f"eagle_{year}.csv"
    if path.exists():
        return
    with requests.get(f"https://ndownloader.figshare.com/files/{EAGLE[year]}", headers={"User-Agent": bronze.USER_AGENT}, timeout=120, stream=True) as reply:
        reply.raise_for_status()
        lines = reply.iter_lines(chunk_size=1 << 20)
        kept = [next(lines), *(line for line in lines if line.lstrip(b'"').startswith(tuple(c.encode() for c in COUNTIES)))]
    keep(path, b"\n".join(kept) + b"\n")


def homes() -> None:
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(eagle, EAGLE))


def reports() -> None:
    """Only the day, the place and the building: no address and no text."""
    for name, table in REPORTS.items():
        path = HOME / f"{name}.csv"
        if not path.exists():
            keep(path, ask(f"{OPEN_DATA}/{table}.csv", {"$select": "unique_key,created_date,community_board,borough,bbl,latitude,longitude", "$order": "unique_key", "$limit": 500_000,
                                                      "$where": "agency='HPD' and upper(complaint_type)='ELECTRIC' and upper(descriptor)='POWER OUTAGE'"}))


def weather() -> None:
    for year in YEARS:
        for station in STATIONS:
            model = "NBS" if year >= BLEND else "GFS"
            path = HOME / "weather" / f"{model}_{station}_{year}.csv"
            if not path.exists():
                keep(path, ask(f"{IEM}/cgi-bin/request/mos.py", {"station": station, "model": model, "sts": f"{year}-01-01T00:00Z", "ets": f"{year}-12-31T23:00Z", "format": "csv"}))
                time.sleep(1)


def alerts() -> None:
    for zone in ZONES:
        path = HOME / "alerts" / f"{zone}.json"
        if not path.exists():
            keep(path, ask(f"{IEM}/json/vtec_events_byugc.py", {"ugc": zone, "sdate": f"{YEARS[0]}-01-01", "edate": f"{YEARS[-1]}-12-31"}))
            time.sleep(1)


if __name__ == "__main__":
    for step in sys.argv[1:] or ["homes", "reports", "weather", "alerts"]:
        {"homes": homes, "reports": reports, "weather": weather, "alerts": alerts}[step]()
