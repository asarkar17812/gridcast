"""Evening forecast: each hour of today's load by itself? The one rerun fixed in docs/evening_hourly.md.

    python scripts/evening_hourly.py            the two questions, by the rule on the page
    python scripts/evening_hourly.py after      what the page lists as shown and deciding nothing
    python scripts/evening_hourly.py checked    two comparisons an independent check asked for, after the results

It needs what scripts/structure.py recent needs (scripts/old_years.py, then scripts/structure.py fit 2011-01 2019-12) and the
bulletins of scripts/fresher_bulletin.py fetch. Results go to data/audit/evening_hourly.json: cuts in percent and losses in MW,
none of NYISO's values. Exploratory: 2025 and January to November 2026 have been looked at many times.
"""
from __future__ import annotations

import json
import sys
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
import fresher_bulletin  # noqa: E402
import same_day  # noqa: E402
import structure  # noqa: E402
from gridcast import evening, today  # noqa: E402
from gridcast import load_score as ls  # noqa: E402

AUDIT = four_ideas.ROOT / "data" / "audit" / "evening_hourly.json"
EVENING, MORNING = evening.MADE_AT, today.MADE_AT
LEAST = 0.02  # the smallest cut over all hours that passes
FIRST = "2024-01"  # the gains forecast from here on; 2024 is only learnt from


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
    terms = same_day.load_terms(x, live_21, MORNING).join(w["since"])[list(today.WEIGHTS)]
    live_6 = structure.published(x, live_21, terms, today.WEIGHTS, today.CAP, MORNING)
    out = {"the same-day forecast on top of it, with the same start in 2024 on both sides": all_cases.table(w["morning"](same_start)[k], w["morning"](now)[k], x[k]),
           "the same-day forecast on top of it, against the same-day forecast with its published weights": all_cases.table(w["morning"](new)[k], live_6[k], x[k])}
    out = {name: t | {"does not suffer": does_not_suffer(t)} for name, t in out.items()}
    record("asked for by an independent check", out)
    for name, t in out.items():
        line(name, t)
        print(f"     September to November {t['September to November']['cut'][0]:+.1%} ({t['September to November']['cut'][1]:+.1%} to {t['September to November']['cut'][2]:+.1%})   does not suffer: {t['does not suffer']}")


if __name__ == "__main__":
    {"": main, "after": after, "checked": checked}.get("".join(sys.argv[1:]), lambda: sys.exit(__doc__))()
