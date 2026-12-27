"""Do other kinds of forecasting models beat Gridcast, or help when they are mixed into it? For docs/other_methods.md; nothing here runs live.

    python scripts/other_methods.py fit old             the trained methods on 2011 to 2019, month by month
    python scripts/other_methods.py fit recent          the same, and Gridcast's three parts, on 2024 to November 2026
    python scripts/other_methods.py pretrained old      the pretrained time-series model, day by day (hours on four cores)
    python scripts/other_methods.py pretrained recent   the same on 2025 to November 2026
    python scripts/other_methods.py develop             every method and the weights of the mixtures, on 2011 to 2014
    python scripts/other_methods.py judge               once: 2015 to 2019, by the rule in docs/other_methods.md
    python scripts/other_methods.py recent              the same methods and weights on 2025 and January to November 2026
    python scripts/other_methods.py after               looked at after the results: why a method does better or worse

``old`` needs scripts/older_years.py up to its forecasts, ``recent`` needs build_load_inputs.py. The methods need packages that Gridcast does
not use, so this runs in an environment of its own: see docs/other_methods.md. Results go to data/audit/other_methods.json: cuts as shares
(0.05 is 5%) and losses in MW, none of NYISO's values.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from functools import lru_cache, partial  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import minimize  # noqa: E402
from scipy.special import ndtr  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import older_years  # noqa: E402
from compare_2027 import TOGETHER_MILD, statistic  # noqa: E402
from gridcast import load_models, mild_day  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.load_inputs import frozen  # noqa: E402
from gridcast.load_models import linear, trees  # noqa: E402

DAY = pd.Timedelta(days=1)
HOME = bronze.ROOT / "data" / "research" / "other_methods"
AUDIT = bronze.ROOT / "data" / "audit" / "other_methods.json"
CORES = 4
LEVELS = ls.LEVELS
PARTS = tuple(load_models.PARTS)


# --- what the trained methods have in common ----------------------------------


def start_from(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame):
    """Inputs, starting point and unit. The inputs are those of the boosted trees with their gaps filled, the starting point is theirs too:
    NYISO's forecast with a share of its mean miss of 28 days. What is learnt is the miss that is left, in units that grow with
    recent misses and with load."""
    a, b = trees.features(xt), trees.features(x)
    month, usual = xt["local_day"].dt.month, a.median()
    typical = a.groupby(month).median().reindex(range(1, 13)).fillna(usual)
    fill = lambda f, m: f.fillna(pd.DataFrame(typical.loc[m].to_numpy(), index=f.index, columns=f.columns)).fillna(0)  # noqa: E731
    recent = xt["miss_abs_28d"].median()
    size = lambda z: z["miss_abs_28d"].fillna(recent).to_numpy()  # noqa: E731
    start = lambda z: z["iso"].to_numpy() + z["miss_hour_28d"].fillna(0).to_numpy() / (1 + (size(z) / 200) ** 2)  # noqa: E731
    unit = lambda z: np.sqrt(size(z) * recent) * z["iso"].to_numpy() / xt["iso"].median()  # noqa: E731
    left = np.clip((yt.to_numpy() - start(xt)) / unit(xt), -8, 8)
    return fill(a, month), fill(b, x["local_day"].dt.month), left, start(x), unit(x)


def fading(xt: pd.DataFrame, half_life: float) -> np.ndarray:
    return 0.5 ** ((xt["local_day"].max() - xt["local_day"]).dt.days.to_numpy() / half_life)


def apart(hours: np.ndarray, h: int) -> np.ndarray:
    d = np.abs(hours - h)
    return np.minimum(d, 24 - d)


# --- similar days ---------------------------------------------------------------


def day_table(x: pd.DataFrame, f: pd.DataFrame, recent: float) -> dict[str, pd.DataFrame]:
    """What makes two days alike, in four groups that count the same."""
    m = f.groupby(x["local_day"].to_numpy()).mean()
    angle, weekday = 2 * np.pi * m.index.dayofyear.to_numpy() / 365.25, m.index.dayofweek
    return {
        "weather": pd.DataFrame({"mean": x.groupby("local_day")["blend_tmean"].first(), "heat": m["heat"], "high": m["tmax"], "change": m["day_change"], "cloud": m["cloud"], "gap": m["gap"]}),
        "misses": pd.DataFrame({k: (m[k] + m["d28"]) / recent for k in ("morning", "day2", "d7")} | {"revision": 50 * m["revision"]}),
        "load": pd.DataFrame({"iso": m["iso"], "against latest": m["vs_latest"]}),
        "calendar": pd.DataFrame({"sin": np.sin(angle), "cos": np.cos(angle), "weekend": 2.0 * (weekday >= 5), "monday": 1.0 * (weekday == 0), "free": 3 * m["free"], "after": 2 * m["after"]}, index=m.index),
    }


def weighted_levels(v: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The seven levels of ``v`` under each column of weights."""
    order = np.argsort(v, kind="stable")
    v, w = v[order], w[order]
    c = np.cumsum(w, axis=0)
    c = (c - w / 2) / c[-1]
    return np.stack([np.interp(LEVELS, c[:, j], v) for j in range(w.shape[1])])


def similar_days(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame, nearest: int = 30) -> np.ndarray:
    """The misses of the most similar earlier days, near ones counting more, are the forecast's distribution."""
    a, b, left, start, unit = start_from(xt, yt, x)
    recent = xt["miss_abs_28d"].median()
    old, new = day_table(xt, a, recent), day_table(x, b, recent)
    pairs = []
    for group, t in old.items():
        mean, sd = t.mean(), t.std().replace(0, 1) if group != "calendar" else 1.0
        pairs.append([((v - mean) / sd).fillna(0).to_numpy() / np.sqrt(t.shape[1]) for v in (t, new[group])])
    far = ((np.hstack([p[0] for p in pairs])[:, None] - np.hstack([p[1] for p in pairs])[None]) ** 2).sum(-1)
    days, now = old["load"].index, new["load"].index
    weight = np.exp(-2 * far / np.sort(far, axis=0)[min(nearest, len(far) - 1)]) * 0.5 ** ((now.min() - days).days.to_numpy() / 720)[:, None]
    i, j = days.get_indexer(xt["local_day"]), now.get_indexer(x["local_day"])
    hours, out = xt["local_hour"].to_numpy(), np.empty((len(x), 7))
    for h in range(24):
        near, rows = apart(hours, h), (x["local_hour"] == h).to_numpy()
        k = near <= 3
        out[rows] = weighted_levels(left[k], weight[i[k]][:, j[rows]] * np.exp(-0.5 * near[k] ** 2)[:, None])
    return start[:, None] + unit[:, None] * out


# --- random forest --------------------------------------------------------------


def random_forest(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame, trees_grown: int = 300, leaf: int = 60) -> np.ndarray:
    """Quantile regression forest: the levels of all earlier misses, weighted by how often they share a leaf with the hour forecast."""
    from sklearn.ensemble import RandomForestRegressor

    a, b, left, start, unit = start_from(xt, yt, x)
    weight, bins = fading(xt, 720), 800
    model = RandomForestRegressor(trees_grown, min_samples_leaf=leaf, max_features=0.33, max_samples=0.5, random_state=0, n_jobs=1).fit(a, left, sample_weight=weight)
    old, new = model.apply(a), model.apply(b)
    edges = np.quantile(left, np.linspace(0, 1, bins + 1))
    place, middle = np.clip(np.searchsorted(edges, left, "right") - 1, 0, bins - 1), (edges[1:] + edges[:-1]) / 2
    share = np.zeros((len(b), bins))
    for t in range(trees_grown):
        leaves = max(old[:, t].max(), new[:, t].max()) + 1
        table = np.bincount(old[:, t] * bins + place, weight, leaves * bins).reshape(leaves, bins)
        share += (table / np.maximum(table.sum(axis=1, keepdims=True), 1e-12))[new[:, t]]
    c = np.cumsum(share, axis=1)
    c = (c - share / 2) / c[:, -1:]
    return start[:, None] + unit[:, None] * np.stack([np.interp(LEVELS, row, middle) for row in c])


# --- one linear regression for each level -----------------------------------------


def quantile_regression(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame, ridge: float = 24.0, band: float = 0.25) -> np.ndarray:
    """Each level by itself: a linear model that minimises a smoothed pinball loss, on the inputs of Gridcast's linear part."""
    _, _, left, start, unit = start_from(xt, yt, x)

    def inputs(z: pd.DataFrame) -> pd.DataFrame:
        s = linear.signals(z)
        return pd.concat([linear.mean_inputs(z, s), linear.size_inputs(z, s).add_prefix("size: ")], axis=1)

    f, now = inputs(xt), inputs(x)
    once = ~f.T.duplicated().to_numpy()
    weight = fading(xt, 720)
    design = linear.Design(f.loc[:, once], weight, 2, 4)
    z, zn = design(f.loc[:, once], xt["local_hour"].to_numpy()), design(now.loc[:, once], x["local_hour"].to_numpy())
    pen = design.penalty(z.shape[1], ridge) + 1e-6
    solve = lambda h, g: np.linalg.solve((z * h[:, None]).T @ z + np.diag(pen), g)  # noqa: E731
    first, out = solve(weight, z.T @ (weight * left)), np.empty((len(x), 7))
    for j, level in enumerate(LEVELS):
        def loss(beta):
            r = (left - z @ beta) / band
            return band * weight @ (r * (level - ndtr(-r)) + np.exp(-0.5 * r * r) / np.sqrt(2 * np.pi)) + 0.5 * pen @ beta**2

        beta = first.copy()
        beta[0] += np.quantile(left - z @ first, level)
        value = loss(beta)
        for _ in range(40):  # Newton's method, with shorter steps where a full one does not help
            r = (left - z @ beta) / band
            step = solve(weight * (np.exp(-0.5 * r * r) / np.sqrt(2 * np.pi) / band + 1e-3), pen * beta - z.T @ (weight * (level - ndtr(-r))))
            size = 1.0
            while size > 1e-4 and loss(beta - size * step) > value:
                size /= 2
            if size <= 1e-4:
                break
            beta, before = beta - size * step, value
            value = loss(beta)
            if before - value < 1e-6 * abs(value):
                break
        out[:, j] = zn @ beta
    return np.sort(start[:, None] + unit[:, None] * out, axis=1)


# --- neural network -----------------------------------------------------------------


def day_inputs(x: pd.DataFrame, f: pd.DataFrame, recent: float) -> pd.DataFrame:
    """One row a day: weather, recent misses and calendar, and the course of the day in eight steps of three hours."""
    by = x.groupby("local_day")
    d, m = by.first(), f.groupby(x["local_day"].to_numpy()).mean()
    names = ["blend_tmean", "year_sin", "year_cos", "holiday", "after_holiday", "bridge"]
    names += [f"{who}_{w}" for who in ("blend", "nyiso") for w in ("tmax", "tmin", "wbmax", "wbmin")] + [f"{who}_{w}" for who in ("nyiso_eve", "actual2") for w in ("tmax", "tmin")]
    out = {k: d[k] for k in names}
    out |= {"year_sin2": 2 * d["year_sin"] * d["year_cos"], "year_cos2": d["year_cos"] ** 2 - d["year_sin"] ** 2, "wind": by["wind"].mean()}
    out |= {k: (d[k] / recent).clip(-6, 6) for k in ("miss_morning", "miss_day2", "miss_7d", "miss_28d")}
    out |= {k: np.log(d[k] / recent) for k in ("miss_abs_7d", "miss_abs_28d")}
    out |= {f"mean {k}": m[k] for k in ("iso", "revision", "vs_latest", "vs_week", "share", "gap", "gap_warm", "step", "day_change", "cloud", "spread")}
    out |= {"heat": (d["blend_wbmax"] - 17).clip(lower=0), "cold": (8 - d["blend_tmean"]).clip(lower=0)}
    out |= {f"weekday {k}": pd.Series(1.0 * (d.index.dayofweek == k), d.index) for k in range(7)}
    course = {"iso": x["iso"] / x["iso_day_mean"], "month": x["miss_hour_28d"] / recent, "week": (x["miss_hour_7d"] / recent).clip(-6, 6),
              "temp": x["temp"] - x["blend_tmean"], "wet": x["wet"], "cloud": x["cloud"]}
    steps = [v.groupby([x["local_day"], x["local_hour"] // 3]).mean().unstack().add_prefix(f"{k} ") for k, v in course.items()]
    return pd.concat([pd.DataFrame(out), *steps], axis=1).astype(float)


def network(xt: pd.DataFrame, left: np.ndarray, x: pd.DataFrame, old: pd.DataFrame, new: pd.DataFrame, hidden: int, nets: int = 20, folds: int = 5, steps: int = 300) -> np.ndarray:
    """Small networks that forecast all 24 hours and seven levels of a day at once, averaged. ``old`` and ``new`` hold a row of inputs a day, ``left`` what is to be learnt.
    Each network leaves out a fifth of the months. The misses in those months size the range."""
    import torch
    from torch import nn

    torch.set_num_threads(1)
    mean, sd = old.mean(), old.std().replace(0, 1).fillna(1)
    tensor = lambda v: torch.tensor(np.asarray(v), dtype=torch.float32)  # noqa: E731
    standard = lambda v: tensor(((v - mean) / sd).clip(-4, 4).fillna(0))  # noqa: E731
    z, zn = standard(old), standard(new)
    table = pd.Series(left, [xt["local_day"].to_numpy(), xt["local_hour"].to_numpy()]).groupby(level=[0, 1]).mean().unstack().reindex(index=old.index, columns=range(24))
    known, y = tensor(table.notna()), tensor(table.fillna(0))
    weight = tensor(0.5 ** ((old.index.max() - old.index).days.to_numpy() / 720))[:, None, None]

    # a network moves the usual distribution of each hour: its middle, and the distances between levels
    hours, angle, levels = xt["local_hour"].to_numpy(), 2 * np.pi * np.arange(24) / 24, tensor(LEVELS)
    usual = np.stack([np.quantile(left[apart(hours, h) <= 1], LEVELS) for h in range(24)])
    middle, above, below = tensor(usual[:, 3]), tensor(np.log(np.diff(usual[:, 3:]))), tensor(np.log(np.diff(usual[:, :4])))
    waves = tensor(np.column_stack([np.ones(24)] + [g(k * angle) for k in (1, 2, 3, 4) for g in (np.sin, np.cos)]))

    def shaped(o):
        o = (o.view(-1, 7, 9) @ waves.T).permute(0, 2, 1)  # days, hours, seven numbers
        m = middle + o[..., 0]
        up = torch.cumsum(torch.exp(above + 0.5 * o[..., 1:4]), -1)
        down = torch.flip(torch.cumsum(torch.flip(torch.exp(below + 0.5 * o[..., 4:7]), [-1]), -1), [-1])
        return torch.cat([m[..., None] - down, m[..., None], m[..., None] + up], -1)

    month = (old.index.year * 12 + old.index.month).to_numpy()
    made, unseen, count = np.zeros((len(new), 24, 7)), np.zeros((len(old), 24, 7)), np.zeros(len(old))
    for n in range(nets):
        torch.manual_seed(n)
        months = np.unique(month)[np.random.default_rng(1000 + n // folds).permutation(len(np.unique(month)))]
        out = np.isin(month, months[n % folds :: folds])
        pool = torch.tensor(np.flatnonzero(~out))
        net = nn.Sequential(nn.Dropout(0.075), nn.Linear(z.shape[1], hidden), nn.SiLU(), nn.Dropout(0.15), nn.Linear(hidden, hidden), nn.SiLU(), nn.Linear(hidden, 63))
        with torch.no_grad():
            net[-1].weight *= 0.05
            net[-1].bias *= 0
        optimiser = torch.optim.AdamW(net.parameters(), lr=3e-3, weight_decay=3e-2)
        schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, 3e-3, total_steps=steps)
        for _ in range(steps):
            i = pool[torch.randint(0, len(pool), (256,))]
            e = y[i][..., None] - shaped(net(z[i]))
            loss = (torch.maximum(levels * e, (levels - 1) * e) * known[i][..., None] * weight[i]).mean()
            optimiser.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimiser.step()
            schedule.step()
        net.eval()
        with torch.no_grad():
            made += shaped(net(zn)).numpy() / nets
            unseen[out] += shaped(net(z[torch.tensor(out)])).numpy()
            count[out] += 1
    seen = table.notna().to_numpy()
    q, truth, w = (unseen / count[:, None, None])[seen], table.to_numpy()[seen], np.repeat(weight.numpy()[:, 0], 24, axis=1)[seen]
    widths = np.arange(0.8, 2.01, 0.05)
    wider = lambda v, k: v[..., 3:4] + k * (v - v[..., 3:4])  # noqa: E731
    best = widths[np.argmin([w @ ls.pinball(truth, wider(q, k)) for k in widths])]
    return wider(made, best)[new.index.get_indexer(x["local_day"]), x["local_hour"].to_numpy()]


def neural_network(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame, hidden: int = 128) -> np.ndarray:
    a, b, left, start, unit = start_from(xt, yt, x)
    recent = xt["miss_abs_28d"].median()
    return start[:, None] + unit[:, None] * network(xt, left, x, day_inputs(xt, a, recent), day_inputs(x, b, recent), hidden)


# --- the same network without NYISO's forecast ----------------------------------------


def known_load(x: pd.DataFrame) -> pd.DataFrame:
    """``x`` with the load that is known at 10:00 on D-1: whole days up to D-2, and D-1 until 09:00. Columns begin with "own"."""
    load = x["load"].where(ls.usable(x))
    grid = lambda v: v.groupby([x["local_day"], x["local_hour"]]).mean().unstack().reindex(index=pd.date_range(x["local_day"].min(), x["local_day"].max()), columns=range(24)).ffill(axis=1, limit=1)  # noqa: E731
    load, temp = grid(load), grid(x["temp"])
    week = lambda v: v.shift(2).rolling(7, min_periods=5).mean()  # noqa: E731
    usual, month = week(load), load.shift(2).rolling(28, min_periods=20).mean()
    day, hour = x["local_day"], x["local_hour"].to_numpy()
    at = lambda t: t.to_numpy()[t.index.get_indexer(day), hour]  # noqa: E731
    daily = {
        "own level": usual.mean(axis=1) / month.mean(axis=1), "own morning": (load.loc[:, :8].shift(1) / usual.loc[:, :8]).mean(axis=1), "own warmth": week(temp).mean(axis=1),
        "own heat": (week(temp) - 18).clip(lower=0).mean(axis=1), "own warmth, D-2": temp.shift(2).mean(axis=1),
    }
    return x.assign(**{"own usual": at(usual), "own day 2": at(load.shift(2)), "own last week": at(load.shift(7))}, **{k: day.map(v).to_numpy() for k, v in daily.items()})


def own_inputs(x: pd.DataFrame) -> pd.DataFrame:
    by = x.groupby("local_day")
    d, level = by.first(), by["own usual"].mean()
    names = ["blend_tmean", "blend_tmax", "blend_tmin", "blend_wbmax", "blend_wbmin", "blend_tmean_1", "blend_tmean_2", "year_sin", "year_cos", "holiday", "after_holiday", "bridge",
             "own level", "own morning", "own warmth", "own heat", "own warmth, D-2"]
    out = {k: d[k] for k in names}
    out |= {"year_sin2": 2 * d["year_sin"] * d["year_cos"], "year_cos2": d["year_cos"] ** 2 - d["year_sin"] ** 2, "wind": by["wind"].mean(), "heat": (d["blend_wbmax"] - 17).clip(lower=0),
            "cold": (8 - d["blend_tmean"]).clip(lower=0), "heat, D-1": (d["blend_tmean_1"] - 18).clip(lower=0), "day 2": by["own day 2"].mean() / level, "last week": by["own last week"].mean() / level}
    out |= {f"weekday {k}": pd.Series(1.0 * (d.index.dayofweek == k), d.index) for k in range(7)}
    course = {"usual": x["own usual"] / x["local_day"].map(level), "day 2": x["own day 2"] / x["own usual"], "last week": x["own last week"] / x["own usual"], "temp": x["temp"], "wet": x["wet"], "cloud": x["cloud"]}
    steps = [v.groupby([x["local_day"], x["local_hour"] // 3]).mean().unstack().add_prefix(f"{k} ") for k, v in course.items()]
    return pd.concat([pd.DataFrame(out), *steps], axis=1).astype(float)


def own_network(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame, hidden: int = 256) -> np.ndarray:
    """Starts from the mean load of the same hour over the last seven known days, in steps of 5% of it. Nothing of NYISO's forecast goes in."""
    ok = xt["own usual"].notna()
    xt, yt = xt[ok], yt[ok]
    left = np.clip((yt / xt["own usual"] - 1).to_numpy() / 0.05, -12, 12)
    return x["own usual"].to_numpy()[:, None] * (1 + 0.05 * network(xt, left, x, own_inputs(xt), own_inputs(x), hidden))


# --- pretrained model for tables ------------------------------------------------------


def pretrained_tables(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame) -> np.ndarray:
    """TabICL, a network trained beforehand on made-up tables. It reads the earlier hours as examples, three hours of the day at a time."""
    from tabicl import TabICLRegressor

    a, b, left, start, unit = start_from(xt, yt, x)
    more = lambda f, z: f.drop(columns=[c for c in f if c.startswith("abs_")]).assign(  # noqa: E731
        age=(z["local_day"] - pd.Timestamp("2010-01-01")).dt.days, weekday=z["weekday"], year_sin=z["year_sin"], year_cos=z["year_cos"], tmean=z["blend_tmean"], temp=z["temp"], wind=z["wind"])
    a, b = more(a, xt), more(b, x)
    usual, out = a.median(), np.empty((len(x), 7))
    for k in range(8):
        old, now = (xt["local_hour"] // 3 == k).to_numpy(), (x["local_hour"] // 3 == k).to_numpy()
        model = TabICLRegressor(n_estimators=1, device="cpu", random_state=0).fit(a[old].fillna(usual).to_numpy(), left[old])
        out[now] = model.predict(b[now].fillna(usual).to_numpy(), output_type="quantiles", alphas=list(LEVELS))
    return start[:, None] + unit[:, None] * np.sort(out, axis=1)


TRAINED = {"similar days": similar_days, "random forest": random_forest, "quantile regression": quantile_regression, "neural network": neural_network, "network without NYISO": own_network, "pretrained, tables": pretrained_tables}


# --- pretrained model for time series --------------------------------------------------

REACH = 16384  # hours of the past that the model reads, 22 months
REVISION = "beab35ff4ac40b6a0c1c814cc2911c87af64cc2f"
SERIES = {"pretrained, time series": ("temp", "wet", "off")}


def pretrained_series(x: pd.DataFrame, days: list[pd.Timestamp], known: tuple[str, ...], pipeline=None, reach: int = REACH) -> pd.DataFrame:
    """Chronos-3 (Amazon, 46 million parameters), used as it comes. For day D it reads the load up to 09:00 on D-1, and the forecast weather and days off up to the end of D.
    It never sees Gridcast's inputs or misses. Each day is forecast by itself."""
    if pipeline is None:
        import torch
        from chronos import Chronos3Pipeline

        torch.set_num_threads(1)
        pipeline = Chronos3Pipeline.from_pretrained("amazon/chronos-3-mini", revision=REVISION, device_map="cpu")
    z = pd.DataFrame({"iso": x["iso"], "temp": x["temp"], "wet": x["wet"], "off": ((x["weekday"] >= 5) | (x["holiday"] > 0)).astype(float)})[list(known)]
    load = x["load"].where(~frozen(x.index)).to_numpy(np.float32)
    values, day, hour, out = z.to_numpy(np.float32), x["local_day"].to_numpy(), x["local_hour"].to_numpy(), []
    for d in days:
        rows = np.flatnonzero(day == np.datetime64(d))
        start, end = np.flatnonzero((day == np.datetime64(d - DAY)) & (hour <= 8))[-1] + 1, rows[-1] + 1
        past = slice(max(0, start - reach), start)
        task = {"target": load[past], "past_covariates": {k: values[past, i] for i, k in enumerate(z)}, "future_covariates": {k: values[start:end, i] for i, k in enumerate(z)}}
        # by default the library lets the series of one call learn from each other, rounds and cuts at zero: all three are off
        q, _ = pipeline.predict_quantiles([task], prediction_length=int(end - start), quantile_levels=list(LEVELS), cross_learning=False, snap_integers=False, clip_nonnegative=False)
        q = q[0].squeeze(0).numpy()
        out.append(pd.DataFrame(np.sort(q if q.shape[-1] == 7 else q.T, axis=1)[-len(rows):], index=x.index[rows], columns=LEVELS))
    return pd.concat(out)


# --- forecasts, kept in data/research ----------------------------------------------------

OLD, RECENT = ("2011-01", "2019-12"), ("2025-01", "2026-11")
CHOICE = (2011, 2012, 2013, 2014)  # settings and weights
JUDGED = (2015, 2016, 2017, 2018, 2019)
CLEAN = pd.Timestamp("2025-01-16")  # the pretrained time-series model learnt from public data up to the day before
EVERY, EPOCH = 3, pd.Timestamp("2011-01-01")  # of 2011 to 2014 it forecasts every third day


@lru_cache
def table_of(years: str) -> pd.DataFrame:
    if years == "old":
        x = known_load(older_years.inputs())
        return x[x["local_day"] >= "2008-11-01"]
    x = known_load(pd.read_parquet(bronze.ROOT / "data" / "silver" / "load_inputs.parquet"))
    return x[x["local_day"] >= "2023-02-01"]  # as in the live forecast


def scored(x: pd.DataFrame, years: str) -> pd.Series:
    return older_years.whole(x) if years == "old" else x["iso"].notna().groupby(x["local_day"]).transform("all")


def fit_month(job: tuple[str, str, str]) -> None:
    """One method, one month, learning from days that ended two days before it: three years of them for 2011 to 2019, all since February 2023 for today's years."""
    years, name, month = job[0], job[1], pd.Period(job[2], "M")
    path = HOME / years / f"{name}-{month}.parquet"
    if path.exists():
        return
    x, start = table_of(years), month.start_time
    day, whole = x["local_day"], scored(x, years)
    train = whole & ls.usable(x) & (day < start - 2 * DAY) & (day >= start - (older_years.MEMORY if years == "old" else pd.DateOffset(years=9)))
    now = whole & (day >= start) & (day <= month.end_time)
    if not now.any():  # November 2012
        return
    methods = {**load_models.PARTS, "boosted trees": partial(trees.fit_predict, cfg={"threads": 1}), "simple rule": ls.strong_iso, **TRAINED}
    block = x.drop(columns="load")
    q = np.asarray(methods[name](block[train].copy(), x.loc[train, "load"].copy(), block[now].copy()), dtype=float)
    if not np.isfinite(q).all() or (np.diff(q, axis=1) < -1e-6).any():
        raise ValueError(f"{name} {month}: a level is missing or crosses another")
    pd.DataFrame(q, x.index[now], [str(level) for level in LEVELS]).to_parquet(path)


def fit(years: str) -> None:
    (HOME / years).mkdir(parents=True, exist_ok=True)
    names = [*TRAINED] + ([] if years == "old" else [*PARTS, "simple rule"])
    jobs = [(years, n, str(m)) for n in names for m in pd.period_range(*(OLD if years == "old" else RECENT), freq="M")]
    with ProcessPoolExecutor(CORES) as pool:
        list(pool.map(fit_month, jobs))


def series_month(job: tuple[str, str, str]) -> None:
    years, name, month = job[0], job[1], pd.Period(job[2], "M")
    path = HOME / years / f"{name}-{month}.parquet"
    if path.exists():
        return
    x = table_of(years)
    every = EVERY if month.year in CHOICE else 1
    days = [d for d in pd.DatetimeIndex(x.loc[scored(x, years), "local_day"].unique()) if d.to_period("M") == month and (d - EPOCH).days % every == 0]
    if days:
        pretrained_series(x, days, SERIES[name]).set_axis([str(level) for level in LEVELS], axis=1).to_parquet(path)


def pretrained(years: str) -> None:
    (HOME / years).mkdir(parents=True, exist_ok=True)
    jobs = [(years, n, str(m)) for m in pd.period_range(*(OLD if years == "old" else RECENT), freq="M") for n in SERIES]
    with ProcessPoolExecutor(CORES) as pool:
        list(pool.map(series_month, jobs))


def forecasts(years: str, which: tuple[int, ...]) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """The usable hours of some years and each method's levels there. Of 2011 to 2014 only every third day, which the pretrained series has."""
    names, made = [*TRAINED, *SERIES] + ([] if years == "old" else [*PARTS, "simple rule"]), {}
    for n in names:
        made[n] = pd.concat([pd.read_parquet(p) for p in sorted((HOME / years).glob(f"{n}-*.parquet")) if int(p.stem[-7:-3]) in which])
    if years == "old":
        kept = older_years.forecasts()
        made |= {n: kept[[f"{n}|{level}" for level in LEVELS]] for n in (*PARTS, "simple rule")}
    x = table_of(years)
    first, last = pd.Period(OLD[0] if years == "old" else RECENT[0], "M").start_time, pd.Period(OLD[1] if years == "old" else RECENT[1], "M").end_time
    rows = x["local_day"].dt.year.isin(which) & x["local_day"].between(first, last) & ls.usable(x) & scored(x, years)
    if set(which) <= set(CHOICE):
        rows &= (x["local_day"] - EPOCH).dt.days % EVERY == 0
    rows = x.index[rows]
    for n, f in made.items():
        if not rows.isin(f.index).all():
            raise SystemExit(f"{n}: {(~rows.isin(f.index)).sum()} of {len(rows)} hours have no forecast yet")
    return x.loc[rows], {n: f.loc[rows].to_numpy() for n, f in made.items()}


# --- mixtures --------------------------------------------------------------------------

GRIDCAST, SAME, HALF = "Gridcast", "its three parts, new weights", "half Gridcast, half pretrained"  # the last has no fitted weight
SIX, SEVEN = "with six methods", "with all seven"
MIXTURES = {  # what goes in, all levels averaged one by one
    SAME: PARTS,
    SIX: (*PARTS, *TRAINED),
    SEVEN: (*PARTS, *TRAINED, *SERIES),
}


def weights(y: np.ndarray, q: list[np.ndarray]) -> np.ndarray:
    """Weights from zero to one that add up to one, with the least range loss of the average."""
    s, n = np.stack(q), len(q)
    loss = lambda w: ls.pinball(y, np.tensordot(w, s, 1)).mean()  # noqa: E731
    slope = lambda w: (s * np.where(y[:, None] > np.tensordot(w, s, 1), -LEVELS, 1 - LEVELS)).mean(axis=(1, 2))  # noqa: E731
    r = minimize(loss, np.full(n, 1 / n), jac=slope, method="SLSQP", bounds=[(0, 1)] * n, constraints={"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones(n)},
                 options={"ftol": 1e-8, "maxiter": 500})
    if not r.success:
        raise RuntimeError(r.message)
    w = np.clip(r.x, 0, 1)
    return w / w.sum()


def rounded(names: tuple[str, ...], w: np.ndarray) -> dict[str, float]:
    """In hundredths that still add up to one: a sum of 0.99 would lower every forecast by 1%."""
    r = np.round(w, 2)
    r[np.argmax(r)] += 1 - r.sum()
    return {n: round(float(v), 2) for n, v in zip(names, r) if v > 0.005}


def mixed(made: dict[str, np.ndarray], w: dict[str, float]) -> np.ndarray:
    return sum(share * made[n] for n, share in w.items())


def with_mixtures(made: dict[str, np.ndarray], chosen: dict[str, dict[str, float]]) -> dict[str, np.ndarray]:
    out = {GRIDCAST: np.mean([made[p] for p in PARTS], axis=0)} | made | {m: mixed(made, w) for m, w in chosen.items()}
    return out | {HALF: (out[GRIDCAST] + made["pretrained, time series"]) / 2}


# --- scores ----------------------------------------------------------------------------


def against(x: pd.DataFrame, new: np.ndarray, old: np.ndarray, rows: np.ndarray | None = None) -> dict:
    """Range loss and mean error of ``new`` next to ``old`` on some hours, with the statistic of the weekly savings."""
    k = np.ones(len(x), bool) if rows is None else np.asarray(rows)
    y, i = x["load"].to_numpy()[k], x.index[k]
    a, b = ls.pinball(y, new[k]), ls.pinball(y, old[k])
    ea, eb = (np.abs(q[k][:, ls.MIDDLE] - y) for q in (new, old))
    week = pd.DataFrame({"new": a, "old": b}).groupby(x["local_day"][k].dt.to_period("W-SUN").to_numpy()).sum()
    return {"hours": int(k.sum()), "loss": [float(b.mean()), float(a.mean())], "cut": ls.gain(a, b, i), "mean error": [float(eb.mean()), float(ea.mean())], "mean error cut": ls.gain(ea, eb, i),
            "statistic": statistic(week["new"].to_numpy(), week["old"].to_numpy(), 0.0, TOGETHER_MILD), "inside 90%": [float(np.mean((y >= q[k][:, 0]) & (y <= q[k][:, -1]))) for q in (old, new)],
            "misses alike": float(np.corrcoef(new[k][:, ls.MIDDLE] - y, old[k][:, ls.MIDDLE] - y)[0, 1])}


def summer(x: pd.DataFrame) -> np.ndarray:
    return x["local_day"].dt.month.isin([6, 7, 8]).to_numpy()


def cases(x: pd.DataFrame) -> dict[str, np.ndarray]:
    seasons = {"December to February": (12, 1, 2), "March to May": (3, 4, 5), "June to August": (6, 7, 8), "September to November": (9, 10, 11)}
    peaks = {"peak below 7,000 MW": (0, 7000), "7,000 to 8,000 MW": (7000, 8000), "8,000 to 9,000 MW": (8000, 9000), "9,000 MW or more": (9000, np.inf)}
    out = {str(y): x["local_day"].dt.year == y for y in sorted(x["local_day"].dt.year.unique())}
    out |= {k: x["local_day"].dt.month.isin(m) for k, m in seasons.items()} | {k: x["iso_day_max"].ge(a) & x["iso_day_max"].lt(b) for k, (a, b) in peaks.items()}
    return {k: v.to_numpy() for k, v in (out | {"5% of hours forecast highest": x["iso"] >= x["iso"].quantile(0.95)}).items()}


def scores(x: pd.DataFrame, q: dict[str, np.ndarray]) -> dict:
    """Every method and mixture against Gridcast, and the mixtures against the three parts with new weights."""
    out = {"methods": {n: against(x, f, q[GRIDCAST]) | {"June to August": against(x, f, q[GRIDCAST], summer(x))} for n, f in q.items() if n != GRIDCAST}}
    more = [m for m in MIXTURES if m != SAME]
    out["against new weights"] = {n: against(x, f, q[SAME]) for n, f in q.items() if n not in (GRIDCAST, SAME)}
    out["all seven against six"] = {SEVEN: against(x, q[SEVEN], q[SIX])}
    out["cases"] = {m: {c: against(x, q[m], q[GRIDCAST], k) for c, k in cases(x).items()} for m in (SAME, *more)}
    # the correction for mild days, which is tested in 2027, on both sides
    mild = {n: mild_day.forecast(x, q[n]) for n in (GRIDCAST, *more)}
    out["with the mild-day correction"] = {m: against(x, mild[m], mild[GRIDCAST]) for m in more}
    return out


LEAST, BOUND, BOUND_ALONE = 0.01, 2.5, 2.75
RIVALS = {SIX: (GRIDCAST, SAME), SEVEN: (GRIDCAST, SAME, SIX)}  # what a mixture must beat
(SERIES_NAME,) = SERIES


def beats(x: pd.DataFrame, new: np.ndarray, old: np.ndarray, least: float = LEAST) -> bool:
    s = against(x, new, old)
    return bool(s["statistic"] >= BOUND and s["cut"][0] >= least)


def passes(x: pd.DataFrame, q: dict[str, np.ndarray]) -> dict:
    """The rule of docs/other_methods.md on 2015 to 2019, and for the pretrained series once more on the days it cannot have seen."""
    out = {m: {f"better than: {r}": beats(x, q[m], q[r]) for r in rivals} | {"summer not worse": bool(against(x, q[m], q[GRIDCAST], summer(x))["cut"][0] >= 0)} for m, rivals in RIVALS.items()}
    return {m: v | {"passes": all(v.values())} for m, v in out.items()}


def alone(x: pd.DataFrame, q: dict[str, np.ndarray]) -> dict:
    """Is one method by itself better than Gridcast, and not only than its present weights?"""
    return {n: bool(against(x, q[n], q[GRIDCAST])["statistic"] >= BOUND_ALONE and against(x, q[n], q[SAME])["cut"][0] > 0) for n in (*TRAINED, *SERIES)}


def carries_over(x: pd.DataFrame, q: dict[str, np.ndarray]) -> dict:
    """Above zero in both of today's years, against everything it had to beat."""
    year = lambda n, r: {str(y): against(x, q[n], q[r], x["local_day"].dt.year == y)["cut"][0] for y in (2025, 2026)}  # noqa: E731
    return {n: {r: year(n, r) for r in RIVALS.get(n, (GRIDCAST, SAME))} for n in (*TRAINED, *SERIES, *RIVALS)}


def keep(part: str, value: dict) -> None:
    tidy = lambda v: {str(k): tidy(u) for k, u in v.items()} if isinstance(v, dict) else [tidy(u) for u in v] if isinstance(v, (list, tuple)) else round(v, 5) if isinstance(v, float) else v  # noqa: E731
    text = json.dumps(kept() | {part: tidy(value)}, indent=1)
    AUDIT.write_text(re.sub(r"\[[^\[\]{}]*\]", lambda m: " ".join(m[0].split()), text) + "\n")  # a list on one line


def show(name: str, s: dict) -> None:
    print(f"{name:32s} loss {s['loss'][1]:6.2f}  mean error {s['mean error'][1]:6.1f}  cut {100 * s['cut'][0]:5.1f}% ({100 * s['cut'][1]:.1f} to {100 * s['cut'][2]:.1f})  statistic {s['statistic']:5.1f}"
          f"  inside {100 * s['inside 90%'][1]:.1f}%  alike {s['misses alike']:.2f}" + (f"  summer {100 * s['June to August']['cut'][0]:.1f}%" if "June to August" in s else ""))


def report(out: dict) -> None:
    for n, s in out["methods"].items():
        show(n, s)
    for part in ("against new weights", "all seven against six", "with the mild-day correction"):
        print(part)
        for n, s in out[part].items():
            show(n, s)


def kept() -> dict:
    return json.loads(AUDIT.read_text()) if AUDIT.exists() else {}


def develop() -> None:
    """Weights of the mixtures from 2011 to 2014. Their scores on the same years are flattered."""
    if "2015 to 2019" in kept():
        raise SystemExit("the weights are fixed once 2015 to 2019 has been judged")
    x, made = forecasts("old", CHOICE)
    y = x["load"].to_numpy()
    chosen = {m: rounded(names, weights(y, [made[n] for n in names])) for m, names in MIXTURES.items()}
    out = scores(x, with_mixtures(made, chosen))
    keep("2011 to 2014", {"weights": chosen, **out})
    print(json.dumps(chosen, indent=1))
    report(out)


def judge() -> None:
    if "2015 to 2019" in kept():
        raise SystemExit("2015 to 2019 has been judged, and that is done once")
    x, made = forecasts("old", JUDGED)
    q = with_mixtures(made, kept()["2011 to 2014"]["weights"])
    out = scores(x, q) | {"rule": passes(x, q), "better alone": alone(x, q)}
    keep("2015 to 2019", out)
    report(out)
    print(json.dumps({k: out[k] for k in ("rule", "better alone")}, indent=1))


def recent() -> None:
    x, made = forecasts("recent", (2025, 2026))
    q = with_mixtures(made, kept()["2011 to 2014"]["weights"])
    late = (x["local_day"] >= CLEAN).to_numpy()
    z, r = x[late], {n: f[late] for n, f in q.items()}
    out = scores(x, q) | {"carries over": carries_over(x, q)}
    clean = {n: {rival: against(z, r[n], r[rival]) for rival in rivals} for n, rivals in {SERIES_NAME: (GRIDCAST, SAME), **RIVALS}.items()}
    alone_too = bool(clean[SERIES_NAME][GRIDCAST]["statistic"] >= BOUND and clean[SERIES_NAME][SAME]["cut"][0] > 0)
    out["from 16 January 2025"] = clean | {"rule": passes(z, r), "carries over": carries_over(z, r), "better alone": {SERIES_NAME: alone_too}}
    keep("2025 and 2026", out)
    report(out)
    print("from 16 January 2025")
    for n, rivals in clean.items():
        for rival, v in rivals.items():
            show(f"{n[:16]} / {rival[:12]}", v)
    print(json.dumps({"all": out["carries over"], **{k: out["from 16 January 2025"][k] for k in ("rule", "carries over", "better alone")}}, indent=1))


def anatomy(x: pd.DataFrame, q: dict[str, np.ndarray]) -> dict:
    """Of what each forecast's misses are made, and how alike they are to the misses of Gridcast and of NYISO."""
    y, day = x["load"].to_numpy(), x["local_day"].to_numpy()
    miss = {n: f[:, ls.MIDDLE] - y for n, f in q.items()} | {"NYISO": x["iso"].to_numpy() - y}
    out = {}
    for n, e in miss.items():
        shift = pd.Series(e).groupby(day).transform("mean").to_numpy()
        out[n] = {"mean error": float(np.abs(e).mean()), "bias": float(e.mean()), "share of squared miss that is one shift of the day": float((shift**2).sum() / (e**2).sum()),
                  "alike Gridcast": float(np.corrcoef(e, miss[GRIDCAST])[0, 1]), "alike NYISO": float(np.corrcoef(e, miss["NYISO"])[0, 1])}
    return out


HOT = (pd.Timestamp("2025-06-23"), pd.Timestamp("2025-06-29"))  # the week that decides how much the pretrained series adds


def smaller() -> dict:
    """What is left with fewer methods, found after the results. Weights from 2011 to 2014 again, or a third each."""
    network, body = "neural network", "weather-driven"
    names = {"weather-driven and network": (body, network), "the same and the pretrained series": (body, network, SERIES_NAME)}
    x, made = forecasts("old", CHOICE)
    y = x["load"].to_numpy()
    chosen = {m: rounded(n, weights(y, [made[k] for k in n])) for m, n in names.items()} | {"a third each": {n: 1 / 3 for n in (body, network, SERIES_NAME)}}
    seven = kept()["2011 to 2014"]["weights"]
    out = {m: {"weights": w} for m, w in chosen.items()} | {SEVEN: {}, SIX: {}}
    for label, years, which in (("2015 to 2019", "old", JUDGED), ("from 16 January 2025", "recent", (2025, 2026))):
        x, made = forecasts(years, which)
        q, day = with_mixtures(made, seven | chosen), x["local_day"]
        base = (day >= CLEAN).to_numpy() if years == "recent" else np.ones(len(x), bool)
        parts = {label: base, f"{label}, June to August": base & summer(x)}
        if years == "recent":
            parts |= {"2025": base & (day.dt.year == 2025).to_numpy(), "2026": base & (day.dt.year == 2026).to_numpy(), "without 23 to 29 June 2025": base & ~day.between(*HOT).to_numpy()}
        for part, rows in parts.items():
            for m in out:
                out[m][part] = against(x, q[m], q[GRIDCAST], rows)
            out[SEVEN][f"{part}, against six"] = against(x, q[SEVEN], q[SIX], rows)
    for m, v in out.items():
        for part, r in v.items():
            if part != "weights":
                show(f"{m[:14]} / {part[-26:]}"[:45], r)
    return out


def after() -> None:
    """Looked at after the results; decides nothing."""
    chosen, out = kept()["2011 to 2014"]["weights"], {}
    for label, years, which in (("2011 to 2014", "old", CHOICE), ("2015 to 2019", "old", JUDGED), ("2025 and 2026", "recent", (2025, 2026))):
        x, made = forecasts(years, which)
        q, y = with_mixtures(made, chosen), x["load"].to_numpy()
        hour, bad = x["local_hour"].to_numpy(), pd.Series(np.abs(x["iso"].to_numpy() - y)).groupby(x["local_day"].to_numpy()).transform("mean").to_numpy()
        third = np.searchsorted(np.quantile(bad, [1 / 3, 2 / 3]), bad)
        week = x["local_day"].dt.to_period("W-SUN").to_numpy()
        saved = pd.Series(ls.pinball(y, q[GRIDCAST]) - ls.pinball(y, q[SEVEN])).groupby(week).sum().sort_values()
        out[label] = {
            "misses": anatomy(x, q),
            "best weights for these years themselves": {m: rounded(names, weights(y, [made[n] for n in names])) for m, names in MIXTURES.items()},
            "all seven, by hour": {k: against(x, q[SEVEN], q[GRIDCAST], (hour >= a) & (hour < b)) for k, (a, b) in {"0 to 6": (0, 6), "6 to 12": (6, 12), "12 to 18": (12, 18), "18 to 24": (18, 24)}.items()},
            "all seven, days by NYISO's miss": {k: against(x, q[SEVEN], q[GRIDCAST], third == i) for i, k in enumerate(("smallest third", "middle third", "largest third"))},
            "all seven, without the best 5% of weeks": against(x, q[SEVEN], q[GRIDCAST], ~np.isin(week, saved.index[-int(np.ceil(0.05 * len(saved))) :])),
            "pretrained series, cases": {c: against(x, q[SERIES_NAME], q[GRIDCAST], k) for c, k in cases(x).items()},
        }
    keep("after the results", out)
    keep("smaller mixtures, after the results", smaller())
    for label, v in out.items():
        print(label)
        print(pd.DataFrame(v["misses"]).T.round(2).to_string())
        print(json.dumps(v["best weights for these years themselves"]))
        for part in list(v)[2:]:
            for k, r in v[part].items() if "loss" not in v[part] else [(part, v[part])]:
                show(k[:32], r)


if __name__ == "__main__":
    command, *rest = sys.argv[1:]
    {"fit": fit, "pretrained": pretrained, "develop": develop, "judge": judge, "recent": recent, "after": after}[command](*rest)
