"""How much is it worth to revise the battery plan during the day?

    python scripts/headroom_check.py     (needs backfill_nyiso.py)

Real-time bids close 75 minutes before the hour, so when hour t is decided the
last complete price is that of hour t-3. Each policy re-plans the rest of the
day before every hour and executes only the next one. Scored on 2025 only.

- day-ahead plan: fixed at 10:00 on D-1, never revised
- feedback: day-ahead price plus the part of the last known real-time spread
  expected to persist (one slope per lag, estimated on 2023-24)
- "knows next k hours": the real price for hours t to t+k-1, day-ahead price
  beyond. Unattainable: an upper bound on what short-horizon accuracy is worth.
  The one-hour case is a weak planner, not proof that one hour is worthless: it
  assumes prices return to the day-ahead level right after and sells out early.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import baselines as bl  # noqa: E402
from gridcast import battery, panel  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

LAST_KNOWN = 3  # hours before the hour being decided


def replan(job):
    """Simulate one policy over all days at once, one LP per hour of the day."""
    kind, kappa, rt, dam, spread_known, slopes, day, position = job
    b = battery.Battery(throughput_cost=kappa)
    charge, discharge = np.zeros(len(rt)), np.zeros(len(rt))
    level = np.full(day.max() + 1, b.start_mwh)
    for now in range(position.max() + 1):
        rest = np.isin(day, day[position == now]) & (position >= now)
        ahead = position[rest] - now
        view = dam[rest].copy()
        if kind == "feedback":
            at_now = np.zeros(day.max() + 1)
            at_now[day[position == now]] = spread_known[position == now]
            view += slopes[ahead] * at_now[day[rest]]
        else:
            view = np.where(ahead < kind, rt[rest], view)
        c, d = battery.optimise(view, day[rest], b, start=level[day[rest]])
        rows = np.flatnonzero(rest)[ahead == 0]
        charge[rows], discharge[rows] = c[ahead == 0], d[ahead == 0]
        level[day[rows]] += b.eta_charge * charge[rows] - discharge[rows] / b.eta_discharge
        level = np.clip(level, 0, b.energy_mwh)
    assert np.allclose(level, b.start_mwh, atol=1e-5)
    return np.bincount(day, battery.cash_flow(charge, discharge, rt, b))


if __name__ == "__main__":
    p = panel.build(end="2025-12-31")
    dam = p["dam_lbmp"].where(p["dam_posted"], bl.days_ago(p["dam_lbmp"], 1))
    spread = p["rt_lbmp"] - p["dam_lbmp"]
    fit = p["local_day"].dt.year < 2025
    low, high = spread[fit].quantile([0.01, 0.99])
    tame = spread.clip(low, high)
    slopes = np.array([np.polyfit(tame.shift(LAST_KNOWN + k)[fit].dropna(), tame[fit][tame.shift(LAST_KNOWN + k)[fit].notna()], 1)[0] for k in range(25)])
    print("share of the last known spread expected to persist, 0/1/2/6/12 hours ahead:", slopes[[0, 1, 2, 6, 12]].round(2))

    use = (~fit).to_numpy()
    day = p.groupby("local_day").ngroup().to_numpy()[use]
    day -= day[0]
    position = p.groupby("local_day").cumcount().to_numpy()[use]
    rt, known = p["rt_lbmp"].to_numpy()[use], tame.shift(LAST_KNOWN).to_numpy()[use]
    plan = dam.to_numpy()[use]
    kinds = {"feedback": "feedback", "knows next hour": 1, "knows next 2 hours": 2, "knows next 3 hours": 3, "knows next 4 hours": 4}
    costs = [0.0, 5.0]
    jobs = {(n, k): (kind, k, rt, plan, known, slopes, day, position) for n, kind in kinds.items() for k in costs}
    with ProcessPoolExecutor(4) as pool:
        cash = dict(zip(jobs, pool.map(replan, jobs.values())))

    rng = np.random.default_rng(0)
    week = np.arange(day.max() + 1) // 7
    pick = rng.integers(0, week.max() + 1, (4000, week.max() + 1))
    result = {"slopes": slopes.tolist()}
    for k in costs:
        b = battery.Battery(throughput_cost=k)
        best = np.bincount(day, battery.cash_flow(*battery.optimise(rt, day, b), rt, b))
        fixed = np.bincount(day, battery.cash_flow(*battery.optimise(plan, day, b), rt, b))
        print(f"\n2025, ${k:g}/MWh: perfect foresight ${best.sum() / 1e3:.0f}k; day-ahead plan ${fixed.sum() / 1e3:.0f}k ({fixed.sum() / best.sum():.0%})")
        block = {"perfect_foresight": best.sum(), "day_ahead_plan": fixed.sum()}
        for n in kinds:
            gap, base = np.bincount(week, cash[n, k] - fixed), np.bincount(week, best)
            lo, hi = np.quantile(gap[pick].sum(1) / base[pick].sum(1), [0.025, 0.975])
            share = gap.sum() / base.sum()
            block[n] = {"usd": cash[n, k].sum(), "gain_over_day_ahead": [share, lo, hi]}
            print(f"  {n:20s} ${cash[n, k].sum() / 1e3:.0f}k ({cash[n, k].sum() / best.sum():.0%}); gain over day-ahead plan {share:+.1%} of perfect foresight (95% {lo:+.1%} to {hi:+.1%})")
        result[f"cost_{k:g}"] = block
    out = bronze.ROOT / "data" / "audit" / "headroom.json"
    out.write_text(json.dumps(result, indent=1, default=float), encoding="utf-8", newline="\n")
