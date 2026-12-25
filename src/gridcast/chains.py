"""Convergence checks for Markov chains: rank-normalised split R-hat and effective sample size.

Adapted from the project author's own repository, BI_for_KOU_with_snapshots_and_lifetimes_public
(scripts/ou_inverse.py), which follows Vehtari, Gelman, Simpson, Carpenter and Buerkner (2021).
One difference: tied draws (rejected proposals) get their average rank here, as in that paper.
A quantity passes if R-hat < 1.01 and both effective sample sizes exceed 400.
Every function takes draws of one quantity as an array (steps, chains).
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm, rankdata


def _split(x):
    half = x.shape[0] // 2
    return np.concatenate([x[:half], x[-half:]], axis=1)


def _rank_normalize(x):
    r = rankdata(x, method="average").reshape(x.shape)
    return norm.ppf((r - 0.375) / (x.size + 0.25))


def _rhat(x):
    N = x.shape[0]
    B = N * np.var(x.mean(axis=0), ddof=1)
    W = np.mean(np.var(x, axis=0, ddof=1))
    return float(np.sqrt(((N - 1) / N * W + B / N) / W))


def rhat(x):
    """The larger of the bulk and folded values."""
    xs = _split(x)
    folded = np.abs(xs - np.median(xs))
    return max(_rhat(_rank_normalize(xs)), _rhat(_rank_normalize(folded)))


def _ess(x):
    N, M = x.shape
    xc = x - x.mean(axis=0)
    f = np.fft.rfft(xc, n=2 * N, axis=0)
    acov = np.fft.irfft(f * np.conj(f), axis=0)[:N] / N
    W = (acov[0] * N / (N - 1)).mean()
    var_plus = (N - 1) / N * W + np.var(x.mean(axis=0), ddof=1)
    rho = 1.0 - (W - acov.mean(axis=1)) / var_plus
    rho[0] = 1.0
    P = rho[:-1:2] + rho[1::2]  # Geyer's initial positive and monotone sequence
    k = np.argmax(P < 0) if np.any(P < 0) else len(P)
    P = np.minimum.accumulate(P[:k])
    tau = -1.0 + 2.0 * P.sum()
    return float(N * M / max(tau, 1.0 / np.log10(N * M)))


def ess_bulk(x):
    return _ess(_rank_normalize(_split(x)))


def ess_tail(x):
    xs = _split(x)
    low, high = np.quantile(xs, [0.05, 0.95])
    return min(_ess((xs <= low).astype(float)), _ess((xs <= high).astype(float)))
