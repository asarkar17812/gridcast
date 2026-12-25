"""Two-part spike forecast: P(spike) x size when it happens + (1 - P) x calm-hours gap.

Everything is modelled as g = (real-time price - day-ahead price) / S, where S is
the day's mean day-ahead price, and every price-like input is divided by S too, so
doubling all prices doubles the forecast. All hours and all five leads share one
model, with a few terms that let the effect of the latest gap fade with the lead.

A "spike" is g above a threshold. No threshold is right, so the forecast averages
three (0.25, 0.5 and 1 times S). For each one:
  P     mean of a ridge logistic regression and a small LightGBM classifier
  size  ridge on the last 30-minute and 3-hour gaps only, sizes capped at 6 S and
        rescaled so that the cap does not lower the average
  calm  ridge on all inputs, kept between -0.6 S and the threshold
Bounds: day-ahead price less 75% to 5 x max(day-ahead price, S / 2).
"""
import lightgbm as lgb
import numpy as np

THRESHOLDS, CAP, L2, LEADS = (0.25, 0.5, 1.0), 6.0, 200.0, 5
TREES = dict(objective="binary", learning_rate=0.04, num_leaves=8, min_data_in_leaf=400, lambda_l2=20, bagging_fraction=0.7, bagging_freq=1,
             feature_fraction=0.6, seed=0, deterministic=True, force_row_wise=True, num_threads=4, verbose=-1)


def _squash(v):
    """Linear near zero, logarithmic for spikes."""
    return np.arcsinh(2 * np.clip(np.nan_to_num(v), -100, 100)) / 2


def _design(x, usual):
    """Inputs (hours, leads, columns), day-ahead prices (hours, leads) and the scale S."""
    dam = x[[f"dam_{k}" for k in range(LEADS)]].to_numpy(float)
    known = np.isfinite(dam)
    near = np.where(known, dam, 0).sum(1) / np.maximum(known.sum(1), 1)
    S = x["dam_day_mean"].to_numpy(float)
    S = np.where(np.isfinite(S) & (S > 1), S, np.where(known.any(1), np.maximum(near, 1), usual))
    dam = np.where(known, dam, S[:, None])

    def ratio(v):
        return _squash(v.to_numpy(float) / S)

    def plain(c, default=0.0):
        v = x[c].to_numpy(float)
        return np.where(np.isfinite(v), v, default)

    load = np.maximum(plain("iso_0", 5500.0), 1.0)
    now = np.stack([
        ratio(x["gap_mean_30"]), ratio(x["gap_mean_180"]), ratio((x["price_max_60"] - x["dam_back2"]).clip(lower=0)),
        ratio(x["price_std_60"]), ratio(x["spread_std_week"]), ratio(x["spread_day"]), ratio(x["reserve_last"]),
        np.clip(plain("load_miss") / load, -0.1, 0.1) * 10, np.clip(plain("load_miss_change") / load, -0.1, 0.1) * 10,
        plain("load_peak_ratio", 0.7) - 0.7, plain("storm_alert"),
        ratio(x["nyc_over_capitl"]), ratio(x["nyc_over_west"]), ratio(x["nyc_over_longil"]),
    ], axis=1)
    rows = []
    for k in range(LEADS):
        h, one = 2 * np.pi * (plain("hour") + k) / 24, np.ones(len(x))
        own = [np.sin(h), np.cos(h), np.sin(2 * h), np.cos(2 * h), dam[:, k] / S - 1, one * (k == 0), one * (k - 2) / 2]
        rows.append(np.hstack([now, now[:, :3] * (k - 2) / 2, now[:, :2] * (k == 0), np.stack(own, 1)]))
    return np.stack(rows, 1), dam, S


def _scaler(X):
    s = X.std(0)
    return X.mean(0), np.where(s > 1e-6, s, 1.0)


def _ridge(X, y, l2):
    m, s = _scaler(X)
    A, y0 = (X - m) / s, y.mean()
    b = np.linalg.solve(A.T @ A + l2 * np.eye(A.shape[1]), A.T @ (y - y0))
    return lambda Q: y0 + (Q - m) / s @ b


def _logistic(X, y, l2):
    m, s = _scaler(X)
    A = np.hstack([np.ones((len(X), 1)), (X - m) / s])
    P = l2 * np.eye(A.shape[1])
    P[0, 0] = 0
    b = np.zeros(A.shape[1])
    b[0] = np.log(y.mean() / (1 - y.mean()))

    def chance(e):
        return 1 / (1 + np.exp(-np.clip(e, -30, 30)))

    def loss(c):
        e = A @ c
        return np.logaddexp(0, e).sum() - y @ e + c @ P @ c / 2

    now = loss(b)
    for _ in range(40):  # Newton with step halving; plain Newton diverged in some months at threshold 1
        p = chance(A @ b)
        step = np.linalg.solve((A * (p * (1 - p))[:, None]).T @ A + P, A.T @ (y - p) - P @ b)
        size = 1.0
        while (new := loss(b + size * step)) > now and size > 1e-6:
            size /= 2
        if new > now:
            break
        b, gain, now = b + size * step, now - new, new
        if gain < 1e-7 * (1 + abs(now)):
            break
    return lambda Q: chance(b[0] + (Q - m) / s @ b[1:])


def fit_predict(xt, yt, x):
    usual = xt["dam_day_mean"].median()
    usual = float(usual) if np.isfinite(usual) and usual > 1 else 30.0
    X, dam_t, S_t = _design(xt, usual)
    Q, dam, S = _design(x, usual)
    g = ((yt.to_numpy(float) - dam_t) / S_t[:, None]).ravel()
    ok = np.isfinite(g)
    A, g, B = X.reshape(-1, X.shape[2])[ok], g[ok], Q.reshape(-1, Q.shape[2])
    total = np.zeros(len(B))
    for thr in THRESHOLDS:
        spike = g > thr
        if spike.sum() < 50:  # too few to learn from: forecast the day-ahead price plus the calm part
            total += np.clip(_ridge(A, np.clip(g, -1, thr), L2)(B), -0.6, thr)
            continue
        hit = spike.astype(float)
        p = (_logistic(A, hit, L2)(B) + lgb.train(TREES, lgb.Dataset(A, hit), 120).predict(B, num_threads=4)) / 2
        capped = np.minimum(g[spike], CAP)
        size = np.clip(_ridge(A[spike][:, :2], capped, 5 * L2)(B[:, :2]), thr, CAP) * g[spike].mean() / capped.mean()
        calm = np.clip(_ridge(A[~spike], np.maximum(g[~spike], -1.0), L2)(B), -0.6, thr)
        total += p * size + (1 - p) * calm
    f = dam + S[:, None] * total.reshape(dam.shape) / len(THRESHOLDS)
    return np.clip(f, dam - 0.75 * np.abs(dam), 5 * np.maximum(dam, S[:, None] / 2))
