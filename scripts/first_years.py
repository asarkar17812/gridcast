"""Gridcast's 10:00 forecast made again for June 2002 to 2008, from what was public then. For docs/extreme_days.md; nothing here runs live.

    python scripts/first_years.py download    load, load forecasts and two station bulletins, 2000 to 2008, into data/research
    python scripts/first_years.py inputs      the inputs of the load model for those years
    python scripts/first_years.py forecasts   Gridcast's three parts and the simple rule, refitted every month on the three years before it

These years were never used for a forecast in this project. What differs from ``older_years.py``, because it did not exist or was not kept:

- until 30 January 2005 NYISO gave the load of the city and Long Island as one number. Load and forecast of both together, times ``SHARE``,
  stand in for the city there. A constant share changes no percentage
- NYISO's weather files begin in October 2008. The station bulletin of a second model, NAM (called ETA at first), stands in for its forecast,
  and the measured highs and lows at the three stations for its record
- training holds three years at most and eleven months at least

NYISO's values stay in data/research, which git ignores.
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import older_years as oy  # noqa: E402  (first: it keeps the number of threads down)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import holiday_check as old  # noqa: E402
from gridcast import load_inputs, load_models, panel  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso, weather  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
START, END = "2001-06-21", "2008-12-31"  # NYISO's hourly loads begin on 21 June 2001
FIRST = pd.Period("2002-06", "M")  # the first month forecast
ALONE = pd.Timestamp("2005-01-31")  # from here on the city has a load of its own
SHARE = 0.69  # the city's part of NYISO's forecast for the city and Long Island: 0.685 to 0.697 in every year from 2001 to 2008
# 14 August 2003, 16:10: the blackout of the Northeast. Power was back on the 15th, usual load on the 18th
BLACKOUT = (pd.Timestamp("2003-08-14"), pd.Timestamp("2003-08-17"))
YEARS = range(2001, 2009)
SITES = ("LGA", "JFK")  # the bulletins for Central Park begin in December 2003, so it is left out throughout
PATH = old.HOME / "inputs_2001_2008.parquet"


# --- download -----------------------------------------------------------------


def download() -> None:
    def bulletin(job: tuple[str, str, int]) -> None:
        model, site, year = job
        key = f"{model}/{site}/{year}"
        if not bronze.latest("mos", key):
            query = {"station": oy.STATIONS[site], "model": model, "sts": f"{year - 1}-12-30T00:00Z", "ets": f"{year + 1}-01-01T00:00Z", "format": "csv"}
            bronze.store("mos", key, ".csv", bronze.get(f"{weather.IEM}/mos.py", query))

    def record(year: int) -> None:
        if not bronze.latest("iem", f"daily/{year}"):
            query = {"network": "NY_ASOS", "stations": old.STATIONS, "year1": year, "month1": 1, "day1": 1, "year2": year, "month2": 12, "day2": 31,
                     "var": ["max_temp_f", "min_temp_f", "max_dewpoint_f", "min_dewpoint_f"], "format": "csv", "na": "blank"}
            bronze.store("iem", f"daily/{year}", ".csv", bronze.get(old.WEATHER, query))

    with old.apart():
        nyiso.fetch(["load_forecast"], "2000-01", END[:7])
        nyiso.fetch(["load"], START[:7], END[:7])
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(bulletin, [(m, s, y) for y in YEARS for m in ("GFS", "NAM") for s in SITES if m == "GFS" or y > 2001]))
            list(pool.map(record, YEARS))


# --- tables in the form that load_inputs expects ------------------------------


def _load_month(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load", row)
    return f.loc[f["zone"].isin(["N.Y.C.", "N.Y.C._LONGIL"]), ["zone", "valid_time", "value"]]


def _ahead_month(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load_forecast", row)
    return f.loc[f["zone"].isin(["N.Y.C.", "Longil", "NYISO"]), ["zone", "row", "file_date", "file_mtime", "local_time", "valid_time", "value"]]


def one_region(load: pd.DataFrame, ahead: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """Load and forecasts of the city, and before ``ALONE`` those of the city and Long Island times ``SHARE``."""
    load = load.assign(value=load["value"].where(load["zone"] == "N.Y.C.", load["value"] * SHARE)).sort_values("zone")
    load = load.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    key = ["file_date", "row"]
    island = ahead[ahead["zone"] == "Longil"].set_index(key)["value"]
    city, state = ahead[ahead["zone"] == "N.Y.C."], ahead[ahead["zone"] == "NYISO"]
    both = (city["value"].to_numpy() + island.reindex(pd.MultiIndex.from_frame(city[key])).to_numpy()) * SHARE
    city = city.assign(value=city["value"].where(city["local_time"] >= ALONE, both))
    return load, pd.concat([city, state]).drop(columns="row")


def highs_and_lows(site: str) -> pd.DataFrame:
    """What the second model expected for each day and the day before, in the form of NYISO's weather files."""
    runs, parts = dict(tuple(oy.mos("NAM", site, YEARS).groupby("run"))), []
    for day in pd.date_range(START, END):
        run = (day - DAY).tz_localize("UTC")
        if run not in runs:
            continue
        one = runs[run].set_index("valid_time").sort_index()
        for date in (day - DAY, day):
            hours = weather.local_day_hours(date)
            v = one[["temperature_2m", "dew_point_2m"]].reindex(one.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours).dropna()
            if len(v) >= 18:  # the bulletin of 00 UTC begins at 01:00 or 02:00 of the day before
                wet = load_inputs.wet_bulb(v["temperature_2m"], v["dew_point_2m"])
                parts.append({"site": site, "date": date, "kind": "forecast", "tmax": v["temperature_2m"].max(), "tmin": v["temperature_2m"].min(), "wbmax": wet.max(), "wbmin": wet.min(), "file_date": day - DAY})
    return pd.DataFrame(parts)


def measured() -> pd.DataFrame:
    """Highs and lows at the stations two days before the day forecast. The wet bulbs come from the highest and lowest dew point, so they are near the truth and no more."""
    with old.apart():
        rows = [r for r in bronze.read_manifest("iem") if r["key"].startswith("daily/") and int(r["key"][-4:]) in YEARS]
    d = pd.concat([pd.read_csv(bronze.ROOT / r["path"], parse_dates=["day"]) for r in rows]).rename(columns={"station": "site", "day": "date"})
    c = {k: (d[f"{k}_f"] - 32) * 5 / 9 for k in ("max_temp", "min_temp", "max_dewpoint", "min_dewpoint")}
    dew = (c["max_dewpoint"] + c["min_dewpoint"]) / 2
    out = pd.DataFrame({"site": d["site"], "date": d["date"], "kind": "actual", "tmax": c["max_temp"], "tmin": c["min_temp"], "wbmax": load_inputs.wet_bulb(c["max_temp"], dew),
                        "wbmin": load_inputs.wet_bulb(c["min_temp"], pd.concat([dew, c["min_temp"]], axis=1).min(axis=1)), "file_date": d["date"] + DAY})
    return out[out["site"].isin(SITES) & out["tmax"].between(-30, 45) & out["tmin"].between(-30, 45)]


def tables() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    span = pd.period_range(START, END, freq="M").strftime("%Y%m")
    with old.apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    days = pd.date_range(START, END)
    with ProcessPoolExecutor(oy.CORES) as pool:
        load, ahead = (pd.concat(pool.map(f, [rows[f"{name}/{m}"] for m in span]), ignore_index=True) for f, name in ((_load_month, "load"), (_ahead_month, "load_forecast")))
        second = pd.concat(pool.map(highs_and_lows, SITES), ignore_index=True)
        blend = pd.concat(pool.map(oy.day_ahead, [oy.mos("GFS", s, YEARS) for s in SITES], SITES, [days] * len(SITES)), ignore_index=True)
    load, ahead = one_region(load, ahead)
    index = pd.date_range(pd.Timestamp(START, tz=EASTERN), pd.Timestamp(END, tz=EASTERN) + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC")
    same = load.groupby((load != load.shift()).cumsum()).transform("size")  # three or more equal values: a stuck meter
    p = pd.DataFrame({"load": load.where((same < 3) & (load > 0)).reindex(index)}, index=index.rename("valid_time"))
    local = index.tz_convert(EASTERN)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    p.loc[p["local_day"].between(*BLACKOUT), "load"] = float("nan")
    p["decision_time"] = panel.decision_time(p["local_day"]).to_numpy()
    p["decision_time"] = p["decision_time"].dt.tz_localize("UTC")
    ahead["file_mtime"] = oy.unstamped(ahead["file_mtime"], ahead["file_date"])
    wx = pd.concat([second, measured()], ignore_index=True)
    wx["posted"] = wx["file_date"] + pd.Timedelta(hours=8)
    none = pd.DataFrame({"valid_time": index, "solar": 0.0, "file_date": p["local_day"].to_numpy(), "posted": p["local_day"].to_numpy() - 2 * DAY})
    return p, {"iso_files": ahead, "iso_weather": wx, "blend": blend, "solar": none}


def inputs() -> pd.DataFrame:
    if not PATH.exists():
        load_inputs.build(*tables()).to_parquet(PATH)
    return pd.read_parquet(PATH)


# --- the forecasts ------------------------------------------------------------


def whole(x: pd.DataFrame) -> pd.Series:
    """Hours of days for which NYISO's forecast was out in time, outside the blackout of 2003."""
    return x["iso"].notna().groupby(x["local_day"]).transform("all") & ~x["local_day"].between(*BLACKOUT)


def one_month(job: tuple[str, str]) -> pd.DataFrame:
    """As in older_years.py, on these years."""
    part, month = job[0], pd.Period(job[1], "M")
    x = inputs()
    x = x[x["local_day"] >= "2001-07-20"]  # the first month has no 28-day history
    day, start = x["local_day"], month.start_time
    train = whole(x) & ls.usable(x) & (day < start - 2 * DAY) & (day >= start - oy.MEMORY)
    now = whole(x) & (day >= start) & (day <= month.end_time)
    fit = {**load_models.PARTS, "boosted trees": partial(load_models.trees.fit_predict, cfg={"threads": 1}), "simple rule": ls.strong_iso}[part]
    block = x.drop(columns="load")
    q = np.asarray(fit(block[train].copy(), x.loc[train, "load"].copy(), block[now].copy()), dtype=float)
    return pd.DataFrame(q, index=x.index[now], columns=[f"{part}|{level}" for level in ls.LEVELS])


def forecasts() -> pd.DataFrame:
    """The three models and the stronger simple rule one by one, a row per hour."""
    path = old.HOME / "parts_2002_2008.parquet"
    if not path.exists():
        parts = [*load_models.PARTS, "simple rule"]
        jobs = [(p, str(m)) for m in pd.period_range(FIRST, END, freq="M") for p in parts]
        with ProcessPoolExecutor(oy.CORES) as pool:
            done = list(pool.map(one_month, jobs, chunksize=1))
        table = pd.concat([pd.concat([d for (q, _), d in zip(jobs, done) if q == p]) for p in parts], axis=1)
        if not np.isfinite(table.to_numpy()).all():
            raise SystemExit("a forecast is missing")
        table.to_parquet(path)
    return pd.read_parquet(path)


# --- the two methods of the mixture that Gridcast does not have ----------------

NETWORK, SERIES = "neural network", "pretrained, time series"
OTHERS = old.HOME / "first_years"


def series_days(x: pd.DataFrame) -> pd.DatetimeIndex:
    """Every day from June to September and every busy day, and every third of the others: each takes the pretrained model some seconds."""
    from range_width import busyness

    b = busyness(x)
    days = b.index[(b.index >= FIRST.start_time) & (b.index <= pd.Timestamp(END))]
    return days[days.month.isin([6, 7, 8, 9]) | (b.reindex(days) >= 1.25) | ((days - days[0]).days % 3 == 0)]


def other_month(job: tuple[str, str]) -> None:
    """One of the two for one month, as in other_methods.py and with the same training days as Gridcast's parts here."""
    import other_methods as om

    name, month = job[0], pd.Period(job[1], "M")
    path = OTHERS / f"{name}-{month}.parquet"
    if path.exists():
        return
    x = inputs()
    x = x[x["local_day"] >= "2001-07-20"] if name == NETWORK else x
    day, start = x["local_day"], month.start_time
    if name == NETWORK:
        train = whole(x) & ls.usable(x) & (day < start - 2 * DAY) & (day >= start - oy.MEMORY)
        now = whole(x) & (day >= start) & (day <= month.end_time)
        block = x.drop(columns="load")
        q = pd.DataFrame(om.neural_network(block[train].copy(), x.loc[train, "load"].copy(), block[now].copy()), x.index[now])
    else:
        ok = set(x.loc[whole(x), "local_day"])
        days = [d for d in series_days(x) if d.to_period("M") == month and d in ok]
        if not days:
            return
        q = om.pretrained_series(x, days, om.SERIES[SERIES])
    if not np.isfinite(q.to_numpy()).all():
        raise ValueError(f"{name} {month}: a level is missing")
    q.set_axis([str(level) for level in ls.LEVELS], axis=1).to_parquet(path)


def others() -> None:
    """Needs the packages of docs/other_methods.md."""
    OTHERS.mkdir(parents=True, exist_ok=True)
    jobs = [(name, str(m)) for name in (NETWORK, SERIES) for m in pd.period_range(FIRST, END, freq="M")]
    with ProcessPoolExecutor(oy.CORES) as pool:
        list(pool.map(other_month, jobs, chunksize=1))


if __name__ == "__main__":
    {"download": download, "inputs": inputs, "forecasts": forecasts, "others": others}[sys.argv[1]]()
