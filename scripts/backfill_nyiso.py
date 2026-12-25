"""Download the NYISO hourly reports and write one silver Parquet per report.

Days missing from the legacy monthly zips are filled from the OASIS portal.

    python scripts/backfill_nyiso.py [--start 2023-01] [--end 2026-12]
"""
import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast.ingestion import bronze, nyiso  # noqa: E402

HOURLY = ["load", "dam_lbmp", "rt_lbmp", "load_forecast"]


def build(job):
    report, start, end = job
    frame = nyiso.load(report, start, end)
    holes = nyiso.missing_days(frame, start, end)
    found = [r for r in (nyiso.fetch_portal_day(report, d) for d in holes) if r]
    if found:
        frame = pd.concat([frame, *(nyiso.parse_month(report, r) for r in found)], ignore_index=True)
    path = bronze.SILVER / f"nyiso_{report}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, index=False)
    return report, len(frame), path.stat().st_size, len(holes), len(found)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", default="2023-01")
    p.add_argument("--end", default="2026-12")
    a = p.parse_args()
    t = time.time()
    rows = nyiso.fetch(HOURLY, a.start, a.end)
    print(f"bronze: {len(rows)} files, {sum(r['bytes'] for r in rows) / 1e6:.1f} MB, {time.time() - t:.0f}s")
    with ProcessPoolExecutor(4) as pool:
        for report, n, size, holes, found in pool.map(build, [(r, a.start, a.end) for r in HOURLY]):
            print(f"silver: {report:14s} {n:>9,} rows  {size / 1e6:.1f} MB  days missing from legacy: {holes}, filled from portal: {found}")
    print(f"total {time.time() - t:.0f}s")
