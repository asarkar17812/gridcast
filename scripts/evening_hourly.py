"""Evening forecast: each hour of today's load by itself? The one rerun fixed in docs/evening_hourly.md.

    python scripts/evening_hourly.py            the two questions, by the rule on the page
    python scripts/evening_hourly.py after      what the page lists as shown and deciding nothing
    python scripts/evening_hourly.py checked    two comparisons an independent check asked for, after the results
    python scripts/evening_hourly.py fit        the fixed numbers a live forecast would use, and how they do on the years they were fitted on
    python scripts/evening_hourly.py live       whether src/gridcast/evening_gains.py moves every day as this script does with the same numbers

It needs what scripts/structure.py recent needs (scripts/old_years.py, then scripts/structure.py fit 2011-01 2019-12) and the
bulletins of scripts/fresher_bulletin.py fetch. Results go to data/audit/evening_hourly.json: cuts in percent and losses in MW,
none of NYISO's values. Exploratory: 2025 and January to November 2026 have been looked at many times.
"""
from __future__ import annotations

import json
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
import fresher_bulletin  # noqa: E402
import same_day  # noqa: E402
import structure  # noqa: E402
from gridcast import evening, evening_gains, today  # noqa: E402
from gridcast import load_score as ls  # noqa: E402

AUDIT = four_ideas.ROOT / "data" / "audit" / "evening_hourly.json"
EVENING, MORNING = evening.MADE_AT, today.MADE_AT
LEAST = 0.02  # the smallest cut over all hours that passes
FIRST = "2024-01"  # the gains forecast from here on; 2024 is only learnt from
# The same-day forecast's published weights when this study was made. They were fitted again on top of the new evening forecast
# afterwards, so today.WEIGHTS no longer holds them.
SAME_DAY_BEFORE = {"today": 0.319, "today, next hours": 0.202, "today, warm": 0.114, "late yesterday": 0.033, "warm dry": 0.181, "cold dry": -0.203, "warm wet": 0.131, "warm cloud": 0.013}


def known(miss: pd.DataFrame, made_at: int = EVENING) -> pd.DataFrame:
    """What is known at 21:00 of the misses of the forecast of 10:00 when day D (a row) is forecast, as ``structure.known`` gives
    it, but with the repair: a missing hour takes the miss of the hour before, in the order of the hours from 00:00 two days
    before to 19:00 the day before. With no earlier hour it counts as no miss. A day's mean is taken over the hours it has."""
    if made_at != EVENING:
        raise ValueError("only the evening forecast is rerun here")
    hours = pd.concat([miss.shift(2).add_prefix("D-2, hour "), miss.shift(1).loc[:, : made_at - 2].add_prefix("D-1, hour ")], axis=1)
    means = [miss.mean(axis=1).shift(k).fillna(0.0).rename(f"D-{k}, mean") for k in range(3, 8)]
    return pd.concat([hours.ffill(axis=1).fillna(0.0), *means], axis=1)


@contextmanager
def repaired():
    """Run the other study's code with ``known`` above in place of its own. Nothing else of it is changed."""
    before, structure.known = structure.known, known
    try:
        yield
    finally:
        structure.known = before


def world() -> dict:
    """2024 to November 2026: what both sides see, and the evening and same-day forecasts as they run today, as screened in
    scripts/fresher_bulletin.py (forecasts E and "both together" there), with weights fitted again every month."""
    base, x, _ = four_ideas.load()
    runs = all_cases.bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    fresh = fresher_bulletin.counted(fresher_bulletin.stored())
    corrections = evening_fit.candidate() - base  # the two weather corrections of 10:00
    news, load = fresher_bulletin.evening_terms(x, runs, used, fresh), all_cases.load_terms(x, base, EVENING)
    now = corrections + four_ideas.moved(base, x, news.join(load))
    since = fresher_bulletin.morning_terms(x, runs, fresh, fresh)
    morning = lambda start: same_day.moved(start, x, same_day.load_terms(x, start, MORNING).join(since), MORNING)  # noqa: E731
    return {"x": x, "base": base, "corrections": corrections, "news": news, "load": load, "evening": now, "morning": morning, "since": since}


def new_evening(w: dict, before: tuple | None, gap: tuple | None = None) -> pd.DataFrame:
    """The forecast of 10:00 moved by a gain for every known hour, then by the weather news as today, plus the corrections of 10:00.
    ``before``: the old years to learn from as well. ``gap``: the last hours missing, as in ``structure.hourly_gain``."""
    with repaired():
        gained = structure.hourly_gain(w["x"], w["base"], EVENING, FIRST, before, gap)
    return w["corrections"] + four_ideas.moved(gained, w["x"], w["news"])


def old_years() -> tuple:
    with repaired():
        return structure.old_misses(structure.PLAIN, EVENING)


def passes(table: dict) -> bool:
    """The rule for the new evening forecast."""
    return bool(table["better in all cases"] and table["all hours"]["cut"][0] >= LEAST)


def does_not_suffer(table: dict) -> bool:
    """The rule for the same-day forecast on top of it."""
    ten = [n for n in table if n not in ("all hours", "5% of hours forecast highest", "better in all cases")]
    return bool(table["all hours"]["cut"][0] > 0 and table["June to August"]["cut"][0] > 0 and all(table[n]["cut"][2] >= 0 for n in ten))


def record(name: str, result: dict) -> None:
    old = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    AUDIT.write_text(json.dumps(old | {name: result}, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


def line(name: str, t: dict) -> None:
    cut = lambda c: f"{c['cut'][0]:+.1%} ({c['cut'][1]:+.1%} to {c['cut'][2]:+.1%})"  # noqa: E731
    if "all hours" in t:
        print(f"{name}:\n     " + "  ".join(f"{n} {t[n]['cut'][0]:+.1%}" for n in t if isinstance(t[n], dict)))
        print(f"     all hours {cut(t['all hours'])}  June to August {cut(t['June to August'])}  9,000 MW or more {cut(t['9,000 MW or more'])}")
    else:
        print(f"{name}: {cut(t)}")


def main() -> None:
    w = world()
    x, k = w["x"], w["x"]["local_hour"] >= MORNING
    new = new_evening(w, old_years())
    first = all_cases.table(new, w["evening"], x)
    second = all_cases.table(w["morning"](new)[k], w["morning"](w["evening"])[k], x[k])
    screened = json.loads((AUDIT.parent / "fresher_bulletin.json").read_text(encoding="utf-8"))
    for mine, name in ((first, "E: the evening forecast with the bulletin of 19:00, against the evening forecast"), (second, "both together, against the same-day forecast")):
        if abs(mine["all hours"]["loss"][0] - screened[name]["all hours"]["loss"][1]) > 1e-6:
            raise SystemExit(f"The opponent is not the forecast that was screened: {name}")
    out = {"the new evening forecast, against the evening forecast as it runs today": first | {"passes": passes(first)},
           "the same-day forecast on top of it, against the same-day forecast as it runs today": second | {"does not suffer": does_not_suffer(second)}}
    record("the two questions", out)
    for name, t in out.items():
        line(name, t)
    print(f"passes: {passes(first)}   the same-day forecast does not suffer: {does_not_suffer(second)}")


def after() -> None:
    """Shown, and deciding nothing."""
    w = world()
    x, before = w["x"], old_years()
    new, now = new_evening(w, before), w["evening"]
    live = structure.published(x, w["base"], w["news"].join(w["load"]), evening.WEIGHTS, 1.0) + w["corrections"]
    rule = all_cases.rule_at_21(x)[0]
    all_hours = lambda a, b, rows=None: all_cases.table(a if rows is None else a[rows], b if rows is None else b[rows], x if rows is None else x[rows])["all hours"]  # noqa: E731
    scored = ls.usable(x) & x["local_day"].dt.year.isin(four_ideas.SCORED)
    inside = lambda q: float(((x["load"] >= q.iloc[:, 0]) & (x["load"] <= q.iloc[:, -1]))[scored].mean())  # noqa: E731
    out = {
        "against the evening forecast with its published weights": all_cases.table(new, live, x),
        "against the forecast of 10:00": all_hours(new, w["base"]),
        "the evening forecast as it runs today, against the forecast of 10:00": all_hours(now, w["base"]),
        "against the simple rule made at 21:00": all_hours(new, rule),
        "by six hours": {f"{h}:00 to {h + 5}:59": all_hours(new, now, x["local_hour"].between(h, h + 5)) for h in range(0, 24, 6)},
        "with gains that learn from 2024 on alone": all_cases.table(new_evening(w, None), now, x),
        "with the hour of 19:00 missing, against the evening forecast with every hour": all_cases.table(new_evening(w, before, (1, "carried")), now, x),
        "share of hours inside the 90% range": {"the evening forecast as it runs today": inside(now), "the new evening forecast": inside(new)},
    }
    record("shown, deciding nothing", out)
    for name, t in out.items():
        if name == "by six hours":
            for block, c in t.items():
                line(f"  {block}", c)
        elif name.startswith("share"):
            print(name, {n: round(v, 4) for n, v in t.items()})
        else:
            line(name, t)


def checked() -> None:
    """Asked for by an independent check, after the results. Deciding nothing."""
    w = world()
    x, k = w["x"], w["x"]["local_hour"] >= MORNING
    new, now = new_evening(w, old_years()), w["evening"]
    # In 2024, which is only learnt from, today's evening forecast as screened is still the forecast of 10:00 with its corrections,
    # while the new one is already moved by the gains. So the two same-day forecasts learnt from different starts.
    same_start = new.where(x["local_day"].dt.year >= four_ideas.SCORED[0], now)
    live_21 = structure.published(x, w["base"], w["news"].join(w["load"]), evening.WEIGHTS, 1.0) + w["corrections"]
    terms = same_day.load_terms(x, live_21, MORNING).join(w["since"])[list(SAME_DAY_BEFORE)]
    live_6 = structure.published(x, live_21, terms, SAME_DAY_BEFORE, today.CAP, MORNING)
    out = {"the same-day forecast on top of it, with the same start in 2024 on both sides": all_cases.table(w["morning"](same_start)[k], w["morning"](now)[k], x[k]),
           "the same-day forecast on top of it, against the same-day forecast with its published weights": all_cases.table(w["morning"](new)[k], live_6[k], x[k])}
    out = {name: t | {"does not suffer": does_not_suffer(t)} for name, t in out.items()}
    record("asked for by an independent check", out)
    for name, t in out.items():
        line(name, t)
        print(f"     September to November {t['September to November']['cut'][0]:+.1%} ({t['September to November']['cut'][1]:+.1%} to {t['September to November']['cut'][2]:+.1%})   does not suffer: {t['does not suffer']}")


def fixed_numbers(w: dict) -> dict:
    """The numbers a live forecast would use, each fitted once on every usable day to November 2026 and rounded: the gains (with
    2011 to 2019), the weather weights on top of the forecast moved by gains that had not seen the day, and the same-day
    forecast's weights on top of that evening forecast."""
    x, base, before, good = w["x"], w["base"], old_years(), ls.usable(w["x"])
    quarter = (base.iloc[:, -1] - base.iloc[:, 0]) / 4
    solve = lambda a, target, penalty: np.linalg.solve(a.T @ a + penalty * np.eye(a.shape[1]), a.T @ target)  # noqa: E731
    miss, size = structure.by_day(x, same_day.misses(x, base)), structure.by_day(x, quarter)
    z, gains = known(miss), {}
    for h in range(24):
        ok, more = miss[h].notna().to_numpy(), before[1][h].notna().to_numpy()
        a, y, weight = np.vstack([before[0][more], z[ok].to_numpy()]), np.r_[before[1].loc[more, h], miss.loc[ok, h]], np.r_[before[2].loc[more, h], size.loc[ok, h]]
        gains[h] = [round(float(g), 4) for g in structure.gains(a, y, weight, structure.PENALTY[EVENING])]
    with repaired():
        unseen = structure.hourly_gain(x, base, EVENING, FIRST, before)  # every day moved by gains fitted on earlier days only
    news = w["news"].fillna(0).clip(-3, 3)
    weather = {name: round(float(v), 3) for name, v in zip(news, solve(news[good].to_numpy(), four_ideas.shares(unseen, x)[1][good].to_numpy(), four_ideas.PENALTY))}
    evening_unseen = w["corrections"] + unseen.add(np.clip(news.to_numpy() @ np.array(list(weather.values())), -1, 1) * quarter, axis=0)
    terms = same_day.load_terms(x, evening_unseen, MORNING).join(w["since"]).fillna(0).clip(-3, 3)[list(today.WEIGHTS)]
    k = (good & (x["local_hour"] >= MORNING)).to_numpy()
    morning = {name: round(float(v), 3) for name, v in zip(terms, solve(terms[k].to_numpy(), same_day.misses(x, evening_unseen).to_numpy()[k], four_ideas.PENALTY))}
    return {"known": list(z.columns), "gains": gains, "weather": weather, "same day": morning}


def with_fixed_numbers(w: dict, numbers: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The evening and the same-day forecast as they would run with ``numbers``, for every day."""
    x, base = w["x"], w["base"]
    quarter = (base.iloc[:, -1] - base.iloc[:, 0]) / 4
    z = known(structure.by_day(x, same_day.misses(x, base)))
    table = np.array([numbers["gains"][h] for h in range(24)])
    move = pd.DataFrame(np.clip(table[:, 0] + z[numbers["known"]].to_numpy() @ table[:, 1:].T, -structure.CAP, structure.CAP), index=z.index, columns=range(24))
    place = pd.MultiIndex.from_arrays([x["local_day"], x["local_hour"]])
    shift = pd.Series(move.stack(future_stack=True).reindex(place).to_numpy(), index=x.index).fillna(0.0)
    news = np.clip(w["news"].fillna(0).clip(-3, 3)[list(numbers["weather"])].to_numpy() @ np.array(list(numbers["weather"].values())), -1, 1)
    at_21 = w["corrections"] + base.add((shift + news) * quarter, axis=0)
    terms = same_day.load_terms(x, at_21, MORNING).join(w["since"])[list(numbers["same day"])]
    return at_21, structure.published(x, at_21, terms, numbers["same day"], today.CAP, MORNING)


def fit() -> None:
    w = world()
    x, k = w["x"], w["x"]["local_hour"] >= MORNING
    numbers = fixed_numbers(w)
    new_21, new_6 = with_fixed_numbers(w, numbers)
    live_21 = structure.published(x, w["base"], w["news"].join(w["load"]), evening.WEIGHTS, 1.0) + w["corrections"]
    live_6 = structure.published(x, live_21, same_day.load_terms(x, live_21, MORNING).join(w["since"])[list(SAME_DAY_BEFORE)], SAME_DAY_BEFORE, today.CAP, MORNING)
    out = {"numbers": {"weather": numbers["weather"], "same day": numbers["same day"], "largest gain": float(np.abs(np.array(list(numbers["gains"].values()))[:, 1:]).max())},
           "evening, against the evening forecast with its published weights": all_cases.table(new_21, live_21, x),
           "same day, against the same-day forecast with its published weights": all_cases.table(new_6[k], live_6[k], x[k])}
    record("with the fixed numbers, both sides fitted on these years", out)
    (AUDIT.parent / "evening_hourly_numbers.json").write_text(json.dumps(numbers, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(out["numbers"])
    for name in list(out)[1:]:
        line(name, out[name])
        c = out[name]["September to November"]["cut"]
        print(f"     September to November {c[0]:+.1%} ({c[1]:+.1%} to {c[2]:+.1%})")


def live() -> None:
    """The model file against this script, for every day from January 2024 to November 2026: the same known misses and the same
    moves by load and by weather news? Only the rule for a frozen meter may differ: the file drops three equal values in a row."""
    w = world()
    x, base = w["x"], w["base"]
    numbers = {"known": evening_gains.KNOWN, "gains": {h: list(evening_gains.GAINS[h]) for h in range(24)}, "weather": evening_gains.WEATHER, "same day": today.WEIGHTS}
    here = with_fixed_numbers(w, numbers)[0] - w["corrections"] - base  # the move by load and news, in MW
    load = x["load"].where(ls.usable(x))
    miss = evening_gains.misses(load, base.iloc[:, ls.MIDDLE], base.iloc[:, 0], base.iloc[:, -1])
    frozen = int((miss.isna() & load.notna()).sum())
    seen = evening_gains.known(evening_gains.by_day(miss, x["local_day"], x["local_hour"]))
    quarter, there = (base.iloc[:, -1] - base.iloc[:, 0]) / 4, pd.Series(np.nan, index=x.index)
    for day, rows in x.groupby("local_day").groups.items():
        there[rows] = evening_gains.move(x.loc[rows, "local_hour"].to_numpy(), seen.loc[day]) + np.clip(w["news"].loc[rows].fillna(0).clip(-3, 3)[list(evening_gains.WEATHER)].to_numpy() @ np.array(list(evening_gains.WEATHER.values())), -1, 1)
    gap = (there * quarter - here.iloc[:, ls.MIDDLE]).abs()
    days = int((gap.groupby(x["local_day"]).max() > 0.005).sum())
    print(f"{x['local_day'].nunique()} days, largest difference {gap.max():.4f} MW, days that differ by more than 0.005 MW: {days}, hours dropped as a frozen meter that the script kept: {frozen}")


if __name__ == "__main__":
    {"": main, "after": after, "checked": checked, "fit": fit, "live": live}.get("".join(sys.argv[1:]), lambda: sys.exit(__doc__))()
