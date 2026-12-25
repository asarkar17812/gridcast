"""Location plus scale with strongly regularised LightGBM, cross-fitted on whole blocks of days."""
import numpy as np, pandas as pd, lightgbm as lgb
L = np.array([.05, .1, .25, .5, .75, .9, .95])
CFG = dict(loc="trees", shrink=0.7, noise=200.0, loc_add=(), rounds=120, leaves=6, min_days=20, l2=50.0, lr=0.04, folds=6, s_rounds=120, s_leaves=5, s_min_days=20, scale="trees",
           loc_mult=0.5, zsplit=False, block=30, threads=4, drop=(), s_drop=(), s_add=('cloud', 'spread', 'day_change'), offset=0, reps=3, guard=True, cap=0.06, monotone=True)

def features(x):
    """Inputs that survive a level shift in the blend, in load or in the ISO forecast. Gaps are filled in ``one``."""
    x = x.copy(); x["nyiso_wbmax"] = x["nyiso_wbmax"].fillna(x["blend_wbmax"] + 0.6); x["nyiso_tmax"] = x["nyiso_tmax"].fillna(x["blend_tmax"] - x["gap_tmax_bias"].fillna(0))
    f = pd.DataFrame(index=x.index); iso = x["iso"]
    tb = (x["blend_tmax_bias"].fillna(0) + x["blend_tmin_bias"].fillna(0)) / 2
    gb = (x["gap_tmax_bias"].fillna(0) + x["gap_tmin_bias"].fillna(0)) / 2
    f["hour"] = x["local_hour"]; f["weekend"] = x["weekday"].clip(lower=4) - 4
    f["free"] = x["holiday"] + x["bridge"]; f["after"] = x["after_holiday"]
    f["m28"] = x["miss_hour_28d"]; f["d28"] = x["miss_28d"]; f["m7"] = x["miss_hour_7d"] - x["miss_hour_28d"]; f["d7"] = x["miss_7d"] - x["miss_28d"]
    f["morning"] = x["miss_morning"] - x["miss_28d"]; f["day2"] = x["miss_day2"] - x["miss_28d"]
    f["heat"] = x["nyiso_wbmax"]; f["tmax"] = x["nyiso_tmax"]
    gap = ((x["gap_tmax"] - x["gap_tmax_bias"]) + (x["gap_tmin"] - x["gap_tmin_bias"])) / 2
    warm = ((x["nyiso_wbmax"] - 14) / 6).clip(0, 1)                       # cooling load is on
    f["gap_warm"] = gap * warm; f["gap"] = gap
    f["wet"] = x["wet"] - 0.45 * tb                                       # wet bulb moves about 0.45 per degree
    f["day_change"] = x["blend_tmean"] - x["blend_tmean_1"]
    f["step"] = (x["blend_tmean"] - x["blend_tmean_1"]) * warm
    f["revision"] = (iso - x["iso_older"]) / iso
    f["vs_latest"] = iso / x["load_latest"] - 1; f["vs_week"] = iso / x["load_last_week"] - 1
    f["share"] = iso / x["iso_state"]
    # for the scale
    f["iso"] = iso; f["abs7"] = x["miss_abs_7d"]; f["abs28"] = x["miss_abs_28d"]
    f["abs_morning"] = f["morning"].abs(); f["abs_day2"] = f["day2"].abs(); f["abs_gap"] = gap.abs(); f["abs_step"] = f["step"].abs(); f["abs_rev"] = f["revision"].abs()
    f["cloud"] = x["cloud"]; f["spread"] = x["site_spread"]
    return f.astype(float)

LOC = {"hour": 0, "weekend": 0, "free": 0, "after": 0, "m28": 1, "d28": 0, "m7": 0, "d7": 0, "morning": 1, "day2": 0, "heat": 0, "gap_warm": 1, "step": 0, "revision": 0, "vs_latest": 0, "share": 0}
SCALE = {"hour": 0, "weekend": 0, "free": 1, "iso": 1, "heat": 0, "wet": 0, "abs7": 1, "abs28": 1, "abs_morning": 1, "abs_day2": 1, "abs_gap": 1, "abs_step": 1, "abs_rev": 1}

def one(xt, yt, x, cfg=None):
    c = {**CFG, **(cfg or {})}
    a, b = features(xt), features(x)
    # LightGBM reads a gap as zero when training had none, which would narrow the ranges: use the usual value of that calendar month
    month, usual = xt["local_day"].dt.month, a.median()
    typical = a.groupby(month).median().reindex(range(1, 13)).fillna(usual)
    fill = lambda f, mo: f.fillna(pd.DataFrame(typical.loc[mo].to_numpy(), index=f.index, columns=f.columns)).fillna(0)
    a, b = fill(a, month), fill(b, x["local_day"].dt.month); iso, isox = xt["iso"].to_numpy(), x["iso"].to_numpy()
    day = (xt["local_day"] - pd.Timestamp("2023-01-01")).dt.days.to_numpy(); fold = ((day + c["offset"]) // c["block"]) % c["folds"]
    # share of the 28-day correction that is kept: a mean of noisy (summer) misses says less than a mean of quiet ones
    keep = lambda z: c["shrink"] if c["noise"] is None else 1 / (1 + (z["miss_abs_28d"].fillna(xt["miss_abs_28d"].median()).to_numpy() / c["noise"]) ** 2)
    base = lambda z: keep(z) * z["miss_hour_28d"].fillna(0).to_numpy()
    miss = yt.to_numpy() - iso; r = miss - base(xt)
    common = dict(verbose=-1, num_threads=c["threads"], deterministic=True, force_row_wise=True, seed=1, feature_fraction=0.5, bagging_freq=0, max_bin=63)
    def model(A, y, w, names, k, P, rounds, init=None):
        P = {**common, **P}
        if c["monotone"] and P["objective"] != "quantile": P["monotone_constraints"] = [names[n] for n in names]
        return lgb.train(P, lgb.Dataset(A.loc[k, list(names)], y[k], weight=None if w is None else w[k], init_score=None if init is None else init[k]), rounds)
    # rough size of a miss, only used to even out weights between seasons
    s0 = xt["miss_abs_28d"].fillna(xt["miss_abs_28d"].median()).to_numpy() * (iso / np.median(iso))
    corr, corrx = np.zeros(len(xt)), np.zeros(len(x))
    if c["loc"] == "trees":
        names = {**{k: v for k, v in LOC.items() if k not in c["drop"]}, **{k: 0 for k in c["loc_add"]}}
        P = dict(objective="huber", alpha=1.5, learning_rate=c["lr"], num_leaves=c["leaves"], min_data_in_leaf=24 * c["min_days"], lambda_l2=c["l2"])
        for j in range(c["folds"]):
            m = model(a, r / s0, s0 / s0.mean(), names, fold != j, P, c["rounds"])
            corr[fold == j] = (m.predict(a.loc[fold == j, list(names)]) * s0[fold == j])
            sx = x["miss_abs_28d"].fillna(xt["miss_abs_28d"].median()).to_numpy() * (isox / np.median(iso))
            corrx += m.predict(b[list(names)]) * sx / c["folds"]
        corr, corrx = c["loc_mult"] * corr, c["loc_mult"] * corrx
    clip = lambda v, i: np.clip(v, -c["cap"] * i, c["cap"] * i)           # never move the ISO forecast by more than this share
    mid, midx = iso + clip(base(xt) + corr, iso), isox + clip(base(x) + corrx, isox)
    e = yt.to_numpy() - mid
    # scale: gamma regression of the size of out-of-sample misses, itself cross-fitted
    names = {**{k: v for k, v in SCALE.items() if k not in c["s_drop"]}, **{k: 0 for k in c["s_add"]}}
    P = dict(objective="gamma", learning_rate=c["lr"], num_leaves=c["s_leaves"], min_data_in_leaf=24 * c["s_min_days"], lambda_l2=c["l2"])
    if c["scale"] == "direct":
        PQ = dict(objective="quantile", learning_rate=c["lr"], num_leaves=c["s_leaves"], min_data_in_leaf=24 * c["s_min_days"], lambda_l2=c["l2"]); nn = {k: 0 for k in names}
        q = np.mean([np.c_[tuple(model(a, e / s0, s0 / s0.mean(), nn, fold != j, {**PQ, "alpha": u}, c["s_rounds"]).predict(b[list(nn)]) for u in L)] for j in range(c["folds"])], axis=0)
        return np.sort(midx[:, None] + q * (x["miss_abs_28d"].fillna(xt["miss_abs_28d"].median()).to_numpy() * isox / np.median(iso))[:, None], axis=1)
    s, sx = np.ones(len(xt)), np.zeros(len(x))
    if c["scale"] == "trees":
        for j in range(c["folds"]):
            m = model(a, np.abs(e) + 1, None, names, fold != j, P, c["s_rounds"])
            s[fold == j] = m.predict(a.loc[fold == j, list(names)]); sx += np.log(m.predict(b[list(names)])) / c["folds"]
        sx = np.exp(sx)
    else:
        h = xt["local_hour"].to_numpy(); t = pd.Series(np.abs(e)).groupby(h).mean().to_numpy(); s, sx = t[h], t[x["local_hour"].to_numpy()]
    if c["guard"]: sx = sx * np.maximum(1, isox / iso.max()) ** 2         # trees are flat beyond the training range: keep widening there
    q = np.quantile(e / s, L)
    return np.maximum.accumulate(midx[:, None] + sx[:, None] * q, axis=1)

def fit_predict(xt, yt, x, cfg=None):
    """Average over different ways of cutting the days into blocks, so that no single cut matters."""
    c = {**CFG, **(cfg or {})}
    return np.mean([one(xt, yt, x, {**c, "offset": k * c["block"] // c["reps"]}) for k in range(c["reps"])], axis=0)
