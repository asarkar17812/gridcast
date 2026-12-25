"""The operator's load forecast corrected by data assimilation.

Notation and equation numbers follow Bach, Baptista, Sanz-Alonso and Stuart,
"Machine Learning for Inverse Problems and Data Assimilation" (arXiv:2410.10523v4).

Day j has data y_j, the 24 hourly misses (load minus ISO forecast), and state v_j:

    v_{j+1} = A v_j + xi_j,      xi_j  ~ N(0, Sigma)      (6.1), linear
    y_j     = H_j v_j + eta_j,   eta_j ~ N(0, Gamma_j)    (6.2), linear

The state holds the operator's bias in two parts, a drift in level and daytime
shape that lasts weeks and a profile over the day that lasts a day or two, and
regression coefficients on weather and calendar. The coefficients do not move,
which is the augmented state of (6.80); Section 6.7 covers their missing noise.

The noise eta_j is not independent from hour to hour. Part of it fades within the
day, and part shifts the whole day together, as a wrong temperature forecast does.
Both grow with heat.

The remaining unknowns theta (how fast the bias drifts, how large and how
correlated the noise is) enter nonlinearly. Their posterior is a Bayesian inverse
problem whose likelihood the Kalman filter gives exactly, and it is sampled by
random-walk Metropolis-Hastings. Theorem 8.13 states that likelihood for a fixed H
and Gamma; its proof holds unchanged for the H_j and Gamma_j(theta) used here (see
(6.14)), because both are known once the data up to day j-1 are.

A forecast for day D is made at 10:00 on D-1: the filter has seen every hour up to
D-2 and the first nine hours of D-1. That partial day is one more analysis step
with the rows of H_j that have been observed.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

from gridcast.load_score import LEVELS, usable

UNIT = 100.0  # MW: misses are handled in units of 100 MW
SEEN = 9  # hours 0 to 8 of the day before are published by the decision
NUGGET = 0.03  # share of the noise variance that is independent from hour to hour
POSTERIOR = Path(__file__).with_name("assimilation_posterior.json")

DRIFT, SHORT = 2, 5
DAILY = ["heat", "cold", "warming", "weather_gap", "hot_gap", "holiday", "bridge", "saturday", "sunday"]
STATIC = 2 * len(DAILY) + 1
D = DRIFT + SHORT + STATIC

THETA = ["log days of drift", "log size of drift", "log days of short memory", "log size of short memory", "logit hour correlation",
         "log noise", "noise by day", "noise in heat",
         "log whole-day error", "whole-day error in heat", "whole-day error in change", "whole-day error after misses"]
PRIOR_MEAN = np.array([np.log(20), np.log(0.4), np.log(1.5), np.log(0.5), 2.2, np.log(0.5), 0.2, 0.3, np.log(0.3), 0.5, 0.0, 0.5])
PRIOR_SD = np.array([0.7, 0.7, 0.4, 0.7, 0.8, 0.5, 0.4, 0.6, 1.0, 1.0, 0.5, 1.0])
WHOLE_DAY = np.array([1.0, 0.7, 0.4, 0.4])  # relative size of the day-wide error's shapes: level, daytime, half-day waves


# --- data ---------------------------------------------------------------------


def daytime(hour: np.ndarray) -> np.ndarray:
    return -np.cos(2 * np.pi * (hour - 3) / 24)


def problem(x: pd.DataFrame) -> dict:
    """Arrays by day: H (J, 25, D), y (J, 25), noise covariates. Uses only inputs known at each day's decision."""
    first = x.groupby("local_day").first()
    warm = first["nyiso_wbmax"].fillna(first["blend_wbmax"]).fillna(10)
    mean = first["blend_tmean"].fillna((first["nyiso_tmax"] + first["nyiso_tmin"]) / 2).fillna(12)
    heat = (warm - 18).clip(lower=0) / 5
    warming = ((first["blend_tmean"] - first["blend_tmean_1"]) / 5).clip(-3, 3).fillna(0)
    gap = ((first["gap_tmax"] - first["gap_tmax_bias"]) / 2).clip(-3, 3).fillna(0)
    daily = pd.DataFrame(
        {
            "heat": heat, "cold": (5 - mean).clip(lower=0) / 10, "warming": warming, "weather_gap": gap, "hot_gap": gap * (heat > 0),
            "holiday": first["holiday"], "bridge": first[["bridge", "after_holiday"]].max(axis=1),
            "saturday": (first["weekday"] == 5).astype(float), "sunday": (first["weekday"] == 6).astype(float),
        }
    )[DAILY].to_numpy()
    days = first.index
    day = np.searchsorted(days, x["local_day"])
    slot = x.groupby("local_day").cumcount().to_numpy()
    J, hour = len(days), x["local_hour"].to_numpy(float)
    light, w = daytime(hour), 2 * np.pi * hour / 24
    rows = np.column_stack([
        np.ones(len(x)), light,  # drift
        np.ones(len(x)), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w),  # short memory
        daily[day], daily[day] * light[:, None],
        ((x["iso"] - x["iso_older"]) / UNIT).clip(-5, 5).fillna(0),  # the operator changed its mind
    ])
    H, y = np.zeros((J, 25, D)), np.full((J, 25), np.nan)
    H[day, slot] = rows
    y[day, slot] = np.where(usable(x), (x["load"] - x["iso"]) / UNIT, np.nan)
    covariate = np.zeros((J, 25, 2))  # for the noise within the day
    covariate[day, slot] = np.column_stack([light, heat.to_numpy()[day]])
    recent = np.log(first["miss_abs_28d"].fillna(100).clip(20, 500) / 100)
    whole = np.column_stack([heat, np.abs(warming), recent])  # for the error of the whole day
    U = np.zeros((J, 25, len(WHOLE_DAY)))
    U[day, slot] = np.column_stack([np.ones(len(x)), light, np.cos(2 * w), np.sin(2 * w)]) * WHOLE_DAY
    size = np.bincount(day, minlength=J)
    hours = np.zeros((J, 25), int)
    hours[day, slot] = x["local_hour"]
    return {"days": days, "H": H, "y": y, "z": covariate, "Z": whole, "U": U, "size": size, "hours": hours}


# --- prediction and analysis (6.4), for a batch of theta ------------------------


def _pieces(theta: np.ndarray) -> dict:
    t = np.atleast_2d(theta)
    drift, short = np.exp(-np.exp(-t[:, 0])), np.exp(-np.exp(-t[:, 2]))  # share kept from one day to the next
    shape = np.array([1.0, 0.5, 0.5, 0.35, 0.35])
    B = len(t)
    a, sd = np.ones((B, D)), np.ones((B, D))  # static coefficients: a = 1, prior sd 1 (100 MW)
    a[:, :DRIFT], sd[:, :DRIFT] = drift[:, None], np.exp(t[:, 1])[:, None] * np.array([1.0, 0.6])
    a[:, DRIFT : DRIFT + SHORT], sd[:, DRIFT : DRIFT + SHORT] = short[:, None], np.exp(t[:, 3])[:, None] * shape
    lag = np.abs(np.arange(25)[:, None] - np.arange(25))
    rho = 1 / (1 + np.exp(-t[:, 4]))
    corr = (1 - NUGGET) * rho[:, None, None] ** lag + NUGGET * np.eye(25)
    return {"a": a, "q": sd**2 * (1 - a**2), "sd0": sd, "corr": corr, "noise": t[:, 5:8], "whole": t[:, 8:12]}


def _predict(m, C, s):
    a = s["a"]
    m, C = a * m, a[:, :, None] * C * a[:, None, :]
    C[:, np.arange(D), np.arange(D)] += s["q"]
    return m, C


def _noise(p: dict, j: int, rows: np.ndarray, s: dict) -> np.ndarray:
    """Gamma_j for the given hours, one matrix per theta."""
    sd = np.exp(s["noise"][:, :1] + np.clip(s["noise"][:, 1:] @ p["z"][j, rows].T, -2, 2.5))
    whole = np.exp(s["whole"][:, 0] + np.clip(s["whole"][:, 1:] @ p["Z"][j], -2, 2.5))
    U = p["U"][j, rows]
    return sd[:, :, None] * s["corr"][:, rows][:, :, rows] * sd[:, None, :] + (whole**2)[:, None, None] * (U @ U.T)


def _analyse(m, C, p, j, rows, s):
    """One Bayesian update (6.15b), (6.16b-d) with the observed rows of day j. Also returns log P(y | past)."""
    H, y = p["H"][j, rows], p["y"][j, rows]
    HC = H @ C
    L = np.linalg.cholesky(HC @ H.T + _noise(p, j, rows, s))
    miss = y - m @ H.T
    whole = np.linalg.solve(L, np.concatenate([miss[:, :, None], HC], axis=2))
    e, W = whole[:, :, 0], whole[:, :, 1:]
    log_p = -0.5 * (e**2).sum(1) - np.log(np.diagonal(L, axis1=1, axis2=2)).sum(1) - 0.5 * len(y) * np.log(2 * np.pi)
    C = C - W.transpose(0, 2, 1) @ W
    return m + np.einsum("bnd,bn->bd", W, e), (C + C.transpose(0, 2, 1)) / 2, log_p


def run_filter(theta: np.ndarray, p: dict, forecast_from: int | None = None, stop: int | None = None) -> tuple[np.ndarray, dict[int, tuple]]:
    """Filter days 0..stop-1. Returns log P(Y | theta) and, from ``forecast_from`` on, each day's predictive mean and sd.

    The forecast for day j+1 is taken after analysing day j-1 fully and day j up to 08:00.
    """
    s = _pieces(theta)
    B, stop = len(s["noise"]), stop or len(p["days"])
    m, C = np.zeros((B, D)), np.zeros((B, D, D))
    C[:, np.arange(D), np.arange(D)] = s["sd0"] ** 2
    total, out = np.zeros(B), {}
    for j in range(stop):
        m, C = _predict(m, C, s)
        n = p["size"][j]
        known = np.flatnonzero(np.isfinite(p["y"][j, :n]))
        if forecast_from is not None and j + 1 >= forecast_from and j + 1 < len(p["days"]):
            early = known[p["hours"][j, known] < SEEN]
            mm, CC = _analyse(m, C, p, j, early, s)[:2] if len(early) else (m, C)
            mm, CC = _predict(mm, CC.copy(), s)
            k = p["size"][j + 1]
            G = p["H"][j + 1, :k]
            noise = np.diagonal(_noise(p, j + 1, np.arange(k), s), axis1=1, axis2=2)
            var = np.einsum("nd,bde,ne->bn", G, CC, G) + noise
            out[j + 1] = (mm @ G.T, np.sqrt(var))
        if len(known):
            m, C, log_p = _analyse(m, C, p, j, known, s)
            total += log_p
    return total, out


# --- the inverse problem for theta ----------------------------------------------


def log_prior(theta: np.ndarray) -> np.ndarray:
    return -0.5 * (((np.atleast_2d(theta) - PRIOR_MEAN) / PRIOR_SD) ** 2).sum(1)


def log_posterior(theta: np.ndarray, p: dict) -> np.ndarray:
    """Values that break the filter numerically get probability zero."""
    theta = np.atleast_2d(theta)
    try:
        return np.nan_to_num(run_filter(theta, p)[0] + log_prior(theta), nan=-np.inf)
    except np.linalg.LinAlgError:
        return np.array([-np.inf]) if len(theta) == 1 else np.concatenate([log_posterior(t, p) for t in theta])


def map_and_laplace(p: dict, starts: int = 3) -> tuple[np.ndarray, np.ndarray, float]:
    """MAP estimate (Definition 1.10), the Gaussian approximation's covariance, and how far apart several searches ended.

    The distance is in posterior standard deviations; a large one means more than one mode.
    """
    n = len(PRIOR_MEAN)

    def value_and_slope(u, h=1e-3):
        f = -log_posterior(u + np.vstack([np.zeros(n), h * np.eye(n), -h * np.eye(n)]), p)
        return f[0], (f[1 : n + 1] - f[n + 1 :]) / (2 * h)

    box = list(zip(PRIOR_MEAN - 6 * PRIOR_SD, PRIOR_MEAN + 6 * PRIOR_SD))
    rng, found = np.random.default_rng(0), []
    for k in range(starts):
        start = PRIOR_MEAN + (k > 0) * rng.standard_normal(n) * PRIOR_SD
        found.append(minimize(value_and_slope, start, jac=True, method="L-BFGS-B", bounds=box, options={"maxiter": 150}))
    best, h = min(found, key=lambda r: r.fun), 0.02
    hessian = np.array([(value_and_slope(best.x + h * e)[1] - value_and_slope(best.x - h * e)[1]) / (2 * h) for e in np.eye(n)])
    values, vectors = np.linalg.eigh((hessian + hessian.T) / 2)
    C = vectors @ np.diag(1 / np.maximum(values, 1e-2)) @ vectors.T
    apart = max(np.abs((r.x - best.x) / np.sqrt(np.diag(C))).max() for r in found)
    return best.x, C, float(apart)


def rwmh(p: dict, centre: np.ndarray, C: np.ndarray, seed: int, tune: int, steps: int, chains: int = 4) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Random-walk Metropolis-Hastings (Algorithm 15.2) with proposal N(u, beta C), several chains at once.

    beta is tuned first and then fixed, as in the author's killed Ornstein-Uhlenbeck
    project, so the sampling run is a standard chain that leaves the posterior
    invariant. Returns draws (steps, chains, parameters), acceptance rates and steps.
    """
    rng, L, n = np.random.default_rng(seed), np.linalg.cholesky(C), len(centre)
    u = centre + 2 * rng.standard_normal((chains, n)) @ L.T  # start wider than the posterior
    J = -log_posterior(u, p)
    while not np.isfinite(J).all():
        bad = ~np.isfinite(J)
        u[bad] = centre + rng.standard_normal((bad.sum(), n)) @ L.T
        J = -log_posterior(u, p)
    log_step, kept, accepted = np.full(chains, np.log(2.38 / np.sqrt(n))), np.empty((steps, chains, n)), np.zeros(chains)
    for t in range(tune + steps):
        v = u + np.exp(log_step)[:, None] * (rng.standard_normal((chains, n)) @ L.T)
        Jv = -log_posterior(v, p)
        a = np.exp(np.minimum(0.0, J - Jv))
        take = rng.uniform(size=chains) < a
        u, J = np.where(take[:, None], v, u), np.where(take, Jv, J)
        if t < tune:
            log_step += (a - 0.27) / np.sqrt(t + 1)
        else:
            accepted += take
            kept[t - tune] = u
    return kept, accepted / steps, np.exp(log_step)


# --- forecast -------------------------------------------------------------------


def mixture_quantiles(mean: np.ndarray, sd: np.ndarray, levels=LEVELS) -> np.ndarray:
    """Quantiles (hours, levels) of the average of normals over posterior draws (draws, hours)."""
    low = (mean - 8 * sd).min(0)[:, None] * np.ones(len(levels))
    high = (mean + 8 * sd).max(0)[:, None] * np.ones(len(levels))
    for _ in range(50):
        middle = (low + high) / 2
        below = norm.cdf((middle[None] - mean[:, :, None]) / sd[:, :, None]).mean(0) < levels
        low, high = np.where(below, middle, low), np.where(below, high, middle)
    return (low + high) / 2


WARM_UP = 90  # days before past misses count towards the inflation


def forecast_days(x: pd.DataFrame, draws: np.ndarray, first_day: pd.Timestamp, inflate: bool = True) -> pd.DataFrame:
    """Quantiles in MW for every hour from ``first_day`` on, each day made at its own decision time.

    A filter whose model is imperfect is overconfident, on hot days above all. Its
    spread is therefore rescaled by how far the load fell from past forecasts in
    units of their spread, separately for hot and other days. The idea is that of
    the spread-error ratio (Theorem 6.24), but it is applied to the forecast only
    and never fed back into the filter. Using the quantiles of those standardised
    misses, not only their size, also allows for heavy tails.
    """
    p = problem(x)
    start = int(np.searchsorted(p["days"], first_day))
    _, out = run_filter(draws, p, forecast_from=min(WARM_UP, start) if inflate else start)
    centre = {j: m.mean(0) for j, (m, _) in out.items()}
    spread = {j: np.sqrt((sd**2).mean(0) + m.var(0)) for j, (m, sd) in out.items()}
    hot = p["Z"][:, 0] > 0
    parts, past = [], {True: [], False: []}
    for j in range(min(out), len(p["days"])):
        if j - 2 in out:  # the day before yesterday is the newest one known in full
            z = (p["y"][j - 2, : p["size"][j - 2]] - centre[j - 2]) / spread[j - 2]
            past[bool(hot[j - 2])].append(z[np.isfinite(z)])
        if j < start:
            continue
        group = past[bool(hot[j])] if len(past[bool(hot[j])]) >= 30 else past[True] + past[False]
        if inflate and len(group) >= 30:
            q = np.quantile(np.concatenate(group), LEVELS)
            parts.append(centre[j][:, None] + spread[j][:, None] * (q - q[3]))
        else:
            parts.append(mixture_quantiles(*out[j]))
    rows = x["local_day"] >= first_day
    return pd.DataFrame(x.loc[rows, "iso"].to_numpy()[:, None] + UNIT * np.vstack(parts), index=x.index[rows], columns=LEVELS)


def stored_draws() -> np.ndarray:
    stored = json.loads(POSTERIOR.read_text())
    if not stored["converged"]:
        raise ValueError("the stored posterior did not converge: run scripts/fit_assimilation.py again")
    return np.array(stored["draws"])


def daily(x: pd.DataFrame, day: pd.Timestamp) -> np.ndarray:
    """The live forecast for one day, from all inputs up to its decision time."""
    return forecast_days(x, stored_draws(), day).to_numpy()
