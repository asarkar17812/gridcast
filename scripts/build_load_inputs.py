"""Download and tidy the inputs of the load model.

    python scripts/build_load_inputs.py     (needs backfill_nyiso.py, backfill_weather.py and run_baselines.py)
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import load_inputs  # noqa: E402
from gridcast.ingestion import bronze, nyiso, weather  # noqa: E402

if __name__ == "__main__":
    t = time.time()
    if not weather.read_nbm_uploads():
        # without them every weather bulletin would count as in time, also the late ones
        sys.exit("The upload times of the weather bulletins are missing. Run scripts/backfill_weather.py first.")
    for year in range(2023, 2027):
        for report in ("iso_weather", "solar_forecast"):
            nyiso.fetch_portal_range(report, f"{year}-01-01", "2026-11-30" if year == 2026 else f"{year}-12-31")
    weather.fetch_yearly("2023-01-01", "2026-11-30")
    load_inputs.build_silver()
    p, tables = load_inputs.load_silver()
    x = load_inputs.build(p, tables)
    x.to_parquet(bronze.SILVER / "load_inputs.parquet")
    print(f"{len(x):,} hours, {x.shape[1]} columns, {time.time() - t:.0f}s")
    days = x.groupby("local_day")[["iso", "nyiso_tmax", "blend_tmax", "solar"]].first()
    late = days.isna().groupby(days.index.year).sum()
    print("days without an input that was out by 10:00 on D-1:")
    print(late.rename(columns={"iso": "ISO load", "nyiso_tmax": "NYISO weather", "blend_tmax": "NWS weather", "solar": "solar"}).to_string())
