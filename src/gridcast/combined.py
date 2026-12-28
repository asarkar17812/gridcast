"""Gridcast's combined forecast: three methods averaged, with everything that has passed a test on top, at three hours of the day.

    10:00 the day before     q10 = mix + (m + r) w / 4
    21:00 the day before     q21 = q10 + (n + g) w / 4,          then its range times 0.8 or so
    06:00 on the day         q06 = q21 + u w / 4                 for the hours from 06:00 on, then its range times 0.8 or so

Each line holds for all seven levels q of an hour, with w the width of its 90% range, so the levels of an hour move together. Then the
distance of each level from the middle is multiplied by one fixed factor, because a forecast that knows more needs a narrower range. The
forecast of 06:00 starts from the one of 21:00 as it was before its factor, and measures its misses in that range.

- ``mix`` is the mean of the weather-driven part of the frozen model, a neural network and a pretrained time-series model, level
  by level, as scripts/mix_forecast.py saves it.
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


def times(q: np.ndarray, factor: float) -> np.ndarray:
    """``q`` with the distance of every level from the middle multiplied by ``factor``."""
    middle = q[:, [q.shape[1] // 2]]
    return middle + factor * (q - middle)


def before_factor(evening_forecast: np.ndarray, numbers: dict | None = None) -> np.ndarray:
    """A saved forecast of 21:00 with the range it had before its factor. The one of 06:00 and its misses are measured by this."""
    return times(np.asarray(evening_forecast, dtype=float), 1 / (numbers or NUMBERS)["range"]["21:00"])


def held(terms: pd.DataFrame, weights: dict[str, float], limit: float) -> np.ndarray:
    """The sum of the terms with their weights, between ``-limit`` and ``limit``. A missing term counts as nothing unusual."""
    return np.clip(terms.fillna(0).clip(-3, 3)[list(weights)].to_numpy() @ np.array(list(weights.values()), dtype=float), -limit, limit)


def at_ten(x: pd.DataFrame, mix: np.ndarray, sky: pd.DataFrame, numbers: dict | None = None) -> np.ndarray:
    """``x`` holds the inputs of the hours forecast, ``mix`` their seven rising levels in MW, and ``sky`` rain, snow and sun."""
    numbers, q = numbers or NUMBERS, np.asarray(mix, dtype=float)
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
    moved = q + ((held(evening.weather_terms(x, changed), numbers["weather news"], evening_gains.NEWS_CAP) + load) * quarter(q))[:, None]
    return times(moved, numbers["range"]["21:00"])


def at_six(x: pd.DataFrame, evening_forecast: np.ndarray, changed: pd.DataFrame | None, so_far: float, late: float, numbers: dict | None = None) -> np.ndarray:
    """``evening_forecast`` is the forecast of 21:00 for the hours of ``x``, which start at 06:00 or later, before its factor. ``so_far`` and
    ``late`` are its misses of this morning and of late yesterday (``today.so_far``, ``today.late_yesterday``) in that same range, and
    ``changed`` is the weather news since the evening."""
    if (x["local_hour"] < today.MADE_AT).any():
        raise ValueError("the forecast of 06:00 covers the hours from 06:00 on")
    numbers, q = numbers or NUMBERS, np.asarray(evening_forecast, dtype=float)
    terms = today.load_terms(x, so_far, late).join(evening.weather_terms(x, changed))
    return times(q + (held(terms, numbers["same day"], today.CAP) * quarter(q))[:, None], numbers["range"]["06:00"])
