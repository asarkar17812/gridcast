"""How much of Gridcast's gain comes from each of its parts? For docs/what_each_part_adds.md. It describes the forecasts as they are and changes none.

    python scripts/what_each_part_adds.py fit recent    the forecast of 10:00 with every combination of inputs hidden, 2025 to November 2026 (20 minutes)
    python scripts/what_each_part_adds.py fit old       the same on 2015 to 2019 (an hour)
    python scripts/what_each_part_adds.py ten recent    what each step and each input adds at 10:00; then: ten old
    python scripts/what_each_part_adds.py later         what each part of the evening and the same-day forecast adds
    python scripts/what_each_part_adds.py side recent   how much two choices about hiding matter; then: side old (both fit a little more)

``recent`` needs build_load_inputs.py and load_check.py. ``old`` needs scripts/older_years.py download. ``later`` needs what
scripts/evening_hourly.py needs. Results go to data/audit/what_each_part_adds.json: losses and gains in MW and as shares
(0.05 is 5%), none of NYISO's values.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from functools import lru_cache, partial  # noqa: E402
from itertools import combinations  # noqa: E402
from math import factorial  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import older_years  # noqa: E402
import structure  # noqa: E402
from gridcast import load_models  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.load_models import trees  # noqa: E402
from gridcast.load_models import weather as weather_part  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
HOME = bronze.ROOT / "data" / "research" / "what_each_part_adds"
AUDIT = bronze.ROOT / "data" / "audit" / "what_each_part_adds.json"
MONTHS = {"recent": ("2025-01", "2026-11"), "old": ("2015-01", "2019-12")}
CORES, DRAWS = 4, 4000
SUMMER = [6, 7, 8]
MODELS = {**load_models.PARTS, "boosted trees": partial(trees.fit_predict, cfg={"threads": 1})}  # one thread or four: the same forecast


# --- hiding inputs ------------------------------------------------------------

PAST, NEWEST, WEATHER, CALENDAR, OTHER = INPUTS = ("past misses", "newest load", "weather forecasts", "calendar", "NYISO's other forecasts")
ZERO = ["miss_7d", "miss_hour_7d", "miss_28d", "miss_hour_28d", "miss_last_week", "miss_hour_faded"]
SPANS = ("nyiso", "nyiso_eve", "actual2", "blend")


def hide(x: pd.DataFrame, hidden: frozenset, model: str = "", climate: bool = True) -> pd.DataFrame:
    """``x`` as it would be if some inputs did not exist: the same uninformative value in every row, for fitting and for forecasting.

    Hidden weather becomes the usual weather of the date and hour, or one value for all dates if the calendar is hidden too or
    ``climate`` is false. What always stays is NYISO's forecast for the hour, the clock hour and the date by which older days count less."""
    x = x.copy()
    if CALENDAR in hidden:
        x["weekday"] = 1  # a Tuesday
        x[["holiday", "after_holiday", "bridge", "year_sin", "year_cos"]] = 0.0
    if PAST in hidden:
        x[ZERO], x[["miss_abs_7d", "miss_abs_28d"]], x["load_last_week"] = 0.0, 100.0, np.nan
    if NEWEST in hidden:  # the models' own way with a morning whose load did not come: nothing unusual
        x[["miss_morning", "miss_day2", "load_latest"]] = np.nan
    if model == "weather-driven" and {PAST, NEWEST} <= hidden:  # it takes either for the other, and needs one
        x[["load_latest", "load_last_week"]] = 1.0
    if OTHER in hidden:
        x["iso_older"] = x["iso_state"] = x["iso"]
    if WEATHER in hidden:
        angle = 2 * np.pi * 22 / 365  # the usual New York day, as in the weather-driven part
        mean = 13 - climate * (12 * np.cos(angle) * x["year_cos"] + 12 * np.sin(angle) * x["year_sin"])
        for who in SPANS:
            for w, off in (("tmax", 4), ("tmin", -4), ("wbmax", 1), ("wbmin", -7)):
                x[f"{who}_{w}"] = mean + off
        x["blend_tmean"] = x["blend_tmean_1"] = x["blend_tmean_2"] = mean
        x["temp"] = mean + 4 * np.cos(2 * np.pi * (x["local_hour"] - 15) / 24)
        x["wet"], x["dew"] = x["temp"] - 3, x["temp"] - 6
        x[[c for c in x if c.startswith("gap_") or c.endswith("_bias")]] = 0.0
        x["cloud"], x["wind"], x["site_spread"], x["solar"] = 50.0, 4.0, 1.0, 0.0
    return x


# --- forecasts, kept in data/research -------------------------------------------

ONE_VALUE = "-one-value"  # in the names of forecasts where hidden weather is one value for all dates
RULES = {"NYISO": ls.published_iso, "NYISO, past misses faded out": ls._with_ranges(lambda z: z["iso"] + z["miss_hour_faded"].fillna(0)), "simple rule": ls.strong_iso}


def every(parts: tuple[str, ...]) -> list[frozenset]:
    return [frozenset(c) for n in range(len(parts) + 1) for c in combinations(parts, n)]


def code(known: frozenset) -> str:
    return "".join(str(int(i in known)) for i in INPUTS)


@lru_cache
def table_of(period: str) -> pd.DataFrame:
    if period == "old":
        x = older_years.inputs()
        return x[x["local_day"] >= "2008-11-01"]
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    return x[x["local_day"] >= "2023-02-01"]


def rows(x: pd.DataFrame, period: str, month: pd.Period) -> tuple[pd.Series, pd.Series]:
    """What a month's forecast learns from and what it forecasts. Recent years as in the live forecast, old ones as in ``older_years``."""
    day, start = x["local_day"], month.start_time
    train, now = ls.usable(x) & (day < start - 2 * DAY), (day >= start) & (day <= month.end_time)
    if period == "old":
        whole = older_years.whole(x)
        train, now = train & whole & (day >= start - older_years.MEMORY), now & whole
    return train, now


def fit_month(job: tuple[str, frozenset | str, str, bool]) -> None:
    """One month by the three models with some inputs known and the others hidden, or by one of the simple rules."""
    period, known, month, climate = job[0], job[1], pd.Period(job[2], "M"), job[3]
    path = HOME / period / f"{known if isinstance(known, str) else code(known)}{'' if climate else ONE_VALUE}-{month}.parquet"
    if path.exists():
        return
    weather_part.fit_scale = structure.quick_scale  # the same least squares, 20 times faster
    x = table_of(period)
    train, now = rows(x, period, month)
    block, load, out = x.drop(columns="load"), x.loc[train, "load"], []
    models = {known: RULES[known]} if isinstance(known, str) else MODELS
    for name, fit_predict in models.items():
        a, b = (z if isinstance(known, str) else hide(z, frozenset(INPUTS) - known, name, climate) for z in (block[train].copy(), block[now].copy()))
        q = np.asarray(fit_predict(a, load.copy(), b), dtype=float)
        if not np.isfinite(q).all() or (np.diff(q, axis=1) < 0).any():
            raise ValueError(f"{path.stem}, {name}: a level is missing or crosses another")
        out.append(pd.DataFrame(q, x.index[now], [f"{name}|{level}" for level in ls.LEVELS]))
    part = path.with_suffix(".part")
    pd.concat(out, axis=1).to_parquet(part)
    part.replace(path)


def fit(period: str, kinds: list | None = None, climate: bool = True) -> None:
    (HOME / period).mkdir(parents=True, exist_ok=True)
    months = [str(m) for m in pd.period_range(*MONTHS[period], freq="M")]
    jobs = [(period, k, m, climate) for k in kinds or [*RULES, *reversed(every(INPUTS))] for m in months]
    with ProcessPoolExecutor(CORES) as pool:
        list(pool.map(fit_month, jobs))


def made(period: str, known: frozenset | str, climate: bool = True) -> dict[str, np.ndarray]:
    """The seven levels by each model on the scored hours."""
    name = known if isinstance(known, str) else code(known) + ("" if climate else ONE_VALUE)
    f = pd.concat([pd.read_parquet(HOME / period / f"{name}-{m}.parquet") for m in pd.period_range(*MONTHS[period], freq="M")])
    f = f.loc[scored(period).index]
    return {m: f[[f"{m}|{level}" for level in ls.LEVELS]].to_numpy() for m in dict.fromkeys(c.split("|")[0] for c in f)}


@lru_cache
def scored(period: str) -> pd.DataFrame:
    x = table_of(period)
    first, last = pd.Period(MONTHS[period][0], "M").start_time, pd.Period(MONTHS[period][1], "M").end_time
    keep = ls.usable(x) & x["local_day"].between(first, last)
    return x[keep & older_years.whole(x)] if period == "old" else x[keep]


# --- what a part adds -------------------------------------------------------------


def shared_out(parts: tuple[str, ...], loss: dict[frozenset, np.ndarray]) -> dict[str, dict[str, np.ndarray]]:
    """What each part takes off the loss, week by week: added to none of the others, added to all of them, and averaged over every
    order in which the parts can be added (Shapley's shares, which sum to the whole gain)."""
    everything, out = frozenset(parts), {}
    for p in parts:
        others, n = tuple(q for q in parts if q != p), len(parts)
        average = sum(factorial(len(s)) * factorial(n - len(s) - 1) / factorial(n) * (loss[s] - loss[s | {p}]) for s in every(others))
        out[p] = {"by itself": loss[frozenset()] - loss[frozenset({p})], "added last": loss[everything - {p}] - loss[everything], "average": average}
    return out


class Weeks:
    """Sums by week of some hours, and 95% intervals from resampling whole weeks, as in ``load_score.gain``."""

    def __init__(self, index: pd.DatetimeIndex, keep: np.ndarray | None = None):
        self.keep = np.ones(len(index), bool) if keep is None else np.asarray(keep)
        local = index[self.keep].tz_convert(EASTERN).tz_localize(None)
        self.week = np.unique((local - pd.Timestamp("2020-01-06")).days // 7, return_inverse=True)[1]
        self.hours = np.bincount(self.week).astype(float)
        n = len(self.hours)
        self.pick = np.random.default_rng(0).integers(0, n, (DRAWS, n))
        starts = np.random.default_rng(1).integers(0, n, (DRAWS, -(-n // 4)))
        self.blocks = ((starts[:, :, None] + np.arange(4)) % n).reshape(DRAWS, -1)[:, :n]

    def sums(self, loss: np.ndarray) -> np.ndarray:
        return np.bincount(self.week, loss[self.keep])

    def figure(self, saved: np.ndarray, whole: np.ndarray, blocks: bool = False) -> dict:
        """Weekly savings in MW an hour, and as a share of the weekly loss ``whole``."""
        pick = self.blocks if blocks else self.pick
        ends = lambda below: [float(v) for v in np.quantile(saved[pick].sum(1) / below[pick].sum(1), [0.025, 0.975])]  # noqa: E731
        return {"MW": [float(saved.sum() / self.hours.sum()), *ends(self.hours)], "share": [float(saved.sum() / whole.sum()), *ends(whole)]}


def losses(y: np.ndarray, q: np.ndarray) -> dict[str, np.ndarray]:
    return {"mean error": np.abs(q[:, ls.MIDDLE] - y), "range loss": ls.pinball(y, q)}


def cases(x: pd.DataFrame) -> dict[str, np.ndarray]:
    year, summer = x["local_day"].dt.year, x["local_day"].dt.month.isin(SUMMER)
    out = {"all hours": np.ones(len(x), bool), "June to August": summer, "other months": ~summer, "5% of hours forecast highest": x["iso"] >= x["iso"].quantile(0.95)}
    return {k: np.asarray(v) for k, v in (out | {str(y): year == y for y in sorted(year.unique())}).items()}


def table(index: pd.DatetimeIndex, keep: np.ndarray, parts: tuple[str, ...], hourly: dict[frozenset, np.ndarray], whole: np.ndarray, blocks: bool = False) -> dict:
    """What each part adds over some hours. ``whole`` is the loss that shares are taken of."""
    w = Weeks(index, keep)
    base, sums = w.sums(whole), {s: w.sums(v) for s, v in hourly.items()}
    none, everything = sums[frozenset()], sums[frozenset(parts)]
    out = {"hours": int(w.hours.sum()), "loss with none and with all": [float(v.sum() / w.hours.sum()) for v in (none, everything)], "all parts together": w.figure(none - everything, base)}
    for p, ways in shared_out(parts, sums).items():
        out[p] = {way: w.figure(v, base) for way, v in ways.items()}
        if blocks:
            out[p]["average, four weeks at a time"] = w.figure(ways["average"], base, blocks=True)
    return out


def average(models: dict[str, np.ndarray]) -> np.ndarray:
    return np.mean(list(models.values()), axis=0)


def around(middle: np.ndarray, spread: np.ndarray) -> np.ndarray:
    """The middle of one forecast with the range of another."""
    return middle[:, [ls.MIDDLE]] + spread - spread[:, [ls.MIDDLE]]


def ten(period: str) -> dict:
    x, everything = scored(period), frozenset(INPUTS)
    y, index = x["load"].to_numpy(), x.index
    rule = {name: made(period, name)[name] for name in RULES}
    full = made(period, everything)
    if period == "recent":
        kept = pd.concat(pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet") for year in (2025, 2026)).loc[index].to_numpy()
        if np.abs(average(full) - kept).max() > 1e-6:
            raise SystemExit("With every input this is not the published forecast")
    nyiso = losses(y, rule["NYISO"])
    out = {}
    for loss in nyiso:
        whole = nyiso[loss]
        of = lambda q: losses(y, q)[loss]  # noqa: E731
        # one step after the other
        steps = {"NYISO": whole, "past misses faded out": of(rule["NYISO, past misses faded out"]), "a quarter of this morning's miss": of(rule["simple rule"]), "the three models": of(average(full))}
        # the three models, on top of the simple rule
        mixed = {s: of(average({m: full[m] for m in s})) if s else steps["a quarter of this morning's miss"] for s in every(tuple(MODELS))}
        # the inputs
        known = {s: of(average(made(period, s))) for s in every(INPUTS)}
        out[loss] = {}
        for case, keep in cases(x).items():
            w = Weeks(index, keep)
            base, ladder = w.sums(whole), [w.sums(v) for v in steps.values()]
            per_hour = lambda v: float(w.sums(v).sum() / w.hours.sum())  # noqa: E731
            out[loss][case] = {
                "loss": {name: per_hour(v) for name, v in steps.items()} | {f"{' and '.join(sorted(s))} alone": per_hour(v) for s, v in mixed.items() if 0 < len(s) < 3},
                "steps": {name: w.figure(ladder[k] - ladder[k + 1], base) for k, name in enumerate(list(steps)[1:])} | {"all steps": w.figure(ladder[0] - ladder[-1], base)},
                "models, on top of the simple rule": table(index, keep, tuple(MODELS), mixed, whole, case == "all hours"),
                "averaging: the models' mean loss less the average's": w.figure(sum(w.sums(mixed[frozenset({m})]) for m in MODELS) / 3 - ladder[-1], base),
                "a fixed correction for each hour": w.figure(base - w.sums(known[frozenset()]), base),
                "inputs": table(index, keep, INPUTS, known, whole, case == "all hours"),
            }
            if loss == "range loss":
                old, new = rule["simple rule"], average(full)
                crossed = {frozenset(): of(old), frozenset({"middle"}): of(around(new, old)), frozenset({"range"}): of(around(old, new)), frozenset({"middle", "range"}): of(new)}
                out[loss][case]["middle and range, on top of the simple rule"] = table(index, keep, ("middle", "range"), crossed, whole)
    return out


def side(period: str) -> dict:
    """How much two choices about hiding matter, measured after the first results were seen (see the page): what stands in for
    hidden weather, and ranges that lose their size when the inputs they are made from are hidden. And a correction that never learns."""
    known_calendar = [s for s in every(INPUTS) if CALENDAR in s and WEATHER not in s]
    fit(period, known_calendar, climate=False)
    x = scored(period)
    y, index = x["load"].to_numpy(), x.index
    nyiso, w = losses(y, made(period, "NYISO")["NYISO"]), Weeks(index)
    all_hours = np.ones(len(x), bool)
    models = {s: made(period, s) for s in every(INPUTS)}
    flat = models | {s: made(period, s, climate=False) for s in known_calendar}
    out = {"hidden weather is one value for all dates": {loss: table(index, all_hours, INPUTS, {s: losses(y, average(m))[loss] for s, m in flat.items()}, nyiso[loss]) for loss in nyiso}}
    # the trees' range follows NYISO's forecast for the hour, which is never hidden. The other two take theirs from inputs that can be
    sized = {s: losses(y, around(average(m), m["boosted trees"]))["range loss"] for s, m in models.items()}
    out["every range from the trees"] = {"range loss": table(index, all_hours, INPUTS, sized, nyiso["range loss"])}
    # the mean miss of each clock hour before the first month forecast, never learnt again
    z = table_of(period)
    train = z[rows(z, period, pd.Period(MONTHS[period][0], "M"))[0]]
    fixed = (train["load"] - train["iso"]).groupby(train["local_hour"]).mean()
    error = np.abs(x["iso"] + x["local_hour"].map(fixed) - x["load"]).to_numpy()
    out["the mean miss of each clock hour, never learnt again"] = {"mean error": {"loss": float(error.mean()), "gain": w.figure(w.sums(nyiso["mean error"] - error), w.sums(nyiso["mean error"]))}}
    return out


# --- the two later forecasts ----------------------------------------------------------


def later() -> dict:
    """The evening forecast from that of 10:00, and the same-day forecast from the evening forecast. Weights and gains are fitted again
    for every combination, every month, as in scripts/evening_hourly.py."""
    import evening_hourly as eh
    import four_ideas
    import same_day

    w = eh.world()
    x, base = w["x"], w["base"]
    with eh.repaired():
        gained = structure.hourly_gain(x, base, eh.EVENING, eh.FIRST, eh.old_years())
    parts = ("weather corrections", "newer bulletin", "load of today and the days before")
    at_21 = {}
    for s in every(parts):
        f = gained if parts[2] in s else base
        f = four_ideas.moved(f, x, w["news"]) if parts[1] in s else f
        at_21[s] = f + w["corrections"] if parts[0] in s else f
    full = at_21[frozenset(parts)]
    pieces = {"load since midnight": same_day.load_terms(x, full, eh.MORNING), "newer bulletin": w["since"]}
    at_6 = {s: same_day.moved(full, x, pd.concat([pieces[p] for p in s], axis=1), eh.MORNING) if s else full for s in every(tuple(pieces))}
    good = ls.usable(x) & x["local_day"].dt.year.isin(four_ideas.SCORED)
    out = {}
    for name, forecasts, keep in (("evening, against 10:00", at_21, good), ("same day, against the evening", at_6, good & (x["local_hour"] >= eh.MORNING))):
        z = x[keep]
        y, names = z["load"].to_numpy(), parts if forecasts is at_21 else tuple(pieces)
        hourly = {s: losses(y, f.loc[z.index].to_numpy()) for s, f in forecasts.items()}
        out[name] = {loss: {case: table(z.index, rows, names, {s: v[loss] for s, v in hourly.items()}, hourly[frozenset()][loss], case == "all hours") for case, rows in cases(z).items()}
                     for loss in ("mean error", "range loss")}
    return out


# --- output -----------------------------------------------------------------------------


def record(name: str, result: dict) -> None:
    old = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    AUDIT.write_text(json.dumps(old | {name: result}, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


def show(name: str, node: dict, depth: int = 0) -> None:
    line = lambda f: f"{f['MW'][0]:+7.2f} MW ({f['MW'][1]:+.2f} to {f['MW'][2]:+.2f})  {f['share'][0]:+.1%} ({f['share'][1]:+.1%} to {f['share'][2]:+.1%})"  # noqa: E731
    if "MW" in node:
        print(f"{'  ' * depth}{name:50s}{line(node)}")
        return
    print(f"{'  ' * depth}{name}")
    for k, v in node.items():
        if isinstance(v, dict):
            show(k, v, depth + 1)
        else:
            print(f"{'  ' * (depth + 1)}{k}: {np.round(v, 2)}")


if __name__ == "__main__":
    what = sys.argv[1:]
    if what[:1] == ["fit"] and what[1:] in (["recent"], ["old"]):
        fit(what[1])
    elif what[:1] == ["ten"] and what[1:] in (["recent"], ["old"]):
        result = ten(what[1])
        record(f"10:00, {what[1]} years", result)
        for loss in result:
            show(f"{loss}, all hours", result[loss]["all hours"])
    elif what[:1] == ["side"] and what[1:] in (["recent"], ["old"]):
        result = side(what[1])
        record(f"10:00, {what[1]} years, two choices about hiding", result)
        for name in result:
            show(name, result[name])
    elif what == ["later"]:
        result = later()
        record("later forecasts, recent years", result)
        for forecast in result:
            for loss in result[forecast]:
                show(f"{forecast}, {loss}, all hours", result[forecast][loss]["all hours"])
    else:
        sys.exit(__doc__)
