"""The numbers of the noon forecast that runs every day (src/gridcast/noon.json), and what they do on years already seen.

    python scripts/noon_numbers.py fit      learn them once, on 2012 to 2019 and on January 2024 to November 2026, and write the file
    python scripts/noon_numbers.py past     2025 and January to November 2026, month by month with numbers from earlier days only
    python scripts/noon_numbers.py live     does src/gridcast/noon.py forecast every day as the study (scripts/noon.py) does with the same numbers?

The study's own numbers stay as they are. These differ in the years they are learnt from: the shares are learnt from both spans, and the
factors on the range from the recent one, because with those of 2012 to 2019 the ranges were too narrow in 2025 and 2026. Every forecast
that is learnt from was made without having seen its day. Needs what ``scripts/noon.py recent`` needs. ``past`` writes to
data/audit/noon_2027_past.json: cuts, and losses and errors in MW, none of NYISO's values. Exploratory: these years have been looked at
many times.
"""
from __future__ import annotations

import noon  # first: it sets the number of threads

import json  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import disagreement  # noqa: E402
import evening_hourly  # noqa: E402
import heavy_weather  # noqa: E402
import same_day  # noqa: E402
import structure  # noqa: E402
from gridcast import evening_gains, today  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast import noon as live  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

FILE = bronze.ROOT / "src" / "gridcast" / "noon.json"
AUDIT = bronze.ROOT / "data" / "audit" / "noon_2027_past.json"
FIRST, SHOWN, LAST = "2024-01", "2025-01", "2026-11"  # learnt from; shown from; the last month
HOURS = range(live.FIRST_HOUR, 24)
RULE = "the stronger simple rule, brought up to date at noon"


# --- the forecasts it starts from ---------------------------------------------------


def recent_morning() -> tuple[pd.DataFrame, pd.DataFrame]:
    """2024 to November 2026: the forecast of 06:00 as it runs now. The forecast of 10:00 and the gains of the evening forecast are of
    earlier days only; the few weights for weather news and for the step of 06:00 are the fixed ones."""
    w = evening_hourly.world()
    x, base = w["x"], w["base"]
    with evening_hourly.repaired():
        gained = structure.hourly_gain(x, base, evening_hourly.EVENING, evening_hourly.FIRST, evening_hourly.old_years())
    news = w["news"].fillna(0).clip(-3, 3)[list(evening_gains.WEATHER)].to_numpy() @ np.array(list(evening_gains.WEATHER.values()))
    evening = w["corrections"] + gained.add(np.clip(news, -evening_gains.NEWS_CAP, evening_gains.NEWS_CAP) * noon.quarters(base), axis=0)
    terms = same_day.load_terms(x, evening, today.MADE_AT).join(w["since"])[list(today.WEIGHTS)]
    return x, structure.published(x, evening, terms, today.WEIGHTS, today.CAP, today.MADE_AT)


def starts() -> dict[str, list[tuple[pd.DataFrame, pd.DataFrame]]]:
    """For the forecast and for the rule: the old and the recent years, each with its inputs and the forecast that is brought up to date.
    The stronger simple rule was made for 2025 and 2026 only."""
    x, base, rule = noon.old_years()
    now, morning = recent_morning()
    simple = pd.read_parquet(noon.FITS_RECENT).filter(like="simple rule|").set_axis(ls.LEVELS, axis=1).dropna()
    return {"forecast": [(x, noon.earlier(x, base)["06:00"]), (now, morning)], "rule": [(x, rule), (now.loc[simple.index], simple)]}


# --- learning -----------------------------------------------------------------------


def day_tables(x: pd.DataFrame, start: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    """A row a day: the misses, a quarter of the range, and the four numbers known at noon."""
    miss = structure.by_day(x, same_day.misses(x, start))
    return miss, structure.by_day(x, noon.quarters(start)), noon.seen(miss)


def learn(sets: list[tuple[tuple, np.ndarray]]) -> dict[int, np.ndarray]:
    """The five shares of each hour, from the days of several spans at once: the study's fit, with its penalty."""
    out = {}
    for h in HOURS:
        rows = [(z[ok], miss.loc[ok, h], size.loc[ok, h]) for (miss, size, z), days in sets for ok in [days & miss[h].notna().to_numpy()]]
        out[h] = structure.gains(*(np.concatenate(part) for part in zip(*rows)), noon.PENALTY)
    return out


def unseen(old: tuple, x: pd.DataFrame, start: pd.DataFrame) -> pd.DataFrame:
    """``start`` moved at noon in the recent years, each month with shares from 2012 to 2019 and from the recent days that ended two days
    before it. The ranges stay as they are."""
    now, before = day_tables(x, start), np.asarray(old[0].index >= noon.CHOSEN_ON)
    days, parts = now[0].index, []
    for m in pd.period_range(max(pd.Period(FIRST), days[0].to_period("M")), LAST, freq="M"):
        table = learn([(old, before), (now, np.asarray(days < m.start_time - 2 * noon.DAY))])
        rows = (days >= m.start_time) & (days <= m.end_time)
        parts.append(pd.DataFrame({h: np.clip(g[0] + now[2][rows] @ g[1:], -noon.CAP, noon.CAP) for h, g in table.items()}, index=days[rows]))
    return start.add(noon.place(x, pd.concat(parts)) * noon.quarters(start), axis=0)


def largest_jumps(tables: list[pd.DataFrame]) -> list[float]:
    """Of the days of both spans, 999 in 1,000 had smaller jumps of the miss to 10:00 from 09:00, and from 08:00. Rounded up to a tenth."""
    known = pd.concat(tables).loc[:, : noon.LAST_KNOWN].dropna(how="all").ffill(axis=1).fillna(0.0)
    return [float(np.ceil((known[10] - known[h]).abs().quantile(0.999) * 10) / 10) for h in (9, 8)]


def fitted(old: tuple, x: pd.DataFrame, start: pd.DataFrame) -> dict:
    """Shares from both spans, and for each hour the factor on the range that did best on the recent one, on forecasts moved without
    having seen the day."""
    now = day_tables(x, start)
    shares = learn([(old, np.asarray(old[0].index >= noon.CHOSEN_ON)), (now, np.ones(len(now[0]), dtype=bool))])
    widths = noon.best_widths(x, noon.width_losses(x, unseen(old, x, start)), np.ones(len(x), dtype=bool))
    return {"shares": {str(h): [round(float(v), 4) for v in g] for h, g in shares.items()}, "widths": {str(h): widths[h] for h in HOURS}}


def fit() -> None:
    pairs, out = starts(), {}
    old = {name: day_tables(*spans[0]) for name, spans in pairs.items()}
    out["largest jumps"] = largest_jumps([old["forecast"][0].loc[noon.CHOSEN_ON:], day_tables(*pairs["forecast"][1])[0]])
    out |= {name: fitted(old[name], *spans[1]) for name, spans in pairs.items()}
    text = json.dumps(out, indent=1).replace("\n    ", " ").replace("\n   ]", " ]")  # one line an hour
    FILE.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


# --- what it does on years already seen ------------------------------------------------


def month_by_month(old: tuple, x: pd.DataFrame, start: pd.DataFrame) -> pd.DataFrame:
    """2025 on, with shares and factors on the range from earlier days only."""
    moved = unseen(old, x, start)
    out, losses, day = moved.copy(), noon.width_losses(x, moved), x["local_day"]
    for m in pd.period_range(SHOWN, LAST, freq="M"):
        past, now = (day < m.start_time - 2 * noon.DAY).to_numpy(), ((day >= m.start_time) & (day <= m.end_time)).to_numpy()
        if past.sum() >= 300 * 24:  # less than a year of recent days says too little about an hour: until then the study's factors stay
            factor = noon.best_widths(x, losses, past)
        else:
            factor = {int(h): c for h, c in json.loads(noon.AUDIT.read_text(encoding="utf-8"))["2005 to 2008, judged once"]["numbers"]["operator at noon"]["widths"].items()}
        out[now] = noon.narrowed(moved[now], x[now], factor)
    return out


FAULTS = noon.FAULTS | {"09:00 and 10:00 read zero": lambda load, hour, nine: load.where(~hour.isin([9, 10]), 0.0), "every hour from 06:00 missing": lambda load, hour, nine: load.where(hour < 6)}


def faults(x: pd.DataFrame, morning: pd.DataFrame) -> dict:
    """Range loss in MW if every single day had the fault, with the numbers of the file and its look at the readings."""
    nine, out = x["local_day"].map(x[x["local_hour"] == 9].groupby("local_day")["load"].first()), {"no noon forecast": float(noon.scored(x, morning)["range"].mean())}
    for name, change in FAULTS.items():
        made = by_live(x.assign(load=change(x["load"], x["local_hour"], nine).where(x["local_hour"] <= live.LAST_KNOWN, x["load"])), morning, live.NUMBERS["forecast"])[0]
        out[name] = float(noon.scored(x.loc[made.index], made)["range"].mean())
        print(f"    {name:32s} {out[name]:6.2f}")
    return out


def chances(x: pd.DataFrame, new: pd.DataFrame, old: pd.DataFrame) -> dict:
    """How often the claim of docs/noon_2027.md would hold at the first look, and by the second, if nothing, half or all of the gain seen here were
    real. Weeks are drawn in blocks of 4 and of 13."""
    week = lambda f: (s := noon.scored(x, f)["range"]).groupby(x.loc[s.index, "local_day"].dt.to_period("W-SUN")).sum()  # noqa: E731
    a, b = week(new).to_numpy()[1:-1], week(old).to_numpy()[1:-1]  # whole weeks only
    seen = disagreement.c.cut(a, b)
    gains = {"nothing": 0.0, f"half of what was seen, {seen / 2:.1%}": seen / 2, f"all that was seen, {seen:.1%}": seen}
    drawn = [disagreement.chances(a, b, list(gains.values()), block=block) for block in (4, 13)]
    return {name: {"first look": sorted(d[i][0] for d in drawn), "by the second": sorted(d[i][1] for d in drawn)} for i, name in enumerate(gains)}


def past() -> None:
    pairs = starts()
    f = {name: month_by_month(day_tables(*spans[0]), *spans[1]) for name, spans in pairs.items()}
    x, morning = pairs["forecast"][1]
    k = x["local_day"] >= pd.Period(SHOWN).start_time
    x, f, morning = x[k], {name: v.loc[x.index[k]] for name, v in f.items()}, morning[k]
    warned, out = x["local_day"].isin(heavy_weather.day_sets(x)["heavy weather"]), {}
    for old, other in {"06:00": morning, RULE: f["rule"]}.items():
        out[f"noon against {old}"] = r = noon.against(x, f["forecast"], other)
        r["days with a weather warning"] = noon.against(x[warned], f["forecast"][warned], other[warned])["all days"]
        noon.show(f"noon against {old}", r)
        r["chance that 2027 shows it"] = chances(x, f["forecast"], other)
        print(json.dumps(r["chance that 2027 shows it"], indent=1))
    out["share of hours inside the 90% range"] = {"06:00": noon.inside(x, morning), "noon": noon.inside(x, f["forecast"]), RULE: noon.inside(x, f["rule"])}
    print(out["share of hours inside the 90% range"])
    out["range loss in MW with a fault on every day"] = faults(x, morning)
    AUDIT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


# --- the live forecast against the study's -----------------------------------------------


def by_study(x: pd.DataFrame, start: pd.DataFrame, numbers: dict, most: tuple[float, float]) -> pd.DataFrame:
    whole = {"shares": {h: np.array(numbers["shares"].get(str(h), [0.0] * 5)) for h in range(noon.MADE_AT, 24)}, "widths": {int(h): c for h, c in numbers["widths"].items()}}
    return noon.at_noon(x, start, whole, most)


def by_live(x: pd.DataFrame, start: pd.DataFrame, numbers: dict) -> tuple[pd.DataFrame, dict]:
    """Every day by the functions of src/gridcast/noon.py, and on which days a reading was left out."""
    parts, odd = [], {"no reading": [], "not believed": []}
    for day, rows in x.groupby("local_day").groups.items():
        one, q, hour = x.loc[rows], start.loc[rows], x.loc[rows, "local_hour"].to_numpy()
        load = one["load"].where(ls.usable(x).loc[rows]).to_numpy()
        miss = live.misses(load, q.to_numpy(), hour)
        z, wrong = live.believed(miss)
        if np.isnan(miss).any() and np.isfinite(load[hour <= live.LAST_KNOWN]).sum() > np.isfinite(miss).sum() + (len(set(hour)) < len(hour)):
            odd["no reading"].append(f"{day:%Y-%m-%d}")
        if wrong is not None:
            odd["not believed"].append(f"{day:%Y-%m-%d}")
        late = hour >= live.FIRST_HOUR
        parts.append(pd.DataFrame(live.forecast(q.to_numpy()[late], hour[late], live.known(z), numbers), index=one.index[late], columns=start.columns))
    return pd.concat(parts), odd


def check_live() -> None:
    for name, spans in starts().items():
        for x, start in spans:
            here, odd = by_live(x, start, live.NUMBERS[name])
            gap = (here - by_study(x, start, live.NUMBERS[name], tuple(live.NUMBERS["largest jumps"])).loc[here.index]).abs().max(axis=1).groupby(x["local_day"]).max()
            print(f"{name}, {x['local_day'].iloc[0]:%Y} to {x['local_day'].iloc[-1]:%Y}: {len(gap)} days, largest difference {gap.max():.6f} MW, days that differ by more than 0.01 MW: "
                  f"{[f'{d:%Y-%m-%d}' for d in gap.index[gap > 0.01]]}; readings that count as none: {odd['no reading']}, not believed: {odd['not believed']}")


if __name__ == "__main__":
    jobs = {"fit": fit, "past": past, "live": check_live}
    if len(sys.argv) != 2 or sys.argv[1] not in jobs:
        sys.exit(__doc__)
    jobs[sys.argv[1]]()
