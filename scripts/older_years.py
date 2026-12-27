"""Gridcast's 10:00 forecast made again for 2010 to 2019, from what was public then. For docs/range_width.md; nothing here runs live.

    python scripts/older_years.py download    load, load forecasts, NYISO's weather forecast and two station bulletins, October 2008 to 2019, into data/research
    python scripts/older_years.py inputs      the inputs of the load model for those years
    python scripts/older_years.py forecasts   the frozen average, refitted every month on the three years before it

What differs from the live forecast, because it did not exist or was not kept:

- the weather bulletin is the National Weather Service's GFS one of 00 UTC, in place of its blend of models
- there is no rooftop-solar forecast: it is set to zero
- training holds three years at most, and at least fifteen months

The models are those of ``load_models``, unchanged. NYISO's values stay in data/research, which git ignores.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import io  # noqa: E402
import sys  # noqa: E402
import zipfile  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor  # noqa: E402
from datetime import datetime  # noqa: E402
from functools import partial  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import holiday_check as old  # noqa: E402
from gridcast import load_inputs, load_models, panel  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso, weather  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
START, END = "2008-10-01", "2019-12-31"  # NYISO's weather files begin in October 2008. The end is before the pandemic and clear of the sealed 2021 and 2022
FIRST = pd.Period("2010-01", "M")  # the first month forecast: fifteen months of training
MEMORY = pd.DateOffset(years=3)
STATIONS = {"NYC": "KNYC", "LGA": "KLGA", "JFK": "KJFK"}
SKY = {"CL": 0.0, "FW": 19.0, "SC": 44.0, "BK": 75.0, "OV": 100.0}  # percent of the sky, middle of each class
# Hurricane Sandy: power cuts from 29 October 2012, not a matter of forecasting load. Neither fitted on nor scored
SANDY = (pd.Timestamp("2012-10-28"), pd.Timestamp("2012-11-30"))
CORES = 4


# --- download -----------------------------------------------------------------


def download() -> None:
    months = [p.strftime("%Y%m") for p in pd.period_range(START, END, freq="M")]
    with old.apart():
        nyiso.fetch(["load", "load_forecast"], START[:7], END[:7])

        def month(m: str) -> None:
            if not bronze.latest(nyiso.SOURCE, f"weather/{m}"):
                reply = bronze.get(f"{nyiso.BASE}/lfweather/{m}01lfweather_csv.zip")
                if not reply.content.startswith(b"PK"):
                    raise RuntimeError(f"not a zip: weather {m}")
                bronze.store(nyiso.SOURCE, f"weather/{m}", ".zip", reply)

        with ThreadPoolExecutor(6) as pool:
            list(pool.map(month, months))
        for model in ("GFS", "NAM"):
            for site, station in STATIONS.items():
                for year in range(int(START[:4]), int(END[:4]) + 1):
                    key = f"{model}/{site}/{year}"
                    if not bronze.latest("mos", key):
                        query = {"station": station, "model": model, "sts": f"{year - 1}-12-30T00:00Z", "ets": f"{year + 1}-01-01T00:00Z", "format": "csv"}
                        bronze.store("mos", key, ".csv", bronze.get(f"{weather.IEM}/mos.py", query))


# --- tables in the form that load_inputs expects ------------------------------


def _load_month(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load", row)
    return f.loc[f["zone"] == "N.Y.C.", ["valid_time", "value"]]


def _ahead_month(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load_forecast", row)
    return f.loc[f["zone"].isin(["N.Y.C.", "NYISO"]), ["zone", "file_date", "file_mtime", "local_time", "valid_time", "value"]]


def _weather_month(row: dict) -> pd.DataFrame:
    parts = []
    with zipfile.ZipFile(bronze.ROOT / row["path"]) as z:
        for info in sorted(z.infolist(), key=lambda i: i.filename):
            raw = pd.read_csv(io.BytesIO(z.read(info)), skipinitialspace=True)
            raw = raw.rename(columns=str.strip)
            site = raw["Station ID"].str.strip()
            raw = raw[site.isin(STATIONS)]
            f = pd.DataFrame({"site": site[raw.index], "date": pd.to_datetime(raw["Vintage Date"].str.strip()), "kind": raw["Vintage"].str.strip().str.lower()})
            for name, column in zip(load_inputs.WX, ["Max Temp", "Min Temp", "Max Wet Bulb", "Min Wet Bulb"]):
                f[name] = (pd.to_numeric(raw[column], errors="coerce") - 32) * 5 / 9
            parts.append(f.assign(file_date=pd.to_datetime(info.filename[:8], format="%Y%m%d"), posted=datetime(*info.date_time)))
    return pd.concat(parts)


def unstamped(posted: pd.Series, file_date: pd.Series) -> pd.Series:
    """Files that NYISO wrote again in bulk much later carry that later time. They count as posted at eight in the morning, when these files usually came."""
    late = posted > file_date + 2 * DAY
    return posted.where(~late, file_date + pd.Timedelta(hours=8))


def mos(model: str, site: str, years: range = range(int(START[:4]), int(END[:4]) + 1)) -> pd.DataFrame:
    """Every value of the bulletins of 00 UTC, in the units of the load model."""
    with old.apart():
        rows = [r for r in bronze.read_manifest("mos") if r["key"].startswith(f"{model}/{site}/") and int(r["key"][-4:]) in years]
    raw = pd.concat([pd.read_csv(bronze.ROOT / r["path"], usecols=["runtime", "ftime", "tmp", "dpt", "cld", "wsp"]) for r in rows])
    run, time = (pd.to_datetime(raw[c]).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    out = pd.DataFrame({"run": run, "valid_time": time, "temperature_2m": (raw["tmp"] - 32) * 5 / 9, "dew_point_2m": (raw["dpt"] - 32) * 5 / 9,
                        "cloud_cover": raw["cld"].str.strip().map(SKY), "wind_speed_10m": raw["wsp"].where(raw["wsp"] < 99) * weather.KNOT})
    return out[run.dt.hour == 0].dropna(subset=["temperature_2m"]).drop_duplicates(["run", "valid_time"])


def day_ahead(native: pd.DataFrame, site: str, days: pd.DatetimeIndex | None = None) -> pd.DataFrame:
    """For each local day the bulletin of 00 UTC on the day before, hourly between its three-hourly values. A missing one is left out, not replaced."""
    runs, parts = dict(tuple(native.groupby("run"))), []
    for day in pd.date_range(START, END) if days is None else days:
        run = (day - DAY).tz_localize("UTC")
        if run not in runs:
            continue
        one, hours = runs[run].set_index("valid_time").sort_index().drop(columns="run"), weather.local_day_hours(day)
        hourly = one.reindex(one.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours)
        if hourly["temperature_2m"].notna().all():
            parts.append(hourly.rename_axis("valid_time").reset_index().assign(local_day=day, available_at=run + pd.Timedelta(hours=6), site=site))
    return pd.concat(parts, ignore_index=True)


def tables() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    months = [p.strftime("%Y%m") for p in pd.period_range(START, END, freq="M")]
    with old.apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    with ProcessPoolExecutor(CORES) as pool:
        load, ahead, wx = (pd.concat(pool.map(f, [rows[f"{name}/{m}"] for m in months]), ignore_index=True)
                           for f, name in ((_load_month, "load"), (_ahead_month, "load_forecast"), (_weather_month, "weather")))
        blend = pd.concat(pool.map(day_ahead, [mos("GFS", s) for s in STATIONS], STATIONS), ignore_index=True)
    index = pd.date_range(pd.Timestamp(START, tz=EASTERN), pd.Timestamp(END, tz=EASTERN) + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC")
    load = load.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    same = load.groupby((load != load.shift()).cumsum()).transform("size")  # three or more equal values: a stuck meter
    p = pd.DataFrame({"load": load.where((same < 3) & (load > 0)).reindex(index)}, index=index.rename("valid_time"))
    local = index.tz_convert(EASTERN)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    p["decision_time"] = panel.decision_time(p["local_day"]).to_numpy()
    p["decision_time"] = p["decision_time"].dt.tz_localize("UTC")
    ahead["file_mtime"], wx["posted"] = unstamped(ahead["file_mtime"], ahead["file_date"]), unstamped(wx["posted"], wx["file_date"])
    none = pd.DataFrame({"valid_time": index, "solar": 0.0, "file_date": p["local_day"].to_numpy(), "posted": p["local_day"].to_numpy() - 2 * DAY})
    return p, {"iso_files": ahead, "iso_weather": wx, "blend": blend, "solar": none}


def inputs() -> pd.DataFrame:
    path = old.HOME / "inputs_2008_2019.parquet"
    if not path.exists():
        load_inputs.build(*tables()).to_parquet(path)
    return pd.read_parquet(path)


# --- the forecasts ------------------------------------------------------------


def whole(x: pd.DataFrame) -> pd.Series:
    """Hours of days for which NYISO's forecast was out in time, outside the power cuts of 2012."""
    known = x["iso"].notna().groupby(x["local_day"]).transform("all")
    return known & ~x["local_day"].between(*SANDY)


def one_month(job: tuple[str, str]) -> pd.DataFrame:
    part, month = job[0], pd.Period(job[1], "M")
    x = inputs()
    x = x[x["local_day"] >= "2008-11-01"]  # the first month has no 28-day history
    day, start = x["local_day"], month.start_time
    train = whole(x) & ls.usable(x) & (day < start - 2 * DAY) & (day >= start - MEMORY)
    now = whole(x) & (day >= start) & (day <= month.end_time)
    if not now.any():  # November 2012
        return pd.DataFrame(columns=[f"{part}|{level}" for level in ls.LEVELS], index=x.index[:0], dtype=float)
    fit = {**load_models.PARTS, "boosted trees": partial(load_models.trees.fit_predict, cfg={"threads": 1}), "simple rule": ls.strong_iso}[part]
    block = x.drop(columns="load")
    q = np.asarray(fit(block[train].copy(), x.loc[train, "load"].copy(), block[now].copy()), dtype=float)
    return pd.DataFrame(q, index=x.index[now], columns=[f"{part}|{level}" for level in ls.LEVELS])


def forecasts() -> pd.DataFrame:
    """The three models and the stronger simple rule one by one, a row per hour."""
    path = old.HOME / "parts_2010_2019.parquet"
    if not path.exists():
        parts = [*load_models.PARTS, "simple rule"]
        months = [str(m) for m in pd.period_range(FIRST, END, freq="M")]
        with ProcessPoolExecutor(CORES) as pool:
            jobs = [(p, m) for m in months for p in parts]
            done = list(pool.map(one_month, jobs, chunksize=1))
        table = pd.concat([pd.concat([d for (q, _), d in zip(jobs, done) if q == p]) for p in parts], axis=1)
        if not np.isfinite(table.to_numpy()).all():
            raise SystemExit("a forecast is missing")
        table.to_parquet(path)
    return pd.read_parquet(path)


def average(table: pd.DataFrame) -> pd.DataFrame:
    """Gridcast's forecast: the plain average of the three models, level by level."""
    return pd.DataFrame(np.mean([table[[f"{p}|{level}" for level in ls.LEVELS]].to_numpy() for p in load_models.PARTS], axis=0), index=table.index, columns=ls.LEVELS)


if __name__ == "__main__":
    {"download": download, "inputs": inputs, "forecasts": forecasts}[sys.argv[1]]()
