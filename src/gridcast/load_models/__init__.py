"""Day-ahead load forecasts with ranges for New York City, made at 10:00 on D-1.

Three separate models correct the ISO load forecast and size their own ranges:
a regularised linear one, small boosted trees, and one built around weather.
``final`` is their plain average, level by level. It was chosen on 2024-25 as the
best of the four, narrowly ahead of the weather model alone, and fixed before
anything was scored on 2026.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from gridcast.load_models import linear, trees, weather

PARTS = {"linear": linear.fit_predict, "boosted trees": trees.fit_predict, "weather-driven": weather.fit_predict}


def final(xt: pd.DataFrame, yt: pd.Series, x: pd.DataFrame) -> np.ndarray:
    """Quantiles of load in MW (rows: hours, columns: ``load_score.LEVELS``)."""
    return np.mean([fit_predict(xt, yt, x) for fit_predict in PARTS.values()], axis=0)
