"""Gridcast's noon forecast: this morning's forecast for today, brought up to date at 12:00 for the hours from 13:00 on.

    q_noon = m + c (q - m) + u * w / 4      for all seven levels q of an hour, with m the middle one and w the width of its 90% range
    u = a0 + a1 z1 + a2 z2 + a3 z3 + a4 z4  held between -3 and 3

``q`` is the saved forecast of 06:00. The four numbers z are its own misses of this morning, in quarters of its 90% range and each
hour held within 3: the mean of the hours from 00:00 to 05:00, where it is still last evening's forecast, the mean of 06:00 to
08:00, the miss of 09:00 and that of 10:00. ``c`` narrows the range. ``a`` and ``c`` have values of their own for each hour.

The last two readings weigh most, so they are looked at first. A reading that repeats the one before it, or that is less than half
or more than one and a half times the forecast, is no reading. If the miss jumps between 09:00 and 10:00 by more than it did on 999 days
in 1,000, the one of the two that is further from the median of 06:00 to 08:00 is not believed. An hour without a reading that counts
takes the miss of the hour before.

Every number is fixed in noon.json, and nothing is fitted when a forecast is made. Where the numbers come from is in
docs/noon_2027.md, with what the forecast is tested by. None of the other forecasts uses this file.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

MADE_AT, FIRST_HOUR, LAST_KNOWN = 12, 13, 10  # New York time today; load for an hour counts as known two hours after it starts
CAP = 3.0  # the largest move, in quarters of the 90% range
LEAST, MOST = 0.5, 1.5  # a reading outside these multiples of the forecast is none
# Fitted once on 2012 to 2019 and on January 2024 to November 2026 (scripts/noon_numbers.py fit). Not refitted. "forecast" holds the
# numbers for Gridcast's forecast of 06:00, "rule" those for the simple rule it is compared with (scripts/compare_noon.py).
NUMBERS = json.loads(Path(__file__).with_name("noon.json").read_text(encoding="utf-8"))


def misses(load: np.ndarray, q: np.ndarray, local_hour: np.ndarray) -> np.ndarray:
    """The misses of the hours from 00:00 to 10:00, in quarters of the 90% range and held within 3, and missing where no reading
    counts. The arguments are the hours of today in order of time. The hour that comes twice in autumn is averaged."""
    q, load, hour = np.asarray(q, dtype=float), np.array(load, dtype=float), np.asarray(local_hour)
    middle = q[:, q.shape[1] // 2]
    repeats = np.r_[False, load[1:] == load[:-1]]
    counts = np.isfinite(load) & ~repeats & (load >= LEAST * middle) & (load <= MOST * middle)
    miss = np.where(counts, np.clip((load - middle) / ((q[:, -1] - q[:, 0]) / 4), -3, 3), np.nan)
    return np.array([miss[(hour == h) & counts].mean() if ((hour == h) & counts).any() else np.nan for h in range(LAST_KNOWN + 1)])


def believed(miss: np.ndarray, largest: tuple[float, float] | None = None) -> tuple[np.ndarray, int | None]:
    """The eleven misses without gaps, and the hour whose reading was not believed, if any. ``largest``: the largest jumps
    believed from 09:00 to 10:00, and from 08:00 to 10:00 if 09:00 is missing."""
    one, two = largest or NUMBERS["forecast"]["largest jumps"]
    out, last = np.zeros(len(miss)), 0.0
    for h, value in enumerate(miss):
        out[h] = last = value if np.isfinite(value) else last
    usual, there = np.median(out[6:9]), np.isfinite(miss[9])
    if abs(out[10] - out[9]) <= (one if there else two):
        return out, None
    if there and abs(out[9] - usual) > abs(out[10] - usual):
        out[9] = out[8]
        return out, 9
    out[10] = out[9]
    return out, 10


def known(miss: np.ndarray) -> np.ndarray:
    """The four numbers z from the eleven misses without gaps."""
    return np.array([miss[:6].mean(), miss[6:9].mean(), miss[9], miss[10]])


def forecast(q: np.ndarray, local_hour: np.ndarray, z: np.ndarray, numbers: dict | None = None) -> np.ndarray:
    """``q`` holds the forecast of 06:00 for hours of today from 13:00 on (seven rising levels, in MW)."""
    q, hours, numbers = np.asarray(q, dtype=float), np.asarray(local_hour), numbers or NUMBERS["forecast"]
    if (hours < FIRST_HOUR).any():
        raise ValueError("the noon forecast covers the hours from 13:00 on")
    shares = np.array([numbers["shares"][str(h)] for h in hours])
    width = np.array([numbers["widths"][str(h)] for h in hours])[:, None]
    middle = q[:, [q.shape[1] // 2]]
    u = np.clip(shares[:, 0] + shares[:, 1:] @ np.asarray(z, dtype=float), -CAP, CAP)
    return middle + width * (q - middle) + (u * (q[:, -1] - q[:, 0]) / 4)[:, None]
