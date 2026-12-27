"""When to trust the load model: its errors by how high the operator expects the day's load to peak.

    python scripts/load_days.py --year 2026

Needs load_check.py for the same year. It reads the model's forecasts
saved there and makes only the benchmark again, so it is a closer look at a
finished test and not a new one.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

GROUPS = {"below 8,000 MW": (0, 8000), "8,000 to 9,000 MW": (8000, 9000), "9,000 MW or more": (9000, 1e9)}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--year", type=int, required=True)
    year = a.parse_args().year
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    x = x[x["local_day"] >= "2023-02-01"]
    model = pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet").set_axis(ls.LEVELS, axis=1)
    benchmark = ls.rolling_forecast(ls.debiased_iso, x, year)
    z = x.loc[model.index]
    z = z[ls.usable(z)]
    result = {}
    print("ISO forecast peak     days   MAE model / benchmark   inside 90% range, model / benchmark")
    for name, (low, high) in GROUPS.items():
        rows = z[(z["iso_day_max"] >= low) & (z["iso_day_max"] < high)]
        new, old = (ls.summary(rows["load"], f.loc[rows.index]) for f in (model, benchmark))
        result[name] = {"days": int(rows["local_day"].nunique()), "model": new, "benchmark": old}
        print(f"{name:20s} {result[name]['days']:5d}   {new['mae']:6.1f} / {old['mae']:6.1f}         {new['cover_90']:.0%} / {old['cover_90']:.0%}")
    (bronze.ROOT / "data" / "audit" / f"load_days_{year}.json").write_text(json.dumps(result, indent=1, default=float), encoding="utf-8", newline="\n")
