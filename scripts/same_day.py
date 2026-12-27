"""How much better is a forecast made on the day itself? The plan is docs/same_day.md. Exploratory, on years already seen.

    python scripts/same_day.py

Needs what scripts/all_cases.py needs. Results go to data/audit/same_day.json: cuts in percent, none of NYISO's values.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
from gridcast import evening  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
MADE_AT = {"06:00": 6, "10:00": 10}  # New York time on the day itself
CAP, NEAR = 2.0, 8  # quarters of the range; hours over which "the next hours" fade
AHEAD = {"the next 4 hours": (0, 4), "4 to 8 hours ahead": (4, 8), "later hours": (8, 24)}


def misses(x: pd.DataFrame, f: pd.DataFrame) -> pd.Series:
    """The forecast's miss in quarters of its 90% range, held within 3. Missing where the load is."""
    quarter = (f.iloc[:, -1] - f.iloc[:, 0]) / 4
    return ((x["load"] - f.iloc[:, ls.MIDDLE]) / quarter).clip(-3, 3).where(ls.usable(x))


def weather_terms(x: pd.DataFrame, runs: dict, hour: int) -> pd.DataFrame:
    """The newest bulletin that is six hours old at ``hour`` today, less the one the evening forecast used."""
    starts, parts = pd.DatetimeIndex(sorted(runs)), []
    newest = lambda moment: starts.searchsorted(moment.tz_localize(EASTERN).tz_convert("UTC") - evening.OLD, side="right") - 1  # noqa: E731
    for day in pd.DatetimeIndex(x["local_day"].unique()):
        new, old = newest(day + pd.Timedelta(hours=hour)), newest(day - DAY + pd.Timedelta(hours=evening.MADE_AT))
        if old >= 0 and new > old:
            parts.append(evening.change(runs[starts[new]], runs[starts[old]], day))
    return evening.weather_terms(x, pd.concat(parts) if parts else None)


def load_terms(x: pd.DataFrame, start: pd.DataFrame, hour: int) -> pd.DataFrame:
    """What today's and late yesterday's load say about the starting point's miss, as known at ``hour`` today."""
    miss, day = misses(x, start), x["local_day"]
    today = miss[x["local_hour"] <= hour - 2].groupby(day).mean()
    late = miss[x["local_hour"] >= 20].groupby(day).mean()
    so_far, ahead = day.map(today), (x["local_hour"] - hour).clip(lower=0)
    return pd.DataFrame({"today": so_far, "today, next hours": so_far * (1 - ahead / NEAR).clip(lower=0), "today, warm": so_far * four_ideas.seasons(x)[0],
                         "late yesterday": day.map(late.set_axis(late.index + DAY))})


def moved(start: pd.DataFrame, x: pd.DataFrame, terms: pd.DataFrame, hour: int) -> pd.DataFrame:
    """The starting point moved by a ridge correction on ``terms``, for the hours from ``hour`` on. Earlier hours stay."""
    quarter, target = (start.iloc[:, -1] - start.iloc[:, 0]) / 4, misses(x, start)
    z, forecast_hours, size = terms.fillna(0).clip(-3, 3).to_numpy(), (x["local_hour"] >= hour).to_numpy(), pd.Series(0.0, index=x.index)
    for past, now in four_ideas.months(x):
        fit, use = past & forecast_hours, now & forecast_hours
        a = z[fit]
        weights = np.linalg.solve(a.T @ a + four_ideas.PENALTY * np.eye(a.shape[1]), a.T @ target.to_numpy()[fit])
        size[use] = np.clip(z[use] @ weights, -CAP, CAP)
    return start.add(size * quarter, axis=0)


def simple_rule(x: pd.DataFrame, rule: pd.DataFrame, hour: int) -> pd.DataFrame:
    """NYISO's forecast plus its mean miss over the hours of today known at ``hour``, with the ranges of the stronger simple rule."""
    miss = (x["load"] - x["iso"]).where(ls.usable(x))
    today = miss[x["local_hour"] <= hour - 2].groupby(x["local_day"]).mean()
    middle = x["iso"] + x["local_day"].map(today).fillna(0)
    return rule.add(middle - rule.iloc[:, ls.MIDDLE], axis=0)


def forecasts(x: pd.DataFrame, start: pd.DataFrame, runs: dict, hour: int) -> pd.DataFrame:
    return moved(start, x, load_terms(x, start, hour).join(weather_terms(x, runs, hour)), hour)


def main() -> None:
    base, x, _ = four_ideas.load()
    runs = all_cases.bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    start = evening_fit.candidate() + all_cases.additions(base, x, runs, used)["C: 21:00, with today's load"]  # the evening forecast as screened
    stored = pd.read_parquet(four_ideas.SILVER / "load_parts.parquet")
    rule = stored[[f"simple rule|{level}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1).loc[x.index]
    out = {}
    for name, hour in MADE_AT.items():
        new, k = forecasts(x, start, runs, hour), x["local_hour"] >= hour
        late, part = simple_rule(x, rule, hour), lambda f: f[k]  # noqa: E731
        ahead = x.loc[k, "local_hour"] - hour
        rows = x.index[k & ls.usable(x) & x["local_day"].dt.year.isin(four_ideas.SCORED)]
        y = x.loc[rows, "load"].to_numpy()
        cut = lambda old, m: ls.gain(ls.pinball(y[m], new.loc[rows[m]].to_numpy()), ls.pinball(y[m], old.loc[rows[m]].to_numpy()), rows[m])  # noqa: E731
        out[name] = {"against the evening forecast": all_cases.table(part(new), part(start), x[k]), "against the forecast of 10:00 the day before": all_cases.table(part(new), part(base), x[k]),
                     "against the simple rule made at the same hour": all_cases.table(part(new), part(late), x[k]),
                     "the simple rule made at the same hour against the evening forecast": all_cases.table(part(late), part(start), x[k])["all hours"],
                     "against the evening forecast, by hours ahead": {label: cut(start, ahead.loc[rows].between(low, high - 1).to_numpy()) for label, (low, high) in AHEAD.items()}}
    (four_ideas.ROOT / "data" / "audit" / "same_day.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    show = lambda t: "  ".join(f"{t[n]['cut'][0]:+.1%}" for n in t if n != "better in all cases")  # noqa: E731
    first = out["06:00"]["against the evening forecast"]
    print("cases: " + " | ".join(n for n in first if n != "better in all cases"))
    for name, r in out.items():
        for against in ("against the evening forecast", "against the forecast of 10:00 the day before", "against the simple rule made at the same hour"):
            t = r[against]
            print(f"{name} {against}:   {show(t)}   all cases: {t['better in all cases']}")
            print("     all hours [{:+.1%}, {:+.1%}]  June to August [{:+.1%}, {:+.1%}]  highest 5% [{:+.1%}, {:+.1%}]".format(*t["all hours"]["cut"][1:], *t["June to August"]["cut"][1:], *t["5% of hours forecast highest"]["cut"][1:]))
        print(f"{name} by hours ahead: " + ", ".join(f"{k} {v[0]:+.1%} [{v[1]:+.1%}, {v[2]:+.1%}]" for k, v in r["against the evening forecast, by hours ahead"].items()))
        s = r["the simple rule made at the same hour against the evening forecast"]["cut"]
        print(f"{name} simple rule against the evening forecast: {s[0]:+.1%} [{s[1]:+.1%}, {s[2]:+.1%}]")


if __name__ == "__main__":
    main()
