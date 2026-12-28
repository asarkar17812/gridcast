"""The days around a holiday on which many people host family and friends or stay in, for docs/holiday_windows.md.

The windows are not chosen here. They are the holiday travel periods for which the American Automobile Association (AAA) publishes its forecasts:

- Memorial Day: Thursday to Monday
- Independence Day: nine days, Saturday to the Sunday of the week after, around the weekday on which the holiday is kept
- Thanksgiving: Tuesday to the Monday after
- year end: 20 December to 1 January. AAA moves the first day by a day or two from year to year; here it is fixed
- Labor Day: AAA gives none, so it gets the same five days as Memorial Day
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

DAY = pd.Timedelta(days=1)
WINDOWS = ("Memorial Day", "Independence Day", "Labor Day", "Thanksgiving", "year end")
SUMMER, WINTER = WINDOWS[:3], WINDOWS[3:]
FIRST, LAST = 2001, 2027


def _nth(year: int, month: int, weekday: int, n: int) -> pd.Timestamp:
    first = pd.Timestamp(year, month, 1)
    return first + ((weekday - first.dayofweek) % 7 + 7 * (n - 1)) * DAY


@lru_cache
def _windows() -> pd.Series:
    name = {}
    for y in range(FIRST, LAST + 1):
        may, july = pd.Timestamp(y, 5, 31), pd.Timestamp(y, 7, 4)
        memorial, labor, thanks = may - may.dayofweek * DAY, _nth(y, 9, 0, 1), _nth(y, 11, 3, 4)
        kept = july - DAY if july.dayofweek == 5 else july + DAY if july.dayofweek == 6 else july
        saturday = kept - (kept.dayofweek + 2) * DAY
        for w, a, b in ((WINDOWS[0], memorial - 4 * DAY, memorial), (WINDOWS[1], saturday, saturday + 8 * DAY), (WINDOWS[2], labor - 4 * DAY, labor),
                        (WINDOWS[3], thanks - 2 * DAY, thanks + 4 * DAY), (WINDOWS[4], pd.Timestamp(y, 12, 20), pd.Timestamp(y + 1, 1, 1))):
            name |= {d: w for d in pd.date_range(a, b)}
    name |= {pd.Timestamp(FIRST, 1, 1): WINDOWS[4]}
    return pd.Series(name).sort_index()


def windows(days: pd.DatetimeIndex) -> pd.Series:
    """The window each day belongs to, or an empty text."""
    return _windows().reindex(days).fillna("")


def marked(days: pd.DatetimeIndex) -> np.ndarray:
    """True on days that the frozen calendar marks already: federal holidays, the day after one, 24 December to 2 January and the day after Thanksgiving."""
    holidays = USFederalHolidayCalendar().holidays(f"{FIRST - 1}-12-01", f"{LAST}-12-31")
    thanks = pd.DatetimeIndex([_nth(y, 11, 3, 4) + DAY for y in range(FIRST, LAST + 1)])
    between = ((days.month == 12) & (days.day >= 24)) | ((days.month == 1) & (days.day <= 2))
    return days.isin(holidays) | days.isin(holidays + DAY) | between | days.isin(thanks)


# --- telling the model ----------------------------------------------------------------------------------------------------------

WAYS = ("one window", "each window", "storms", "storms and windows", "storms and days off")


def columns(x: pd.DataFrame, way: str, storms: pd.DataFrame) -> dict[str, np.ndarray]:
    """The columns that ``way`` adds to the linear and the weather-driven part. ``storms`` holds the rain and snow (inches of water) that the
    bulletin of the morning before expects for each day. Heat is the expected mean temperature above 18 degrees.

    - "one window": a mark for the days of all windows that the frozen calendar does not mark, one for Monday to Friday and one for weekends
    - "each window": such a mark for each of the five windows
    - "storms": rain and snow on every day of the year, no window. It shows what storms are worth by themselves
    - "storms and windows": "each window" and "storms", and heat, rain and snow once more inside the windows only
    - "storms and days off": "storms", and rain and snow once more on weekends and holidays only, when most people are at home anyway
    """
    day = x["local_day"]
    days = pd.DatetimeIndex(day.unique())
    name = windows(days)
    new = name.where(~marked(days), "")
    of = lambda daily: day.map(daily).to_numpy(dtype=float)  # noqa: E731
    z = {}
    if way == "one window":
        weekend = days.dayofweek >= 5
        z["window, Monday to Friday"], z["window, weekend"] = of((new.ne("") & ~weekend).astype(float)), of((new.ne("") & weekend).astype(float))
    if way in ("each window", "storms and windows"):
        z |= {f"window {w}": of(new.eq(w).astype(float)) for w in WINDOWS}
    if way.startswith("storms"):
        wet = storms.reindex(days).fillna(0.0)
        z["rain"], z["snow"] = of(wet["rain"]), of(wet["snow"])
    if way == "storms and windows":
        inside = of(name.ne("").astype(float))
        z["heat in a window"] = inside * np.maximum(x["blend_tmean"].fillna(0.0).to_numpy() - 18, 0.0)
        z["rain in a window"], z["snow in a window"] = inside * z["rain"], inside * z["snow"]
    if way == "storms and days off":
        off = np.maximum(x["weekday"].to_numpy() >= 5, x["holiday"].to_numpy())
        z["rain on a day off"], z["snow on a day off"] = off * z["rain"], off * z["snow"]
    return z
