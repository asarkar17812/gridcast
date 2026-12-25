"""Day-ahead weather forecasts for New York City that keep their issue time.

Reference decision: at 10:00 Eastern on day D-1, forecast every hour of local
day D. Each forecast row is taken from one identified model run initialised by
01 UTC on D-1. Keep the rows with ``available_at <= decision time``: a row that
fails this, or has no ``available_at``, could not have been used.

Two forecast sources:

* ``ecmwf_ifs`` - ECMWF IFS 9 km, hourly, Open-Meteo Single Runs API. Starts
  2024-03-14. Open-Meteo describes the early runs as hindcasts with cycle 49R1,
  which only became operational at 06 UTC on 2024-11-12: before that, nobody
  could have had these exact numbers. Those rows carry ``hindcast = True`` and
  no ``available_at``. Every other run counts as available 12 h after its start.
  The 9 km data became open data on 2025-10-01; earlier it was a licensed feed.
* ``nbm`` - NWS National Blend of Models, NBS station bulletin for Central Park
  (KNYC), Iowa Environmental Mesonet archive. Covers the whole study window, as
  issued. 3-hourly; the hours between are interpolated inside a single run, so
  no later run is mixed in, and carry ``interpolated = True``. The product was
  upgraded several times (v5.0 in May 2026), so its bias is not constant.
  ``available_at`` comes from the upload time of the original bulletin in NOAA's
  public bucket. That is an upper bound: other NWS feeds may have had it sooner.

The Open-Meteo "Previous Runs" product is deliberately not used:
``previous_dayN`` at valid hour V comes from the run at floor6h(V - 24N hours),
so ``previous_day1`` reads runs that start after the decision time.

Observed weather (ERA5 plus the KNYC station thermometer) is for description
and verification only. It is never a model input.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
from requests.adapters import HTTPAdapter, Retry

from gridcast.ingestion import bronze
from gridcast.timeutil import EASTERN

SOURCE = "weather"
LAT, LON = 40.7128, -74.0060
SINGLE_RUNS = "https://single-runs-api.open-meteo.com/v1/forecast"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request"
NBM_BUCKET = "https://noaa-nbm-grib2-pds.s3.amazonaws.com"

VARIABLES = [
    "temperature_2m",  # deg C
    "dew_point_2m",  # deg C
    "relative_humidity_2m",  # %
    "wind_speed_10m",  # m/s
    "cloud_cover",  # %
    "shortwave_radiation",  # W/m2, mean over the hour ending at valid_time
]
POINT = {
    "latitude": LAT,
    "longitude": LON,
    "hourly": ",".join(VARIABLES),
    "wind_speed_unit": "ms",
    "timezone": "GMT",
}

# Hours from initialisation until the run can safely be assumed downloadable.
# ecmwf_ifs: worst 00 UTC run was 9.9 h (94 runs, 2026-09-22 to 2026-12-24).
# nbm: only for bulletins whose upload time is unknown. Known ones use that time,
# but never less than NBM_FASTEST: they usually appear 1 to 1.5 h after the run.
LATENCY = {"ecmwf_ifs": pd.Timedelta(hours=12), "nbm": pd.Timedelta(hours=6)}
NBM_FASTEST = pd.Timedelta(hours=2)
CYCLE_49R1_OPERATIONAL = pd.Timestamp("2024-11-12 06:00", tz="UTC")
KNOT = 0.514444
AIRPORTS = {"KLGA": "nbm_klga", "KJFK": "nbm_kjfk"}  # same bulletin as KNYC, so same issue and upload times


def local_day_hours(day) -> pd.DatetimeIndex:
    """The 23, 24 or 25 UTC hours that make up one Eastern calendar day."""
    start = pd.Timestamp(day).tz_localize(EASTERN)
    end = (pd.Timestamp(day) + pd.Timedelta(days=1)).tz_localize(EASTERN)
    return pd.date_range(start.tz_convert("UTC"), end.tz_convert("UTC"), freq="h", inclusive="left")


def decision_time(day):
    """10:00 Eastern on the day before ``day`` (a naive Timestamp or DatetimeIndex), in UTC."""
    return (day - pd.Timedelta(hours=14)).tz_localize(EASTERN).tz_convert("UTC")


# --- download -----------------------------------------------------------------


def _have() -> dict[str, dict]:
    return {r["key"]: r for r in bronze.read_manifest(SOURCE)}


def fetch_ecmwf(days: pd.DatetimeIndex) -> list[pd.Timestamp]:
    """Fetch the 00 UTC run of D-1 for every local day D. Returns the missing runs.

    A run is missing when the API says so (HTTP 400 with that reason) or answers
    with nulls only. Neither is stored, so both are asked for again next time.
    """
    have = _have()

    def one(day: pd.Timestamp) -> pd.Timestamp | None:
        run = day - pd.Timedelta(days=1)
        key = f"ecmwf_ifs/{run:%Y%m%d}00"
        if key in have:
            return None
        params = {**POINT, "models": "ecmwf_ifs", "run": f"{run:%Y-%m-%d}T00:00", "forecast_days": 3}
        try:
            response = bronze.get(SINGLE_RUNS, params)
        except requests.HTTPError as exc:
            if exc.response is not None and "model run is not available" in exc.response.text:
                return run
            raise  # any other 400 is a mistake in the request
        hourly = json.loads(response.content)["hourly"]
        if all(value is None for name in VARIABLES for value in hourly[name]):
            return run
        bronze.store(SOURCE, key, ".json", response)
        return None

    with ThreadPoolExecutor(4) as pool:
        return [r for r in pool.map(one, days) if r is not None]


def fetch_yearly(start: str, end: str) -> None:
    """NBM bulletins, ERA5 and station temperature: one request per source and year.

    Each file is cached per end date, and fetched again if it was downloaded
    too early to be complete up to that date.
    """
    have = _have()
    for year in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        first = f"{year - 1}-12-31"  # the first local day needs the run of the day before
        last = min(pd.Timestamp(f"{year}-12-31"), pd.Timestamp(end)) + pd.Timedelta(days=1)
        iem_range = {"sts": f"{first}T00:00Z", "ets": f"{last:%Y-%m-%d}T12:00Z"}
        jobs = {
            "nbm": (f"{IEM}/mos.py", ".csv", {"station": "KNYC", "model": "NBS", **iem_range, "format": "csv"}),
            "asos": (
                f"{IEM}/asos.py",
                ".csv",
                {"station": "NYC", "data": "tmpc", **iem_range, "tz": "UTC", "format": "onlycomma",
                 "missing": "empty", "report_type": "3"},
            ),
            "era5": (
                ARCHIVE,
                ".json",
                {**POINT, "models": "era5", "start_date": first, "end_date": f"{last:%Y-%m-%d}"},
            ),
        }
        for station, name in AIRPORTS.items():
            jobs[name] = (jobs["nbm"][0], ".csv", {**jobs["nbm"][2], "station": station})
        for name, (url, suffix, params) in jobs.items():
            key = f"{name}/{year}_to_{last:%Y%m%d}"
            # ERA5 values stay null for about a week after the day they describe
            complete = (last + pd.Timedelta(days=10 if name == "era5" else 1)).tz_localize("UTC")
            if key not in have or pd.Timestamp(have[key]["retrieved_at"]) < complete:
                bronze.store(SOURCE, key, suffix, bronze.get(url, params))


def _uploads_path():
    return bronze.BRONZE / SOURCE / "nbm_upload_times.csv"


def read_nbm_uploads() -> dict[pd.Timestamp, pd.Timestamp]:
    """Upload time per bulletin looked up so far, NaT where the bucket has no copy."""
    if not _uploads_path().exists():
        return {}
    table = pd.read_csv(_uploads_path())
    return dict(zip(pd.to_datetime(table["run"], utc=True), pd.to_datetime(table["uploaded"], utc=True)))


def fetch_nbm_uploads(start: str, end: str) -> list[pd.Timestamp]:
    """Look up when the bulletins we use were uploaded. Returns those that missed the decision.

    When one was late the next older one is looked up as well, and so on.
    """
    days, native = pd.date_range(start, end), load_nbm(start, end)
    runs = pd.DatetimeIndex(sorted(native.dropna(subset=["temperature_2m"])["run"].unique()))
    uploads = read_nbm_uploads()
    session = requests.Session()
    session.headers["User-Agent"] = bronze.USER_AGENT
    retry = Retry(4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retry))

    def one(run: pd.Timestamp) -> dict:
        # HEAD only: each file holds every US station and is about 30 MB
        r = session.head(f"{NBM_BUCKET}/blend.{run:%Y%m%d}/{run:%H}/text/blend_nbstx.t{run:%H}z", timeout=30)
        if r.status_code != 404:
            r.raise_for_status()
        return {"run": run, "uploaded": pd.to_datetime(r.headers.get("Last-Modified"), utc=True)}

    while True:
        chosen = {choose_nbm_run(day, runs, uploads) for day in days} - {None}
        todo = sorted(chosen - set(uploads))
        if not todo:
            break
        with ThreadPoolExecutor(4) as pool:
            new = pd.DataFrame(pool.map(one, todo))
        uploads.update(zip(new["run"], new["uploaded"]))
        # a recent bulletin without a copy may just be late, so it is asked for again next time
        settled = new["uploaded"].notna() | (new["run"] < pd.Timestamp.now("UTC") - pd.Timedelta(days=3))
        new[settled].to_csv(_uploads_path(), mode="a", header=not _uploads_path().exists(), index=False)

    newest = {day: choose_nbm_run(day, runs, {}) for day in days}  # as if none had been late
    return [r for day, r in newest.items() if r is not None and nbm_available_at(r, uploads) > decision_time(day)]


# --- parse --------------------------------------------------------------------


def read_open_meteo(row: dict) -> pd.DataFrame:
    body = json.loads((bronze.ROOT / row["path"]).read_bytes())
    if body["hourly_units"]["wind_speed_10m"] != "m/s" or body["utc_offset_seconds"] != 0:
        raise ValueError(f"unexpected units or timezone in {row['path']}")
    frame = pd.DataFrame(body["hourly"])
    frame.index = pd.DatetimeIndex(pd.to_datetime(frame.pop("time")), name="valid_time").tz_localize("UTC")
    return frame[VARIABLES].astype(float)


def _stamp(
    frame: pd.DataFrame, source: str, run: pd.Timestamp, available_at: pd.Timestamp, day: pd.Timestamp, sha: str
) -> pd.DataFrame:
    out = frame.rename_axis("valid_time").reset_index()
    out.insert(0, "source", source)
    out.insert(1, "local_day", day)
    out.insert(2, "run_time", run)
    out.insert(3, "available_at", available_at)
    out.insert(5, "lead_hours", ((out["valid_time"] - run) / pd.Timedelta(hours=1)).astype(int))
    out["source_sha"] = sha[:12]
    return out


def parse_ecmwf_run(row: dict) -> pd.DataFrame:
    run = pd.Timestamp(row["key"].split("/")[1][:8]).tz_localize("UTC")
    day = run.tz_localize(None) + pd.Timedelta(days=1)
    hourly = read_open_meteo(row).reindex(local_day_hours(day))
    out = _stamp(hourly, "ecmwf_ifs", run, run + LATENCY["ecmwf_ifs"], day, row["sha256"])
    out["interpolated"] = False
    out["hindcast"] = run < CYCLE_49R1_OPERATIONAL
    # Hindcasts did not exist at the decision time and differ from the live run (about 0.9 C warmer at
    # 00Z and 03Z, smaller error), so they get no available_at and "available_at <= decision" drops them.
    out["available_at"] = out["available_at"].mask(out["hindcast"])
    return out


def read_nbm(row: dict) -> pd.DataFrame:
    """Every 3-hourly bulletin value in one yearly file, in the units of VARIABLES."""
    raw = pd.read_csv(bronze.ROOT / row["path"], usecols=["runtime", "ftime", "tmp", "dpt", "wsp", "sky"])
    return pd.DataFrame(
        {
            "run": pd.to_datetime(raw["runtime"]).dt.tz_localize("UTC"),
            "valid_time": pd.to_datetime(raw["ftime"]).dt.tz_localize("UTC"),
            "temperature_2m": (raw["tmp"] - 32) * 5 / 9,
            "dew_point_2m": (raw["dpt"] - 32) * 5 / 9,
            "wind_speed_10m": raw["wsp"] * KNOT,
            "cloud_cover": raw["sky"].astype(float),
            "sha": row["sha256"],
        }
    )


def load_nbm(start: str, end: str, name: str = "nbm") -> pd.DataFrame:
    native = pd.concat([read_nbm(r) for r in _yearly(name, start, end)], ignore_index=True)
    return native.drop_duplicates(["run", "valid_time"])


def nbm_available_at(run: pd.Timestamp, uploads: dict) -> pd.Timestamp:
    uploaded = uploads.get(run)
    return run + LATENCY["nbm"] if pd.isna(uploaded) else max(run + NBM_FASTEST, uploaded)


def choose_nbm_run(day: pd.Timestamp, runs: pd.DatetimeIndex, uploads: dict) -> pd.Timestamp | None:
    """The newest of the sorted ``runs`` initialised by 01 UTC on D-1 and available at the decision.

    If none was available in time, the newest one anyway: its ``available_at`` shows it was late.
    """
    cutoff = (day - pd.Timedelta(days=1) + pd.Timedelta(hours=1)).tz_localize("UTC")
    newest = runs.searchsorted(cutoff, side="right") - 1
    for i in range(newest, -1, -1):
        if nbm_available_at(runs[i], uploads) <= decision_time(day):
            return runs[i]
    return runs[newest] if newest >= 0 else None


def nbm_day_ahead(native: pd.DataFrame, days: pd.DatetimeIndex, uploads: dict | None = None) -> pd.DataFrame:
    """Hourly rows for each local day D from the bulletin picked by ``choose_nbm_run``.

    The cycles were 01/07/13/19 UTC and became 00/06/12/18 UTC on 2026-05-05.
    When the usual bulletin is missing or was late this falls back to an older
    one, never a newer one; its age stays visible in ``run_time``.
    """
    uploads = uploads or {}
    by_run = dict(tuple(native.dropna(subset=["temperature_2m"]).groupby("run")))
    runs = pd.DatetimeIndex(sorted(by_run))
    parts = []
    for day in days:
        run, hours = choose_nbm_run(day, runs, uploads), local_day_hours(day)
        if run is None:
            continue
        one = by_run[run].drop_duplicates("valid_time").set_index("valid_time").sort_index()
        sha = one["sha"].iloc[0]
        one = one.drop(columns=["run", "sha"])
        hourly = one.reindex(one.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours)
        hourly = hourly.reindex(columns=VARIABLES)
        out = _stamp(hourly, "nbm", run, nbm_available_at(run, uploads), day, sha)
        # true if any value is filled in, also where the bulletin has the hour but not that value
        out["interpolated"] = one.reindex(hours).isna().any(axis=1).to_numpy()
        out["hindcast"] = False
        parts.append(out)
    return pd.concat(parts, ignore_index=True)


def parse_station(row: dict) -> pd.Series:
    """KNYC routine reports are taken at :51, so each is assigned to the next full hour."""
    raw = pd.read_csv(bronze.ROOT / row["path"], usecols=["valid", "tmpc"]).dropna()
    hour = pd.to_datetime(raw["valid"]).dt.round("h").dt.tz_localize("UTC")
    return pd.Series(raw["tmpc"].to_numpy(dtype=float), index=hour).groupby(level=0).last()


def _yearly(name: str, start: str, end: str) -> list[dict]:
    have = _have()
    rows = []
    for year in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        last = min(pd.Timestamp(f"{year}-12-31"), pd.Timestamp(end)) + pd.Timedelta(days=1)
        rows.append(have[f"{name}/{year}_to_{last:%Y%m%d}"])
    return rows


def load_forecast(start: str, end: str) -> pd.DataFrame:
    """One row per source and hour, for local days start..end that have a run."""
    days = pd.date_range(start, end)
    runs = {f"ecmwf_ifs/{d - pd.Timedelta(days=1):%Y%m%d}00" for d in days}
    parts = [parse_ecmwf_run(r) for key, r in _have().items() if key in runs]
    parts.append(nbm_day_ahead(load_nbm(start, end), days, read_nbm_uploads()))
    out = pd.concat(parts, ignore_index=True)
    return out.sort_values(["source", "valid_time"], ignore_index=True)


def load_all_leads(start: str, end: str) -> pd.DataFrame:
    """Temperature at every lead of the stored runs, hindcasts excluded, to check that error grows with lead."""
    ecmwf = []
    for key, row in _have().items():
        if key.startswith("ecmwf_ifs/") and pd.Timestamp(key[-10:-2], tz="UTC") >= CYCLE_49R1_OPERATIONAL:
            one = read_open_meteo(row)[["temperature_2m"]].reset_index()
            ecmwf.append(one.assign(source="ecmwf_ifs", run=pd.Timestamp(key[-10:-2], tz="UTC")))
    nbm = load_nbm(start, end)
    # one cycle only, so that lead and clock hour line up (01 UTC ran until 2026-05-05)
    nbm = nbm[nbm["run"].dt.hour == 1].assign(source="nbm")
    out = pd.concat([*ecmwf, nbm[["valid_time", "temperature_2m", "source", "run"]]], ignore_index=True)
    out["lead_hours"] = (out["valid_time"] - out["run"]) / pd.Timedelta(hours=1)
    return out


def load_observed(start: str, end: str) -> pd.DataFrame:
    """One row per hour of the window: ERA5 variables plus ``station_temperature_2m``."""
    hours = pd.date_range(local_day_hours(start)[0], local_day_hours(end)[-1], freq="h", name="valid_time")
    era5 = pd.concat([read_open_meteo(r) for r in _yearly("era5", start, end)])
    station = pd.concat([parse_station(r) for r in _yearly("asos", start, end)])
    out = era5[~era5.index.duplicated()].reindex(hours)
    out["station_temperature_2m"] = station[~station.index.duplicated()].reindex(hours)
    return out.reset_index()
