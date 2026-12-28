"""Do the inputs of the load model hold anything that came out after 10:00 on the day before? A check on the real tables.

    python scripts/look_ahead_check.py [--every 1]

For each day of the test, January to November 2026 (or one day in so many): replace every value published after that
day's deadline with nonsense, build all inputs again, and compare. The inputs of the day and of all days before it must
stay the same, bit by bit, and later ones must change. tests/test_load.py does the same on made-up tables.

Published means: the posting time of NYISO's files, the upload time of a weather bulletin, and for load two hours after
the hour began, which is an assumption. Needs build_load_inputs.py. Prints the outcome and saves nothing.
All 333 days take about six minutes on four cores.
"""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import load_inputs  # noqa: E402
from gridcast.ingestion import weather  # noqa: E402


@cache
def clean():
    p, tables = load_inputs.load_silver()
    return p, tables, load_inputs.build(p, tables).drop(columns="load")  # the load is what is forecast, not an input


def check(day: pd.Timestamp) -> tuple[list[str], int]:
    """The inputs of ``day`` or earlier that notice what came out too late, and how many inputs of later days do."""
    p, tables, x = clean()
    spoilt = load_inputs.build(*load_inputs.cut_after(p, tables, weather.decision_time(day))).drop(columns="load")
    known = x["local_day"] <= day
    early = [c for c in x if not x.loc[known, c].equals(spoilt.loc[known, c])]
    return early, sum(not x.loc[~known, c].equals(spoilt.loc[~known, c]) for c in x)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--every", type=int, default=1, help="check one day in so many")
    days = pd.date_range("2026-01-01", "2026-11-29", freq=f"{a.parse_args().every}D")  # the table ends on 30 November
    with ProcessPoolExecutor(4) as pool:
        found = dict(zip(days, pool.map(check, days, chunksize=4)))
    bad = {day: early for day, (early, later) in found.items() if early or not later}
    for day, early in bad.items():
        print(f"{day:%Y-%m-%d}: {early or 'no later input changed either, so this day tells nothing'}")
    print(f"{len(days)} days checked, {len(bad)} failed. Inputs: {len(clean()[2].columns)}, "
          f"of which at least {min(later for _, later in found.values())} changed on the days after")
    sys.exit(bool(bad))
