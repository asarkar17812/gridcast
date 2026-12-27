"""Two candidates for a later version: the evening and the same-day forecast with a fresher weather bulletin.

No daily run uses this file. It fixes what the candidates are, so that they can be made again for the days of 2027 from what
the daily runs saved and from NOAA's archive, and be judged then: docs/fresher_bulletin_2027.md.

Each candidate is the forecast it changes, with two differences:

- **the newer bulletin** is the one that starts two hours before the forecast is made, at 19:00 New York time for the evening
  forecast and at 04:00 for the same-day forecast, if it was uploaded no later than two hours after its start. Its text and
  its upload time are those this project saved first or, if it saved none, those NOAA's archive gives when the candidate is
  made. Otherwise it is the newer bulletin that the daily run used;
- **the weights** are those below, fitted like the forecast's own with that bulletin.

The older bulletin, the load, the forecast it starts from and every other number are those of the forecast it changes. The
change of the day's mean temperature and wet bulb is taken over the hours of the day that both bulletins cover, as
``evening.change`` takes it. The bulletin of 04:00 has no value before 08:00 in summer or 10:00 in winter, so for the same-day
candidate these are the later hours of the day.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast import evening, mild_day, rain_snow_sun, today
from gridcast.timeutil import EASTERN

AGE = pd.Timedelta(hours=2)  # how long before the forecast is made the fresher bulletin starts, and by when it must be uploaded
# Ridge fits on every usable hour, January 2024 to November 2026, rounded (scripts/fresher_bulletin.py fit). Not refitted.
EVENING = {"warm dry": 0.241, "cold dry": -0.229, "warm wet": 0.178, "warm cloud": -0.072, "today": 0.217, "today, warm": -0.001}
SAME_DAY = {"today": 0.319, "today, next hours": 0.201, "today, warm": 0.116, "late yesterday": 0.026, "warm dry": 0.193, "cold dry": -0.238, "warm wet": 0.143, "warm cloud": -0.011}


def start(day: pd.Timestamp, hour: int) -> pd.Timestamp:
    """The start, in UTC, of the bulletin that is two hours old at ``hour`` New York time on ``day``. For the evening candidate
    ``day`` is the day before the one forecast and ``hour`` is 21; for the same-day candidate it is the day itself and 6."""
    return (day + pd.Timedelta(hours=hour)).tz_localize(EASTERN).tz_convert("UTC") - AGE


def counts(started: pd.Timestamp, uploaded: pd.Timestamp) -> bool:
    """Was the bulletin public when the forecast was made? ``uploaded`` is the upload time on record for the text that is used."""
    return uploaded <= started + AGE


def evening_forecast(x: pd.DataFrame, q: np.ndarray, sky: pd.DataFrame, changed: pd.DataFrame | None, so_far: float) -> np.ndarray:
    """As ``evening.forecast``, with the weights above. ``changed`` is ``evening.change`` of the newer and the first bulletin."""
    q = np.asarray(q, dtype=float)
    terms = evening.weather_terms(x, changed).join(evening.load_terms(x, so_far)).fillna(0).clip(-3, 3)
    news = np.clip(terms[list(EVENING)].to_numpy() @ np.array(list(EVENING.values())), -1, 1)
    return mild_day.forecast(x, q) + ((rain_snow_sun.shift(x, sky) + news) * (q[:, -1] - q[:, 0]) / 4)[:, None]


def same_day_forecast(x: pd.DataFrame, q: np.ndarray, changed: pd.DataFrame | None, so_far: float, late: float) -> np.ndarray:
    """As ``today.forecast``, with the weights above. ``changed`` is ``evening.change`` of the newer and the older bulletin."""
    if (x["local_hour"] < today.MADE_AT).any():
        raise ValueError("the same-day forecast covers the hours from 06:00 on")
    q = np.asarray(q, dtype=float)
    terms = today.load_terms(x, so_far, late).join(evening.weather_terms(x, changed)).fillna(0).clip(-3, 3)
    news = np.clip(terms[list(SAME_DAY)].to_numpy() @ np.array(list(SAME_DAY.values())), -today.CAP, today.CAP)
    return q + (news * (q[:, -1] - q[:, 0]) / 4)[:, None]
