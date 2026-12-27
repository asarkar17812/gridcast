"""Four ideas for the load forecast on seen data, as planned beforehand in docs/four_ideas.md.

    python scripts/four_ideas.py parts    the three models and the simple rule one by one, 2024 to 2026 (about a minute)
    python scripts/four_ideas.py          the four ideas against the frozen average

Needs data/silver from build_load_inputs.py, load_check.py for 2024 to 2026 and backfill_weather.py. Exploratory.
Results go to data/audit/four_ideas.json: cuts as shares (0.05 is 5%) and range losses in MW.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")  # many small jobs at once, so each may use only two threads
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import remake_days  # noqa: E402
from compare_2027 import TOGETHER_MILD, statistic  # noqa: E402
from gridcast import load_models, mild_day  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import weather  # noqa: E402
from gridcast.load_inputs import wet_bulb  # noqa: E402

SILVER, DAY = ROOT / "data" / "silver", pd.Timedelta(days=1)
YEARS, SCORED = (2024, 2025, 2026), (2025, 2026)
PENALTY = 2400.0
FEATURES, PENALTIES = 1000, (300.0, 1000.0, 3000.0, 10_000.0, 30_000.0)
SUMMER = [6, 7, 8]


# --- what the ideas use, all known at 10:00 the day before --------------------


def by_day(x: pd.DataFrame, daily: pd.Series) -> pd.Series:
    return x["local_day"].map(daily)


def seasons(x: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """How far the day counts as warm and as cold, by its expected mean temperature."""
    m = x["blend_tmean"]
    return ((m - 15) / 6).clip(0, 1), ((15 - m) / 6).clip(0, 1)


def second_weather(x: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    """ECMWF less the National Blend, each less its mean of the 21 days before the day forecast."""
    e = table[table["source"] == "ecmwf_ifs"].set_index("valid_time")
    late = e["available_at"] > weather.decision_time(pd.DatetimeIndex(e["local_day"]))
    e = e[~late.to_numpy()].reindex(x.index)  # runs made afterwards have no time; they are used for fitting only
    apart = pd.DataFrame({"dry": e["temperature_2m"] - x["temp"], "wet": wet_bulb(e["temperature_2m"], e["dew_point_2m"]) - x["wet"]})
    daily = apart.groupby(x["local_day"]).mean()
    usual = daily.shift(1).rolling(21, min_periods=7).mean()
    cloud = e["cloud_cover"] - x["cloud"]
    usual_cloud = cloud.groupby(x["local_day"]).mean().shift(1).rolling(21, min_periods=7).mean()
    warm, cold = seasons(x)
    d = daily - usual
    return pd.DataFrame({"warm dry": warm * by_day(x, d["dry"]) / 1.5, "warm wet": warm * by_day(x, d["wet"]), "cold dry": cold * by_day(x, d["dry"]) / 1.5,
                         "warm cloud": warm * (cloud - by_day(x, usual_cloud)) / 40})


def bulletin_hours(folder: Path, days: pd.DatetimeIndex) -> pd.DataFrame:
    """Rain, snow and sun for every hour from the bulletin whose temperatures the model uses."""
    chosen = pd.read_parquet(SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    raw = pd.concat([pd.read_csv(f, usecols=["runtime", "ftime", "p06", "s06", "sol"]) for f in sorted(folder.glob("*/*.csv"))])
    raw["run"], raw["time"] = (pd.to_datetime(raw[c]).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    runs, parts = {k: g.drop_duplicates("time").set_index("time").sort_index() for k, g in raw[raw["run"].isin(set(chosen))].groupby("run")}, []
    for day, run in chosen.reindex(days).dropna().items():
        one, hours = runs[run], weather.local_day_hours(day)
        part = pd.DataFrame(index=hours)
        for c in ("p06", "s06"):  # a value covers the six hours that end at its time
            part[c] = one[c].dropna().reindex(hours + pd.Timedelta(hours=1), method="bfill", tolerance=pd.Timedelta(hours=6)).to_numpy()
        part["sol"] = one["sol"].reindex(one.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours)
        parts.append(part)
    return pd.concat(parts)


def rain_snow_sun(x: pd.DataFrame, hours: pd.DataFrame) -> pd.DataFrame:
    h = hours.reindex(x.index)
    month, day = x["local_day"].dt.to_period("M"), x["local_day"].dt.month
    usual = pd.Series(np.nan, index=x.index)
    for m in month.unique():  # the usual sun of a month and hour, from days before that month began
        past, now = month < m, month == m
        mean = h.loc[past, "sol"].groupby([day[past], x.loc[past, "local_hour"]]).mean()
        usual[now] = mean.reindex(pd.MultiIndex.from_arrays([day[now], x.loc[now, "local_hour"]])).to_numpy()
    warm, cold = seasons(x)
    rain, sun = h["p06"] / 100 - 0.15, (h["sol"] - usual) / 20
    return pd.DataFrame({"warm rain": warm * rain, "cold rain": cold * rain, "snow": (h["s06"] / 10).clip(upper=3), "warm sun": warm * sun, "cold sun": cold * sun})


def ingredients(x: pd.DataFrame, middle: pd.Series, quarter: pd.Series) -> pd.DataFrame:
    """The 24 inputs of the smoother learner. The frozen average has all of them."""
    a, h = 2 * np.pi * x["local_hour"] / 24, x["temp"]
    return pd.DataFrame({
        "mean": x["blend_tmean"], "change": x["blend_tmean"] - x["blend_tmean_1"], "trend": x["blend_tmean"] - x["blend_tmean_2"], "shape": h - x["blend_tmean"], "humid": h - x["wet"],
        "wind": x["wind"], "cloud": x["cloud"], "spread": x["site_spread"], "solar": x["solar"], "gap high": x["gap_tmax"] - x["gap_tmax_bias"], "gap low": x["gap_tmin"] - x["gap_tmin_bias"],
        "morning": x["miss_morning"] / quarter, "month": x["miss_hour_28d"] / quarter, "week": x["miss_7d"] / quarter, "revision": (x["iso"] - x["iso_older"]) / quarter,
        "correction": (middle - x["iso"]) / quarter, "peak": x["iso_day_max"], "weekend": (x["weekday"] >= 5).astype(float),
        "sin": np.sin(a), "cos": np.cos(a), "sin2": np.sin(2 * a), "cos2": np.cos(2 * a), "year sin": x["year_sin"], "year cos": x["year_cos"],
    })


# --- fits, renewed every month ------------------------------------------------


def shares(base: pd.DataFrame, x: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """A quarter of the 90% range, and the average's miss in such quarters, held within 3."""
    quarter = (base.iloc[:, -1] - base.iloc[:, 0]) / 4
    return quarter, ((x["load"] - base.iloc[:, ls.MIDDLE]) / quarter).clip(-3, 3)


def months(x: pd.DataFrame):
    """For each scored month: the rows to fit on and the rows to forecast."""
    good = ls.usable(x)
    for m in pd.period_range(f"{SCORED[0]}-01", x["local_day"].max(), freq="M"):
        yield (good & (x["local_day"] < m.start_time - 2 * DAY)).to_numpy(), (x["local_day"].dt.to_period("M") == m).to_numpy()


def moved(base: pd.DataFrame, x: pd.DataFrame, terms: pd.DataFrame) -> pd.DataFrame:
    """The frozen average moved by a ridge correction on ``terms``."""
    quarter, miss = shares(base, x)
    z, r, size = terms.fillna(0).clip(-3, 3).to_numpy(), miss.to_numpy(), pd.Series(0.0, index=x.index)
    for past, now in months(x):
        a = z[past]
        size[now] = np.clip(z[now] @ np.linalg.solve(a.T @ a + PENALTY * np.eye(a.shape[1]), a.T @ r[past]), -1, 1)
    return base.add(size * quarter, axis=0)


def _smooth_month(job: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]) -> tuple[np.ndarray, float]:
    """One month of ``smooth``: standardised inputs and misses to fit on, their calendar month, and the inputs to forecast."""
    f, y, block, now = job
    rng = np.random.default_rng(0)
    w, b = rng.normal(size=(f.shape[1], FEATURES)) / np.sqrt(f.shape[1]), rng.uniform(0, 2 * np.pi, FEATURES)
    phi = lambda v: np.sqrt(2 / FEATURES) * np.cos(v @ w + b)  # noqa: E731
    a = phi(f)
    parts = {u: (a[block == u].T @ a[block == u], a[block == u].T @ y[block == u]) for u in np.unique(block)}
    gram, side = sum(p[0] for p in parts.values()), sum(p[1] for p in parts.values())
    loss = {np.inf: (y**2).sum()} | {p: 0.0 for p in PENALTIES}
    for u, (g, s) in parts.items():
        values, vectors = np.linalg.eigh(gram - g)
        left, turned = a[block == u] @ vectors, vectors.T @ (side - s)
        for p in PENALTIES:
            loss[p] += ((y[block == u] - left @ (turned / (values + p))) ** 2).sum()
    best = min(loss, key=loss.get)
    if not np.isfinite(best):
        return np.zeros(len(now)), best
    return np.clip(phi(now) @ np.linalg.solve(gram + best * np.eye(FEATURES), side), -1, 1), best


def smooth(base: pd.DataFrame, x: pd.DataFrame, workers: int = 12) -> tuple[pd.DataFrame, list[float]]:
    """The frozen average moved by kernel ridge regression, with random features and a penalty chosen on months left out."""
    quarter, miss = shares(base, x)
    f, size = ingredients(x, base.iloc[:, ls.MIDDLE], quarter), pd.Series(0.0, index=x.index)
    month, jobs, where = (x["local_day"].dt.year * 12 + x["local_day"].dt.month).to_numpy(), [], []
    for past, now in months(x):
        mean, sd = f[past].mean(), f[past].std().clip(lower=1e-6)
        standard = lambda rows: ((f[rows] - mean) / sd).fillna(0).clip(-3, 3).to_numpy()  # noqa: E731
        jobs.append((standard(past), miss.to_numpy()[past], month[past], standard(now)))
        where.append(now)
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            made = list(pool.map(_smooth_month, jobs))
    else:
        made = [_smooth_month(job) for job in jobs]
    for now, (part, _) in zip(where, made):
        size[now] = part
    return base.add(size * quarter, axis=0), [best for _, best in made]


def recent_weights(parts: dict[str, pd.DataFrame], x: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """An average of the forecasts whose weights follow their range loss of the last 120 days, up to two days before."""
    y = x["load"].where(ls.usable(x))
    daily = pd.DataFrame({k: pd.Series(ls.pinball(y.to_numpy(), q.to_numpy()), index=x.index).groupby(x["local_day"]).mean() for k, q in parts.items()}).asfreq("D")
    fade = 0.5 ** (np.arange(119) / 30)  # two to 120 days back
    seen = np.stack([daily.shift(k + 2).to_numpy() for k in range(119)])
    ok = np.isfinite(seen)
    loss = np.einsum("k,kij->ij", fade, np.where(ok, seen, 0)) / np.maximum(np.einsum("k,kij->ij", fade, ok), 1e-9)
    mean = loss.mean(axis=1, keepdims=True)
    raw = np.exp(-20 * (loss / np.where(mean > 0, mean, 1) - (mean > 0)))  # equal weights until there are results
    weights = pd.DataFrame(raw / raw.sum(axis=1, keepdims=True), index=daily.index, columns=daily.columns)
    out = sum(q.mul(by_day(x, weights[k]), axis=0) for k, q in parts.items())
    return out, weights


# --- scores -------------------------------------------------------------------


def compare(new: pd.DataFrame, old: pd.DataFrame, x: pd.DataFrame) -> dict:
    rows = x.index[ls.usable(x) & x["local_day"].dt.year.isin(SCORED)]
    y, day = x.loc[rows, "load"], x.loc[rows, "local_day"]
    a, b = new.loc[rows].to_numpy(), old.loc[rows].to_numpy()
    la, lb = ls.pinball(y.to_numpy(), a), ls.pinball(y.to_numpy(), b)
    ea, eb = (np.abs(q[:, ls.MIDDLE] - y.to_numpy()) for q in (a, b))
    summer = day.dt.month.isin(SUMMER).to_numpy()
    every = np.ones(len(rows), bool)
    parts = {"both": every, "2025": (day.dt.year == 2025).to_numpy(), "2026": (day.dt.year == 2026).to_numpy(), "summer": summer, "other months": ~summer,
             "summer 2025": summer & (day.dt.year == 2025).to_numpy(), "summer 2026": summer & (day.dt.year == 2026).to_numpy()}
    out = {k: {"range loss": ls.gain(la[m], lb[m], rows[m]), "mean error": ls.gain(ea[m], eb[m], rows[m]), "loss": [float(lb[m].mean()), float(la[m].mean())],
               "inside 90%": [float(np.mean((y.to_numpy() >= q[:, 0]) & (y.to_numpy() <= q[:, -1]), where=m)) for q in (b, a)]} for k, m in parts.items()}
    for k, m in (("both", every), ("summer", summer)):
        w = pd.DataFrame({"a": la[m], "b": lb[m]}).groupby(day[m].dt.to_period("W-SUN").to_numpy()).sum()
        out[k]["strict"] = {"statistic": statistic(w["a"].to_numpy(), w["b"].to_numpy(), 0.0, TOGETHER_MILD), "boundary": float(stats.t.isf(0.025 / 8, len(w) - 1))}
    cut = lambda k: out[k]["range loss"]  # noqa: E731
    out["passes"] = {"all hours": bool(cut("2025")[0] > 0 and cut("2026")[0] > 0 and cut("both")[1] > 0 and cut("both")[0] >= 0.005),
                     "summer": bool(cut("summer 2025")[0] > 0 and cut("summer 2026")[0] > 0 and cut("summer")[1] > 0 and cut("summer")[0] >= 0.01 and cut("other months")[0] >= -0.003)}
    return out


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    base = pd.concat(pd.read_parquet(SILVER / f"load_model_{y}.parquet") for y in YEARS).set_axis(ls.LEVELS, axis=1)
    history = pd.read_parquet(SILVER / "load_inputs.parquet")
    return base, history.loc[base.index], history


def _part(job: tuple[str, int]) -> pd.DataFrame:
    return ls.rolling_forecast(load_models.PARTS.get(job[0], ls.strong_iso), remake_days.history(), job[1])


def make_parts() -> None:
    names = [*load_models.PARTS, "simple rule"]
    jobs = [(n, y) for y in reversed(YEARS) for n in reversed(names)]
    with ProcessPoolExecutor(8) as pool:
        made = dict(zip(jobs, pool.map(_part, jobs)))
    out = pd.concat({n: pd.concat([made[n, y] for y in YEARS]) for n in names}, axis=1)
    gap = np.abs(sum(out[n].to_numpy() for n in load_models.PARTS) / 3 - load()[0].to_numpy()).max()
    out.set_axis([f"{n}|{level}" for n, level in out.columns], axis=1).to_parquet(SILVER / "load_parts.parquet")
    print(f"largest difference between their mean and the frozen average: {gap:.2g} MW")


def main() -> None:
    base, x, history = load()
    stored = pd.read_parquet(SILVER / "load_parts.parquet")
    parts = {n: stored[[f"{n}|{level}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1) for n in [*load_models.PARTS, "simple rule"]}
    hours = bulletin_hours(ROOT / "data" / "bronze" / "weather" / "nbm", pd.DatetimeIndex(history["local_day"].unique()))
    ideas = {"1 second weather model": moved(base, x, second_weather(x, pd.read_parquet(SILVER / "weather_forecast.parquet"))),
             "2 rain, snow and sun": moved(base, x, rain_snow_sun(history, hours).loc[x.index])}
    ideas["3 weights that follow results"], weights = recent_weights(parts, x)
    ideas["4 smoother learner"], chosen = smooth(base, x)
    mild = moved(base, x, mild_day.terms(x)).where(mild_day.applies(x), base)
    out = {}
    for name, f in ideas.items():
        if (np.diff(f.to_numpy(), axis=1) < 0).any() or not np.isfinite(f.to_numpy()).all():
            raise ValueError(f"{name}: levels cross or are missing")
        out[name] = compare(f, base, x) | {"with the mild-day correction, against it alone": compare(mild + (f - base), mild, x)["both"]["range loss"]}
        r = out[name]
        print(f"\n{name}   earns a forward test: {r['passes']}")
        for k in ("both", "2025", "2026", "summer", "summer 2025", "summer 2026", "other months"):
            g, e, c = r[k]["range loss"], r[k]["mean error"], r[k]["inside 90%"]
            print(f"  {k:13s} range loss {r[k]['loss'][0]:.2f} -> {r[k]['loss'][1]:.2f}  cut {g[0]:+.2%} [{g[1]:+.2%}, {g[2]:+.2%}]  mean error {e[0]:+.2%} [{e[1]:+.2%}, {e[2]:+.2%}]  inside 90% {c[0]:.1%} -> {c[1]:.1%}"
                  + (f"  strict {r[k]['strict']['statistic']:.2f} of {r[k]['strict']['boundary']:.2f}" if "strict" in r[k] else ""))
        print("  with the mild-day correction, against it alone: {:+.2%} [{:+.2%}, {:+.2%}]".format(*r["with the mild-day correction, against it alone"]))
    out["penalties of idea 4"] = {str(p): chosen.count(p) for p in dict.fromkeys(chosen)}
    out["mean weights of idea 3"] = {str(y): {k: float(v) for k, v in weights[weights.index.year == y].mean().items()} for y in SCORED}
    print("\npenalties chosen", out["penalties of idea 4"], "\nmean weights", out["mean weights of idea 3"])
    (ROOT / "data" / "audit" / "four_ideas.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    make_parts() if sys.argv[1:] == ["parts"] else main()
