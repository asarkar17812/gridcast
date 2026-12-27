"""A correction of the load forecast for rain, snow and sun, with every number fixed.

Rain and snow raise load on cold days. Sun lowers it on cold days and raises it on warm ones. ``shift`` says by how many
quarters of the forecast's 90% range all levels move, between -1 and 1. The values come from the National Weather Service
bulletin from which the 10:00 forecast has its temperatures, for Central Park. A value that is missing counts as usual weather.

Used by the evening forecast (evening.py). The daily forecast of 10:00 does not use this file.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast.ingestion import bulletin
from gridcast.ingestion.weather import local_day_hours

STATION = b"KNYC"
FIELDS = {"P06": "rain", "S06": "snow", "SOL": "sun"}  # chance of rain in 6 hours (%), snow in 6 hours (tenths of an inch), solar radiation
# Ridge fit on every usable hour from January 2024 to November 2026, rounded (scripts/evening_fit.py). Not refitted.
WEIGHTS = {"warm rain": -0.043, "cold rain": 0.153, "snow": 0.118, "warm sun": 0.153, "cold sun": -0.157}
# Usual sun by month (rows) and clock hour (columns): the mean of the bulletins for January 2023 to November 2026
USUAL_SUN = np.array([
    [0, 0, 0, 0, 0, 0, 0, 0, 7.7, 15.4, 23, 25.3, 27.6, 29.9, 23.8, 17.6, 11.5, 8.9, 6.3, 3.7, 2.5, 1.2, 0, 0],
    [0, 0, 0, 0, 0, 0.2, 0.5, 0.7, 11.2, 21.7, 32.2, 35.3, 38.4, 41.5, 34.6, 27.7, 20.8, 15.9, 10.9, 6, 4, 2, 0, 0],
    [0, 0, 0, 0, 0, 0.3, 2.3, 4.3, 8.9, 20.4, 31.9, 41.3, 44, 46.7, 47, 40.1, 33.2, 26.4, 19.7, 13.1, 7.3, 4.7, 2, 0],
    [0, 0, 0, 0, 0, 0, 4.5, 9.1, 13.6, 25.5, 37.4, 49.2, 51.8, 54.4, 57, 50.2, 43.3, 36.4, 27.7, 18.9, 10.2, 6.8, 3.4, 0],
    [0, 0, 0, 0, 0, 0, 6.5, 12.9, 19.4, 31.9, 44.4, 56.9, 58.7, 60.6, 62.4, 54.8, 47.2, 39.5, 30.1, 20.6, 11.1, 7.5, 3.8, 0.1],
    [0.2, 0.1, 0, 0, 0, 0, 7.5, 15, 22.5, 36.1, 49.6, 63.1, 65.2, 67.2, 69.2, 61.6, 53.9, 46.3, 35.7, 25, 14.4, 9.8, 5.2, 0.6],
    [0.1, 0.1, 0, 0, 0, 0, 6.6, 13.2, 19.8, 33.3, 46.8, 60.3, 63, 65.8, 68.5, 61, 53.5, 45.9, 35.3, 24.7, 14.1, 9.6, 5, 0.5],
    [0, 0, 0, 0, 0, 0, 5.1, 10.2, 15.4, 28.4, 41.4, 54.5, 56.5, 58.6, 60.6, 53.6, 46.6, 39.6, 30.3, 20.9, 11.5, 7.7, 3.8, 0],
    [0, 0, 0, 0, 0, 0, 3.3, 6.5, 9.8, 21.3, 32.8, 44.4, 46.7, 49.1, 51.5, 43.6, 35.7, 27.9, 21.1, 14.4, 7.6, 5.1, 2.5, 0],
    [0, 0, 0, 0, 0, 0, 2, 4, 6, 18.1, 30.3, 42.4, 43.8, 45.1, 46.5, 37.6, 28.7, 19.8, 15.2, 10.6, 6, 4, 2, 0],
    [0, 0, 0, 0, 0, 0.3, 0.6, 0.9, 10, 19.7, 29.4, 31.2, 32.4, 33.5, 26.3, 18.5, 10.6, 8.1, 5.9, 3.7, 2.4, 1.3, 0.1, 0],
    [0, 0, 0, 0, 0, 0, 0, 0, 7, 14, 21, 22.7, 24.3, 26, 19.8, 13.6, 7.4, 5.9, 4.4, 2.9, 1.9, 1, 0, 0],
])


def read(text: bytes) -> pd.DataFrame:
    """Rain, snow and sun of the station's block, one row for every forecast time of the bulletin. NOAA writes -99 for a missing value."""
    heads = list(bulletin.HEADER.finditer(text))
    i = [h.group(1) for h in heads].index(STATION)
    month, day, year, hour = map(int, heads[i].groups()[1:])
    block = text[heads[i].end() : heads[i + 1].start() if i + 1 < len(heads) else len(text)].decode("ascii")
    rows = {line[1:4]: line[5:] for line in block.splitlines() if len(line) > 5}
    cells = lambda name: [rows[name][k : k + 3].strip() for k in range(0, len(rows["FHR"].rstrip()), 3)]  # noqa: E731
    times = pd.Timestamp(year=year, month=month, day=day, hour=hour, tz="UTC") + pd.to_timedelta([int(v) for v in cells("FHR")], unit="h")
    out = pd.DataFrame({name: pd.to_numeric(pd.Series(cells(code) if code in rows else [""] * len(times)), errors="coerce").to_numpy(float) for code, name in FIELDS.items()}, index=times)
    return out.where(out >= 0)


def hourly(table: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    """The bulletin for every hour of a New York day, named by its start. Rain and snow cover the six hours that end at their time; sun is interpolated."""
    hours = local_day_hours(day)
    out = pd.DataFrame(index=hours)
    for name in ("rain", "snow"):
        out[name] = table[name].dropna().reindex(hours + pd.Timedelta(hours=1), method="bfill", tolerance=pd.Timedelta(hours=5)).to_numpy()
    out["sun"] = table["sun"].reindex(table.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours)
    return out


def terms(x: pd.DataFrame, sky: pd.DataFrame) -> pd.DataFrame:
    """The five terms. ``sky`` holds rain, snow and sun for the hours of ``x``; hours it lacks count as usual weather."""
    s, mean = sky.reindex(x.index), x["blend_tmean"]
    warm, cold = ((mean - 15) / 6).clip(0, 1), ((15 - mean) / 6).clip(0, 1)
    rain, sun = s["rain"] / 100 - 0.15, (s["sun"] - USUAL_SUN[x["local_day"].dt.month - 1, x["local_hour"]]) / 20
    raw = {"warm rain": warm * rain, "cold rain": cold * rain, "snow": s["snow"] / 10, "warm sun": warm * sun, "cold sun": cold * sun}
    return pd.DataFrame(raw, index=x.index).fillna(0).clip(-3, 3)


def shift(x: pd.DataFrame, sky: pd.DataFrame) -> np.ndarray:
    """By how many quarters of its 90% range the forecast moves in each hour of ``x``: between -1 and 1."""
    return np.clip(terms(x, sky)[list(WEIGHTS)].to_numpy() @ np.array(list(WEIGHTS.values())), -1, 1)
