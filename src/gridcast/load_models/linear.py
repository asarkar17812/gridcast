"""New York City day-ahead load: a ridge model of the ISO forecast's miss, a second model of how large
the miss tends to be, and ranges from standardised misses of months the models had not seen.

1. miss = load - ISO forecast. One ridge regression for all 24 hours; every coefficient is a smooth
   function of the clock hour, so neighbouring hours share strength. Recent data weighs more, hours
   with typically large misses weigh less.
2. size = expected |miss left over|, log-linear in heat, humidity, recent misses, weather-forecast
   disagreement, calendar and hour, fitted to leftovers from months left out of step 1.
3. range = middle + size * quantiles of (leftover / size), both from left-out months.

Temperature level comes from NYISO's own weather forecast. The National Blend enters only as its
departure from its own recent gap to NYISO and as the shape of the day, so a change in its bias
fades within three weeks. Bounds: every input is held within its training range, the correction
within +-CAP of the ISO forecast, and the size within what training supports.
"""
import numpy as np
import pandas as pd

LEVELS = np.array([0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95])
CFG = dict(
    ridge=200.0,  # shrinkage per day of data, on standardised inputs
    free=0.2,  # recent misses, the best-founded inputs, are shrunk this much as hard
    half_life=540.0,  # days until a day counts half
    weight_power=1.0,  # hours weigh 1 / expected size of miss
    harmonics=3,  # how finely a coefficient may vary over the day
    huber=2.5,  # misses beyond this many expected sizes count less
    size_ridge=10.0,
    hour_width=3.0,  # hours over which range shapes are pooled
    cap=0.08,  # largest correction, as a share of the ISO forecast
)
RECENT = ("morning", "day2", "week", "hour_week", "hour_month")


def _fill(a, b):
    return a.where(a.notna(), b)


def _soft(v, width):
    return width * np.logaddexp(0, v / width)


def signals(x):
    """Weather signals shared by both models. Nothing here looks at another row."""
    d = pd.DataFrame(index=x.index)
    hi = _fill(x["nyiso_tmax"], x["blend_tmax"] - x["gap_tmax_bias"].fillna(-0.3))
    lo = _fill(x["nyiso_tmin"], x["blend_tmin"] - x["gap_tmin_bias"].fillna(0.0))
    whi, wlo = _fill(x["nyiso_wbmax"], x["blend_wbmax"] + 0.6), _fill(x["nyiso_wbmin"], x["blend_wbmin"] + 0.5)
    feel = lambda a, b, c, e: (a + b + c + e) / 4  # noqa: E731  half dry bulb, half wet bulb
    now = _fill(feel(hi, lo, whi, wlo), 11 - 10 * x["year_cos"] - 5 * x["year_sin"])  # no weather at all: the season's normal
    eve = _fill(feel(*(x[f"nyiso_eve_{w}"] for w in ("tmax", "tmin", "wbmax", "wbmin"))), now)
    two = _fill(feel(*(x[f"actual2_{w}"] for w in ("tmax", "tmin", "wbmax", "wbmin"))), now)
    d["cool"], d["cool_eve"], d["cool_two"] = (_soft(v - 17, 1.5) for v in (now, eve, two))
    d["heat"], d["heat_eve"] = (_soft(8 - v, 1.5) for v in (now, eve))
    d["up"] = 1 / (1 + np.exp(-(now - 17) / 1.5))  # load rises with temperature
    d["down"] = 1 / (1 + np.exp((now - 10) / 1.5))  # load falls with temperature
    d["gap_hi"] = (x["gap_tmax"] - x["gap_tmax_bias"]).clip(-1.5, 1.5).fillna(0.0)
    d["gap_lo"] = (x["gap_tmin"] - x["gap_tmin_bias"]).clip(-1.5, 1.5).fillna(0.0)
    d["revision"] = (x["iso"] - x["iso_older"]).clip(-400, 400).fillna(0.0)
    return d


def mean_inputs(x, d):
    m = lambda c, k=400: x[c].clip(-k, k)  # noqa: E731
    wd = x["weekday"]
    f = {
        "morning": m("miss_morning"), "day2": m("miss_day2"), "week": m("miss_7d"), "hour_week": m("miss_hour_7d"), "hour_month": m("miss_hour_28d"),
        "morning_hot": m("miss_morning") * d["up"], "day2_hot": m("miss_day2") * d["up"], "month_hot": m("miss_hour_28d") * d["up"],
        "cool": d["cool"], "cool_from_eve": d["cool"] - d["cool_eve"], "cool_from_two": d["cool"] - d["cool_two"], "heat": d["heat"], "heat_from_eve": d["heat"] - d["heat_eve"],
        "gap_hi_up": d["gap_hi"] * d["up"], "gap_lo_up": d["gap_lo"] * d["up"], "gap_hi_down": d["gap_hi"] * d["down"], "gap_lo_down": d["gap_lo"] * d["down"],
        "shape_up": (x["temp"] - x["blend_tmean"]) * d["up"], "shape_down": (x["temp"] - x["blend_tmean"]) * d["down"],
        "cloud": x["cloud"], "cloud_up": (x["cloud"] - 50) * d["up"], "wind": x["wind"],
        "revision": d["revision"], "change": (x["iso"] - x["load_latest"]).clip(-1200, 1200),
        "sat": wd == 5, "sun": wd == 6, "mon": wd == 0, "holiday": x["holiday"], "after_holiday": x["after_holiday"], "bridge": x["bridge"],
    }
    return pd.DataFrame({k: np.asarray(v, dtype=float) for k, v in f.items()}, index=x.index)


def size_inputs(x, d):
    lg = lambda c, k: np.log(k + x[c].abs())  # noqa: E731
    f = {
        "abs_week": lg("miss_abs_7d", 20), "abs_month": lg("miss_abs_28d", 20), "abs_morning": lg("miss_morning", 60), "abs_day2": lg("miss_day2", 60),
        "cool": d["cool"], "up": d["up"], "heat": d["heat"], "cool_jump": (d["cool"] - d["cool_eve"]).abs(),
        "gap": (d["gap_hi"].abs() + d["gap_lo"].abs()) * d["up"], "revision": np.log(30 + d["revision"].abs()),
        "weekend": x["weekday"] >= 5, "holiday": x[["holiday", "after_holiday", "bridge"]].max(axis=1),
        "cool_recent": d[["cool_eve", "cool_two"]].max(axis=1),  # days after a heat wave are uncertain too, even when cool
        "morning_up": lg("miss_morning", 60) * d["up"],
    }
    return pd.DataFrame({k: np.asarray(v, dtype=float) for k, v in f.items()}, index=x.index)


def hour_basis(h, harmonics):
    a = 2 * np.pi * np.asarray(h, dtype=float) / 24
    return np.column_stack([np.ones(len(a))] + [g(k * a) * np.sqrt(2) for k in range(1, harmonics + 1) for g in (np.sin, np.cos)])


class Design:
    """Standardised inputs, held within the training range, times smooth functions of the hour."""

    def __init__(self, f, w, harmonics, base):
        v = f.to_numpy()
        self.low, self.high = np.nanquantile(v, 0.002, axis=0), np.nanquantile(v, 0.998, axis=0)
        flag = np.array([set(np.unique(c[np.isfinite(c)])) <= {0.0, 1.0} for c in v.T])
        self.low[flag], self.high[flag] = 0.0, 1.0
        c = np.clip(v, self.low, self.high)
        ok = np.isfinite(c)
        ww = w[:, None] * ok
        self.mu = (np.where(ok, c, 0) * ww).sum(0) / ww.sum(0)
        self.sd = np.sqrt((np.where(ok, c - self.mu, 0) ** 2 * ww).sum(0) / ww.sum(0))
        self.sd = np.where(self.sd > 1e-6, self.sd, 1.0)
        self.harmonics, self.base = harmonics, base
        self.ease = np.array([CFG["free"] if c in RECENT else 1.0 for c in f.columns])

    def __call__(self, f, hour):
        z = (np.clip(f.to_numpy(), self.low, self.high) - self.mu) / self.sd
        z = np.where(np.isfinite(z), z, 0.0)
        b, own = hour_basis(hour, self.harmonics), hour_basis(hour, self.base)
        return np.column_stack([own] + [z[:, [j]] * b for j in range(z.shape[1])])

    def penalty(self, p, ridge):
        """The typical day is nearly free; variation of a coefficient over the day costs more than its level."""
        order = np.r_[0, np.repeat(np.arange(1, self.harmonics + 1), 2)]
        own = np.r_[0.0, np.full(2 * self.base, 0.05)]
        return 24 * ridge * np.r_[own, np.kron(self.ease, 1.0 + order)]


def ridge_left_out(Z, y, w, pen, block):
    """Coefficients on all data, and forecasts of each block from the others."""
    G, b, out = np.diag(pen + 1e-9), np.zeros(Z.shape[1]), np.empty(len(y))
    parts = {}
    for u in np.unique(block):
        k = block == u
        A = Z[k] * w[k, None]
        parts[u] = (k, A.T @ Z[k], A.T @ y[k])
        G, b = G + parts[u][1], b + parts[u][2]
    for k, g, c in parts.values():
        out[k] = Z[k] @ np.linalg.solve(G - g, b - c)
    return np.linalg.solve(G, b), out


def robust_ridge(Z, y, w, pen, block, size):
    beta, left = ridge_left_out(Z, y, w, pen, block)
    for _ in range(2):
        r = np.abs(y - Z @ beta) / size
        beta, left = ridge_left_out(Z, y, w * np.minimum(1, CFG["huber"] / np.maximum(r, 1e-9)), pen, block)
    return beta, left


def fit_size(S, a, w, pen, start=None, steps=12):
    """Log-linear model of the expected size of the miss (gamma likelihood, ridge)."""
    beta = np.zeros(S.shape[1]) if start is None else start.copy()
    if start is None:
        beta[0] = np.log(np.average(a, weights=w))
    A = S * w[:, None]
    H = np.linalg.inv(A.T @ S + np.diag(pen + 1e-9))
    for _ in range(steps):
        beta = beta + H @ (A.T @ (np.minimum(a / np.exp(np.clip(S @ beta, 2, 8)), 8) - 1) - pen * beta * (np.arange(len(beta)) > 0))
    return beta


def size_left_out(S, a, w, pen, block, folds=6):
    beta = fit_size(S, a, w, pen)
    group, out = np.unique(block, return_inverse=True)[1] % folds, np.empty(len(a))
    for g in range(folds):
        k = group == g
        out[k] = np.exp(np.clip(S[k] @ fit_size(S[~k], a[~k], w[~k], pen, beta, 6), 2, 8))
    return beta, out


def weighted_quantile(v, w, levels):
    o = np.argsort(v)
    c = np.cumsum(w[o]) - w[o] / 2
    return np.interp(levels, c / w.sum(), v[o])


def fit_predict(xt, yt, x):
    hour, now = xt["local_hour"].to_numpy(), x["local_hour"].to_numpy()
    iso = xt["iso"].to_numpy(dtype=float)
    miss = np.clip(yt.to_numpy(dtype=float) - iso, -0.2 * iso, 0.2 * iso)
    age = (xt["local_day"].max() - xt["local_day"]).dt.days.to_numpy()
    recent = 0.5 ** (age / CFG["half_life"])
    block = (xt["local_day"].dt.year * 12 + xt["local_day"].dt.month).to_numpy()
    dt, dn = signals(xt), signals(x)

    ft, st = mean_inputs(xt, dt), size_inputs(xt, dt)
    D, E = Design(ft, recent, CFG["harmonics"], 5), Design(st, recent, 1, 3)
    Z, S = D(ft, hour), E(st, hour)
    pen, pen_size = D.penalty(Z.shape[1], CFG["ridge"]), E.penalty(S.shape[1], CFG["size_ridge"])

    size = np.exp(np.clip(S @ fit_size(S, np.abs(miss - np.median(miss)), recent, pen_size), 2, 8))
    for _ in range(2):
        w = recent * (np.median(size) / size) ** CFG["weight_power"]
        beta, left = robust_ridge(Z, miss, w, pen, block, size)
        limit = CFG["cap"] * iso
        gone = miss - np.clip(left, -limit, limit)
        gamma, size = size_left_out(S, np.abs(gone), recent, pen_size, block)
    u = gone / size

    limit = CFG["cap"] * x["iso"].to_numpy(dtype=float)
    middle = x["iso"].to_numpy(dtype=float) + np.clip(D(mean_inputs(x, dn), now) @ beta, -limit, limit)
    spread = np.exp(np.clip(E(size_inputs(x, dn), now) @ gamma, np.log(np.quantile(size, 0.002)), np.log(np.quantile(size, 0.998))))

    out = np.empty((len(x), 7))
    hot_t, hot_n = dt["up"].to_numpy(), dn["up"].to_numpy()
    for h in range(24):
        apart = np.abs(hour - h)
        near = recent * np.exp(-0.5 * (np.minimum(apart, 24 - apart) / CFG["hour_width"]) ** 2)
        k = now == h
        if not k.any():
            continue
        warm, mild = (weighted_quantile(u, near * v, LEVELS) for v in (hot_t + 0.02, 1 - hot_t + 0.02))
        q = hot_n[k, None] * warm + (1 - hot_n[k, None]) * mild
        out[k] = middle[k, None] + spread[k, None] * q
    return np.sort(out, axis=1)
