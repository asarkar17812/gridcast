"""The mix of three methods that is recorded every morning in 2027, beside Gridcast's own forecast of 10:00: docs/mix_2027.md

    mix = (weather-driven part of Gridcast + neural network + pretrained time-series model) / 3      level by level

- the weather-driven part is one of the three models in Gridcast's frozen average, as src/gridcast/load_models makes it;
- the neural network is ``neural_network`` in scripts/other_methods.py: 20 small networks, fitted on the month's training table;
- the pretrained model is ``pretrained_series`` there: Chronos-3 mini, which never sees the grid operator's forecast.

It is made from two tables only: the inputs that the forecast of 10:00 for the day was made from, and the training table of the
month. This file and other_methods.py are the model, and they stay as they are from the first day that counts. What reads, saves
and uploads is scripts/mix_forecast.py. Nothing that makes another forecast imports either of them.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import other_methods as methods  # noqa: E402
from gridcast import load_models  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
MIX, WEATHER, NETWORK, SERIES = "mix", "weather", "network", "series"  # as the columns of a saved forecast begin
PARTS = (WEATHER, NETWORK, SERIES)


def known(x: pd.DataFrame, train: pd.DataFrame, day: pd.Timestamp) -> pd.DataFrame:
    """Every hour up to the end of ``day`` as it was known when the forecast of 10:00 was made. ``x`` holds that forecast's saved
    inputs, and ``train`` the hours before them. The training table lacks the hours whose load is of no use. They come back
    without a load, with the weather between their neighbours."""
    if "load" not in x:
        raise ValueError(f"{day:%Y-%m-%d}: the saved inputs hold no load")
    x = x[x["local_day"] <= day]
    if train.index.max() < x.index.min() - DAY:
        raise ValueError(f"{day:%Y-%m-%d}: days are missing between the training table and the saved inputs")
    x = pd.concat([train[train.index < x.index.min()], x])
    whole = pd.date_range(x.index.min(), x.index.max(), freq="h")
    if len(whole) == len(x):
        return x
    lost = whole.difference(x.index)
    local = lost.tz_convert(EASTERN)
    x = x.reindex(whole)
    x.loc[lost, "local_day"], x.loc[lost, "local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    x.loc[lost, "weekday"], of_day = local.dayofweek, x["local_day"]
    x["holiday"] = x["holiday"].fillna(x["holiday"].groupby(of_day).transform("max")).fillna(0)
    for name in ("temp", "wet"):
        x.loc[lost, name] = x[name].interpolate().loc[lost]
    return x.assign(local_hour=x["local_hour"].astype(int))


def pipeline(folder: Path):
    """The pretrained model from the two files kept in ``folder``. Nothing is downloaded, and no code of the download is run."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from chronos import Chronos3Pipeline

    torch.set_num_threads(1)
    return Chronos3Pipeline.from_pretrained(folder, device_map="cpu", local_files_only=True)


def weather(x: pd.DataFrame, train: pd.DataFrame, day: pd.Timestamp, folder: Path) -> np.ndarray:
    return load_models.PARTS["weather-driven"](train.drop(columns="load"), train["load"], x[x["local_day"] == day].drop(columns="load"))


def network(x: pd.DataFrame, train: pd.DataFrame, day: pd.Timestamp, folder: Path) -> np.ndarray:
    return methods.neural_network(train.drop(columns="load"), train["load"], x[x["local_day"] == day].drop(columns="load"))


def series(x: pd.DataFrame, train: pd.DataFrame, day: pd.Timestamp, folder: Path) -> np.ndarray:
    return methods.pretrained_series(known(x, train, day), [day], methods.SERIES[methods.SERIES_NAME], pipeline(folder)).to_numpy()


MAKERS = {WEATHER: weather, NETWORK: network, SERIES: series}


def columns(name: str) -> list[str]:
    return [f"{name}_q{round(level * 100):02d}" for level in ls.LEVELS]


def forecast(x: pd.DataFrame, train: pd.DataFrame, day: pd.Timestamp, folder: Path) -> pd.DataFrame:
    """The mix and its three parts for the hours of ``day``, seven levels each, in MW. ``folder`` holds the pretrained model."""
    rows = x[x["local_day"] == day]
    made = {name: np.asarray(MAKERS[name](x.copy(), train.copy(), day, folder), dtype=float) for name in PARTS}
    for name, q in made.items():
        if q.shape != (len(rows), len(ls.LEVELS)) or not np.isfinite(q).all() or (np.diff(q, axis=1) < 0).any():
            raise ValueError(f"{name}: forecast is missing or its levels cross")
    made = {MIX: sum(made.values()) / len(made)} | made
    table = {"local_hour": rows["local_hour"]} | {column: values for name, q in made.items() for column, values in zip(columns(name), q.T)}
    return pd.DataFrame(table, index=rows.index).rename_axis("valid_time_utc")
