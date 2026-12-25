"""Seasonal-persistence backtest and battery headroom for Zone J.

    python scripts/run_baselines.py        (needs scripts/backfill_nyiso.py first)

No parameter is estimated here. The fixed-clock hours were set by hand before
any price was looked at, but they happen to be about the best pair on 2023-25,
so read that policy as a well-chosen schedule, not a naive one.
2026 means January to November throughout.

"Day-ahead market optimum" is a benchmark, not a policy: day-ahead bids close at
05:00 on D-1 and prices post around 09:32, so nobody can bid knowing them.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import baselines as bl  # noqa: E402
from gridcast import battery, panel  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

p = panel.build()
p.to_parquet(bronze.SILVER / "panel_zone_j.parquet")
missing = p[["load", "dam_lbmp", "rt_lbmp", "iso_load_forecast"]].isna().sum().to_dict()
late_dam = int(p.loc[~p.dam_posted, "local_day"].nunique())
late_iso = int(p.loc[p.iso_file_age_days > 0, "local_day"].nunique())
print(f"panel {len(p):,} hours; missing {missing}")
print(f"days when the usual file came after the 10:00 decision: day-ahead prices {late_dam}, ISO forecast {late_iso}")
dam_known = p["dam_lbmp"].where(p["dam_posted"], bl.days_ago(p["dam_lbmp"], 1))  # late: use the day before

period = p["local_day"].dt.year.astype(str)
YEARS = sorted(set(period))
masks = {y: period == y for y in YEARS}

forecasts = {
    "load": {
        "ISO forecast (posted D-1)": p["iso_load_forecast"],
        "latest published same hour": bl.latest_same_hour(p["load"], p["decision_time"]),
        "same hour last week": bl.days_ago(p["load"], 7),
        "[rolling 24 h only] previous day": bl.days_ago(p["load"], 1),
    },
    "rt_lbmp": {
        "day-ahead price": dam_known,
        "latest published same hour": bl.latest_same_hour(p["rt_lbmp"], p["decision_time"]),
        "same hour last week": bl.days_ago(p["rt_lbmp"], 7),
        "28-day mean for the hour": bl.recent_profile(p["rt_lbmp"]),
        "[rolling 24 h only] previous day": bl.days_ago(p["rt_lbmp"], 1),
    },
}
result = {"panel_hours": len(p), "missing": missing, "late_days": {"dam": late_dam, "iso_forecast": late_iso}, "forecast": {}, "battery": {}}
print("columns: " + " | ".join(masks))
for target, options in forecasts.items():
    common = pd.concat(options.values(), axis=1).notna().all(axis=1)  # same hours for every method
    table = {name: {k: bl.score(p.loc[common & m, target], f[common & m]) for k, m in masks.items()} for name, f in options.items()}
    result["forecast"][target] = table
    print(f"\n{target}: MAE" + ("  (WAPE)" if target == "load" else "  (RMSE)"))
    for name, row in table.items():
        cells = [f"{s['mae']:8.1f} ({s['wape']:5.1%})" if target == "load" else f"{s['mae']:7.2f} ({s['rmse']:6.1f})" for s in row.values()]
        print(f"  {name:34s}" + "  ".join(cells))

day = p.groupby("local_day").ngroup().to_numpy()
rt, dam = p["rt_lbmp"].to_numpy(), p["dam_lbmp"].to_numpy()
last_known = bl.latest_same_hour(p["rt_lbmp"], p["decision_time"]).fillna(p["dam_lbmp"]).to_numpy()
profile = bl.recent_profile(p["rt_lbmp"]).fillna(p["dam_lbmp"]).to_numpy()
day_masks = {k: m.groupby(p["local_day"]).first().to_numpy() for k, m in masks.items()}
rng = np.random.default_rng(0)


def share_interval(gap, oracle, draws=4000):
    """95% interval for sum(gap)/sum(oracle), resampling whole weeks. Within-year sampling noise only."""
    starts = range(0, len(gap), 7)
    g, o = (np.array([x[i : i + 7].sum() for i in starts]) for x in (gap, oracle))
    pick = rng.integers(0, len(g), (draws, len(g)))
    return np.quantile(g[pick].sum(axis=1) / o[pick].sum(axis=1), [0.025, 0.975])


for kappa in [0.0, 5.0, 10.0]:
    b = battery.Battery(throughput_cost=kappa)
    plan_dam = battery.optimise(dam_known.to_numpy(), day, b)
    plans = {
        "perfect foresight": (battery.optimise(rt, day, b), rt),
        "plan on day-ahead price, settle real-time": (plan_dam, rt),
        "day-ahead market optimum (not biddable)": (battery.optimise(dam, day, b), dam),
        "plan on 28-day mean price": (battery.optimise(profile, day, b), rt),
        "plan on last known price": (battery.optimise(last_known, day, b), rt),
        "fixed clock": (battery.fixed_clock(p["local_hour"].to_numpy(), b), rt),
    }
    daily = {k: np.bincount(day, battery.cash_flow(c, d, price, b)) for k, ((c, d), price) in plans.items()}
    oracle = daily["perfect foresight"]
    print(f"\nbattery 20 MWh / 10 MW, ${kappa:g}/MWh charged on both charge and discharge: SIMULATED cash flow, $k (% of real-time perfect foresight)")
    block = {}
    for name, x in daily.items():
        block[name] = {k: {"usd": float(x[m].sum()), "share": float(x[m].sum() / oracle[m].sum())} for k, m in day_masks.items()}
        print(f"  {name:46s}" + "  ".join(f"{r['usd'] / 1e3:5.0f} ({r['share']:4.0%})" for r in block[name].values()))
    test = day_masks["2026"]
    top = np.sort(oracle[test])[::-1]
    block["2026_concentration_top_5pct_days"] = float(top[: round(0.05 * len(top))].sum() / top.sum())
    print(f"  2026: best 5% of days hold {block['2026_concentration_top_5pct_days']:.0%} of perfect-foresight cash flow")
    lead = daily["plan on day-ahead price, settle real-time"]
    for rival in ["fixed clock", "plan on 28-day mean price"]:
        gap = lead[test] - daily[rival][test]
        lo, hi = share_interval(gap, oracle[test])
        mean = gap.sum() / oracle[test].sum()
        block[f"2026_day_ahead_minus_{rival}"] = {"share": float(mean), "low": float(lo), "high": float(hi)}
        print(f"  2026: day-ahead plan minus {rival} = {mean:.1%} of perfect foresight, 95% interval {lo:.1%} to {hi:.1%}")
    result["battery"][f"throughput_cost_{kappa:g}"] = block

out = bronze.ROOT / "data" / "audit" / "baselines.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
print(f"\nwrote {out.relative_to(bronze.ROOT).as_posix()}")
