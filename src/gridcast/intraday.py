"""Five-minute prices and what was known when real-time bids closed.

Real-time bids for the hour starting at t close at t - 75 minutes. A five-minute
price counts as known five minutes after the interval it is stamped for ends, so
the newest usable stamp is t - 80 minutes. A NYISO look-ahead run counts as known
20 minutes after it starts, so the newest usable run starts at t - 105 minutes.
Its ten quarter-hours end at t - 75 ... t + 60: they cover the hour being bid for
and nothing beyond it.
"""
from __future__ import annotations

import re
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from gridcast.ingestion import bronze, nyiso
from gridcast.timeutil import EASTERN, eastern_to_utc

BID_CLOSE = pd.Timedelta(minutes=75)
PRICE_DELAY = pd.Timedelta(minutes=5)
RUN_DELAY = pd.Timedelta(minutes=20)
FIVE = pd.Timedelta(minutes=5)
ZONES = {"N.Y.C.": "nyc", "LONGIL": "longil", "HUD VL": "hudvl", "CAPITL": "capitl", "WEST": "west"}
NYC_TIES = {"PJM_GEN_HTP_PROXY": "htp", "PJM_GEN_VFT_PROXY": "vft"}  # both connect inside Zone J


def _month(month: str) -> dict[str, pd.DataFrame]:
    prices = nyiso.parse_month("rt_lbmp_5min", bronze.latest(nyiso.SOURCE, f"rt_lbmp_5min/{month}"))
    prices = prices[prices["zone"].isin(ZONES)].drop_duplicates(["zone", "valid_time"], keep="last")
    prices = prices.pivot(index="valid_time", columns="zone", values="value").rename(columns=ZONES)
    load = nyiso.parse_month("load_5min", bronze.latest(nyiso.SOURCE, f"load_5min/{month}"))
    load = load[load["zone"] == "N.Y.C."].drop_duplicates("valid_time", keep="last").set_index("valid_time")["value"]
    parts = []
    for _, _, raw in nyiso._members(bronze.latest(nyiso.SOURCE, f"rt_reserves/{month}")):
        parts.append(raw[raw["Name"] == "N.Y.C."])
    r = pd.concat(parts, ignore_index=True)
    offset = pd.to_timedelta(r["Time Zone"].map({"EST": 5, "EDT": 4}), unit="h")
    r.index = (pd.to_datetime(r["Time Stamp"], format="mixed") + offset).dt.tz_localize("UTC")
    reserve = r.filter(like="30 Min").iloc[:, 0]
    path = bronze.ROOT / bronze.latest(nyiso.SOURCE, f"events/{month}")["path"]
    with zipfile.ZipFile(path) as z:
        alert = storm_alerts("\n".join(z.read(n).decode("utf-8", "replace") for n in sorted(z.namelist())))
    return {"prices": prices, "load": load, "reserve": reserve[~reserve.index.duplicated(keep="last")], "alert": alert}


def storm_alerts(text: str) -> pd.DataFrame:
    """Thunderstorm-alert switches. Event files hold free text and some are empty, so they are not read as CSV."""
    found = re.findall(r"^\"?(\d\d/\d\d/\d{4} \d\d:\d\d:\d\d)\"?,(.*thunderstorm alert.*)$", text, flags=re.M | re.I)
    local = pd.to_datetime(pd.Series([t for t, _ in found], dtype="object"), format="%m/%d/%Y %H:%M:%S")
    time = local.dt.tz_localize(EASTERN, ambiguous=True, nonexistent="shift_forward").dt.tz_convert("UTC")
    return pd.DataFrame({"time": time, "on": ["no longer" not in m.lower() for _, m in found]})


def _lookahead_day(row: dict) -> pd.DataFrame:
    _, _, raw = next(nyiso._members(row))
    raw = raw[raw["Gen Name"].isin(NYC_TIES)]
    local = pd.to_datetime(raw["RTC Execution Time"], format="mixed")
    step = raw["RTC Timestep"].astype(int)
    run = eastern_to_utc(local, raw.groupby(["Gen Name", "RTC Execution Time", "RTC Timestep"]).cumcount())
    end = run + pd.to_timedelta((step + 1) * 15, unit="min")
    stated = pd.to_datetime(raw["RTC End Time Stamp"], format="mixed")
    if not (end.dt.tz_convert(EASTERN).dt.tz_localize(None) == stated).all():
        raise ValueError(f"{row['key']}: step and end time disagree")
    out = pd.DataFrame({"run": run, "end": end, "tie": raw["Gen Name"].map(NYC_TIES), "price": raw["Gen LBMP"]})
    return out.drop_duplicates(["run", "end", "tie"], keep="last").pivot(index=["run", "end"], columns="tie", values="price").reset_index()


def build_silver(start: str = "2023-01", end: str = "2026-11") -> dict[str, pd.DataFrame]:
    months = [p.strftime("%Y%m") for p in pd.period_range(start, end, freq="M")]
    days = [r for r in bronze.read_manifest(nyiso.SOURCE) if r["key"].startswith("portal/lookahead/")]
    with ProcessPoolExecutor(6) as pool:
        parts = list(pool.map(_month, months))
        ahead = list(pool.map(_lookahead_day, days, chunksize=20))
    prices = pd.concat([p["prices"] for p in parts])
    tables = {
        "rt5": prices[~prices.index.duplicated(keep="last")].sort_index(),
        "load5": pd.concat([p["load"] for p in parts]).sort_index().rename("load").to_frame(),
        "reserve5": pd.concat([p["reserve"] for p in parts]).sort_index().rename("reserve30").to_frame(),
        "alerts": pd.concat([p["alert"] for p in parts if len(p["alert"])], ignore_index=True).astype({"on": bool}).sort_values("time"),
        "lookahead": pd.concat(ahead, ignore_index=True).drop_duplicates(["run", "end"], keep="last").sort_values(["run", "end"]),
    }
    for name, frame in tables.items():
        frame.to_parquet(bronze.SILVER / f"intraday_{name}.parquet")
    return tables


def five_minute_grid(price: pd.Series, hourly: pd.Series) -> pd.DataFrame:
    """Average price in each of the 12 five-minute bins of every hour.

    Stamps end their interval and are sometimes irregular, so prices are
    averaged by duration. Hours the five-minute file does not cover, or where it
    disagrees with the official hourly price by over $1, use the official price.
    """
    s = price.dropna().sort_index()
    ns = s.index.as_unit("ns").asi8
    paid = np.concatenate([[0.0], np.cumsum(s.to_numpy()[1:] * np.diff(ns))])
    edges = (hourly.index.as_unit("ns").asi8[:, None] + np.arange(13) * FIVE.value).astype("int64")
    bins = np.diff(np.interp(edges, ns, paid), axis=1) / FIVE.value
    out = pd.DataFrame(bins, index=hourly.index)
    wrong = ((out.mean(axis=1) - hourly).abs() > 1) | (hourly.index < s.index[0])
    out[wrong] = np.repeat(hourly[wrong].to_numpy()[:, None], 12, axis=1)
    out.attrs["replaced_hours"] = int(wrong.sum())
    return out


def known_at_bid_close(series: pd.Series, hours: pd.DatetimeIndex, back: pd.Timedelta = pd.Timedelta(0)) -> pd.Series:
    """Newest value of a five-minute series already published when bids for each hour closed."""
    when = hours - BID_CLOSE - PRICE_DELAY - back
    s = series.dropna()
    at = s.index.searchsorted(when, side="right") - 1
    value = np.where(at >= 0, s.to_numpy()[np.maximum(at, 0)], np.nan)
    age = when - s.index[np.maximum(at, 0)]
    return pd.Series(np.where(age <= pd.Timedelta(hours=1), value, np.nan), index=hours)


def lookahead_for_hour(ahead: pd.DataFrame, hours: pd.DatetimeIndex, tie: str = "htp") -> pd.Series:
    """NYISO's own forecast of each hour's price: its newest run published before bids closed.

    The price is the one at ``tie``, a line that ends inside Zone J, not the zone price.
    If that run is missing, the hour has no value rather than an older run's.
    """
    a = ahead.assign(hour=(ahead["end"] - pd.Timedelta(seconds=1)).dt.floor("h"))
    a = a[a["run"] == a["hour"] - pd.Timedelta(minutes=105)]
    if ((a["run"] + RUN_DELAY) > a["hour"] - BID_CLOSE).any():
        raise AssertionError("look-ahead run used before it was published")
    g = a.groupby("hour")[tie]
    return g.mean()[g.count() == 4].reindex(hours)


LEADS = 5  # the hour being bid for and the four after it


def features(p: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Everything a forecast may use for hour t, all of it published before bids for t closed.

    ``p`` is the hourly panel and ``tables`` the silver tables from build_silver.
    Suffix ``_k`` marks a value for hour t + k that was already published:
    day-ahead prices and the ISO load forecast.
    """
    hours, rt5 = p.index, tables["rt5"]
    out = pd.DataFrame(index=hours)
    for k in range(LEADS):
        out[f"dam_{k}"] = p["dam_lbmp"].shift(-k)
        out[f"iso_{k}"] = p["iso_load_forecast"].shift(-k)
    out["dam_back1"], out["dam_back2"] = p["dam_lbmp"].shift(1), p["dam_lbmp"].shift(2)
    day = p.groupby("local_day")["dam_lbmp"]
    out["dam_day_mean"], out["dam_day_max"], out["dam_day_min"] = day.transform("mean"), day.transform("max"), day.transform("min")
    out["dam_rank"] = day.rank(pct=True)

    # five-minute prices, as a gap to the day-ahead price of the hour each belongs to
    dam_then = p["dam_lbmp"].reindex((rt5.index - pd.Timedelta(seconds=1)).floor("h")).to_numpy()
    gap = rt5["nyc"] - dam_then
    grid = pd.date_range(rt5.index[0].ceil("5min"), hours[-1], freq="5min")
    gap5 = gap.reindex(gap.index.union(grid)).ffill(limit=3).reindex(grid)
    price5 = rt5["nyc"].reindex(rt5.index.union(grid)).ffill(limit=3).reindex(grid)
    out["price_last"] = known_at_bid_close(rt5["nyc"], hours)
    out["gap_last"] = known_at_bid_close(gap, hours)
    for minutes in (15, 30, 60, 180):
        out[f"gap_mean_{minutes}"] = known_at_bid_close(gap5.rolling(minutes // 5, min_periods=1).mean(), hours)
    out["price_max_60"] = known_at_bid_close(price5.rolling(12, min_periods=1).max(), hours)
    out["price_max_180"] = known_at_bid_close(price5.rolling(36, min_periods=1).max(), hours)
    out["price_std_60"] = known_at_bid_close(price5.rolling(12, min_periods=3).std(), hours)
    for zone in ("longil", "hudvl", "capitl", "west"):  # local or statewide?
        out[f"nyc_over_{zone}"] = known_at_bid_close(rt5["nyc"] - rt5[zone], hours)

    # load running above or below the operator's forecast (interpolated between hour centres)
    load = tables["load5"]["load"].dropna()
    centre = p["iso_load_forecast"].copy()
    centre.index = centre.index + pd.Timedelta(minutes=30)
    x = load.index.as_unit("ns").asi8
    miss = pd.Series(load.to_numpy() - np.interp(x, centre.index.as_unit("ns").asi8, centre.to_numpy()), index=load.index)
    miss = miss[(load.index >= centre.index[0]) & (load.index <= centre.index[-1])]
    out["load_miss"] = known_at_bid_close(miss, hours)
    out["load_miss_change"] = out["load_miss"] - known_at_bid_close(miss, hours, pd.Timedelta(hours=1))
    out["load_peak_ratio"] = p["iso_load_forecast"] / p["iso_load_forecast"].shift(1).rolling(24 * 28, min_periods=24).max()

    reserve = tables["reserve5"]["reserve30"].dropna()
    out["reserve_last"] = known_at_bid_close(reserve, hours)
    out["reserve_max_60"] = known_at_bid_close(reserve.rolling(12, min_periods=1).max(), hours)
    alerts = tables["alerts"].drop_duplicates("time", keep="last").sort_values("time")
    at = alerts["time"].searchsorted(hours - BID_CLOSE - PRICE_DELAY, side="right") - 1
    fresh = (hours - pd.DatetimeIndex(alerts["time"])[np.maximum(at, 0)]) < pd.Timedelta(hours=24)
    out["storm_alert"] = np.where(at >= 0, alerts["on"].to_numpy()[np.maximum(at, 0)] & fresh, False).astype(float)

    # last complete hour is t - 3 (it ends 45 minutes before bids close)
    spread = p["rt_lbmp"] - p["dam_lbmp"]
    out["spread_back3"] = spread.shift(3)
    out["spread_day"] = spread.shift(3).rolling(24, min_periods=12).mean()
    out["spread_std_week"] = spread.shift(3).rolling(168, min_periods=48).std()
    out["spread_same_hour"] = spread.shift(24)
    out["hour"], out["weekday"], out["month"] = p["local_hour"], p["local_day"].dt.dayofweek, p["local_day"].dt.month
    return out


def load_silver() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    names = ["rt5", "load5", "reserve5", "alerts", "lookahead"]
    tables = {n: pd.read_parquet(bronze.SILVER / f"intraday_{n}.parquet") for n in names}
    return pd.read_parquet(bronze.SILVER / "panel_zone_j_5min.parquet"), tables


def cut_after(p: pd.DataFrame, tables: dict, moment: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
    """Overwrite everything published after ``moment`` with nonsense, to expose look-ahead."""
    q = p.copy()
    late = q.index + pd.Timedelta(hours=1) > moment - PRICE_DELAY
    q.loc[late, [c for c in q if c.startswith("rt_") or c == "load"]] = 9e5
    t = dict(tables)
    for name in ("rt5", "load5", "reserve5"):
        f = tables[name].copy()
        f[f.index > moment - PRICE_DELAY] = 9e5
        t[name] = f
    a = tables["alerts"].copy()
    a.loc[a["time"] > moment - PRICE_DELAY, "on"] = ~a.loc[a["time"] > moment - PRICE_DELAY, "on"].astype(bool)
    t["alerts"] = a
    return q, t
