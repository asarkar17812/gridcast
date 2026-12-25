"""Score day-ahead load forecasts and their ranges.

A forecast is a table of quantiles (``LEVELS``) for every hour, made at 10:00 on
D-1 by a model refitted each month. Its middle value is the point forecast.

Two benchmarks that need no fitted model:

- ``debiased_iso``: the ISO forecast with its mean error of the last 28 days, by
  clock hour, removed. Its ranges come from the past year's remaining misses and
  widen with the square of the day's forecast peak, because misses do. This is
  the official benchmark.
- ``strong_iso``: the same with recent errors faded out gradually and a quarter
  of this morning's unusual miss carried over.

Their constants (28 days, square, 20-day half-life, a quarter) were chosen on
2024-25, like the models.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from gridcast.load_inputs import frozen
from gridcast.timeutil import EASTERN

LEVELS = np.array([0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95])
MIDDLE = 3
# (training inputs, training load, inputs to forecast) -> one row of quantiles per hour, in MW
FitPredict = Callable[[pd.DataFrame, pd.Series, pd.DataFrame], np.ndarray]


def usable(x: pd.DataFrame) -> pd.Series:
    return pd.Series(~frozen(x.index), index=x.index) & x["load"].notna()


def rolling_forecast(fit_predict: FitPredict, x: pd.DataFrame, year: int) -> pd.DataFrame:
    """Monthly refits on days that ended at least two days before the month.

    The load column is not passed in. Each row of the month must be forecast on
    its own: later rows hold earlier rows' load as lags. ``alone`` checks that.
    """
    day, good, parts = x["local_day"], usable(x), []
    inputs = x.drop(columns="load")
    for month in pd.period_range(f"{year}-01", f"{year}-12", freq="M"):
        train, now = good & (day < month.start_time - pd.Timedelta(days=2)), (day >= month.start_time) & (day <= month.end_time)
        if now.any():
            q = np.asarray(fit_predict(inputs[train].copy(), x.loc[train, "load"].copy(), inputs[now].copy()), dtype=float)
            parts.append(pd.DataFrame(q, index=x.index[now], columns=LEVELS))
    f = pd.concat(parts)
    if not np.isfinite(f.to_numpy()).all():
        raise ValueError("forecast must be finite for every hour")
    if (np.diff(f.to_numpy(), axis=1) < 0).any():
        raise ValueError("quantiles must not cross")
    return f


def alone(fit_predict: FitPredict, x: pd.DataFrame, month: str, every: int = 5) -> float:
    """Largest difference (MW) between forecasting a whole month at once and one day at a time."""
    start = pd.Period(month, "M").start_time
    inputs, train = x.drop(columns="load"), usable(x) & (x["local_day"] < start - pd.Timedelta(days=2))
    block = inputs[(inputs["local_day"] >= start) & (inputs["local_day"] <= pd.Period(month, "M").end_time)]
    run = lambda rows: np.asarray(fit_predict(inputs[train].copy(), x.loc[train, "load"].copy(), rows.copy()))  # noqa: E731
    whole = pd.DataFrame(run(block), index=block.index)
    days = block["local_day"].unique()[::every]
    return max(float(np.abs(run(rows := block[block["local_day"] == d]) - whole.loc[rows.index].to_numpy()).max()) for d in days)


def _with_ranges(middle: Callable[[pd.DataFrame], pd.Series]) -> FitPredict:
    size = lambda z: (z["iso_day_max"] / 6000) ** 2  # noqa: E731

    def fit_predict(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame) -> np.ndarray:
        recent = xt["local_day"] > xt["local_day"].max() - pd.Timedelta(days=365)
        left = ((yt - middle(xt)) / size(xt))[recent]
        spread = left.groupby(xt.loc[recent, "local_hour"]).quantile(LEVELS).unstack().to_numpy()
        spread = spread - spread[:, [MIDDLE]]  # the range, not a second bias correction
        return middle(x).to_numpy()[:, None] + size(x).to_numpy()[:, None] * spread[x["local_hour"]]

    return fit_predict


debiased_iso = _with_ranges(lambda z: z["iso"] + z["miss_hour_28d"].fillna(0))
strong_iso = _with_ranges(lambda z: z["iso"] + z["miss_hour_faded"].fillna(0) + 0.25 * (z["miss_morning"] - z["miss_28d"]).fillna(0))
published_iso = _with_ranges(lambda z: z["iso"])


def pinball(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Loss per hour, averaged over the quantile levels, in MW."""
    miss = y[:, None] - q
    return np.maximum(LEVELS * miss, (LEVELS - 1) * miss).mean(axis=1)


def summary(y: pd.Series, f: pd.DataFrame) -> dict:
    a, q = y.to_numpy(), f.to_numpy()
    e = q[:, MIDDLE] - a
    inside = lambda i, j: float(np.mean((a >= q[:, i]) & (a <= q[:, j])))  # noqa: E731
    return {
        "hours": len(a), "mae": float(np.abs(e).mean()), "rmse": float((e**2).mean() ** 0.5), "bias": float(e.mean()),
        "pinball": float(pinball(a, q).mean()), "cover_50": inside(2, 4), "cover_80": inside(1, 5), "cover_90": inside(0, 6),
        "above_95": float(np.mean(a > q[:, 6])), "below_5": float(np.mean(a < q[:, 0])), "width_90": float((q[:, 6] - q[:, 0]).mean()),
    }


def gain(new: np.ndarray, old: np.ndarray, index: pd.DatetimeIndex, draws: int = 4000) -> list[float]:
    """Share by which ``new`` cuts the summed loss ``old``, with a 95% interval from resampling whole weeks.

    Weeks run Monday to Sunday, so a slice of hours is not cut at an arbitrary
    weekday. For slices with few hot spells the interval is still only a guide.
    """
    local = index.tz_convert(EASTERN).tz_localize(None)
    week = np.unique((local - pd.Timestamp("2020-01-06")).days // 7, return_inverse=True)[1]
    n, o = np.bincount(week, new), np.bincount(week, old)
    pick = np.random.default_rng(0).integers(0, len(n), (draws, len(n)))
    low, high = np.quantile(1 - n[pick].sum(1) / o[pick].sum(1), [0.025, 0.975])
    return [float(1 - n.sum() / o.sum()), float(low), float(high)]


def slices(x: pd.DataFrame) -> dict[str, pd.Series]:
    """High-load hours are picked by the ISO forecast. Picking them by actual load would
    select hours that came in above forecast and make every honest forecast look low."""
    month = x["local_day"].dt.month
    peak = x.groupby("local_day")["iso"].transform("max") == x["iso"]
    return {
        "all hours": pd.Series(True, index=x.index),
        "June-August": month.isin([6, 7, 8]),
        "other months": ~month.isin([6, 7, 8]),
        "5% of hours forecast highest": x["iso"] >= x["iso"].quantile(0.95),
        "hour of the forecast peak": peak,
    }


def compare(x: pd.DataFrame, forecasts: dict[str, pd.DataFrame], against: str) -> dict:
    """Every forecast on every slice, with gains over ``against`` in point error and range loss."""
    z = x.loc[next(iter(forecasts.values())).index]
    z = z[usable(z)]
    out = {}
    for part, mask in slices(z).items():
        rows, y = z.index[mask], z.loc[mask, "load"]
        base = forecasts[against].loc[rows]
        out[part] = {}
        for name, f in forecasts.items():
            s = summary(y, f.loc[rows])
            if name != against:
                a, b = f.loc[rows].to_numpy(), base.to_numpy()
                s["mae_gain"] = gain(np.abs(a[:, MIDDLE] - y), np.abs(b[:, MIDDLE] - y), rows)
                s["pinball_gain"] = gain(pinball(y.to_numpy(), a), pinball(y.to_numpy(), b), rows)
            out[part][name] = s
    return out


def show(result: dict) -> None:
    for part, table in result.items():
        first = next(iter(table.values()))
        print(f"\n  {part} ({first['hours']:,} hours)")
        print(f"    {'':34s}{'MAE':>7s}{'bias':>7s}{'range loss':>11s}{'in 50%':>8s}{'in 80%':>8s}{'in 90%':>8s}{'width':>7s}   cut in MAE               cut in range loss")
        for name, s in table.items():
            g = lambda k: f"{s[k][0]:+6.1%} [{s[k][1]:+.1%}, {s[k][2]:+.1%}]" if k in s else ""  # noqa: E731
            print(f"    {name:34s}{s['mae']:7.1f}{s['bias']:+7.1f}{s['pinball']:11.2f}{s['cover_50']:8.1%}{s['cover_80']:8.1%}{s['cover_90']:8.1%}{s['width_90']:7.0f}   {g('mae_gain'):25s}{g('pinball_gain')}")
