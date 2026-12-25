"""Short-range real-time price forecasts: expected price for hours t ... t+4 at bid close.

Each takes training inputs, training prices and the inputs to forecast, and must
forecast every row on its own. All were developed on 2023-24 only. ``MAIN`` earned
the most on 2024, averaged over both ways of running the battery and both wear
costs; it was fixed before anything was scored on 2025.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast.forecasters import linear, spikes, trees


def recent_gap(xt: pd.DataFrame, yt: pd.DataFrame, x: pd.DataFrame) -> np.ndarray:
    """Simple rule: day-ahead price plus the share of the last half hour's gap that usually persists."""
    low, high = xt["gap_mean_30"].quantile([0.01, 0.99])
    seen, now = xt["gap_mean_30"].fillna(0).clip(low, high), x["gap_mean_30"].fillna(0).clip(low, high)
    out = []
    for k in yt:
        gap = yt[k] - xt[f"dam_{k}"]
        out.append(x[f"dam_{k}"] + np.polyfit(seen, gap.clip(*gap.quantile([0.01, 0.99])), 1)[0] * now)
    return np.stack(out, axis=1)


MAIN = "boosted trees"
ALL = {
    MAIN: trees.fit_predict,
    "linear": linear.fit_predict,
    "spike-aware": spikes.fit_predict,
    "simple recent-gap rule": recent_gap,
}
