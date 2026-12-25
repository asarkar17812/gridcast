"""National Blend of Models station bulletins, straight from NOAA's public bucket.

One file per cycle holds every US station (about 30 MB), sorted by station name.
A search with small range requests finds a station in a few kilobytes, so a daily
run needs neither the whole file nor the Iowa archive, which refuses frequent
callers. The values are the same: the archive stores these bulletins.
"""
from __future__ import annotations

import re

import pandas as pd
import requests
from requests.adapters import HTTPAdapter, Retry

from gridcast.ingestion import bronze
from gridcast.ingestion.weather import KNOT, NBM_BUCKET, SOURCE

HEADER = re.compile(rb"^ ?(\S+) +NBM +(?:V\S+ +)?NBS GUIDANCE +(\d+)/(\d+)/(\d{4}) +(\d{2})00 UTC", re.M)
FIELDS = {"TMP": "temperature_2m", "DPT": "dew_point_2m", "WSP": "wind_speed_10m", "SKY": "cloud_cover"}
STATIONS = ("KJFK", "KLGA", "KNYC")


def url(run: pd.Timestamp) -> str:
    return f"{NBM_BUCKET}/blend.{run:%Y%m%d}/{run:%H}/text/blend_nbstx.t{run:%H}z"


def _session() -> requests.Session:
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=Retry(4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
    return session


def _part(session: requests.Session, address: str, start: int, length: int) -> requests.Response:
    r = session.get(address, headers={"User-Agent": bronze.USER_AGENT, "Range": f"bytes={start}-{start + length - 1}"}, timeout=30)
    r.raise_for_status()
    if r.status_code != 206:
        raise ValueError("server ignored the range request")
    return r


def _find(session: requests.Session, address: str, size: int, station: str, step: int = 8000) -> bytes:
    """The station's block of text, by bisection on the sorted names."""
    want, low, high = station.encode(), 0, size  # the block starts in [low, high)
    while high - low > step:
        middle = (low + high) // 2
        text = _part(session, address, middle, step).content
        seen = HEADER.search(text, text.find(b"\n") + 1)  # the read may start inside a station name
        if seen is None or seen.group(1) > want:
            high = middle
        else:
            low = middle
    text = _part(session, address, low, min(3 * step, size - low)).content
    heads = list(HEADER.finditer(text))
    for i, head in enumerate(heads):
        if head.group(1) == want:
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            return text[head.start() : end]
    raise ValueError(f"{station} not found in {address}")


def fetch(run: pd.Timestamp) -> dict | None:
    """Store the three stations' text for one cycle. None if NOAA has no such bulletin (yet)."""
    key = f"nbm_text/{run:%Y%m%d%H}"
    have = bronze.latest(SOURCE, key)
    if have:
        return have
    with _session() as session:
        address = url(run)
        head = session.head(address, headers={"User-Agent": bronze.USER_AGENT}, timeout=30)
        if head.status_code in (403, 404):
            return None
        head.raise_for_status()
        size = int(head.headers["Content-Length"])
        head._content = b"".join(_find(session, address, size, s) for s in STATIONS)
    parse(head.content)  # refuse to store something unreadable
    return bronze.store(SOURCE, key, ".txt", head)


def parse(text: bytes) -> pd.DataFrame:
    """One row per station and forecast hour, in the units used elsewhere (degrees C, m/s, %)."""
    parts, heads = [], list(HEADER.finditer(text))
    for i, head in enumerate(heads):
        month, day, year, hour = map(int, head.groups()[1:])
        run = pd.Timestamp(year=year, month=month, day=day, hour=hour, tz="UTC")
        block = text[head.end() : heads[i + 1].start() if i + 1 < len(heads) else len(text)].decode("ascii")
        rows = {line[1:4]: line[5:] for line in block.splitlines() if len(line) > 5}
        cells = lambda name: [rows[name][k : k + 3].strip() for k in range(0, len(rows["FHR"].rstrip()), 3)]  # noqa: E731
        frame = pd.DataFrame({FIELDS[n]: pd.to_numeric(pd.Series(cells(n)), errors="coerce") for n in FIELDS})
        frame["valid_time"] = run + pd.to_timedelta([int(v) for v in cells("FHR")], unit="h")
        parts.append(frame.assign(station=head.group(1).decode(), run=run))
    out = pd.concat(parts, ignore_index=True)
    if set(out["station"]) != set(STATIONS) or out["temperature_2m"].isna().all():
        raise ValueError("bulletin is incomplete")
    for column in ("temperature_2m", "dew_point_2m"):
        out[column] = (out[column] - 32) * 5 / 9
    out["wind_speed_10m"] *= KNOT
    return out


def uploaded(row: dict) -> pd.Timestamp:
    return pd.to_datetime(row["last_modified"], utc=True)
