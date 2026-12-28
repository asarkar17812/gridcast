"""Gridcast's combined forecast: three methods averaged, with everything that has passed a test on top, at three hours of the day.

    10:00 the day before     q10 = mix + (m + r) w / 4
    21:00 the day before     q21 = q10 + (n + g) w / 4
    06:00 on the day         q06 = q21 + u w / 4                 for the hours from 06:00 on

Each line holds for all seven levels q of an hour, with w the width of its 90% range, so the levels of an hour move together.

- ``mix`` is the mean of the weather-driven part of the frozen model, a neural network and a pretrained time-series model, level
  by level, as scripts/mix_forecast.py saves it. On the four great holidays, and on a day without the National Weather Service bulletin,
  it is the mean of the first two only: the third cannot tell Christmas from a Sunday and has nothing in place of the weather.
- ``m``, for mild days (mild_day.py), and ``r``, for rain, snow and sun (rain_snow_sun.py): each between -1 and 1.
- ``n``, the weather news since 10:00 (evening.py), between -1 and 1, and ``g``, the load (evening_gains.py), between -3 and 3: a gain
  for each hour known at 21:00 of how far the load was from the forecasts q10 of the last days.
- ``u``, the eight terms of the same-day forecast (today.py), between -2 and 2.

The terms and limits are those of the files named. The numbers are in combined.json: they were learnt again on the misses of this
forecast, once, on days to November 2026, and nothing is fitted when a forecast is made. How the parts were tested together is in
docs/together.md, how the forecast is made and what it is tested by in docs/combined_2027.md. No other forecast uses this file.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from gridcast import evening, evening_gains, mild_day, rain_snow_sun, today

NUMBERS = json.loads(Path(__file__).with_name("combined.json").read_text(encoding="utf-8")) if Path(__file__).with_name("combined.json").exists() else {}


def quarter(q: np.ndarray) -> np.ndarray:
    return (q[:, -1] - q[:, 0]) / 4


def great_holiday(days: pd.Series) -> pd.Series:
    """New Year's Day, 4 July, Thanksgiving and Christmas, and the Friday or Monday on which one that falls on a weekend is observed."""
    days = pd.Series(pd.to_datetime(days))
    fixed = lambda d: ((d.dt.month == 1) & (d.dt.day == 1)) | ((d.dt.month == 7) & (d.dt.day == 4)) | ((d.dt.month == 12) & (d.dt.day == 25))  # noqa: E731
    thanksgiving = (days.dt.month == 11) & (days.dt.dayofweek == 3) & days.dt.day.between(22, 28)
    return fixed(days) | thanksgiving | ((days.dt.dayofweek == 4) & fixed(days + pd.Timedelta(days=1))) | ((days.dt.dayofweek == 0) & fixed(days - pd.Timedelta(days=1)))


def without_series(x: pd.DataFrame) -> np.ndarray:
    """The hours of ``x`` on days that the pretrained time-series model cannot read: great holidays, and days with an hour that has no temperature."""
    return (great_holiday(x["local_day"]) | x["temp"].isna().groupby(x["local_day"]).transform("any")).to_numpy()


def start(x: pd.DataFrame, mix: np.ndarray, weather: np.ndarray, network: np.ndarray) -> np.ndarray:
    """What the forecast of 10:00 starts from: the mix, or on such days the mean of its two other parts."""
    return np.where(without_series(x)[:, None], (np.asarray(weather, dtype=float) + np.asarray(network, dtype=float)) / 2, np.asarray(mix, dtype=float))


def held(terms: pd.DataFrame, weights: dict[str, float], limit: float) -> np.ndarray:
    """The sum of the terms with their weights, between ``-limit`` and ``limit``. A missing term counts as nothing unusual."""
    return np.clip(terms.fillna(0).clip(-3, 3)[list(weights)].to_numpy() @ np.array(list(weights.values()), dtype=float), -limit, limit)


def at_ten(x: pd.DataFrame, begin: np.ndarray, sky: pd.DataFrame, numbers: dict | None = None) -> np.ndarray:
    """``x`` holds the inputs of the hours forecast, ``begin`` their seven rising levels in MW (``start``), and ``sky`` rain, snow and sun."""
    numbers, q = numbers or NUMBERS, np.asarray(begin, dtype=float)
    mild = np.where(mild_day.applies(x), held(mild_day.terms(x), numbers["mild days"], 1.0), 0.0)
    return q + ((mild + held(rain_snow_sun.terms(x, sky), numbers["rain, snow and sun"], 1.0)) * quarter(q))[:, None]


def at_evening(x: pd.DataFrame, ten: np.ndarray, changed: pd.DataFrame | None, seen: pd.Series | None, numbers: dict | None = None) -> np.ndarray:
    """``ten`` is the forecast of 10:00, ``changed`` the weather news (``evening.change``) and ``seen`` the row of ``evening_gains.known``
    for the day forecast. Without ``seen`` the load moves nothing."""
    numbers, q = numbers or NUMBERS, np.asarray(ten, dtype=float)
    load = np.zeros(len(x))
    if seen is not None:
        gains = np.array([numbers["gains"][str(hour)] for hour in x["local_hour"]], dtype=float)
        load = np.clip(gains[:, 0] + gains[:, 1:] @ seen[numbers["known"]].to_numpy(dtype=float), -evening_gains.CAP, evening_gains.CAP)
    return q + ((held(evening.weather_terms(x, changed), numbers["weather news"], evening_gains.NEWS_CAP) + load) * quarter(q))[:, None]


def at_six(x: pd.DataFrame, evening_forecast: np.ndarray, changed: pd.DataFrame | None, so_far: float, late: float, numbers: dict | None = None) -> np.ndarray:
    """``evening_forecast`` is the forecast of 21:00 for the hours of ``x``, which start at 06:00 or later. ``so_far`` and ``late`` are its misses
    of this morning and of late yesterday (``today.so_far``, ``today.late_yesterday``), ``changed`` the weather news since the evening."""
    if (x["local_hour"] < today.MADE_AT).any():
        raise ValueError("the forecast of 06:00 covers the hours from 06:00 on")
    numbers, q = numbers or NUMBERS, np.asarray(evening_forecast, dtype=float)
    terms = today.load_terms(x, so_far, late).join(evening.weather_terms(x, changed))
    return q + (held(terms, numbers["same day"], today.CAP) * quarter(q))[:, None]
