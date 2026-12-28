"""Why does one fixed number for each hour of the day give half of Gridcast's gain? For docs/why_simple_works.md. It explains and changes nothing.

    python scripts/why_simple_works.py download    load and load forecasts of all zones, 2005 to 2020 and 2023 to November 2026, and station temperatures (60 MB)
    python scripts/why_simple_works.py build       one table of loads and forecasts, kept in data/research
    python scripts/why_simple_works.py score       every figure of the page, in about half a minute
    python scripts/why_simple_works.py chart       the picture on the page (needs matplotlib, which requirements-lock.txt does not hold)

``score`` also needs data/silver/load_inputs.parquet (build_load_inputs.py). Results go to data/audit/why_simple_works.json: errors
averaged over many days, none of NYISO's values. 2021 and 2022 are closed and never read.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pandas.tseries.holiday import USFederalHolidayCalendar  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import holiday_check as old  # noqa: E402
import older_years  # noqa: E402
from gridcast import baselines, load_inputs, panel  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402
from what_each_part_adds import Weeks  # noqa: E402

DAY = pd.Timedelta(days=1)
HOME = bronze.ROOT / "data" / "research" / "why_simple_works"
SPANS = (("2005-02-01", "2020-12-31"), ("2023-01-01", "2026-11-30"))  # the closed years 2021 and 2022 lie between
CITY = "N.Y.C."
LEADS = range(6)  # NYISO's file for a day also covers the five days after it
CLOCK_MONTHS = ("200707", "201007", "201404", "201605", "201607", "201907", "202507")  # five-minute loads, to see whose clock moved in 2016


def months() -> list[str]:
    return [p.strftime("%Y%m") for a, b in SPANS for p in pd.period_range(a, b, freq="M")]


def download() -> None:
    with old.apart():
        for a, b in SPANS:
            nyiso.fetch(["load", "load_forecast"], a[:7], b[:7])
        for m in CLOCK_MONTHS:
            nyiso.fetch_month("load_5min", m)
        for year in sorted({int(m[:4]) for m in months()}):
            key = f"daily/{year}"
            if not bronze.latest("iem", key):
                query = {"network": "NY_ASOS", "stations": old.STATIONS, "year1": year, "month1": 1, "day1": 1, "year2": year, "month2": 12, "day2": 31,
                         "var": ["max_temp_f", "min_temp_f", "max_dewpoint_f", "min_dewpoint_f"], "format": "csv", "na": "blank"}
                bronze.store("iem", key, ".csv", bronze.get(old.WEATHER, query))


def _load(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load", row).drop_duplicates(["zone", "valid_time"])
    return f.pivot(index="valid_time", columns="zone", values="value")


def _forecast(row: dict) -> pd.DataFrame:
    """By zone the newest forecast posted by 10:00 on the day before, and for the city also those made one to five days earlier."""
    f = nyiso.parse_month("load_forecast", row)
    f["zone"] = f["zone"].str.upper()
    f["lead"] = (f["local_time"].dt.normalize() - f["file_date"]).dt.days
    f["posted"] = older_years.unstamped(f["file_mtime"], f["file_date"])
    return f.loc[f["zone"] != "NYISO", ["zone", "valid_time", "local_time", "file_date", "lead", "posted", "value"]]


def build() -> pd.DataFrame:
    with old.apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    with ProcessPoolExecutor(4) as pool:
        load = pd.concat(pool.map(_load, [rows[f"load/{m}"] for m in months()]))
        ahead = pd.concat(pool.map(_forecast, [rows[f"load_forecast/{m}"] for m in months()]), ignore_index=True)
    index = pd.DatetimeIndex([], tz="UTC").append([pd.date_range(pd.Timestamp(a, tz=EASTERN), pd.Timestamp(b, tz=EASTERN) + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC") for a, b in SPANS])
    load = load[~load.index.duplicated(keep="last")].reindex(index)
    for zone in load:  # three or more equal values: a stuck meter
        v = load[zone]
        load[zone] = v.where((v.groupby((v != v.shift()).cumsum()).transform("size") < 3) & (v > 0))
    in_time = ahead[ahead["posted"] <= ahead["local_time"].dt.normalize() - DAY + pd.Timedelta(hours=panel.DECISION_HOUR)]
    newest = in_time.sort_values("file_date").drop_duplicates(["zone", "valid_time"], keep="last").pivot(index="valid_time", columns="zone", values="value")
    city = ahead[ahead["zone"] == CITY].drop_duplicates(["valid_time", "lead"], keep="last").pivot(index="valid_time", columns="lead", values="value")
    out = pd.concat({"load": load, "forecast": newest.reindex(index), "lead": city.reindex(index)[list(LEADS)]}, axis=1)
    out.columns = [f"{a}|{b}" for a, b in out.columns]
    local = index.tz_convert(EASTERN)
    out["local_day"], out["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    return out.rename_axis("valid_time")


# --- the tables that everything below reads -----------------------------------

AUDIT = bronze.ROOT / "data" / "audit" / "why_simple_works.json"
CHART = bronze.ROOT / "docs" / "images" / "why_simple_works.png"
SUMMER = (6, 7, 8)
ERAS = {"February 2005 to May 2016": ("2005-02-01", "2016-05-31"), "June 2016 to 2019": ("2016-06-01", "2019-12-31"), "2020": ("2020-01-01", "2020-12-31"), "2023 to November 2026": ("2023-01-01", "2026-11-30")}


def city() -> pd.DataFrame:
    """A row per hour with a load: day, clock hour, NYISO's forecast and the miss, load less forecast. Without the stuck hours of May 2025 and the power cuts after Sandy."""
    h = pd.read_parquet(HOME / "history.parquet")
    if h["local_day"].dt.year.isin([2021, 2022]).any():
        raise SystemExit("2021 and 2022 are closed")
    miss = (h[f"load|{CITY}"] - h[f"forecast|{CITY}"]).where(~load_inputs.frozen(h.index) & ~h["local_day"].between(*older_years.SANDY))
    out = pd.DataFrame({"day": h["local_day"], "hour": h["local_hour"], "miss": miss, "forecast": h[f"forecast|{CITY}"], "load": h[f"load|{CITY}"]})
    out["year"], out["month"] = out["day"].dt.year, out["day"].dt.month
    out["summer"] = out["month"].isin(SUMMER)
    return out


def by_day(x: pd.DataFrame, column: str = "miss") -> pd.DataFrame:
    """Days by clock hours."""
    return x.groupby(["day", "hour"])[column].first().unstack()


def between(x: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    return x[x["day"].between(a, b) & x["miss"].notna()]


def by_hour(x: pd.DataFrame) -> np.ndarray:
    return x.groupby("hour")["miss"].mean().reindex(range(24)).to_numpy()


# --- 1. the arithmetic ----------------------------------------------------------


def saved(miss: np.ndarray, c: float) -> float:
    """Mean absolute error saved by adding ``c`` to the forecast."""
    return float((np.abs(miss) - np.abs(miss - c)).mean())


def from_median_and_density(miss: np.ndarray, c: float, half: float = 60.0) -> float:
    """The same from two numbers only: the median and the density around it, f(m) c (2m - c)."""
    m = np.median(miss)
    return float(np.mean(np.abs(miss - m) < half) / (2 * half) * c * (2 * m - c))


def arithmetic(x: pd.DataFrame, c: np.ndarray) -> dict:
    """What a fixed number for each hour saves, what the formula says, and the best that such numbers could do in hindsight."""
    miss, hour = x["miss"].to_numpy(), x["hour"].to_numpy()
    w = Weeks(x.index)
    figure = lambda a: w.figure(w.sums(np.abs(miss) - np.abs(a)), w.sums(np.abs(miss)))["MW"]  # noqa: E731
    share = np.bincount(hour, minlength=24) / len(hour)
    median = np.array([np.median(miss[hour == h]) for h in range(24)])
    left = miss - median[hour]
    rng = np.random.default_rng(0)  # the same misses with no steady error: whole weeks change their sign by chance
    by_chance = [np.sqrt(np.mean([np.median(q[hour == h]) ** 2 for h in range(24)])) for q in (left * rng.choice([-1, 1], len(w.hours))[w.week] for _ in range(200))]
    return {
        "hours": len(x), "mean error of NYISO's forecast": float(np.abs(miss).mean()),
        "saved by 24 fixed numbers": figure(miss - c[hour]), "saved by their mean alone": figure(miss - c.mean()),
        "formula": float(sum(share[h] * from_median_and_density(miss[hour == h], c[h]) for h in range(24))),
        "best 24 numbers in hindsight": figure(left), "best single number in hindsight": figure(miss - np.median(miss)),
        "steady error over spread": float(np.sqrt((median**2).mean()) / left.std()),
        "steady error, MW": float(np.sqrt((median**2).mean())), "spread, MW": float(left.std()),
        "steady error that chance alone gives, MW: mean and 95th percentile": [float(np.mean(by_chance)), float(np.quantile(by_chance, 0.95))],
    }


# --- 3. how a correction ages -----------------------------------------------------


def ageing(x: pd.DataFrame, window: int = 12, oldest: int = 24) -> dict:
    """What a correction learnt on ``window`` months saves when it is used 0 to ``oldest`` months later.

    Only months with 36 whole months before them, so that every age is judged on the same months. Of the recent years that leaves 2026."""
    g = x[x["miss"].notna()].assign(period=lambda z: z["day"].dt.to_period("M"))
    months_ = pd.period_range(g["period"].min(), g["period"].max(), freq="M")
    total, count = (g.groupby(["period", "hour"])["miss"].agg(how).unstack().reindex(months_) for how in ("sum", "size"))
    whole = count.sum(axis=1) > 500  # November 2012 and the closed years have none
    rows = []
    for period, q in g.groupby("period"):
        at, one = months_.get_loc(period), []
        for age in range(oldest + 1):
            a = at - age - window
            if a >= 0 and whole.iloc[a:a + window].all():
                c = (total.iloc[a:a + window].sum() / count.iloc[a:a + window].sum()).to_numpy()
                miss = q["miss"].to_numpy()
                one.append((period, age, saved(miss, c[q["hour"]]) * len(q), saved(miss, c.mean()) * len(q), len(q)))
        rows += one if len(one) == oldest + 1 else []
    t = pd.DataFrame(rows, columns=["period", "age", "hourly", "single", "hours"])
    group = pd.cut(t["age"], [-1, 0, 6, 12, 18, 24], labels=["0", "1 to 6", "7 to 12", "13 to 18", "19 to 24"])
    out = {}
    for era, (a, b) in ERAS.items():
        k = t["period"].between(pd.Period(a, "M"), pd.Period(b, "M"))
        s = t[k].groupby(group[k], observed=True)[["hourly", "single", "hours"]].sum()
        used = sorted(t[k]["period"].unique())
        out[era] = {"months": len(used), "first and last month": [str(used[0]), str(used[-1])], **{kind: (s[kind] / s["hours"]).to_dict() for kind in ("hourly", "single")}}
    return out


def faded(x: pd.DataFrame, half_life: float = 20.0, days: int = 85) -> pd.Series:
    """Each hour's recent misses, faded out over weeks: the first step of the stronger simple rule, as in ``load_inputs``."""
    weight = 0.5 ** (np.arange(days) / half_life)
    lags = np.column_stack([baselines.days_ago(x["miss"], k + 2).to_numpy() for k in range(days)])
    seen = np.isfinite(lags)
    known = seen @ weight
    return pd.Series(np.where(known > weight[:7].sum(), np.where(seen, lags, 0) @ weight / np.maximum(known, 1e-9), np.nan), x.index)


# --- memory of the daily miss -------------------------------------------------------


def foreseen(v: np.ndarray) -> tuple[float, float]:
    """The share of the variance of a series that the best linear rule could foresee from its whole past, one and two steps ahead.

    One step ahead it is Kolmogorov's and Szego's formula, with the mean of the log spectrum taken from the raw periodogram (Davis and
    Jones 1968: add Euler's constant). Two steps ahead adds the first coefficient of the moving average, which is the first cepstral one."""
    v, n = v - v.mean(), len(v)
    j = np.arange(1, (n - 1) // 2 + 1)
    log = np.log(np.abs(np.fft.rfft(v))[j] ** 2 / n) + np.euler_gamma
    one, first, whole = np.exp(log.mean()), (log * np.cos(2 * np.pi * j / n)).mean(), (v**2).mean()
    return float(1 - one / whole), float(1 - one * (1 + first**2) / whole)


def predictable(daily: pd.Series, order: int = 7, draws: int = 400) -> dict:
    """``foreseen`` for the daily misses around their mean. The interval is twice the scatter of the same figure on made-up series of the same length and memory."""
    s = daily.reindex(pd.date_range(daily.index.min(), daily.index.max())).interpolate(limit=3).dropna()
    v = s.to_numpy() - s.mean()
    n = len(v)
    lags = np.column_stack([v[order - k - 1:n - k - 1] for k in range(order)])
    a = np.linalg.lstsq(lags, v[order:], rcond=None)[0]
    shock = np.random.default_rng(0).normal(0, 1, (n + 200, draws))
    for t in range(order, len(shock)):
        shock[t] += a @ shock[t - order:t][::-1]
    off = 1.96 * np.std([foreseen(u) for u in shock[200:].T], axis=0)
    ends = lambda x, d: [x, float(x - d), float(x + d)]  # noqa: E731
    return {"days": n, "sd around the mean, MW": float(v.std()), **{k: ends(x, d) for k, x, d in zip(("one day ahead", "two days ahead"), foreseen(v), off)}}


def memory(daily: pd.Series) -> dict:
    s = (daily - daily.mean()).reindex(pd.date_range(daily.index.min(), daily.index.max()))
    lags = (1, 2, 3, 5, 7, 14, 28, 60, 90, 180, 365, 550, 730, 800)
    return {str(k): float((s * s.shift(k)).mean() / (s**2).mean()) for k in lags}


def from_past_misses(x: pd.DataFrame, first: str, last: str, folds: int = 8) -> dict:
    """The mean error left by a linear rule for each hour that knows some 40 past misses at 10:00. Fitted on the very days it is judged on,
    which flatters it, and with whole blocks of days left out in turn."""
    e = by_day(x)
    e = e.reindex(pd.date_range(e.index.min(), e.index.max()))
    slow = by_day(x.assign(miss=faded(x))).reindex(e.index)
    common = {f"morning {h}": e[h].shift(1) for h in range(9)} | {f"two days before {h}": e[h].shift(2) for h in range(24)}
    common |= {f"mean {k} days before": e.mean(axis=1).shift(k) for k in (3, 4, 5, 6, 7)}
    common = pd.DataFrame(common)
    days = e.index[(e.index >= first) & (e.index <= last)]
    keep = days[common.loc[days].notna().all(axis=1) & slow.loc[days].notna().all(axis=1) & e.loc[days].notna().all(axis=1)]
    block = np.arange(len(keep)) * folds // len(keep)
    out = {k: [] for k in ("as published", "fitted on the same days", "blocks left out")}
    for h in range(24):
        a = np.column_stack([np.ones(len(keep)), common.loc[keep].to_numpy(), slow.loc[keep, h]])
        y = e.loc[keep, h].to_numpy()
        fit = lambda k: np.linalg.lstsq(a[k], y[k], rcond=None)[0]  # noqa: E731
        out["as published"].append(np.abs(y).mean())
        out["fitted on the same days"].append(np.abs(y - a @ fit(np.ones(len(y), bool))).mean())
        out["blocks left out"].append(np.mean(np.concatenate([np.abs(y[block == b] - a[block == b] @ fit(block != b)) for b in range(folds)])))
    return {"days": len(keep), "past misses known": a.shape[1] - 1} | {k: float(np.mean(v)) for k, v in out.items()}


# --- 4. when it changes ----------------------------------------------------------------


def change_over_spread(e: pd.DataFrame, span: int = 60) -> tuple[pd.Series, pd.Series, int]:
    """How much the 24 mean misses change over the start of each month, less what is usual for that month: in MW, and over the spread of the misses."""
    change = {}
    for year in sorted(set(e.index.year)):
        for month in range(1, 13):
            at = pd.Timestamp(year, month, 1)
            before, after = (e[(e.index >= a) & (e.index < a + pd.Timedelta(days=span))].dropna() for a in (at - pd.Timedelta(days=span), at))
            if len(before) >= 50 and len(after) >= 50:
                change[(year, month)] = after.mean() - before.mean()
    c = pd.DataFrame(change).T
    c = c - c.groupby(level=1).transform("mean")
    size = np.sqrt((c**2).mean(axis=1)).groupby(level=1).mean()
    near = lambda m: [(m + k - 1) % 12 + 1 for k in (-2, -1, 0, 1)]  # noqa: E731
    return size, size / pd.Series({m: e[e.index.month.isin(near(m))].std().mean() for m in range(1, 13)}), len(c)


def month_starts(x: pd.DataFrame, draws: int = 40) -> dict:
    """The change at each month's start, and the same when nothing can change there: 14-day blocks swapped between years at the same time of year."""
    e, rng, none = by_day(x), np.random.default_rng(0), []
    size, share, starts = change_over_spread(e)
    year, block = e.index.year.to_numpy(), (e.index.dayofyear.to_numpy() - 1) // 14
    for _ in range(draws):
        z = e.to_numpy().copy()
        for b in range(27):
            for y, other in zip(np.unique(year), rng.permutation(np.unique(year))):
                to, by = np.flatnonzero((year == y) & (block == b)), np.flatnonzero((year == other) & (block == b))
                n = min(len(to), len(by))
                z[to[:n]] = e.to_numpy()[by[:n]]
        none.append(change_over_spread(pd.DataFrame(z, e.index, e.columns))[1])
    none = pd.DataFrame(none)
    return {"starts": starts, "change, MW": size.to_dict(), "change over spread": share.to_dict(), "change over spread, blocks swapped between years: mean": none.mean().to_dict(),
            "change over spread, blocks swapped between years: 95th percentile": none.quantile(0.95).to_dict()}


# --- 5. where it comes from ---------------------------------------------------------------


def slope(load: pd.Series) -> pd.Series:
    """How fast the load rises, in MW an hour."""
    return (load.shift(-1) - load.shift(1)) / 2


def clock(miss: pd.Series, load: pd.Series, hour: pd.Series) -> dict:
    """The 24 mean misses as a level, a shift of the clock and a share of the load: b(h) = level + minutes / 60 * slope(h) + share * load(h)."""
    t = pd.DataFrame({"miss": miss, "slope": slope(load), "load": load}).dropna().groupby(hour).mean()
    a = np.column_stack([np.ones(24), t["slope"] - t["slope"].mean(), t["load"] - t["load"].mean()])
    c = np.linalg.lstsq(a, t["miss"], rcond=None)[0]
    return {"minutes": float(60 * c[1]), "correlation with the slope": float(np.corrcoef(t["miss"], t["slope"])[0, 1]), "level, % of load": float(100 * t["miss"].mean() / t["load"].mean())}


def all_zones() -> dict:
    """Clock shift and level in every zone and year, and the day on which the shift ended."""
    h = pd.read_parquet(HOME / "history.parquet")
    drop = load_inputs.frozen(h.index) | h["local_day"].between(*older_years.SANDY)
    zones = [c.split("|")[1] for c in h if c.startswith("forecast|")]
    hour, year, out, daily = h["local_hour"], h["local_day"].dt.year, {}, []
    for zone in zones:
        load = h[f"load|{zone}"].where(~drop)
        miss = load - h[f"forecast|{zone}"]
        out[zone] = {name: clock(miss[k], load[k], hour[k]) for name, k in ({n: h["local_day"].between(a, b) for n, (a, b) in ERAS.items()} | ({str(y): year == y for y in sorted(year.unique())} if zone == CITY else {})).items()}
        whole = load.groupby(h["local_day"]).transform("mean")
        q = pd.DataFrame({"day": h["local_day"], "miss": miss / whole, "slope": slope(load) / whole}).dropna()
        q[["miss", "slope"]] -= q.groupby("day")[["miss", "slope"]].transform("mean")
        daily.append(60 * (q["miss"] * q["slope"]).groupby(q["day"]).sum() / (q["slope"] ** 2).groupby(q["day"]).sum())
    shift = pd.concat(daily, axis=1).median(axis=1)
    near = shift["2014-06-01":"2018-05-31"].to_numpy()
    cost = [np.abs(near[:i] - np.median(near[:i])).sum() + np.abs(near[i:] - np.median(near[i:])).sum() for i in range(60, len(near) - 60)]
    at = 60 + int(np.argmin(cost))
    monthly = shift.groupby(shift.index.to_period("M")).median()
    return {"zones": out, "step": {"day": str(shift["2014-06-01":].index[at].date()), "minutes before": float(np.median(near[:at])), "minutes after": float(np.median(near[at:]))},
            "late again, 10 October 2018 to April 2019, minutes": float(shift["2018-10-10":"2019-04-30"].median()), "2023 to November 2026, minutes": float(shift["2023-01-01":].median()),
            "median zone by month, minutes": {str(k): float(v) for k, v in monthly.items()}}


def own_clock() -> dict:
    """Which 60 minutes of the five-minute loads each hourly load and each hourly forecast describes: minutes from the start of its hour, by the day's shape."""
    h, out = pd.read_parquet(HOME / "history.parquet", columns=[f"load|{CITY}", f"forecast|{CITY}"]), {}
    with old.apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    for m in CLOCK_MONTHS:
        f = nyiso.parse_month("load_5min", rows[f"load_5min/{m}"])
        fine = f[f["zone"] == CITY].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index().resample("1min").mean().interpolate(limit=10)
        hours = pd.date_range(fine.index.min().ceil("h") + pd.Timedelta(hours=2), fine.index.max().floor("h") - pd.Timedelta(hours=3), freq="h")
        day, best = hours.tz_convert(EASTERN).date, {}
        shape = lambda v: v - v.groupby(day).transform("mean")  # noqa: E731
        means = fine.rolling(60).mean()
        for kind in ("load", "forecast"):
            y = shape(h[f"{kind}|{CITY}"].reindex(hours))
            off = {k: float(((y - shape(means.shift(-59 - k).reindex(hours))) ** 2).mean()) for k in range(-60, 61)}
            best[kind] = min(off, key=off.get)
        out[f"{m[:4]}-{m[4:]}"] = best
    return out


def by_temperature(x: pd.DataFrame) -> dict:
    """Mean miss by the day's measured mean temperature, outside June to August."""
    e, t = by_day(x).dropna().mean(axis=1), temperatures()["mean"]
    e = e[~e.index.month.isin(SUMMER)]
    warmth = pd.cut(t.reindex(e.index), [-30, 0, 5, 10, 15, 20, 40], labels=["below 0", "0 to 5", "5 to 10", "10 to 15", "15 to 20", "above 20"])
    return {era: {str(k): [int(len(g)), float(g.mean())] for k, g in e[a:b].groupby(warmth[a:b], observed=True)} for era, (a, b) in ERAS.items()}


def temperatures() -> pd.DataFrame:
    """Daily mean temperature and dew point (deg C), the middle of the three stations."""
    with old.apart():
        rows = [r for r in bronze.read_manifest("iem") if r["key"].startswith("daily/")]
    f = pd.concat([pd.read_csv(bronze.ROOT / r["path"], parse_dates=["day"]) for r in rows]).drop_duplicates(["station", "day"])
    c = lambda a, b: ((pd.to_numeric(f[a], errors="coerce") + pd.to_numeric(f[b], errors="coerce")) / 2 - 32) * 5 / 9  # noqa: E731
    t = pd.DataFrame({"day": f["day"], "mean": c("max_temp_f", "min_temp_f"), "dew": c("max_dewpoint_f", "min_dewpoint_f")}).groupby("day").median()
    return t.reindex(pd.date_range(t.index.min(), t.index.max())).interpolate(limit=2)


def stand_in(x: pd.DataFrame, t: pd.DataFrame, years: int = 4) -> pd.DataFrame:
    """Misses of a model built as NYISO describes its own: learnt from up to four years, fitted once a year on 1 June and then left alone.

    For each clock hour a least-squares fit of the load on weekday, holidays, season and measured temperature. It knows no recent load."""
    load = by_day(x[x["miss"].notna()], "load").dropna()
    days = load.index
    now, before, two = (t["mean"].shift(k).reindex(days).to_numpy() for k in (0, 1, 2))
    up = lambda v, k: np.maximum(v - k, 0)  # noqa: E731
    free = USFederalHolidayCalendar().holidays(days.min() - 3 * DAY, days.max() + 3 * DAY)
    angle = 2 * np.pi * days.dayofyear.to_numpy() / 365.25
    a = np.column_stack([
        *((days.dayofweek == k).astype(float) for k in range(7)), days.isin(free), (days - DAY).isin(free), ((days.month == 12) & (days.day >= 24)) | ((days.month == 1) & (days.day <= 2)),
        *(up(-now, -k) for k in (0, 8, 14)), *(up(now, k) for k in (14, 18, 22, 26)), up(-before, -12), up(before, 18), up(two, 18), up(now, 18) * up(t["dew"].reindex(days).to_numpy(), 14) / 5,
        np.sin(angle), np.cos(angle), np.sin(2 * angle), np.cos(2 * angle)]).astype(float)
    good, y, out = np.isfinite(a).all(axis=1), load.to_numpy(), np.full(load.shape, np.nan)
    for year in range(days.year.min(), days.year.max() + 1):  # also 1 June 2022, whose model serves January to May 2023
        at = pd.Timestamp(year, 6, 1)
        learn = good & (days < at) & (days >= at - pd.DateOffset(years=years))
        use = good & (days >= at) & (days < at + pd.DateOffset(years=1))
        if learn.sum() > 365 and use.any():
            out[use] = y[use] - a[use] @ np.linalg.lstsq(a[learn], y[learn], rcond=None)[0]
    return pd.DataFrame(out, days, load.columns).dropna()


def together(a: np.ndarray, b: np.ndarray) -> list[float]:
    """Correlation with its 95% interval by Fisher's transform."""
    c = float(np.corrcoef(a, b)[0, 1])
    return [c, *(float(np.tanh(np.arctanh(c) + k * 1.96 / np.sqrt(len(a) - 3))) for k in (-1, 1))]


def age(x: pd.DataFrame) -> dict:
    """The mean miss of the stand-in and of NYISO's forecast, by year from June to May and by hour."""
    theirs, ours = by_day(x).dropna(), stand_in(x, temperatures())
    days = theirs.index.intersection(ours.index)
    t = pd.DataFrame({"NYISO": theirs.loc[days].mean(axis=1), "stand-in": ours.loc[days].mean(axis=1)})
    t["year"], t["summer"] = np.where(days.month >= 6, days.year, days.year - 1), days.month.isin(SUMMER)
    out = {}
    for name, k in (("other months", ~t["summer"]), ("June to August", t["summer"])):
        m = t[k].groupby("year")[["NYISO", "stand-in"]].mean()
        calm = m[~m.index.isin([2019, 2020])]  # June 2019 to May 2021: the pandemic
        out[name] = {"by year from June": {str(y): r.to_dict() for y, r in m.iterrows()}, "correlation without the pandemic": together(calm["NYISO"], calm["stand-in"]), "years": len(calm),
                     "years with opposite signs": [int(y) for y in calm.index[np.sign(calm["NYISO"]) != np.sign(calm["stand-in"])]]}
    out["correlation of the 24 mean misses"] = {era: float(np.corrcoef(*(z.loc[days[(days >= a) & (days <= b)]].mean() for z in (theirs, ours)))[0, 1]) for era, (a, b) in ERAS.items()}
    return out


def moving(x: pd.DataFrame) -> dict:
    """How much the yearly mean miss moves, and how much it would if days only hung together from one to the next."""
    d = by_day(x).dropna().mean(axis=1)
    year = d.groupby(d.index.year)
    mean, rho, sd = year.mean().drop(2020), float(d.reindex(pd.date_range(d.index.min(), d.index.max())).autocorr(1)), float(year.std().mean())
    return {"years": len(mean), "sd of the yearly means without 2020, MW": float(mean.std()), "expected if the steady error stood still, MW": sd * float(np.sqrt((1 + rho) / (1 - rho) / 365)), "correlation from day to day": rho, "sd of the days, MW": sd}


def other_explanations(x: pd.DataFrame) -> dict:
    """Weather forecasts, rooftop solar and caution, on the recent years."""
    h = pd.read_parquet(HOME / "history.parquet", columns=[f"lead|{k}" for k in LEADS])
    out = {"mean miss of forecasts made one to six days ahead": {}}
    for name, (a, b) in {"2025 to November 2026": ("2025-01-01", "2026-11-30"), "2015 to 2019": ("2015-01-01", "2019-12-31")}.items():
        z = between(x, a, b)
        for case, k in (("other months", ~z["summer"]), ("June to August", z["summer"])):
            miss = h.loc[z.index[k]].rsub(z.loc[k, "load"], axis=0)
            shape = miss.groupby(z.loc[k, "hour"]).mean()
            out["mean miss of forecasts made one to six days ahead"][f"{name}, {case}"] = {"mean miss": miss.mean().tolist(), "correlation of the 24 numbers with the first": shape.corr().iloc[0].tolist()}
    r = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    r = r[(r["local_day"] >= "2023-02-01") & r["load"].notna() & ~load_inputs.frozen(r.index)]
    r = r.assign(miss=r["load"] - r["iso"])
    d = r.groupby("local_day").agg(miss=("miss", "mean"), high=("nyiso_tmax", "first"), low=("nyiso_tmin", "first"), sun=("solar", "mean"))
    measured = r.groupby("local_day")[["actual2_tmax", "actual2_tmin"]].first().mean(axis=1)
    d["off"] = measured.set_axis(measured.index - 2 * DAY).reindex(d.index) - (d["high"] + d["low"]) / 2  # measured less forecast temperature
    d["warmth"] = pd.cut((d["high"] + d["low"]) / 2, [-30, 0, 5, 10, 15, 20, 25, 40], labels=["below 0", "0 to 5", "5 to 10", "10 to 15", "15 to 20", "20 to 25", "above 25"])
    mild, right = ~d.index.month.isin(SUMMER), d["off"].abs() < 0.7
    known = d["off"].notna() & mild
    line = np.polyfit(d.loc[known, "off"], d.loc[known, "miss"], 1)
    out["temperature forecast right, other months"] = {"days": int((right & known).sum()), "mean miss": float(d.loc[right & known, "miss"].mean()), "mean miss, all days": float(d.loc[known, "miss"].mean()), "mean error of the temperature forecast, deg C": float(d.loc[known, "off"].mean()), "mean miss at no temperature error": float(line[1])}
    out["mean miss by forecast temperature, deg C"] = {str(k): [int(len(g)), float(g["miss"].mean())] for k, g in d.groupby("warmth", observed=True)}
    part = np.select([r["local_hour"].between(10, 15), r["local_hour"].isin([6, 7, 8, 18, 19, 20])], ["midday", "edge"], "")
    noon = r.pivot_table(index="local_day", columns=part, values="miss")
    noon = noon["midday"] - noon["edge"]
    usual = d["sun"] / d["sun"].groupby([d.index.year, d.index.month]).transform("mean")
    out["midday miss less that of morning and evening"] = {"sunniest third of days": float(noon[usual > usual.quantile(2 / 3)].mean()), "dullest third": float(noon[usual < usual.quantile(1 / 3)].mean()),
                                                            **{str(y): float(g.mean()) for y, g in noon[mild].groupby(noon[mild].index.year)}}
    top = r["iso"] >= r["iso"].quantile(0.95)
    w = Weeks(r.index[top])
    out["5% of hours forecast highest"] = {"mean miss": w.figure(w.sums(r.loc[top, "miss"].to_numpy()), w.hours)["MW"], "by year": r.loc[top].groupby(r.loc[top, "local_day"].dt.year)["miss"].mean().to_dict()}
    return out


# --- 6. how much is there to gain --------------------------------------------------------------


def hindsight(x: pd.DataFrame) -> dict:
    """What 24 numbers and finer sets could save.

    In hindsight they also fit the luck of n days, which adds k / n to what the true numbers V would save. Learnt from every other week they
    are off by the luck of n / 2 days, which takes 2 k / n away. So V is (2 * hindsight + other weeks) / 3."""
    odd = ((x["day"] - pd.Timestamp("2020-01-06")).dt.days // 7) % 2
    cells = {"24 numbers": ["hour"], "24 for each season": ["hour", "season"], "24 for each season and year": ["hour", "season", "year"], "24 for each month and year": ["hour", "month", "year"]}
    z, out = x.assign(season=x["month"] % 12 // 3), {}
    for name, keys in cells.items():
        best = z.groupby(keys)["miss"].transform("median")
        halves = [z[odd == 1 - k].groupby(keys)["miss"].median().rename("c") for k in (0, 1)]
        other = pd.concat([z[odd == k].join(halves[k], on=keys)["c"].fillna(0) for k in (0, 1)]).reindex(z.index)
        known, half = (saved(z["miss"].to_numpy(), c.to_numpy()) for c in (best, other))
        out[name] = {"in hindsight": known, "learnt from the other weeks": half, "if known beforehand": (2 * known + half) / 3}
    whole_day = z.groupby("day")["miss"].transform("median")
    out["the day's own shift, one number a day"] = {"in hindsight": saved(z["miss"].to_numpy(), whole_day.to_numpy())}
    return out


def score() -> dict:
    x = city()
    recent, before = between(x, "2025-01-01", "2026-11-30"), between(x, "2015-01-01", "2019-12-31")
    # learnt before the first day and never again, from the days that scripts/what_each_part_adds.py used
    fixed = {"2025 to November 2026": by_hour(between(x, "2023-02-01", "2024-12-29")), "2015 to 2019": by_hour(between(x, "2012-01-01", "2014-12-29"))}
    out = {"arithmetic": {}, "by year": {}, "adaptive": {}}
    for name, z in (("2025 to November 2026", recent), ("2015 to 2019", before)):
        cases = {"all hours": z, "June to August": z[z["summer"]], "other months": z[~z["summer"]]} | ({str(y): z[z["year"] == y] for y in (2025, 2026)} if z is recent else {})
        cases |= {"until May 2016": z[z["day"] < "2016-06-01"], "from June 2016": z[z["day"] >= "2016-06-01"]} if z is before else {}
        out["arithmetic"][name] = {"mean of the 24 fixed numbers, MW": float(fixed[name].mean())} | {case: arithmetic(q, fixed[name]) for case, q in cases.items()}
    z = x[x["miss"].notna()]
    for year, q in z.groupby("year"):
        a = arithmetic(q, np.zeros(24))
        out["by year"][str(year)] = {k: a[k] for k in ("mean error of NYISO's forecast", "steady error, MW", "spread, MW", "steady error over spread", "best 24 numbers in hindsight", "best single number in hindsight")} | {"mean miss": float(q["miss"].mean())}
    slow = faded(x)
    for name, (a, b) in (ERAS | {"2025 to November 2026": ("2025-01-01", "2026-11-30"), "2015 to 2019": ("2015-01-01", "2019-12-31")}).items():
        q = between(x, a, b)
        q = q[slow.loc[q.index].notna()]
        out["adaptive"][name] = {"hours": len(q), "mean error of NYISO's forecast": float(q["miss"].abs().mean()), "saved by misses faded over 20 days": saved(q["miss"].to_numpy(), slow.loc[q.index].to_numpy())}
    out["ageing"] = ageing(x)
    daily = by_day(x).dropna().mean(axis=1)
    spans = {"2005 to October 2012": ("2005-02-01", "2012-10-27"), "2013 to 2019": ("2013-01-01", "2019-12-31"), "2015 to 2019": ("2015-01-01", "2019-12-31"), "2023 to November 2026": ("2023-01-01", "2026-11-30")}
    out["memory of the daily miss"] = {k: memory(daily[a:b]) for k, (a, b) in spans.items()}
    out["what a linear rule could foresee"] = {k: predictable(daily[a:b]) for k, (a, b) in spans.items()}
    out["forty past misses"] = {"2025 to November 2026": from_past_misses(x, "2025-01-01", "2026-11-30"), "2015 to 2019": from_past_misses(x, "2015-01-01", "2019-12-31")}
    out["month starts"] = month_starts(x)
    out["clock and level"] = all_zones()
    out["age of the model"] = age(x)
    out["how the steady error moves"] = moving(x)
    out["which hour the figures describe, minutes"] = own_clock()
    out["mean miss by measured temperature, other months"] = by_temperature(x)
    out["mean miss from June to August"] = {str(y): float(g.mean()) for y, g in x[x["summer"]].groupby("year")["miss"]}
    out["other explanations"] = other_explanations(x)
    out["hindsight"] = {"2025 to November 2026": hindsight(recent), "2015 to 2019": hindsight(before)}
    out["mean miss of each hour"] = {name: by_hour(q).tolist() for name, q in {
        "2006 to 2015": between(x, "2006-01-01", "2015-12-31"), "2025 to November 2026, June to August": recent[recent["summer"]], "2025 to November 2026, other months": recent[~recent["summer"]],
        "2025 to November 2026": recent, "2015 to 2019": before}.items()}
    z = between(x, "2006-01-01", "2015-12-31")
    rise = slope(x["load"]).loc[z.index].groupby(z["hour"]).mean().to_numpy()
    b = by_hour(z)
    minutes, level = np.polyfit(rise / 60, b, 1)
    out["a late clock, 2006 to 2015"] = {"minutes": float(minutes), "what it would leave in each hour, MW": (level + minutes / 60 * rise).tolist(), "correlation": float(np.corrcoef(rise, b)[0, 1])}
    return out


def chart():
    """The steady error of each hour in both times, and the clock shift month by month."""
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    d = json.loads(AUDIT.read_text(encoding="utf-8"))
    blue, orange, grey = "#1f5fa8", "#c2571a", "#6b6b6b"
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left"})
    fig = plt.figure(figsize=(7.2, 5.6), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=(1.15, 1))
    old_, new, months_ = fig.add_subplot(grid[0, 0]), fig.add_subplot(grid[0, 1]), fig.add_subplot(grid[1, :])
    hours, mean, late = range(24), d["mean miss of each hour"], d["a late clock, 2006 to 2015"]
    old_.plot(hours, late["what it would leave in each hour, MW"], color=grey, lw=5, alpha=0.35, solid_capstyle="round")
    old_.plot(hours, mean["2006 to 2015"], "o-", color=blue, lw=1.2, ms=3.5)
    old_.text(6.5, 128, "measured", color=blue)
    old_.text(23, 92, f"what a curve {late['minutes']:.0f} minutes\nlate would leave", color=grey, ha="right", va="top")
    old_.set_title("2006 to 2015: too low while load rises,\ntoo high while it falls")
    old_.set_ylabel("Mean of load less NYISO's forecast, MW")
    new.plot(hours, mean["2025 to November 2026, other months"], "o-", color=blue, lw=1.2, ms=3.5)
    new.plot(hours, mean["2025 to November 2026, June to August"], "s--", color=orange, lw=1.2, ms=3.5)
    new.text(23, 91, "September to May", color=blue, ha="right")
    new.text(23, -72, "June to August", color=orange, ha="right")
    new.set_title("2025 to November 2026: too low at every hour,\nbut not in summer")
    for ax in (old_, new):
        ax.axhline(0, color="black", lw=0.8, zorder=0)
        ax.set(xlim=(-0.8, 23.8), ylim=(-90, 145), xticks=range(0, 24, 4), xlabel="Hour of the day")
    m = pd.Series(d["clock and level"]["median zone by month, minutes"])
    m.index = pd.PeriodIndex(m.index, freq="M").to_timestamp()
    for part in (m[:"2020"], m["2023":]):
        months_.plot(part.index, part, "o", color=blue, ms=2.6)
    months_.axhline(0, color="black", lw=0.8, zorder=0)
    months_.axvline(pd.Timestamp("2016-06-01"), color=orange, lw=1.2, ls="--")
    months_.text(pd.Timestamp("2016-08-01"), 21, "1 June 2016", color=orange, va="center")
    months_.axvspan(pd.Timestamp("2021-01-01"), pd.Timestamp("2023-01-01"), color="#e9e9e9", lw=0)
    months_.text(pd.Timestamp("2022-01-01"), 18, "not\nlooked\nat", color=grey, ha="center", va="center")
    months_.set_title("How far the forecast's daily curve ran behind the load, middle one of the state's eleven zones, each month")
    months_.set(ylabel="Minutes late", ylim=(-12, 25))
    return fig


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download()
    elif sys.argv[1:] == ["build"]:
        HOME.mkdir(parents=True, exist_ok=True)
        build().to_parquet(HOME / "history.parquet")
    elif sys.argv[1:] == ["score"]:
        AUDIT.write_text(json.dumps(score(), indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    elif sys.argv[1:] == ["chart"]:
        chart().savefig(CHART, dpi=200)
    else:
        sys.exit(__doc__)
