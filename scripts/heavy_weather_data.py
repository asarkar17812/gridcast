"""Free records of heavy weather over New York City, as tidy tables in data/research/heavy. Weather only: nothing here reads the load.

    python scripts/heavy_weather_data.py lamp        the hourly station bulletins (LAMP) of 2009 to 2019 and 2023 to 2026, from NOAA's archive
    python scripts/heavy_weather_data.py alerts      watches, warnings and advisories for the five boroughs, with the time each was sent
    python scripts/heavy_weather_data.py observed    hourly airport reports at the eight stations: weather, rain, gusts, cloud
    python scripts/heavy_weather_data.py soundings   the balloon at Upton, Long Island, twice a day
    python scripts/heavy_weather_data.py ahead       the day-ahead station bulletins (GFS MOS) at the five stations around the city, 2009 to 2019
    python scripts/heavy_weather_data.py recent      the day-ahead bulletins of 2025 and 2026 at all eight: the National Blend, which the model reads, and GFS MOS
    python scripts/heavy_weather_data.py street      475 street sensors in the city, summers of 2018 and 2019, hourly means by borough (NYC Open Data)
    python scripts/heavy_weather_data.py             all seven

LAMP starts every hour and gives the next 25 hours. Each month and start hour is one file for the whole country (about 8 MB), of which
only the eight stations are kept. A run that stops can be started again. Nothing of 2020, 2021 or 2022 is requested. Times are UTC,
temperatures degrees C.
"""
from __future__ import annotations

import gzip
import io
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import hot_weather_data as hot  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

HOME = bronze.ROOT / "data" / "research" / "heavy"
YEARS_OLD, YEARS_NEW = range(2009, 2020), range(2023, 2027)
LAST = "2026-11"
# The three stations of the model, and five around the city: Newark, Teterboro, White Plains, Farmingdale, Islip
MODEL, AROUND = ("KNYC", "KLGA", "KJFK"), ("KEWR", "KTEB", "KHPN", "KFRG", "KISP")
STATIONS = MODEL + AROUND
LAMP = "https://lamp.mdl.nws.noaa.gov/lamp/Data/archives/lmp_lavtxt"
CYCLES = (0, 8, 9, 11, 12, 14, 15, 17, 18, 20, 21, 23)  # two hours before 6, 9, 12, 15, 18 and 21 New York time, summer and winter
IEM = "https://mesonet.agron.iastate.edu"
ZONES = ("NYZ072", "NYZ073", "NYZ074", "NYZ075", "NYZ076", "NYZ176", "NYZ178")  # Queens (076) was split in two later
COUNTIES = ("NYC005", "NYC047", "NYC061", "NYC081", "NYC085")
CLOUD = {"CL": 0.0, "FW": 20.0, "SC": 40.0, "BK": 70.0, "OV": 100.0}


def months() -> list[str]:
    out = [f"{y}{m:02d}" for y in (*YEARS_OLD, *YEARS_NEW) for m in range(1, 13)]
    return [m for m in out if m <= LAST.replace("-", "")]


# --- LAMP ---------------------------------------------------------------------


def lamp_url(month: str, cycle: int) -> str:
    """From June 2018 the names give minutes too, and the full bulletins are those of half past."""
    hot.guard(f"{month[:4]}-01-01", f"{month[:4]}-12-31")
    return f"{LAMP}.{month}.{cycle:02d}{'30' if month >= '201806' else ''}z.gz"


def blocks(lines) -> list[bytes]:
    """The lines of the wanted stations' bulletins. A block runs from its heading to the next blank line."""
    names, out, inside = tuple(f" {s} ".encode() for s in STATIONS), [], False
    for line in lines:
        if b"LAMP GUIDANCE" in line:
            inside = (b" " + line.lstrip()).startswith(names)
        if inside:
            out.append(line.rstrip())
            inside = bool(line.strip())
    return out


def lamp_file(job: tuple[str, int]) -> str:
    month, cycle = job
    path = HOME / "lamp" / f"{month}.{cycle:02d}.txt.gz"
    if path.exists():
        return ""
    for attempt in range(5):
        try:
            with requests.get(lamp_url(month, cycle), headers={"User-Agent": bronze.USER_AGENT}, timeout=120) as reply:
                if reply.status_code == 404:
                    return f"{month}.{cycle:02d} not there"
                reply.raise_for_status()
                body = reply.content
            text = gzip.decompress(body)
            break
        except (requests.RequestException, EOFError, zlib.error, gzip.BadGzipFile) as exc:
            if attempt == 4:
                return f"{month}.{cycle:02d} failed: {exc!r}"
            time.sleep(3 * 2**attempt)
    path.parent.mkdir(parents=True, exist_ok=True)
    kept = b"\n".join(blocks(text.split(b"\n")))
    part = path.with_suffix(".part")
    part.write_bytes(gzip.compress(kept))
    part.replace(path)
    return ""


def _cells(line: str, n: int) -> list[str]:
    """The ``n`` values of a bulletin's line: three characters each, after a name of four."""
    return [line[5 + 3 * k : 8 + 3 * k].strip() for k in range(n)]


def read_block(block: list[str]) -> list[dict]:
    head, n = block[0].split(), 25
    station = head[0]
    moment = pd.Timestamp(f"{head[-3]} {head[-2].zfill(4)[:2]}:{head[-2].zfill(4)[2:]}", tz="UTC")
    lines = {line[1:4]: _cells(line.ljust(84), n) for line in block[1:]}
    first = moment.floor("h") + pd.Timedelta(hours=1)
    hours = [int(v) if v.isdigit() else -1 for v in lines.get("UTC", [])]
    if hours[:1] != [first.hour]:
        first += pd.Timedelta(hours=1) * ((hours[0] - first.hour) % 24 if hours and hours[0] >= 0 else 0)
    number = lambda name, k: float(v) if (v := lines.get(name, [""] * n)[k]).lstrip("-").isdigit() and int(v) != 999 and abs(int(v)) != 99 else np.nan  # noqa: E731
    out = []
    for k in range(n):
        thunder = [number(name, k) for name in ("TP2", "LP2", "LP1")]
        storms = [number(name, k) for name in ("CP2", "CP1")]
        out.append({"station": station, "run": moment, "valid_time": first + pd.Timedelta(hours=k), "tmp": number("TMP", k), "dpt": number("DPT", k), "wsp": number("WSP", k), "gust": number("WGS", k),
                    "rain_hour": number("PPO", k), "rain_six": number("P06", k), "thunder": np.nanmax(thunder) if np.isfinite(thunder).any() else np.nan,
                    "storm": np.nanmax(storms) if np.isfinite(storms).any() else np.nan, "cloud": CLOUD.get(lines.get("CLD", [""] * n)[k], np.nan)})
    return out


def lamp_month(path: Path) -> pd.DataFrame:
    rows, block = [], []
    for line in [*gzip.decompress(path.read_bytes()).decode("ascii", "replace").split("\n"), ""]:
        if line.strip():
            block.append(line)
        elif block:
            rows += read_block(block)
            block = []
    out = pd.DataFrame(rows).drop_duplicates(["station", "run", "valid_time"], keep="last")
    for c in ("tmp", "dpt"):
        out[c] = hot.celsius(out[c])
    return out


def lamp() -> None:
    jobs = [(m, c) for m in months() for c in CYCLES]
    start = time.time()
    with ProcessPoolExecutor(6) as pool:
        for n, note in enumerate(pool.map(lamp_file, jobs), 1):
            if note:
                print(note, flush=True)
            if n % 200 == 0:
                print(f"{n} of {len(jobs)} files, {(time.time() - start) / 60:.1f} minutes", flush=True)
    with ProcessPoolExecutor(4) as pool:
        out = pd.concat(pool.map(lamp_month, sorted((HOME / "lamp").glob("*.txt.gz")), chunksize=8), ignore_index=True)
    out.sort_values(["station", "run", "valid_time"], ignore_index=True).to_parquet(HOME / "lamp.parquet")
    print(f"LAMP: {len(out):,} rows, {out['run'].nunique():,} starts")


# --- alerts -------------------------------------------------------------------


def get(url: str, params: dict | None = None) -> requests.Response:
    """One answer of the Iowa archive, which asks frequent callers to slow down."""
    for attempt in range(8):
        try:
            reply = requests.get(url, params=params, headers={"User-Agent": bronze.USER_AGENT}, timeout=180)
        except requests.ConnectionError:
            time.sleep(10 * (attempt + 1))
            continue
        if reply.status_code not in (429, 500, 502, 503, 504):
            reply.raise_for_status()
            return reply
        time.sleep(10 * (attempt + 1))
    raise requests.HTTPError(f"no answer from {url}")


def alerts() -> None:
    parts = []
    for place in ZONES + COUNTIES:
        for first, last in ((YEARS_OLD[0], YEARS_OLD[-1]), (YEARS_NEW[0], YEARS_NEW[-1])):
            hot.guard(f"{first}-01-01", f"{last}-12-31")
            found = get(f"{IEM}/json/vtec_events_byugc.py", {"ugc": place, "sdate": f"{first}-01-01", "edate": f"{last}-12-31"}).json()["events"]
            parts += [{"place": place, "kind": e["name"], "sent": pd.to_datetime(e["product_id"][:12], format="%Y%m%d%H%M", utc=True), "begins": pd.Timestamp(e["issue"]), "ends": pd.Timestamp(e["expire"]),
                       "phenomenon": e["phenomena"], "significance": e["significance"], "number": e["eventid"]} for e in found]
            time.sleep(1)
    out = pd.DataFrame(parts).drop_duplicates().sort_values(["sent", "place"], ignore_index=True)
    out.to_parquet(HOME / "alerts.parquet")
    print(f"alerts: {len(out):,} rows")


# --- what was measured --------------------------------------------------------


def observed() -> None:
    parts = []
    for y in (2008, *YEARS_OLD, *YEARS_NEW):
        path = HOME / "asos" / f"{y}.csv"
        if not path.exists():
            params = {"station": [s[1:] for s in STATIONS], "data": ["tmpf", "dwpf", "sknt", "gust", "p01i", "vsby", "skyc1", "skyc2", "skyc3", "wxcodes", "peak_wind_gust", "snowdepth"],
                      "sts": f"{y}-01-01T00:00Z", "ets": f"{y}-12-31T23:59Z" if y != 2019 else "2020-01-01T00:00Z", "tz": "UTC", "format": "onlycomma", "missing": "empty", "trace": "0.0001", "report_type": ["3", "4"]}
            body = get(f"{IEM}/cgi-bin/request/asos.py", params).content
            if not body.startswith(b"station,valid"):
                raise ValueError(f"{y}: {body[:100]!r}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            time.sleep(3)
        parts.append(pd.read_csv(path, low_memory=False))
    out = pd.concat(parts, ignore_index=True)
    out["station"], out["valid"] = "K" + out["station"], pd.to_datetime(out["valid"]).dt.tz_localize("UTC")
    out.to_parquet(HOME / "asos.parquet")
    print(f"airport reports: {len(out):,} rows")


def soundings() -> None:
    parts = []
    for y in (*YEARS_OLD, *YEARS_NEW):
        parts += get(f"{IEM}/api/1/raobs_by_year.json", {"station": "KOKX", "year": y}).json()["data"]
        time.sleep(1)
    out = pd.DataFrame(parts)
    out.to_parquet(HOME / "soundings.parquet")
    print(f"soundings: {len(out):,} rows; columns {list(out)}")


def ahead() -> None:
    """The bulletins that take the National Blend's place in old years (scripts/old_years.py), for the stations that the model doesn't read."""
    jobs = [(s, y) for s in AROUND for y in YEARS_OLD]

    def one(job: tuple[str, int]) -> pd.DataFrame:
        station, y = job
        path = HOME / "ahead" / f"{station}_{y}.csv"
        if not path.exists():
            hot.guard(f"{y}-01-01", f"{y}-12-31")
            body = get(f"{IEM}/cgi-bin/request/mos.py", {"station": station, "model": "GFS", "sts": f"{y}-01-01T00:00Z", "ets": f"{y}-12-31T23:00Z", "format": "csv"}).content
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        return pd.read_csv(path, usecols=["runtime", "ftime", "tmp", "dpt", "cld"], low_memory=False).assign(station=station)

    with ThreadPoolExecutor(3) as pool:
        out = pd.concat(pool.map(one, jobs), ignore_index=True)
    out["run"], out["valid_time"] = (pd.to_datetime(out.pop(c)).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    out["cloud"] = out.pop("cld").str.strip().map(CLOUD)
    out["tmp"], out["dpt"] = hot.celsius(out["tmp"]), hot.celsius(out["dpt"])
    out[out["run"].dt.hour == 0].drop_duplicates(["station", "run", "valid_time"]).to_parquet(HOME / "ahead.parquet")
    print(f"day-ahead bulletins: {len(out):,} rows")


def recent() -> None:
    """The Blend's temperatures for 2025 and 2026 as the forecast of 10:00 reads them, and GFS MOS for its rain and snow, whose weights come from old years."""
    jobs = [(s, m, y) for y in (2025, 2026) for m in ("GFS", "NBS") for s in STATIONS]

    def one(job: tuple[str, str, int]) -> pd.DataFrame:
        station, model, y = job
        path = HOME / "recent" / f"{model}_{station}_{y}.csv"
        if not path.exists():
            last = "2026-11-30" if y == 2026 else f"{y}-12-31"
            body = get(f"{IEM}/cgi-bin/request/mos.py", {"station": station, "model": model, "sts": f"{y - 1}-12-30T00:00Z", "ets": f"{last}T23:00Z", "format": "csv"}).content
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        return pd.read_csv(path, usecols=lambda c: c in ("runtime", "ftime", "tmp", "dpt", "cld", "sky"), low_memory=False).assign(station=station, model=model)

    with ThreadPoolExecutor(3) as pool:
        out = pd.concat(pool.map(one, jobs), ignore_index=True)
    out = out[out["model"] == "NBS"]
    out["run"], out["valid_time"] = (pd.to_datetime(out.pop(c)).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    out["cloud"] = pd.to_numeric(out.pop("sky"), errors="coerce")
    out["tmp"], out["dpt"] = hot.celsius(out["tmp"]), hot.celsius(out["dpt"])
    out = out[out["run"].dt.hour <= 2].drop(columns=["cld", "model"], errors="ignore")
    out["run"] = out["run"].dt.normalize()  # its start is 00 or 01 UTC, by year
    out.sort_values(["station", "run", "valid_time"]).drop_duplicates(["station", "run", "valid_time"], keep="last").to_parquet(HOME / "recent.parquet")
    print(f"day-ahead bulletins of 2025 and 2026: {len(out):,} rows")


def street() -> None:
    """The city's Hyperlocal Temperature Monitoring. Its hours are New York time."""
    raw = get("https://data.cityofnewyork.us/resource/qdq3-9eqn.csv", {"$select": "day,hour,borough,avg(airtemp) as tmpf,count(*) as sensors", "$group": "day,hour,borough", "$order": "day,hour,borough", "$limit": 100000}).content
    out = pd.read_csv(io.BytesIO(raw), parse_dates=["day"])
    out["tmp"] = hot.celsius(out.pop("tmpf"))
    out.to_parquet(HOME / "street.parquet")
    print(f"street sensors: {len(out):,} rows, {out['day'].min():%Y-%m-%d} to {out['day'].max():%Y-%m-%d}")


if __name__ == "__main__":
    HOME.mkdir(parents=True, exist_ok=True)
    parts = {"alerts": alerts, "soundings": soundings, "observed": observed, "ahead": ahead, "recent": recent, "street": street, "lamp": lamp}
    chosen = sys.argv[1:] or list(parts)
    if any(c not in parts for c in chosen):
        sys.exit(__doc__)
    for c in chosen:
        parts[c]()
