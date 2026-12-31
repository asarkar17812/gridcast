"""Do the findings that passed hold when they are put together? The plan and the results are in docs/together.md. Nothing here runs live.

    python scripts/together.py make recent    in the mix's own environment: its network and pretrained model on 2024 to November 2026, month by month
    python scripts/together.py make earlier   the same on 2011 to 2019. Only what follows the forecast of 10:00 learns from these years
    python scripts/together.py make tables    joins those months into the two tables that the studies read
    python scripts/together.py make blind     in the mix's own environment: every part on 119 days as if the weather bulletin had been missing
    python scripts/together.py make old       in Gridcast's environment: its three parts on 2011 to 2019, month by month
    python scripts/together.py                the test, by the rule on the page
    python scripts/together.py fit            the fixed numbers of the new forecasts, written to src/gridcast/combined.json
    python scripts/together.py rules          the new forecasts against the simple rules of the same hours, and how likely 2027 is to show it
    python scripts/together.py keep FOLDER    the new forecasts of January 2025 to November 2026 as tables, for studies that build on them
    python scripts/together.py ten FOLDER     the one of 10:00 alone, which scripts/combined_past.py reads. It needs no year before 2023

``ten`` needs what scripts/evening_fit.py needs, ``make recent`` and ``make tables``. The rest also needs what scripts/evening_hourly.py
needs, ``make old``, ``make earlier`` (after scripts/older_years.py download and inputs) and, for the days of 2011 to 2014 that the study
of other methods left out, the pretrained model's forecasts of scripts/next_ideas.py. Whoever ran scripts/other_methods.py has the months
of 2011 to 2019, 2025 and 2026 already, and ``make`` leaves them alone. Results go to data/audit/together.json: cuts as shares (0.05 is
5%) and losses in MW, none of NYISO's values. Exploratory: all these years have been looked at many times.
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
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import evening_fit  # noqa: E402
import evening_hourly  # noqa: E402
import four_ideas  # noqa: E402
import old_years  # noqa: E402
import same_day  # noqa: E402
import structure  # noqa: E402
import compare_2027  # noqa: E402
from compare_2027 import TOGETHER_MILD, statistic  # noqa: E402
from gridcast import combined, evening, evening_gains, mild_day, rain_snow_sun, today  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

DAY, HOUR = pd.Timedelta(days=1), pd.Timedelta(hours=1)
AUDIT = bronze.ROOT / "data" / "audit" / "together.json"
METHODS = bronze.ROOT / "data" / "research" / "other_methods"
BETWEEN = bronze.ROOT / "data" / "research" / "next_ideas" / "as now"  # the days of 2011 to 2014 that the study of other methods left out
EVENING, MORNING = evening.MADE_AT, today.MADE_AT
NETWORK, SERIES = "neural network", "pretrained, time series"
CLEAN = pd.Timestamp("2025-01-16")  # the pretrained model learnt from public data up to the day before
LEAST_FACTOR, WORST_SUMMER = 0.005, -0.005
FACTORS = np.round(np.arange(0.70, 1.301, 0.01), 2)


# --- the forecasts of 10:00 -------------------------------------------------------


BLIND = METHODS / "blind"
BLIND_MONTHS = {"new": ("2025-03", "2025-05", "2025-08", "2025-11", "2026-02", "2026-05", "2026-06", "2026-09"),
                "seen": ("2025-02", "2025-06", "2025-07", "2025-10", "2026-01", "2026-04", "2026-07", "2026-08")}  # those of the first look, whose dates leave two when divided by four


def blind_month(which: tuple[str, str]) -> None:
    """Every part on every fourth day of the month, with nothing of the bulletin for the day itself, as the daily run would have it."""
    import other_methods as methods
    from gridcast import load_models

    look, month = which
    x, first = methods.table_of("recent"), pd.Timestamp(month)
    train = x[ls.usable(x) & (x["local_day"] < first - 2 * DAY)]
    day = x[x["local_day"].dt.to_period("M").eq(month) & x["local_day"].dt.day.mod(4).eq({"new": 0, "seen": 2}[look]) & ls.usable(x)]
    gone = [c for c in x if c in ("temp", "dew", "wet", "cloud", "wind", "site_spread", "blend_wbmax", "blend_wbmin", "blend_tmean", "blend_tmax", "blend_tmin", "gap_tmax", "gap_tmin", "gap_wbmax")]
    day = day.assign(**dict.fromkeys(gone, np.nan))
    known, rows = x.assign(temp=x["temp"].mask(x.index.isin(day.index)), wet=x["wet"].mask(x.index.isin(day.index))), {}
    fits = {"weather-driven": load_models.PARTS["weather-driven"], "linear": load_models.PARTS["linear"], "boosted trees": lambda a, b, c: load_models.trees.fit_predict(a, b, c, cfg={"threads": 1}), NETWORK: methods.neural_network}
    for name, fit_one in fits.items():
        rows[name] = np.asarray(fit_one(train.drop(columns="load"), train["load"], day.drop(columns="load")), dtype=float)
    rows[SERIES] = pd.concat([methods.pretrained_series(known[known["local_day"] <= d], [d], methods.SERIES[SERIES]) for d in day["local_day"].unique()]).loc[day.index].to_numpy()
    (BLIND / look).mkdir(parents=True, exist_ok=True)
    pd.DataFrame({f"{name}|{level}": q[:, i] for name, q in rows.items() for i, level in enumerate(ls.LEVELS)}, index=day.index).to_parquet(BLIND / look / f"{month}.parquet")


def make(what: str) -> None:
    if what == "blind":
        with ProcessPoolExecutor(4) as pool:
            return list(pool.map(blind_month, [(look, m) for look, months in BLIND_MONTHS.items() for m in months])) and None
    if what == "tables":
        return make_tables()
    if what in ("recent", "earlier"):
        import other_methods

        years, span = ("recent", ("2024-01", "2026-11")) if what == "recent" else ("old", TABLES["old"])
        months = [str(m) for m in pd.period_range(*span, freq="M")]
        (METHODS / years).mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(other_methods.fit_month, [(years, NETWORK, m) for m in months]))
            list(pool.map(other_methods.series_month, [(years, SERIES, m) for m in months]))
    elif what == "old":
        structure.FITS.mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(structure.one_month, [(p, str(m)) for p in OLD_PARTS for m in pd.period_range("2011-01", "2019-12", freq="M")]))


TABLES = {"old": ("2011-01", "2019-12"), "recent": ("2025-01", "2026-11")}  # 2024 is only learnt from and stays in its months
NOT_SCORED = "2012-11"  # after Hurricane Sandy no day of this month has all its hours


def make_tables() -> None:
    """forecasts_old.parquet and forecasts_recent.parquet: a row an hour, a column for each method and level, from the months that ``make recent``,
    ``make earlier`` and scripts/other_methods.py keep. A table that exists is left alone, because it may hold methods whose months are gone."""
    for years, span in TABLES.items():
        path, months = METHODS / f"forecasts_{years}.parquet", [str(m) for m in pd.period_range(*span, freq="M") if str(m) != NOT_SCORED]
        names = sorted({f.stem[:-8] for f in (METHODS / years).glob("*-????-??.parquet")})
        if path.exists() or not names:
            print(f"{path.name}: {'there already' if path.exists() else 'no months to join'}")
            continue
        files = {n: [METHODS / years / f"{n}-{m}.parquet" for m in months] for n in names}
        if gone := [f.name for of_one in files.values() for f in of_one if not f.exists()]:
            raise SystemExit(f"{path.name} is not written, {len(gone)} months are missing: {', '.join(gone[:5])}")
        table = pd.concat([pd.concat([pd.read_parquet(f) for f in of_one]).add_prefix(f"{n}|") for n, of_one in files.items()], axis=1).sort_index()
        table.astype("float32").to_parquet(path)
        print(f"{path.name}: {len(table)} hours of {', '.join(names)}")


OLD_PARTS = ("weather-driven, short", "linear", "boosted trees")  # a memory of four years, about what the model of 2027 has


def levels_of(table: pd.DataFrame, name: str) -> pd.DataFrame:
    return table[[f"{name}|{level}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1)


def average(tables: list[pd.DataFrame], index: pd.DatetimeIndex) -> pd.DataFrame:
    return sum(t.loc[index] for t in tables) / len(tables)


def monthly(folder: Path, pattern: str) -> pd.DataFrame:
    files = sorted(folder.glob(pattern))
    return pd.concat([pd.read_parquet(p) for p in files]).set_axis(ls.LEVELS, axis=1) if files else pd.DataFrame(columns=ls.LEVELS, dtype=float)


@lru_cache
def old_ten() -> tuple[pd.DataFrame, ...]:
    """2011 to 2019, the days that every method has: inputs, today's average, the mix, and the mean of its parts other than the pretrained model."""
    parts = {p: monthly(structure.FITS, f"{p.replace(' ', '_')}_*.parquet") for p in OLD_PARTS}
    kept = pd.read_parquet(METHODS / "forecasts_old.parquet")
    series = pd.concat([levels_of(kept, SERIES).dropna(), monthly(BETWEEN, "*.parquet")])
    series = series[~series.index.duplicated()].sort_index()
    x = structure.old_inputs()
    x = x[x.index.isin(series.index) & x.index.isin(kept.index) & x.index.isin(parts["linear"].index)]
    if not len(monthly(BETWEEN, "*.parquet")):
        x = x[x["local_day"] >= "2015-01-01"]  # before it only every third day, which the later forecasts cannot use
    return x, average(list(parts.values()), x.index), average([parts[OLD_PARTS[0]], levels_of(kept, NETWORK), series], x.index), average([parts[OLD_PARTS[0]], levels_of(kept, NETWORK)], x.index)


@lru_cache
def recent_ten() -> tuple[pd.DataFrame, ...]:
    """The same for January 2024 to November 2026, and the inputs since January 2023."""
    base, x, history = four_ideas.load()
    kept, parts = pd.read_parquet(METHODS / "forecasts_recent.parquet"), pd.read_parquet(four_ideas.SILVER / "load_parts.parquet")
    both = [pd.concat([monthly(METHODS / "recent", f"{n}-2024-*.parquet"), levels_of(kept, n)]) for n in (NETWORK, SERIES)]
    return x, base, average([levels_of(parts, "weather-driven"), *both], x.index), average([levels_of(parts, "weather-driven"), both[0]], x.index), history


def begin(x: pd.DataFrame, mix: pd.DataFrame, two: pd.DataFrame) -> pd.DataFrame:
    """What the forecast of 10:00 starts from: the mix, but the mean of its two other parts on days that the pretrained model cannot read."""
    return pd.DataFrame(np.where(combined.without_series(x)[:, None], two, mix), mix.index, mix.columns)


# --- the two weather corrections of 10:00 -------------------------------------------


def old_sky(x: pd.DataFrame) -> pd.DataFrame:
    """Rain and snow for every hour from GFS MOS of 00 UTC the day before, in the units of ``rain_snow_sun``: chance of rain in six
    hours (%) and snow in six hours (tenths of an inch, ten for each inch of water), the mean of the three stations. No sun."""
    with old_years.apart():
        files = [bronze.ROOT / r["path"] for r in bronze.read_manifest("iem") if r["key"].startswith("mos/")]
    raw = pd.concat([pd.read_csv(f, usecols=["runtime", "ftime", "p06", "q06", "pos", "poz"], low_memory=False) for f in files])
    raw = raw[raw["runtime"].str[11:13] == "00"]
    raw["run"], raw["time"] = (pd.to_datetime(raw[c]).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    water = raw["q06"].map({0: 0.0, 1: 0.05, 2: 0.17, 3: 0.37, 4: 0.75, 5: 1.5, 6: 2.5})  # inches: the middle of NOAA's classes
    raw["snow"] = water * (raw["pos"].fillna(0) + raw["poz"].fillna(0)).clip(upper=100) / 100 * 10 * 10
    table = raw.rename(columns={"p06": "rain"}).groupby(["run", "time"])[["rain", "snow"]].mean()
    at = pd.MultiIndex.from_arrays([pd.DatetimeIndex(x["local_day"].dt.tz_localize("UTC") - DAY), (x.index + HOUR).ceil("6h")])
    return table.reindex(at).set_axis(x.index).assign(sun=np.nan)


def quarters(q: pd.DataFrame) -> pd.Series:
    return (q.iloc[:, -1] - q.iloc[:, 0]) / 4


def corrected(x: pd.DataFrame, q: pd.DataFrame, sky: pd.DataFrame, first: str, history: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    """``q`` with each correction and with both, from the month ``first`` on. Before it nothing changes. Weights and the usual sun of a
    month come from days that ended two days before it. ``history``: the days that give the usual sun, if there is any sun."""
    miss, fixed = same_day.misses(x, q), rain_snow_sun.USUAL_SUN
    size = {n: pd.Series(0.0, index=x.index) for n in ("mild days", "rain, snow and sun")}
    for past, now in structure.months(x, first):
        if not now.any():  # November 2012
            continue
        start = x["local_day"][now].min().to_period("M").start_time
        try:
            if history is not None:
                rain_snow_sun.USUAL_SUN = evening_fit.usual_sun(history[history["local_day"] < start - 2 * DAY], sky)
            sun = rain_snow_sun.terms(x[past | now], sky)
        finally:
            rain_snow_sun.USUAL_SUN = fixed
        for name, t, where in (("mild days", mild_day.terms(x[past | now]), mild_day.applies(x[now])), ("rain, snow and sun", sun, True)):
            a = t[past[past | now]].to_numpy()
            w = np.linalg.solve(a.T @ a + mild_day.PENALTY * np.eye(a.shape[1]), a.T @ miss[past].to_numpy())
            size[name][now] = np.where(where, np.clip(t[now[past | now]].to_numpy() @ w, -1, 1), 0.0)
    w = quarters(q)
    return {n: q.add(s * w, axis=0) for n, s in size.items()} | {"both": q.add(sum(size.values()) * w, axis=0)}


# --- the later forecasts ---------------------------------------------------------------


def misses_by_day(x: pd.DataFrame, q: pd.DataFrame) -> pd.DataFrame:
    return structure.by_day(x, same_day.misses(x, q))


def lesson(x: pd.DataFrame, q: pd.DataFrame) -> tuple:
    """What ``by_gains`` needs to learn from other years as well."""
    miss = misses_by_day(x, q)
    return evening_hourly.known(miss).to_numpy(), miss, structure.by_day(x, quarters(q))


def by_gains(x: pd.DataFrame, q: pd.DataFrame, first: str, before: tuple | None = None, seen: pd.DataFrame | None = None, gap: int = 0) -> pd.DataFrame:
    """``q`` moved by a gain for every miss known at 21:00, as ``structure.hourly_gain`` with the repair of the live forecast.
    ``seen``: the misses by day that are at hand when the forecast is made, if they differ from those learnt from. ``gap``: so many
    of the last known hours are missing."""
    miss, size, w = misses_by_day(x, q), structure.by_day(x, quarters(q)), quarters(q)
    z, at_hand = evening_hourly.known(miss), evening_hourly.known(miss if seen is None else seen)
    if gap:
        last = EVENING - 2
        at_hand = at_hand.assign(**{f"D-1, hour {h}": at_hand[f"D-1, hour {last - gap}"] for h in range(last - gap + 1, last + 1)})
    move = pd.DataFrame(np.nan, miss.index, range(24))
    for m in pd.period_range(first, miss.index[-1], freq="M"):
        past, now = miss.index < m.start_time - 2 * DAY, (miss.index >= m.start_time) & (miss.index <= m.end_time)
        for h in range(24):
            ok = past & miss[h].notna().to_numpy()
            a, y, weight = z[ok].to_numpy(), miss.loc[ok, h].to_numpy(), size.loc[ok, h].to_numpy()
            if before is not None:
                more = before[1][h].notna().to_numpy()
                a, y, weight = np.vstack([before[0][more], a]), np.r_[before[1].loc[more, h], y], np.r_[before[2].loc[more, h], weight]
            g = structure.gains(a, y, weight, structure.PENALTY[EVENING])
            move.loc[now, h] = np.clip(g[0] + at_hand[now].to_numpy() @ g[1:], -structure.CAP, structure.CAP)
    place = pd.MultiIndex.from_arrays([x["local_day"], x["local_hour"]])
    shift = pd.Series(move.stack(future_stack=True).reindex(place).to_numpy(), index=x.index).fillna(0.0)
    return q.add(shift * w, axis=0)


def with_news(x: pd.DataFrame, moved: pd.DataFrame, news: pd.DataFrame | None) -> pd.DataFrame:
    return moved if news is None else four_ideas.moved(moved, x, news)


def at_six(x: pd.DataFrame, start: pd.DataFrame, since: pd.DataFrame | None, first: str, learnt_from: str | None = None, gap: int = 0) -> pd.DataFrame:
    """``start``, a forecast of 21:00, brought up to date at 06:00 by the terms of the same-day forecast, learnt again every month."""
    terms = same_day.load_terms(x, start, MORNING)
    if gap:  # the last known hours are missing on the day itself, not on those learnt from
        short = x.assign(load=x["load"].mask(x["local_hour"].between(MORNING - 1 - gap, MORNING - 2)))
        late = same_day.load_terms(short, start, MORNING)
    parts = [t if since is None else t.join(since) for t in ([terms, late] if gap else [terms])]
    z, at_hand = (parts[i].fillna(0).clip(-3, 3).to_numpy() for i in (0, -1))
    w, target, on_day, size = quarters(start), same_day.misses(x, start).to_numpy(), (x["local_hour"] >= MORNING).to_numpy(), pd.Series(0.0, index=x.index)
    good = (x["local_day"] >= pd.Timestamp(learnt_from or "1900-01-01")).to_numpy()
    for past, now in structure.months(x, first):
        fit, use = past & on_day & good, now & on_day
        a = z[fit]
        size[use] = np.clip(at_hand[use] @ np.linalg.solve(a.T @ a + four_ideas.PENALTY * np.eye(a.shape[1]), a.T @ target[fit]), -today.CAP, today.CAP)
    return start.add(size * w, axis=0)


# --- both spans -----------------------------------------------------------------------------


@lru_cache
def old_world() -> SimpleNamespace:
    """2016 to 2019, learnt from the years before."""
    x, base, mix, two = old_ten()
    ten_from = gains_from = str((x["local_day"].min() + pd.DateOffset(months=6)).to_period("M"))
    scored = "2016-01"
    sky = old_sky(x)
    now, new, final, without = (corrected(x, q, sky, ten_from) for q in (base, mix, begin(x, mix, two), two))
    rows = ls.usable(x) & (x["local_day"] >= "2016-01-01")
    return SimpleNamespace(name="2016 to 2019", x=x, base=base, mix=mix, start=begin(x, mix, two), final=final, without=without, now=now, new=new, news=None, since=None, before={}, gains_from=gains_from, scored=scored,
                           learnt_from=pd.Period(gains_from, "M").start_time, rows=rows)


@lru_cache
def recent_world() -> SimpleNamespace:
    """16 January 2025 to November 2026, learnt from 2024 and from the old years as well."""
    usual = rain_snow_sun.USUAL_SUN
    w, (x, base, mix, two, history) = evening_hourly.world(), recent_ten()
    rain_snow_sun.USUAL_SUN = usual  # the study before this one leaves its own table there
    if not x.index.equals(w["x"].index) or not np.array_equal(base.to_numpy(), w["base"].to_numpy()):
        raise SystemExit("two tables of the same days differ")
    sky = evening_fit.sky(history["local_day"])
    new, final, without = (corrected(x, q, sky, "2025-01", history) for q in (mix, begin(x, mix, two), two))
    old = old_world()
    before = {"now": lesson(old.x, old.base), "new": lesson(old.x, old.new["both"]), "mix": lesson(old.x, old.mix), "final": lesson(old.x, old.final["both"]), "without": lesson(old.x, old.without["both"])}
    rows = ls.usable(x) & (x["local_day"] >= CLEAN)
    return SimpleNamespace(name="2025 and 2026", x=x, base=base, mix=mix, start=begin(x, mix, two), final=final, without=without, now={"both": base + w["corrections"]}, new=new, news=w["news"], since=w["since"], before=before,
                           gains_from="2024-01", scored="2025-01", learnt_from=None, rows=rows, live_way=w, sky=sky)


def later(w: SimpleNamespace, ten: pd.DataFrame, before: str, gap: int = 0, seen: pd.DataFrame | None = None, corrections: pd.DataFrame | None = None) -> dict[int, pd.DataFrame]:
    """A forecast of 10:00 carried on to 21:00 and 06:00. ``corrections``: added after the gains, as today's evening forecast does."""
    moved = with_news(w.x, by_gains(w.x, ten, w.gains_from, w.before.get(before), seen, gap), w.news)
    evening_forecast = moved if corrections is None else moved + corrections
    return {EVENING: evening_forecast, MORNING: at_six(w.x, evening_forecast, w.since, w.scored, w.learnt_from, gap)}


# --- one factor on the width -------------------------------------------------------------------


def widened(q: np.ndarray, k: float | np.ndarray) -> np.ndarray:
    middle = q[:, [ls.MIDDLE]]
    return middle + np.reshape(k, (-1, 1)) * (q - middle)


def losses_by_factor(x: pd.DataFrame, q: pd.DataFrame, rows: pd.Series) -> pd.DataFrame:
    y = x.loc[rows, "load"].to_numpy()
    return pd.DataFrame({k: ls.pinball(y, widened(q.loc[rows].to_numpy(), k)) for k in FACTORS}).groupby(x.loc[rows, "local_day"].to_numpy()).sum()


def with_factor(w: SimpleNamespace, q: pd.DataFrame, rows: pd.Series, before: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.Series]:
    """``q`` with the width that had the least loss on the days before each month. Half a year of days is needed first."""
    loss, k = losses_by_factor(w.x, q, rows), pd.Series(1.0, index=w.x.index)
    for m in pd.period_range(loss.index[0], loss.index[-1], freq="M"):
        past = loss[loss.index < m.start_time - 2 * DAY]
        total, days = past.sum() + (0 if before is None else before.sum()), len(past) + (0 if before is None else len(before))
        if days >= 180:
            k[(w.x["local_day"].dt.to_period("M") == m).to_numpy()] = total.idxmin()
    return pd.DataFrame(widened(q.to_numpy(), k.to_numpy()), q.index, q.columns), k


# --- scores -----------------------------------------------------------------------------------------


def cases(x: pd.DataFrame) -> dict[str, np.ndarray]:
    day = x["local_day"]
    out = {str(y): day.dt.year == y for y in sorted(day.dt.year.unique())}
    out |= {name: day.dt.month.map(all_cases.SEASONS) == name for name in dict.fromkeys(all_cases.SEASONS.values())}
    out |= {name: x["iso_day_max"].ge(low) & x["iso_day_max"].lt(high) for name, (low, high) in all_cases.LEVELS.items()}
    return {k: v.to_numpy() for k, v in (out | {"5% of hours forecast highest": x["iso"] >= x["iso"].quantile(0.95)}).items()}


def compare(x: pd.DataFrame, new: pd.DataFrame, old: pd.DataFrame, rows: pd.Series, by_case: bool = True) -> dict:
    x = x[rows]
    y, a, b = x["load"].to_numpy(), new.loc[x.index].to_numpy(), old.loc[x.index].to_numpy()
    if not (np.isfinite(a).all() and np.isfinite(b).all() and (np.diff(a, axis=1) >= -1e-9).all()):
        raise ValueError("a level is missing or crosses another")
    la, lb = ls.pinball(y, a), ls.pinball(y, b)
    ea, eb = (np.abs(q[:, ls.MIDDLE] - y) for q in (a, b))
    week = pd.DataFrame({"a": la, "b": lb}).groupby(x["local_day"].dt.to_period("W-SUN").to_numpy()).sum()
    out = {"hours": len(x), "loss": [float(lb.mean()), float(la.mean())], "cut": ls.gain(la, lb, x.index), "statistic": statistic(week["a"].to_numpy(), week["b"].to_numpy(), together=TOGETHER_MILD),
           "mean error": [float(eb.mean()), float(ea.mean())], "mean error cut": ls.gain(ea, eb, x.index), "inside 90%": [float(np.mean((y >= q[:, 0]) & (y <= q[:, -1]))) for q in (b, a)]}
    if by_case:
        out["cases"] = {n: ls.gain(la[k], lb[k], x.index[k]) for n, k in cases(x).items() if k.sum() >= 200}
    return out


def holds(c: dict) -> dict[str, bool]:
    """The rule on the page for one span."""
    years = {n: v for n, v in c["cases"].items() if n.isdigit()}
    others = {n: v for n, v in c["cases"].items() if not n.isdigit() and n != "5% of hours forecast highest"}
    return {"interval above zero": c["cut"][1] > 0, "better in each year": all(v[0] > 0 for v in years.values()), "no case surely worse": all(v[2] >= 0 for v in others.values())}


def summer(c: dict) -> float:
    return c["cases"]["June to August"][0]


def main() -> None:
    out, spans = {}, (old_world(), recent_world())
    for w in spans:
        on_day, r = w.rows & (w.x["local_hour"] >= MORNING), {}
        ten = r["10:00"] = {"the mix alone, against today's average": compare(w.x, w.mix, w.base, w.rows), "with the corrections, against today's average": compare(w.x, w.new["both"], w.base, w.rows),
                            "the corrections, against the mix alone": compare(w.x, w.new["both"], w.mix, w.rows)}
        ten |= {f"{n} only, against the mix alone": compare(w.x, w.new[n], w.mix, w.rows) for n in ("mild days", "rain, snow and sun")}
        w.now_later = later(w, w.base, "now", corrections=w.now["both"] - w.base)
        w.new_later = {"with the corrections": later(w, w.new["both"], "new"), "the mix alone": later(w, w.mix, "mix")}
        first = later(w, w.new["both"], "new", seen=misses_by_day(w.x, w.base))
        gaps = later(w, w.base, "now", 1, corrections=w.now["both"] - w.base), later(w, w.new["both"], "new", 1)
        for hour, rows in ((EVENING, w.rows), (MORNING, on_day)):
            r[f"{hour:02d}:00"] = {f"{n}, against today's": compare(w.x, f[hour], w.now_later[hour], rows) for n, f in w.new_later.items()}
            r[f"{hour:02d}:00"] |= {"with the corrections, the misses of the first days taken from the average, against today's": compare(w.x, first[hour], w.now_later[hour], rows),
                                    "the last known hour missing on both sides": compare(w.x, gaps[1][hour], gaps[0][hour], rows, False)}
        out[w.name] = r
    checks(spans)

    both = lambda f: all(f(out[w.name]) for w in spans)  # noqa: E731
    use = both(lambda r: r["10:00"]["the corrections, against the mix alone"]["cut"][0] > 0 and summer(r["10:00"]["the corrections, against the mix alone"]) >= WORST_SUMMER)
    form = "with the corrections" if use else "the mix alone"
    verdict = {"the corrections are used": use, "10:00": {w.name: holds(out[w.name]["10:00"][f"{form}, against today's average"]) for w in spans}}
    verdict |= {f"{h:02d}:00": {w.name: holds(out[w.name][f"{h:02d}:00"][f"{form}, against today's"]) for w in spans} for h in (EVENING, MORNING)}
    starts = "with the corrections, the misses of the first days taken from the average, against today's"
    verdict["it can start at once"] = both(lambda r: r["21:00"][starts]["cut"][1] > 0)
    chosen = {w.name: {10: w.new["both"] if use else w.mix, **w.new_later[form]} for w in spans}
    for hour in (10, EVENING, MORNING):
        found, before = {}, None
        for w in spans:
            q, rows = chosen[w.name][hour], w.rows & (w.x["local_hour"] >= (MORNING if hour == MORNING else 0))
            f, k = with_factor(w, q, rows, before)
            before = losses_by_factor(w.x, q, rows) if before is None else before
            found[w.name] = compare(w.x, f, q, rows) | {"factors": sorted({float(v) for v in k[rows]})}
        verdict[f"a factor on the width at {hour:02d}:00"] = all(c["cut"][1] > 0 and c["cut"][0] >= LEAST_FACTOR for c in found.values())
        out[f"a factor on the width at {hour:02d}:00"] = found
    out["days that the pretrained model cannot read"] = cannot_read(spans)
    lower = {n: r["loss"]["two parts"] < r["loss"]["the mix"] for n, r in out["days that the pretrained model cannot read"].items()}
    verdict["the mix without the pretrained model"] = {"on great holidays": all(v for n, v in lower.items() if n.startswith("great holidays")), "without the bulletin": all(v for n, v in lower.items() if n.startswith("days made as if"))}
    out["as it will run"] = {w.name: as_it_runs(w, {10: w.final["both"], **later(w, w.final["both"], "final")}) for w in spans}
    verdict["as it will run"] = {n: {k: holds(c) for k, c in r.items() if k.endswith("today's")} for n, r in out["as it will run"].items()}
    out["as it will run, without the pretrained model on any day"] = {w.name: as_it_runs(w, {10: w.without["both"], **later(w, w.without["both"], "without")}) for w in spans}
    out["verdict"] = verdict
    record(out)
    show(out)


def few_days(x: pd.DataFrame, forecasts: dict[str, pd.DataFrame]) -> dict:
    """Range loss and mean error of each forecast on a few days, and how much lower the loss of "two parts" is than the mix's, with an interval from drawing days."""
    y, day = x["load"].to_numpy(), x["local_day"].to_numpy()
    loss = pd.DataFrame({n: ls.pinball(y, q.loc[x.index].to_numpy()) for n, q in forecasts.items()}).groupby(day).mean()
    gain, rng = (loss["the mix"] - loss["two parts"]).to_numpy(), np.random.default_rng(0)
    drawn = gain[rng.integers(0, len(gain), (4000, len(gain)))].mean(axis=1)
    return {"days": len(loss), "loss": loss.mean().to_dict(), "mean error": {n: float(np.abs(q.loc[x.index].iloc[:, ls.MIDDLE].to_numpy() - y).mean()) for n, q in forecasts.items()},
            "two parts better than the mix by, MW": [float(gain.mean()), *map(float, np.quantile(drawn, [0.025, 0.975]))], "better on days": int((gain > 0).sum())}


def cannot_read(spans: tuple) -> dict:
    """The idea added later on the page: on great holidays, and without the bulletin, the mean of the mix's two other parts."""
    old, recent, out = *spans, {}
    for w, first, last, name in ((old, "2011-01-01", "2014-12-31", "great holidays of 2011 to 2014, not looked at for this question"), (old, "2015-01-01", "2019-12-31", "great holidays of 2015 to 2019, seen"),
                                 (recent, "2025-01-16", "2026-11-30", "great holidays of 2025 and 2026, seen")):
        x = w.x[ls.usable(w.x) & w.x["local_day"].between(first, last) & combined.great_holiday(w.x["local_day"]).to_numpy()]
        out[name] = few_days(x, {"today's average": w.base, "the mix": w.mix, "two parts": w.start})
    for look, said in (("new", "not looked at for this question"), ("seen", "seen")):
        if not (BLIND / look).exists():
            continue
        q = pd.concat([pd.read_parquet(p) for p in sorted((BLIND / look).glob("*.parquet"))])
        parts = {n: levels_of(q, n) for n in ("weather-driven", "linear", "boosted trees", NETWORK, SERIES)}
        x = recent.x.loc[recent.x.index.isin(q.index)]
        made = {"today's average": [parts["weather-driven"], parts["linear"], parts["boosted trees"]], "the mix": [parts["weather-driven"], parts[NETWORK], parts[SERIES]], "two parts": [parts["weather-driven"], parts[NETWORK]]}
        out[f"days made as if the bulletin had been missing, {said}"] = few_days(x, {n: average(tables, x.index) for n, tables in made.items()})
        out["the same days with the bulletin" + (", seen" if look == "seen" else "")] = few_days(x, {"today's average": recent.base, "the mix": recent.mix, "two parts": average([levels_of(pd.read_parquet(four_ideas.SILVER / "load_parts.parquet"), "weather-driven"),
                                                                                                   levels_of(pd.read_parquet(METHODS / "forecasts_recent.parquet"), NETWORK)], x.index)})
    return out


def as_it_runs(w: SimpleNamespace, new: dict[int, pd.DataFrame]) -> dict:
    """The new forecasts against today's of the same hour and against each other."""
    old, on_day = {10: w.base, **w.now_later}, w.rows & (w.x["local_hour"] >= MORNING)
    return {"10:00, against today's": compare(w.x, new[10], old[10], w.rows), "21:00, against today's": compare(w.x, new[EVENING], old[EVENING], w.rows),
            "06:00, against today's": compare(w.x, new[MORNING], old[MORNING], on_day), "the new 21:00, against the new 10:00": compare(w.x, new[EVENING], new[10], w.rows),
            "the new 06:00, against the new 21:00": compare(w.x, new[MORNING], new[EVENING], on_day)}


def tidy(v):
    if isinstance(v, dict):
        return {str(k): tidy(u) for k, u in v.items()}
    return [tidy(u) for u in v] if isinstance(v, (list, tuple)) else round(v, 5) if isinstance(v, float) else bool(v) if isinstance(v, np.bool_) else v


def checks(spans: tuple) -> None:
    """Is the opponent the evening and the same-day forecast as scripts/evening_hourly.py runs them?"""
    w = spans[1]
    theirs = evening_hourly.new_evening(w.live_way, w.before["now"])
    if not np.allclose(theirs.to_numpy(), w.now_later[EVENING].to_numpy(), atol=1e-6) or not np.allclose(w.live_way["morning"](theirs).to_numpy(), w.now_later[MORNING].to_numpy(), atol=1e-6):
        raise SystemExit("today's later forecasts are not made here as in scripts/evening_hourly.py")


def line(name: str, c: dict) -> None:
    low = min(c["cases"].items(), key=lambda v: v[1][0]) if "cases" in c else None
    print(f"   {name}: {c['cut'][0]:+.1%} ({c['cut'][1]:+.1%} to {c['cut'][2]:+.1%}), statistic {c['statistic']:.1f}, mean error {c['mean error'][0]:.1f} to {c['mean error'][1]:.1f} MW, inside {c['inside 90%'][0]:.1%} to {c['inside 90%'][1]:.1%}"
          + (f"; weakest case {low[0]} {low[1][0]:+.1%} ({low[1][1]:+.1%} to {low[1][2]:+.1%}); summer {summer(c):+.1%}" if low else ""))


def show(out: dict) -> None:
    for span, r in out.items():
        if span == "verdict":
            print(json.dumps(tidy(r), indent=1))
            continue
        print(span)
        for hour, t in r.items():
            if "cut" in t:
                line(hour, t)
                print("      factors", t["factors"])
                continue
            if span.startswith("days that"):
                print(" ", hour, json.dumps(tidy(t)))
                continue
            if span.startswith("as it will run"):
                print(" ", hour)
                for name, c in t.items():
                    line(name, c)
                    print("      ", "; ".join(f"{n} {v[0]:+.1%} ({v[1]:+.1%} to {v[2]:+.1%})" for n, v in c["cases"].items()))
                continue
            print(" ", hour)
            for name, c in t.items():
                line(name, c)


# --- the numbers of the live forecast --------------------------------------------------------------------


def solve(a: np.ndarray, target: np.ndarray, penalty: float) -> np.ndarray:
    return np.linalg.solve(a.T @ a + penalty * np.eye(a.shape[1]), a.T @ target)


def fixed_numbers(w: SimpleNamespace) -> dict:
    """Everything that the live forecast needs, each learnt once on every usable day to November 2026 and rounded. Each step starts from the
    forecast before it as made for days that its own numbers had not seen."""
    x, good, ten = w.x, ls.usable(w.x), w.final["both"]
    miss, sky = same_day.misses(x, w.start)[good].to_numpy(), w.sky
    of = lambda terms, names, target, rows, penalty: {n: round(float(v), 3) for n, v in zip(names, solve(terms.loc[rows, names].fillna(0).clip(-3, 3).to_numpy(), target, penalty))}  # noqa: E731
    out = {"mild days": of(mild_day.terms(x), list(mild_day.WEIGHTS), miss, good, mild_day.PENALTY), "rain, snow and sun": of(rain_snow_sun.terms(x, sky), list(rain_snow_sun.WEIGHTS), miss, good, mild_day.PENALTY)}
    here, before, gains = lesson(x, ten), w.before["final"], {}
    known = list(evening_hourly.known(here[1]).columns)
    for h in range(24):
        ok, more = here[1][h].notna().to_numpy(), before[1][h].notna().to_numpy()
        a, y = np.vstack([before[0][more], here[0][ok]]), np.r_[before[1].loc[more, h], here[1].loc[ok, h]]
        gains[str(h)] = [round(float(g), 4) for g in structure.gains(a, y, np.r_[before[2].loc[more, h], here[2].loc[ok, h]], structure.PENALTY[EVENING])]
    unseen = by_gains(x, ten, w.gains_from, before)
    out["weather news"] = of(w.news, list(evening_gains.WEATHER), same_day.misses(x, unseen)[good].to_numpy(), good, four_ideas.PENALTY)
    at_21 = unseen.add(combined.held(w.news, out["weather news"], evening_gains.NEWS_CAP) * quarters(ten), axis=0)
    late = good & (x["local_hour"] >= MORNING)
    out["same day"] = of(same_day.load_terms(x, at_21, MORNING).join(w.since), list(today.WEIGHTS), same_day.misses(x, at_21)[late].to_numpy(), late, four_ideas.PENALTY)
    return out | {"known": known, "gains": gains}


def with_fixed_numbers(w: SimpleNamespace, numbers: dict) -> dict[int, pd.DataFrame]:
    """The three forecasts of every day by src/gridcast/combined.py itself, as the live program makes them."""
    x, table = w.x, lambda q, rows: pd.DataFrame(q, rows, ls.LEVELS)  # noqa: E731
    ten = table(combined.at_ten(x, w.start.to_numpy(), w.sky, numbers), x.index)
    seen, days, at_21 = evening_gains.known(misses_by_day(x, ten)), x.groupby("local_day").groups, []
    for day, rows in days.items():
        moved = combined.at_evening(x.loc[rows], ten.loc[rows].to_numpy(), None, seen.loc[day], numbers)
        at_21.append(table(moved, rows))
    news = pd.Series(combined.held(w.news, numbers["weather news"], evening_gains.NEWS_CAP), index=x.index) * quarters(ten)
    at_21 = pd.concat(at_21).add(news, axis=0)  # the news of every day is worked out at once, the load day by day
    size = pd.Series(combined.held(same_day.load_terms(x, at_21, MORNING).join(w.since), numbers["same day"], today.CAP) * (x["local_hour"] >= MORNING), index=x.index)
    at_06 = at_21.add(size * quarters(at_21), axis=0)
    return {10: ten, EVENING: at_21, MORNING: at_06}


def monthly_numbers(w: SimpleNamespace) -> dict[int, pd.DataFrame]:
    return {10: w.final["both"]} | later(w, w.final["both"], "final")


def fit() -> None:
    w = recent_world()
    numbers = fixed_numbers(w)
    Path(combined.__file__).with_name("combined.json").write_text(json.dumps(numbers, indent=1) + "\n", encoding="utf-8", newline="\n")
    fixed, learnt = with_fixed_numbers(w, numbers), monthly_numbers(w)
    apart = {f"{h:02d}:00": float(np.abs(fixed[h] - learnt[h])[w.rows].iloc[:, ls.MIDDLE].mean()) for h in fixed}
    record({"the fixed numbers": {k: v for k, v in numbers.items() if k not in ("known", "gains")} | {"mean distance from the forecasts with numbers learnt month by month, MW": apart}})
    print({k: v for k, v in numbers.items() if k not in ("known", "gains")}, apart)


def keep(folder: Path) -> None:
    """Every day from January 2025 to November 2026, with all numbers learnt from earlier days only. The file of 06:00 has the forecast of 21:00
    for the hours before 06:00."""
    w = recent_world()
    for hour, q in monthly_numbers(w).items():
        write(folder, hour, w.x, q)


def write(folder: Path, hour: int, x: pd.DataFrame, q: pd.DataFrame) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    q[x["local_day"] >= "2025-01-01"].set_axis([str(level) for level in ls.LEVELS], axis=1).to_parquet(folder / f"recent_{hour:02d}.parquet")


def ten(folder: Path) -> None:
    """The forecast of 10:00 as ``keep`` writes it, without the old years, from which only the later forecasts learn."""
    x, _, mix, two, history = recent_ten()
    write(folder, 10, x, corrected(x, begin(x, mix, two), evening_fit.sky(history["local_day"]), "2025-01", history)["both"])


def rules() -> None:
    """The questions of docs/combined_2027.md on 2025 and 2026, with the numbers learnt month by month, and the chance that 2027 answers them with yes."""
    w = recent_world()
    w.now_later = later(w, w.base, "now", corrections=w.now["both"] - w.base)
    q, (at_21, at_10), late = monthly_numbers(w), all_cases.rule_at_21(w.x), w.rows & (w.x["local_hour"] > MORNING)
    pairs = {"10:00, against the simple rule": (q[10], at_10, w.rows), "21:00, A, against 10:00": (q[EVENING], q[10], w.rows), "21:00, B, against the simple rule of 21:00": (q[EVENING], at_21, w.rows),
             "06:00, A, against 21:00": (q[MORNING], q[EVENING], late), "06:00, B, against the simple rule of 06:00": (q[MORNING], same_day.simple_rule(w.x, at_10, MORNING), late)}
    frozen = {"10:00, against the simple rule": compare(w.x, w.base, at_10, w.rows), "21:00, B, against the simple rule of 21:00": compare(w.x, w.now_later[EVENING], at_21, w.rows),
              "06:00, B, against the simple rule of 06:00": compare(w.x, w.now_later[MORNING], pairs["06:00, B, against the simple rule of 06:00"][1], late)}
    out = {"new": {n: compare(w.x, *v) for n, v in pairs.items()}, "the frozen model's": frozen, "chance of a yes": {n: chance(w.x, *v, n.startswith("10:00")) for n, v in pairs.items()}}
    record({"the questions of 2027 on 2025 and 2026": out})
    for part in ("new", "the frozen model's"):
        print(part)
        for name, r in out[part].items():
            line(name, r)
            print(f"      mean error cut {r['mean error cut'][0]:+.1%} ({r['mean error cut'][1]:+.1%} to {r['mean error cut'][2]:+.1%});", "; ".join(f"{n} {v[0]:+.1%} ({v[1]:+.1%} to {v[2]:+.1%})" for n, v in r["cases"].items()))
    print(json.dumps(tidy(out["chance of a yes"]), indent=1))


def chance(x: pd.DataFrame, new: pd.DataFrame, old: pd.DataFrame, rows: pd.Series, main_question: bool, draws: int = 4000) -> dict:
    """How often one made-up 2027 gives a yes if nothing, half or all of the gain seen here is real: weeks drawn in blocks of 4 and of 13, the lower and
    the higher chance. The main question asks for a lower mean error and a lower range loss, each with the interval of resampled weeks above zero."""
    x = x[rows]
    y, week = x["load"].to_numpy(), x["local_day"].dt.to_period("W-SUN").to_numpy()
    sums = lambda v: pd.Series(v).groupby(week).sum().to_numpy()[1:-1]  # noqa: E731  whole weeks only
    losses = [(sums(ls.pinball(y, a)), sums(ls.pinball(y, b))) for a, b in [(new.loc[x.index].to_numpy(), old.loc[x.index].to_numpy())]]
    if main_question:
        losses.append(tuple(sums(np.abs(f.loc[x.index].to_numpy()[:, ls.MIDDLE] - y)) for f in (new, old)))
    out, weeks = {"seen, on whole weeks": [compare_2027.cut(a, b) for a, b in losses]}, 53 if main_question else compare_2027.LOOKS[1][2]
    pick = np.random.default_rng(1).integers(0, weeks, (1000, weeks))
    count = np.stack([np.bincount(p, minlength=weeks) for p in pick]).astype(float)  # how often each week is drawn
    for part, name in ((0.0, "nothing"), (0.5, "half of what was seen"), (1.0, "all that was seen")):
        found = []
        for block in (4, 13):
            n, yes = len(losses[0][0]), np.ones(draws, dtype=bool)
            starts = np.random.default_rng(0).integers(0, n, (draws, -(-weeks // block)))
            year = (starts[..., None] + np.arange(block)).reshape(draws, -1)[:, :weeks] % n
            for a, b in losses:
                a = a + (1 - part) * compare_2027.cut(a, b) * b
                if main_question:  # the interval's lower end above zero: the 2.5% point of the summed difference is
                    yes &= np.quantile((b - a)[year] @ count.T, 0.025, axis=1) > 0
                else:
                    d = (a - b)[year]
                    yes &= -d.sum(1) / (TOGETHER_MILD * np.sqrt(weeks / (weeks - 1) * ((d - d.mean(1, keepdims=True)) ** 2).sum(1))) >= compare_2027.first_boundary(weeks)
            found.append(float(yes.mean()))
        out[name] = sorted(found)
    return out


def record(more: dict) -> None:
    old = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    AUDIT.write_text(json.dumps(old | tidy(more), indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        make(sys.argv[2])
    elif sys.argv[1:] == ["fit"]:
        fit()
    elif sys.argv[1:] == ["rules"]:
        rules()
    elif sys.argv[1:2] in (["keep"], ["ten"]) and len(sys.argv) == 3:
        {"keep": keep, "ten": ten}[sys.argv[1]](Path(sys.argv[2]))
    elif not sys.argv[1:]:
        main()
    else:
        sys.exit(__doc__)
