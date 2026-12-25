"""Score the day-ahead load model and its ranges.

    python scripts/load_check.py --year 2025   (development years: 2024, 2025)
    python scripts/load_check.py --year 2026   (final test, January to November)

Needs build_load_inputs.py. Rules fixed before 2026 was first scored: the models
were developed on 2023-25; the final one is their average because it cut range
loss most on 2024-25; the official benchmark is the ISO forecast with its recent
bias removed and ranges that widen with the forecast peak.

2026 was first scored on 24 December 2026. Afterwards only the intervals changed:
weeks now run Monday to Sunday in every slice. Forecasts and errors are the same.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import load_models  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

BENCHMARK, FINAL = "ISO, bias removed (benchmark)", "FINAL MODEL (average of three)"
METHODS = {
    "ISO as published": ls.published_iso,
    BENCHMARK: ls.debiased_iso,
    "ISO, stronger simple rule": ls.strong_iso,
    **load_models.PARTS,
}


def inputs() -> pd.DataFrame:
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    return x[x["local_day"] >= "2023-02-01"]  # the first month has no 28-day history


def run(job):
    return ls.rolling_forecast(METHODS[job[0]], inputs(), job[1])


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--year", type=int, required=True)
    year = a.parse_args().year
    x = inputs()
    with ProcessPoolExecutor(6) as pool:
        f = dict(zip(METHODS, pool.map(run, [(m, year) for m in METHODS])))
    f[FINAL] = sum(f[m] for m in load_models.PARTS) / len(load_models.PARTS)
    result = {"against benchmark": ls.compare(x, f, BENCHMARK)}
    print(f"===== {year}, gains against: {BENCHMARK}")
    ls.show(result["against benchmark"])
    for other in ("ISO as published", "ISO, stronger simple rule"):
        r = ls.compare(x, {other: f[other], FINAL: f[FINAL]}, other)
        result[f"against {other}"] = r
        for part in ("all hours", "June-August"):
            s = r[part][FINAL]
            print(f"\n  final model against '{other}', {part}: MAE cut {s['mae_gain'][0]:+.1%} [{s['mae_gain'][1]:+.1%}, {s['mae_gain'][2]:+.1%}], range loss cut {s['pinball_gain'][0]:+.1%} [{s['pinball_gain'][1]:+.1%}, {s['pinball_gain'][2]:+.1%}]", end="")

    z = x.loc[f[FINAL].index]
    z = z[ls.usable(z)]
    print("\n\n  by month: MAE final / benchmark, share of hours inside the final model's 90% range")
    result["by month"] = {}
    for month, rows in z.groupby(z["local_day"].dt.to_period("M")):
        new, old = (ls.summary(rows["load"], f[m].loc[rows.index]) for m in (FINAL, BENCHMARK))
        result["by month"][str(month)] = {"final": new, "benchmark": old}
        print(f"    {month}  {new['mae']:6.1f} / {old['mae']:6.1f}   {new['cover_90']:.0%}")
    f[FINAL].rename(columns=lambda q: f"q{round(q * 100):02d}").to_parquet(bronze.SILVER / f"load_model_{year}.parquet")
    (bronze.ROOT / "data" / "audit" / f"load_{year}.json").write_text(json.dumps(result, indent=1, default=float), encoding="utf-8", newline="\n")
