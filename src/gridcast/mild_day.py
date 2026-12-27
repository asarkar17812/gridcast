"""A correction of the frozen load forecast for mild days, fixed before 2027 began and to be tested on 2027.

The rule of that test is docs/mild_day_2027.md. The daily run does not use this file.

Five changes in the weather say whether load will come in above or below the frozen average of three models. Their
sign turns at 18 degrees C, because colder weather raises load on a heating day and lowers it on a cooling day. All
seven levels move by the same amount, at most a quarter of the 90% range. In June to August, and on days for which
NYISO forecasts a peak of 8,000 MW or more or none at all, nothing changes.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Ridge fit on every usable hour from January 2024 to November 2026 (``fit``), rounded. Not refitted during the test.
WEIGHTS = {"change": 0.007, "trend": -0.244, "wind": 0.188, "cloud": 0.063, "spread": -0.061}
PENALTY = 2400.0  # as in scripts/load_experiments.py
SUMMER, HIGH = (6, 7, 8), 8000.0  # months, MW


def terms(x: pd.DataFrame) -> pd.DataFrame:
    """The five weather terms, each about 1 for a large change and never beyond 3. A missing input counts as no change."""
    mean = x["blend_tmean"]
    sign = ((18 - mean) / 6).clip(0, 1) - ((mean - 18) / 6).clip(0, 1)
    raw = {
        "change": (mean - x["blend_tmean_1"]) / 4,  # since the day before, degrees C
        "trend": (mean - x["blend_tmean_2"]) / 5,  # since two days before
        "wind": (x["wind"] - 4) / 2,
        "cloud": (x["cloud"] - 50) / 40,
        "spread": x["site_spread"] - 1,  # between Central Park, LaGuardia and JFK
    }
    return pd.DataFrame({name: v * sign for name, v in raw.items()}, index=x.index).fillna(0).clip(-3, 3)


def applies(x: pd.DataFrame) -> pd.Series:
    """Hours of days that the correction may change. Without a forecast peak it stays out."""
    return ~x["local_day"].dt.month.isin(SUMMER) & x["iso_day_max"].lt(HIGH)


def forecast(x: pd.DataFrame, q: np.ndarray) -> np.ndarray:
    """``q`` holds the frozen forecast (rows: the hours of ``x``, columns: seven rising levels, in MW)."""
    q = np.asarray(q, dtype=float)
    quarter = (q[:, -1] - q[:, 0]) / 4
    size = np.clip(terms(x)[list(WEIGHTS)].to_numpy() @ np.array(list(WEIGHTS.values())), -1, 1)
    return q + np.where(applies(x), size * quarter, 0.0)[:, None]


def fit(x: pd.DataFrame, q: np.ndarray, load: pd.Series) -> dict[str, float]:
    """The weights from past days: the frozen forecast's misses in quarters of its range, capped at 3, on the terms."""
    q = np.asarray(q, dtype=float)
    miss = np.clip((load.to_numpy() - q[:, q.shape[1] // 2]) / ((q[:, -1] - q[:, 0]) / 4), -3, 3)
    a = terms(x)[list(WEIGHTS)].to_numpy()
    return dict(zip(WEIGHTS, np.linalg.solve(a.T @ a + PENALTY * np.eye(a.shape[1]), a.T @ miss)))
