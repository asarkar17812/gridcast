"""Boosted trees on scale-free inputs: expected real-time price for the hour being bid for and the four after it.

Everything in dollars is divided by the day-ahead price of the hour being
forecast, so the model learns "how far above or below day-ahead", never a price
level. One small LightGBM model per lead, averaged over three seeds. A forecast
may only rise with the recent real-time gap. Settings were chosen by
cross-validated forecast error within 2023, not by battery earnings.
"""
import lightgbm as lgb
import numpy as np
import pandas as pd

LEADS = 5
HIGHEST_GAP = 4.0  # training prices above 5x day-ahead count as 5x; their average excess is added back
BOUNDS = (0.3, 3.0)  # final forecast as a multiple of the size from scale(): the day-ahead price, or 30% of the day's mean if higher
SEEDS, ROUNDS = (7, 8, 9), 100
RISING = {"gap_last", "gap_15", "gap_30", "gap_60", "gap_180", "back3"}
PARAMS = dict(objective="regression", learning_rate=0.03, num_leaves=8, min_data_in_leaf=250, lambda_l2=50.0,
              feature_fraction=0.6, bagging_fraction=0.7, bagging_freq=1, max_bin=127,
              deterministic=True, force_col_wise=True, num_threads=4, verbosity=-1)


def scale(x, usual):
    """Day-ahead price of each target hour, the size gaps are measured in, and the day's mean.

    A missing price takes its nearest neighbour in the same row, then the day's
    mean, then ``usual``. The size stays above 30% of the day's mean so that a
    day-ahead price near zero cannot blow up a ratio.
    """
    dam = x[[f"dam_{k}" for k in range(LEADS)]].astype(float).ffill(axis=1).bfill(axis=1).to_numpy()
    mean = x["dam_day_mean"].to_numpy(dtype=float)
    mean = np.where(np.isfinite(mean), mean, np.where(np.isfinite(dam[:, 0]), dam[:, 0], usual))
    dam = np.where(np.isfinite(dam), dam, mean[:, None])
    return dam, np.maximum(np.maximum(dam, 0.3 * mean[:, None]), 1e-3 * usual), mean


def inputs(x, k, dam, size, mean):
    v, s = {c: x[c].to_numpy(dtype=float) for c in x}, size[:, k]
    f = {"gap_last": v["gap_last"] / s, "back3": v["spread_back3"] / s}
    f |= {f"gap_{m}": v[f"gap_mean_{m}"] / s for m in (15, 30, 60, 180)}
    f |= {"std_60": v["price_std_60"] / s, "max_180": v["price_max_180"] / s}
    f |= {"day_spread": v["spread_day"] / s, "same_hour": v["spread_same_hour"] / s, "week_std": v["spread_std_week"] / s}
    f |= {"load_miss": v["load_miss"] / v["iso_0"], "load_change": v["load_miss_change"] / v["iso_0"], "peak_ratio": v["load_peak_ratio"]}
    f |= {"shape": dam[:, k] / mean, "step": dam[:, k] / size[:, 0]}
    return pd.DataFrame(f).replace([np.inf, -np.inf], np.nan)


def fit_predict(xt, yt, x):
    usual = float(np.nanmedian(xt["dam_0"]))
    dam_t, size_t, mean_t = scale(xt, usual)
    dam, size, mean = scale(x, usual)
    out = np.empty(size.shape)
    raw = (yt.to_numpy(dtype=float) - dam_t) / size_t
    gap = np.clip(raw, -1.0, HIGHEST_GAP)
    lost = (raw - gap).mean()  # keeps the forecast a mean
    for k in range(LEADS):
        f, now = inputs(xt, k, dam_t, size_t, mean_t), inputs(x, k, dam, size, mean)
        params = PARAMS | {"monotone_constraints": [int(c in RISING) for c in f]}
        models = [lgb.train(params | {"seed": s}, lgb.Dataset(f, gap[:, k]), ROUNDS) for s in SEEDS]
        out[:, k] = np.mean([m.predict(now) for m in models], axis=0) + lost
    out = dam + size * out
    return np.clip(out, np.minimum(dam, BOUNDS[0] * size), BOUNDS[1] * size)
