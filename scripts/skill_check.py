"""Is there anything to learn beyond simple rules? The same test the healthcare option faced.

    python scripts/skill_check.py     (needs backfill_nyiso.py and backfill_weather.py)

One plain ridge regression per clock hour, refitted monthly on past days only,
one specification, no tuning. Scored on 2025, the validation year. Fitted models
are never scored on 2026 here, so that year stays a clean test set.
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

p = panel.build(end="2025-12-31")
w = pd.read_parquet(bronze.SILVER / "weather_forecast.parquet")
w = w[w["source"] == "nbm"].drop_duplicates("valid_time").set_index("valid_time").reindex(p.index)
in_time = w["available_at"] <= p["decision_time"]
temp = w["temperature_2m"].where(in_time)
temp = temp.fillna(bl.days_ago(temp, 1))  # bulletin late: use the one issued a day earlier for the day before
dam = p["dam_lbmp"].where(p["dam_posted"], bl.days_ago(p["dam_lbmp"], 1))

day_mean = lambda s: s.groupby(p["local_day"]).transform("mean")  # noqa: E731
four_weeks = lambda s: pd.concat([bl.days_ago(s, 7 * k) for k in range(1, 5)], axis=1).mean(axis=1, skipna=False)  # noqa: E731
season = 2 * np.pi * p["local_day"].dt.dayofyear / 365.25
calendar = {f"dow{k}": (p["local_day"].dt.dayofweek == k).astype(float) for k in range(6)}
calendar |= {"sin": np.sin(season), "cos": np.cos(season)}
cold, hot = (15 - temp).clip(lower=0), (temp - 18).clip(lower=0)
weather = {"cold": cold, "hot": hot, "hot2": hot**2, "cold_day": day_mean(cold), "hot_day": day_mean(hot)}
load_lags = {
    "latest": bl.latest_same_hour(p["load"], p["decision_time"]),
    "week": bl.days_ago(p["load"], 7),
    "4 weeks": four_weeks(p["load"]),
}
iso = p["iso_load_forecast"]
spread = p["rt_lbmp"] - p["dam_lbmp"]  # fully published by the time it is used as a lag
price = {
    "dam": dam,
    "dam_day": day_mean(dam),
    "iso": iso,
    "spread_latest": bl.latest_same_hour(spread, p["decision_time"]),
    "spread_28d": bl.recent_profile(spread),
}


def rolling_ridge(target: pd.Series, features: dict, clip: bool = False, penalty: float = 10.0) -> pd.Series:
    """Forecast each month of 2025 from all days that ended before the month's first decision."""
    x = pd.DataFrame(features)
    ok = x.notna().all(axis=1) & target.notna()
    out = pd.Series(np.nan, index=x.index)
    hour, day = p["local_hour"], p["local_day"]
    for month in pd.period_range("2025-01", "2025-12", freq="M"):
        train = ok & (day < month.start_time - pd.Timedelta(days=1))
        score = (day >= month.start_time) & (day <= month.end_time) & x.notna().all(axis=1)
        y = target.clip(*target[train].quantile([0.01, 0.99])) if clip else target
        for h in range(24):
            a, b = train & (hour == h), score & (hour == h)
            mean, sd = x[a].mean(), x[a].std().replace(0, 1)
            za, zb = ((x[a] - mean) / sd).to_numpy(), ((x[b] - mean) / sd).to_numpy()
            level = y[a].mean()
            beta = np.linalg.solve(za.T @ za + penalty * np.eye(za.shape[1]), za.T @ (y[a] - level).to_numpy())
            out[b] = level + zb @ beta
    return out


rng = np.random.default_rng(0)


def weekly_interval(better: pd.Series, base: pd.Series):
    """Point and 95% interval for 1 - sum(better) / sum(base), resampling whole weeks."""
    week = ((better.index - better.index[0]).days // 7).to_numpy()
    n, d = np.bincount(week, better), np.bincount(week, base)
    pick = rng.integers(0, len(n), (4000, len(n)))
    draws = 1 - n[pick].sum(axis=1) / d[pick].sum(axis=1)
    return [float(1 - n.sum() / d.sum()), *map(float, np.quantile(draws, [0.025, 0.975]))]


def compare(name, target, options, model, rival):
    rows = (p["local_day"].dt.year == 2025) & pd.concat(options.values(), axis=1).notna().all(axis=1)
    table = {k: bl.score(target[rows], f[rows]) for k, f in options.items()}
    print(f"\n{name}, 2025, {int(rows.sum()):,} hours")
    for k, s in table.items():
        print(f"  {k:44s} MAE {s['mae']:7.2f}   RMSE {s['rmse']:7.2f}   bias {s['bias']:+7.2f}")
    err = {k: (options[k][rows] - target[rows]) for k in options}
    gain = {"mae": weekly_interval(err[model].abs(), err[rival].abs()), "mse": weekly_interval(err[model] ** 2, err[rival] ** 2)}
    for k, (m, lo, hi) in gain.items():
        print(f"  '{model}' cuts {k.upper()} against '{rival}' by {m:.1%} (95% interval {lo:.1%} to {hi:.1%})")
    return {"scores": table, "gain": {"model": model, "rival": rival, **gain}}


result = {}
own = rolling_ridge(p["load"], load_lags | weather | calendar)
corrected = iso + rolling_ridge(p["load"] - iso, {"iso": iso} | load_lags | weather | calendar)
AVERAGE, DEBIASED = "average of latest and last week", "ISO forecast + its 28-day mean error"
load_options = {
    "mean of last 4 same weekdays": load_lags["4 weeks"],
    "latest published same hour": load_lags["latest"],
    AVERAGE: (load_lags["latest"] + load_lags["week"]) / 2,
    "ridge, no ISO input": own,
    "ISO forecast": iso,
    DEBIASED: iso + bl.recent_profile(p["load"] - iso),
    "ISO forecast + ridge correction": corrected,
}
CORRECTED = "ISO forecast + ridge correction"
result["load_own_model"] = compare("load (MW)", p["load"], load_options, "ridge, no ISO input", AVERAGE)
result["load_vs_iso"] = compare("load (MW): against the grid operator", p["load"], load_options, CORRECTED, "ISO forecast")
result["load_vs_debiased_iso"] = compare("load (MW): against the operator with its bias removed", p["load"], load_options, CORRECTED, DEBIASED)
month = p["local_day"].dt.month
for name, months in {"January-June": range(1, 7), "July-December": range(7, 13), "June-August": range(6, 9)}.items():
    rows = (p["local_day"].dt.year == 2025) & month.isin(months)
    a, c = (bl.score(p.loc[rows, "load"], f[rows])["mae"] for f in (iso, corrected))
    result[f"load_vs_iso_{name}"] = {"iso_mae": a, "corrected_mae": c}
    print(f"  {name}: ISO {a:.0f} MW, corrected {c:.0f} MW ({c / a - 1:+.0%})")

shifted = dam + rolling_ridge(p["rt_lbmp"] - dam, price | weather | calendar, clip=True)
price_options = {"28-day mean for the hour": bl.recent_profile(p["rt_lbmp"]), "day-ahead price": dam,
                 "day-ahead + 28-day mean spread": dam + price["spread_28d"], "day-ahead + ridge spread": shifted}
result["price"] = compare("real-time price ($/MWh)", p["rt_lbmp"], price_options, "day-ahead + ridge spread", "day-ahead price")

LEVELS = np.array([0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95])
old, new = p[p["local_day"].dt.year < 2025], p["local_day"].dt.year == 2025


def hourly_quantiles(values: pd.Series) -> np.ndarray:
    """Quantiles by clock hour on 2023-24, laid out for the 2025 rows."""
    return values.groupby(old["local_hour"]).quantile(LEVELS).unstack().to_numpy()[p.loc[new, "local_hour"]]


base = dam[new].to_numpy()[:, None]
ranges = {
    "raw price": hourly_quantiles(old["rt_lbmp"]),
    "day-ahead price + spread": base + hourly_quantiles(old["rt_lbmp"] - dam[old.index]),
    "day-ahead price x ratio": base * hourly_quantiles(old["rt_lbmp"] / dam[old.index]),
}
result["price_ranges"] = {}
print("\nreal-time price ranges for 2025 from simple 2023-24 quantiles by hour")
for name, f in ranges.items():
    miss = p.loc[new, "rt_lbmp"].to_numpy()[:, None] - f
    inside = float(np.mean((miss[:, 0] >= 0) & (miss[:, -1] <= 0)))
    loss = float(np.maximum(LEVELS * miss, (LEVELS - 1) * miss).mean())
    result["price_ranges"][name] = {"pinball": loss, "coverage_90": inside}
    print(f"  {name:28s} mean pinball loss {loss:5.2f}   90% range covers {inside:.1%}")

use = (p["local_day"].dt.year == 2025).to_numpy()
day = p.groupby("local_day").ngroup().to_numpy()[use]
day = day - day[0]
rt = p["rt_lbmp"].to_numpy()[use]
dates = pd.DatetimeIndex(p["local_day"].unique())
dates = dates[dates.year == 2025]
for kappa in [0.0, 5.0, 10.0]:
    b = battery.Battery(throughput_cost=kappa)
    cash = {}
    for name, plan in {"perfect foresight": p["rt_lbmp"], "day-ahead price": dam, "day-ahead + ridge spread": shifted}.items():
        c, d = battery.optimise(plan.to_numpy()[use], day, b)
        cash[name] = pd.Series(np.bincount(day, battery.cash_flow(c, d, rt, b)), index=dates)
    gap = cash["day-ahead + ridge spread"] - cash["day-ahead price"]
    m, lo, hi = weekly_interval(cash["perfect foresight"] - gap, cash["perfect foresight"])
    result[f"battery_cost_{kappa:g}"] = {"usd": {k: float(v.sum()) for k, v in cash.items()}, "gain_share_of_oracle": [m, lo, hi]}
    print(f"\nbattery 2025, ${kappa:g}/MWh: " + ", ".join(f"{k} ${v.sum() / 1e3:.0f}k" for k, v in cash.items()))
    print(f"  model plan minus day-ahead plan: {m:+.1%} of perfect foresight (95% interval {lo:+.1%} to {hi:+.1%})")

out = bronze.ROOT / "data" / "audit" / "skill.json"
out.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
print(f"\nweather bulletins too late for the decision in 2023-25: {int(p.loc[~in_time, 'local_day'].nunique())} days")
