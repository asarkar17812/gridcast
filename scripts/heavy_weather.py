"""Does weather fetched more often, at more places, or of other kinds help the forecast, above all on heavy weather days?

    python scripts/heavy_weather.py tables     what was known of each day's weather at 6, 9, 12, 15 and 18:00, hour by hour
    python scripts/heavy_weather.py ceiling    how much of the miss perfect weather forecasts would remove, 2011 to 2014
    python scripts/heavy_weather.py develop    the four questions on 2012 to 2014, where their settings were chosen (with 2011 to learn from)
    python scripts/heavy_weather.py judge      once: the four questions on 2015 to 2019, by the rule in docs/heavy_weather.md
    python scripts/heavy_weather.py street     do 475 street sensors tell more than three stations? Summers of 2018 and 2019, in hindsight
    python scripts/heavy_weather.py after      after that: the same on January 2025 to October 2026, and the hindsight table for the years after 2014

Needs scripts/heavy_weather_data.py, ``scripts/old_years.py download`` and ``build``, ``scripts/structure.py fit 2011-01 2019-12`` and, for
``after``, ``scripts/four_ideas.py parts``.
The plan and the results are in docs/heavy_weather.md. Results go to data/audit/heavy_weather.json: cuts, and losses and errors in MW,
none of NYISO's values.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from functools import lru_cache  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import heavy_weather_data as data  # noqa: E402
import old_years  # noqa: E402
import same_day  # noqa: E402
import structure  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.load_inputs import wet_bulb  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

HOUR, DAY = pd.Timedelta(hours=1), pd.Timedelta(days=1)
AUDIT = bronze.ROOT / "data" / "audit" / "heavy_weather.json"
TIMES = (6, 9, 12, 15, 18)  # New York time on the day itself
AGE = 2  # load counts as known two hours after its hour starts, and a bulletin two hours after its own start
SETS = {"Central Park": ("KNYC",), "three stations": data.MODEL, "eight stations": data.STATIONS}
DEVELOPED, HELD_BACK = ("2011-01-01", "2014-12-31"), ("2015-01-01", "2019-12-31")
RECENT = ("2025-01-01", "2026-10-31")  # NOAA's archive of hourly bulletins ends here
FIRST_SCORED = "2012-01-01"  # after a year to learn from

# Settings, all chosen on 2012 to 2014
LOAD_PENALTY, WEATHER_PENALTY, DAY_BEFORE_PENALTY = 100.0, 300.0, 600.0
WIDTHS = np.round(np.arange(0.3, 1.61, 0.05), 2)  # factors tried on the range
AHEAD = ((0, 3), (3, 6), (6, 24))  # each with its own factor, by hours ahead

# The rule
BOUNDARY = 2.5  # 2.5% shared by four questions
WORSE = -0.002  # the most that the other days may lose

# Watches, warnings and advisories by kind of weather. Coastal flood, surf, fog, fire and frost are left out.
KINDS = {
    "heat": {"HT", "EH", "XH"},
    "cold": {"WC", "CW", "EC"},
    "snow and ice": {"WW", "WS", "BZ", "IS", "ZR", "SN", "HS", "LE", "BS", "IP"},
    "wind": {"WI", "HW"},
    "heavy rain": {"FF", "FA", "FL"},
    "thunderstorms": {"SV", "TO"},
    "tropical storm": {"TR", "HU", "SS", "TY", "HF"},
}


# --- the weather of every hour --------------------------------------------------


def wide(f: pd.DataFrame, column: str, index: list[str]) -> pd.DataFrame:
    return f.set_index([*index, "station"])[column].unstack("station").reindex(columns=data.STATIONS)


@lru_cache
def measured() -> dict[str, pd.DataFrame]:
    """Airport reports by hour (UTC) and station. A report of 51 minutes past counts for the next full hour, as in the model's own files."""
    raw = pd.read_parquet(data.HOME / "asos.parquet")
    raw["hour"], codes = raw["valid"].dt.ceil("h"), raw["wxcodes"].fillna("").astype(str)
    raw["thunder"], raw["snow"] = codes.str.contains("TS").astype(float), codes.str.contains("SN").astype(float)
    cover = {"CLR": 0.0, "SKC": 0.0, "FEW": 20.0, "SCT": 40.0, "BKN": 70.0, "OVC": 100.0, "VV": 100.0}
    raw["cloud"] = raw[["skyc1", "skyc2", "skyc3"]].apply(lambda s: s.str.strip().map(cover)).max(axis=1)
    raw["wind"] = raw[["gust", "peak_wind_gust", "sknt"]].max(axis=1)
    raw["tmp"], raw["dpt"] = (data.hot.celsius(pd.to_numeric(raw[c], errors="coerce")) for c in ("tmpf", "dwpf"))
    by = raw.sort_values("valid").groupby(["hour", "station"])
    out = by.agg(tmp=("tmp", "last"), dpt=("dpt", "last"), rain=("p01i", "max"), thunder=("thunder", "max"), snow=("snow", "max"), cloud=("cloud", "last"), wind=("wind", "max")).reset_index()
    out["wet"] = wet_bulb(out["tmp"], out["dpt"])
    return {c: wide(out, c, ["hour"]) for c in ("tmp", "wet", "rain", "thunder", "snow", "cloud", "wind")}


@lru_cache
def bulletins() -> dict[str, pd.DataFrame]:
    """The hourly bulletins (LAMP) by start, as a full hour, and hour forecast. One column a station."""
    raw = pd.read_parquet(data.HOME / "lamp.parquet")
    raw["run"] = raw["run"].dt.floor("h")
    raw["wet"] = wet_bulb(raw["tmp"], raw["dpt"])
    raw = raw.drop_duplicates(["run", "valid_time", "station"], keep="last")
    return {c: wide(raw, c, ["run", "valid_time"]) for c in ("tmp", "wet", "cloud", "rain_hour", "thunder")}


@lru_cache
def day_ahead() -> dict[str, pd.DataFrame]:
    """The bulletin that the forecast of 10:00 used (GFS MOS, 00 UTC the day before) by start and hour forecast, one column a station."""
    parts = [old_years.mos_bulletins(s).assign(station=f"K{s}") for s in ("NYC", "LGA", "JFK")]
    near = pd.concat(parts).rename(columns={"temperature_2m": "tmp", "dew_point_2m": "dpt", "cloud_cover": "cloud"})
    raw = pd.concat([near[near["run"].dt.hour == 0], pd.read_parquet(data.HOME / "ahead.parquet")])[["station", "run", "valid_time", "tmp", "dpt", "cloud"]]
    raw["wet"] = wet_bulb(raw["tmp"], raw["dpt"])
    raw = raw.drop_duplicates(["run", "valid_time", "station"])
    out = {}
    for c in ("tmp", "wet", "cloud"):
        t = wide(raw, c, ["run", "valid_time"])
        lead = (t.index.get_level_values(1) - t.index.get_level_values(0)) / HOUR
        out[c] = t[(lead >= 24) & (lead <= 60)]
    return out


@lru_cache
def day_ahead_recent() -> dict[str, pd.DataFrame]:
    """The same for 2025 and 2026, when the forecast of 10:00 used the National Blend."""
    raw = pd.read_parquet(data.HOME / "recent.parquet")
    raw["wet"] = wet_bulb(raw["tmp"], raw["dpt"])
    return {c: wide(raw, c, ["run", "valid_time"]) for c in ("tmp", "wet", "cloud")}


def first_known(x: pd.DataFrame, bulletin: dict[str, pd.DataFrame]) -> dict[str, np.ndarray]:
    """The day-ahead bulletin for every hour of ``x``: hours by stations, filled in between its three-hourly values."""
    runs = pd.DatetimeIndex(x["local_day"].dt.tz_localize("UTC") - DAY)
    out = {}
    for name, table in bulletin.items():
        steps = [table.reindex(pd.MultiIndex.from_arrays([runs, x.index.floor("3h") + k * HOUR])).to_numpy() for k in (0, 3)]
        share = ((x.index - x.index.floor("3h")) / HOUR / 3).to_numpy()[:, None]
        out[name] = np.where(share == 0, steps[0], steps[0] * (1 - share) + steps[1] * share)
    return out


def moments(x: pd.DataFrame, hour: int) -> pd.DatetimeIndex:
    """``hour`` New York time on the day of each row, in UTC."""
    return pd.DatetimeIndex((x["local_day"] + hour * HOUR).dt.tz_localize(EASTERN)).tz_convert("UTC")


def known_at(x: pd.DataFrame, hour: int) -> dict[str, np.ndarray]:
    """The weather of every hour of the day as known at ``hour``: airport reports up to the start of the newest bulletin, then that
    bulletin. Chances of rain and thunder come from the bulletin alone."""
    start = moments(x, hour) - AGE * HOUR
    seen, place = np.asarray(x.index <= start)[:, None], pd.MultiIndex.from_arrays([start, x.index])
    b = {c: t.reindex(place).to_numpy() for c, t in bulletins().items()}
    return b | {c: np.where(seen, measured()[c].reindex(x.index).to_numpy(), b[c]) for c in ("tmp", "wet", "cloud")}


def around(table: np.ndarray, stations: tuple[str, ...]) -> np.ndarray:
    """Mean over the stations that have a value."""
    part = table[:, [data.STATIONS.index(s) for s in stations]]
    count = np.isfinite(part).sum(axis=1)
    return np.where(count > 0, np.nansum(part, axis=1) / np.maximum(count, 1), np.nan)


def heavy_days(x: pd.DataFrame, before: pd.Series | None = None) -> pd.DataFrame:
    """For every day of ``x`` and kind of weather: is a watch, warning or advisory for one of the five boroughs in force on that day?
    ``before`` counts only those sent by then (one moment a day)."""
    a = pd.read_parquet(data.HOME / "alerts.parquet")
    a = a[a["significance"].isin(["W", "A", "Y"])]
    first, last = (a[c].dt.tz_convert(EASTERN).dt.tz_localize(None).dt.normalize() for c in ("begins", "ends"))
    days = pd.DatetimeIndex(x["local_day"].unique())
    limit = np.full(len(days), np.datetime64("2100-01-01")) if before is None else before.dt.tz_localize(None).to_numpy()
    out = {}
    for kind, codes in KINDS.items():
        k = a["phenomenon"].isin(codes).to_numpy()
        f, t, sent = first[k].to_numpy(), last[k].to_numpy(), a.loc[k, "sent"].dt.tz_localize(None).to_numpy()
        out[kind] = np.array([bool(((f <= d) & (t >= d) & (sent <= m)).any()) for d, m in zip(days.to_numpy(), limit)])
    return pd.DataFrame(out, index=days)


def tables() -> None:
    """Every hour of 2011 to 2019 and of 2025 and 2026, saved, because reading the bulletins takes a while."""
    for name, (x, _), bulletin in (("", old(), day_ahead()), ("_recent", recent_years(), day_ahead_recent())):
        first = first_known(x, bulletin)
        np.savez_compressed(data.HOME / f"first{name}.npz", **first)
        truth = around(measured()["tmp"].reindex(x.index).to_numpy(), data.MODEL)
        size = lambda t, rows, truth=truth: float(np.nanmean(np.abs(around(t, data.MODEL) - truth)[rows]))  # noqa: E731
        morning = None
        for hour in TIMES:
            now, left = known_at(x, hour), (x["local_hour"] >= hour).to_numpy()
            morning = morning or now
            np.savez_compressed(data.HOME / f"known_{hour:02d}{name}.npz", **now)
            print(f"{x['local_day'].iloc[0]:%Y} to {x['local_day'].iloc[-1]:%Y}, {hour:02d}:00: known for {np.isfinite(around(now['tmp'], data.MODEL)).mean():.1%} of hours. Mean error of the temperature over the hours left: "
                  f"newest bulletin {size(now['tmp'], left):.2f} C, that of 06:00 {size(morning['tmp'], left):.2f} C, day-ahead bulletin {size(first['tmp'], left):.2f} C", flush=True)


def saved(name: str, rows: np.ndarray) -> dict[str, np.ndarray]:
    """A saved table for the rows of ``setting``."""
    parts = [np.load(data.HOME / f"{name}.npz")]
    if len(rows) > len(parts[0]["tmp"]):
        parts.append(np.load(data.HOME / f"{name}_recent.npz"))
    return {c: np.concatenate([p[c] for p in parts])[rows] for c in parts[0]}


# --- weather as terms ------------------------------------------------------------


def seasons(x: pd.DataFrame) -> dict[str, np.ndarray]:
    """Warm is 0 at a day's mean of 15 degrees C and 1 at 21, cold 0 at 15 and 1 at 9, as in the live forecasts. Mild is the rest."""
    mean = x["blend_tmean"].to_numpy()
    warm, cold = np.clip((mean - 15) / 6, 0, 1), np.clip((15 - mean) / 6, 0, 1)
    return {"warm": warm, "cold": cold, "mild": 1 - warm - cold}


def by_season(x: pd.DataFrame, terms: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([terms.mul(v, axis=0).add_suffix(f" {k}") for k, v in seasons(x).items()], axis=1)


def by_part_of_day(x: pd.DataFrame, terms: pd.DataFrame) -> pd.DataFrame:
    hour = x["local_hour"].to_numpy()
    return pd.concat([terms.mul((hour >= a) & (hour < b), axis=0).add_suffix(f", {a} to {b}") for a, b in ((0, 7), (7, 12), (12, 18), (18, 24))], axis=1)


def news(x: pd.DataFrame, now: dict[str, np.ndarray], first: dict[str, np.ndarray], stations: tuple[str, ...], hour: int | None = None) -> pd.DataFrame:
    """The later knowledge less the first, over the stations: temperature and wet bulb over the day and over the last six hours, and cloud.
    With ``hour`` also over the hours whose load is known, because the misses of those hours tell about their weather already."""
    d = pd.DataFrame({c: around(now[c] - first[c], stations) for c in ("tmp", "wet", "cloud")}, index=x.index)
    of_day = x["local_day"].to_numpy()
    day, near = d.groupby(of_day), d.rolling(6, min_periods=3).mean()
    enough = day["tmp"].transform("count") >= 20
    out = pd.DataFrame({"dry": day["tmp"].transform("mean").where(enough), "wet": day["wet"].transform("mean").where(enough), "dry near": near["tmp"], "wet near": near["wet"], "cloud": d["cloud"] / 25})
    if hour is not None:
        so_far = d[["tmp", "wet"]].where(x["local_hour"] <= hour - AGE).groupby(of_day).transform("mean")
        out["dry so far"], out["wet so far"] = so_far["tmp"], so_far["wet"]
    return out


def storm_terms(x: pd.DataFrame, hour: int, now: dict[str, np.ndarray]) -> pd.DataFrame:
    """Rain and thunder at the eight stations: chances in the newest bulletin, for the hour and the rest of the day, and the rain measured so far."""
    rain, thunder = (pd.Series(around(now[c], data.STATIONS), index=x.index) for c in ("rain_hour", "thunder"))
    left, day = x["local_hour"] >= hour, x["local_day"].to_numpy()
    rain, thunder = rain.where(left).fillna(0), thunder.bfill(limit=1).where(left).fillna(0)  # thunder is given every second hour
    fallen = measured()["rain"].reindex(x.index).mean(axis=1).fillna(0).where(np.asarray(x.index <= moments(x, hour) - AGE * HOUR), 0)
    return pd.DataFrame({"rain chance": rain / 50, "rain chance, rest of day": rain.groupby(day).transform("mean") / 50, "thunder chance": thunder / 25,
                         "thunder chance, rest of day": thunder.groupby(day).transform("max") / 25, "rain so far": np.log1p(fallen.groupby(day).transform("sum") * 25.4)})


@lru_cache
def expected() -> pd.DataFrame:
    """Rain and snow in the day-ahead bulletin: means over the eight stations by start and end of six hours."""
    path = data.HOME / "expected.parquet"
    if not path.exists():
        with old_years.apart():
            files = [bronze.ROOT / r["path"] for r in bronze.read_manifest("iem") if r["key"].startswith("mos/")]
        raw = pd.concat([pd.read_csv(f, usecols=["runtime", "ftime", "p06", "q06", "pos", "poz"], low_memory=False) for f in [*files, *sorted((data.HOME / "ahead").glob("*.csv")), *sorted((data.HOME / "recent").glob("GFS_*.csv"))]])
        raw = raw[raw["runtime"].str[11:13] == "00"]
        raw["run"], raw["time"] = (pd.to_datetime(raw[c]).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
        raw["amount"] = raw["q06"].map({0: 0.0, 1: 0.05, 2: 0.17, 3: 0.37, 4: 0.75, 5: 1.5, 6: 2.5})  # inches: the middle of NOAA's classes
        raw["ice"] = (raw["pos"].fillna(0) + raw["poz"].fillna(0)).clip(upper=100) / 100
        raw.groupby(["run", "time"])[["p06", "amount", "ice"]].mean().to_parquet(path)
    return pd.read_parquet(path)


def rain_and_snow(x: pd.DataFrame) -> pd.DataFrame:
    """What the day-ahead bulletin says at 10:00 the day before: chance of rain, rain and snow, for the six hours and for the day."""
    run, end = pd.DatetimeIndex(x["local_day"].dt.tz_localize("UTC") - DAY), (x.index + HOUR).ceil("6h")
    e = expected().reindex(pd.MultiIndex.from_arrays([run, end])).set_axis(x.index).fillna(0)
    size = np.log1p(e["amount"] * 25.4)
    out = pd.DataFrame({"rain chance": e["p06"] / 50, "rain": size * (1 - e["ice"]), "snow": size * e["ice"]})
    out[["rain, day", "snow, day"]] = out[["rain", "snow"]].groupby(x["local_day"].to_numpy()).transform("mean")
    return by_part_of_day(x, by_season(x, out))


# --- the forecasts ----------------------------------------------------------------


@lru_cache
def old() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The inputs of 2011 to 2019 and Gridcast's forecast of 10:00 the day before, made as in scripts/structure.py."""
    f = structure.mix(structure.old_parts("2011-01", "2019-12"), structure.PLAIN)
    return structure.old_inputs().loc[f.index], f


def recent_parts() -> pd.DataFrame:
    """The three models and the simple rule one by one since January 2025, from ``scripts/four_ideas.py parts``, rounded as in the table behind the published results."""
    parts = pd.read_parquet(bronze.ROOT / "data" / "silver" / "load_parts.parquet").astype("float32")
    return parts[parts.index >= pd.Timestamp("2025-01-01", tz=EASTERN)]


@lru_cache
def recent_years() -> tuple[pd.DataFrame, pd.DataFrame]:
    """The same for 2025 and 2026."""
    x, parts = pd.read_parquet(bronze.ROOT / "data" / "silver" / "load_inputs.parquet"), recent_parts()
    x = x[x["local_day"].between(*RECENT)]
    f = structure.mix({n: parts.loc[x.index, [f"{n}|{q}" for q in ls.LEVELS]].set_axis(old()[1].columns, axis=1) for n in structure.PLAIN}, structure.PLAIN)
    return x, f


def setting(last: str) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    """The inputs and the forecast of 10:00 up to ``last``, and which rows of the saved tables they are. 2020 to 2024 are never among them."""
    x, f = old()
    if last > HELD_BACK[1]:
        both = [c for c in x if c in recent_years()[0]]
        x, f = pd.concat([x[both], recent_years()[0][both]]), pd.concat([f, recent_years()[1]])
    k = (x["local_day"] <= last).to_numpy()
    return x[k], f[k], k


def day_before(x: pd.DataFrame, f: pd.DataFrame, terms: pd.DataFrame) -> pd.DataFrame:
    """The forecast of 10:00 moved by a ridge correction on ``terms``, refitted every month on the days before it."""
    quarter, target = (f.iloc[:, -1] - f.iloc[:, 0]) / 4, same_day.misses(x, f).to_numpy()
    z, size = terms.fillna(0).clip(-3, 3).to_numpy(), np.zeros(len(x))
    for past, now in structure.months(x):
        a = z[past]
        size[now] = np.clip(z[now] @ np.linalg.solve(a.T @ a + DAY_BEFORE_PENALTY * np.eye(a.shape[1]), a.T @ target[past]), -1, 1)
    return f.add(size * quarter, axis=0)


def grid(x: pd.DataFrame, values: np.ndarray) -> np.ndarray:
    """Days by hours by columns: ``structure.by_day`` for many columns at once. The hour that comes twice in autumn is averaged."""
    day = ((x["local_day"] - x["local_day"].iloc[0]) // DAY).to_numpy()
    total, count = np.zeros((day[-1] + 1, 24, values.shape[1])), np.zeros((day[-1] + 1, 24, 1))
    np.add.at(total, (day, x["local_hour"].to_numpy()), values)
    np.add.at(count, (day, x["local_hour"].to_numpy()), 1)
    return total / np.maximum(count, 1)


def known_misses(miss: pd.DataFrame, hour: int) -> np.ndarray:
    """What is known at ``hour`` on day D (a row) of the misses of the starting forecast: today so far, the two days before by hour,
    and the means of five more. This is ``structure.known`` at 06:00, for any hour of the day."""
    filled = miss.fillna(0.0)
    parts = [filled.loc[:, : hour - AGE], filled.shift(1).fillna(0.0), filled.shift(2).fillna(0.0)]
    return np.column_stack([*parts, *[filled.mean(axis=1).shift(k).fillna(0.0) for k in range(3, 8)]])


def update(x: pd.DataFrame, f: pd.DataFrame, hour: int, terms: pd.DataFrame | None, first: str = FIRST_SCORED) -> pd.DataFrame:
    """The starting forecast brought up to date at ``hour`` for the hours left, refitted every month on the days before it.

    Each hour's miss is explained by the known misses, with gains of its own, and by the weather terms, with weights that all hours share:
    the terms count only for what the known misses do not say already. Then comes one factor on the range by hours ahead."""
    quarter = (f.iloc[:, -1] - f.iloc[:, 0]) / 4
    y, size = structure.by_day(x, same_day.misses(x, f)), structure.by_day(x, quarter)
    days, z = y.index, known_misses(y, hour)
    z = np.column_stack([np.ones(len(z)), z])
    w = None if terms is None else grid(x, terms.fillna(0).clip(-3, 3).to_numpy(float))
    move, months = np.full((len(days), 24), np.nan), pd.period_range(first, days[-1], freq="M")
    penalty = LOAD_PENALTY * np.eye(z.shape[1])
    penalty[0, 0] = 0.0
    for m in months:
        past, now = np.asarray(days < m.start_time - 2 * DAY), np.asarray((days >= m.start_time) & (days <= m.end_time))
        if y[now].isna().all(axis=None):  # a month between the old years and the recent ones
            continue
        left, right, kept = 0.0, 0.0, []
        for h in range(hour, 24):
            ok = past & y[h].notna().to_numpy()
            a, v, target = z[ok], size.loc[ok, h].to_numpy(), y.loc[ok, h].to_numpy()[:, None]
            if w is not None:
                target = np.column_stack([target, w[ok, h]])
            av = a * v[:, None]
            g = np.linalg.solve(av.T @ a + v.mean() * penalty, av.T @ target)
            kept.append((h, z[now] @ g))
            if w is not None:
                rest = target - a @ g  # what the known misses leave open, in the miss and in the terms
                left = left + (rest[:, 1:] * v[:, None]).T @ rest[:, 1:] / v.mean()
                right = right + (rest[:, 1:] * v[:, None]).T @ rest[:, 0] / v.mean()
        b = None if w is None else np.linalg.solve(left + WEATHER_PENALTY * np.eye(w.shape[2]), right)
        for h, base in kept:
            move[now, h] = base[:, 0] + (0 if b is None else (w[now, h] - base[:, 1:]) @ b)
    place = (days.get_indexer(x["local_day"]), x["local_hour"].to_numpy())
    middle = f.iloc[:, ls.MIDDLE].to_numpy() + np.clip(move[place], -4, 4) * quarter.to_numpy()
    spread, factor = f.to_numpy() - f.iloc[:, [ls.MIDDLE]].to_numpy(), np.ones(len(x))
    month, load, good = x["local_day"].dt.to_period("M"), x["load"].to_numpy(), ls.usable(x).to_numpy() & np.isfinite(middle)
    for low, high in AHEAD:
        k = x["local_hour"].between(hour + low, hour + high - 1).to_numpy()
        use = k & good
        if not use.any():
            continue
        loss = np.column_stack([ls.pinball(load[use], middle[use, None] + c * spread[use]) for c in WIDTHS])
        for m in months[3:]:
            past = x["local_day"].to_numpy()[use] < np.datetime64(m.start_time - 2 * DAY)
            factor[k & (month == m).to_numpy()] = WIDTHS[loss[past].mean(axis=0).argmin()]
    out = pd.DataFrame(middle[:, None] + factor[:, None] * spread, index=x.index, columns=f.columns)
    return out[(x["local_hour"] >= hour) & np.isfinite(middle)]


def variants(x: pd.DataFrame, hour: int, first: dict, now: dict, morning: dict) -> dict[str, pd.DataFrame | None]:
    """The weather terms of every forecast made at ``hour``."""
    out = {f"newest weather, {k}": by_season(x, news(x, now, first, s, hour)) for k, s in SETS.items()}
    three, storms = out["newest weather, three stations"], by_season(x, storm_terms(x, hour, now))
    truth = {c: measured()[c].reindex(x.index).to_numpy() for c in ("tmp", "wet", "cloud")}
    return out | {"load alone": None, "weather of 06:00, three stations": by_season(x, news(x, morning, first, SETS["three stations"], hour)),
                  "newest weather and storm terms": three.join(storms), "storm terms of 06:00": three.join(by_season(x, storm_terms(x, 6, morning))),
                  "in hindsight: temperature, humidity and cloud as measured": by_season(x, news(x, truth, first, SETS["three stations"], hour))}


def one_hour(job: tuple[int, str]) -> dict[str, pd.DataFrame]:
    """The losses of every forecast made at one hour of the day. ``last`` ends the days that are read at all."""
    hour, last = job
    x, f, k = setting(last)
    start = day_before(x, f, rain_and_snow(x))
    return {n: losses(x, update(x, start, hour, z)) for n, z in variants(x, hour, saved("first", k), saved(f"known_{hour:02d}", k), saved("known_06", k)).items()}


# --- scores -------------------------------------------------------------------------


def losses(x: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    y = x.loc[f.index, "load"].to_numpy()
    out = pd.DataFrame({"range": ls.pinball(y, f.to_numpy()), "error": np.abs(y - f.iloc[:, ls.MIDDLE].to_numpy())}, index=f.index)
    return out[ls.usable(x.loc[f.index])]


def compare(x: pd.DataFrame, pairs: list[tuple[pd.DataFrame, pd.DataFrame]], day_sets: dict[str, pd.DatetimeIndex]) -> dict:
    """Losses of a new and an old forecast on the hours that both cover, summed over the hours they are made at: the cut with a 95%
    interval from whole weeks, and the statistic."""
    shared = [a.index.intersection(b.index).intersection(x.index) for a, b in pairs]
    new, old_one = (pd.concat([p[i].loc[s] for p, s in zip(pairs, shared)]) for i in (0, 1))
    day, out = x.loc[new.index, "local_day"], {}
    for name, days in day_sets.items():
        k = day.isin(days).to_numpy()
        if not k.any():
            continue
        a, b = new["range"].to_numpy()[k], old_one["range"].to_numpy()[k]
        week = np.unique((day[k] - pd.Timestamp("2001-01-01")).dt.days // 7, return_inverse=True)[1]
        out[name] = {"days": int(day[k].nunique()), "weeks": int(week.max() + 1), "range loss, MW": [float(b.mean()), float(a.mean())], "cut": ls.gain(a, b, new.index[k]),
                     "statistic": structure.statistic(np.bincount(week, a), np.bincount(week, b), together=structure.TOGETHER_MILD),
                     "mean error, MW": [float(old_one["error"][k].mean()), float(new["error"][k].mean())]}
    return out


def day_sets(x: pd.DataFrame) -> dict[str, pd.DatetimeIndex]:
    """All days; heavy weather, which is a warning sent before 06:00 of the day; the other days; then summer and each kind of weather, whenever warned of."""
    days = pd.DatetimeIndex(x["local_day"].unique())
    sent = pd.Series(pd.DatetimeIndex(days + 6 * HOUR).tz_localize(EASTERN).tz_convert("UTC"), index=days)
    before, ever = heavy_days(x, sent).any(axis=1), heavy_days(x)
    out = {"all days": days, "heavy weather": days[before], "other days": days[~before], "June to August": days[days.month.isin([6, 7, 8])]}
    return out | {k: days[ever[k]] for k in ever}


THREE = "newest weather, three stations"
# question: (the forecast asked about, the one it has to beat, the hours they are made at, the days that decide, the least cut)
QUESTIONS = {
    "weather fetched again during the day": (THREE, "weather of 06:00, three stations", TIMES[1:], "all days", 0.005),
    "eight stations for three": ("newest weather, eight stations", THREE, TIMES, "all days", 0.005),
    "rain and thunder during the day": ("newest weather and storm terms", THREE, TIMES, "heavy weather", 0.01),
}
AT_TEN = "rain and snow at 10:00 the day before"
# shown beside them, deciding nothing
OTHERS = {
    "three stations for Central Park": (THREE, "newest weather, Central Park", TIMES),
    "newest weather on top of the load": (THREE, "load alone", TIMES),
    "newest weather and storm terms on top of the load": ("newest weather and storm terms", "load alone", TIMES),
    "storm terms of the newest bulletin for those of 06:00": ("newest weather and storm terms", "storm terms of 06:00", TIMES[1:]),
    "in hindsight: perfect temperature, humidity and cloud on top of the load": ("in hindsight: temperature, humidity and cloud as measured", "load alone", TIMES),
}


def passed(r: dict, days: str, least: float) -> bool:
    """The rule: enough of a cut and a clear one on the days that decide, and no harm on the rest."""
    calm = r["other days"]["cut"][0] >= WORSE and r["all days"]["cut"][0] > 0
    return bool(r[days]["cut"][0] >= least and r[days]["statistic"] >= BOUNDARY and calm)


def score(first_day: str, last: str) -> dict:
    """Every comparison on the days from ``first_day`` to ``last``, learnt from the days before each month."""
    x, f, _ = setting(last)
    rows = x["local_day"] >= first_day
    ten = losses(x, day_before(x, f, rain_and_snow(x))), losses(x, f)
    with ProcessPoolExecutor(min(4, os.cpu_count())) as pool:
        by_hour = dict(zip(TIMES, pool.map(one_hour, [(t, last) for t in TIMES])))
    x = x[rows]
    sets, out = day_sets(x), {"questions": {}, "others": {}}
    pairs = lambda new, old_one, times: [(by_hour[t][new], by_hour[t][old_one]) for t in times]  # noqa: E731
    for name, (new, old_one, times, days, least) in QUESTIONS.items():
        r = compare(x, pairs(new, old_one, times), sets)
        out["questions"][name] = {"passed": passed(r, days, least), "decided by": days, "days": r, "by hour made": {f"{t:02d}:00": compare(x, pairs(new, old_one, (t,)), {k: sets[k] for k in ("all days", "heavy weather")}) for t in times}}
    r = compare(x, [ten], sets)
    out["questions"][AT_TEN] = {"passed": passed(r, "heavy weather", 0.01), "decided by": "heavy weather", "days": r}
    for name, (new, old_one, times) in OTHERS.items():
        out["others"][name] = compare(x, pairs(new, old_one, times), sets)
    for t in TIMES[1:]:
        out["others"][f"made at {t:02d}:00 instead of 06:00, same hours"] = compare(x, [(by_hour[t][THREE], by_hour[6][THREE])], sets)
    return out


def show(out: dict) -> None:
    for name, q in out["questions"].items():
        print(f"\n{name}: {'PASSED' if q['passed'] else 'not passed'}, decided by {q['decided by']}")
        show_days(q["days"])
        if "by hour made" in q:
            print("    by hour made: " + "  ".join(f"{t} {v['all days']['cut'][0]:+.1%}, heavy weather {v['heavy weather']['cut'][0]:+.1%}" for t, v in q["by hour made"].items()))
    for name, r in out["others"].items():
        print(f"\n{name}")
        show_days(r)


def show_days(r: dict) -> None:
    for s, c in r.items():
        print(f"    {s:16s}{c['days']:5d} days  cut {c['cut'][0]:+.1%} ({c['cut'][1]:+.1%} to {c['cut'][2]:+.1%})  statistic {c['statistic']:.1f}  range loss {c['range loss, MW'][0]:.1f} > {c['range loss, MW'][1]:.1f}  "
              f"mean error {c['mean error, MW'][0]:.0f} > {c['mean error, MW'][1]:.0f} MW")


def record(name: str, out: dict) -> None:
    whole = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    whole[name] = out
    AUDIT.write_text(json.dumps(whole, indent=1) + "\n", encoding="utf-8", newline="\n")


def develop() -> None:
    out = score(FIRST_SCORED, DEVELOPED[1])
    record("2012 to 2014, chosen on", out)
    show(out)


def judge() -> None:
    if AUDIT.exists() and "2015 to 2019, judged once" in json.loads(AUDIT.read_text(encoding="utf-8")):
        sys.exit("2015 to 2019 were judged already.")
    out = score(*HELD_BACK)
    record("2015 to 2019, judged once", out)
    show(out)


# --- what perfect weather forecasts would remove -------------------------------------


def by_kind(x: pd.DataFrame, f: pd.DataFrame, flags: pd.DataFrame) -> dict:
    """The forecast's misses on the days of each kind of weather, and on the days of the same months without any."""
    ok = ls.usable(x)
    x, f = x[ok], f[ok]
    miss, loss = x["load"] - f.iloc[:, ls.MIDDLE], pd.Series(ls.pinball(x["load"].to_numpy(), f.to_numpy()), index=x.index)
    inside = ((x["load"] >= f.iloc[:, 0]) & (x["load"] <= f.iloc[:, -1])).astype(float)
    day, any_kind, out = x["local_day"], flags.any(axis=1), {}
    plain = ~day.isin(flags.index[any_kind])
    for kind in [*flags, "any"]:
        k = day.isin(flags.index[any_kind if kind == "any" else flags[kind]])
        if k.any():
            months = day[k].dt.month.value_counts(normalize=True)
            usual = lambda v, w=months: float((v[plain].groupby(day[plain].dt.month).mean().reindex(w.index) * w).sum() / w.sum())  # noqa: E731
            out[kind] = {"days": int(day[k].nunique())} | {n: [float(v[k].mean()), usual(v)] for n, v in (("mean error, MW", miss.abs()), ("mean miss, MW", miss), ("range loss, MW", loss), ("in the 90% range", inside))}
    return out


def weather_seen(x: pd.DataFrame) -> pd.DataFrame:
    """Rain, thunder, snow and wind as measured: means over the eight stations, for the hour and what came before it."""
    rain, thunder, snow, wind = (measured()[c].reindex(x.index).mean(axis=1).fillna(0) for c in ("rain", "thunder", "snow", "wind"))
    day = x["local_day"].to_numpy()
    return pd.DataFrame({
        "rain": np.log1p(rain * 25.4), "rain, 6 hours": np.log1p(rain.rolling(6, min_periods=1).sum() * 25.4), "rain, day": np.log1p(rain.groupby(day).transform("sum") * 25.4),
        "thunder, 3 hours": thunder.rolling(3, min_periods=1).max(), "thunder, day": thunder.groupby(day).transform("max"),
        "snow, 6 hours": snow.rolling(6, min_periods=1).mean(), "snow, day": snow.groupby(day).transform("mean"),
        "wind": (wind - 15) / 10, "wind, day": (wind.groupby(day).transform("mean") - 15) / 10})


def upper_air(x: pd.DataFrame) -> pd.DataFrame:
    """The balloons at Upton at 12 UTC of the day and 00 UTC at its end: energy for storms, water in the air, instability."""
    raw = pd.read_parquet(data.HOME / "soundings.parquet")
    raw = raw.assign(time=pd.to_datetime(raw["valid"], utc=True, format="ISO8601").dt.floor("h")).drop_duplicates("time").set_index("time")
    value = lambda c: pd.to_numeric(raw[c], errors="coerce")  # noqa: E731
    f = pd.DataFrame({"energy": np.sqrt(value("mucape_jkg").clip(lower=0)) / 20, "water": value("pwater_mm") / 15, "totals": (value("total_totals") - 40) / 10})
    day = pd.DatetimeIndex(x["local_day"]).tz_localize("UTC")
    return pd.concat([f.reindex(day + k * HOUR).set_axis(x.index).add_suffix(f", {k}") for k in (12, 24)], axis=1)


def left_out(x: pd.DataFrame, z: np.ndarray, target: np.ndarray) -> np.ndarray:
    """The miss in quarters of the range explained by ``z`` with weights for four parts of the day, each month predicted from all the others."""
    month, out, ok, part = x["local_day"].dt.to_period("M").astype(str).to_numpy(), np.zeros(len(x)), np.isfinite(target), x["local_hour"].to_numpy() // 6
    z = np.column_stack([np.where((part == b)[:, None], np.nan_to_num(np.clip(z, -5, 5)), 0) for b in range(4)])
    whole, right = z[ok].T @ z[ok], z[ok].T @ target[ok]
    for m in np.unique(month):
        k = ok & (month == m)
        out[month == m] = z[month == m] @ np.linalg.solve(whole - z[k].T @ z[k] + 300 * np.eye(z.shape[1]), right - z[k].T @ target[k])
    return out


def remove(first_day: str, last: str) -> dict:
    """In hindsight: the mean error of the forecast of 10:00 if the weather as measured had been known, one kind of record after the other."""
    x, f, k = setting(last)
    rows = (x["local_day"] >= first_day).to_numpy()
    first = {c: v[rows] for c, v in saved("first", k).items()}
    x, f = x[rows], f[rows]
    truth = {c: measured()[c].reindex(x.index).to_numpy() for c in ("tmp", "wet", "cloud")}
    three, five, flags = news(x, truth, first, data.MODEL), news(x, truth, first, data.AROUND), heavy_days(x)
    steps = {"temperature, humidity and cloud at the three stations": three, "the same at five stations around": five - three, "rain, thunder, snow and wind": weather_seen(x), "balloon": upper_air(x),
             "watches, warnings and advisories": flags.astype(float).reindex(x["local_day"]).set_axis(x.index)}
    quarter, target, ok, day = ((f.iloc[:, -1] - f.iloc[:, 0]) / 4).to_numpy(), same_day.misses(x, f).to_numpy(), ls.usable(x).to_numpy(), x["local_day"]
    sets = {"all days": ok, "any warning": ok & day.isin(flags.index[flags.any(axis=1)]).to_numpy(), "no warning": ok & ~day.isin(flags.index[flags.any(axis=1)]).to_numpy()} | {c: ok & day.isin(flags.index[flags[c]]).to_numpy() for c in flags}
    error, terms = (x["load"] - f.iloc[:, ls.MIDDLE]).to_numpy(), []
    out = {"misses by kind of weather": by_kind(x, f, flags), "mean error, MW": {"as forecast": {s: float(np.abs(error[m]).mean()) for s, m in sets.items() if m.any()}}}
    for name, g in steps.items():
        terms.append(by_season(x, g))
        rest = error - left_out(x, pd.concat(terms, axis=1).to_numpy(float), target) * quarter
        out["mean error, MW"][f"and {name}"] = {s: float(np.abs(rest[m]).mean()) for s, m in sets.items() if m.any()}
    return out


def show_removed(out: dict) -> None:
    for kind, r in out["misses by kind of weather"].items():
        print(f"{kind:16s}{r['days']:5d} days  " + "  ".join(f"{k} {v[0]:.2f} (usual {v[1]:.2f})" for k, v in r.items() if k != "days"))
    steps = out["mean error, MW"]
    print(pd.DataFrame(steps).T.round(1).to_string())


def beyond_a_constant(first_day: str, last: str) -> dict:
    """Asked by the review after the judging: how much of the gain at 10:00 is rain and snow, and how much a plain correction by season and
    part of the day, which the same terms can make as well?"""
    x, f, _ = setting(last)
    rain, plain = rain_and_snow(x), by_part_of_day(x, by_season(x, pd.DataFrame({"plain": 1.0}, index=x.index)))
    only, both = losses(x, day_before(x, f, plain)), losses(x, day_before(x, f, plain.join(rain)))
    x = x[x["local_day"] >= first_day]
    sets = day_sets(x)
    sets = {k: sets[k] for k in ("all days", "heavy weather", "other days", "snow and ice")} | {"heavy weather without snow and ice": sets["heavy weather"].difference(sets["snow and ice"])}
    sets |= {f"heavy weather, {y}": d for y, d in sets["heavy weather"].groupby(sets["heavy weather"].year).items()}
    return {"plain correction": compare(x, [(only, losses(x, f.loc[x.index]))], sets), "rain and snow on top of it": compare(x, [(both, only)], sets)}


def after() -> None:
    """Only once the old years are judged. 2025 and 2026 were seen many times before: they can hold an idea back, not confirm it."""
    if "2015 to 2019, judged once" not in json.loads(AUDIT.read_text(encoding="utf-8")):
        sys.exit("Judge 2015 to 2019 first.")
    for name, days in (("2015 to 2019", HELD_BACK), ("January 2025 to October 2026", RECENT)):
        out = remove(*days)
        record(f"{name}, in hindsight", out)
        show_removed(out)
        out = beyond_a_constant(*days)
        record(f"{name}, rain and snow at 10:00 beyond a plain correction", out)
        for part, r in out.items():
            print(f"\n{name}: {part}")
            show_days(r)
    out = score(*RECENT)
    record("January 2025 to October 2026, seen before", out)
    show(out)


def street() -> None:
    """In hindsight, with the measured weather at the three stations known: do the street sensors take off more of the miss of 10:00?

    Their temperature counts as the difference from the three stations, less its usual course over the day. The same differences moved by one
    or two weeks tell nothing about the day: they show how much such terms take off by chance. Two weeks at a time are predicted from the rest."""
    x, f, k = setting(HELD_BACK[1])
    sensors = pd.read_parquet(data.HOME / "street.parquet").pivot_table(index=["day", "hour"], columns="borough", values="tmp")
    city = sensors.mean(axis=1).where(sensors.notna().sum(axis=1) >= 4).reindex(pd.MultiIndex.from_arrays([x["local_day"], x["local_hour"]])).set_axis(x.index)
    found, day, hour = measured()["tmp"].reindex(x.index), x["local_day"], x["local_hour"]
    three = found[list(data.MODEL)].mean(axis=1)
    truth = {c: measured()[c].reindex(x.index).to_numpy() for c in ("tmp", "wet", "cloud")}
    known = news(x, truth, saved("first", k), data.MODEL).assign(level=(three - 22) / 5, square=((three - 22) / 5) ** 2)
    known["level, day"] = known["level"].groupby(day).transform("mean")
    target, quarter, error = same_day.misses(x, f), (f.iloc[:, -1] - f.iloc[:, 0]) / 4, x["load"] - f.iloc[:, ls.MIDDLE]
    ok = (city.groupby(day).transform("count") >= 22) & target.notna() & known.notna().all(axis=1) & ls.usable(x)

    def beyond(other: pd.Series, weeks: int = 0) -> pd.DataFrame:
        d = other - three
        d = (d - d[ok].groupby(hour[ok]).mean().reindex(hour).to_numpy()).shift(168 * weeks)
        return pd.DataFrame({"now": d, "day": d.groupby(day).transform("mean"), "near": d.rolling(6, min_periods=3).mean()}).fillna(0)

    week, part = ((day[ok] - pd.Timestamp("2001-01-01")).dt.days // 7).to_numpy(), hour[ok].to_numpy() // 6

    def missed(terms: pd.DataFrame) -> pd.Series:
        z = np.column_stack([np.ones(ok.sum()), terms[ok].to_numpy()])
        z, y, move = np.column_stack([np.where((part == p)[:, None], z, 0) for p in range(4)]), target[ok].to_numpy(), np.zeros(ok.sum())
        for w in np.unique(week // 2):
            rest = week // 2 != w
            move[~rest] = z[~rest] @ np.linalg.solve(z[rest].T @ z[rest] + 100 * np.eye(z.shape[1]), z[rest].T @ y[rest])
        return (error[ok] - move * quarter[ok]).abs()

    base, tried = missed(known), {"five stations around": beyond(found[list(data.AROUND)].mean(axis=1)), "street sensors": beyond(city)} | {f"street sensors, {w:+d} weeks": beyond(city, w) for w in (-2, -1, 1, 2)}
    out = {"days": int(day[ok].nunique()), "mean error, MW": {"as forecast": float(error[ok].abs().mean()), "three stations known": float(base.mean())}, "less error than with three stations, MW": {}}
    pick = np.random.default_rng(0).integers(0, len(np.unique(week)), (4000, len(np.unique(week))))
    for name, terms in tried.items():
        less = (base - missed(known.join(terms.add_prefix(f"{name} ")))).groupby(week).agg(["sum", "count"]).to_numpy()
        drawn = less[pick].sum(axis=1)
        out["less error than with three stations, MW"][name] = [float(less[:, 0].sum() / less[:, 1].sum()), *map(float, np.percentile(drawn[:, 0] / drawn[:, 1], [2.5, 97.5]))]
    record("street sensors, summers of 2018 and 2019, in hindsight", out)
    print(json.dumps(out, indent=1))


def ceiling() -> None:
    out = remove(*DEVELOPED)
    record("2011 to 2014, in hindsight", out)
    show_removed(out)


if __name__ == "__main__":
    jobs = {"tables": tables, "ceiling": ceiling, "develop": develop, "judge": judge, "street": street, "after": after}
    if len(sys.argv) != 2 or sys.argv[1] not in jobs:
        sys.exit(__doc__)
    jobs[sys.argv[1]]()
