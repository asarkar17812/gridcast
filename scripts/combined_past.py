"""Gridcast's combined forecast of 10:00 on the days of the load model's test of 2026, in the shape of that test's results.

    python scripts/together.py keep FOLDER              the forecasts, every number learnt from earlier months only
    python scripts/combined_past.py --kept FOLDER       four files in data/audit

Its parts were chosen on 2025 and 2026, so this confirms nothing. The clean test of 2026 is the frozen model's (data/audit/load_2026.json).
The days, the hours, the opponents and the arithmetic are that test's, and its figures must come out again here, or nothing is written:

- combined_2026.json         as load_2026.json: against NYISO's forecast, the simple rules and the frozen model, by kind of hour and by month
- combined_days_2026.json    as load_days_2026.json: by how high NYISO expects the day's load to peak
- combined_by_day_2026.json  as load_by_day_2026.json: mean misses of each day
- combined_levels_2026.json  as load_levels_2026.json: Gridcast's own 5%, 50% and 95% level for each hour, nothing of NYISO's
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import load_by_day  # noqa: E402
import load_days  # noqa: E402
import load_levels  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

YEAR, COMBINED, FROZEN = 2026, "combined", "frozen model"
OPERATOR, BENCHMARK, SIMPLE = "ISO as published", "ISO, bias removed (benchmark)", "ISO, stronger simple rule"  # the names in load_2026.json
RULES = {OPERATOR: ls.published_iso, BENCHMARK: ls.debiased_iso, SIMPLE: ls.strong_iso}
FIRST = "2025-01-16"  # as in scripts/together.py
CAUTION = ("Made afterwards on past days, not saved in advance: Gridcast's combined forecast of 10:00 (docs/combined_2027.md) for January to November 2026, with every number learnt from earlier months only. "
           "Its parts were chosen on 2025 and 2026, so these figures are likely to be better than those of new days. ")
AUDIT = bronze.ROOT / "data" / "audit"


def by_kind(x: pd.DataFrame, f: dict[str, pd.DataFrame]) -> dict:
    """The combined forecast against each other one, and by month beside the simple rule that was fixed first."""
    out = {f"against {'benchmark' if name == BENCHMARK else name}": ls.compare(x, {name: f[name], COMBINED: f[COMBINED]}, name) for name in f if name != COMBINED}
    z = x.loc[f[COMBINED].index]
    z = z[ls.usable(z)]
    out["by month"] = {str(month): {"final": ls.summary(rows["load"], f[COMBINED].loc[rows.index]), "benchmark": ls.summary(rows["load"], f[BENCHMARK].loc[rows.index])}
                       for month, rows in z.groupby(z["local_day"].dt.to_period("M"))}
    return out


def by_peak(x: pd.DataFrame, f: dict[str, pd.DataFrame]) -> dict:
    z = x.loc[f[COMBINED].index]
    z = z[ls.usable(z)]
    peak, out = z["iso_day_max"], {}
    for name, (low, high) in load_days.GROUPS.items():
        rows = z[(peak >= low) & (peak < high)]
        out[name] = {"days": int(rows["local_day"].nunique()), "model": ls.summary(rows["load"], f[COMBINED].loc[rows.index]), "benchmark": ls.summary(rows["load"], f[BENCHMARK].loc[rows.index])}
    return out


def differs(found: dict, saved: dict, names: list[str]) -> list[str]:
    """What of the finished test does not come out again."""
    return [name for name in names if found[name]["hours"] != saved[name]["hours"] or abs(found[name]["mae"] - saved[name]["mae"]) > 1e-6]


def main(kept: Path) -> None:
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    x = x[x["local_day"] >= "2023-02-01"]  # as in load_check.py
    both = pd.read_parquet(kept / "recent_10.parquet").set_axis(ls.LEVELS, axis=1)
    f = {name: ls.rolling_forecast(rule, x, YEAR) for name, rule in RULES.items()}
    f[FROZEN] = pd.read_parquet(bronze.SILVER / f"load_model_{YEAR}.parquet").set_axis(ls.LEVELS, axis=1)
    f[COMBINED] = both.loc[f[FROZEN].index]

    # the finished test and the study of the combined forecast must give their figures again
    test = json.loads((AUDIT / f"load_{YEAR}.json").read_text(encoding="utf-8"))["against benchmark"]["all hours"]
    z = x.loc[f[FROZEN].index]
    z = z[ls.usable(z)]
    here = {name: ls.summary(z["load"], q.loc[z.index]) for name, q in f.items()}
    wrong = differs(here, test | {FROZEN: test["FINAL MODEL (average of three)"]}, [*RULES, FROZEN])
    study = json.loads((AUDIT / "together.json").read_text(encoding="utf-8"))["as it will run"]["2025 and 2026"]["10:00, against today's"]
    s = x.loc[both.index]
    s = s[ls.usable(s) & (s["local_day"] >= FIRST)]
    again = ls.summary(s["load"], both.loc[s.index])
    if again["hours"] != study["hours"] or abs(again["mae"] - study["mean error"][1]) > 1e-4:
        wrong.append(f"{COMBINED}, in the study")
    if wrong:
        sys.exit("not the figures of the finished test: " + ", ".join(wrong))

    kinds, peaks = by_kind(x, f), by_peak(x, f)
    days = load_by_day.by_day(x, {"gridcast": f[COMBINED], "operator": f[OPERATOR], "simple_rule": f[SIMPLE], "frozen": f[FROZEN]})
    shown = f[COMBINED][list(load_levels.SHOWN.values())].set_axis(list(load_levels.SHOWN), axis=1)
    hourly = load_levels.levels(shown, x["local_day"], x["local_hour"])
    text = lambda v: json.dumps(v, indent=1, default=float) + "\n"  # noqa: E731
    files = {
        f"combined_{YEAR}.json": text({"note": CAUTION + f"The shape is that of load_{YEAR}.json, on the same hours."} | kinds),
        f"combined_days_{YEAR}.json": text({"note": CAUTION + f"The shape is that of load_days_{YEAR}.json."} | peaks),
        f"combined_by_day_{YEAR}.json": text({"note": CAUTION + "Mean miss of the middle forecast in MW over each day's usable hours, for the combined forecast (gridcast), NYISO's forecast as published (operator), "
                                              "the stronger simple rule (simple_rule) and the model frozen on 24 December 2026 (frozen), and the number of hours inside the combined forecast's 90% range.", "year": YEAR} | days),
        f"combined_levels_{YEAR}.json": load_levels.written(CAUTION + "For each hour the 5%, 50% and 95% level in MW, rounded to 1 MW. 'start' is the start of the hour in UTC, 'hour' the hour of the day in New York. "
                                                            "Nothing of NYISO's forecast, of the simple rules or of the load is in this file.", YEAR, hourly)}
    for name, content in files.items():
        (AUDIT / name).write_text(content, encoding="utf-8", newline="\n")
        print(f"data/audit/{name}: {len(content):,} characters")
    print(days["all"])
    for other in f:
        if other == COMBINED:
            continue
        print(f"against {other}")
        for part, r in kinds[f"against {'benchmark' if other == BENCHMARK else other}"].items():
            r, was = r[COMBINED], r[other]
            print(f"  {part:<30} {was['mae']:6.1f} -> {r['mae']:6.1f} MW  " + "  ".join(f"{what} {r[g][0]:+.1%} ({r[g][1]:+.1%} to {r[g][2]:+.1%})" for what, g in (("miss", "mae_gain"), ("range loss", "pinball_gain"))) + f"  in 90% {r['cover_90']:.1%}")
    for name, r in peaks.items():
        print(f"  {name:<20} {r['days']} days, in 50, 80, 90%: " + ", ".join(f"{r['model'][c]:.0%}" for c in ("cover_50", "cover_80", "cover_90")) + f", mean error {r['model']['mae']:.0f}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--kept", type=Path, required=True)
    main(a.parse_args().kept)
