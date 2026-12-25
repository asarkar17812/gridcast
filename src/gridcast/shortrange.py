"""Score a short-range price forecast by what it earns, against having none.

A forecast gives, for every hour t, the expected real-time price of hours
t ... t+4 using only ``intraday.features`` for t. It is refitted each month on
hours that ended at least a day before the month began.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from typing import Callable

import numpy as np
import pandas as pd

from gridcast import dispatch
from gridcast.battery import Battery, cash_flow, optimise
from gridcast.intraday import LEADS

# (training inputs, training prices for leads 0-4, inputs to forecast) -> prices for leads 0-4
FitPredict = Callable[[pd.DataFrame, pd.DataFrame, pd.DataFrame], np.ndarray]
COSTS = (0.0, 5.0)
MODES = ("fixed schedule", "price bids")


def targets(p: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({k: p["rt_lbmp"].shift(-k) for k in range(LEADS)})


def rolling_forecast(fit_predict: FitPredict, x: pd.DataFrame, p: pd.DataFrame, year: int) -> pd.DataFrame:
    """Twelve monthly refits. Training rows end before the month; each row of the
    month must be forecast on its own (tests check that no forecast uses its neighbours)."""
    y, day, parts = targets(p), p["local_day"], []
    for month in pd.period_range(f"{year}-01", f"{year}-12", freq="M"):
        train = (day < month.start_time - pd.Timedelta(days=2)) & y.notna().all(axis=1)
        now = (day >= month.start_time) & (day <= month.end_time)
        if now.any():
            out = np.asarray(fit_predict(x[train].copy(), y[train].copy(), x[now].copy()), dtype=float)
            parts.append(pd.DataFrame(out, index=x.index[now], columns=range(LEADS)))
    f = pd.concat(parts)
    if f.shape[1] != LEADS or not np.isfinite(f.to_numpy()).all():
        raise ValueError("forecast must be finite for every hour and lead")
    return f


def _run(job):
    mode, cost, view, options, dam, rt, bins, day, hour, nodes, weight = job
    b = Battery(throughput_cost=cost)
    if mode == "fixed schedule":
        return dispatch.fixed_schedule(view, dam, rt, day, b)
    if mode == "price bids":
        return dispatch.price_bids(view, dam, bins, day, hour, nodes, weight, b, **options)
    d = np.unique(day, return_inverse=True)[1]
    if mode == "best hourly":
        return np.bincount(d, cash_flow(*optimise(rt, d, b), rt, b))
    fine, flat, d5 = Battery(power_mw=b.power_mw / 12, throughput_cost=cost), bins.ravel(), np.repeat(d, 12)
    return np.bincount(d5, cash_flow(*optimise(flat, d5, fine), flat, fine))


def battery_value(views: dict[str, np.ndarray], p: pd.DataFrame, history: pd.DataFrame, options: dict[str, dict] | None = None) -> dict:
    """Daily cash flow for every view, dispatch mode and wear cost, plus both perfect-foresight bounds.

    ``history`` supplies the usual spread of actual over day-ahead price by hour.
    A view named in ``options`` is run as price bids only, with those settings.
    """
    if history["local_day"].max() >= p["local_day"].min():
        raise ValueError("price history overlaps the scored period")
    nodes, weight = dispatch.ratio_nodes((history["rt_lbmp"] / history["dam_lbmp"]).to_numpy(), history["local_hour"].to_numpy())
    bins = p[[f"rt_{5 * (k + 1):02d}" for k in range(12)]].to_numpy()
    rest = (p["dam_lbmp"].to_numpy(), p["rt_lbmp"].to_numpy(), bins, p["local_day"].to_numpy(), p["local_hour"].to_numpy(), nodes, weight)
    options = options or {}
    jobs = {
        (name, mode, c): (mode, c, v, options.get(name, {}), *rest)
        for name, v in views.items() for mode in MODES for c in COSTS
        if mode == "price bids" or name not in options
    }
    jobs |= {("perfect foresight", mode, c): (mode, c, None, {}, *rest) for mode in ("best hourly", "best 5-minute") for c in COSTS}
    with ProcessPoolExecutor(16) as pool:
        return dict(zip(jobs, pool.map(_run, jobs.values())))


def weekly_interval(gain: np.ndarray, base: np.ndarray, draws: int = 4000) -> tuple[float, float, float]:
    """sum(gain) / sum(base) with a 95% interval from resampling whole weeks."""
    week = np.arange(len(gain)) // 7
    g, b = np.bincount(week, gain), np.bincount(week, base)
    pick = np.random.default_rng(0).integers(0, len(g), (draws, len(g)))
    low, high = np.quantile(g[pick].sum(1) / b[pick].sum(1), [0.025, 0.975])
    return float(g.sum() / b.sum()), float(low), float(high)
