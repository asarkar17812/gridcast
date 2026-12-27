"""Does another structure forecast the load better? Weights, memory, and how the later forecasts use each hour's miss.

    python scripts/structure.py fit FIRST LAST    the parts of the model on old years, month by month (2011-01 to 2019-12)
    python scripts/structure.py develop           the ideas on 2012 to 2014, where their settings were chosen (with 2011)
    python scripts/structure.py judge             once: the ideas on 2015 to 2019, by the rule in docs/structure.md
    python scripts/structure.py recent            whether the same ideas carry over to 2025 and 2026, years already seen
    python scripts/structure.py after             looked at after the results: where the gains come from, best weeks, missing hours, 90% ranges

``fit`` needs scripts/old_years.py. ``recent`` needs that, ``fit`` up to 2019-12 and what scripts/same_day.py needs. Results go to data/audit/structure.json:
cuts in percent and losses in MW, none of NYISO's values. The plan and the results are in docs/structure.md.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from functools import lru_cache, partial  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.linalg import solve_triangular  # noqa: E402
from scipy.optimize import nnls  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
import old_years  # noqa: E402
import same_day  # noqa: E402
from compare_2027 import TOGETHER_MILD, statistic  # noqa: E402
from gridcast import evening, load_models, today  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.load_models import trees  # noqa: E402
from gridcast.load_models import weather as weather_part  # noqa: E402

DAY = pd.Timedelta(days=1)
AUDIT = bronze.ROOT / "data" / "audit" / "structure.json"
FITS = old_years.HOME / "fits"
WARM_UP = "2008-11-01"  # the first month has no 28-day history
DEVELOPED, HELD_BACK, JUDGED = ("2011-01", "2014-12"), ("2015-01", "2019-12"), "2015 to 2019"

# Settings, all chosen on 2011 to 2014
WEIGHTS = {"linear": 0.25, "boosted trees": 0.0, "weather-driven": 0.75}
PLAIN = dict.fromkeys(WEIGHTS, 1 / 3)
SHORT = 4  # years: about what the model of 2027 has to learn from
PENALTY = {10: 100.0, 21: 100.0, 6: 30.0}  # of the gains, by the hour a forecast is made at
CAP = 3.0  # largest move, in quarters of the 90% range
RIDGE = 2400.0  # of the present corrections
# The same-day forecast's published weights when this study was made (27 December 2026). They have been fitted again since,
# on top of another evening forecast, so today.WEIGHTS no longer holds them. Added afterwards, so that the figures stay the same.
SAME_DAY_WEIGHTS = {"today": 0.319, "today, next hours": 0.202, "today, warm": 0.114, "late yesterday": 0.033, "warm dry": 0.181, "cold dry": -0.203, "warm wet": 0.131, "warm cloud": 0.013}

# The rule for the held-back years
BOUNDARY = 2.5  # 2.5% shared by four questions
LEAST = {"weights": 0.01, "evening": 0.02, "same day": 0.02, "memory": 0.005}


# --- the parts of the model on old years ---------------------------------------


def quick_scale(a: np.ndarray, r: np.ndarray) -> np.ndarray:
    """``fit_scale`` of the weather-driven part, some 20 times faster: the same non-negative least squares from its normal equations."""
    y = np.abs(r)
    s = np.full(len(r), y.mean())
    for _ in range(3):
        w = a / s[:, None] ** 2
        low = np.linalg.cholesky(w.T @ a + 9 * np.eye(a.shape[1]))
        b = nnls(low.T, solve_triangular(low, w.T @ y, lower=True))[0]
        s = np.maximum(a @ b, weather_part.FLOOR)
    return b


@lru_cache
def old_inputs() -> pd.DataFrame:
    x = pd.read_parquet(old_years.INPUTS)
    return x[x["local_day"] >= WARM_UP]


PARTS = load_models.PARTS | {"boosted trees": partial(trees.fit_predict, cfg={"threads": 1}), "simple rule": ls.strong_iso, "weather-driven, short": load_models.PARTS["weather-driven"]}


def one_month(job: tuple[str, str]) -> None:
    """A month's forecast by one part, fitted as in ``load_score.rolling_forecast``: on every earlier day, or on the last years only."""
    part, name = job
    path = FITS / f"{part.replace(' ', '_')}_{name}.parquet"
    if path.exists():
        return
    weather_part.fit_scale = quick_scale
    x, month = old_inputs(), pd.Period(name, "M")
    day, z = x["local_day"], x.drop(columns="load")
    train, now = ls.usable(x) & (day < month.start_time - 2 * DAY), (day >= month.start_time) & (day <= month.end_time)
    if part.endswith("short"):
        train &= day >= month.start_time - pd.DateOffset(years=SHORT)
    q = PARTS[part](z[train].copy(), x.loc[train, "load"].copy(), z[now].copy())
    pd.DataFrame(q, index=x.index[now], columns=[str(v) for v in ls.LEVELS]).to_parquet(path)


def fit(first: str, last: str) -> None:
    FITS.mkdir(parents=True, exist_ok=True)
    jobs = [(p, str(m)) for m in pd.period_range(first, last, freq="M") for p in PARTS]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(one_month, sorted(jobs, key=lambda j: j[0] != "boosted trees")))


def old_parts(first: str, last: str) -> dict[str, pd.DataFrame]:
    read = lambda p, m: pd.read_parquet(FITS / f"{p.replace(' ', '_')}_{m}.parquet")  # noqa: E731
    return {p: pd.concat([read(p, m) for m in pd.period_range(first, last, freq="M")]).set_axis(ls.LEVELS, axis=1) for p in PARTS}


def mix(parts: dict[str, pd.DataFrame], weights: dict[str, float]) -> pd.DataFrame:
    return sum(w * parts[p] for p, w in weights.items() if w)


# --- the present corrections of the two later forecasts --------------------------


def months(x: pd.DataFrame, first: str | None = None):
    """For each month: the rows of days that ended at least two days before it, and its own rows."""
    good, month = ls.usable(x), x["local_day"].dt.to_period("M")
    for m in pd.period_range(first or month.iloc[0], month.iloc[-1], freq="M"):
        yield (good & (x["local_day"] < m.start_time - 2 * DAY)).to_numpy(), (month == m).to_numpy()


def corrected(x: pd.DataFrame, start: pd.DataFrame, terms: pd.DataFrame, cap: float, first_hour: int = 0, seen: pd.DataFrame | None = None) -> pd.DataFrame:
    """``start`` moved by a ridge correction on ``terms``, as in the screens of the two later forecasts. ``seen``: the terms at hand
    when the forecast is made, if they differ from those learnt from."""
    quarter, target = (start.iloc[:, -1] - start.iloc[:, 0]) / 4, same_day.misses(x, start).to_numpy()
    z, hours, size = terms.fillna(0).clip(-3, 3).to_numpy(), (x["local_hour"] >= first_hour).to_numpy(), np.zeros(len(x))
    at_hand = z if seen is None else seen.fillna(0).clip(-3, 3).to_numpy()
    for past, now in months(x):
        a = z[past & hours]
        size[now & hours] = np.clip(at_hand[now & hours] @ np.linalg.solve(a.T @ a + RIDGE * np.eye(a.shape[1]), a.T @ target[past & hours]), -cap, cap)
    return start.add(size * quarter, axis=0)


def published(x: pd.DataFrame, start: pd.DataFrame, terms: pd.DataFrame, weights: dict[str, float], cap: float, first_hour: int = 0) -> pd.DataFrame:
    """The same with the weights that the live forecasts use."""
    quarter = (start.iloc[:, -1] - start.iloc[:, 0]) / 4
    size = np.clip(terms.fillna(0).clip(-3, 3).to_numpy() @ np.array([weights[c] for c in terms]), -cap, cap)
    return start.add(size * (x["local_hour"] >= first_hour) * quarter, axis=0)


def present(x: pd.DataFrame, base: pd.DataFrame) -> dict[int, dict[str, pd.DataFrame]]:
    """Today's evening and same-day forecasts from their load terms alone: the newer bulletins of old years would be of another kind. Each
    with weights refitted every month and with the published ones, which later years chose; at 06:00 on top of either evening forecast."""
    late = all_cases.load_terms(x, base, evening.MADE_AT)
    at_21, at_6 = {"refitted": corrected(x, base, late, 1.0), "published": published(x, base, late, evening.WEIGHTS, 1.0)}, {}
    for name, start in at_21.items():
        terms = same_day.load_terms(x, start, today.MADE_AT)
        at_6[f"refitted on {name}"] = corrected(x, start, terms, today.CAP, today.MADE_AT)
        at_6[f"published on {name}"] = published(x, start, terms, SAME_DAY_WEIGHTS, today.CAP, today.MADE_AT)
    return {21: at_21, 6: at_6}


# --- a gain for every hour --------------------------------------------------------


def by_day(x: pd.DataFrame, values: pd.Series) -> pd.DataFrame:
    """One row a day, one column an hour. The hour that comes twice in autumn is averaged, the one missing in spring is empty."""
    table = values.groupby([x["local_day"], x["local_hour"]]).mean().unstack()
    return table.reindex(index=pd.date_range(table.index[0], table.index[-1]), columns=range(24))


def known(miss: pd.DataFrame, made_at: int) -> pd.DataFrame:
    """What is known of the 10:00 forecast's misses when day D (a row) is forecast: at 10:00 or 21:00 the day before, or at 06:00
    on the day itself. Load counts as known two hours after its hour starts. A missing miss counts as none."""
    filled, back = miss.fillna(0.0), lambda k, hours: miss.fillna(0.0).shift(k).fillna(0.0).loc[:, hours].add_prefix(f"D-{k}, hour ")
    parts = [filled.loc[:, : made_at - 2].add_prefix("D, hour ")] if made_at == today.MADE_AT else []
    parts.append(back(1, range(24 if made_at == today.MADE_AT else made_at - 1)))
    parts.append(back(2, range(24)))
    parts += [filled.mean(axis=1).shift(k).fillna(0.0).rename(f"D-{k}, mean") for k in range(3, 8)]
    return pd.concat(parts, axis=1)


def gains(z: np.ndarray, target: np.ndarray, weight: np.ndarray, penalty: float) -> np.ndarray:
    """Intercept and one gain for every known miss, for one hour of the day: weighted ridge, the intercept free."""
    a = np.column_stack([np.ones(len(z)), z])
    w = a * weight[:, None]
    pen = penalty * weight.mean() * np.eye(a.shape[1])
    pen[0, 0] = 0.0
    return np.linalg.solve(w.T @ a + pen, w.T @ target)


def with_gap(z: pd.DataFrame, made_at: int, hours: int, carried: bool = False) -> pd.DataFrame:
    """The table of ``known`` when the last hours of load are missing: they count as no miss, or ``carried``, as the miss of the hour before."""
    day, last = "D" if made_at == today.MADE_AT else "D-1", made_at - 2
    return z.assign(**{f"{day}, hour {h}": z[f"{day}, hour {last - hours}"] if carried else 0.0 for h in range(last - hours + 1, last + 1)})


def hourly_gain(x: pd.DataFrame, base: pd.DataFrame, made_at: int, first: str | None = None, before: tuple | None = None, gap: tuple | None = None) -> pd.DataFrame:
    """``base`` moved by all known misses, each with its own gain for each hour forecast. Refitted every month on earlier days.
    Months without a year of earlier days stay as they are. ``before`` holds (known misses, misses, quarters) of other years to learn from as well.
    ``gap`` leaves out the last hours: how many, and "as none", "carried" or "own gains", which are learnt without these hours."""
    quarter = (base.iloc[:, -1] - base.iloc[:, 0]) / 4
    miss, size = by_day(x, same_day.misses(x, base)), by_day(x, quarter)
    z, move, start = known(miss, made_at), pd.DataFrame(np.nan, miss.index, range(24)), pd.Period(first or miss.index[0] + pd.DateOffset(years=1), "M")
    seen = with_gap(z, made_at, gap[0], gap[1] == "carried") if gap else z
    z = seen if gap and gap[1] == "own gains" else z
    for m in pd.period_range(start, miss.index[-1], freq="M"):
        past, now = miss.index < m.start_time - 2 * DAY, (miss.index >= m.start_time) & (miss.index <= m.end_time)
        for h in range(made_at if made_at == today.MADE_AT else 0, 24):
            ok = past & miss[h].notna().to_numpy()
            a, y, w = z[ok].to_numpy(), miss.loc[ok, h].to_numpy(), size.loc[ok, h].to_numpy()
            if before is not None:
                more = before[1][h].notna().to_numpy()
                a, y, w = np.vstack([before[0][more], a]), np.r_[before[1].loc[more, h], y], np.r_[before[2].loc[more, h], w]
            if not len(y):
                continue  # nothing to learn from yet
            g = gains(a, y, w, PENALTY[made_at])
            move.loc[now, h] = np.clip(g[0] + seen[now].to_numpy() @ g[1:], -CAP, CAP)
    place = pd.MultiIndex.from_arrays([x["local_day"], x["local_hour"]])
    shift = pd.Series(move.stack(future_stack=True).reindex(place).to_numpy(), index=x.index).fillna(0.0)
    return base.add(shift * quarter, axis=0)


# --- scores -------------------------------------------------------------------------


def cases(x: pd.DataFrame) -> dict[str, pd.Series]:
    year, top = x["local_day"].dt.year, x["iso_day_max"] >= x.drop_duplicates("local_day")["iso_day_max"].quantile(0.95)
    out = {"all hours": pd.Series(True, index=x.index)} | {str(y): year == y for y in sorted(year.unique())}
    seasons = x["local_day"].dt.month.map(all_cases.SEASONS)
    return out | {s: seasons == s for s in dict.fromkeys(all_cases.SEASONS.values())} | {"5% of days forecast highest": top}


def score(x: pd.DataFrame, new: pd.DataFrame, old: pd.DataFrame, rows: pd.Series) -> dict:
    """The cut in range loss in every case, and the statistic over all hours: weekly savings with the project's factor for weeks that hang together."""
    x = x[rows & ls.usable(x)]
    y = x["load"].to_numpy()
    a, b = ls.pinball(y, new.loc[x.index].to_numpy()), ls.pinball(y, old.loc[x.index].to_numpy())
    week = np.unique((x["local_day"] - pd.Timestamp("2001-01-01")).dt.days // 7, return_inverse=True)[1]
    out = {k: {"hours": int(m.sum()), "loss": [float(b[m].mean()), float(a[m].mean())], "cut": ls.gain(a[m], b[m], x.index[m])} for k, m in ((k, m.to_numpy()) for k, m in cases(x).items())}
    middle = [np.abs(y - q.loc[x.index].iloc[:, ls.MIDDLE]).mean() for q in (old, new)]
    return {"statistic": statistic(np.bincount(week, a), np.bincount(week, b), together=TOGETHER_MILD), "mean error": [float(v) for v in middle], "cases": out}


def without_best_weeks(x: pd.DataFrame, new: pd.DataFrame, old: pd.DataFrame, rows: pd.Series, best: int) -> dict:
    """The cut and the statistic when the weeks with the largest savings are left out."""
    x = x[rows & ls.usable(x)]
    week = np.unique((x["local_day"] - pd.Timestamp("2001-01-01")).dt.days // 7, return_inverse=True)[1]
    a, b = (np.bincount(week, ls.pinball(x["load"].to_numpy(), q.loc[x.index].to_numpy())) for q in (new, old))
    keep = np.argsort(b - a)[: len(a) - best]
    return {"weeks left out": best, "of": len(a), "cut": float(1 - a[keep].sum() / b[keep].sum()), "statistic": statistic(a[keep], b[keep], together=TOGETHER_MILD)}


def passed(result: dict, least: float) -> bool:
    c = result["cases"]
    return result["statistic"] >= BOUNDARY and c["all hours"]["cut"][0] >= least and c["June to August"]["cut"][0] >= 0


def ideas(x: pd.DataFrame, parts: dict[str, pd.DataFrame], first: str) -> dict:
    """Every comparison on the months from ``first`` on. Four of them answer the questions, the others describe."""
    average, weighted = mix(parts, PLAIN), mix(parts, WEIGHTS)
    short = mix(parts | {"weather-driven": parts["weather-driven, short"]}, WEIGHTS)
    rows = x["local_day"] >= pd.Period(first, "M").start_time
    on_day = rows & (x["local_hour"] >= today.MADE_AT)
    loss = lambda q, r: float(ls.pinball(x.loc[r & ls.usable(x), "load"].to_numpy(), q.loc[r & ls.usable(x)].to_numpy()).mean())  # noqa: E731
    best, opponents = {}, {}
    for name, base in (("average", average), ("weighted", weighted)):
        now = present(x, base)
        for t, r in ((21, rows), (6, on_day)):
            losses = opponents[f"{name}, made at {t}:00"] = {k: loss(q, r) for k, q in now[t].items()}
            best[name, t] = now[t][min(losses, key=losses.get)]  # the hardest opponent
    new = {(name, t): hourly_gain(x, base, t) for name, base in (("average", average), ("weighted", weighted)) for t in (10, 21, 6)}
    questions = {
        "weights": score(x, weighted, average, rows),
        "evening": score(x, new["weighted", 21], best["average", 21], rows),
        "same day": score(x, new["weighted", 6], best["average", 6], on_day),
        "memory": score(x, weighted, short, rows),
    }
    others = {
        "gains alone, evening": score(x, new["weighted", 21], best["weighted", 21], rows),  # both on the new weights
        "gains alone, same day": score(x, new["weighted", 6], best["weighted", 6], on_day),
        "weights alone, evening": score(x, best["weighted", 21], best["average", 21], rows),  # both with the present corrections
        "weights alone, same day": score(x, best["weighted", 6], best["average", 6], on_day),
        "weights, with a memory of four years": score(x, short, mix(parts | {"weather-driven": parts["weather-driven, short"]}, PLAIN), rows),
        "weather-driven part alone against the average": score(x, parts["weather-driven"], average, rows),
        "average against the simple rule": score(x, average, parts["simple rule"], rows),
        "hourly gains on the average at 21:00 against the present method": score(x, new["average", 21], best["average", 21], rows),
        "hourly gains on the average at 06:00 against the present method": score(x, new["average", 6], best["average", 6], on_day),
        "hourly gains at 10:00 on top of the weights": score(x, new["weighted", 10], weighted, rows),
        "present method at 21:00 against the forecast of 10:00": score(x, best["average", 21], average, rows),
    }
    return {"questions": questions, "others": others, "losses of the present methods, MW": opponents}


# --- years already seen ---------------------------------------------------------------


def one_recent_month(name: str) -> pd.DataFrame:
    """The weather-driven part for a month of 2024 to 2026 that has learnt from 2008 to 2020 as well as from 2023 on."""
    weather_part.fit_scale = quick_scale
    new, month = pd.read_parquet(four_ideas.SILVER / "load_inputs.parquet"), pd.Period(name, "M")
    x = pd.concat([old_inputs(), new[new["local_day"] >= "2023-02-01"]])
    day, z = x["local_day"], x.drop(columns="load")
    train, now = ls.usable(x) & (day < month.start_time - 2 * DAY), (day >= month.start_time) & (day <= month.end_time)
    return pd.DataFrame(PARTS["weather-driven"](z[train].copy(), x.loc[train, "load"].copy(), z[now].copy()), index=x.index[now], columns=ls.LEVELS)


def todays_years() -> SimpleNamespace:
    """2024 to November 2026 with the present forecasts as they were screened: bulletins count six hours after their start, and all
    weights are refitted every month. 2024 is only learnt from."""
    base, x, _ = four_ideas.load()
    stored = pd.read_parquet(four_ideas.SILVER / "load_parts.parquet")
    parts = {p: stored[[f"{p}|{level}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1).loc[x.index] for p in WEIGHTS}
    runs = all_cases.bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    corrections = evening_fit.candidate() - base  # the two weather corrections of 10:00
    now_21 = base + corrections + all_cases.additions(base, x, runs, used)["C: 21:00, with today's load"]
    now_6 = same_day.forecasts(x, now_21, runs, today.MADE_AT)
    news_21, news_6 = all_cases.weather_terms(x, runs, used, evening.MADE_AT), same_day.weather_terms(x, runs, today.MADE_AT)
    news = {21: (news_21, 1.0, 0), 6: (news_21.join(news_6, rsuffix=", since the evening"), today.CAP, today.MADE_AT)}  # with their cap and first hour
    rows = x["local_day"].dt.year.isin(four_ideas.SCORED)
    return SimpleNamespace(x=x, base=base, parts=parts, weighted=mix(parts, WEIGHTS), corrections=corrections, news=news, now={21: now_21, 6: now_6},
                           rows={10: rows, 21: rows, 6: rows & (x["local_hour"] >= today.MADE_AT)})


def old_misses(weights: dict[str, float], made_at: int) -> tuple:
    """What ``hourly_gain`` needs to learn from 2011 to 2019 as well."""
    earlier = old_parts(DEVELOPED[0], HELD_BACK[1])
    old, start = old_inputs().loc[earlier["linear"].index], mix(earlier, weights)
    miss, size = by_day(old, same_day.misses(old, start)), by_day(old, (start.iloc[:, -1] - start.iloc[:, 0]) / 4)
    return known(miss, made_at).to_numpy(), miss, size


def recent() -> None:
    w = todays_years()
    x, base, parts, weighted, now_21, now_6, rows, on_day = w.x, w.base, w.parts, w.weighted, w.now[21], w.now[6], w.rows[21], w.rows[6]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        longer = pd.concat(pool.map(one_recent_month, [str(m) for m in pd.period_range("2024-01", "2026-11", freq="M")])).loc[x.index]
    new = {}
    for name, start, weights in (("average", base, PLAIN), ("weighted", weighted, WEIGHTS)):
        for t in (21, 6):
            moved = hourly_gain(x, start, t, "2024-01", old_misses(weights, t))
            new[name, t] = corrected(x, moved, *w.news[t]) + w.corrections

    questions = {
        "weights": score(x, weighted, base, rows),
        "evening": score(x, new["weighted", 21], now_21, rows),
        "same day": score(x, new["weighted", 6], now_6, on_day),
        "memory": score(x, mix(parts | {"weather-driven": longer}, WEIGHTS), weighted, rows),
    }
    for r in questions.values():
        c = r["cases"]
        r["carries over"] = all(c[k]["cut"][0] > 0 for k in ("all hours", "2025", "2026"))
    others = {
        "weather-driven part alone against the average": score(x, parts["weather-driven"], base, rows),
        "weather-driven part with old years against the average": score(x, longer, base, rows),
        "hourly gains on the average at 21:00 against the present method": score(x, new["average", 21], now_21, rows),
        "hourly gains on the average at 06:00 against the present method": score(x, new["average", 6], now_6, on_day),
    }
    out = {"questions": questions, "others": others}
    record("2025 and 2026, seen before", out)
    show(out)


def after() -> None:
    """Looked at after the results: where the gains of the evening come from, what the best weeks and a missing hour do, and the 90% ranges."""
    w, earlier = todays_years(), old_parts(DEVELOPED[0], HELD_BACK[1])
    x, old, average, weighted = w.x, old_inputs().loc[earlier["linear"].index], mix(earlier, PLAIN), mix(earlier, WEIGHTS)
    held = old["local_day"] >= pd.Period(HELD_BACK[0], "M").start_time
    on_day, others = held & (old["local_hour"] >= today.MADE_AT), {}

    # 2025 and 2026: the structure or something else?
    both, start = pd.concat([old, x]), pd.concat([average, w.base])
    terms = pd.concat([all_cases.load_terms(old, average, evening.MADE_AT), all_cases.load_terms(x, w.base, evening.MADE_AT)])
    moved = {
        "present terms, from 2024 on": corrected(x, w.base, terms.loc[x.index], 1.0),
        "present terms, from 2011 on": corrected(both, start, terms, 1.0).loc[x.index],
        "hourly gains, from 2024 on": hourly_gain(x, w.base, 21, "2024-01"),
        "hourly gains, from 2011 on": hourly_gain(x, w.base, 21, "2024-01", old_misses(PLAIN, 21)),
    }
    for name, q in moved.items():
        others[f"evening on the average, {name}"] = score(x, corrected(x, q, *w.news[21]) + w.corrections, w.now[21], w.rows[21])
    new = {t: corrected(x, hourly_gain(x, w.weighted, t, "2024-01", old_misses(WEIGHTS, t)), *w.news[t]) + w.corrections for t in (21, 6)}
    recent_gains = corrected(x, hourly_gain(x, w.weighted, 6, "2024-01"), *w.news[6]) + w.corrections
    others["same day, hourly gains from 2024 on"] = score(x, recent_gains, w.now[6], w.rows[6])
    live_21 = published(x, w.base, w.news[21][0].join(all_cases.load_terms(x, w.base, evening.MADE_AT)), evening.WEIGHTS, 1.0) + w.corrections
    since = w.news[6][0].filter(like=", since the evening").rename(columns=lambda c: c.removesuffix(", since the evening"))
    live_6 = published(x, live_21, since.join(same_day.load_terms(x, live_21, today.MADE_AT)), SAME_DAY_WEIGHTS, today.CAP, today.MADE_AT)
    others["evening against the weights in use"] = score(x, new[21], live_21, w.rows[21])
    others["same day against the weights in use"] = score(x, new[6], live_6, w.rows[6])

    # 2015 to 2019: few weeks, missing hours
    now = present(old, average)
    opponent = {21: now[21]["refitted"], 6: now[6]["published on published"]}  # the hardest there
    best = {t: hourly_gain(old, weighted, t) for t in (21, 6)}
    weeks = {name: [without_best_weeks(old, a, b, r, n) for n in (5, 13)] for name, a, b, r in (
        ("weights", weighted, average, held), ("evening", best[21], opponent[21], held), ("same day", best[6], opponent[6], on_day))}
    gaps, by_hour = {}, {}
    for t, rows in ((21, held), (6, on_day)):
        blocks = [(h, rows & old["local_hour"].between(h, h + 5)) for h in range(0 if t == 21 else 6, 24, 6)]
        by_hour[f"made at {t}:00"] = {f"{h}:00 to {h + 5}:59": score(old, best[t], opponent[t], r)["cases"]["all hours"]["cut"] for h, r in blocks}
        for hours in (1, 2):
            short = old.assign(load=old["load"].mask(old["local_hour"].between(t - 1 - hours, t - 2)))
            if t == 21:
                theirs = corrected(old, average, all_cases.load_terms(old, average, 21), 1.0, seen=all_cases.load_terms(short, average, 21))
            else:
                theirs = published(old, now[21]["published"], same_day.load_terms(short, now[21]["published"], 6), SAME_DAY_WEIGHTS, today.CAP, today.MADE_AT)
            for how in ("as none", "carried", "own gains"):
                r = score(old, hourly_gain(old, weighted, t, gap=(hours, how)), theirs, rows)
                gaps[f"made at {t}:00, last {hours} missing, {how}"] = {"statistic": r["statistic"], **{k: r["cases"]["all hours"][k] for k in ("loss", "cut")}}

    share = lambda x, q, r: float(((x["load"] >= q.iloc[:, 0]) & (x["load"] <= q.iloc[:, -1]))[r & ls.usable(x)].mean())  # noqa: E731
    inside = {
        JUDGED: {"average": share(old, average, held), "new weights": share(old, weighted, held), "present evening": share(old, opponent[21], held),
                 "new evening": share(old, best[21], held), "present same day": share(old, opponent[6], on_day), "new same day": share(old, best[6], on_day)},
        "2025 and 2026": {"average": share(x, w.base, w.rows[10]), "new weights": share(x, w.weighted, w.rows[10]), "present evening": share(x, w.now[21], w.rows[21]),
                          "new evening": share(x, new[21], w.rows[21]), "present same day": share(x, w.now[6], w.rows[6]), "new same day": share(x, new[6], w.rows[6])},
    }
    out = {"questions": {}, "others": others, "without the best weeks": weeks, "cut by hour of the day": by_hour, "missing hours": gaps, "share of hours inside the 90% range": inside}
    record("after the results", out)
    show(out)
    print(json.dumps({k: out[k] for k in ("without the best weeks", "cut by hour of the day", "missing hours", "share of hours inside the 90% range")}, indent=1))


def record(name: str, result: dict) -> None:
    old = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    AUDIT.write_text(json.dumps(old | {name: result}, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


def show(result: dict) -> None:
    for group in ("questions", "others"):
        for name, r in result[group].items():
            print(f"{name}   t {r['statistic']:.2f}" + "".join(f"   {k}: {r[k]}" for k in ("passed", "carries over") if k in r))
            print("    " + "  ".join(f"{k} {100 * c['cut'][0]:+.1f} ({100 * c['cut'][1]:.1f} to {100 * c['cut'][2]:.1f})" for k, c in r["cases"].items()))


def on_old_years(name: str, first: str, last: str) -> None:
    """The later forecasts learn from January 2011 on, so their first year is only learnt from."""
    parts = old_parts(DEVELOPED[0], last)
    x = old_inputs().loc[parts["linear"].index]
    out = ideas(x, parts, first)
    if name == JUDGED:
        for question, r in out["questions"].items():
            r["passed"] = passed(r, LEAST[question])
    record(name, out)
    show(out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["fit"] and len(sys.argv) == 4:
        fit(*sys.argv[2:])
    elif sys.argv[1:] == ["develop"]:
        on_old_years("2012 to 2014", "2012-01", DEVELOPED[1])
    elif sys.argv[1:] == ["judge"]:
        if AUDIT.exists() and JUDGED in json.loads(AUDIT.read_text(encoding="utf-8")):
            sys.exit("already judged: the held-back years count once")
        on_old_years(JUDGED, *HELD_BACK)
    elif sys.argv[1:] == ["recent"]:
        recent()
    elif sys.argv[1:] == ["after"]:
        after()
    else:
        sys.exit(__doc__)
