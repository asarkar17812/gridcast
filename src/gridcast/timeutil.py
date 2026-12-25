"""NYISO timestamps are naive US/Eastern wall-clock. Everything downstream is UTC."""
from __future__ import annotations

import pandas as pd

EASTERN = "America/New_York"


def eastern_to_utc(stamp: pd.Series, occurrence: pd.Series) -> pd.Series:
    """Convert naive Eastern stamps to UTC.

    ``occurrence`` is 0 for the first row carrying a given stamp and 1 for the
    second. In the repeated autumn hour the first is EDT and the second EST;
    for every other hour it is ignored. Non-existent spring stamps become NaT
    so that callers can count them instead of silently shifting them.
    """
    local = pd.DatetimeIndex(stamp)
    is_dst = (occurrence == 0).to_numpy()
    aware = local.tz_localize(EASTERN, ambiguous=is_dst, nonexistent="NaT")
    return pd.Series(aware.tz_convert("UTC"), index=stamp.index)
