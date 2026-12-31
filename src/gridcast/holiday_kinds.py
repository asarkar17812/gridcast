"""Each holiday and each kind of day off school by itself, for the next load model. The frozen model is only called here, never edited.

The frozen calendar has one mark for all federal holidays, one for the day after and one for 24 December to 2 January and the day after
Thanksgiving. ``kinds`` gives every such day its own name instead, and the public schools' days off as well. ``WAYS`` holds the ways of telling
the model that were compared in docs/each_holiday.md:

- "own marks": a yes-or-no column for each kind in the linear and the weather-driven part. The boosted trees keep the frozen marks, because
  their leaves hold at least 20 days and no holiday comes that often. "Moved apart" gives a column of its own to the weekday that stands in
  for a holiday on a weekend
- "three marks": the same with three columns, for the six holidays on which nearly everything closes, for the other federal ones, and for days off school
- "strength": the frozen columns, filled with how far load falls on this kind of day at this hour, measured against an average holiday, and learnt
  from all earlier years since 2005 and not only from the few that the model is fitted to
"""
from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from functools import lru_cache

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from gridcast import load_inputs, load_models, school_calendar
from gridcast.load_models import linear
from gridcast.load_models import weather as weather_part

DAY = pd.Timedelta(days=1)
BIG = ("New Year's Day", "Memorial Day", "Independence Day", "Labor Day", "Thanksgiving", "Christmas Day")
OFFICE = ("Martin Luther King Day", "Presidents' Day", "Juneteenth", "Columbus Day", "Veterans Day")
BRIDGE = ("day after Thanksgiving", "Christmas Eve", "26 to 30 December", "New Year's Eve", "2 January", "weekend, 24 December to 2 January")
SCHOOL = ("midwinter recess", "spring recess", "Good Friday", "Jewish high holy days", "other religious or cultural day", "students off, staff at work")
AFTER = "day after a holiday"
MOVED = "holiday kept on another weekday"  # its own date falls on a weekend: Monday 26 December 2011 for Christmas
KINDS = (*BIG, *OFFICE, *BRIDGE, *SCHOOL, AFTER)
_PANDAS = {"New Year's Day": BIG[0], "Memorial Day": BIG[1], "Independence Day": BIG[2], "Labor Day": BIG[3], "Thanksgiving Day": BIG[4], "Christmas Day": BIG[5],
           "Birthday of Martin Luther King, Jr.": OFFICE[0], "Washington's Birthday": OFFICE[1], "Juneteenth National Independence Day": OFFICE[2],
           "Columbus Day": OFFICE[3], "Veterans Day": OFFICE[4]}
SCHOOLS_KNOWN = pd.Timestamp("2008-09-01")  # the first day of the school calendars at hand


@lru_cache
def _names() -> pd.Series:
    """The name of every day from 2005 to 2027 that has one."""
    federal = USFederalHolidayCalendar().holidays("2004-12-01", "2027-12-31", return_name=True)
    name = {d: _PANDAS[next(k for k in _PANDAS if n.startswith(k))] for d, n in federal.items()}
    off, tell = school_calendar.days_off(), {}
    from dateutil.easter import easter
    for d, kind in off.items():
        if d == pd.Timestamp(easter(d.year)) - 2 * DAY:
            tell[d] = "Good Friday"
        elif kind == school_calendar.RELIGIOUS:
            tell[d] = "Jewish high holy days" if d.month in (9, 10) and d not in _OTHER else "other religious or cultural day"
        elif kind in (school_calendar.MIDWINTER, school_calendar.SPRING, school_calendar.STAFF):
            tell[d] = kind
    for d in pd.date_range("2005-01-01", "2027-12-31"):
        if d in name:
            continue
        if d - DAY in name and name[d - DAY] == "Thanksgiving":
            name[d] = "day after Thanksgiving"
        elif (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day <= 2):
            name[d] = "weekend, 24 December to 2 January" if d.dayofweek >= 5 else {(12, 24): "Christmas Eve", (12, 31): "New Year's Eve", (1, 2): "2 January", (1, 1): "2 January"}.get((d.month, d.day), "26 to 30 December")
        elif d in tell:
            name[d] = tell[d]
    days = pd.Series(name)
    for d in federal.index:
        if d + DAY not in days.index:
            days[d + DAY] = AFTER
    return days.sort_index()


_OTHER = {pd.Timestamp(d) for d in ("2015-09-24", "2016-09-12", "2025-10-20")}  # Eid al-Adha twice and Diwali, in the months of the Jewish holy days


def kinds(days: pd.DatetimeIndex) -> pd.Series:
    """The kind of each day, or an empty text on an ordinary one."""
    return _names().reindex(days).fillna("")


def unknown(days: pd.DatetimeIndex) -> np.ndarray:
    """Days before September 2008 on which the schools may have been closed: left out of the long record."""
    m, d, early = days.month, days.day, days < SCHOOLS_KNOWN
    named = kinds(days).ne("").to_numpy()
    maybe = ((m == 2) & (d >= 15) & (d <= 28)) | ((m == 3) & (d >= 18)) | (m == 4) | ((m == 9) & (d >= 3)) | ((m == 10) & (d <= 16)) | ((m == 11) & (d <= 8)) | ((m == 6) & (d <= 14))
    return early & maybe & (days.dayofweek < 5) & ~named


# --- how far each kind of day lowers load, from the long record -------------------------------------------------------------


def surroundings(record: pd.DataFrame) -> pd.DataFrame:
    """Everything but the kinds that moves a day's load: weather, weekday, season and the level of each month."""
    relu, days, z = lambda v: np.maximum(v, 0.0), record.index, {}  # noqa: E731
    wd, t, before, dew = days.dayofweek, record["temp"], record["temp before"], record["dew"]
    for k in (0, 1, 3, 4, 5, 6):
        z[f"weekday {k}"] = (wd == k).astype(float)
    z["t"] = t
    for k in (4, 8, 12, 16, 20, 24):
        z[f"t>{k}"] = relu(t - k)
    for k in (18, 23):
        z[f"before>{k}"] = relu(before - k)
    z["before<10"], z["dew>13"], z["dew>18"] = relu(10 - before), relu(dew - 13), relu(dew - 18)
    off = ((wd >= 5) | kinds(days).isin(BIG + OFFICE).to_numpy()).astype(float)
    z["off*heat"], z["off*cold"] = off * relu(t - 18), off * relu(10 - t)
    for k in (1, 2, 3):
        angle = 2 * np.pi * k * days.dayofyear / 365.25
        z[f"sin{k}"], z[f"cos{k}"] = np.sin(angle), np.cos(angle)
    z = pd.DataFrame(z, index=days)
    return z.join(pd.get_dummies(pd.Series(days.strftime("%Y-%m"), index=days), dtype=float))


def effects(record: pd.DataFrame, target: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Change of ``target`` (days by hours) on each kind of day against an ordinary day of the same weekday, month and weather: the mean of each
    kind, every single day, and the usual step from a weekday to a Sunday."""
    z, kind = surroundings(record), kinds(record.index)
    ok = target.notna().all(axis=1) & z.notna().all(axis=1) & ~unknown(record.index)
    z, y, kind = z[ok], target[ok], kind[ok]
    z = z.loc[:, z.any()]
    marks = pd.get_dummies(kind, dtype=float).drop(columns="", errors="ignore")
    a = np.column_stack([marks, z])
    scale = np.sqrt((a**2).mean(0))
    b = np.linalg.solve((a / scale).T @ (a / scale) + 1e-6 * np.eye(a.shape[1]), (a / scale).T @ y.to_numpy()) / scale[:, None]
    plain = z.to_numpy() @ b[marks.shape[1]:]
    each = (y - plain)[kind != ""]
    week = pd.DataFrame(b[marks.shape[1]:], index=z.columns, columns=y.columns)
    sunday = week.loc["weekday 6"] - week.reindex([f"weekday {k}" for k in range(5)]).fillna(0.0).mean()
    return pd.DataFrame(b[: marks.shape[1]], index=marks.columns, columns=y.columns), each.assign(kind=kind[kind != ""]), sunday


def strengths(record: pd.DataFrame, steady: float = 1.0) -> pd.DataFrame:
    """For each kind and hour, the change in load as a share of the average federal holiday's change over the whole day, so that nights, when a
    holiday changes little, get a small mark. A kind seen on few days is drawn towards its group by ``steady`` days."""
    load = np.log(record[[f"load {h}" for h in range(24)]].set_axis(range(24), axis=1))
    b, each, _ = effects(record, load)
    n = each["kind"].value_counts()
    federal = [k for k in BIG + OFFICE if k in b.index]
    out = pd.DataFrame(0.0, index=KINDS, columns=range(24))
    for group in (BIG, OFFICE, BRIDGE, SCHOOL, (AFTER,)):
        seen = [k for k in group if k in b.index]
        middle = b.loc[seen].mean() if seen else 0.0
        for k in group:
            have = n.get(k, 0)
            out.loc[k] = (have * b.loc[k] + steady * middle) / (have + steady) if have else middle
    return out / b.loc[federal].to_numpy().mean()


# --- telling the model ----------------------------------------------------------------------------------------------------------


def _by_hour(x: pd.DataFrame, table: pd.DataFrame, names: pd.Series, only: tuple[str, ...]) -> np.ndarray:
    row = table.index.get_indexer(names.where(names.isin(only)))
    return np.where(row >= 0, table.to_numpy()[row, x["local_hour"].to_numpy()], 0.0)


def filled(x: pd.DataFrame, table: pd.DataFrame, schools: bool) -> pd.DataFrame:
    """``x`` with the frozen calendar's three columns filled by strength. Christmas and New Year's Day no longer count as days between."""
    days = pd.DatetimeIndex(x["local_day"].unique())
    names = x["local_day"].map(kinds(days))
    between = BRIDGE + (SCHOOL if schools else ())
    after = x["after_holiday"].where(names.isin([AFTER, ""]), 0.0) if schools else x["after_holiday"].where(~names.isin(BRIDGE), 0.0)
    return x.assign(holiday=_by_hour(x, table, names, BIG + OFFICE), bridge=_by_hour(x, table, names, between), after_holiday=after)


@contextmanager
def own_columns(marks: Callable[[pd.DataFrame], dict[str, np.ndarray]]):
    """Give the linear and the weather-driven part the columns that ``marks`` makes from their inputs, next to the frozen ones."""
    mean_inputs, design = linear.mean_inputs, weather_part.design
    linear.mean_inputs = lambda x, d: mean_inputs(x, d).assign(**marks(x))
    weather_part.design = lambda x, w, low, high: design(x, w, low, high).assign(**marks(x))
    try:
        yield
    finally:
        linear.mean_inputs, weather_part.design = mean_inputs, design


def _marks(x: pd.DataFrame, groups: dict[str, tuple[str, ...]], apart: bool) -> dict[str, np.ndarray]:
    days = pd.DatetimeIndex(x["local_day"].unique())
    names = x["local_day"].map(kinds(days).mask(moved(days), MOVED) if apart else kinds(days))
    return {f"is {g}": names.isin(k).to_numpy(float) for g, k in groups.items()}


def moved(days: pd.DatetimeIndex) -> np.ndarray:
    """True on a weekday that stands in for a holiday whose own date is a Saturday or Sunday."""
    own = {BIG[0]: (1, 1), BIG[2]: (7, 4), BIG[5]: (12, 25), OFFICE[2]: (6, 19), OFFICE[4]: (11, 11)}
    return np.array([k in own and (d.month, d.day) != own[k] for d, k in kinds(days).items()], dtype=bool)


THREE = {"big holidays": BIG, "office holidays": OFFICE, "days off school": SCHOOL}
WAYS = ("frozen", "three marks", "own marks", "own marks moved apart", "strength", "strength and schools")


def with_kinds(part: str, way: str, table: pd.DataFrame | None = None, parts: dict | None = None):
    """One part of the frozen model, fitted and used on days marked in one of ``WAYS``. ``table`` comes from ``strengths``."""
    call = (parts or load_models.PARTS)[part]
    if way == "frozen" or (part == "boosted trees" and not way.startswith("strength")):
        return call
    if way.startswith("strength"):
        schools = way.endswith("schools")
        return lambda xt, yt, x: call(filled(xt, table, schools), yt, filled(x, table, schools))
    apart = way.endswith("apart")
    groups = THREE if way == "three marks" else {k: (k,) for k in KINDS + ((MOVED,) if apart else ())}

    def fit_predict(xt, yt, x):
        with own_columns(lambda z: _marks(z, groups, apart)):
            return call(xt, yt, x)

    return fit_predict
