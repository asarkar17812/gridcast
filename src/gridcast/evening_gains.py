"""Gridcast's evening forecast: tomorrow's load forecast of 10:00, brought up to date at 21:00.

    q_evening = q + (m + r + n + g) * w / 4      for all seven levels q of an hour, with w the width of its 90% range

``q`` is the saved forecast of 10:00, ``m`` the mild-day correction (mild_day.py) and ``r`` the one for rain, snow and sun
(rain_snow_sun.py). ``n`` and ``g`` are what has become known since 10:00:

- ``n``, the weather news: the four terms of evening.py from the bulletin that starts at 19:00 (or else the newest six-hourly
  one that is six hours old), less the one the 10:00 forecast used, with the weights below. Held between -1 and 1.
- ``g``, the load: how far the load was from the forecasts of 10:00 in each hour known at 21:00. These are the hours from 00:00 to
  19:00 of today and all 24 of yesterday, each with a gain of its own for each hour of tomorrow, and the mean miss of each of
  the five days before. Held between -3 and 3.

A miss is measured in quarters of the forecast's 90% range and held within 3. An hour without a miss takes that of the hour
before. If more than three of today's hours have none, the load moves nothing: a miss carried over many hours misleads.
Every number is fixed here and in evening_gains.json, and nothing is fitted when a forecast is made. Where the numbers
come from is in docs/evening_hourly.md, and what the forecast is tested by in docs/evening_forecast.md. The daily forecast of
10:00 does not use this file.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from gridcast import evening, mild_day, rain_snow_sun

DAYS = 7  # days before tomorrow whose misses are used: today, yesterday, and five more for their means
LAST_HOUR = evening.LAST_HOUR  # of today: load for an hour counts as known two hours after it starts
CAP, NEWS_CAP = 3.0, 1.0  # largest moves by the load and by the weather news, in quarters of the 90% range
STUCK = 3  # this many equal values in a row are a frozen meter and no load
MOST_MISSING = 3  # with more of today's known hours without a miss than this, the load is not used
# Ridge fit on every usable hour from January 2024 to November 2026, on top of the forecast moved by gains that had not seen
# the day, rounded (scripts/evening_hourly.py fit). Not refitted.
WEATHER = {"warm dry": 0.191, "cold dry": -0.192, "warm wet": 0.146, "warm cloud": -0.057}
# One row for each hour of tomorrow: an intercept and a gain for each name in KNOWN. Fitted once on 2011 to 2019 and on
# January 2024 to November 2026 (scripts/evening_hourly.py fit). Not refitted.
_numbers = json.loads(Path(__file__).with_name("evening_gains.json").read_text(encoding="utf-8"))
KNOWN: list[str] = _numbers["known"]
GAINS = np.array([_numbers["gains"][str(hour)] for hour in range(24)], dtype=float)


def misses(load: pd.Series, middle: pd.Series, low: pd.Series, high: pd.Series) -> pd.Series:
    """Each hour's miss of a forecast of 10:00 in quarters of its 90% range, held within 3. Missing where the load is missing
    or frozen. All four are in time order with the same index, and may run over several days."""
    load = pd.Series(load, dtype=float)
    run = (load != load.shift()).cumsum()
    real = load.where(run.map(run.value_counts()) < STUCK)
    return ((real - middle) / ((high - low) / 4)).clip(-3, 3)


def by_day(miss: pd.Series, local_day: pd.Series, local_hour: pd.Series) -> pd.DataFrame:
    """One row a day, one column an hour. The hour that comes twice in autumn is averaged, the one missing in spring is empty."""
    table = miss.groupby([np.asarray(local_day), np.asarray(local_hour)]).mean().unstack()
    return table.reindex(index=pd.date_range(table.index[0], table.index[-1]), columns=range(24))


def known(miss: pd.DataFrame) -> pd.DataFrame:
    """What is known at 21:00 when day D (a row) is forecast, from ``by_day``: the hours 00:00 to 19:00 of the day before, all
    24 of the day before that, and the mean of each of the five days before. A missing hour takes the miss of the hour before,
    in the order of the hours from 00:00 two days before; with no earlier hour it counts as no miss. A mean is taken over the
    hours the day has, and a day without any counts as no miss."""
    hours = pd.concat([miss.shift(2).add_prefix("D-2, hour "), miss.shift(1).loc[:, :LAST_HOUR].add_prefix("D-1, hour ")], axis=1)
    means = [miss.mean(axis=1).shift(k).fillna(0.0).rename(f"D-{k}, mean") for k in range(3, DAYS + 1)]
    return pd.concat([hours.ffill(axis=1).fillna(0.0), *means], axis=1)[KNOWN]


def move(local_hour: np.ndarray, seen: pd.Series) -> np.ndarray:
    """By how many quarters of its 90% range the load of the last days moves each hour of tomorrow: between -3 and 3.
    ``seen`` is tomorrow's row of ``known``."""
    rows = GAINS[np.asarray(local_hour, dtype=int)]
    return np.clip(rows[:, 0] + rows[:, 1:] @ seen[KNOWN].to_numpy(dtype=float), -CAP, CAP)


def news(x: pd.DataFrame, changed: pd.DataFrame | None) -> np.ndarray:
    """By how many quarters the weather news moves the forecast: between -1 and 1."""
    terms = evening.weather_terms(x, changed).fillna(0).clip(-3, 3)
    return np.clip(terms[list(WEATHER)].to_numpy() @ np.array(list(WEATHER.values())), -NEWS_CAP, NEWS_CAP)


def forecast(x: pd.DataFrame, q: np.ndarray, sky: pd.DataFrame, changed: pd.DataFrame | None, seen: pd.Series | None) -> np.ndarray:
    """``q`` holds the forecast of 10:00 for the hours of ``x`` (seven rising levels, in MW). ``sky`` is rain, snow and sun,
    ``changed`` the weather news and ``seen`` tomorrow's row of ``known``. Without ``seen`` the load moves nothing."""
    q = np.asarray(q, dtype=float)
    quarter = (q[:, -1] - q[:, 0]) / 4
    load = move(x["local_hour"].to_numpy(), seen) if seen is not None else np.zeros(len(x))
    return mild_day.forecast(x, q) + ((rain_snow_sun.shift(x, sky) + news(x, changed) + load) * quarter)[:, None]
