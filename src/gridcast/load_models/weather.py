"""Weather-driven load model combined with the ISO forecast by weights learned out of sample.

1. W: load by clock hour as a smooth function of heat, humidity, heat build-up, weekday, holidays, wind, cloud and
   the latest published load. It never sees the ISO forecast.
2. Middle: ISO forecast + its 28-day miss for that hour (the benchmark) + a learned share of (W - benchmark) and of
   yesterday morning's miss, shrunk towards zero, i.e. towards the benchmark.
3. Range: expected size of the miss, a sum of non-negative terms (hour, heat, humidity, a front on the way, cloud on
   hot days, the two weather forecasts disagreeing, NYISO revising its forecast, large recent misses, holidays),
   times quantiles of standardised misses.
Every training miss used in 2 and 3 comes from a fit that left that calendar month out.
Bounds: W sees no heat beyond the training extremes, (W - benchmark) and the whole correction are capped at the
99% and 99.9% sizes seen in training. Only the range keeps growing with record heat, up to 6 C past the training extremes.
"""
import numpy as np
import pandas as pd
from scipy.optimize import nnls

LEVELS = np.array([.05, .1, .25, .5, .75, .9, .95])
RIDGE_W, RIDGE_MIX = 3.0, 40.0  # the second in days of evidence
CATCH_UP = 0.7  # share of W's recent out-of-sample miss that is added back
FLOOR = 15.0  # MW, smallest expected miss
relu = lambda v: np.maximum(v, 0.0)  # noqa: E731


def first(*choices):
    out = choices[0]
    for c in choices[1:]:
        out = out.fillna(c)
    return out


def weather(x):
    """Temperatures on NYISO's scale, row by row. The blend gives the shape of the day and half its level, after
    removing its past-only gap to NYISO, so a change in the blend's bias washes out within three weeks."""
    gx, gn = x["gap_tmax_bias"].fillna(0), x["gap_tmin_bias"].fillna(0)
    normal = 13 - 12 * np.cos(2 * np.pi * 22 / 365) * x["year_cos"] - 12 * np.sin(2 * np.pi * 22 / 365) * x["year_sin"]  # usual New York day
    btx = first(x["blend_tmax"] - gx, x["nyiso_tmax"], x["actual2_tmax"], normal + 4)
    btn = first(x["blend_tmin"] - gn, x["nyiso_tmin"], x["actual2_tmin"], normal - 4)
    tx, tn = (first(x["nyiso_tmax"], btx) + btx) / 2, (first(x["nyiso_tmin"], btn) + btn) / 2
    tn = np.minimum(tn, tx - 1)
    span = (x["blend_tmax"] - x["blend_tmin"]).clip(lower=.5)
    usual = .5 + .5 * np.cos(2 * np.pi * (x["local_hour"] - 15) / 24)
    w = pd.DataFrame(index=x.index)
    w["t"] = tn + ((x["temp"] - x["blend_tmin"]) / span).clip(0, 1).fillna(usual) * (tx - tn)
    w["wet"] = w["t"] - (x["temp"] - x["wet"]).fillna(3)
    w["day"] = tn + ((x["blend_tmean"] - x["blend_tmin"]) / span).clip(0, 1).fillna(.5) * (tx - tn)
    seen = first((x["actual2_tmax"] + x["actual2_tmin"]) / 2, x["blend_tmean_2"], w["day"])
    eve = first(x["blend_tmean_1"] - (gx + gn) / 2, (x["nyiso_eve_tmax"] + x["nyiso_eve_tmin"]) / 2, seen)
    w["day1"] = (first(x["nyiso_eve_tmax"], eve) + first(x["nyiso_eve_tmin"], eve)) / 4 + eve / 2
    w["day2"] = seen
    w["gap"] = ((x["gap_tmax"] - gx).abs().fillna(1.) + (x["gap_tmin"] - gn).abs().fillna(1.)) / 2
    return w


def design(x, w, low, high):
    """Inputs of the weather model; heat or cold beyond the training extremes adds nothing."""
    w = w.clip(low, high, axis=1)
    wd, z = x["weekday"].to_numpy(), {}
    t, day, d1, d2, wet = (w[c].to_numpy() for c in ("t", "day", "day1", "day2", "wet"))
    off = np.maximum(wd >= 5, x["holiday"].to_numpy())
    for k in (16, 20, 24):
        z[f"day>{k}"], z[f"t>{k + 2}"] = relu(day - k), relu(t - k - 2)
    z["day<12"], z["t<8"], z["wet>15"], z["wet>20"] = relu(12 - day), relu(8 - t), relu(wet - 15), relu(wet - 20)
    for name, v in (("d1", d1), ("d2", d2)):
        z[f"{name}>17"], z[f"{name}>23"], z[f"{name}<12"] = relu(v - 17), relu(v - 23), relu(12 - v)
    for k, name in ((0, "mon"), (1, "tue"), (4, "fri"), (5, "sat"), (6, "sun")):
        z[name] = (wd == k).astype(float)
    z["off*heat"], z["off*cold"], z["mon*heat2"] = off * relu(day - 18), (wd >= 5) * relu(12 - day), (wd == 0) * relu(d2 - 18)
    for c in ("holiday", "after_holiday", "bridge", "year_sin", "year_cos"):
        z[c] = x[c].to_numpy()
    z["year_sin2"], z["year_cos2"] = 2 * z["year_sin"] * z["year_cos"], z["year_cos"] ** 2 - z["year_sin"] ** 2
    cloud = x["cloud"].fillna(50).to_numpy()
    z["cloud"], z["cloud*heat"], z["heat*wet"] = cloud, cloud * relu(day - 18) / 100, relu(day - 20) * relu(wet - 18)
    z["wind"], z["wind*cold"], z["solar"] = x["wind"].to_numpy(), x["wind"].to_numpy() * relu(12 - day) / 10, x["solar"].to_numpy()
    z["lag"], z["lag7"] = first(x["load_latest"], x["load_last_week"]).to_numpy(), first(x["load_last_week"], x["load_latest"]).to_numpy()
    return pd.DataFrame(z, index=x.index)


def weather_model(zt, y, ht, month, z, h):
    """One ridge per clock hour: leave-month-out predictions for training rows, and predictions for new rows."""
    oos, new, months = np.empty(len(y)), np.empty(len(h)), np.unique(month)
    solve = lambda g, v: np.linalg.solve(g + pen, v[..., None])[..., 0]  # noqa: E731
    for k in range(24):
        a, b = ht == k, h == k
        mu, sd = zt[a].mean(0), zt[a].std(0)
        sd = np.where(sd < 1e-6, 1e9, sd)
        s, level, g = np.c_[np.ones(a.sum()), (zt[a] - mu) / sd], y[a].mean(), month[a]
        r, pen = y[a] - level, RIDGE_W * np.eye(s.shape[1])
        pen[0, 0] = 1e-6
        pg, pr = np.stack([s[g == m].T @ s[g == m] for m in months]), np.stack([s[g == m].T @ r[g == m] for m in months])
        oos[a] = level + (s * solve(pg.sum(0) - pg, pr.sum(0) - pr)[np.searchsorted(months, g)]).sum(1)
        new[b] = level + np.c_[np.ones(b.sum()), (z[b] - mu) / sd] @ solve(pg.sum(0)[None], pr.sum(0)[None])[0]
    return oos, new


def mix_terms(x, w, d):
    """Terms added to the benchmark's middle, each with its own weight on cool and on hot days."""
    h, hot = x["local_hour"].to_numpy(), 1 / (1 + np.exp(-(w["day"].to_numpy() - 21.5) / 1.5))
    m28 = x["miss_28d"].fillna(0)
    parts = [x["miss_hour_28d"].fillna(0).to_numpy(), (x["miss_morning"].fillna(m28) - m28).to_numpy()]
    parts += [d * ((h >= a) & (h < a + 6)) for a in (0, 6, 12, 18)] + [np.full(len(h), 100.0)]
    return np.column_stack([v * k for v in parts for k in (1 - hot, hot)])


def scale_terms(x, w):
    """What makes a miss larger. All terms are >= 0 and get weights >= 0, so uncertainty can only widen the range."""
    h, cols = x["local_hour"].to_numpy(), []
    day, wet = w["day"].to_numpy(), w["wet"].to_numpy()
    heat = relu(day - 18)
    for c in range(0, 24, 4):  # smooth daily shape, on its own and growing with heat
        bump = relu(1 - np.minimum(np.abs(h - c), 24 - np.abs(h - c)) / 4)
        cols += [50 * bump, 10 * bump * heat]
    cols += [5 * relu(wet - 17), 5 * heat * w["gap"].clip(upper=8).to_numpy(), 5 * relu(2 - day),
             x["miss_abs_7d"].fillna(100).clip(upper=800).to_numpy() / 2,
             50 * x[["holiday", "after_holiday", "bridge"]].max(axis=1).to_numpy(),
             5 * np.minimum(heat, 8) * relu(w["day1"].to_numpy() - day),
             5 * heat * x["cloud"].fillna(50).clip(0, 100).to_numpy() / 100,
             (x["iso"] - x["iso_older"]).abs().fillna(50).clip(upper=600).to_numpy() / 2]
    return np.column_stack(cols)


def fit_scale(a, r):
    s, small = np.full(len(r), np.abs(r).mean()), 3 * np.eye(a.shape[1])
    for _ in range(3):
        b = nnls(np.vstack([a / s[:, None], small]), np.r_[np.abs(r) / s, np.zeros(a.shape[1])])[0]
        s = np.maximum(a @ b, FLOOR)
    return b


def fit_predict(xt, yt, x):
    ok = xt["iso"].notna().to_numpy()
    xt, y = xt[ok], yt.to_numpy(float)[ok]
    wt, w = weather(xt), weather(x)
    usual, low, high = wt.median(), wt.min(), wt.max()  # training rows only
    wt, w = wt.fillna(usual), w.fillna(usual)
    zt, z = design(xt, wt, low, high), design(x, w, low, high)
    med = zt.median()
    month = (xt["local_day"].dt.year * 12 + xt["local_day"].dt.month).to_numpy()
    oos, new = weather_model(zt.fillna(med).to_numpy(float), y, xt["local_hour"].to_numpy(), month,
                             z.fillna(med).to_numpy(float), x["local_hour"].to_numpy())
    late = (xt["local_day"] > xt["local_day"].max() - pd.Timedelta(days=60)).to_numpy()
    new = new * (1 + CATCH_UP * np.median(y[late] / oos[late] - 1))  # load drifts and W lags behind it

    bt = (xt["iso"] + xt["miss_hour_28d"].fillna(0)).to_numpy(float)
    b = (x["iso"] + x["miss_hour_28d"].fillna(0)).fillna(pd.Series(new, x.index)).to_numpy(float)  # no ISO file: W alone
    cap = np.quantile(np.abs(oos / bt - 1), .99)
    at, a = mix_terms(xt, wt, np.clip(oos - bt, -cap * bt, cap * bt)), mix_terms(x, w, np.clip(new - b, -cap * b, cap * b))
    st, s = scale_terms(xt, wt), scale_terms(x, w.clip(low - 6, high + 6, axis=1))
    r = y - bt
    size = np.maximum(st @ fit_scale(st, r), FLOOR)
    pen = RIDGE_MIX * 24 * np.eye(at.shape[1])

    def share(k):
        q = at[k] / size[k][:, None]
        return np.linalg.solve(q.T @ q + pen, q.T @ (r[k] / size[k]))

    left, unit, every = np.empty(len(y)), np.empty(len(y)), np.ones(len(y), bool)
    for m in np.unique(month):
        left[month == m] = (r - at @ share(month != m))[month == m]
    for m in np.unique(month):
        k = month == m
        unit[k] = left[k] / np.maximum(st[k] @ fit_scale(st[~k], left[~k]), FLOOR)
    shares = share(every)
    shift = np.clip(a @ shares, *np.quantile(at @ shares, [.001, .999]))
    blind = x["iso"].isna() | (x["blend_tmax"].isna() & x["nyiso_tmax"].isna())  # no ISO or no weather forecast at all
    width = np.maximum(s @ fit_scale(st, left), FLOOR) * np.where(blind, 2.0, 1.0)
    return np.sort((b + shift)[:, None] + width[:, None] * np.quantile(unit, LEVELS), axis=1)
