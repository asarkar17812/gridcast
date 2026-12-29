"""Inputs of the load model for the ten other zones of NYISO, June 2001 to 2014 and 2023 to November 2026. For docs/next_ideas.md; nothing here runs live.

    python scripts/all_zones.py download    station bulletins and measured highs and lows for nine stations, into data/research
    python scripts/all_zones.py inputs      the same inputs as the city's, one table a zone
    python scripts/all_zones.py download_recent    then inputs_recent: the same for 2023 to November 2026, 2021 and 2022 stay closed

Load and load forecasts of every zone are in the files that ``first_years.py download`` and ``older_years.py download`` fetch. The inputs are
those of ``first_years.py``: the GFS station bulletin in place of the National Blend, a second bulletin (NAM) in place of NYISO's own weather
forecast, measured highs and lows in place of its record, and no rooftop solar. Each zone has one station, and two zones share one.
From 2023 on nothing stands in for anything: they are the sources of ``load_inputs.py``, with one station a zone in place of three.

NYISO's values stay in data/research, which git ignores.
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import older_years as oy  # noqa: E402  (first: it keeps the number of threads down)
import pandas as pd  # noqa: E402

import holiday_check as old  # noqa: E402
from gridcast import load_inputs, panel  # noqa: E402
from gridcast.ingestion import bronze, nyiso, weather  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
START, END = "2001-06-21", "2014-12-31"
YEARS = range(2001, 2015)
CITY = "N.Y.C."
# zone in the load files -> its name in the forecast files, and its station
ZONES = {"WEST": ("West", "BUF"), "GENESE": ("Genese", "ROC"), "CENTRL": ("Centrl", "SYR"), "NORTH": ("North", "MSS"), "MHK VL": ("Mhk Vl", "RME"),
         "CAPITL": ("Capitl", "ALB"), "HUD VL": ("Hud Vl", "POU"), "MILLWD": ("Millwd", "HPN"), "DUNWOD": ("Dunwod", "HPN"), "LONGIL": ("Longil", "ISP")}
STATIONS = {s: (f"K{s}",) for _, s in ZONES.values()} | {"RME": ("KUCA", "KRME")}  # the airport of Utica closed in 2007, and that of Rome took its place
HOME = old.HOME / "zones"


def download() -> None:
    def bulletin(job: tuple[str, str, int]) -> None:
        model, station, year = job
        key = f"{model}/{station}/{year}"
        if bronze.latest("mos", key):
            return
        query = {"station": station, "model": model, "sts": f"{year - 1}-12-30T00:00Z", "ets": f"{year + 1}-01-01T00:00Z", "format": "csv"}
        bronze.store("mos", key, ".csv", bronze.get(f"{weather.IEM}/mos.py", query))

    def record(year: int) -> None:
        if not bronze.latest("iem", f"zones/{year}"):
            query = {"network": "NY_ASOS", "stations": [s[1:] for group in STATIONS.values() for s in group], "year1": year, "month1": 1, "day1": 1, "year2": year, "month2": 12, "day2": 31,
                     "var": ["max_temp_f", "min_temp_f", "max_dewpoint_f", "min_dewpoint_f"], "format": "csv", "na": "blank"}
            bronze.store("iem", f"zones/{year}", ".csv", bronze.get(old.WEATHER, query))

    with old.apart(), ThreadPoolExecutor(4) as pool:
        list(pool.map(record, YEARS))
        list(pool.map(bulletin, [(m, s, y) for y in YEARS for m in ("GFS", "NAM") for group in STATIONS.values() for s in group]))


# --- tables in the form that load_inputs expects ------------------------------


def bulletins(model: str, site: str) -> pd.DataFrame:
    """Every value of the bulletins of 00 UTC for one place, from whichever of its stations has them."""
    parts = []
    for station in STATIONS[site]:
        with old.apart():
            rows = [r for r in bronze.read_manifest("mos") if r["key"].startswith(f"{model}/{station}/") and (bronze.ROOT / r["path"]).stat().st_size > 400]
        if rows:
            parts.append(oy.mos(model, station, range(min(int(r["key"][-4:]) for r in rows), YEARS[-1] + 1)))
    return pd.concat(parts).drop_duplicates(["run", "valid_time"], keep="last")


def highs_and_lows(site: str) -> pd.DataFrame:
    """What the second model expected for each day and the day before, as in first_years.py."""
    runs, parts = dict(tuple(bulletins("NAM", site).groupby("run"))), []
    for day in pd.date_range(START, END):
        run = (day - DAY).tz_localize("UTC")
        if run not in runs:
            continue
        one = runs[run].set_index("valid_time").sort_index()
        for date in (day - DAY, day):
            hours = weather.local_day_hours(date)
            v = one[["temperature_2m", "dew_point_2m"]].reindex(one.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours).dropna()
            if len(v) >= 18:
                wet = load_inputs.wet_bulb(v["temperature_2m"], v["dew_point_2m"])
                parts.append({"site": site, "date": date, "kind": "forecast", "tmax": v["temperature_2m"].max(), "tmin": v["temperature_2m"].min(), "wbmax": wet.max(), "wbmin": wet.min(), "file_date": day - DAY})
    return pd.DataFrame(parts)


def measured(site: str) -> pd.DataFrame:
    with old.apart():
        rows = [r for r in bronze.read_manifest("iem") if r["key"].startswith("zones/")]
    d = pd.concat([pd.read_csv(bronze.ROOT / r["path"], parse_dates=["day"]) for r in rows])
    d = d[d["station"].isin([s[1:] for s in STATIONS[site]])].dropna(subset=["max_temp_f", "min_temp_f"]).drop_duplicates("day", keep="last").rename(columns={"day": "date"})
    c = {k: (d[f"{k}_f"] - 32) * 5 / 9 for k in ("max_temp", "min_temp", "max_dewpoint", "min_dewpoint")}
    dew = (c["max_dewpoint"] + c["min_dewpoint"]) / 2
    out = pd.DataFrame({"site": site, "date": d["date"], "kind": "actual", "tmax": c["max_temp"], "tmin": c["min_temp"], "wbmax": load_inputs.wet_bulb(c["max_temp"], dew),
                        "wbmin": load_inputs.wet_bulb(c["min_temp"], pd.concat([dew, c["min_temp"]], axis=1).min(axis=1)), "file_date": d["date"] + DAY})
    return out[out["tmax"].between(-45, 45) & out["tmin"].between(-45, 45)]


def _load_month(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load", row)
    return f.loc[f["zone"].isin(ZONES), ["zone", "valid_time", "value"]]


def _ahead_month(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load_forecast", row)
    return f.loc[f["zone"].isin([n for n, _ in ZONES.values()] + ["NYISO"]), ["zone", "file_date", "file_mtime", "local_time", "valid_time", "value"]]


def build(zone: str, load: pd.DataFrame, ahead: pd.DataFrame, blend: pd.DataFrame, wx: pd.DataFrame) -> pd.DataFrame:
    """The inputs of one zone, by the code that makes the city's. That code looks for the city's name, so the zone takes it."""
    name = ZONES[zone][0]
    index = pd.date_range(pd.Timestamp(START, tz=EASTERN), pd.Timestamp(END, tz=EASTERN) + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC")
    y = load[load["zone"] == zone].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    same = y.groupby((y != y.shift()).cumsum()).transform("size")
    p = pd.DataFrame({"load": y.where((same < 3) & (y > 0)).reindex(index)}, index=index.rename("valid_time"))
    local = index.tz_convert(EASTERN)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    p["decision_time"] = panel.decision_time(p["local_day"]).to_numpy()
    p["decision_time"] = p["decision_time"].dt.tz_localize("UTC")
    files = ahead[ahead["zone"].isin([name, "NYISO"])]
    files = files.assign(zone=files["zone"].where(files["zone"] == "NYISO", CITY))
    files["file_mtime"] = oy.unstamped(files["file_mtime"], files["file_date"])
    none = pd.DataFrame({"valid_time": index, "solar": 0.0, "file_date": p["local_day"].to_numpy(), "posted": p["local_day"].to_numpy() - 2 * DAY})
    wx = wx.assign(posted=wx["file_date"] + pd.Timedelta(hours=8))
    return load_inputs.build(p, {"iso_files": files, "iso_weather": wx, "blend": blend, "solar": none})


def inputs() -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    months = pd.period_range(START, END, freq="M").strftime("%Y%m")
    with old.apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    sites, days = list(STATIONS), pd.date_range(START, END)
    with ProcessPoolExecutor(oy.CORES) as pool:
        load, ahead = (pd.concat(pool.map(f, [rows[f"{name}/{m}"] for m in months]), ignore_index=True) for f, name in ((_load_month, "load"), (_ahead_month, "load_forecast")))
        blend = dict(zip(sites, pool.map(oy.day_ahead, pool.map(bulletins, ["GFS"] * len(sites), sites), sites, [days] * len(sites))))
        second = dict(zip(sites, pool.map(highs_and_lows, sites)))
        jobs = {z: pool.submit(build, z, load[load["zone"] == z], ahead[ahead["zone"].isin([n, "NYISO"])], blend[s], pd.concat([second[s], measured(s)], ignore_index=True)) for z, (n, s) in ZONES.items()}
        for zone, job in jobs.items():
            job.result().to_parquet(HOME / f"{zone}.parquet")


# --- 2023 to November 2026 ---------------------------------------------------

RECENT = ("2023-01-01", "2026-11-30")
AIRPORT = {s: (f"K{s}", s) for s in STATIONS} | {"RME": ("KRME", "UCA")}  # in the National Blend, and in NYISO's own weather forecast


def download_recent() -> None:
    def bulletin(job: tuple[str, int]) -> None:
        station, year = job
        if not bronze.latest("mos", f"NBS/{station}/{year}"):
            last = min(pd.Timestamp(f"{year}-12-31"), pd.Timestamp(RECENT[1])) + DAY
            query = {"station": station, "model": "NBS", "sts": f"{year - 1}-12-31T00:00Z", "ets": f"{last:%Y-%m-%d}T12:00Z", "format": "csv"}
            bronze.store("mos", f"NBS/{station}/{year}", ".csv", bronze.get(f"{weather.IEM}/mos.py", query))

    with old.apart(), ThreadPoolExecutor(4) as pool:
        list(pool.map(bulletin, [(k, y) for y in range(2023, 2027) for k, _ in AIRPORT.values()]))
        for year in range(2023, 2027):
            span = f"{year}-01-01", min(f"{year}-12-31", RECENT[1])
            for report in ("iso_weather", "solar_forecast"):
                nyiso.fetch_portal_range(report, *span)
                nyiso.portal_posted(report, *span)


def upload_times(runs: pd.DatetimeIndex) -> dict[pd.Timestamp, pd.Timestamp]:
    """When each bulletin came out, from the city's inputs: a bulletin holds every station, so the time is the same. The city's took the newest
    bulletin that was out. One that is newer than the one it took had not come out by 10:00."""
    blend = pd.read_parquet(bronze.SILVER / "load_blend.parquet", columns=["local_day", "available_at"]).groupby("local_day")["available_at"].first()
    out = {}
    for day, at in blend.dropna().items():
        known = runs[(runs <= (day - DAY + pd.Timedelta(hours=1)).tz_localize("UTC")) & (runs > (day - 3 * DAY).tz_localize("UTC"))]
        for run in known[known + weather.NBM_FASTEST > at]:
            out[run] = weather.decision_time(day) + DAY
        if (known + weather.NBM_FASTEST <= at).any():
            out[known[known + weather.NBM_FASTEST <= at][-1]] = at
    return out


def blend_of(site: str) -> pd.DataFrame:
    with old.apart():
        rows = [r for r in bronze.read_manifest("mos") if r["key"].startswith(f"NBS/{AIRPORT[site][0]}/")]
    native = pd.concat([weather.read_nbm(r) for r in rows], ignore_index=True).drop_duplicates(["run", "valid_time"])
    runs = pd.DatetimeIndex(sorted(native.dropna(subset=["temperature_2m"])["run"].unique()))
    return weather.nbm_day_ahead(native, pd.date_range(*RECENT), upload_times(runs)).assign(site=site)


def portal(report: str) -> pd.DataFrame:
    """NYISO's weather forecast for every station, or its solar forecast for every zone, with the time of posting. As in load_inputs.py."""
    with old.apart():
        rows = [r for r in bronze.read_manifest(nyiso.SOURCE) if r["key"].startswith(f"portal/{report}/")]
        posted = pd.concat([nyiso.portal_posted(report, f"{y}-01-01", min(f"{y}-12-31", RECENT[1])) for y in range(2023, 2027)])
    parts = []
    for row in rows:
        date = pd.Timestamp(row["key"][-8:])
        raw = pd.read_csv(bronze.ROOT / row["path"])
        if report == "iso_weather":
            f = pd.DataFrame({"site": raw["Station ID"], "date": pd.to_datetime(raw["Vintage Date"]), "kind": raw["Vintage"].str.lower()})
            for name, column in zip(load_inputs.WX, ["Max Temp", "Min Temp", "Max Wet Bulb", "Min Wet Bulb"]):
                f[name] = (raw[column] - 32) * 5 / 9
        else:
            offset = pd.to_timedelta(raw["Time Zone"].map({"EST": 5, "EDT": 4}), unit="h")
            f = pd.DataFrame({"zone": raw["Zone Name"], "valid_time": (pd.to_datetime(raw["Time Stamp"]) + offset).dt.tz_localize("UTC"), "solar": raw["MW Value"]})
        parts.append(f.assign(file_date=date, posted=posted.get(date, pd.NaT)))
    return pd.concat(parts, ignore_index=True)


def build_recent(zone: str, load: pd.DataFrame, ahead: pd.DataFrame, blend: pd.DataFrame, wx: pd.DataFrame, solar: pd.DataFrame) -> pd.DataFrame:
    index = pd.date_range(pd.Timestamp(RECENT[0], tz=EASTERN), pd.Timestamp(RECENT[1], tz=EASTERN) + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC")
    y = load.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    same = y.groupby((y != y.shift()).cumsum()).transform("size")
    p = pd.DataFrame({"load": y.where((same < 3) & (y > 0)).reindex(index)}, index=index.rename("valid_time"))
    local = index.tz_convert(EASTERN)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    p["decision_time"] = panel.decision_time(p["local_day"]).dt.tz_localize("UTC")
    files = ahead.assign(zone=ahead["zone"].where(ahead["zone"] == "NYISO", CITY))
    return load_inputs.build(p, {"iso_files": files, "iso_weather": wx, "blend": blend, "solar": solar})


def inputs_recent() -> None:
    (HOME / "recent").mkdir(parents=True, exist_ok=True)
    load = pd.read_parquet(bronze.SILVER / "nyiso_load.parquet", columns=["zone", "valid_time", "value"])
    ahead = pd.read_parquet(bronze.SILVER / "nyiso_load_forecast.parquet", columns=["zone", "file_date", "file_mtime", "local_time", "valid_time", "value"])
    wx, solar = portal("iso_weather"), portal("solar_forecast")
    with ProcessPoolExecutor(oy.CORES) as pool:
        blend = dict(zip(STATIONS, pool.map(blend_of, STATIONS)))
        jobs = {z: pool.submit(build_recent, z, load[load["zone"] == z], ahead[ahead["zone"].isin([n, "NYISO"])], blend[s], wx[wx["site"] == AIRPORT[s][1]], solar[solar["zone"] == z]) for z, (n, s) in ZONES.items()}
        for zone, job in jobs.items():
            job.result().to_parquet(HOME / "recent" / f"{zone}.parquet")


@lru_cache
def table(zone: str, years: str = "old") -> pd.DataFrame:
    return pd.read_parquet(HOME / ("recent" if years == "recent" else "") / f"{zone}.parquet")


if __name__ == "__main__":
    {"download": download, "inputs": inputs, "download_recent": download_recent, "inputs_recent": inputs_recent}[sys.argv[1]]()
