"""Do holidays on a weekend need a mark of their own in the load model, and how strong?

    python scripts/holiday_check.py download    load, load forecasts and temperatures of February 2005 to 2019, into data/research
    python scripts/holiday_check.py strength    how much of a weekday holiday a weekend holiday is worth, on those years
    python scripts/holiday_check.py compare     the load model with and without the mark, November 2023 and January 2024 to November 2026

``compare`` needs build_load_inputs.py. Results go to data/audit/weekend_holidays.json: shares and errors, none of
NYISO's values. The background is in docs/next_load_model.md.

Rules fixed before anything here was computed:

- One number, the *strength*, is taken from February 2005 to 2019 only: the fall in load on a weekend holiday (own date, on top of
  the usual Saturday or Sunday) divided by the fall on a day the frozen calendar marks. Held within 0 and 1 and rounded to
  one decimal.
- If the 95% interval of the fall on weekend holidays is not wholly above zero, the strength is 0: no fix.
- The fix is rejected if it raises the range loss of ordinary days by more than 0.2%.
- The weekend holidays since 2023 are two. They are shown and decide nothing.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from contextlib import contextmanager  # noqa: E402
from functools import lru_cache, partial  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import load_inputs, load_models, load_next  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402
from gridcast.load_models import trees  # noqa: E402

DAY = pd.Timedelta(days=1)
# NYISO reports the city apart from Long Island since 31 January 2005. The end is before the pandemic and clear of the sealed 2021 and 2022
START, END = "2005-02-01", "2019-12-31"
HOME = bronze.ROOT / "data" / "research"
OUT = bronze.ROOT / "data" / "audit" / "weekend_holidays.json"
STATIONS = ("NYC", "LGA", "JFK")
WEATHER = "https://mesonet.agron.iastate.edu/cgi-bin/request/daily.py"
CORES = 4


def record(name: str, result: dict) -> None:
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    OUT.write_text(json.dumps(old | {name: result}, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


# --- 2005 to 2019 -------------------------------------------------------------


@contextmanager
def apart():
    """Keep these files away from the ones the daily forecast reads."""
    before, bronze.BRONZE = bronze.BRONZE, HOME / "bronze"
    try:
        yield
    finally:
        bronze.BRONZE = before


def download() -> None:
    with apart():
        nyiso.fetch(["load", "load_forecast"], START[:7], END[:7])
        for year in range(int(START[:4]), int(END[:4]) + 1):
            key = f"daily/{year}"
            if not bronze.latest("iem", key):
                query = {"network": "NY_ASOS", "stations": STATIONS, "year1": year, "month1": 1, "day1": 1, "year2": year, "month2": 12, "day2": 31,
                         "var": ["max_temp_f", "min_temp_f", "max_dewpoint_f", "min_dewpoint_f"], "format": "csv", "na": "blank"}
                bronze.store("iem", key, ".csv", bronze.get(WEATHER, query))


def _month(job) -> pd.DataFrame:
    report, row = job
    f = nyiso.parse_month(report, row)
    return f.loc[f["zone"] == "N.Y.C.", ["file_date", "file_mtime", "local_time", "valid_time", "value"]]


def old_days() -> pd.DataFrame:
    """One row per day: mean load, mean of the forecast NYISO had out by 10:00 the day before, and the day's weather."""
    path = HOME / "days_2005_2019.parquet"
    if path.exists():
        return pd.read_parquet(path)
    months = [p.strftime("%Y%m") for p in pd.period_range(START, END, freq="M")]
    with apart():
        rows = {(r["key"]): r for r in bronze.read_manifest(nyiso.SOURCE)}
        weather = pd.concat([pd.read_csv(bronze.ROOT / r["path"]) for r in bronze.read_manifest("iem")])
    with ProcessPoolExecutor(CORES) as pool:
        load, ahead = (pd.concat(pool.map(_month, [(r, rows[f"{r}/{m}"]) for m in months])) for r in ("load", "load_forecast"))

    load = load.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    same = load.groupby((load != load.shift()).cumsum()).transform("size")  # three or more equal values: a stuck meter
    load = load.where((same < 3) & (load > 0))
    day = lambda index: pd.to_datetime(index.tz_convert(load_inputs.EASTERN).strftime("%Y-%m-%d"))  # noqa: E731
    ahead = ahead[ahead["file_mtime"] <= ahead["local_time"].dt.normalize() - DAY + pd.Timedelta(hours=10)]
    ahead = ahead.sort_values("file_date").drop_duplicates("valid_time", keep="last").set_index("valid_time")["value"]
    both = pd.DataFrame({"load": load, "iso": ahead.reindex(load.index)})
    both = both.groupby(day(both.index)).agg(load=("load", "mean"), hours=("load", "count"), iso=("iso", "mean"), iso_hours=("iso", "count"))

    weather["day"] = pd.to_datetime(weather["day"])
    w = weather.groupby("day")[["max_temp_f", "min_temp_f", "max_dewpoint_f", "min_dewpoint_f"]].mean()
    w = (w - 32) * 5 / 9
    both["temp"], both["dew"] = (w["max_temp_f"] + w["min_temp_f"]) / 2, (w["max_dewpoint_f"] + w["min_dewpoint_f"]) / 2
    both = both.reindex(pd.date_range(START, END))
    both.to_parquet(path)
    return both


def old_design(d: pd.DataFrame) -> pd.DataFrame:
    """Calendar marks as the frozen model has them, a term for weekend holidays, weather of the day and the day before, month by month levels."""
    relu, z = lambda v: np.maximum(v, 0.0), {}  # noqa: E731
    c = load_inputs._calendar(d.index)
    weekend = load_next.weekend_holiday(d.index)
    z["weekend holiday"], z["marked holiday"] = weekend.astype(float), c["holiday"]
    z["after"], z["bridge"] = c["after_holiday"].where(~weekend, 0.0), c["bridge"]
    for k in (0, 1, 3, 4, 5, 6):
        z[f"weekday {k}"] = (c["weekday"] == k).astype(float)
    t, before, dew = d["temp"], d["temp"].shift(1), d["dew"]
    z["t"] = t
    for k in (4, 8, 12, 16, 20, 24):
        z[f"t>{k}"] = relu(t - k)
    for k in (18, 23):
        z[f"before>{k}"] = relu(before - k)
    z["before<10"], z["dew>13"], z["dew>18"] = relu(10 - before), relu(dew - 13), relu(dew - 18)
    off = np.maximum(c["weekday"] >= 5, c["holiday"])
    z["off*heat"], z["off*cold"] = off * relu(t - 18), off * relu(10 - t)
    for k in (1, 2, 3):
        angle = 2 * np.pi * k * d.index.dayofyear / 365.25
        z[f"sin{k}"], z[f"cos{k}"] = np.sin(angle), np.cos(angle)
    z = pd.DataFrame(z, index=d.index)
    return z.join(pd.get_dummies(d.index.strftime("%Y-%m").to_series(index=d.index), dtype=float))


def resampled(z: pd.DataFrame, y: pd.Series, draws: int = 4000) -> tuple[np.ndarray, np.ndarray]:
    """Least squares, and the same on whole weeks (Monday to Sunday) drawn with replacement. First two coefficients."""
    a, b = z.to_numpy(), y.to_numpy()
    scale = np.sqrt((a**2).mean(0))
    a = a / scale
    week = np.unique((z.index - pd.Timestamp("2004-12-27")).days // 7, return_inverse=True)[1]
    n, p = week.max() + 1, a.shape[1]
    g, r = np.zeros((n, p * p), dtype=np.float32), np.zeros((n, p))
    for k in range(n):
        s = week == k
        g[k], r[k] = (a[s].T @ a[s]).ravel(), a[s].T @ b[s]
    rng = np.random.default_rng(0)
    w = np.array([np.ones(n)] + [np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(draws)], dtype=np.float32)
    out = []
    for some in np.array_split(w, len(w) // 100 + 1):  # many draws at once: one large matrix product is much faster
        left, right = (some @ g).reshape(-1, p, p).astype(float) + 1e-6 * np.eye(p), some @ r
        out += [np.linalg.solve(m, v)[:2] / scale[:2] for m, v in zip(left, right)]
    return out[0], np.array(out[1:])


def fall(d: pd.DataFrame, y: pd.Series, draws: int = 4000) -> dict:
    """Fall of ``y`` (a share) on weekend holidays and on marked days, in percent, and the ratio of the two."""
    z = old_design(d)
    ok = y.notna() & z.notna().all(axis=1)
    z = z.loc[ok, z[ok].any()]
    one, many = resampled(z, y[ok], draws)
    show = lambda v, w: [float(v), *np.quantile(w, [0.025, 0.975]).astype(float)]  # noqa: E731
    return {"days": int(ok.sum()), "weekend holidays": int(z["weekend holiday"].sum()), "marked days": int(z["marked holiday"].sum()),
            "fall on weekend holidays, %": show(-100 * one[0], -100 * many[:, 0]), "fall on marked days, %": show(-100 * one[1], -100 * many[:, 1]),
            "ratio": show(one[0] / one[1], many[:, 0] / many[:, 1])}


def one_by_one(d: pd.DataFrame, y: pd.Series) -> dict:
    """The fall on each weekend holiday by itself, in percent, from a fit that left all of them out."""
    z = old_design(d)
    ok = y.notna() & z.notna().all(axis=1)
    own = z["weekend holiday"] > 0
    a = z.drop(columns="weekend holiday")
    fit = np.linalg.lstsq(a[ok & ~own].to_numpy(), y[ok & ~own].to_numpy(), rcond=None)[0]
    left = y[ok & own] - a[ok & own].to_numpy() @ fit
    return {f"{i:%a %d %b %Y}": round(-100 * v, 1) for i, v in left.items()}


def choose(main: dict) -> float:
    """The rule at the top of this file."""
    if main["fall on weekend holidays, %"][1] <= 0:
        return 0.0
    return round(min(max(main["ratio"][0], 0.0), 1.0), 1)


def strength() -> None:
    d = old_days()
    load = np.log(d["load"].where(d["hours"] >= 23))
    miss = np.log(d["load"] / d["iso"]).where((d["hours"] >= 23) & (d["iso_hours"] == d["hours"]))
    own, month = load_next.weekend_holiday(d.index), d.index.month
    storm = (d.index >= "2012-10-28") & (d.index <= "2012-11-15")
    jobs = {
        "load": (d, load),
        "load against NYISO's forecast": (d, miss),
        "without the weeks of Hurricane Sandy": (d, load.mask(storm)),
        "2005 to 2012": (d[:"2012"], load[:"2012"]),
        "2013 to 2019": (d["2013":], load["2013":]),
        "without Christmas and New Year": (d, load.mask(own & month.isin([1, 12]))),
    }
    with ProcessPoolExecutor(CORES) as pool:
        out = dict(zip(jobs, pool.map(fall, *zip(*jobs.values()))))
    out = {"first day": START, "last day": END, "strength": choose(out["load"])} | out
    del out["load against NYISO's forecast"]["ratio"]  # marked days do not differ there, so a share of them means nothing
    out["each weekend holiday, fall in %"] = one_by_one(d, load)
    out["each weekend holiday, load below NYISO's forecast in %"] = one_by_one(d, miss)
    record("strength", out)
    print(json.dumps(out, indent=1))


# --- November 2023, and January 2024 to November 2026 -------------------------

MONTHS = [pd.Period("2023-11", "M"), *pd.period_range("2024-01", "2026-11", freq="M")]
FULL = 1.0  # the same mark as on the weekday observed
# four fits run at once, so each gets one thread: the forecasts are the same, and four times four threads block each other
PARTS = load_models.PARTS | {"boosted trees": partial(trees.fit_predict, cfg={"threads": 1})}
KINDS = ["weekend holiday", "holiday as observed", "day after", "24 December to 2 January", "ordinary weekend", "ordinary weekday"]


@lru_cache
def inputs() -> pd.DataFrame:
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    return x[x["local_day"] >= "2023-02-01"]  # the first month has no 28-day history


def kinds(x: pd.DataFrame) -> pd.Series:
    """Each hour's kind of day, by the first name in ``KINDS`` that fits."""
    own = x["local_day"].isin([d for d in x["local_day"].unique() if load_next.weekend_holiday(pd.DatetimeIndex([d]))[0]])
    tests = [own, x["holiday"] > 0, x["after_holiday"] > 0, x["bridge"] > 0, x["weekday"] >= 5]
    return pd.Series(np.select(tests, KINDS[:-1], KINDS[-1]), index=x.index)


def one_month(job) -> pd.DataFrame:
    """A month's forecast by one part of the model, fitted as in ``load_score.rolling_forecast``."""
    part, strength, month = job
    x = inputs()
    day, z = x["local_day"], x.drop(columns="load")
    train, now = ls.usable(x) & (day < month.start_time - 2 * DAY), (day >= month.start_time) & (day <= month.end_time)
    q = load_next.with_marks(PARTS[part], strength)(z[train].copy(), x.loc[train, "load"].copy(), z[now].copy())
    return pd.DataFrame(q, index=x.index[now], columns=ls.LEVELS)


def errors(f: pd.DataFrame, base: pd.DataFrame, rows: pd.DatetimeIndex) -> dict:
    """Mean error and range loss with (``f``) and without (``base``) the mark, and the cut in each. The interval needs ten weeks or more."""
    y, a, b = inputs().loc[rows, "load"].to_numpy(), f.loc[rows].to_numpy(), base.loc[rows].to_numpy()
    days = pd.DatetimeIndex(inputs().loc[rows, "local_day"].unique())
    out, enough = {"days": len(days)}, days.to_period("W").nunique() >= 10
    for name, loss in (("mean error, MW", lambda q: np.abs(q[:, ls.MIDDLE] - y)), ("range loss, MW", lambda q: ls.pinball(y, q))):
        new, old = loss(a), loss(b)
        out[name] = {"without": float(old.mean()), "with": float(new.mean()), "cut by the mark": ls.gain(new, old, rows)[: 3 if enough else 1]}
    out["largest change of the middle, MW"] = float(np.abs(a[:, ls.MIDDLE] - b[:, ls.MIDDLE]).max())
    return out


def compare() -> None:
    """Without the mark, the average is the frozen model's own saved forecast. One month is made again to check that it is the same."""
    saved = pd.concat([pd.read_parquet(bronze.SILVER / f"load_model_{y}.parquet") for y in (2024, 2025, 2026)]).set_axis(ls.LEVELS, axis=1)
    again = [MONTHS[0], pd.Period("2026-07", "M")]  # the first is not among the saved ones
    parts = list(PARTS)
    jobs = [(p, s, m) for m in MONTHS for p in parts for s in (0.0, FULL) if s or p == "weather-driven" or m in again]
    jobs.sort(key=lambda j: (j[0] != "boosted trees", -j[2].ordinal))  # the slowest first
    with ProcessPoolExecutor(CORES) as pool:
        made = dict(zip(jobs, pool.map(one_month, jobs)))
    average = lambda s, m: sum(made[p, s, m] for p in parts) / len(parts)  # noqa: E731
    first, check = (average(0.0, m) for m in again)
    models = {
        "average of three": (pd.concat([first, saved]), pd.concat([average(FULL, m) for m in MONTHS])),
        "weather-driven part": tuple(pd.concat([made["weather-driven", s, m] for m in MONTHS]) for s in (0.0, FULL)),
    }

    x, out = inputs(), {"strength": FULL, "July 2026 made again, largest difference from the saved forecast, MW": float(np.abs(check.to_numpy() - saved.loc[check.index].to_numpy()).max())}
    for name, (base, f) in models.items():
        z = x.loc[base.index]
        z = z[ls.usable(z)]
        kind = kinds(z)
        table = {"all days": z.index, "ordinary days": z.index[kind.str.startswith("ordinary")]} | {k: z.index[kind == k] for k in KINDS}
        out[name] = {k: errors(f, base, rows) for k, rows in table.items()}
        out[name]["each weekend holiday"] = {f"{d:%a %d %b %Y}": {
            label: {"forecast above load, MW": float((q.loc[r.index, 0.5] - r["load"]).mean()), "mean error, MW": float((q.loc[r.index, 0.5] - r["load"]).abs().mean()),
                    "range loss, MW": float(ls.pinball(r["load"].to_numpy(), q.loc[r.index].to_numpy()).mean())}
            for label, q in (("without", base), ("with", f))} for d, r in z[kind == "weekend holiday"].groupby("local_day")}
    record("compare", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"download": download, "strength": strength, "compare": compare}[sys.argv[1]]()
