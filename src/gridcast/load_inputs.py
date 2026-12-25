"""Everything known at 10:00 on day D-1 that may help forecast New York City load on day D.

One row per hour of D. Sources, with the check that they were out in time:

- the ISO load forecast (file posting time) and its own recent errors, using
  measured load up to the 08:00 hour of D-1
- the weather forecast NYISO itself worked from: highs, lows and wet-bulb
  temperatures at Central Park, LaGuardia and JFK (portal posting time)
- the National Blend of Models at the same three sites (bulletin upload time)
- NYISO's rooftop-solar forecast for the zone (portal posting time)
- the calendar

A file that came out late is treated as missing, never replaced by a later one.
Temperatures are in degrees C, load and solar in MW.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from gridcast import baselines
from gridcast.ingestion import bronze, nyiso, weather
from gridcast.panel import DECISION_HOUR
from gridcast.timeutil import EASTERN

DAY = pd.Timedelta(days=1)
SITES = {"NYC": "nbm", "LGA": "nbm_klga", "JFK": "nbm_kjfk"}
WX = ["tmax", "tmin", "wbmax", "wbmin"]
# NYISO load is stuck in several runs during these 11 hours: not real, so neither used, trained on nor scored
FROZEN = (pd.Timestamp("2025-05-06 03:00", tz="UTC"), pd.Timestamp("2025-05-06 14:00", tz="UTC"))


def wet_bulb(temperature: pd.Series, dew_point: pd.Series) -> pd.Series:
    """Stull (2011) from temperature and relative humidity, both in degrees C and %."""
    t = temperature
    rh = 100 * np.exp(17.625 * dew_point / (243.04 + dew_point) - 17.625 * t / (243.04 + t))
    rh = rh.clip(5, 99)
    return (
        t * np.arctan(0.151977 * np.sqrt(rh + 8.313659)) + np.arctan(t + rh) - np.arctan(rh - 1.676331)
        + 0.00391838 * rh**1.5 * np.arctan(0.023101 * rh) - 4.686035
    )


# --- tidy tables --------------------------------------------------------------


def build_silver(start: str = "2023-01-01", end: str = "2026-11-30") -> dict[str, pd.DataFrame]:
    years = range(int(start[:4]), int(end[:4]) + 1)
    spans = [(max(start, f"{y}-01-01"), min(end, f"{y}-12-31")) for y in years]
    rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}

    wx, sun = [], []
    posted = {r: pd.concat([nyiso.portal_posted(r, a, b) for a, b in spans]) for r in ("iso_weather", "solar_forecast")}
    for key, row in rows.items():
        if key.startswith("portal/iso_weather/"):
            date, _, raw = next(nyiso._members(row))
            raw = raw[raw["Station ID"].isin(SITES)]
            f = pd.DataFrame({"site": raw["Station ID"], "date": pd.to_datetime(raw["Vintage Date"]), "kind": raw["Vintage"].str.lower()})
            for name, column in zip(WX, ["Max Temp", "Min Temp", "Max Wet Bulb", "Min Wet Bulb"]):
                f[name] = (raw[column] - 32) * 5 / 9
            wx.append(f.assign(file_date=date, posted=posted["iso_weather"].get(date, pd.NaT)))
        elif key.startswith("portal/solar_forecast/"):
            date, _, raw = next(nyiso._members(row))
            raw = raw[raw["Zone Name"] == "N.Y.C."]
            offset = pd.to_timedelta(raw["Time Zone"].map({"EST": 5, "EDT": 4}), unit="h")
            f = pd.DataFrame({"valid_time": (pd.to_datetime(raw["Time Stamp"]) + offset).dt.tz_localize("UTC"), "solar": raw["MW Value"]})
            sun.append(f.assign(file_date=date, posted=posted["solar_forecast"].get(date, pd.NaT)))

    days, uploads = pd.date_range(start, end), weather.read_nbm_uploads()
    blend = [weather.nbm_day_ahead(weather.load_nbm(start, end, name), days, uploads).assign(site=site) for site, name in SITES.items()]
    keep = ["site", "local_day", "valid_time", "available_at", "temperature_2m", "dew_point_2m", "cloud_cover", "wind_speed_10m"]
    tables = {"iso_weather": pd.concat(wx, ignore_index=True), "solar": pd.concat(sun, ignore_index=True), "blend": pd.concat(blend, ignore_index=True)[keep]}
    for name, frame in tables.items():
        frame.to_parquet(bronze.SILVER / f"load_{name}.parquet", index=False)
    return tables


def load_silver() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    tables = {n: pd.read_parquet(bronze.SILVER / f"load_{n}.parquet") for n in ("iso_weather", "solar", "blend")}
    f = pd.read_parquet(bronze.SILVER / "nyiso_load_forecast.parquet", filters=[("zone", "in", ["N.Y.C.", "NYISO"])])
    tables["iso_files"] = f[["zone", "file_date", "file_mtime", "local_time", "valid_time", "value"]]
    return pd.read_parquet(bronze.SILVER / "panel_zone_j.parquet"), tables


# --- inputs -------------------------------------------------------------------


def _iso(p: pd.DataFrame, files: pd.DataFrame) -> pd.DataFrame:
    """Newest forecast posted in time, the one before it, and the statewide total."""
    day = files["local_time"].dt.normalize()
    f = files[files["file_mtime"] <= day - DAY + pd.Timedelta(hours=DECISION_HOUR)].sort_values("file_date", ascending=False)
    city, out = f[f["zone"] == "N.Y.C."].drop_duplicates(["valid_time", "file_date"]), pd.DataFrame(index=p.index)
    rank = city.groupby("valid_time").cumcount()
    out["iso"] = city[rank == 0].set_index("valid_time")["value"].reindex(p.index)
    out["iso_older"] = city[rank == 1].set_index("valid_time")["value"].reindex(p.index)
    state = f[f["zone"] == "NYISO"].drop_duplicates("valid_time")
    out["iso_state"] = state.set_index("valid_time")["value"].reindex(p.index)
    return out


def _errors(p: pd.DataFrame, iso: pd.Series) -> pd.DataFrame:
    """Recent misses of the ISO forecast (load minus forecast), as far as load was published."""
    miss = (p["load"] - iso).where(~frozen(p.index))
    out = pd.DataFrame(index=p.index)
    by_day = miss.groupby(p["local_day"]).mean()
    early = miss[p["local_hour"] <= 8].groupby(p["local_day"]).mean()  # published by 10:00
    day = p["local_day"]
    out["miss_morning"] = day.map(early.shift(1, freq="D"))
    out["miss_day2"] = day.map(by_day.shift(2, freq="D"))
    for n in (7, 28):
        out[f"miss_{n}d"] = day.map(by_day.rolling(f"{n}D", min_periods=n // 2).mean().shift(2, freq="D"))
        lags = pd.concat([baselines.days_ago(miss, k) for k in range(2, n + 2)], axis=1)
        out[f"miss_hour_{n}d"] = lags.mean(axis=1).where(lags.notna().sum(axis=1) >= n // 2)
        out[f"miss_abs_{n}d"] = day.map(miss.abs().groupby(p["local_day"]).mean().rolling(f"{n}D", min_periods=n // 2).mean().shift(2, freq="D"))
    out["miss_last_week"] = baselines.days_ago(miss, 7)
    fade = 0.5 ** (np.arange(85) / 20)  # last 85 days, half the weight every 20
    lags = pd.concat([baselines.days_ago(miss, k + 2) for k in range(85)], axis=1).to_numpy()
    seen = np.isfinite(lags)
    weight = seen @ fade
    out["miss_hour_faded"] = np.where(weight > fade[:7].sum(), np.where(seen, lags, 0) @ fade / np.maximum(weight, 1e-9), np.nan)
    decision = p["decision_time"]
    real = p["load"].where(~frozen(p.index))
    out["load_latest"] = baselines.latest_same_hour(real, decision)
    out["load_last_week"] = baselines.days_ago(real, 7)
    return out


def _iso_weather(days: pd.DatetimeIndex, wx: pd.DataFrame) -> pd.DataFrame:
    """What NYISO expected for D and D-1, and what it recorded for D-2, averaged over the three sites."""
    ok = wx[wx["posted"] <= wx["file_date"] + pd.Timedelta(hours=DECISION_HOUR)]
    mean = ok.groupby(["file_date", "date", "kind"])[WX].mean().reset_index()
    out = pd.DataFrame(index=days)
    for tag, kind, back in (("nyiso", "forecast", 0), ("nyiso_eve", "forecast", 1), ("actual2", "actual", 2)):
        m = mean[(mean["kind"] == kind) & (mean["date"] == mean["file_date"] + (1 - back) * DAY)]
        m = m.set_index(m["file_date"] + DAY)[WX]
        out = out.join(m.add_prefix(f"{tag}_"))
    return out


def _blend(days: pd.DatetimeIndex, blend: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Three-site mean by hour, and daily summaries."""
    b = blend[blend["available_at"] <= weather.decision_time(pd.DatetimeIndex(blend["local_day"]))].copy()
    b["wet_bulb"] = wet_bulb(b["temperature_2m"], b["dew_point_2m"])
    hourly = b.groupby("valid_time")[["temperature_2m", "dew_point_2m", "wet_bulb", "cloud_cover", "wind_speed_10m"]].mean()
    hourly.columns = ["temp", "dew", "wet", "cloud", "wind"]
    hourly["site_spread"] = b.groupby("valid_time")["temperature_2m"].agg(np.ptp)
    day = pd.DatetimeIndex(hourly.index.tz_convert(EASTERN).strftime("%Y-%m-%d"))
    g = hourly.groupby(day)
    daily = pd.DataFrame({"blend_tmax": g["temp"].max(), "blend_tmin": g["temp"].min(), "blend_tmean": g["temp"].mean(), "blend_wbmax": g["wet"].max(), "blend_wbmin": g["wet"].min()})
    return hourly, daily.reindex(days)


def _calendar(days: pd.DatetimeIndex) -> pd.DataFrame:
    free = USFederalHolidayCalendar().holidays(days.min() - 3 * DAY, days.max() + 3 * DAY)
    thanksgiving = [d for d in free if d.month == 11 and d.day >= 22]
    out = pd.DataFrame(index=days)
    out["weekday"], out["holiday"] = days.dayofweek, days.isin(free).astype(float)
    out["after_holiday"] = (days - DAY).isin(free).astype(float)
    out["bridge"] = (days.isin([d + DAY for d in thanksgiving]) | ((days.month == 12) & (days.day >= 24)) | ((days.month == 1) & (days.day <= 2))).astype(float)
    angle = 2 * np.pi * days.dayofyear / 365.25
    out["year_sin"], out["year_cos"] = np.sin(angle), np.cos(angle)
    return out


def frozen(hours: pd.DatetimeIndex) -> np.ndarray:
    return (hours >= FROZEN[0]) & (hours < FROZEN[1])


def build(p: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Inputs for every hour of ``p``, whose index is UTC and which covers whole local days."""
    days = pd.DatetimeIndex(p["local_day"].unique())
    iso = _iso(p, tables["iso_files"])
    hourly, daily = _blend(days, tables["blend"])
    daily = daily.join(_iso_weather(days, tables["iso_weather"])).join(_calendar(days))

    # past-only bias of the blend against the temperatures NYISO recorded, D-2 and earlier
    for w in ("tmax", "tmin"):
        gap = (daily[f"blend_{w}"].shift(2) - daily[f"actual2_{w}"]).rolling(21, min_periods=7).mean()
        daily[f"blend_{w}_bias"] = gap
        daily[f"gap_{w}"] = daily[f"blend_{w}"] - daily[f"nyiso_{w}"]  # the two forecasts for D disagree by this much
        daily[f"gap_{w}_bias"] = daily[f"gap_{w}"].shift(1).rolling(21, min_periods=7).mean()
    daily["gap_wbmax"] = daily["blend_wbmax"] - daily["nyiso_wbmax"]
    for back in (1, 2):
        daily[f"blend_tmean_{back}"] = daily["blend_tmean"].shift(back)

    out = p[["local_day", "local_hour", "decision_time", "load"]].join(iso)
    out = out.join(_errors(p, iso["iso"])).join(hourly.reindex(p.index))
    sun = tables["solar"]
    sun = sun[sun["posted"] <= sun["file_date"] - DAY + pd.Timedelta(hours=DECISION_HOUR)].drop_duplicates("valid_time")
    out["solar"] = sun.set_index("valid_time")["solar"].reindex(p.index)
    g = out.groupby("local_day")["iso"]
    out["iso_day_mean"], out["iso_day_max"], out["iso_day_min"] = g.transform("mean"), g.transform("max"), g.transform("min")
    return out.join(daily, on="local_day")


def cut_after(p: pd.DataFrame, tables: dict, moment: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
    """Replace everything published after ``moment`` (UTC) with nonsense, to expose look-ahead."""
    wall = moment.tz_convert(EASTERN).tz_localize(None)
    q, t = p.copy(), {k: v.copy() for k, v in tables.items()}
    q.loc[q.index + pd.Timedelta(hours=2) > moment, "load"] = 9e5
    t["iso_files"].loc[t["iso_files"]["file_mtime"] > wall, "value"] = 9e5
    t["iso_weather"].loc[t["iso_weather"]["posted"] > wall, WX] = 9e5
    t["solar"].loc[t["solar"]["posted"] > wall, "solar"] = 9e5
    t["blend"].loc[t["blend"]["available_at"] > moment, ["temperature_2m", "dew_point_2m", "cloud_cover", "wind_speed_10m"]] = 40.0
    return q, t
