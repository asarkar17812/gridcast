"""Gridcast's same-day forecast: last evening's forecast for today, brought up to date at 06:00 for the hours from 06:00 on.

    q_today = q_evening + u * w / 4      for all seven levels q of an hour, with w the width of its 90% range

``u`` is a sum of eight terms with fixed weights, held between -2 and 2:

- how far today's load has been from the evening forecast, over the hours that start by 04:00; the same again for the next
  hours, fading to nothing eight hours after 06:00; and the same again on warm days;
- how far yesterday's load was from yesterday's evening forecast in the hours that start from 20:00 to 23:00;
- the weather bulletin that starts at 04:00 if NOAA uploaded it by 06:00, or else the newest six-hourly bulletin that is six
  hours old; less the newer bulletin of the evening forecast it starts from or, if that forecast had none, the six-hourly
  bulletin that was six hours old at 21:00 the evening before (four terms, as in the evening forecast).

Every number is fixed here, and nothing is fitted when a forecast is made. What it is tested by is written in
docs/today_forecast.md. Neither the forecast of 10:00 nor the evening forecast uses this file.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast import evening

MADE_AT, LAST_KNOWN = 6, 4  # New York time today; load for an hour counts as known two hours after it starts
LATE = (20, 23)  # the hours of yesterday that were not known when the evening forecast was made
NEAR, CAP = 8, 2.0  # hours over which "the next hours" fade; the largest move, in quarters of the range
# Ridge fit on every usable hour from 06:00 on, January 2024 to November 2026, on top of the evening forecast of
# evening_gains.py and with the bulletins of 19:00 and 04:00 where they counted, rounded (scripts/evening_hourly.py fit). Not refitted.
WEIGHTS = {"today": 0.286, "today, next hours": 0.208, "today, warm": 0.122, "late yesterday": -0.026, "warm dry": 0.166, "cold dry": -0.194, "warm wet": 0.125, "warm cloud": 0.013}


def mean_miss(load: np.ndarray, q: np.ndarray, local_hour: np.ndarray, first: int, last: int) -> float:
    """Mean miss of a forecast in quarters of its 90% range, each hour held within 3, over the hours that start from
    ``first`` to ``last`` and have a load. Missing if there is none."""
    q, load, hour = np.asarray(q, dtype=float), np.asarray(load, dtype=float), np.asarray(local_hour)
    miss = np.clip((load - q[:, q.shape[1] // 2]) / ((q[:, -1] - q[:, 0]) / 4), -3, 3)
    seen = np.isfinite(miss) & (hour >= first) & (hour <= last)
    return float(miss[seen].mean()) if seen.any() else float("nan")


def so_far(load: np.ndarray, q: np.ndarray, local_hour: np.ndarray) -> float:
    """Today's miss of the evening forecast over the hours known at 06:00. The arguments are the hours of today."""
    return mean_miss(load, q, local_hour, 0, LAST_KNOWN)


def late_yesterday(load: np.ndarray, q: np.ndarray, local_hour: np.ndarray) -> float:
    """Yesterday's miss of yesterday's evening forecast late in the day. The arguments are the hours of yesterday."""
    return mean_miss(load, q, local_hour, *LATE)


def load_terms(x: pd.DataFrame, today: float | pd.Series, late: float | pd.Series, made_at: int = MADE_AT) -> pd.DataFrame:
    """Four terms from ``so_far`` and ``late_yesterday`` for the hours of ``x``."""
    today, late = (pd.Series(v, index=x.index, dtype=float) for v in (today, late))
    ahead = (x["local_hour"] - made_at).clip(lower=0)
    return pd.DataFrame({"today": today, "today, next hours": today * (1 - ahead / NEAR).clip(lower=0), "today, warm": today * evening.seasons(x)[0], "late yesterday": late})


def shift(x: pd.DataFrame, changed: pd.DataFrame | None, today: float, late: float) -> np.ndarray:
    """By how many quarters of its 90% range the forecast moves in each hour of ``x``: between -2 and 2."""
    terms = load_terms(x, today, late).join(evening.weather_terms(x, changed)).fillna(0).clip(-3, 3)
    return np.clip(terms[list(WEIGHTS)].to_numpy() @ np.array(list(WEIGHTS.values())), -CAP, CAP)


def forecast(x: pd.DataFrame, q: np.ndarray, changed: pd.DataFrame | None, today: float, late: float) -> np.ndarray:
    """``q`` holds the evening forecast for the hours of ``x`` (seven rising levels, in MW), which start at 06:00 or later."""
    if (x["local_hour"] < MADE_AT).any():
        raise ValueError("the same-day forecast covers the hours from 06:00 on")
    q = np.asarray(q, dtype=float)
    return q + (shift(x, changed, today, late) * (q[:, -1] - q[:, 0]) / 4)[:, None]
