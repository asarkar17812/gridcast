"""Changes tried for the next load model. The frozen model of the 2027 test is only called here, never edited.

It holds one: a mark on the own date of a holiday that falls on a Saturday or Sunday. The frozen calendar marks only
the weekday on which it is observed, so Saturday 4 July 2026 looked like the day after a holiday.

``STRENGTH`` is the size of that mark: 1 is a full weekday holiday, 0 the frozen calendar. It was taken from load
in 2005 to 2019 by a rule fixed beforehand, which gave 0: no mark is supported (docs/next_load_model.md).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast import load_models
from gridcast.load_score import FitPredict

STRENGTH = 0.0
FIXED = {(1, 1): 0, (6, 19): 2021, (7, 4): 0, (11, 11): 0, (12, 25): 0}  # (month, day): first year. Other holidays never fall on a weekend


def weekend_holiday(days: pd.DatetimeIndex) -> np.ndarray:
    """True on the date of a federal holiday that falls on a Saturday or Sunday."""
    return np.array([d.dayofweek >= 5 and FIXED.get((d.month, d.day), 9999) <= d.year for d in days], dtype=bool)


def mark(x: pd.DataFrame, strength: float) -> pd.DataFrame:
    """``x`` with weekend holidays marked by ``strength`` and no longer as the day after one. The observed weekday keeps its mark."""
    if strength == 0:
        return x
    days = pd.DatetimeIndex(x["local_day"].unique())
    own = x["local_day"].isin(days[weekend_holiday(days)])
    return x.assign(holiday=x["holiday"].mask(own, strength), after_holiday=x["after_holiday"].mask(own, 0.0))


def with_marks(fit_predict: FitPredict, strength: float) -> FitPredict:
    """The same model, fitted and used on marked inputs."""
    return lambda xt, yt, x: fit_predict(mark(xt, strength), yt, mark(x, strength))


def final(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame, strength: float = STRENGTH) -> np.ndarray:
    """The frozen average of three models, with weekend holidays marked."""
    return with_marks(load_models.final, strength)(xt, yt, x)
