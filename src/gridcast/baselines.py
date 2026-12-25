"""Forecasts with no fitted parameters: the floor any model must beat."""
from __future__ import annotations

import pandas as pd

from gridcast.panel import MEASUREMENT_DELAY
from gridcast.timeutil import EASTERN


def _days_earlier(index: pd.DatetimeIndex, days: int) -> pd.DatetimeIndex:
    """The same Eastern clock hour some days earlier, as UTC.

    Subtracting 24 h in UTC slips by an hour across a clock change. Where the
    earlier day repeats the hour, take the first; where it skips it, the next.
    """
    wall = index.tz_convert(EASTERN).tz_localize(None) - pd.Timedelta(days=days)
    first = [True] * len(wall)
    return wall.tz_localize(EASTERN, ambiguous=first, nonexistent="shift_forward").tz_convert("UTC")


def days_ago(series: pd.Series, days: int) -> pd.Series:
    """Same clock hour, a fixed number of days back.

    days=7 is safe for the day-ahead block. days=1 is valid only for a rolling
    24-hour horizon: at 10:00 on D-1 most of that day has not happened yet.
    """
    return pd.Series(series.reindex(_days_earlier(series.index, days)).to_numpy(), index=series.index)


def latest_same_hour(series: pd.Series, decision: pd.Series) -> pd.Series:
    """Same clock hour from yesterday if published by the decision time, else the day before."""
    published = _days_earlier(series.index, 1) + MEASUREMENT_DELAY <= pd.DatetimeIndex(decision)
    return days_ago(series, 1).where(published, days_ago(series, 2))


def recent_profile(series: pd.Series, days: int = 28) -> pd.Series:
    """Mean for that clock hour over the last ``days`` fully published days (D-2 and earlier)."""
    return pd.concat([days_ago(series, k) for k in range(2, days + 2)], axis=1).mean(axis=1, skipna=False)


def score(actual: pd.Series, forecast: pd.Series) -> dict:
    e = (forecast - actual).dropna()
    a = actual[e.index]
    return {
        "n": int(len(e)),
        "mae": float(e.abs().mean()),
        "rmse": float((e**2).mean() ** 0.5),
        "bias": float(e.mean()),
        "wape": float(e.abs().sum() / a.abs().sum()),
    }
