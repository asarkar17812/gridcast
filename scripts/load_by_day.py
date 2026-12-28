"""A finished test of the load model, day by day: each day's mean miss of the model, of the operator's forecast and of the
stronger simple rule.

    python scripts/load_by_day.py --year 2026

Needs load_check.py for the same year. It reads the model's forecasts saved there and makes the two others again, as
load_check.py made them, so it is a closer look at a finished test and not a new one. The result,
data/audit/load_by_day_YEAR.json, has the shape of the daily score in forecasts/README.md: for each day the number of usable hours,
the three mean misses of the middle forecast in MW, and the number of hours inside the model's 90% range. It holds no forecast, no
load and no hourly figure, and a day with fewer than 12 usable hours gets no means, because a mean over few hours would come close
to an hourly figure. The means over all hours are those of data/audit/load_YEAR.json.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

ENOUGH_HOURS = 12  # as in scripts/daily_score.py
OTHERS = {"operator": ls.published_iso, "simple_rule": ls.strong_iso}  # the names of the daily score: NYISO's forecast as published, and the stronger simple rule


def by_day(x: pd.DataFrame, forecasts: dict[str, pd.DataFrame]) -> dict:
    """``forecasts`` holds the seven levels of each method for the same hours, with the model under "gridcast"."""
    z = x.loc[forecasts["gridcast"].index]
    z = z[ls.usable(z)]
    y = z["load"].to_numpy()
    miss = {name: np.abs(f.loc[z.index].to_numpy()[:, ls.MIDDLE] - y) for name, f in forecasts.items()}
    q = forecasts["gridcast"].loc[z.index].to_numpy()
    inside = (y >= q[:, 0]) & (y <= q[:, -1])
    days, total = [], {name: 0.0 for name in forecasts}
    for day, where in pd.Series(np.arange(len(z)), index=z["local_day"].to_numpy()).groupby(level=0):
        rows = where.to_numpy()
        for name in forecasts:
            total[name] += float(miss[name][rows].sum())
        few = len(rows) < ENOUGH_HOURS
        days.append({"day": f"{day:%Y-%m-%d}", "hours": len(rows), "mean_miss_mw": None if few else {name: round(float(miss[name][rows].mean()), 2) for name in forecasts},
                     "hours_in_90": None if few else int(inside[rows].sum())})
    return {"days": days, "all": {"days": len(days), "hours": len(z), "mean_miss_mw": {name: round(total[name] / len(z), 2) for name in forecasts}, "hours_in_90": int(inside.sum())}}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--year", type=int, required=True)
    year = a.parse_args().year
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    x = x[x["local_day"] >= "2023-02-01"]  # as in load_check.py
    model = pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet").set_axis(ls.LEVELS, axis=1)
    out = by_day(x, {"gridcast": model} | {name: ls.rolling_forecast(method, x, year) for name, method in OTHERS.items()})
    whole = json.loads((bronze.ROOT / "data" / "audit" / f"load_{year}.json").read_text(encoding="utf-8"))
    known = {"gridcast": whole["against ISO as published"]["all hours"]["FINAL MODEL (average of three)"], "operator": whole["against ISO as published"]["all hours"]["ISO as published"],
             "simple_rule": whole["against ISO, stronger simple rule"]["all hours"]["ISO, stronger simple rule"]}
    for name, summary in known.items():  # the test is finished: this must give its figures again, or it is another test
        if summary["hours"] != out["all"]["hours"] or abs(summary["mae"] - out["all"]["mean_miss_mw"][name]) > 0.006:
            sys.exit(f"{name}: {out['all']['mean_miss_mw'][name]} MW over {out['all']['hours']} hours here, {summary['mae']:.2f} MW over {summary['hours']} in load_{year}.json")
    note = (f"A test on past days, not forecasts saved in advance: the load model's test of {year}, day by day. Mean miss of the middle forecast in MW over each day's usable hours, for the model "
            "(gridcast), NYISO's forecast as published (operator) and the stronger simple rule (simple_rule), and the number of hours inside the model's 90% range. A day with fewer than "
            f"{ENOUGH_HOURS} usable hours has no means. Made by scripts/load_by_day.py from the forecasts of scripts/load_check.py.")
    path = bronze.ROOT / "data" / "audit" / f"load_by_day_{year}.json"
    path.write_text(json.dumps({"note": note, "year": year} | out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{out['all']['days']} days, {out['all']['hours']} hours: " + ", ".join(f"{name} {v} MW" for name, v in out["all"]["mean_miss_mw"].items()) + f"; inside the 90% range {out['all']['hours_in_90'] / out['all']['hours']:.1%}")
    print(f"days without means: {sum(d['mean_miss_mw'] is None for d in out['days'])}; written to {path.relative_to(bronze.ROOT).as_posix()}")
