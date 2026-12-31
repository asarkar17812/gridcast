"""The chance of a power outage in New York City today, tomorrow and the day after, by borough and by community district.

Two events, for a whole calendar day in New York time:

- ``homes``, by borough: at some reading at least 1,000 of the utility's customers are without power at the same time. A customer is an
  account with its own meter, which can be a home or a whole building. From the utilities' outage maps, every 15 minutes (EAGLE-I).
- ``reports``, by community district: people in at least two different buildings report to 311 that they have no electricity. That counts
  reports and not outages: a fault inside one building counts as well, and a call to Con Edison alone does not.

Both chances come from regressions that are small enough to read: the area, the season and nine terms of the weather forecast that was out
by about 5:00 in the morning; for the reports also how many came lately, up to two days before. The weights are learnt from earlier years.
What it is compared with is the usual chance of the area at that time of year. docs/power_outages.md has the plan of the test and its results.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast.timeutil import EASTERN

BOROUGHS = {"1": "Manhattan", "2": "Bronx", "3": "Brooklyn", "4": "Queens", "5": "Staten Island"}
DISTRICTS = tuple(f"{b}{n:02d}" for b, count in (("1", 12), ("2", 12), ("3", 18), ("4", 14), ("5", 3)) for n in range(1, count + 1))
CUSTOMERS, BUILDINGS = 1000, 2  # what counts as the event
AHEAD = (0, 1, 2)  # today, tomorrow, the day after
READY = 8  # the newest weather run used is that of this hour UTC or earlier: 07:00 UTC for the Blend, which is out before 5:00 in New York
REPORTS_LATE = 2  # on the morning of a day the reports are complete up to this many days before it
DAY = pd.Timedelta(days=1)

# --- the weather of a day, as forecast --------------------------------------------------

WEATHER = ("gust", "warmth", "rain", "thunder", "coldest", "snow", "ice")
RAIN_CLASSES = {0: 0.0, 1: 0.05, 2: 0.17, 3: 0.37, 4: 0.75, 5: 1.5, 6: 2.5}  # GFS MOS gives rain as a class; inches in the middle of each


def bulletin_rows(table: pd.DataFrame, blend: bool) -> pd.DataFrame:
    """One row per station and forecast hour from the Iowa archive's table: only the last run of each morning, in °F, knots, inches and percent."""
    t = table.assign(run=pd.to_datetime(table["runtime"]), valid=pd.to_datetime(table["ftime"]))
    t = t[t["run"].dt.hour <= READY].drop_duplicates(["station", "run", "valid"])  # the archive repeats a few rows
    made = t["run"].dt.normalize()
    t = t[t["run"] == t.groupby(["station", made])["run"].transform("max")]
    number = lambda name: pd.to_numeric(t[name], errors="coerce") if name in t else pd.Series(np.nan, t.index)  # noqa: E731
    out = pd.DataFrame({"station": t["station"], "made": t["run"].dt.normalize(), "valid": t["valid"], "tmp": number("tmp"), "dpt": number("dpt")})
    if blend:
        inches = number("q06") / 100
        out["gust"], out["rain"], out["thunder"] = 1.23 * number("gst"), inches.where(inches < 9), number("t03")  # 998 and 999 mark a gap
        snow, ice = number("psn"), number("pzr")
    else:  # GFS MOS has no gusts, more thunder and more rain than fell: brought to the same size on 2015 to 2018
        thunder = number("t06_1")
        if "t06" in t:
            thunder = thunder.fillna(pd.to_numeric(t["t06"].astype(str).str.split("/").str[0], errors="coerce"))
        out["gust"], out["rain"], out["thunder"] = 1.69 * number("wsp") + 0.41, 0.82 * number("q06").map(RAIN_CLASSES), 0.68 * thunder
        snow, ice = number("pos"), number("poz")
    out["snow"], out["ice"] = out["rain"] * snow.fillna(0) / 100, out["rain"] * ice.fillna(0) / 100
    return out.reset_index(drop=True)


def _local_day(valid: pd.Series, hours_before: float) -> pd.Series:
    moment = valid - pd.Timedelta(hours=hours_before)
    return moment.dt.tz_localize("UTC").dt.tz_convert(EASTERN).dt.tz_localize(None).dt.normalize()


def daily_weather(rows: pd.DataFrame) -> dict[int, pd.DataFrame]:
    """For each day ahead a table by target day: the seven numbers as known on the morning of making, averaged over the stations.

    Rain, snow and ice are sums over six hours and count for the day of the middle of those hours, thunder likewise over three. For
    today the hours before the newest run come from the run of the day before, and so does rain that the newest run does not give for its first hours."""
    keys = ["station", "made"]
    first = rows.groupby(keys)["valid"].min().rename("first").reset_index()
    old = rows.assign(made=rows["made"] + DAY).merge(first, on=keys)
    old = old[old["valid"] <= old["first"]].drop(columns="first")
    r = rows.set_index([*keys, "valid"]).combine_first(old.set_index([*keys, "valid"])).reset_index()
    r = r.assign(at=_local_day(r["valid"], 0.02), wet=_local_day(r["valid"], 3), storm=_local_day(r["valid"], 1.5), felt=0.6 * r["tmp"] + 0.4 * r["dpt"])
    calm = r.groupby([*keys, r["at"].rename("day")]).agg(gust=("gust", "max"), felt=("felt", "max"), coldest=("tmp", "min"), hours=("tmp", "count"))
    wet = r.groupby([*keys, r["wet"].rename("day")])[["rain", "snow", "ice"]].sum(min_count=1)
    storm = r.groupby([*keys, r["storm"].rename("day")]).agg(thunder=("thunder", "max"))
    t = calm.join(wet).join(storm)
    t = t[t.pop("hours") >= 6].groupby(["made", "day"]).mean()
    ahead = (t.index.get_level_values("day") - t.index.get_level_values("made")).days
    by = {h: t[ahead == h].droplevel("made") for h in AHEAD}
    out = {}
    for h in AHEAD:
        f = by[h].asfreq("D")
        days = f.index
        felt = lambda back: by[max(h - back, 0)]["felt"].reindex(days - back * DAY).set_axis(days).fillna(f["felt"])  # noqa: E731, B023
        f["warmth"] = 0.7 * f["felt"] + 0.2 * felt(1) + 0.1 * felt(2)  # heat builds up in cables and buildings over three days
        out[h] = f[list(WEATHER)]
    return out


# --- the regressions ----------------------------------------------------------------------

TERMS = ("wind", "gale", "warm", "hot", "rain", "thunder", "cold", "snow", "ice")


def weather_terms(w: pd.DataFrame) -> np.ndarray:
    """Nine terms that are zero in calm, mild and dry weather."""
    v = {c: w[c].to_numpy(dtype=float) for c in WEATHER}
    up = lambda x: np.clip(x, 0, None)  # noqa: E731
    return np.column_stack([up(v["gust"] - 18) / 10, up(v["gust"] - 32) / 10, up(v["warmth"] - 66) / 6, up(v["warmth"] - 76) / 6, np.log1p(2 * up(v["rain"])),
                            v["thunder"] / 40, up(25 - v["coldest"]) / 10, np.log1p(4 * up(v["snow"])), np.log1p(10 * up(v["ice"]))])


def season(day: pd.Series, waves: int) -> np.ndarray:
    turn = 2 * np.pi * (pd.DatetimeIndex(day).dayofyear.to_numpy() - 1) / 365.25
    return np.column_stack([f(k * turn) for k in range(1, waves + 1) for f in (np.sin, np.cos)])


def _marks(values: pd.Series, names) -> np.ndarray:
    return np.column_stack([(values == n).to_numpy(dtype=float) for n in names])


def _by(marks: np.ndarray, terms: np.ndarray) -> np.ndarray:
    return np.hstack([marks[:, [i]] * terms for i in range(marks.shape[1])])


def homes_design(d: pd.DataFrame, kind: str) -> tuple[np.ndarray, np.ndarray]:
    """Terms and their penalties. ``usual``: borough and season. ``weather``: borough, one wave of season, the weather, and the weather by borough."""
    b = _marks(d["area"], BOROUGHS)
    if kind == "usual":
        s = season(d["day"], 2)
        return np.hstack([b, s, _by(b, s)]), np.r_[np.full(5, 0.01), np.full(4, 1.0), np.full(20, 8.0)]
    w = weather_terms(d)
    return np.hstack([b, season(d["day"], 1), w, _by(b, w)]), np.r_[np.full(5, 0.01), np.full(2, 1.0), np.full(9, 10.0), np.full(45, 60.0)]


def reports_design(d: pd.DataFrame, kind: str) -> tuple[np.ndarray, np.ndarray]:
    """``usual``: the district's mean of the last 365 days known, and season. ``known``: also the weekday and how many came lately. ``weather``: also the weather."""
    parts, penalty = [np.ones((len(d), 1)), np.log(d[["year"]].to_numpy(dtype=float) + 0.02), season(d["day"], 2)], [0.01, 0.1, *[1.0] * 4]
    if kind in ("known", "weather"):
        v = {c: d[c].to_numpy(dtype=float) for c in ("year", "month", "week", "city_year", "city_week", "city_last")}
        lately = np.log([(v["month"] + 0.05) / (v["year"] + 0.05), (v["week"] + 0.1) / (v["year"] + 0.1), (v["city_week"] + 2) / (v["city_year"] + 2), (v["city_last"] + 4) / (v["city_year"] + 4)]).T
        parts += [_marks(pd.Series(pd.DatetimeIndex(d["day"]).dayofweek), range(6)), lately]
        penalty += [1.0] * 10
    if kind == "weather":
        w = weather_terms(d)
        parts += [w, _by(_marks(d["area"].str[0], BOROUGHS), w)]
        penalty += [*[100.0] * 9, *[1000.0] * 45]
    return np.hstack(parts), np.array(penalty)


def fit(x: np.ndarray, y: np.ndarray, penalty: np.ndarray, counts: bool = False) -> np.ndarray:
    """A regression with penalties on the squares of its weights: logistic, or for counts with the logarithm as link (Poisson)."""
    beta = np.zeros(x.shape[1])
    if counts:
        beta[0] = np.log(y.mean() + 1e-9)
    for _ in range(100):
        line = x @ beta
        mean = np.exp(np.clip(line, -20, 8)) if counts else 1 / (1 + np.exp(-np.clip(line, -30, 30)))
        weight = mean if counts else np.maximum(mean * (1 - mean), 1e-9)
        step = np.linalg.solve((x * weight[:, None]).T @ x + np.diag(penalty + 1e-9), x.T @ (mean - y) + penalty * beta)
        size = np.abs(step).max()
        beta -= step * min(1.0, 3 / size if size else 1.0)
        if size < 1e-8:
            return beta
    raise ValueError("the regression did not settle")


def chance_of_event(line: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-line))


def spread(mean: np.ndarray, y: np.ndarray) -> float:
    """How much more the counts vary than by pure chance: the size of a negative binomial, whose variance is mean + mean²/size."""
    return float((mean**2).sum() / max(((y - mean) ** 2 - mean).sum(), 1e-6 * (mean**2).sum()))


def chance_of_two(mean: np.ndarray, size: float) -> np.ndarray:
    mean = np.asarray(mean, dtype=float)
    none = np.exp(-size * np.log1p(mean / size))
    return 1 - none * (1 + mean * size / (size + mean))


# --- the reports of the last days ------------------------------------------------------------

LATELY = ("year", "month", "week", "city_year", "city_week", "city_last")


def lately(buildings: pd.DataFrame, ahead: int) -> pd.DataFrame:
    """One row per day and district: means of the reports up to ``REPORTS_LATE`` days before the day of making. ``buildings`` has a column per district."""
    lag, city = ahead + REPORTS_LATE, buildings.sum(axis=1)
    mean = lambda t, days: t.rolling(days, min_periods=max(2, days // 3)).mean().shift(lag)  # noqa: E731
    wide = {"year": mean(buildings, 365), "month": mean(buildings, 28), "week": mean(buildings, 7)}
    out = pd.concat({k: v.rename_axis(index="day", columns="area").stack() for k, v in wide.items()}, axis=1)
    whole = pd.DataFrame({"city_year": mean(city, 365), "city_week": mean(city, 7), "city_last": city.shift(lag)}).rename_axis("day")
    return out.join(whole, on="day").dropna().reset_index()
