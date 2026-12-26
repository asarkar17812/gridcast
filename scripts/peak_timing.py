"""Offline test of two-hour battery timing using archived NYC load forecasts only.

Run with --silver pointing to the private tables produced by the load backtest.
Print aggregate results only. No refitting or policy search.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gridcast.battery import Battery, fixed_clock, state_of_charge  # noqa: E402
from gridcast.load_score import usable  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

STARTS = np.arange(5, 21)
FIRST = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2026-12-01")  # exclusive


def read_archives(folder):
    bounds = [t.tz_localize(EASTERN).tz_convert("UTC") for t in (FIRST, END)]
    filters = [("valid_time", ">=", bounds[0]), ("valid_time", "<", bounds[1])]
    x = pd.read_parquet(folder / "load_inputs.parquet", columns=["decision_time", "iso", "load"], filters=filters)
    median = pd.concat([
        pd.read_parquet(folder / f"load_model_{year}.parquet", columns=["q50"], filters=filters)["q50"]
        for year in (2025, 2026)
    ])
    return x, median


def schedules(hour):
    """Net change in grid draw for each legal start, in ascending tie-break order."""
    b = Battery()
    charge, _ = fixed_clock(hour, b)
    active = (hour == STARTS[:, None]) | (hour == STARTS[:, None] + 1)
    discharge = active * (b.energy_mwh * b.eta_discharge / 2)
    if not (active.sum(axis=1) == 2).all() or (discharge * charge).any():
        raise ValueError("Invalid discharge window")
    if max(charge.max(), discharge.max()) > b.power_mw:
        raise ValueError("Power limit exceeded")
    day = np.zeros(len(hour), dtype=int)
    for row in discharge:
        soc = state_of_charge(charge, row, day, b)
        if soc.min() < -1e-8 or soc.max() > b.energy_mwh + 1e-8 or abs(soc[-1] - b.start_mwh) > 1e-8:
            raise ValueError("Infeasible state of charge")
    return charge - discharge


def choose(prediction, net):
    """The first minimum is the earliest tied start. No measured load enters."""
    return int(np.argmin((prediction + net).max(axis=1)))


def score_days(x, median, first=FIRST, end=END):
    """One paired result per complete New York day, including both autumn 01:00s."""
    grid = pd.date_range(first, end, tz=EASTERN, freq="h", inclusive="left")
    utc = grid.tz_convert("UTC")
    for index in (x.index, median.index):
        if index.tz is None or not index.isin(utc).all():
            raise ValueError("Expected timezone-aware hourly timestamps inside the test period")
    # A missing or ambiguous hour invalidates the whole day for both forecasts.
    rows = x[~x.index.duplicated(keep=False)].reindex(utc)
    rows["q50"] = median[~median.index.duplicated(keep=False)].reindex(utc)
    local_day = grid.tz_localize(None).normalize()
    deadline = (local_day - pd.Timedelta(days=1) + pd.Timedelta(hours=10)).tz_localize(EASTERN)
    rows["ok"] = (usable(rows) & np.isfinite(rows[["load", "iso", "q50"]]).all(axis=1)
                  & rows.decision_time.eq(deadline))
    results = []
    for day, part in rows.groupby(local_day):
        if not part.ok.all():
            continue
        net = schedules(part.index.tz_convert(EASTERN).hour.to_numpy())
        iso = choose(part.iso.to_numpy(), net)
        model = choose(part.q50.to_numpy(), net)
        actual = part.load.to_numpy()
        gain = (actual + net[iso]).max() - (actual + net[model]).max()
        results.append((day, len(part), STARTS[iso], STARTS[model], gain))
    return pd.DataFrame(results, columns=["day", "hours", "iso_start", "model_start", "gain"]).set_index("day")


def interval(gain):
    """Paired Monday–Sunday bootstrap, weighting each retained day equally."""
    weekly = gain.groupby(gain.index.to_period("W-SUN")).agg(["sum", "count"])
    pick = np.random.default_rng(0).integers(0, len(weekly), (4000, len(weekly)))
    draws = weekly["sum"].to_numpy()[pick].sum(1) / weekly["count"].to_numpy()[pick].sum(1)
    return np.quantile(draws, [.025, .975])


def report(days):
    expected = pd.date_range(FIRST, END, inclusive="left")
    excluded = expected.difference(days.index)
    print("Excluded dates", excluded.strftime("%Y-%m-%d").tolist())
    means = []
    for label, part in [("2025", days[days.index.year == 2025]),
                        ("Jan-Nov 2026", days[days.index.year == 2026]), ("Pooled", days)]:
        if part.empty:
            raise ValueError(f"No complete days for {label}")
        gain = part.gain
        low, high = interval(gain)
        changed = (part.iso_start != part.model_start).sum()
        wins, losses = (gain > 0).sum(), (gain < 0).sum()
        omitted = len(excluded) if label == "Pooled" else (excluded.year == part.index[0].year).sum()
        print(f"{label}  days {len(part)}  excluded {omitted}  hours {part.hours.sum()}  "
              f"day lengths {part.hours.value_counts().sort_index().to_dict()}")
        print(f"  different start {changed}  different peak {wins + losses}  "
              f"lower {wins}  higher {losses}  different start same peak {changed - wins - losses}")
        print(f"  mean peak reduction {gain.mean():+.6f} MW  95% interval [{low:+.6f}, {high:+.6f}]")
        means.append(gain.mean())
    # The last interval is pooled. Positive period means imply a positive pooled mean.
    advance = min(means[:2]) > 0 and low > 0
    print("ADVANCE" if advance else "STOP")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--silver", type=Path, default=ROOT / "data/silver")
    report(score_days(*read_archives(parser.parse_args().silver)))
