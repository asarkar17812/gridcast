"""Gridcast's evening forecast as it was at first, and the weather news that it still uses.

The evening forecast is now made by evening_gains.py, which gives each known hour of load a gain of its own (the change is
dated in docs/evening_forecast.md). From this file it takes how a newer bulletin is read and compared (``station_weather``,
``change``, ``weather_terms``), and so does the same-day forecast. The rest is kept for the studies that compare with the
first evening forecast:

    q_evening = q + (m + r + u) * w / 4      for all seven levels q of an hour, with w the width of its 90% range

``q`` is the saved forecast of 10:00, ``m`` the mild-day correction (mild_day.py) and ``r`` the one for rain, snow and sun
(rain_snow_sun.py). ``u`` is what has become known since 10:00:

- the weather bulletin that starts at 19:00, two hours before the forecast is made, if NOAA uploaded it by 21:00, or else the
  newest six-hourly bulletin that is six hours old; less the one the 10:00 forecast used, for Central Park;
- how far today's load has been from today's 10:00 forecast, from the hour that starts at 09:00 to the one that starts at 19:00.

Each of the three is held between -1 and 1. Every number is fixed here, and nothing is fitted when a forecast is made. What it
is tested by is written in docs/evening_forecast.md. The daily forecast of 10:00 does not use this file.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast import mild_day, rain_snow_sun
from gridcast.ingestion.weather import local_day_hours
from gridcast.load_inputs import wet_bulb

MADE_AT, FIRST_HOUR, LAST_HOUR = 21, 9, 19  # New York time on the day before; load for an hour counts as known two hours after it starts
FRESH = pd.Timedelta(hours=2)  # the newer bulletin starts this long before the forecast is made, and counts if it was uploaded by then
OLD = pd.Timedelta(hours=6)  # without it: a six-hourly bulletin counts as known six hours after its start
STATION = "KNYC"
# Ridge fit on every usable hour from January 2024 to November 2026, with the bulletin of 19:00 where it counted, rounded
# (scripts/fresher_bulletin.py fit). Not refitted.
WEIGHTS = {"warm dry": 0.241, "cold dry": -0.229, "warm wet": 0.178, "warm cloud": -0.072, "today": 0.217, "today, warm": -0.001}


def station_weather(parsed: pd.DataFrame) -> pd.DataFrame:
    """Temperature, wet bulb (degrees C) and cloud (%) of Central Park by forecast time, from ``ingestion.bulletin.parse``.

    NOAA writes -99 for a missing value, which arrives here as -72.8 degrees: nothing below -60 degrees or below 0% is a value."""
    one = parsed[parsed["station"] == STATION].drop_duplicates("valid_time").set_index("valid_time").sort_index()
    temp, dew, cloud = (one[c].astype(float).where(one[c] > low) for c, low in (("temperature_2m", -60), ("dew_point_2m", -60), ("cloud_cover", -1)))
    return pd.DataFrame({"temp": temp, "wet": wet_bulb(temp, dew), "cloud": cloud}).dropna(subset=["temp"])


def of_day(table: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    """A bulletin's three-hourly values for every hour of a New York day."""
    hours = local_day_hours(day)
    return table.reindex(table.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours)


def change(newer: pd.DataFrame, first: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    """The newer bulletin less the first: the day's mean temperature and wet bulb, and cloud hour by hour."""
    d = of_day(newer, day) - of_day(first, day)
    return pd.DataFrame({"dry": d["temp"].mean(), "wet": d["wet"].mean(), "cloud": d["cloud"]}, index=d.index)


def so_far(load: np.ndarray, q: np.ndarray, local_hour: np.ndarray) -> float:
    """Mean miss of today's 10:00 forecast in quarters of its 90% range, each hour held within 3, over the hours known at 21:00.

    ``load``, the rows of ``q`` and ``local_hour`` are the hours of today. Missing if no such hour has a load."""
    q, load = np.asarray(q, dtype=float), np.asarray(load, dtype=float)
    miss = np.clip((load - q[:, q.shape[1] // 2]) / ((q[:, -1] - q[:, 0]) / 4), -3, 3)
    seen = np.isfinite(miss) & (np.asarray(local_hour) >= FIRST_HOUR) & (np.asarray(local_hour) <= LAST_HOUR)
    return float(miss[seen].mean()) if seen.any() else float("nan")


def seasons(x: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """How far the day counts as warm and as cold: 0 at a mean of 15 degrees C, 1 at 21 and at 9."""
    mean = x["blend_tmean"]
    return ((mean - 15) / 6).clip(0, 1), ((15 - mean) / 6).clip(0, 1)


def weather_terms(x: pd.DataFrame, changed: pd.DataFrame | None) -> pd.DataFrame:
    """Four terms from ``change`` for the hours of ``x``. Hours it lacks, or no newer bulletin at all, count as no change."""
    c = pd.DataFrame(columns=["dry", "wet", "cloud"], index=x.index, dtype=float) if changed is None else changed.reindex(x.index)
    warm, cold = seasons(x)
    return pd.DataFrame({"warm dry": warm * c["dry"] / 0.75, "cold dry": cold * c["dry"] / 0.75, "warm wet": warm * c["wet"] / 0.75, "warm cloud": warm * c["cloud"] / 25})


def load_terms(x: pd.DataFrame, today: float | pd.Series) -> pd.DataFrame:
    """Two terms from ``so_far``, the same for every hour of the day."""
    today = pd.Series(today, index=x.index, dtype=float)
    return pd.DataFrame({"today": today, "today, warm": today * seasons(x)[0]})


def shift(x: pd.DataFrame, changed: pd.DataFrame | None, today: float) -> np.ndarray:
    """By how many quarters of its 90% range the news since 10:00 moves the forecast: between -1 and 1."""
    terms = weather_terms(x, changed).join(load_terms(x, today)).fillna(0).clip(-3, 3)
    return np.clip(terms[list(WEIGHTS)].to_numpy() @ np.array(list(WEIGHTS.values())), -1, 1)


def forecast(x: pd.DataFrame, q: np.ndarray, sky: pd.DataFrame, changed: pd.DataFrame | None, today: float) -> np.ndarray:
    """``q`` holds the forecast of 10:00 for the hours of ``x`` (seven rising levels, in MW). ``sky`` is rain, snow and sun."""
    q = np.asarray(q, dtype=float)
    quarter = (q[:, -1] - q[:, 0]) / 4
    return mild_day.forecast(x, q) + ((rain_snow_sun.shift(x, sky) + shift(x, changed, today)) * quarter)[:, None]
