"""Where the fixed numbers of the evening forecast come from, and what its 10:00 part would have done on years already seen.

    python scripts/evening_fit.py fit     the weights and the usual sun written in src/gridcast/rain_snow_sun.py, and the evening
                                          forecast's weights as they were before 27 December 2026 (now: scripts/fresher_bulletin.py fit)
    python scripts/evening_fit.py seen    the 10:00 forecast with both weather corrections, weights from earlier years only

Needs what scripts/four_ideas.py needs. Exploratory: these years chose the corrections. The evening forecast itself on these
years is in scripts/all_cases.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import four_ideas  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast import evening, mild_day  # noqa: E402
from gridcast import rain_snow_sun as rss  # noqa: E402
from gridcast.ingestion import weather  # noqa: E402

DAY = pd.Timedelta(days=1)


def sky(days: pd.Series) -> pd.DataFrame:
    """Rain, snow and sun from the archive's yearly files, read as ``rain_snow_sun.read`` reads NOAA's text."""
    files = sorted((four_ideas.ROOT / "data" / "bronze" / "weather" / "nbm").glob("*/*.csv"))
    raw = pd.concat([pd.read_csv(f, usecols=["runtime", "ftime", "p06", "s06", "sol"]) for f in files])
    raw["run"], raw["time"] = (pd.to_datetime(raw[c]).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    # as in weather_forecast.parquet, which backfill_weather.py cannot write before it has all of Open-Meteo's files as well
    native = weather.load_nbm(f"{days.min():%Y-%m-%d}", f"{days.max():%Y-%m-%d}")
    chosen = weather.nbm_day_ahead(native, pd.DatetimeIndex(days.unique()), weather.read_nbm_uploads()).groupby("local_day")["run_time"].first()
    tables = {}
    for run, g in raw[raw["run"].isin(set(chosen))].groupby("run"):
        t = g.drop_duplicates("time").set_index("time").sort_index()[["p06", "s06", "sol"]].set_axis(["rain", "snow", "sun"], axis=1).astype(float)
        tables[run] = t.where(t >= 0)
    return pd.concat([rss.hourly(tables[run], day) for day, run in chosen.reindex(pd.DatetimeIndex(days.unique())).dropna().items()])


def usual_sun(x: pd.DataFrame, s: pd.DataFrame) -> np.ndarray:
    return s["sun"].reindex(x.index).groupby([x["local_day"].dt.month, x["local_hour"]]).mean().unstack().to_numpy().round(1)


def weights(t: pd.DataFrame, miss: pd.Series, rows: pd.Series) -> dict[str, float]:
    a = t.loc[rows, list(rss.WEIGHTS)].to_numpy()
    return dict(zip(rss.WEIGHTS, np.linalg.solve(a.T @ a + mild_day.PENALTY * np.eye(a.shape[1]), a.T @ miss[rows].to_numpy())))


def fit() -> None:
    base, x, history = four_ideas.load()
    s = sky(history["local_day"])
    rss.USUAL_SUN = usual_sun(history, s)
    _, miss = four_ideas.shares(base, x)
    print("rain_snow_sun.WEIGHTS =", {k: round(float(w), 3) for k, w in weights(rss.terms(x, s), miss, ls.usable(x)).items()})
    print("USUAL_SUN = np.array([\n" + "\n".join("    [" + ", ".join(f"{v:g}" for v in row) + "]," for row in rss.USUAL_SUN) + "\n])")
    import all_cases  # here, because it starts from ``candidate`` above

    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    terms = all_cases.weather_terms(x, all_cases.bulletins(), used, evening.MADE_AT).join(all_cases.load_terms(x, base, evening.MADE_AT)).fillna(0).clip(-3, 3)
    a = terms.loc[ls.usable(x), list(evening.WEIGHTS)].to_numpy()
    fitted = np.linalg.solve(a.T @ a + mild_day.PENALTY * np.eye(a.shape[1]), a.T @ miss[ls.usable(x)].to_numpy())
    print("evening.WEIGHTS =", {k: round(float(w), 3) for k, w in zip(evening.WEIGHTS, fitted)})


def candidate() -> pd.DataFrame:
    """The model on 2024 to November 2026 with weights and usual sun from earlier years only. 2024 has none, so it is the average."""
    base, x, history = four_ideas.load()
    s, (_, miss), good, made = sky(history["local_day"]), four_ideas.shares(base, x), ls.usable(x), [base[x["local_day"].dt.year == 2024]]
    for year in four_ideas.SCORED:
        start, now = pd.Timestamp(f"{year}-01-01"), x["local_day"].dt.year == year
        past, before = good & (x["local_day"] < start - 2 * DAY), history["local_day"] < start - 2 * DAY
        rss.USUAL_SUN = usual_sun(history[before], s)
        mild_day.WEIGHTS = mild_day.fit(x[past], base[past].to_numpy(), x.loc[past, "load"])
        rss.WEIGHTS = weights(rss.terms(x, s), miss, past)
        q = base[now].to_numpy()
        moved = mild_day.forecast(x[now], q) + (rss.shift(x[now], s) * (q[:, -1] - q[:, 0]) / 4)[:, None]
        made.append(pd.DataFrame(moved, index=x.index[now], columns=ls.LEVELS))
    return pd.concat(made)


def seen() -> None:
    base, x, _ = four_ideas.load()
    good, made = ls.usable(x), candidate()
    out = four_ideas.compare(made, base, x)
    for k in ("both", "2025", "2026", "summer", "other months"):
        r = out[k]
        print(f"{k:13s} range loss {r['loss'][0]:.2f} -> {r['loss'][1]:.2f}  cut {r['range loss'][0]:+.1%} [{r['range loss'][1]:+.1%}, {r['range loss'][2]:+.1%}]  "
              f"mean error {r['mean error'][0]:+.1%} [{r['mean error'][1]:+.1%}, {r['mean error'][2]:+.1%}]  inside 90% {r['inside 90%'][0]:.1%} -> {r['inside 90%'][1]:.1%}")
    rows = x.index[good & x["local_day"].dt.year.isin(four_ideas.SCORED)]
    for name, f in (("average", base), ("with both corrections", made)):
        t = ls.summary(x.loc[rows, "load"], f.loc[rows])
        print(f"{name:21s} mean error {t['mae']:.1f} MW, runs high by {t['bias']:+.1f} MW, above the 95% level {t['above_95']:.1%}")


if __name__ == "__main__":
    {"fit": fit, "seen": seen}[sys.argv[1]]()
