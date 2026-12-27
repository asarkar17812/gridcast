"""Mix the parts of a forecast by probability, so that the range widens where they disagree: docs/disagreement.md

    level by level     each level of the mix is the mean of that level in the parts. The width is the mean of their widths,
                       however far they lie apart
    by probability     for any load, the chance of staying below it is the mean of the parts' chances. The levels are read off
                       that. Where the parts lie apart the range covers them all, and it reaches further towards the one that differs

``mixed`` narrows every part around its middle by a factor and then goes a share of the way from the first to the second.
Both keep the mean of the parts. Between its seven levels a part is taken as a straight line in normal scores, and its outer
pieces go on beyond the 5% and 95% levels.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src")]
from gridcast import load_score as ls  # noqa: E402

SCORES = ndtri(ls.LEVELS)
STEPS = 45  # halvings: a gap of 10,000 MW shrinks to less than a millionth


def narrowed(q: np.ndarray, factor: float) -> np.ndarray:
    middle = q[:, [ls.MIDDLE]]
    return middle + factor * (q - middle)


def chance_below(q: np.ndarray, load: np.ndarray, tail: float = 1.0) -> np.ndarray:
    """For each hour and each load in its row, the chance of staying below it under the seven levels ``q`` of that hour.
    ``tail`` stretches what lies beyond the outer levels."""
    q = q + 1e-6 * (np.arange(q.shape[1]) - ls.MIDDLE)  # two equal levels would leave a piece without a slope
    piece = np.clip((load[:, :, None] >= q[:, None, :]).sum(axis=2) - 1, 0, q.shape[1] - 2)
    low, high = np.take_along_axis(q, piece, 1), np.take_along_axis(q, piece + 1, 1)
    score = SCORES[piece] + (load - low) / (high - low) * (SCORES[piece + 1] - SCORES[piece])
    inside = np.clip(score, SCORES[0], SCORES[-1])
    return ndtr(inside + (score - inside) / tail)


def by_probability(parts: list[np.ndarray], tail: float = 1.0) -> np.ndarray:
    """The seven levels of the mean of the parts' distributions, by halving. A level lies between the parts' own values for it."""
    low, high = np.min(parts, axis=0), np.max(parts, axis=0)
    for _ in range(STEPS):
        half = (low + high) / 2
        below = np.mean([chance_below(q, half, tail) for q in parts], axis=0) < ls.LEVELS
        low, high = np.where(below, half, low), np.where(below, high, half)
    return (low + high) / 2


def mixed(parts: list[np.ndarray], factor: float, share: float, tail: float = 1.0) -> np.ndarray:
    """Level by level at a ``share`` of 0, by probability at 1. ``factor`` narrows each part first."""
    parts = [narrowed(np.asarray(q, dtype=float), factor) for q in parts]
    level_by_level = np.mean(parts, axis=0)
    return level_by_level if share == 0 else (1 - share) * level_by_level + share * by_probability(parts, tail)
