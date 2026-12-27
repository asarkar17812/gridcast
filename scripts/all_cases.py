"""Can the forecast be made better in all cases? The plan is docs/all_cases.md. Exploratory, on years already seen.

    python scripts/all_cases.py

Needs what scripts/evening_fit.py needs. Results go to data/audit/all_cases.json:
cuts as shares (0.05 is 5%) and range losses in MW, none of NYISO's values.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
from gridcast import evening  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.load_inputs import wet_bulb  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
MADE_AT = {"A: 10:00, newer bulletin": (10, False), "B: 17:00, with today's load": (17, True), "C: 21:00, with today's load": (21, True)}
SEASONS = {12: "December to February", 1: "December to February", 2: "December to February", 3: "March to May", 4: "March to May", 5: "March to May",
           6: "June to August", 7: "June to August", 8: "June to August", 9: "September to November", 10: "September to November", 11: "September to November"}
LEVELS = {"peak below 7,000 MW": (0, 7000), "7,000 to 8,000 MW": (7000, 8000), "8,000 to 9,000 MW": (8000, 9000), "9,000 MW or more": (9000, np.inf)}


def bulletins() -> dict[pd.Timestamp, pd.DataFrame]:
    """Every bulletin for Central Park in the archive's yearly files: temperature, wet bulb and cloud by forecast time."""
    files = sorted((four_ideas.ROOT / "data" / "bronze" / "weather" / "nbm").glob("*/*.csv"))
    raw = pd.concat([pd.read_csv(f, usecols=["runtime", "ftime", "tmp", "dpt", "sky"]) for f in files])
    raw["run"], raw["time"] = (pd.to_datetime(raw[c]).dt.tz_localize("UTC") for c in ("runtime", "ftime"))
    values = raw[["tmp", "dpt", "sky"]].astype(float)
    values = values.where(values > -99)  # NOAA's sign for a missing value
    t, dew = (values["tmp"] - 32) * 5 / 9, (values["dpt"] - 32) * 5 / 9
    table = pd.DataFrame({"run": raw["run"], "time": raw["time"], "temp": t, "wet": wet_bulb(t, dew), "cloud": values["sky"]}).dropna(subset=["temp"])
    return {run: g.drop_duplicates("time").set_index("time").sort_index()[["temp", "wet", "cloud"]] for run, g in table.groupby("run")}


def weather_terms(x: pd.DataFrame, runs: dict, used: pd.Series, hour: int) -> pd.DataFrame:
    """The newest bulletin that is six hours old at ``hour`` on the day before, less the one the frozen model used."""
    starts, parts = pd.DatetimeIndex(sorted(runs)), []
    for day in pd.DatetimeIndex(x["local_day"].unique()):
        known = (day - DAY + pd.Timedelta(hours=hour)).tz_localize(EASTERN).tz_convert("UTC") - evening.OLD
        i = starts.searchsorted(known, side="right") - 1
        first = used.get(day)
        if i < 0 or first not in runs or starts[i] <= first:
            continue
        parts.append(evening.change(runs[starts[i]], runs[first], day))
    return evening.weather_terms(x, pd.concat(parts) if parts else None)


def load_terms(x: pd.DataFrame, base: pd.DataFrame, hour: int) -> pd.DataFrame:
    """The frozen average's mean miss on the day before, from the hour that starts at 09:00 to the last hour known at ``hour``.
    For 21:00 this is ``evening.so_far`` for every day at once."""
    _, miss = four_ideas.shares(base, x)
    seen = ls.usable(x) & x["local_hour"].between(evening.FIRST_HOUR, hour - 2)
    today = miss[seen].groupby(x.loc[seen, "local_day"]).mean()
    return evening.load_terms(x, x["local_day"].map(today.set_axis(today.index + DAY)))


def cases(x: pd.DataFrame) -> dict[str, pd.Series]:
    day = x["local_day"]
    out = {"all hours": pd.Series(True, index=x.index)} | {str(y): day.dt.year == y for y in four_ideas.SCORED}
    out |= {name: day.dt.month.map(SEASONS) == name for name in dict.fromkeys(SEASONS.values())}
    out |= {name: x["iso_day_max"].ge(low) & x["iso_day_max"].lt(high) for name, (low, high) in LEVELS.items()}
    return out | {"5% of hours forecast highest": x["iso"] >= x.loc[day.dt.year.isin(four_ideas.SCORED), "iso"].quantile(0.95)}


def table(new: pd.DataFrame, old: pd.DataFrame, x: pd.DataFrame) -> dict:
    """The cut in range loss in every case, and whether it is better in all ten."""
    rows = x.index[ls.usable(x) & x["local_day"].dt.year.isin(four_ideas.SCORED)]
    y = x.loc[rows, "load"].to_numpy()
    a, b = ls.pinball(y, new.loc[rows].to_numpy()), ls.pinball(y, old.loc[rows].to_numpy())
    out = {}
    for name, mask in cases(x.loc[rows]).items():
        k = mask.to_numpy()
        out[name] = {"hours": int(k.sum()), "loss": [float(b[k].mean()), float(a[k].mean())], "cut": ls.gain(a[k], b[k], rows[k])}
    ten = [n for n in out if n not in ("all hours", "5% of hours forecast highest")]
    out["better in all cases"] = bool(all(out[n]["cut"][0] > 0 for n in ten) and out["all hours"]["cut"][1] > 0 and out["June to August"]["cut"][1] > 0)
    return out


def additions(base: pd.DataFrame, x: pd.DataFrame, runs: dict, used: pd.Series) -> dict[str, pd.DataFrame]:
    """What each addition moves the forecast by, in MW."""
    out = {}
    for name, (hour, with_load) in MADE_AT.items():
        terms = weather_terms(x, runs, used, hour)
        if with_load:
            terms = terms.join(load_terms(x, base, hour))
        out[name] = four_ideas.moved(base, x, terms) - base
    return out


def rule_at_21(x: pd.DataFrame) -> pd.DataFrame:
    """The stronger simple rule, made at 21:00: all levels moved by a quarter of NYISO's mean miss today, over the hours that
    start from 00:00 to 19:00, less the morning's miss that the rule used at 10:00. Unchanged where either is missing.
    Returned with the rule as it was at 10:00."""
    stored = pd.read_parquet(four_ideas.SILVER / "load_parts.parquet")
    rule = stored[[f"simple rule|{level}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1).loc[x.index]
    seen = ls.usable(x) & (x["local_hour"] <= evening.LAST_HOUR)
    today = (x["load"] - x["iso"])[seen].groupby(x.loc[seen, "local_day"]).mean()
    so_far = x["local_day"].map(today.set_axis(today.index + DAY))
    return rule.add((0.25 * (so_far - x["miss_morning"])).fillna(0), axis=0), rule


def afterwards(base: pd.DataFrame, x: pd.DataFrame, start: pd.DataFrame, runs: dict, used: pd.Series) -> dict:
    """Looked at after the result, describing only: where the gain of 21:00 comes from, and how it compares with a simple rule made at the same hour."""
    hour = MADE_AT["C: 21:00, with today's load"][0]
    weather, load = weather_terms(x, runs, used, hour), load_terms(x, base, hour)
    news = {"newer bulletin": weather, "today's load": load, "both": weather.join(load)}
    moved = {k: four_ideas.moved(base, x, t) - base for k, t in news.items()}
    evening_forecast, (late, early) = start + moved["both"], rule_at_21(x)
    pick = lambda t: {k: t[k]["cut"] for k in ("all hours", "2025", "2026", "June to August", "9,000 MW or more")}  # noqa: E731
    summers = {}
    for year in four_ideas.SCORED:
        rows = x.index[ls.usable(x) & (x["local_day"].dt.year == year) & x["local_day"].dt.month.isin([6, 7, 8])]
        y = x.loc[rows, "load"].to_numpy()
        summers[str(year)] = ls.gain(ls.pinball(y, evening_forecast.loc[rows].to_numpy()), ls.pinball(y, base.loc[rows].to_numpy()), rows)
    return {"news against the starting point": {k: pick(table(start + m, start, x)) for k, m in moved.items()},
            "news alone against the forecast of 10:00": pick(table(base + moved["both"], base, x)),
            "June to August by year, against the forecast of 10:00": summers,
            "simple rule of 21:00 against the same rule at 10:00": pick(table(late, early, x)),
            "forecast of 21:00 against the simple rule of 21:00": pick(table(evening_forecast, late, x)),
            "forecast of 10:00 against the simple rule of 10:00": pick(table(base, early, x))}


def main() -> None:
    base, x, _ = four_ideas.load()
    start, runs = evening_fit.candidate(), bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    out = {"starting point against the frozen average": table(start, base, x)}
    for name, shift in additions(base, x, runs, used).items():
        out[name] = {"against the frozen average": table(start + shift, base, x), "against the starting point": table(start + shift, start, x)}
    out["looked at after the result"] = afterwards(base, x, start, runs, used)
    (four_ideas.ROOT / "data" / "audit" / "all_cases.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    show = lambda t: "  ".join(f"{t[n]['cut'][0]:+.1%}" for n in t if n != "better in all cases")  # noqa: E731
    first = out["starting point against the frozen average"]
    print("cases: " + " | ".join(n for n in first if n != "better in all cases"))
    print(f"starting point vs average:   {show(first)}   all cases: {first['better in all cases']}")
    for name, lines in out["looked at after the result"].items():
        print(f"after the result, {name}: " + json.dumps(lines if "all hours" not in lines else {k: [round(100 * v, 1) for v in c] for k, c in lines.items()}, default=lambda v: round(100 * v, 1)))
    for name in MADE_AT:
        for against, t in out[name].items():
            print(f"{name} {against}:   {show(t)}   all cases: {t['better in all cases']}")
            print("     all hours [{:+.1%}, {:+.1%}]  June to August [{:+.1%}, {:+.1%}]  highest 5% [{:+.1%}, {:+.1%}]".format(*t["all hours"]["cut"][1:], *t["June to August"]["cut"][1:], *t["5% of hours forecast highest"]["cut"][1:]))


if __name__ == "__main__":
    main()
