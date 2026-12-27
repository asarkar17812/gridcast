"""Should the width of the range depend on the day? The plan is docs/range_width.md.

    python scripts/range_width.py look    2010 to 2012 only: the first fit, for finding mistakes
    python scripts/range_width.py test    the four rules on 2013 to 2019, scored once
    python scripts/range_width.py today   the rules that passed, with their numbers of 2010 to 2019, on 2024 to November 2026
    python scripts/range_width.py after   looked at after the result: the busiest days by year, and what in rule 4 does the work

Needs scripts/older_years.py; ``today`` and ``after`` need load_check.py for 2024 to 2026 as well. Results go to data/audit/range_width.json:
shares, cuts and losses, none of NYISO's values.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import older_years  # noqa: E402  (first: it keeps the number of threads down)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import minimize, minimize_scalar  # noqa: E402

from all_cases import SEASONS  # noqa: E402
from gridcast import evening, today  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.load_inputs import wet_bulb  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
OUT = bronze.ROOT / "data" / "audit" / "range_width.json"
LOOK, TEST = (2010, 2012), (2013, 2019)
CUTS = {"B below 1.10": (0, 1.10), "B 1.10 to 1.25": (1.10, 1.25), "B 1.25 to 1.40": (1.25, 1.40), "B 1.40 or more": (1.40, np.inf)}
LEVEL = 0.05 / 4  # four rules
HARM = -0.002
C, S, HELD = (-0.5, 1.0), (0.4, 1.2), (0.3, 3.0)  # bounds of c, of s0 and s1, and of the factor itself
RULES = {"1. busy days": "10:00", "2. bulletins disagree": "10:00", "3. recent misses": "10:00", "4. 06:00, busy days": "06:00"}


# --- what is known in advance -------------------------------------------------


def busyness(x: pd.DataFrame) -> pd.Series:
    """B by day: NYISO's highest forecast over the mean of the highest forecasts of the 365 days before."""
    peak = x.groupby("local_day")["iso"].max()
    return peak / peak.rolling("365D", min_periods=300, closed="left").mean()


def busy_term(b: pd.Series) -> pd.Series:
    return ((b - 1.25) / 0.15).clip(0, 2)


def disagreement(first: pd.Series, second: pd.Series) -> pd.Series:
    """d over its usual size, less 1, by day, from two forecasts of the day's mean. Held at 2 or less; 0 where one is missing."""
    apart = (first - second).asfreq("D")
    d = (apart - apart.rolling("21D", min_periods=7, closed="left").mean()).abs()
    return (d / d.rolling("365D", min_periods=60, closed="left").mean() - 1).clip(upper=2).fillna(0)


def bulletin_means(model: str) -> pd.Series:
    """The day's mean of temperature and wet bulb in the 00 UTC bulletins of the day before, over the three stations."""
    parts = [older_years.day_ahead(older_years.mos(model, site), site) for site in older_years.STATIONS]
    b = pd.concat(parts)
    b["value"] = (b["temperature_2m"] + wet_bulb(b["temperature_2m"], b["dew_point_2m"])) / 2
    by_site = b.groupby(["local_day", "site"])["value"].mean().unstack()
    return by_site[by_site.notna().all(axis=1)].mean(axis=1)


def recent(x: pd.DataFrame, f: pd.DataFrame) -> pd.Series:
    """log(r28 / r365) by day, from the forecast's misses up to two days before. Held within 1; 0 without enough days."""
    quarter = (f.iloc[:, -1] - f.iloc[:, 0]) / 4
    size = ((x["load"] - f.iloc[:, ls.MIDDLE]).abs() / quarter).where(ls.usable(x))
    daily = size.groupby(x["local_day"]).mean().asfreq("D")
    r = [daily.rolling(f"{n}D", min_periods=least).mean().shift(2, freq="D") for n, least in ((28, 14), (365, 60))]
    return np.log(r[0] / r[1]).clip(-1, 1).fillna(0)


# --- the forecast of 06:00 ----------------------------------------------------


def same_day(x: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    """The forecast of 10:00 moved by what the evening and same-day forecasts make of the load, without newer bulletins."""

    def miss(q: pd.DataFrame, first: int, last: int) -> pd.Series:
        """By day, as today.mean_miss."""
        u = ((x["load"] - q.iloc[:, ls.MIDDLE]) / ((q.iloc[:, -1] - q.iloc[:, 0]) / 4)).clip(-3, 3).where(ls.usable(x))
        return u[x["local_hour"].between(first, last)].groupby(x["local_day"]).mean()

    def move(q: pd.DataFrame, u: np.ndarray) -> pd.DataFrame:
        return q.add(u * (q.iloc[:, -1] - q.iloc[:, 0]) / 4, axis=0)

    day = x["local_day"]
    before = lambda s: day.map(s.set_axis(s.index + DAY))  # noqa: E731
    late = move(f, evening.shift(x, None, before(miss(f, evening.FIRST_HOUR, evening.LAST_HOUR))))
    now = move(late, today.shift(x, None, day.map(miss(late, 0, today.LAST_KNOWN)), before(miss(late, *today.LATE))))
    return now[x["local_hour"] >= today.MADE_AT]


# --- the factor and its fit ---------------------------------------------------


def scaled(q: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Every level's distance from the middle times ``s``, held within its bounds. The middle stays."""
    middle = q[:, [ls.MIDDLE]]
    return middle + np.clip(s, *HELD)[:, None] * (q - middle)


def loss(y: np.ndarray, q: np.ndarray, s: np.ndarray) -> float:
    return float(ls.pinball(y, scaled(q, s)).sum())


def fit_one(y: np.ndarray, q: np.ndarray, z: np.ndarray) -> float:
    """The c of s = 1 + c z with the lowest range loss."""
    k = z != 0
    if not k.any():
        return 0.0
    y, q, z = y[k], q[k], z[k]
    grid = np.linspace(*C, 16)
    best = grid[np.argmin([loss(y, q, 1 + c * z) for c in grid])]
    step = grid[1] - grid[0]
    found = minimize_scalar(lambda c: loss(y, q, 1 + c * z), bounds=(max(C[0], best - step), min(C[1], best + step)), method="bounded", options={"xatol": 1e-4})
    return float(found.x)


def by_hours(k: np.ndarray, near: float, far: float) -> np.ndarray:
    return near + (far - near) * np.clip(k / today.NEAR, 0, 1)


def fit_three(y: np.ndarray, q: np.ndarray, k: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    """s0, s1 and c of rule 4, from two starting points."""
    runs = [minimize(lambda p: loss(y, q, by_hours(k, p[0], p[1]) + p[2] * b), start, method="Nelder-Mead", bounds=(S, S, C),
                     options={"xatol": 5e-4, "fatol": 0.1, "initial_simplex": np.array([start, *(np.array(start) + 0.15 * np.eye(3))])}) for start in ((0.65, 0.9, 0.0), (1.0, 0.8, 0.2))]
    return tuple(float(v) for v in min(runs, key=lambda r: r.fun).x)


def _month(job) -> tuple[float, ...]:
    kind, *data = job
    return (fit_one(*data),) if kind == "one" else fit_three(*data)


def walk(x: pd.DataFrame, f: pd.DataFrame, terms: np.ndarray, first: pd.Period, half: bool, ahead: bool, pool) -> tuple[pd.DataFrame, dict[str, tuple[float, ...]]]:
    """The factor for every hour of the months from ``first`` on, each month's numbers from the days before it. ``half`` holds c back by N / (N + N0)."""
    y, q, day, good = x["load"].to_numpy(), f.to_numpy(), x["local_day"], ls.usable(x).to_numpy()
    k = (x["local_hour"] - today.MADE_AT).to_numpy(dtype=float)
    months = pd.period_range(first, day.max(), freq="M")
    past = [good & (day < m.start_time - 2 * DAY).to_numpy() for m in months]
    jobs = (("three", y[p], q[p], k[p], terms[p]) if ahead else ("one", y[p], q[p], terms[p]) for p in past)
    fitted = list(pool.map(_month, jobs))
    factor, numbers = np.ones(len(x)), {}
    start = float((terms[good & (day.dt.year <= LOOK[1]).to_numpy()] ** 2).sum())
    for m, p, found in zip(months, past, fitted):
        if half:
            n = float((terms[p] ** 2).sum())
            found = (found[0] * n / (n + start) if n else 0.0,)
        now = (day.dt.to_period("M") == m).to_numpy()
        factor[now] = by_hours(k[now], *found[:2]) + found[2] * terms[now] if ahead else 1 + found[0] * terms[now]
        numbers[str(m)] = tuple(round(v, 4) for v in found)
    return pd.DataFrame(scaled(q, factor), index=f.index, columns=f.columns), numbers


# --- scores -------------------------------------------------------------------


def ratio(top: np.ndarray, bottom: np.ndarray, index: pd.DatetimeIndex, level: float = LEVEL, draws: int = 4000) -> list[float]:
    """Sum over sum with its interval from resampled weeks, Monday to Sunday, as in ``load_score.gain``."""
    local = index.tz_convert(EASTERN).tz_localize(None)
    week = np.unique((local - pd.Timestamp("2020-01-06")).days // 7, return_inverse=True)[1]
    t, b = np.bincount(week, top), np.bincount(week, bottom)
    pick = np.random.default_rng(0).integers(0, len(t), (draws, len(t)))
    low, high = np.quantile(t[pick].sum(1) / b[pick].sum(1), [level / 2, 1 - level / 2])
    return [float(t.sum() / b.sum()), float(low), float(high)]


def cut(new: np.ndarray, old: np.ndarray, index: pd.DatetimeIndex, level: float = LEVEL) -> list[float]:
    r, low, high = ratio(new, old, index, level)
    return [1 - r, 1 - high, 1 - low]


def cases(x: pd.DataFrame, b: pd.Series, halves: dict[str, tuple[int, int]]) -> dict[str, np.ndarray]:
    day, level = x["local_day"], x["local_day"].map(b)
    out = {"all hours": np.ones(len(x), bool)} | {name: day.dt.year.between(*span).to_numpy() for name, span in halves.items()}
    out |= {name: (day.dt.month.map(SEASONS) == name).to_numpy() for name in dict.fromkeys(SEASONS.values())}
    return out | {name: (level.ge(low) & level.lt(high)).to_numpy() for name, (low, high) in CUTS.items()}


HALVES = {"2013 to 2016": (2013, 2016), "2017 to 2019": (2017, 2019)}


def shares(y: np.ndarray, q: np.ndarray) -> dict[str, float]:
    inside = lambda i, j: float(np.mean((y >= q[:, i]) & (y <= q[:, j])))  # noqa: E731
    return {"below 5%": float(np.mean(y < q[:, 0])), "above 95%": float(np.mean(y > q[:, 6])), "inside 50%": inside(2, 4), "inside 80%": inside(1, 5), "inside 90%": inside(0, 6), "below the middle": float(np.mean(y < q[:, 3]))}


def outside(y: np.ndarray, q: np.ndarray, index: pd.DatetimeIndex) -> list[float]:
    return ratio(((y < q[:, 0]) | (y > q[:, 6])).astype(float), np.ones(len(y)), index)


def spells(days: pd.DatetimeIndex) -> int:
    days = pd.DatetimeIndex(sorted(set(days)))
    return int((np.diff(days) > np.timedelta64(2, "D")).sum()) + 1 if len(days) else 0


def table(x: pd.DataFrame, b: pd.Series, old: pd.DataFrame, new: pd.DataFrame, halves: dict) -> dict:
    """Range loss before and after, its cut and what the ranges hold, in every case."""
    rows = x.index[ls.usable(x) & x["local_day"].dt.year.between(min(v[0] for v in halves.values()), max(v[1] for v in halves.values()))]
    z, out = x.loc[rows], {}
    y, a, c = z["load"].to_numpy(), new.loc[rows].to_numpy(), old.loc[rows].to_numpy()
    for name, k in cases(z, b, halves).items():
        one, two = ls.pinball(y[k], a[k]), ls.pinball(y[k], c[k])
        out[name] = {"days": int(z.loc[k, "local_day"].nunique()), "hours": int(k.sum()), "loss": [float(two.mean()), float(one.mean())], "cut": cut(one, two, rows[k]), "cut, 95% interval": cut(one, two, rows[k], 0.05),
                     "before": shares(y[k], c[k]), "after": shares(y[k], a[k]), "outside 90% before": outside(y[k], c[k], rows[k])}
    k = (z["local_day"].map(b) >= 1.25).to_numpy()
    out["B 1.25 or more"] = {"days": int(z.loc[k, "local_day"].nunique()), "before": shares(y[k], c[k]), "after": shares(y[k], a[k])}
    return out


def verdict(rule: str, t: dict) -> dict[str, bool]:
    """The pass mark of the plan, point by point."""
    ten = [n for n in t if n not in ("all hours", "B 1.25 or more")]
    top, off = "B 1.40 or more", lambda n, when: abs(t[n][when]["inside 90%"] - 0.9)
    if rule.startswith("1"):
        out = {"a fault to repair": t[top]["outside 90% before"][1] > 0.10, "cut above zero on the busiest days, overall and in summer": all(t[n]["cut"][0] > 0 for n in (top, "all hours", "June to August")),
               "no case worse than -0.2%": all(t[n]["cut"][0] > HARM for n in ten), "share outside nearer to 10%": all(off(n, "after") < off(n, "before") for n in (top, "B 1.25 or more"))}
    else:
        out = {"above zero in each of the ten cases": all(t[n]["cut"][0] > 0 for n in ten), "interval above zero over all hours": t["all hours"]["cut"][1] > 0, "interval above zero in June to August": t["June to August"]["cut"][1] > 0}
    return {k: bool(v) for k, v in out.items()} | {"passes": bool(all(out.values()))}


# --- the day's peak -----------------------------------------------------------


def peaks(x: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    """One row per whole day: the highest load, the highest middle and the 90% width in its hour, that hour's levels, and the highest value of each level."""
    whole = ls.usable(x).groupby(x["local_day"]).transform("all")
    f, day, y = f[whole], x.loc[whole, "local_day"], x.loc[whole, "load"]
    hour = f.iloc[:, ls.MIDDLE].groupby(day).idxmax()
    here = f.loc[hour.to_numpy()].set_axis(hour.index)
    out = pd.DataFrame({"actual": y.groupby(day).max(), "middle": here.iloc[:, ls.MIDDLE], "width": here.iloc[:, -1] - here.iloc[:, 0]})
    top = f.groupby(day).max()
    return out.join(here.set_axis([f"hour|{v}" for v in ls.LEVELS], axis=1)).join(top.set_axis([f"top|{v}" for v in ls.LEVELS], axis=1))


def peak_ranges(p: pd.DataFrame, first: pd.Period) -> dict[str, pd.DataFrame]:
    """The three ways of the plan, for the days from ``first`` on, with past misses up to two days before each month."""
    miss, month = (p["actual"] - p["middle"]) / p["width"], p.index.to_period("M")
    hour, top = (p[[f"{kind}|{v}" for v in ls.LEVELS]].set_axis(ls.LEVELS, axis=1) for kind in ("hour", "top"))
    moved, own = top.copy(), top.copy()
    for m in pd.period_range(first, p.index.max(), freq="M"):
        past, now = miss[p.index < m.start_time - 2 * DAY], month == m
        moved[now] = top[now].add(past.median() * p.loc[now, "width"], axis=0)
        own[now] = p.loc[now, ["middle"]].to_numpy() + p.loc[now, ["width"]].to_numpy() * past.quantile(ls.LEVELS).to_numpy()
    now = month >= first
    return {"a. the hour with the highest middle": hour[now], "b. highest value of each level, moved": moved[now], "c. past misses of the peak": own[now]}


def peak_table(p: pd.DataFrame, ways: dict[str, pd.DataFrame], b: pd.Series) -> dict:
    first = next(iter(ways.values()))
    y, index = p.loc[first.index, "actual"].to_numpy(), first.index.tz_localize(EASTERN)
    level, a, out = b.reindex(first.index).to_numpy(), ls.pinball(y, first.to_numpy()), {}
    for group, k in {"all days": np.ones(len(y), bool), "June to August": first.index.month.isin([6, 7, 8]), "B 1.25 or more": level >= 1.25, "B 1.40 or more": level >= 1.40}.items():
        out[group] = {"days": int(k.sum())} | {name: {"loss": float(ls.pinball(y[k], q.to_numpy()[k]).mean()), "cut against a": cut(ls.pinball(y[k], q.to_numpy()[k]), a[k], index[k], 0.05), **shares(y[k], q.to_numpy()[k])} for name, q in ways.items()}
    return out


# --- the three steps ----------------------------------------------------------


def old_world(last_year: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, dict[str, pd.Series]]:
    """Inputs and forecasts of the older years up to ``last_year``, B, and the terms of rules 1 to 3 by day."""
    everything = older_years.inputs()
    everything = everything[everything["local_day"].dt.year <= last_year]
    f = older_years.average(older_years.forecasts())
    f = f[f.index.isin(everything.index)]
    b, x = busyness(everything), everything.loc[f.index]
    warm = evening.seasons(x)[0].groupby(x["local_day"]).first()
    apart = disagreement(bulletin_means("GFS"), bulletin_means("NAM"))
    return x, f, b, {"1. busy days": busy_term(b), "2. bulletins disagree": warm * apart.reindex(warm.index).fillna(0), "3. recent misses": recent(x, f)}


def run(x: pd.DataFrame, f: pd.DataFrame, terms: dict[str, pd.Series], first: pd.Period) -> dict[str, tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]]:
    """For each rule: its hours, the forecast before and after, and its numbers by month."""
    hourly = lambda t, z: z["local_day"].map(t).fillna(0).to_numpy(dtype=float)  # noqa: E731
    six = same_day(x, f)
    xs, out = x.loc[six.index], {}
    with ProcessPoolExecutor(older_years.CORES) as pool:
        for rule, made_at in RULES.items():
            if made_at == "10:00":
                out[rule] = (x, f, *walk(x, f, hourly(terms[rule], x), first, True, False, pool))
            else:
                out[rule] = (xs, six, *walk(xs, six, hourly(terms["1. busy days"], xs), first, False, True, pool))
    return out


def whole_fit(x: pd.DataFrame, f: pd.DataFrame, term: np.ndarray, rule: str) -> tuple[float, ...]:
    """A rule's numbers from all usable hours of ``x``, held back as the plan says."""
    k = ls.usable(x).to_numpy()
    y, q = x["load"].to_numpy()[k], f.to_numpy()[k]
    if RULES[rule] == "06:00":
        return fit_three(y, q, (x["local_hour"] - today.MADE_AT).to_numpy(dtype=float)[k], term[k])
    n, n0 = float((term[k] ** 2).sum()), float((term[k & (x["local_day"].dt.year <= LOOK[1]).to_numpy()] ** 2).sum())
    return (fit_one(y, q, term[k]) * n / (n + n0),)


def show(t: dict) -> None:
    for name, r in t.items():
        if "cut" in r:
            print(f"  {name:24s}{r['days']:5d} days  loss {r['loss'][0]:6.2f} -> {r['loss'][1]:6.2f}  cut {r['cut'][0]:+.2%} [{r['cut'][1]:+.2%}, {r['cut'][2]:+.2%}]   inside 50/80/90: "
                  + " ".join(f"{r['before'][c]:.1%}" for c in ("inside 50%", "inside 80%", "inside 90%")) + " -> " + " ".join(f"{r['after'][c]:.1%}" for c in ("inside 50%", "inside 80%", "inside 90%"))
                  + f"   below/above: {r['before']['below 5%']:.1%}/{r['before']['above 95%']:.1%}")


def record(name: str, result: dict) -> None:
    before = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    OUT.write_text(json.dumps(before | {name: result}, indent=1) + "\n", encoding="utf-8", newline="\n")


def look() -> None:
    """2010 to 2012, fitted and scored on the same days: nothing here is evidence."""
    x, f, b, terms = old_world(LOOK[1])
    print("terms:", {k: v[v.index.year >= 2010].describe()[["mean", "min", "max"]].round(3).to_dict() for k, v in terms.items()})
    halves = {"2010 to 2012": LOOK}
    six = same_day(x, f)
    for rule, made_at in RULES.items():
        xs, fs = (x, f) if made_at == "10:00" else (x.loc[six.index], six)
        term = xs["local_day"].map(terms["1. busy days" if made_at == "06:00" else rule]).fillna(0).to_numpy(dtype=float)
        n = whole_fit(xs, fs, term, rule)
        s = 1 + n[0] * term if len(n) == 1 else by_hours((xs["local_hour"] - today.MADE_AT).to_numpy(dtype=float), *n[:2]) + n[2] * term
        print(rule, [round(v, 3) for v in n])
        show(table(xs, b, fs, pd.DataFrame(scaled(fs.to_numpy(), s), index=fs.index, columns=fs.columns), halves))


def test() -> None:
    x, f, b, terms = old_world(TEST[1])
    first, out = pd.Period(f"{TEST[0]}-01", "M"), {"rules": {}}
    results = run(x, f, terms, first)
    for rule, (xs, old, new, numbers) in results.items():
        t = table(xs, b, old, new, HALVES)
        out["rules"][rule] = {"numbers, first and last month": [numbers[min(numbers)], numbers[max(numbers)]], "numbers by month": numbers, "verdict": verdict(rule, t), "cases": t}
        print(f"\n{rule}   numbers {numbers[min(numbers)]} to {numbers[max(numbers)]}   {out['rules'][rule]['verdict']}")
        show(t)
    out["also reported"] = reported(x, f, b, terms, first)
    print(json.dumps(out["also reported"], indent=1))
    record("2013 to 2019", out)


def reported(x: pd.DataFrame, f: pd.DataFrame, b: pd.Series, terms: dict, first: pd.Period) -> dict:
    """What the plan reports beside the rules."""
    good, day, out = ls.usable(x), x["local_day"], {}
    level = day.map(b)
    tails = {}
    for year in range(LOOK[0], TEST[1] + 1):
        for name, low in (("B 1.25 or more", 1.25), ("B 1.40 or more", 1.40)):
            k = good & (day.dt.year == year) & (level >= low)
            days = pd.DatetimeIndex(day[k].unique())
            tails.setdefault(name, {})[str(year)] = {"days": len(days), "spells": spells(days), **shares(x.loc[k, "load"].to_numpy(), f[k].to_numpy())}
    for name, low in (("B 1.25 or more", 1.25), ("B 1.40 or more", 1.40)):
        k = good & (level >= low)
        y, q = x.loc[k, "load"].to_numpy(), f[k].to_numpy()
        tails[name]["2010 to 2019"] = {"days": int(day[k].nunique()), "spells": spells(pd.DatetimeIndex(day[k].unique())), "outside 90%, 95% interval": ratio(((y < q[:, 0]) | (y > q[:, 6])).astype(float), np.ones(len(y)), x.index[k], 0.05), **shares(y, q)}
    out["what the ranges of 10:00 hold on busy days"] = tails
    term, test_years = day.map(terms["1. busy days"]).fillna(0).to_numpy(dtype=float), (day.dt.year >= TEST[0]).to_numpy()
    y, q = x["load"].to_numpy(), f.to_numpy()
    sides, one = np.ones((len(x), 2)), np.ones(len(x))
    for m in pd.period_range(first, day.max(), freq="M"):
        past, now = (good & (day < m.start_time - 2 * DAY)).to_numpy(), (day.dt.to_period("M") == m).to_numpy()
        found = [fit_one(y[past], half_of(q[past], side), term[past]) for side in (0, 1)]
        sides[now] = 1 + np.outer(term[now], found)
        one[now] = 1 + fit_one(y[past], q[past], np.ones(past.sum()))
    middle = q[:, [ls.MIDDLE]]
    both = middle + np.where(np.arange(7) < ls.MIDDLE, sides[:, [0]], sides[:, [1]]).clip(*HELD) * (q - middle)
    k, pick = (good & test_years).to_numpy(), lambda m: ls.pinball(y[m], q[m])  # noqa: E731
    top = k & (level >= 1.40).to_numpy()
    for name, new in (("rule 1 with a factor for each side", both), ("one factor for all days", scaled(q, one))):
        out[name] = {"all hours": cut(ls.pinball(y[k], new[k]), pick(k), x.index[k], 0.05), "B 1.40 or more": cut(ls.pinball(y[top], new[top]), pick(top), x.index[top], 0.05), "after, B 1.40 or more": shares(y[top], new[top])}
    p = peaks(x, f)
    out["the day's peak"] = peak_table(p, peak_ranges(p, first), b)
    return out


def half_of(q: np.ndarray, side: int) -> np.ndarray:
    """The levels of one side only; the others lie on the middle, where the factor does nothing."""
    keep = np.arange(q.shape[1]) < ls.MIDDLE if side == 0 else np.arange(q.shape[1]) > ls.MIDDLE
    return np.where(keep, q, q[:, [ls.MIDDLE]])


def seen_years() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Inputs, the frozen forecasts as saved, and B, for 2024 to November 2026."""
    y = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    g = pd.concat([pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet") for year in (2024, 2025, 2026)]).set_axis(ls.LEVELS, axis=1)
    return y[y["local_day"] >= "2023-02-01"], g, busyness(y)  # the first month has no 28-day history


def busiest_days(x: pd.DataFrame, f: pd.DataFrame, rule: pd.DataFrame, b: pd.Series) -> dict:
    """By year, on days with B of 1.40 or more: what the ranges hold, and which way NYISO's own forecast missed."""
    top, out = ls.usable(x) & (x["local_day"].map(b) >= 1.40), {}
    for year, k in top[top].groupby(x["local_day"].dt.year):
        z = x.loc[k.index]
        y, days = z["load"].to_numpy(), pd.DatetimeIndex(z["local_day"].unique())
        out[str(year)] = {"days": len(days), "spells": spells(days), **shares(y, f.loc[k.index].to_numpy()), "simple rule, inside 90%": shares(y, rule.loc[k.index].to_numpy())["inside 90%"], "NYISO's forecast less load, share of load": float((z["iso"] - y).sum() / y.sum())}
    return out


def against_rule(x: pd.DataFrame, f: pd.DataFrame, rule: pd.DataFrame, b: pd.Series) -> dict:
    """Cut in range loss against the stronger simple rule, with 95% intervals."""
    good, out = ls.usable(x), {}
    for name, k in {"all hours": good, "B 1.40 or more": good & (x["local_day"].map(b) >= 1.40)}.items():
        y = x.loc[k, "load"].to_numpy()
        out[name] = cut(ls.pinball(y, f[k].to_numpy()), ls.pinball(y, rule[k].to_numpy()), x.index[k], 0.05)
    return out


def after() -> None:
    """Describes only. Nothing here was in the plan."""
    x, f, b, terms = old_world(TEST[1])
    rule = older_years.forecasts()[[f"simple rule|{v}" for v in ls.LEVELS]].set_axis(ls.LEVELS, axis=1).loc[x.index]
    y, g, b_now = seen_years()
    now_rule = pd.concat([ls.rolling_forecast(ls.strong_iso, y, year) for year in (2024, 2025, 2026)]).loc[g.index].set_axis(ls.LEVELS, axis=1)
    y = y.loc[g.index]
    out = {"days with B of 1.40 or more, by year": busiest_days(x, f, rule, b) | busiest_days(y, g, now_rule, b_now),
           "against the stronger simple rule": {"2010 to 2019": against_rule(x, f, rule, b), "2024 to November 2026": against_rule(y, g, now_rule, b_now)}}
    six, first = same_day(x, f), pd.Period(f"{TEST[0]}-01", "M")
    xs = x.loc[six.index]
    term = xs["local_day"].map(terms["1. busy days"]).fillna(0).to_numpy(dtype=float)
    with ProcessPoolExecutor(older_years.CORES) as pool:
        four, plain = (walk(xs, six, t, first, False, True, pool)[0] for t in (term, np.zeros(len(xs))))
    k = ls.usable(xs) & (xs["local_day"].dt.year >= TEST[0])
    z, level, old = xs[k], xs.loc[k, "local_day"].map(b), ls.pinball(xs.loc[k, "load"].to_numpy(), six[k].to_numpy())
    with_term, without = (ls.pinball(z["load"].to_numpy(), q[k].to_numpy()) for q in (four, plain))
    top = (level >= 1.40).to_numpy()
    out["rule 4"] = {"without the term for busy days": {"all hours": cut(without, old, z.index, 0.05), "B 1.40 or more": cut(without[top], old[top], z.index[top], 0.05)},
                     "by year": {str(v): float(1 - with_term[t].sum() / old[t].sum()) for v in range(TEST[0], TEST[1] + 1) for t in [(z["local_day"].dt.year == v).to_numpy()]},
                     "March to May, by year": {str(v): float(1 - with_term[t].sum() / old[t].sum()) for v in range(TEST[0], TEST[1] + 1) for t in [((z["local_day"].dt.year == v) & z["local_day"].dt.month.isin([3, 4, 5])).to_numpy()]},
                     "all hours, whole months drawn": by_month(with_term, old, z["local_day"])}
    print(json.dumps(out, indent=1))
    record("looked at after the result", out)


def by_month(new: np.ndarray, old: np.ndarray, day: pd.Series, level: float = LEVEL, draws: int = 4000) -> list[float]:
    """As ``cut``, but draws whole calendar months, which holds more of what belongs together."""
    t = pd.DataFrame({"new": new, "old": old}).groupby(day.dt.to_period("M").to_numpy()).sum().to_numpy()
    s = t[np.random.default_rng(0).integers(0, len(t), (draws, len(t)))].sum(1)
    low, high = np.quantile(1 - s[:, 0] / s[:, 1], [level / 2, 1 - level / 2])
    return [float(1 - t[:, 0].sum() / t[:, 1].sum()), float(low), float(high)]


def now() -> None:
    """Rules that passed, with their numbers of 2010 to 2019, on the years of today."""
    done = json.loads(OUT.read_text(encoding="utf-8"))["2013 to 2019"]["rules"]
    passed = [r for r in done if done[r]["verdict"]["passes"]]
    print("passed:", passed)
    if not passed:
        return
    x, f, _, terms = old_world(TEST[1])
    six = same_day(x, f)
    y, g, b = seen_years()
    y = y.loc[g.index]
    six_now, out = same_day(y, g), {}
    new_terms = {"1. busy days": busy_term(b), "3. recent misses": recent(y, g)}
    for rule in passed:
        if rule.startswith("2"):
            raise SystemExit("rule 2 needs the two bulletins for 2023 to 2026")
        early = RULES[rule] == "06:00"
        name, (xs, fs), (ys, gs) = ("1. busy days" if early else rule), ((x.loc[six.index], six) if early else (x, f)), ((y.loc[six_now.index], six_now) if early else (y, g))
        n = whole_fit(xs, fs, xs["local_day"].map(terms[name]).fillna(0).to_numpy(dtype=float), rule)
        z = ys["local_day"].map(new_terms[name]).fillna(0).to_numpy(dtype=float)
        s = by_hours((ys["local_hour"] - today.MADE_AT).to_numpy(dtype=float), *n[:2]) + n[2] * z if early else 1 + n[0] * z
        new = pd.DataFrame(scaled(gs.to_numpy(), s), index=gs.index, columns=gs.columns)
        out[rule] = {"numbers": [round(v, 4) for v in n], "cases": table(ys, b, gs, new, {str(v): (v, v) for v in (2024, 2025, 2026)})}
        k = (ls.usable(ys) & (ys["iso_day_max"] >= 9000)).to_numpy()
        a, c, load = new.to_numpy()[k], gs.to_numpy()[k], ys["load"].to_numpy()[k]
        out[rule]["9,000 MW or more"] = {"days": int(ys.loc[k, "local_day"].nunique()), "cut": cut(ls.pinball(load, a), ls.pinball(load, c), ys.index[k], 0.05), "before": shares(load, c), "after": shares(load, a)}
        print(rule, out[rule]["numbers"], json.dumps(out[rule]["9,000 MW or more"]))
        show(out[rule]["cases"])
    record("2024 to November 2026", out)


if __name__ == "__main__":
    {"look": look, "test": test, "today": now, "after": after}[sys.argv[1]]()
