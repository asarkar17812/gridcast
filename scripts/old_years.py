"""The load model's inputs for October 2008 to December 2020, so that ideas can be tested on years not used for that before.

    python scripts/old_years.py download    about 4,700 small files and 200 MB, into data/research/old_years
    python scripts/old_years.py build       one table with the columns of data/silver/load_inputs.parquet

The same inputs as in src/gridcast/load_inputs.py, known by 10:00 New York time on the day before, with three differences:

- The National Blend starts later, so its place is taken by the National Weather Service's GFS MOS bulletins (run of 00 UTC on
  the day before, taken as known six hours after its start). They give cloud in five classes, read as 0, 20, 40, 70 and 100%.
- NYISO's rooftop-solar forecast does not go back this far. Its column is 0.
- NYISO's weather file is usually written at 08:00 each day. Its list shows when. For part of 2019 and 2020 the list shows only
  a later upload, so these files count as known at 08:00.

The years end before the closed data of 2021 and 2022. NYISO's values stay in data/research, which is not in version control.
"""
import json
import sys
import threading
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import load_inputs  # noqa: E402
from gridcast.ingestion import bronze, nyiso, weather  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
START, FIRST, END = "2008-09-10", "2008-10-01", "2020-12-31"  # NYISO's weather files start on 8 September 2008
HOME = bronze.ROOT / "data" / "research" / "old_years"
INPUTS = HOME / "inputs.parquet"
MOS = "https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py"
CLOUD = {"CL": 0.0, "FW": 20.0, "SC": 40.0, "BK": 70.0, "OV": 100.0}
REPORTS = ("load", "load_forecast")


@contextmanager
def apart():
    """Keep these files away from the ones the daily forecast reads."""
    before, bronze.BRONZE = bronze.BRONZE, HOME / "bronze"
    try:
        yield
    finally:
        bronze.BRONZE = before


# --- download -----------------------------------------------------------------


def _weather_files(year: int) -> None:
    """NYISO's daily weather files of a year, four at a time over kept connections."""
    folder = HOME / "nyiso_weather"
    folder.mkdir(parents=True, exist_ok=True)
    query = {"postingName": nyiso.PORTAL_NAMES["iso_weather"], "formats": "CSV", "startDate": max(f"{year}-01-01", START), "endDate": f"{year}-12-31"}
    jobs = {p["fileDate"]: p["fileUrl"] for p in bronze.get(nyiso.PORTAL_LIST, query).json()}
    if any(not u.startswith(nyiso.PORTAL_FILES) for u in jobs.values()):
        raise ValueError("unexpected file host")
    local = threading.local()

    def one(item: tuple[str, str]) -> None:
        path = folder / f"{item[0]}.csv"
        if path.exists():
            return
        if not hasattr(local, "session"):
            local.session = requests.Session()
            local.session.headers["User-Agent"] = bronze.USER_AGENT
            local.session.mount("https://", requests.adapters.HTTPAdapter(max_retries=requests.adapters.Retry(5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
        reply = local.session.get(item[1], timeout=60)
        reply.raise_for_status()
        path.write_bytes(reply.content)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, sorted(jobs.items())))


def download() -> None:
    with apart():
        nyiso.fetch(list(REPORTS), START[:7], END[:7])
        for site in load_inputs.SITES:
            for year in range(int(START[:4]), int(END[:4]) + 1):
                key = f"mos/K{site}/{year}"
                if not bronze.latest("iem", key):
                    query = {"station": f"K{site}", "model": "GFS", "sts": f"{year}-01-01T00:00Z", "ets": f"{year}-12-31T23:00Z", "format": "csv"}
                    bronze.store("iem", key, ".csv", bronze.get(MOS, query))
    for year in range(int(START[:4]), int(END[:4]) + 1):
        _weather_files(year)
    posted()


# --- tables -------------------------------------------------------------------


def _month(job: tuple[str, dict]) -> pd.DataFrame:
    f = nyiso.parse_month(*job)
    return f.loc[f["zone"].isin(["N.Y.C.", "NYISO"]), ["zone", "file_date", "file_mtime", "local_time", "valid_time", "value"]]


def nyiso_tables() -> tuple[pd.Series, pd.DataFrame]:
    """Load by hour, without stuck or empty values, and every forecast file with the time it was written."""
    months = [p.strftime("%Y%m") for p in pd.period_range(START, END, freq="M")]
    with apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    with ProcessPoolExecutor(4) as pool:
        load, ahead = (pd.concat(pool.map(_month, [(r, rows[f"{r}/{m}"]) for m in months])) for r in REPORTS)
    load = load[load["zone"] == "N.Y.C."].drop_duplicates("valid_time", keep="last").set_index("valid_time")["value"].sort_index()
    same = load.groupby((load != load.shift()).cumsum()).transform("size")  # three or more equal values: a stuck meter
    return load.where((same < 3) & (load > 500)), ahead


def mos_bulletins(site: str) -> pd.DataFrame:
    """GFS MOS for one station in the shape that ``weather.nbm_day_ahead`` reads."""
    with apart():
        files = [bronze.ROOT / r["path"] for r in bronze.read_manifest("iem") if r["key"].startswith(f"mos/K{site}/")]
    raw = pd.concat([pd.read_csv(f, usecols=["runtime", "ftime", "tmp", "dpt", "cld", "wsp"], low_memory=False) for f in files])
    run, valid = (pd.to_datetime(raw[c]).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    out = pd.DataFrame({"run": run, "valid_time": valid, "temperature_2m": (raw["tmp"] - 32) * 5 / 9, "dew_point_2m": (raw["dpt"] - 32) * 5 / 9,
                        "wind_speed_10m": raw["wsp"] * weather.KNOT, "cloud_cover": raw["cld"].str.strip().map(CLOUD), "sha": ""})
    return out[out["run"].dt.hour.isin([0, 6, 12, 18])].drop_duplicates(["run", "valid_time"])


def posted() -> pd.Series:
    """When NYISO's list says each weather file was posted. The list is kept after the first call."""
    with apart():
        return pd.concat([nyiso.portal_posted("iso_weather", max(f"{y}-01-01", START), f"{y}-12-31") for y in range(int(START[:4]), int(END[:4]) + 1)])


def known_from(times: pd.Series) -> pd.Series:
    """When each weather file counts as known: when it was posted, or at 08:00 if the list shows only an upload on a later day."""
    day = times.index.to_series()
    return times.where(times < day + DAY, day + pd.Timedelta(hours=8))


def nyiso_weather() -> pd.DataFrame:
    parts, known = [], known_from(posted())
    for path in sorted(p for p in (HOME / "nyiso_weather").glob("*.csv") if p.stem >= START):
        date, raw = pd.Timestamp(path.stem), pd.read_csv(path)
        raw = raw[raw["Station ID"].isin(load_inputs.SITES)]
        f = pd.DataFrame({"site": raw["Station ID"], "date": pd.to_datetime(raw["Vintage Date"]), "kind": raw["Vintage"].str.lower()})
        for name, column in zip(load_inputs.WX, ["Max Temp", "Min Temp", "Max Wet Bulb", "Min Wet Bulb"]):
            f[name] = (pd.to_numeric(raw[column], errors="coerce") - 32) * 5 / 9
        parts.append(f.assign(file_date=date, posted=known[date]))
    return pd.concat(parts, ignore_index=True)


def build() -> pd.DataFrame:
    load, ahead = nyiso_tables()
    hours = pd.date_range(pd.Timestamp(START, tz=EASTERN), pd.Timestamp(END, tz=EASTERN) + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC")
    p = pd.DataFrame({"load": load.reindex(hours)}, index=hours.rename("valid_time"))
    local = p.index.tz_convert(EASTERN)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    p["decision_time"] = weather.decision_time(pd.DatetimeIndex(p["local_day"]))
    days = pd.DatetimeIndex(p["local_day"].unique())
    blend = pd.concat([weather.nbm_day_ahead(mos_bulletins(site), days, {}).assign(site=site) for site in load_inputs.SITES])
    no_sun = pd.DataFrame({"valid_time": pd.DatetimeIndex([], tz="UTC"), "solar": [], "posted": pd.DatetimeIndex([]), "file_date": pd.DatetimeIndex([])})
    x = load_inputs.build(p, {"iso_files": ahead, "iso_weather": nyiso_weather(), "solar": no_sun, "blend": blend}).assign(solar=0.0)
    return x[x["local_day"] >= FIRST]


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download()
    elif sys.argv[1:] == ["build"]:
        x = build()
        x.to_parquet(INPUTS)
        print(f"{len(x):,} hours; share missing: " + json.dumps(x[["load", "iso", "nyiso_tmax", "blend_tmax", "miss_hour_28d"]].isna().mean().round(4).to_dict()))
    else:
        sys.exit(__doc__)
