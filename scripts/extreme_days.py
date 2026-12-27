"""Better forecasts for days of extreme demand, and ranges that hold on hard days. The plan is docs/extreme_days.md; nothing here runs live.

    python scripts/extreme_days.py learn     the numbers of the correction and of the width rule, from 2010 to 2019
    python scripts/extreme_days.py judge     once: the four questions on 2003 to 2008
    python scripts/extreme_days.py recent    the same on 2024 to November 2026, years seen many times
    python scripts/extreme_days.py after     beside the judgement: June to December 2002, 2006 without the power cut in Queens, the busiest days year by year

Needs scripts/first_years.py and scripts/older_years.py up to their forecasts, the forecasts of scripts/other_methods.py, and for ``recent``
load_check.py for 2024 to 2026. Results go to data/audit/extreme_days.json: shares, cuts and losses, none of NYISO's values.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import older_years  # noqa: E402  (first: it keeps the number of threads down)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import minimize  # noqa: E402

import first_years  # noqa: E402
import holiday_check as old  # noqa: E402
import other_methods as om  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, weather  # noqa: E402
from range_width import busyness  # noqa: E402

DAY = pd.Timedelta(days=1)
AUDIT = bronze.ROOT / "data" / "audit" / "extreme_days.json"
BUSY, BUSIEST = 1.25, 1.40  # B: about 8,000 and 9,000 MW in 2024 to 2026
MEMBERS = ("weather-driven", first_years.NETWORK, first_years.SERIES)  # the mixture: a third each
TOGETHER = om.TOGETHER_MILD  # weeks hang together: standard errors are made 1.3 times as large
BOUND = 2.5
RIDGE, HELD, CAP = 2400.0, 3.0, 1.0  # as in the earlier corrections, but up to a full quarter of the 90% range
FEW_DAYS = 60
SMALL = 0.35  # question 4: a slope below this would lower the squared error by about 4% at most
# 17 to 25 July 2006: part of Queens had no power
QUEENS = (pd.Timestamp("2006-07-17"), pd.Timestamp("2006-07-25"))


# --- what is known at 10:00 on the day before ---------------------------------


def storm_chance(years: range) -> pd.Series:
    """By day: chance of a thunderstorm in percent, mean of LaGuardia and Kennedy and of the two six-hour windows from 14:00 to 02:00 (summer time),
    from the National Weather Service's GFS bulletin of 00 UTC the day before."""
    with old.apart():
        rows = [r for r in bronze.read_manifest("mos") if r["key"].split("/")[0] == "GFS" and r["key"].split("/")[1] in first_years.SITES and int(r["key"][-4:]) in years]
    raw = pd.concat([pd.read_csv(bronze.ROOT / r["path"], usecols=["runtime", "ftime", "t06_1"], dtype={"t06_1": float}).assign(site=r["key"].split("/")[1]) for r in rows])
    run, time = (pd.to_datetime(raw[c], format="mixed") for c in ("runtime", "ftime"))
    lead = (time - run) / pd.Timedelta(hours=1)
    keep = (run.dt.hour == 0) & lead.isin([48, 54]) & raw["t06_1"].between(0, 100)
    f = pd.DataFrame({"day": run.dt.normalize() + DAY, "site": raw["site"], "lead": lead, "chance": raw["t06_1"]})[keep].drop_duplicates(["day", "site", "lead"])
    return f.groupby("day")["chance"].mean()


def storm_term(chance: pd.Series) -> pd.Series:
    return ((chance - 5) / 12).clip(-0.5, 3)


def busy_weight(b: pd.Series) -> pd.Series:
    """0 up to B = 1.10, rising evenly to 1 at 1.25."""
    return ((b - 1.10) / 0.15).clip(0, 1)


def busy_terms(x: pd.DataFrame, b: pd.Series) -> pd.DataFrame:
    """By day: how much warmer than the day before (3 °C is one) and how cloudy (20 points are one) the forecast is, on busy days."""
    g = x.groupby("local_day")
    warmer, cloud = g["blend_tmean"].first() - g["blend_tmean_1"].first(), g["cloud"].mean()
    t = pd.DataFrame({"warmer": (warmer / 3).clip(-HELD, HELD), "cloudier": ((cloud - 40) / 20).clip(-HELD, HELD)}).fillna(0)
    return t.mul(busy_weight(b).reindex(t.index).fillna(0), axis=0)


def disagreement(x: pd.DataFrame, middles: np.ndarray, q: np.ndarray) -> pd.Series:
    """By day: how far the members of the mixture lie apart (standard deviation of their means of the day, in widths of its 90% range),
    over the mean of that in the 365 days before, less 1. Held within -1 and 3; 0 without 60 earlier days."""
    day = x["local_day"].to_numpy()
    by = pd.DataFrame(np.column_stack([middles, q[:, -1] - q[:, 0]])).groupby(day).mean()
    apart = by.iloc[:, :-1].std(axis=1, ddof=0) / by.iloc[:, -1]
    usual = apart.rolling("365D", min_periods=FEW_DAYS, closed="left").mean()
    return (apart / usual - 1).clip(-1, 3).fillna(0)


# --- the correction for busy days ---------------------------------------------


def quarters(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    """The miss of the middle in quarters of the 90% range, held within 3."""
    return np.clip((y - q[:, ls.MIDDLE]) / ((q[:, -1] - q[:, 0]) / 4), -HELD, HELD)


def fit_correction(x: pd.DataFrame, q: np.ndarray, terms: pd.DataFrame) -> dict[str, float]:
    z, u = terms.reindex(x["local_day"]).to_numpy(), quarters(x["load"].to_numpy(), q)
    return dict(zip(terms, np.linalg.solve(z.T @ z + RIDGE * np.eye(z.shape[1]), z.T @ u).tolist()))


def shift_of(terms: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    return sum(terms[k] * v for k, v in weights.items()).clip(-CAP, CAP)


def moved(q: np.ndarray, u: np.ndarray) -> np.ndarray:
    return q + (u * (q[:, -1] - q[:, 0]) / 4)[:, None]


# --- the width of the mixture's range -----------------------------------------


def scaled(q: np.ndarray, s: np.ndarray) -> np.ndarray:
    middle = q[:, [ls.MIDDLE]]
    return middle + s[:, None] * (q - middle)


def width_terms(x: pd.DataFrame, middles: np.ndarray, q: np.ndarray, chance: pd.Series) -> pd.DataFrame:
    apart = disagreement(x, middles, q)
    return pd.DataFrame({"disagreement": apart, "storms": storm_term(chance).reindex(apart.index).fillna(0)})


def factor(terms: pd.DataFrame, numbers: dict[str, float]) -> pd.Series:
    return np.exp(numbers["constant"] + sum(terms[k] * v for k, v in numbers.items() if k != "constant")).clip(0.5, 2)


def fit_width(x: pd.DataFrame, q: np.ndarray, terms: pd.DataFrame) -> dict[str, float]:
    """The numbers with the lowest range loss."""
    y, z = x["load"].to_numpy(), terms.reindex(x["local_day"]).to_numpy()
    loss = lambda p: ls.pinball(y, scaled(q, np.exp(p[0] + z @ p[1:]))).mean()  # noqa: E731
    r = minimize(loss, np.zeros(1 + z.shape[1]), method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-6, "initial_simplex": np.vstack([np.zeros(1 + z.shape[1]), 0.1 * np.eye(1 + z.shape[1])])})
    return dict(zip(["constant", *terms], r.x.tolist()))


# --- can the direction be foreseen from earlier busy days? --------------------


def day_miss(x: pd.DataFrame, middle: np.ndarray) -> pd.Series:
    """Percent by which the day's load is above the forecast."""
    by = pd.DataFrame({"load": x["load"].to_numpy(), "middle": middle}).groupby(x["local_day"].to_numpy()).mean()
    return 100 * np.log(by["load"] / by["middle"])


def last_busy(miss: pd.Series, b: pd.Series, number: int = 3, reach: int = 60) -> pd.DataFrame:
    """For each busy day its miss and the mean miss of the last three busy days that are known at 10:00 the day before, at most 60 days back."""
    busy = miss[b.reindex(miss.index) >= BUSY]
    rows = []
    for d, own in busy.items():
        before = busy[(busy.index <= d - 2 * DAY) & (busy.index >= d - reach * DAY)].iloc[-number:]
        if len(before):
            rows.append((d, own, before.mean()))
    return pd.DataFrame(rows, columns=["day", "miss", "before"]).set_index("day")


def alike(miss: pd.Series, b: pd.Series, first: int, last: int) -> dict:
    """Correlation between the misses of two busy days that lie ``first`` to ``last`` days apart."""
    v = miss[b.reindex(miss.index) >= BUSY]
    apart = (v.index.to_numpy()[None] - v.index.to_numpy()[:, None]) / np.timedelta64(1, "D")
    i, j = np.nonzero((apart >= first) & (apart <= last))
    e = v.to_numpy() - v.mean()
    return {"pairs": len(i), "correlation": float((e[i] * e[j]).mean() / (e**2).mean())}


# --- scores -------------------------------------------------------------------


def week_of(days: pd.DatetimeIndex) -> np.ndarray:
    return days.to_period("W-SUN").asi8


def slope(miss: np.ndarray, term: np.ndarray, days: pd.DatetimeIndex, free: bool = False) -> dict:
    """Least squares through the origin (or with a free level) of a day's miss on a term, one row a day. The standard error adds up weeks and is made 1.3 times as large."""
    if free:
        miss, term = miss - miss.mean(), term - term.mean()
    square = (term**2).sum()
    b = (term * miss).sum() / square
    week = np.unique(week_of(days), return_inverse=True)[1]
    error = TOGETHER * np.sqrt((np.bincount(week, term * (miss - b * term)) ** 2).sum()) / square
    return {"days": len(miss), "weeks": int(week.max() + 1), "slope": float(b), "interval": [float(b - 1.96 * error), float(b + 1.96 * error)], "statistic": float(b / error)}


def score(x: pd.DataFrame, new: np.ndarray, base: np.ndarray, rows: np.ndarray) -> dict:
    s = om.against(x, new, base, rows)
    y = x["load"].to_numpy()[rows]
    out = {"days": int(x["local_day"][rows].nunique()), **{k: s[k] for k in ("hours", "loss", "cut", "statistic", "mean error", "mean error cut", "inside 90%")}}
    return out | {"below and above": [[float(np.mean(y < q[rows][:, 0])), float(np.mean(y > q[rows][:, -1]))] for q in (base, new)]}


def groups(x: pd.DataFrame, b: pd.Series, alone: pd.Timestamp | None = None) -> dict[str, np.ndarray]:
    v, day = x["local_day"].map(b), x["local_day"]
    out = {"all days": np.ones(len(x), bool), "B below 1.10": v < 1.10, "B 1.10 to 1.25": (v >= 1.10) & (v < BUSY), "B of 1.25 or more": v >= BUSY, "B of 1.40 or more": v >= BUSIEST, "June to August": day.dt.month.isin([6, 7, 8])}
    if alone is not None:
        out |= {"B of 1.25 or more, city alone": (v >= BUSY) & (day >= alone), "city alone": day >= alone}
    out |= {f"B of 1.25 or more, {y}": (v >= BUSY) & (day.dt.year == y) for y in sorted(day.dt.year.unique())}
    return {k: np.asarray(r) for k, r in out.items()}


def fifths(x: pd.DataFrame, s: pd.Series, rules: dict[str, np.ndarray]) -> dict:
    """Share of hours inside the 90% range on the fifth of days that the rule narrows most, and so on up to the fifth that it widens most."""
    place = pd.Series(np.minimum((s.rank(method="first") - 1) * 5 // len(s), 4), s.index)
    at, y = x["local_day"].map(place).to_numpy(), x["load"].to_numpy()
    inside = {name: (y >= q[:, 0]) & (y <= q[:, -1]) for name, q in rules.items()}
    return {name: [float(v[at == k].mean()) for k in range(5)] for name, v in inside.items()}


def kept() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}


def keep(part: str, value: dict) -> None:
    tidy = lambda v: {str(k): tidy(u) for k, u in v.items()} if isinstance(v, dict) else [tidy(u) for u in v] if isinstance(v, (list, tuple)) else round(float(v), 5) if isinstance(v, (float, np.floating)) else v.item() if isinstance(v, np.generic) else v  # noqa: E731
    text = json.dumps(kept() | {part: tidy(value)}, indent=1)
    AUDIT.write_text(re.sub(r"\[[^\[\]{}]*\]", lambda m: " ".join(m[0].split()), text) + "\n", encoding="utf-8", newline="\n")


# --- the years ----------------------------------------------------------------


class Years:
    """Inputs, load, busyness, Gridcast's average, the simple rule and, on the days that have it, the mixture. ``own`` holds the middles of Gridcast's three parts."""

    def __init__(self, table: pd.DataFrame, whole: pd.Series, average: pd.DataFrame, simple: pd.DataFrame, members: dict[str, pd.DataFrame], own: pd.DataFrame, chance: pd.Series, first: str, last: str):
        self.b = busyness(table)
        since = table["local_day"].loc[average.index.min()]
        rows = table.index[whole & ls.usable(table) & table["local_day"].between(since, last)]
        if not rows.isin(average.index).all():
            raise SystemExit("an hour has no forecast")
        self.x, self.q, self.simple = table.loc[rows], average.loc[rows].to_numpy(), simple.loc[rows].to_numpy()
        self.known = np.logical_and.reduce([rows.isin(f.index) for f in members.values()])
        both = rows[self.known]
        self.z, self.average = table.loc[both], self.q[self.known]
        parts = [f.loc[both].to_numpy() for f in members.values()]
        self.mixture, self.middles, self.parts = np.mean(parts, axis=0), np.column_stack([p[:, ls.MIDDLE] for p in parts]), dict(zip(members, parts))
        # what a rule knows of the past may lie before the first year judged
        self.terms, self.own_terms = (width_terms(self.z, m, q, chance) for m, q in ((self.middles, self.mixture), (own.loc[both].to_numpy(), self.average)))
        self._cut(pd.Timestamp(first))

    def _cut(self, first: pd.Timestamp) -> None:
        """Keep the days from ``first`` on."""
        x, z = (self.x["local_day"] >= first).to_numpy(), (self.z["local_day"] >= first).to_numpy()
        self.x, self.q, self.simple = self.x[x], self.q[x], self.simple[x]
        self.z, self.average, self.mixture, self.middles = self.z[z], self.average[z], self.mixture[z], self.middles[z]
        self.parts = {k: v[z] for k, v in self.parts.items()}
        self.terms, self.own_terms = self.terms[self.terms.index >= first], self.own_terms[self.own_terms.index >= first]

    def without(self, days: tuple[pd.Timestamp, pd.Timestamp]) -> "Years":
        """The same years with some days left out."""
        out = copy.copy(self)
        x, z = (~t["local_day"].between(*days).to_numpy() for t in (self.x, self.z))
        out.x, out.q, out.simple = self.x[x], self.q[x], self.simple[x]
        out.z, out.average, out.mixture, out.middles = self.z[z], self.average[z], self.mixture[z], self.middles[z]
        out.terms, out.own_terms = (t[~((t.index >= days[0]) & (t.index <= days[1]))] for t in (self.terms, self.own_terms))
        return out


def _monthly(folder: Path, name: str) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(p) for p in sorted(folder.glob(f"{name}-*.parquet"))])


def _part(table: pd.DataFrame, name: str) -> pd.DataFrame:
    return table[[f"{name}|{level}" for level in ls.LEVELS]]


def _middles(table: pd.DataFrame) -> pd.DataFrame:
    return table[[f"{n}|{ls.LEVELS[ls.MIDDLE]}" for n in om.PARTS]]


def first(start: str = "2003-01-01") -> Years:
    made = first_years.forecasts()
    members = {MEMBERS[0]: _part(made, MEMBERS[0])} | {n: _monthly(first_years.OTHERS, n) for n in MEMBERS[1:]}
    table = first_years.inputs()
    whole = first_years.whole(table)
    wanted = table.index[whole & (table["local_day"] >= first_years.FIRST.start_time)]
    if not all(wanted.isin(m.index).all() for m in members.values()):
        raise SystemExit("a method of the mixture is not finished: run first_years.py others")
    return Years(table, whole, older_years.average(made), _part(made, "simple rule"), members, _middles(made), storm_chance(first_years.YEARS), start, first_years.END)


def older() -> Years:
    made, home = older_years.forecasts(), om.HOME / "old"
    members = {MEMBERS[0]: _part(made, MEMBERS[0])} | {n: _monthly(home, n) for n in MEMBERS[1:]}
    table = older_years.inputs()
    return Years(table, older_years.whole(table), older_years.average(made), _part(made, "simple rule"), members, _middles(made), storm_chance(range(2008, 2020)), "2010-01-01", older_years.END)


def today() -> Years:
    table = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    average = pd.concat([pd.read_parquet(bronze.SILVER / f"load_model_{y}.parquet") for y in (2024, 2025, 2026)])
    members = {n: _monthly(om.HOME / "recent", n) for n in MEMBERS}
    own = pd.concat([_monthly(om.HOME / "recent", n)[str(ls.LEVELS[ls.MIDDLE])] for n in om.PARTS], axis=1)
    whole = table["iso"].notna().groupby(table["local_day"]).transform("all")
    simple = pd.concat([ls.rolling_forecast(ls.strong_iso, table[table["local_day"] >= "2023-02-01"], y) for y in (2024, 2025, 2026)])
    return Years(table, whole, average, simple, members, own, storm_chance(range(2023, 2027)), "2024-01-01", "2026-11-30")


def download() -> None:
    """The weather bulletins of 2023 to 2026 at the two airports."""
    with old.apart():
        for site in first_years.SITES:
            for year in range(2023, 2027):
                key = f"GFS/{site}/{year}"
                if not bronze.latest("mos", key):
                    query = {"station": older_years.STATIONS[site], "model": "GFS", "sts": f"{year - 1}-12-30T00:00Z", "ets": f"{year + 1}-01-01T00:00Z", "format": "csv"}
                    bronze.store("mos", key, ".csv", bronze.get(f"{weather.IEM}/mos.py", query))


# --- the four questions -------------------------------------------------------


def learn() -> None:
    if "2003 to 2008" in kept():
        raise SystemExit("the numbers are fixed once 2003 to 2008 has been judged")
    a = older()
    terms = busy_terms(a.x, a.b)
    correction = fit_correction(a.x, a.q, terms)
    width, constant = fit_width(a.z, a.mixture, a.terms), fit_width(a.z, a.mixture, a.terms[[]])
    own = fit_width(a.z, a.average, a.own_terms)
    round_ = lambda d: {k: round(v, 3) for k, v in d.items()}  # noqa: E731
    keep("numbers", {"correction": round_(correction), "width": round_(width), "constant width": round_(constant), "width of Gridcast's own range": round_(own), "days": [int(a.x["local_day"].nunique()), int(a.z["local_day"].nunique())]})
    keep("2010 to 2019, which chose them", ask(a))
    show("2010 to 2019, which chose them")


def ask(a: Years, alone: pd.Timestamp | None = None) -> dict:
    n = kept()["numbers"]
    # 1. the mixture
    out = {"1. mixture": {k: score(a.z, a.mixture, a.average, r) for k, r in groups(a.z, a.b, alone).items() if r.any()}}
    # 2. the correction for busy days, on Gridcast's average
    terms = busy_terms(a.x, a.b)
    s = shift_of(terms, n["correction"])
    new = moved(a.q, s.reindex(a.x["local_day"]).to_numpy())
    by = pd.Series(quarters(a.x["load"].to_numpy(), a.q)).groupby(a.x["local_day"].to_numpy()).mean()
    busy = by.index[a.b.reindex(by.index) >= BUSY]
    out["2. correction"] = {"slope": slope(by[busy].to_numpy(), s[busy].to_numpy(), busy)} | {k: score(a.x, new, a.q, r) for k, r in groups(a.x, a.b, alone).items() if r.any() and k != "B below 1.10"}
    # 3. the width of the mixture's range
    f = factor(a.terms, n["width"])
    wide, same = scaled(a.mixture, f.reindex(a.z["local_day"]).to_numpy()), scaled(a.mixture, np.full(len(a.z), np.exp(n["constant width"]["constant"])))
    cases = groups(a.z, a.b, alone)
    out["3. width"] = {
        "against the mixture": {k: score(a.z, wide, a.mixture, r) for k, r in cases.items() if r.any()},
        "against one factor for all days": {k: score(a.z, wide, same, r) for k, r in cases.items() if r.any()},
        "inside 90%, fifths of days from narrowed to widened": fifths(a.z, f, {"mixture": a.mixture, "one factor": same, "rule": wide, "Gridcast": a.average}),
        "mean factor in each fifth": [float(v.mean()) for v in np.array_split(np.sort(f.to_numpy()), 5)],
    }
    g = factor(a.own_terms, n["width of Gridcast's own range"])
    own = scaled(a.average, g.reindex(a.z["local_day"]).to_numpy())
    out["3. width"]["side line: the same on Gridcast's own range"] = {k: score(a.z, own, a.average, r) for k, r in cases.items() if r.any()} | {"inside 90%, fifths": fifths(a.z, g, {"Gridcast": a.average, "rule": own})}
    out["1 and 3 together, against Gridcast"] = {k: score(a.z, wide, a.average, r) for k, r in cases.items() if r.any()}
    return out


def foresee(a: Years) -> dict:
    """Question 4: does the miss on earlier busy days say anything about the next one?"""
    middles = {"NYISO": (a.x, a.x["iso"].to_numpy()), "simple rule": (a.x, a.simple[:, ls.MIDDLE]), "Gridcast": (a.x, a.q[:, ls.MIDDLE]), "mixture": (a.z, a.mixture[:, ls.MIDDLE])}
    out = {}
    for name, (x, m) in middles.items():
        miss = day_miss(x, m)
        t = last_busy(miss, a.b)
        out[name] = {"on the mean miss of the last three": slope(t["miss"].to_numpy(), t["before"].to_numpy(), t.index, free=True),
                     "spread of a day's miss, %": float(t["miss"].std()), "spread of the mean of three, %": float(t["before"].std()),
                     "misses alike": {label: alike(miss, a.b, *span) for label, span in {"next day": (1, 1), "2 to 5 days apart": (2, 5), "6 to 60 days apart": (6, 60)}.items()}}
    return out


def rule(out: dict, foreseen: dict) -> dict:
    """The marks of docs/extreme_days.md."""
    one, two, three = out["1. mixture"], out["2. correction"], out["3. width"]
    b, c, city = "B of 1.25 or more", "B of 1.40 or more", "B of 1.25 or more, city alone"
    m, k = three["against the mixture"]["all days"], three["against one factor for all days"]["all days"]
    parts = three["inside 90%, fifths of days from narrowed to widened"]
    off = lambda v: max(abs(u - 0.9) for u in v)  # noqa: E731
    marks = {
        "1. mixture": {"cut of 1% and statistic of 2.5": one[b]["cut"][0] >= 0.01 and one[b]["statistic"] >= BOUND, "above zero at B of 1.40 or more": one[c]["cut"][0] > 0, "above zero for the city alone": one[city]["cut"][0] > 0},
        "2. correction": {"statistic of the slope 2.5": two["slope"]["statistic"] >= BOUND, "cut of 1%": two[b]["cut"][0] >= 0.01, "above zero at B of 1.40 or more": two[c]["cut"][0] > 0, "above zero for the city alone": two[city]["cut"][0] > 0},
        "3. width": {"statistic of 2.5": m["statistic"] >= BOUND, "better than one factor": k["cut"][0] > 0, "shares nearer to 90%": off(parts["rule"]) < off(parts["one factor"]), "no harm at B of 1.25 or more": three["against the mixture"][b]["cut"][0] >= 0,
                     "above zero for the city alone": three["against the mixture"]["city alone"]["cut"][0] > 0},
    }
    out = {q: v | {"passes": all(v.values())} for q, v in marks.items()}
    return out | {"4. foreseen": verdict(foreseen["Gridcast"]["on the mean miss of the last three"])}


def verdict(s: dict) -> str:
    return "can be foreseen" if abs(s["statistic"]) >= BOUND else "too little to matter" if s["interval"][1] < SMALL else "undecided"


def judge() -> None:
    if "2003 to 2008" in kept():
        raise SystemExit("2003 to 2008 has been judged, and that is done once")
    a = first()
    out, seen = ask(a, first_years.ALONE), foresee(a)
    keep("2003 to 2008", out | {"4. foreseen": seen, "rule": rule(out, seen)})
    show("2003 to 2008")
    print(json.dumps(kept()["2003 to 2008"]["rule"], indent=1))


def recent() -> None:
    a = today()
    keep("2024 to November 2026", ask(a) | {"4. foreseen": foresee(a)})
    show("2024 to November 2026")


def after() -> None:
    if "2003 to 2008" not in kept():
        raise SystemExit("judge first")
    early, a = first("2002-06-01"), first()
    early = early.without((pd.Timestamp("2003-01-01"), pd.Timestamp(first_years.END)))
    keep("June to December 2002", ask(early))
    without = a.without(QUEENS)
    keep("2003 to 2008 without the power cut in Queens", ask(without, first_years.ALONE) | {"4. foreseen": foresee(without)})
    simple = a.simple[a.x.index.isin(a.z.index)]
    rows = groups(a.z, a.b)
    keep("2003 to 2008, one by one", {k: {"Gridcast against the simple rule": score(a.z, a.average, simple, rows[k]), "mixture against the simple rule": score(a.z, a.mixture, simple, rows[k])}
                                      | {f"{n} against Gridcast": score(a.z, q, a.average, rows[k]) for n, q in a.parts.items()} for k in ("all days", "B of 1.25 or more", "B of 1.40 or more")})
    eras = {"2003 to 2008": a, "2010 to 2019": older(), "2024 to 2026": today()}
    keep("busiest days", busiest(eras))
    keep("rivals", {k: rivals(v) for k, v in eras.items()})
    keep("ranges on hard days", {k: hard_days(v) for k, v in eras.items()})
    for part in ("June to December 2002", "2003 to 2008 without the power cut in Queens"):
        print(f"\n===== {part}")
        show(part)


def rivals(a: Years) -> dict:
    """The mixture against stronger rivals than Gridcast's average, and smaller mixtures, on busy days."""
    weather_driven, _, series = a.parts.values()
    half = lambda q: (a.average + q) / 2  # noqa: E731
    v, day = a.z["local_day"].map(a.b), a.z["local_day"]
    pairs = {"mixture against the weather-driven part": (a.mixture, weather_driven), "mixture against half Gridcast, half weather-driven": (a.mixture, half(weather_driven)),
             "half Gridcast, half pretrained against Gridcast": (half(series), a.average), "mixture against half Gridcast, half pretrained": (a.mixture, half(series))}
    out = {k: {"all days": score(a.z, new, base, np.ones(len(a.z), bool)), "B of 1.25 or more": score(a.z, new, base, (v >= BUSY).to_numpy())} for k, (new, base) in pairs.items()}
    if day.min().year < 2005:
        early = (day < first_years.ALONE) & (v >= BUSY)
        out["mixture against Gridcast"] = {"B of 1.25 or more, before 31 January 2005": score(a.z, a.mixture, a.average, early.to_numpy()),
                                           "B of 1.40 or more, without 2005": score(a.z, a.mixture, a.average, ((v >= BUSIEST) & (day.dt.year != 2005)).to_numpy())}
    return out


def hard_days(a: Years) -> dict:
    """Shares of hours inside the 50, 80 and 90% ranges on several kinds of hard days, with the interval of the last one from whole weeks."""
    v, day, hour = a.z["local_day"].map(a.b), a.z["local_day"], a.z["local_hour"]
    kinds = {"all days": v > 0, "B of 1.25 or more": v >= BUSY, "B of 1.40 or more": v >= BUSIEST, "B of 1.25 or more, 18:00 to 24:00": (v >= BUSY) & (hour >= 18), "chance of a thunderstorm 17% or more": day.map(a.terms["storms"]) >= 1,
             "members at least twice as far apart as usual": day.map(a.terms["disagreement"]) >= 1}
    wide = scaled(a.mixture, factor(a.terms, kept()["numbers"]["width"]).reindex(day).to_numpy())
    y, week, out = a.z["load"].to_numpy(), week_of(pd.DatetimeIndex(day)), {}
    for kind, rows in kinds.items():
        k = rows.to_numpy()
        out[kind] = {"days": int(day[k].nunique())}
        for name, q in {"Gridcast": a.average, "mixture": a.mixture, "mixture with the width rule": wide}.items():
            inside = [(y[k] >= q[k][:, i]) & (y[k] <= q[k][:, -1 - i]) for i in (2, 1, 0)]
            by = pd.DataFrame({"in": inside[2], "all": 1}).groupby(week[k]).sum().to_numpy()
            draws = by[np.random.default_rng(0).integers(0, len(by), (4000, len(by)))].sum(axis=1)
            out[kind][name] = {"inside 50, 80, 90%": [float(i.mean()) for i in inside], "interval of the last": np.quantile(draws[:, 0] / draws[:, 1], [0.025, 0.975]).tolist(), "below, above": [float((y[k] < q[k][:, 0]).mean()), float((y[k] > q[k][:, -1]).mean())]}
    return out


def busiest(eras: dict[str, Years]) -> dict:
    """The days with B of 1.40 or more: each year's share inside, below and above the 90% range, and the mixture against Gridcast on all of them together."""
    out = {"years": {}, "together": {}}
    for a in eras.values():
        for x, rules in ((a.x, {"Gridcast": a.q}), (a.z, {"mixture": a.mixture})):
            top = (x["local_day"].map(a.b) >= BUSIEST).to_numpy()
            for year in sorted(x["local_day"][top].dt.year.unique()):
                rows = top & (x["local_day"].dt.year == year).to_numpy()
                y, days = x["load"].to_numpy()[rows], x["local_day"][rows]
                for name, q in rules.items():
                    v = q[rows]
                    out["years"].setdefault(str(year), {})[name] = {
                        "days": int(days.nunique()), "inside": float(((y >= v[:, 0]) & (y <= v[:, -1])).mean()), "below": float((y < v[:, 0]).mean()), "above": float((y > v[:, -1]).mean()),
                        "load against the middle, %": float(day_miss(x[rows], v[:, ls.MIDDLE]).mean())}
    for label, floor in (("B of 1.25 or more", BUSY), ("B of 1.40 or more", BUSIEST)):
        parts = [(a.z[["local_day", "load"]], a.mixture, a.average, (a.z["local_day"].map(a.b) >= floor).to_numpy()) for a in eras.values()]
        x, new, base, rows = pd.concat([p[0] for p in parts]), *(np.concatenate([p[i] for p in parts]) for i in (1, 2, 3))
        s = score(x, new, base, rows)
        out["together"][label] = s | {"days for a statistic of 2.5": s["days"] * (BOUND / s["statistic"]) ** 2}
    return out


def show(part: str) -> None:
    pct = lambda v: f"{100 * v[0]:6.2f}% ({100 * v[1]:.2f} to {100 * v[2]:.2f})"  # noqa: E731

    def table(name: str, t: dict) -> None:
        print(f"\n{name}")
        for k, v in t.items():
            if isinstance(v, dict) and "cut" in v:
                print(f"  {k:32s}{v['days']:5d} days  loss {v['loss'][0]:6.2f} to {v['loss'][1]:6.2f}  cut {pct(v['cut'])}  statistic {v['statistic']:5.1f}  mean error cut {pct(v['mean error cut'])}  inside {100 * v['inside 90%'][0]:.1f} to {100 * v['inside 90%'][1]:.1f}%")

    out = kept()[part]
    table("1. mixture", out["1. mixture"])
    print("\n2. slope", out["2. correction"]["slope"])
    table("2. correction", out["2. correction"])
    for k in ("against the mixture", "against one factor for all days", "side line: the same on Gridcast's own range"):
        table(f"3. width, {k}", out["3. width"][k])
    print({k: v for k, v in out["3. width"].items() if not k.startswith("against")})
    table("1 and 3 together, against Gridcast", out["1 and 3 together, against Gridcast"])
    if "4. foreseen" in out:
        print("\n4.", json.dumps(out["4. foreseen"], indent=1))


if __name__ == "__main__":
    {"download": download, "learn": learn, "judge": judge, "recent": recent, "after": after}[sys.argv[1]]()
