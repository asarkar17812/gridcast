"""Free weather archives for a study of hot days, as tidy tables in data/research/hot. Weather only: nothing here reads the load.

    python scripts/hot_weather_data.py stations    GFS, NAM and blend station guidance, observations, NYISO's old weather forecast
    python scripts/hot_weather_data.py gefs        ensemble mean and spread at the four stations, April to October 2023 to 2026
    python scripts/hot_weather_data.py hrrr        the 3 km model at the same stations and times
    python scripts/hot_weather_data.py report      row counts, gaps, lateness and the diurnal check, into coverage.json
    python scripts/hot_weather_data.py             all four

GEFS and HRRR are read with byte ranges and decoded in memory. Finished days go to data/research/hot/parts, one file a month, so a
run that stops can be started again. Nothing of 2020, 2021 or 2022 is requested.

Times are UTC (but ``posted`` of NYISO's weather is New York clock time, as in load_inputs) and temperatures degrees C.
``available_at`` is empty where the source gives no upload time (station guidance and observations): no rule for them is written.
"""
import io
import json
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime
from email.utils import parsedate_to_datetime
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter, Retry

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import holiday_check as old  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY, HOUR = pd.Timedelta(days=1), pd.Timedelta(hours=1)
HOT = old.HOME / "hot"
SEALED = (2020, 2021, 2022)
YEARS_OLD, YEARS_NEW = range(2009, 2020), range(2023, 2027)
STATIONS = {"KNYC": (40.779, -73.969), "KLGA": (40.779, -73.880), "KJFK": (40.639, -73.762), "KEWR": (40.683, -74.169)}
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request"
NYISO = "https://mis.nyiso.com/public/csv/lfweather"
BUCKETS = {"gefs": "https://noaa-gefs-pds.s3.amazonaws.com", "hrrr": "https://noaa-hrrr-bdp-pds.s3.amazonaws.com"}
WEATHER = {"tmax": "Max Temp", "tmin": "Min Temp", "wbmax": "Max Wet Bulb", "wbmin": "Min Wet Bulb"}
GRID_KEYS = ["gridType", "Nx", "Ny", "latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees", "LoVInDegrees",
             "Latin1InDegrees", "Latin2InDegrees", "DxInMetres", "DyInMetres", "iScansNegatively", "jScansPositively"]
WORKERS, THREADS = 4, 4  # 16 requests at a time to a public bucket


def celsius(f):
    return (f - 32) * 5 / 9


def guard(first, last) -> None:
    """Refuse any request that would reach into the sealed years."""
    years = range(pd.Timestamp(first).year, pd.Timestamp(last).year + 1)
    if any(y in years for y in SEALED):
        raise ValueError(f"sealed years: {first} to {last}")


# --- what is asked of the Iowa archive and of NYISO ---------------------------


def job(source: str, key: str, url: str, first: str, last: str, params: dict | None = None) -> dict:
    guard(first, last)
    return {"source": source, "key": key, "url": url, "params": params, "first": first, "last": last, "suffix": ".zip" if url.endswith(".zip") else ".csv"}


def mos_jobs() -> list[dict]:
    """One request per station, model and year."""
    spans = [(y, m, s, f"{y}-04-20T00:00Z", f"{y}-08-31T23:00Z") for y in YEARS_OLD for m in ("GFS", "NAM") for s in STATIONS]
    for y in YEARS_NEW:
        last = "2026-11-30T23:00Z" if y == 2026 else f"{y}-12-31T23:00Z"
        spans += [(y, m, s, f"{y}-01-01T00:00Z", last) for m, s in [("GFS", s) for s in STATIONS] + [("NBS", "KEWR")]]
    return [job("iem_hot", f"mos/{m}/{s}/{y}", f"{IEM}/mos.py", a, b, {"station": s, "model": m, "sts": a, "ets": b, "format": "csv"}) for y, m, s, a, b in spans]


def observed_windows() -> dict[int, tuple[pd.Timestamp, pd.Timestamp]]:
    """First and last full hour wanted in each year."""
    out = {y: (pd.Timestamp(f"{y}-04-20 00:00"), pd.Timestamp(f"{y}-09-02 23:00")) for y in YEARS_OLD}
    out |= {y: (pd.Timestamp(f"{y}-01-01 00:00"), pd.Timestamp(f"{y}-12-31 23:00")) for y in YEARS_NEW}
    out[2026] = (out[2026][0], pd.Timestamp("2026-12-01 23:00"))
    return {y: (a.tz_localize("UTC"), b.tz_localize("UTC")) for y, (a, b) in out.items()}


def observed_jobs() -> list[dict]:
    """One request per year for the four airports. The hour before the first is asked for too, where that is not a sealed year."""
    out = []
    for y, (a, b) in observed_windows().items():
        start = a if y == 2023 else a - HOUR
        first, last = f"{start:%Y-%m-%dT%H:%M}Z", f"{b + HOUR / 2:%Y-%m-%dT%H:%M}Z"
        params = {"station": [s[1:] for s in STATIONS], "data": ["tmpc", "dwpc"], "sts": first, "ets": last, "tz": "UTC",
                  "format": "onlycomma", "missing": "empty", "report_type": "3"}
        out.append(job("iem_hot", f"asos/{y}", f"{IEM}/asos.py", first, last, params))
    return out


def nyiso_jobs() -> list[dict]:
    return [job("nyiso_weather", f"lfweather/{y}{m:02d}", f"{NYISO}/{y}{m:02d}01lfweather_csv.zip", f"{y}-{m:02d}-01", f"{y}-{m:02d}-28")
            for y in YEARS_OLD for m in range(4, 9)]


def good(body: bytes, j: dict) -> bool:
    """An error text can come with status 200."""
    if j["suffix"] == ".zip":
        return body.startswith(b"PK")
    return body.startswith((b"runtime,", b"station,valid,"))


def fetch(j: dict) -> None:
    """Keep one file, unless it is kept already. The Iowa archive asks frequent callers to slow down, so it is waited for."""
    if bronze.latest(j["source"], j["key"]):
        return
    for attempt in range(8):
        try:
            reply = bronze.get(j["url"], j["params"])
            if good(reply.content, j):
                bronze.store(j["source"], j["key"], j["suffix"], reply)
                return
            error: Exception = ValueError(f"{j['key']}: {reply.content[:100]!r}")
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 404:
                print("not there:", j["url"])
                return
            error = exc
        time.sleep(10 * (attempt + 1))
    raise error


def kept(jobs: list[dict]) -> list[tuple[dict, Path]]:
    """The stored file of every job that has one."""
    rows = {}
    for source in {j["source"] for j in jobs}:
        rows |= {(source, r["key"]): r for r in bronze.read_manifest(source)}
    return [(j, bronze.ROOT / rows[j["source"], j["key"]]["path"]) for j in jobs if (j["source"], j["key"]) in rows]


# --- station guidance ---------------------------------------------------------


def parse_mos(body, old_window: bool) -> pd.DataFrame:
    """The runs wanted from one file: GFS of 06 UTC, NAM of 00 UTC (to 2019), the blend (NBS) with a start by 02 UTC."""
    raw = pd.read_csv(body, dtype={"cld": str}, low_memory=False)
    out = pd.DataFrame({"station": raw["station"], "model": raw["model"], "run_time": pd.to_datetime(raw["runtime"]).dt.tz_localize("UTC"),
                        "valid_time": pd.to_datetime(raw["ftime"]).dt.tz_localize("UTC")})
    out["available_at"] = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns, UTC]")  # the archive gives no upload time
    out["tmp"], out["dpt"] = (celsius(pd.to_numeric(raw[c], errors="coerce")) for c in ("tmp", "dpt"))
    out["cld"] = raw["cld"].str.strip() if "cld" in raw else None
    out["sky"] = pd.to_numeric(raw["sky"], errors="coerce") if "sky" in raw else np.nan  # the blend has cloud cover in percent instead
    hour, model = out["run_time"].dt.hour, out["model"]
    wanted = ((model == "GFS") & (hour == 6)) | ((model == "NAM") & (hour == 0) & old_window) | ((model == "NBS") & (hour <= 2))
    return out[wanted]


def mos_tables() -> None:
    for name, is_old in (("mos_old", True), ("mos_new", False)):
        jobs = [(j, p) for j, p in kept(mos_jobs()) if (int(j["key"][-4:]) < 2020) == is_old]
        out = pd.concat([parse_mos(p, is_old) for _, p in jobs], ignore_index=True)
        save(name, out.sort_values(["model", "station", "run_time", "valid_time"], ignore_index=True))


# --- observations -------------------------------------------------------------


def hourly(reports: pd.DataFrame) -> pd.DataFrame:
    """Each report on its nearest full hour; of two on one hour the later one is kept."""
    out = pd.DataFrame({"station": "K" + reports["station"], "observed_at": pd.to_datetime(reports["valid"]).dt.tz_localize("UTC"),
                        "tmpc": reports["tmpc"].astype(float), "dwpc": reports["dwpc"].astype(float)})
    out["valid_time"] = out["observed_at"].dt.round("h")
    out = out.sort_values(["station", "observed_at"], kind="stable").drop_duplicates(["station", "valid_time"], keep="last")
    for c in ("run_time", "available_at"):  # no model run, and no upload time in the archive
        out[c] = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns, UTC]")
    return out[["station", "run_time", "valid_time", "available_at", "observed_at", "tmpc", "dwpc"]]


def missing_hours(table: pd.DataFrame, windows: dict) -> pd.DataFrame:
    """Hours with no report, and with no temperature or dew point, by station and year."""
    rows = []
    for station in (s for s in STATIONS):
        own = table[table["station"] == station].set_index("valid_time")
        for year, (a, b) in windows.items():
            hours = own.reindex(pd.date_range(a, b, freq="h"))
            rows.append({"station": station, "year": year, "hours": len(hours), "no report": int((~hours.index.isin(own.index)).sum()),
                         "no tmpc": int(hours["tmpc"].isna().sum()), "no dwpc": int(hours["dwpc"].isna().sum())})
    return pd.DataFrame(rows)


def observed_table() -> None:
    windows, parts = observed_windows(), []
    for j, path in kept(observed_jobs()):
        one = hourly(pd.read_csv(path))
        a, b = windows[int(j["key"][-4:])]
        parts.append(one[(one["valid_time"] >= a) & (one["valid_time"] <= b)])
    out = pd.concat(parts, ignore_index=True).sort_values(["station", "valid_time"], ignore_index=True)
    save("observed", out)
    save("observed_missing", missing_hours(out, windows))


# --- NYISO's own weather forecast ---------------------------------------------


def parse_weather(body: bytes) -> pd.DataFrame:
    """The three city stations of one monthly zip, with each file's date and its modification time inside the zip."""
    parts = []
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        for info in sorted(z.infolist(), key=lambda i: i.filename):
            raw = pd.read_csv(io.BytesIO(z.read(info)), skipinitialspace=True, index_col=False)
            raw.columns = raw.columns.str.strip()
            raw = raw[raw["Station ID"].astype(str).str.strip().isin(["JFK", "LGA", "NYC"])]
            f = pd.DataFrame({"site": raw["Station ID"].str.strip(), "date": pd.to_datetime(raw["Vintage Date"].str.strip(), format="%m/%d/%Y"),
                              "kind": raw["Vintage"].str.strip().str.lower()})
            for name, column in WEATHER.items():
                f[name] = celsius(pd.to_numeric(raw[column], errors="coerce"))
            f["file_date"] = pd.Timestamp(info.filename[:8])
            f["posted"] = pd.Timestamp(datetime(*info.date_time))
            f["forecast_date"] = pd.to_datetime(raw["Forecast Date"].str.strip(), format="%m/%d/%Y")
            parts.append(f)
    return pd.concat(parts, ignore_index=True)


def eastern(naive: pd.Series) -> pd.Series:
    return naive.dt.tz_localize(EASTERN, ambiguous=np.zeros(len(naive), dtype=bool), nonexistent="shift_forward").dt.tz_convert("UTC")


def nyiso_table() -> None:
    out = pd.concat([parse_weather(p.read_bytes()) for _, p in kept(nyiso_jobs())], ignore_index=True)
    out["run_time"] = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns, UTC]")
    out["valid_time"], out["available_at"] = eastern(out["date"]), eastern(out["posted"])  # the start of the local day; the zip's time
    save("nyiso_weather_old", out.sort_values(["file_date", "site", "date"], ignore_index=True))


def save(name: str, table: pd.DataFrame) -> None:
    HOT.mkdir(parents=True, exist_ok=True)
    table.to_parquet(HOT / f"{name}.parquet", index=False)
    print(f"{name}: {len(table)} rows")


def stations() -> None:
    with old.apart():
        for j in mos_jobs() + observed_jobs():  # one at a time, with a pause
            new = not bronze.latest(j["source"], j["key"])
            fetch(j)
            if new:
                print("kept", j["key"], flush=True)
                time.sleep(2)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fetch, nyiso_jobs()))
        mos_tables()
        observed_table()
        nyiso_table()


# --- days, runs and steps of the two gridded models ---------------------------


def target_days() -> list[pd.Timestamp]:
    """Every local day D from April to October, 2023 to 2026."""
    return [d for y in YEARS_NEW for d in pd.date_range(f"{y}-04-01", f"{y}-10-31")]


def run_of(day: pd.Timestamp) -> pd.Timestamp:
    """The 06 UTC run of D-1."""
    return (day - DAY + 6 * HOUR).tz_localize("UTC")


def local_day(day: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """00:00 and 24:00 New York time of ``day``, in UTC."""
    return tuple(d.tz_localize(EASTERN).tz_convert("UTC") for d in (day, day + DAY))


def steps_for(day: pd.Timestamp) -> list[int]:
    """The 3-hourly steps that enclose the local day, so that every hour of it can be interpolated."""
    run, (start, end) = run_of(day), local_day(day)
    first, last = int((start - run) // (3 * HOUR)) * 3, int(np.ceil((end - run) / (3 * HOUR))) * 3
    return list(range(first, last + 1, 3))


def file_url(source: str, run: pd.Timestamp, step: int, kind: str = "") -> str:
    guard(run, run + 48 * HOUR)
    if source == "gefs":
        return f"{BUCKETS['gefs']}/gefs.{run:%Y%m%d}/{run:%H}/atmos/pgrb2sp25/{kind}.t{run:%H}z.pgrb2s.0p25.f{step:03d}"
    return f"{BUCKETS['hrrr']}/hrrr.{run:%Y%m%d}/conus/hrrr.t{run:%H}z.wrfsfcf{step:02d}.grib2"


def byte_range(index: str, variable: str, level: str = "2 m above ground") -> tuple[int, int | None]:
    """First and last byte of one message, from the text of an .idx file. The last message of a file has no known end."""
    lines = [line.split(":") for line in index.strip().splitlines()]
    for i, line in enumerate(lines):
        if line[3] == variable and line[4] == level:
            start = int(line[1])
            later = [int(x[1]) for x in lines[i + 1 :] if int(x[1]) > start]
            return start, later[0] - 1 if later else None
    raise ValueError(f"no {variable} at {level} in the index")


# --- download and decode ------------------------------------------------------


def session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = bronze.USER_AGENT
    retry = Retry(6, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=THREADS))
    return s


def get(s: requests.Session, url: str, span: tuple | None = None, attempts: int = 5) -> requests.Response | None:
    """One file or one byte range of it. None if the bucket does not hold it; a body cut short is asked for again."""
    headers = {} if span is None else {"Range": f"bytes={span[0]}-{'' if span[1] is None else span[1]}"}
    for attempt in range(attempts):
        try:
            r = s.get(url, headers=headers, timeout=60)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            if span is not None and (r.status_code != 206 or (span[1] is not None and len(r.content) != span[1] - span[0] + 1)):
                raise requests.ConnectionError(f"not the range asked for: {url}")
            return r
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            if attempt == attempts - 1:
                raise
            time.sleep(2**attempt)


def messages(s: requests.Session, url: str, variables: list[str]) -> dict | None:
    """Each variable's message and the file's upload time. None if the file or its index is not there."""
    index = get(s, url + ".idx")
    if index is None:
        return None
    out = {}
    for v in variables:
        r = get(s, url, byte_range(index.text, v))
        if r is None:
            return None
        out[v] = (r.content, pd.Timestamp(parsedate_to_datetime(r.headers["Last-Modified"])).tz_convert("UTC"))
    return out


def decode(message: bytes, run: pd.Timestamp, step: int, name: str) -> tuple[np.ndarray, int]:
    """Values of one GRIB message, after checking that it is the field, run and step asked for, and its handle."""
    import eccodes

    g = eccodes.codes_new_from_message(message)
    want = {"shortName": name, "level": 2, "dataDate": int(f"{run:%Y%m%d}"), "dataTime": run.hour * 100, "step": step}
    have = {k: eccodes.codes_get(g, k) for k in want}
    if have != want:
        eccodes.codes_release(g)
        raise ValueError(f"wrong message: {have}, not {want}")
    return eccodes.codes_get_values(g), g


def bilinear(values: np.ndarray, lat: float, lon: float, step: float = 0.25) -> float:
    """At a point of a global grid stored from 90 N southwards and from 0 E eastwards, 721 by 1440 for a step of 0.25."""
    ny, nx = round(180 / step) + 1, round(360 / step)
    grid = values.reshape(ny, nx)
    y, x = (90 - lat) / step, (lon % 360) / step
    j, i = int(y), int(x)
    v, u = y - j, x - i
    row = lambda k: (1 - u) * grid[k, i] + u * grid[k, (i + 1) % nx]  # noqa: E731
    return float((1 - v) * row(j) + v * row(j + 1))


def neighbours(lats: np.ndarray, lons: np.ndarray, nx: int, lat: float, lon: float) -> list[int]:
    """Positions in the flat grid of the 3 by 3 points around the point nearest to the station."""
    east = (lons - lon + 180) % 360 - 180
    j, i = divmod(int(np.argmin((lats - lat) ** 2 + (east * np.cos(np.radians(lat))) ** 2)), nx)
    ny = len(lats) // nx
    if not (0 < j < ny - 1 and 0 < i < nx - 1):
        raise ValueError("station at the edge of the grid")
    return [(j + b) * nx + i + a for b in (-1, 0, 1) for a in (-1, 0, 1)]


def gefs_values(found: dict, run: pd.Timestamp, step: int) -> dict:
    """Mean temperature and dew point and the spread of temperature at each station, degrees C."""
    import eccodes

    out = {s: {} for s in STATIONS}
    for column, kind, variable, name, member in (("tmp", "geavg", "TMP", "2t", 0), ("dpt", "geavg", "DPT", "2d", 0), ("tmp_spread", "gespr", "TMP", "2t", 2)):
        values, g = decode(found[kind][variable][0], run, step, name)
        grid = [eccodes.codes_get(g, k) for k in ("Ni", "Nj", "latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees", "jScansPositively", "derivedForecast")]
        eccodes.codes_release(g)
        if grid != [1440, 721, 90.0, 0.0, 0, member]:  # derivedForecast 0 is the mean, 2 the spread
            raise ValueError(f"the GEFS grid or product has changed: {grid}")
        for station, (lat, lon) in STATIONS.items():
            out[station][column] = bilinear(values, lat, lon) - (0 if column == "tmp_spread" else 273.15)
    return out


def hrrr_grid(message: bytes) -> dict:
    """The grid of a message and, for each station, the nine points to be averaged."""
    import eccodes

    g = eccodes.codes_new_from_message(message)
    shape = {k: eccodes.codes_get(g, k) for k in GRID_KEYS}
    if shape["iScansNegatively"] != 0:
        raise ValueError("rows run westwards")
    lats, lons = eccodes.codes_get_array(g, "latitudes"), eccodes.codes_get_array(g, "longitudes")
    eccodes.codes_release(g)
    points = {s: neighbours(lats, lons, shape["Nx"], *at) for s, at in STATIONS.items()}
    return {"shape": shape, "points": points, "centre": {s: [float(lats[p[4]]), float((lons[p[4]] + 180) % 360 - 180)] for s, p in points.items()}}


def hrrr_values(found: dict, run: pd.Timestamp, step: int, grid: dict) -> dict:
    """Mean temperature and dew point of the nine points around each station, degrees C."""
    import eccodes

    out = {s: {} for s in STATIONS}
    for column, variable, name in (("tmp", "TMP", "2t"), ("dpt", "DPT", "2d")):
        values, g = decode(found[""][variable][0], run, step, name)
        shape = {k: eccodes.codes_get(g, k) for k in GRID_KEYS}
        eccodes.codes_release(g)
        if shape != grid["shape"]:
            raise ValueError(f"the HRRR grid has changed: {shape}")
        for station, points in grid["points"].items():
            out[station][column] = float(values[points].mean()) - 273.15
    return out


KINDS = {"gefs": {"geavg": ["TMP", "DPT"], "gespr": ["TMP"]}, "hrrr": {"": ["TMP", "DPT"]}}


def one_day(source: str, day: pd.Timestamp, grid: dict | None = None) -> dict:
    """All steps of one day: downloaded by a few threads, then decoded one by one. A step that is not there is listed."""
    run, steps = run_of(day), steps_for(day)
    with session() as s, ThreadPoolExecutor(THREADS) as pool:
        asked = {(step, kind): pool.submit(messages, s, file_url(source, run, step, kind), v) for step in steps for kind, v in KINDS[source].items()}
        got = {key: f.result() for key, f in asked.items()}
    rows, missing, uploaded = [], [], []
    for step in steps:
        found = {kind: got[step, kind] for kind in KINDS[source]}
        gone = [f"f{step:03d} {kind}".strip() for kind, x in found.items() if x is None]
        if gone:
            missing += gone
            continue
        last = max(stamp for x in found.values() for _, stamp in x.values())
        uploaded.append(last)
        values = gefs_values(found, run, step) if source == "gefs" else hrrr_values(found, run, step, grid)
        rows += [{"station": st, "step": step, "valid_time": (run + step * HOUR).isoformat(), "uploaded": last.isoformat()}
                 | {k: round(v, 4) for k, v in x.items()} for st, x in values.items()]
    available = max(uploaded) if uploaded else None
    if available is not None and available <= run:
        raise ValueError(f"{source} {day:%F}: uploaded {available} before the run started")
    return {"day": f"{day:%F}", "run_time": run.isoformat(), "available_at": available.isoformat() if available is not None else None,
            "missing": missing, "rows": rows}


def part_file(source: str, month: str) -> Path:
    return HOT / "parts" / source / f"{month}.jsonl"


def records(source: str) -> dict[str, dict]:
    """The last record of each day."""
    out = {}
    for path in sorted((HOT / "parts" / source).glob("*.jsonl")):
        out |= {r["day"]: r for _, r in bronze.read_jsonl(path)}
    return out


def reference_grid() -> dict:
    """Worked out once, from the first message of the first day, and kept; later runs must find the same."""
    path = HOT / "parts" / "hrrr" / "grid.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    day = target_days()[0]
    with session() as s:
        found = messages(s, file_url("hrrr", run_of(day), steps_for(day)[0]), ["TMP"])
    grid = hrrr_grid(found["TMP"][0])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(grid), encoding="utf-8")
    return grid


def gridded(source: str, days: list[pd.Timestamp] | None = None) -> None:
    """Every day not yet complete. Only this process writes the month files."""
    grid = reference_grid() if source == "hrrr" else None
    have = records(source)
    todo = [d for d in (days or target_days()) if f"{d:%F}" not in have or have[f"{d:%F}"]["missing"]]
    print(f"{source}: {len(todo)} days to fetch, {len(have)} recorded", flush=True)
    failed, start = [], time.time()
    with ProcessPoolExecutor(WORKERS) as pool:
        jobs = {pool.submit(one_day, source, d, grid): d for d in todo}
        for n, f in enumerate(as_completed(jobs), 1):
            d = jobs[f]
            try:
                r = f.result()
            except Exception as exc:  # fetched by the next run
                failed.append(d)
                print(f"failed {d:%F}: {exc!r}", flush=True)
                continue
            bronze.append_jsonl(part_file(source, f"{d:%Y-%m}"), r)
            if r["missing"]:
                print(f"{d:%F} lacks {r['missing']}", flush=True)
            if n % 20 == 0 or n == len(todo):
                print(f"{source}: {n} of {len(todo)} after {(time.time() - start) / 60:.1f} minutes", flush=True)
    if days is None:
        gridded_table(source)
    print(f"{source}: done, {len(failed)} days failed", flush=True)


def gridded_frame(source: str, found: dict[str, dict]) -> pd.DataFrame:
    """One row per station and valid time; ``available_at`` is the latest upload among the day's files."""
    rows = [{"local_day": r["day"], "run_time": r["run_time"], "available_at": r["available_at"], **row} for r in found.values() for row in r["rows"]]
    out = pd.DataFrame(rows)
    out["local_day"] = pd.to_datetime(out["local_day"])
    for c in ("run_time", "valid_time", "available_at", "uploaded"):
        out[c] = pd.to_datetime(out[c], utc=True)
    first = ["station", "local_day", "run_time", "valid_time", "available_at", "step", "uploaded"]
    return out[first + [c for c in out.columns if c not in first]].sort_values(["station", "local_day", "valid_time"], ignore_index=True)


def gridded_table(source: str) -> None:
    save(source, gridded_frame(source, records(source)))


# --- what there is ------------------------------------------------------------


def lateness(run_day: pd.Series, available: pd.Series) -> dict:
    """Hours from 10:00 New York time on D-1 (``run_day``) to ``available``; positive is late."""
    ten = (run_day.dt.normalize() + 10 * HOUR).dt.tz_localize(EASTERN).dt.tz_convert("UTC")
    h = ((available - ten) / HOUR).dropna()
    q = h.quantile([0, 0.5, 0.9, 0.99, 1])
    return {"runs": len(h), "late": int((h > 0).sum()), "hours after 10:00 (min, median, 90%, 99%, max)": [round(float(v), 2) for v in q]}


def by_year(x: pd.Series) -> dict:
    return {str(k): int(v) for k, v in x.value_counts().sort_index().items()}


def missing_runs(t: pd.DataFrame, model: str, days: pd.DatetimeIndex) -> dict:
    """Days with no run of ``model``, by station."""
    out = {}
    for station, g in t[t["model"] == model].groupby("station"):
        have = pd.DatetimeIndex(g.loc[g["tmp"].notna(), "run_time"].dt.tz_localize(None).dt.normalize().unique())
        out[station] = [f"{d:%F}" for d in days.difference(have)]
    return out


def diurnal(obs: pd.DataFrame, model: pd.DataFrame) -> dict:
    """Mean at Central Park by local hour of valid time, model and observed, and the model's mean miss."""
    both = model[model["station"] == "KNYC"].merge(obs[["station", "valid_time", "tmpc"]], on=["station", "valid_time"]).dropna(subset=["tmp", "tmpc"])
    hour = both["valid_time"].dt.tz_convert(EASTERN).dt.hour
    g = both.assign(miss=both["tmp"] - both["tmpc"], absolute=(both["tmp"] - both["tmpc"]).abs()).groupby(hour)[["tmp", "tmpc", "miss", "absolute"]].mean()
    return {f"{h:02d}": [round(float(v), 2) for v in row] for h, row in g.iterrows()}


def report() -> None:
    out: dict = {"rows": {}, "missing": {}, "lateness": {}, "diurnal at KNYC, by local hour: model, observed, model less observed, mean absolute difference": {}}
    obs = pd.read_parquet(HOT / "observed.parquet")
    for name, year_of in (("mos_old", "run_time"), ("mos_new", "run_time"), ("observed", "valid_time"), ("nyiso_weather_old", "file_date"), ("gefs", "local_day"), ("hrrr", "local_day")):
        path = HOT / f"{name}.parquet"
        if not path.exists():
            continue
        t = pd.read_parquet(path)
        year = t[year_of].dt.year
        out["rows"][name] = {"all": len(t)} | ({m: by_year(year[t["model"] == m]) for m in t["model"].unique()} if "model" in t else by_year(year))
        if name.startswith("mos"):
            years = YEARS_OLD if name == "mos_old" else YEARS_NEW
            span = ("04-20", "08-31") if name == "mos_old" else ("01-01", "12-31")
            days = pd.DatetimeIndex([d for y in years for d in pd.date_range(f"{y}-{span[0]}", min(pd.Timestamp(f"{y}-{span[1]}"), pd.Timestamp("2026-11-30")))])
            out["missing"][name] = {m: {s: {"days": len(x), "by year": by_year(pd.Series([d[:4] for d in x], dtype=str)), "first": x[:12]}
                                        for s, x in missing_runs(t, m, days).items()} for m in t["model"].unique()}
            out["missing"][name]["rows without tmp or dpt"] = {m: int(g[["tmp", "dpt"]].isna().any(axis=1).sum()) for m, g in t.groupby("model")}
            out["missing"][name]["repeated rows"] = int(t.duplicated(["model", "station", "run_time", "valid_time"]).sum())
            out["missing"][name]["start hours"] = {f"{m} {y}": sorted(int(h) for h in g.unique()) for (m, y), g in t["run_time"].dt.hour.groupby([t["model"], year])}
            out["missing"][name]["range of tmp, C"] = [float(t["tmp"].min()), float(t["tmp"].max())]
        elif name == "nyiso_weather_old":
            files = pd.DatetimeIndex(t["file_date"].unique())
            days = pd.DatetimeIndex([d for y in YEARS_OLD for d in pd.date_range(f"{y}-04-01", f"{y}-08-31")])
            ahead = t[(t["kind"] == "forecast") & (t["date"] == t["file_date"] + DAY)].drop_duplicates("file_date")
            out["missing"][name] = {"file dates": [f"{d:%F}" for d in days.difference(files)],
                                    "files without a day-ahead row": [f"{d:%F}" for d in files.difference(pd.DatetimeIndex(ahead["file_date"]))],
                                    "rows by site": by_year(t["site"]), "rows with another forecast date than the file name": int((t["forecast_date"] != t["file_date"]).sum()),
                                    "rows without a value": int(t[list(WEATHER)].isna().any(axis=1).sum()),
                                    "repeated rows": int(t.duplicated(["file_date", "site", "date", "kind"]).sum())}
            out["lateness"][name] = {"all": lateness(ahead["file_date"], ahead["available_at"]),
                                     "late by year": by_year(ahead.loc[ahead["posted"] > ahead["file_date"] + 10 * HOUR, "file_date"].dt.year)}
        elif name in ("gefs", "hrrr"):
            found = records(name)
            gone = [d for d in target_days() if f"{d:%F}" not in found]
            part = {d: r["missing"] for d, r in found.items() if r["missing"]}
            out["missing"][name] = {"days not fetched": [f"{d:%F}" for d in gone], "days with steps missing": part,
                                    "repeated rows": int(t.duplicated(["station", "local_day", "valid_time"]).sum())}
            one = t.drop_duplicates("local_day")
            last = t[t["step"] == t.groupby("local_day")["step"].transform("max")].drop_duplicates("local_day")
            out["lateness"][name] = {"all": lateness(one["local_day"] - DAY, one["available_at"]),
                                     "by year": {str(y): lateness(g["local_day"] - DAY, g["available_at"]) for y, g in one.groupby(one["local_day"].dt.year)},
                                     "days where an earlier step was uploaded more than an hour after the last": int((last["available_at"] - last["uploaded"] > HOUR).sum()),
                                     "late days": [f"{d:%F}" for d in one.loc[one["available_at"] > (one["local_day"] - DAY + 10 * HOUR).dt.tz_localize(EASTERN), "local_day"]][:40]}
            out["diurnal at KNYC, by local hour: model, observed, model less observed, mean absolute difference"][name] = diurnal(obs, t)
    if (HOT / "observed_missing.parquet").exists():
        out["missing"]["observed"] = pd.read_parquet(HOT / "observed_missing.parquet").to_dict("records")
    (HOT / "coverage.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out["rows"], indent=1))
    print(json.dumps(out["lateness"], indent=1))


if __name__ == "__main__":
    steps = {"stations": stations, "gefs": partial(gridded, "gefs"), "hrrr": partial(gridded, "hrrr"), "report": report}
    for step in sys.argv[1:] or list(steps):
        steps[step]()
