"""Ridge regression on the gap between real-time and day-ahead price, one model per lead.

Everything is a ratio. The gap is divided by ``scale``, half the day-ahead price of
the target hour plus half that day's average, never below half the usual training
price. Doubling all prices therefore doubles the forecast. Recent gaps enter through
a signed logarithm: in 2023 a gap of 0.35 scales was followed by one of 0.2, a gap
of 8 scales by only 0.6. The forecast stays between 0.75 scales below and 2 scales
above the day-ahead price, so at most three times it in an hour priced at that day's
average. Missing inputs count as "no gap" or "nothing unusual".
"""
import numpy as np
import pandas as pd

BLOCKS = {"night": range(0, 6), "morning": range(6, 10), "midday": range(10, 15), "evening": range(15, 21), "late": range(21, 24)}
PENALTIES = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0)  # per training row, on standardised inputs
LOWEST, HIGHEST = -0.75, 2.0  # bounds on the forecast gap, in scales
TAIL = 0.005  # share of training gaps clipped at each end while fitting


def _log(gap):
    return np.sign(gap) * np.log1p(np.abs(gap) / 0.2)


def _inputs(x, k, floor):
    """Model inputs for lead k, the day-ahead price and the scale."""
    x = x.astype(float).replace([np.inf, -np.inf], np.nan)
    day = x["dam_day_mean"].fillna(x["dam_0"]).fillna(2 * floor)
    dam = x[f"dam_{k}"].fillna(day)
    scale = np.maximum(0.5 * dam + 0.5 * day, floor)
    now = np.maximum(0.5 * x["dam_back1"].fillna(day) + 0.5 * day, floor)  # scale of the hour the gaps come from
    recent = lambda name: _log(x[name].fillna(0) / now)
    f = {f"gap_{w}": recent(f"gap_mean_{w}") for w in (15, 60, 180)}
    f |= {n: recent(n) for n in ("spread_back3", "spread_day", "spread_same_hour")}
    f["over_hudvl"] = recent("nyc_over_hudvl")
    f["restless"] = np.log1p(x["price_std_60"].fillna(0) / now / 0.1)
    f["shape"] = dam / np.maximum(day, floor) - 1

    hour = (x["hour"].fillna(12) + k) % 24
    block = {b: hour.isin(list(h)).astype(float) for b, h in BLOCKS.items()}
    for b, v in block.items():
        f[f"is_{b}"], f[f"gap_60_{b}"] = v, v * f["gap_60"]
    busy, evening = block["midday"] + block["evening"], block["evening"]

    storm, short = x["storm_alert"].fillna(0), recent("reserve_max_60")
    f |= {"storm": storm, "storm_busy": storm * busy, "storm_gap": storm * f["gap_60"]}
    f |= {"short": short, "short_busy": short * busy, "short_now": (x["reserve_last"].fillna(0) > 0).astype(float)}

    load = x["iso_0"].where(x["iso_0"] > 0)
    miss, ramp = (x["load_miss"] / load).fillna(0), (x[f"iso_{k}"] / load - 1).fillna(0)
    f |= {"miss": miss, "miss_up": miss.clip(lower=0), "miss_up_busy": miss.clip(lower=0) * busy}
    f["miss_change"] = (x["load_miss_change"] / load).fillna(0)
    f["peak"] = (x["load_peak_ratio"] - 0.85).clip(lower=0).fillna(0)
    f |= {"ramp_evening": ramp * evening, "ramp_miss": ramp.clip(lower=0) * evening * (miss > 0.02)}
    return pd.DataFrame(f), dam.to_numpy(), scale.to_numpy()


def _ridge(z, y, group):
    """Closed form. The penalty is chosen by leaving out every eighth week of the training data in turn."""
    a = [z[group == g].T @ z[group == g] for g in range(8)]
    b = [z[group == g].T @ y[group == g] for g in range(8)]
    whole, target, unit = sum(a), sum(b), len(z) * np.eye(z.shape[1])
    loss = [
        sum(((y[group == g] - z[group == g] @ np.linalg.solve(whole - a[g] + c * unit, target - b[g])) ** 2).sum() for g in range(8))
        for c in PENALTIES
    ]
    return np.linalg.solve(whole + PENALTIES[int(np.argmin(loss))] * unit, target)


def fit_predict(xt, yt, x):
    floor = 0.5 * float(np.nanmedian(xt["dam_day_mean"]))
    group, out = np.arange(len(xt)) // 168 % 8, []
    for k in range(5):
        f, dam, scale = _inputs(xt, k, floor)
        y = (yt[k].to_numpy(float) - dam) / scale
        ok = np.isfinite(y)
        f, y = f[ok], y[ok]
        clipped = np.clip(y, *np.quantile(y, [TAIL, 1 - TAIL]))
        f = f.loc[:, f.std() > 1e-9]
        low, high, mid, sd = f.min(), f.max(), f.mean(), f.std()
        coef = _ridge(((f - mid) / sd).to_numpy(), clipped - clipped.mean(), group[ok])
        new, dam, scale = _inputs(x, k, floor)
        new = ((new[f.columns].clip(low, high, axis=1) - mid) / sd).to_numpy()  # never beyond what training saw
        gap = y.mean() + new @ coef  # the unclipped average, so the forecast stays a mean
        out.append(dam + scale * np.clip(gap, LOWEST, HIGHEST))
    return np.stack(out, 1)
