"""Download and tidy the five-minute inputs for the short-range price test.

    python scripts/build_intraday.py     (needs backfill_nyiso.py)
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import intraday, panel  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402

if __name__ == "__main__":
    t = time.time()
    nyiso.fetch(["rt_lbmp_5min", "load_5min", "rt_reserves", "events"], "2023-01", "2026-11")
    nyiso.fetch_portal_range("lookahead", "2025-12-01", "2025-12-31")
    nyiso.fetch_portal_range("lookahead", "2026-01-01", "2026-11-30")
    tables = intraday.build_silver()
    for name, frame in tables.items():
        print(f"{name:10s} {len(frame):>9,} rows")
    p = panel.build()
    grid = intraday.five_minute_grid(tables["rt5"]["nyc"], p["rt_lbmp"])
    grid.columns = [f"rt_{5 * (k + 1):02d}" for k in range(12)]
    gap = (grid.mean(axis=1) - p["rt_lbmp"]).abs()
    print(f"five-minute bins against the official hourly price: median gap ${gap.median():.4f}, largest ${gap.max():.2f}; hours filled with the hourly price: {grid.attrs['replaced_hours']}")
    p = p.join(grid)
    p["nyiso_lookahead"] = intraday.lookahead_for_hour(tables["lookahead"], p.index)
    have = p["nyiso_lookahead"].notna()
    print(f"NYISO look-ahead available for {int(have.sum()):,} hours from {p.index[have][0].tz_convert('America/New_York'):%Y-%m-%d}; missing since then: {int((~have[have.idxmax():]).sum())}")
    p.to_parquet(bronze.SILVER / "panel_zone_j_5min.parquet")
    print(f"{time.time() - t:.0f}s")
