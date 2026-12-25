"""Other ways to do what ``assimilation.py`` does, to see whether they do it better.

Nothing here runs in the daily forecast. Section, equation and page numbers are those
of Bach, Baptista, Sanz-Alonso and Stuart (arXiv:2410.10523v4), as in assimilation.py.

- ``fit_gaussian`` and ``independence_sampler``: a Gaussian q(theta) that maximises the
  evidence lower bound (Section 2.3.2, p. 49), then exact sampling with q as proposal.
  The bound needs only the joint density P(Y, theta), which the Kalman filter gives.
- ``ensemble_filter``: ensemble Kalman filter (Section 6.3.6, p. 113), in the
  deterministic form that moves the members instead of perturbing the data.
- ``particle_filter``: optimal particle filter (Section 6.3.8, p. 119) for the same model.
- ``scale_filter``: particles for a model that is not Gaussian, in which the size of the
  noise wanders from day to day and has heavy tails. Given the path of that size the model
  is linear and Gaussian again, so each particle carries one size and one Kalman filter.

The three filters return what ``assimilation.run_filter`` returns: log P(Y | theta), and
the mean and spread of each day's forecast as made at 10:00 the day before.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln, logsumexp
from scipy.stats import norm, qmc

from gridcast import assimilation as A

LOG_2PI = np.log(2 * np.pi)
MOVING = A.DRIFT + A.SHORT  # the other 19 parts of the state are coefficients that never move


def _t(M: np.ndarray) -> np.ndarray:
    return M.swapaxes(-1, -2)


def _observed(p: dict, j: int) -> tuple[np.ndarray, np.ndarray]:
    """Rows of day j with data, and those among them published by the decision time."""
    known = np.flatnonzero(np.isfinite(p["y"][j, : p["size"][j]]))
    return known, known[p["hours"][j, known] < A.SEEN]


# --- the parameters theta: exact slope, ELBO, exact sampling ----------------------


def value_and_slope(theta: np.ndarray, p: dict) -> tuple[np.ndarray, np.ndarray]:
    """log P(Y, theta) with the prior's constant, and its exact gradient, for a batch of theta.

    One Kalman filter forward, then the chain rule backwards through the same steps.
    """
    t = np.atleast_2d(theta)
    s, ix = A._pieces(t), np.arange(A.D)
    a, q, first = s["a"], s["q"], s["sd0"] ** 2
    aa = a[:, :, None] * a[:, None, :]
    m, C, total, tape = np.zeros((len(t), A.D)), np.zeros((len(t), A.D, A.D)), np.zeros(len(t)), []
    C[:, ix, ix] = first
    for j in range(len(p["days"])):
        rows, before = _observed(p, j)[0], (m, C)
        m, C = A._predict(m, C, s)
        if not len(rows):
            tape.append((j, rows, before, None))
            continue
        H = p["H"][j, rows]
        HC = H @ C
        inverse = np.linalg.inv(np.linalg.cholesky(HC @ H.T + A._noise(p, j, rows, s)))
        Si, miss = _t(inverse) @ inverse, p["y"][j, rows] - m @ H.T
        pull = np.einsum("bij,bj->bi", Si, miss)
        total += -0.5 * (miss * pull).sum(1) + np.log(np.diagonal(inverse, axis1=1, axis2=2)).sum(1) - 0.5 * len(rows) * LOG_2PI
        K = _t(HC) @ Si
        m, C = m + np.einsum("bdi,bi->bd", K, miss), C - K @ HC
        C = (C + _t(C)) / 2
        tape.append((j, rows, before, (K, Si, pull)))

    # dm, dC: slope of everything after the current step with respect to the mean and covariance here
    dm, dC, da, dq, g = np.zeros_like(m), np.zeros_like(C), np.zeros_like(a), np.zeros_like(a), np.zeros_like(t)
    rho, lag = 1 / (1 + np.exp(-t[:, 4])), np.abs(np.arange(25)[:, None] - np.arange(25))
    slope_corr = (1 - A.NUGGET) * lag * rho[:, None, None] ** lag * (1 - rho)[:, None, None]
    for j, rows, (m0, C0), step in reversed(tape):
        if step:
            K, Si, pull = step
            H, both = p["H"][j, rows], lambda M: 0.5 * (M + _t(M))
            keep, through = np.eye(A.D) - K @ H, np.einsum("bdi,bd->bi", K, dm)
            own = 0.5 * (pull[:, :, None] * pull[:, None, :] - Si)  # slope of this day's log density in S
            dG = own - both(through[:, :, None] * pull[:, None, :]) + _t(K) @ dC @ K
            back, onto = np.einsum("bde,bd->be", keep, dm), pull @ H
            dC = _t(keep) @ dC @ keep + both(back[:, :, None] * onto[:, None, :]) + H.T @ own @ H
            dm = back + onto
            z, Z, U = p["z"][j, rows], p["Z"][j], p["U"][j, rows]
            size = s["noise"][:, 1:] @ z.T
            sd = np.exp(s["noise"][:, :1] + np.clip(size, -2, 2.5))
            weight = dG * sd[:, :, None] * sd[:, None, :]
            by_row = 2 * (weight * s["corr"][:, rows][:, :, rows]).sum(2)
            g[:, 4] += (weight * slope_corr[:, rows][:, :, rows]).sum((1, 2))
            g[:, 5] += by_row.sum(1)
            g[:, 6:8] += (by_row * ((size > -2) & (size < 2.5))) @ z
            size = s["whole"][:, 1:] @ Z
            k = 2 * np.exp(2 * (s["whole"][:, 0] + np.clip(size, -2, 2.5))) * (dG * (U @ U.T)).sum((1, 2))
            g[:, 8] += k
            g[:, 9:12] += (k * ((size > -2) & (size < 2.5)))[:, None] * Z
        da += dm * m0 + 2 * np.einsum("bde,be->bd", dC * C0, a)
        dq += dC[:, ix, ix]
        dm, dC = a * dm, aa * dC
    for i, part in ((0, slice(0, A.DRIFT)), (2, slice(A.DRIFT, MOVING))):  # q = first (1 - a^2), a = exp(-exp(-theta_i))
        g[:, i] = ((da - 2 * dq * first * a) * a)[:, part].sum(1) * np.exp(-t[:, i])
        g[:, i + 1] = 2 * (dq * q + dC[:, ix, ix] * first)[:, part].sum(1)
    constant = -np.log(A.PRIOR_SD).sum() - 0.5 * t.shape[1] * LOG_2PI
    return total + A.log_prior(t) + constant, g - (t - A.PRIOR_MEAN) / A.PRIOR_SD**2


def peak(value_and_slope, start: np.ndarray, sd: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Highest point reached from ``start`` and a covariance from the curvature there.

    ``sd`` sets the scale of the search. The stopping rule is strict because the density
    can have a long, nearly flat shoulder on which a looser one would stop.
    """
    def f(u):
        v, g = value_and_slope(start + sd * u)
        return -v[0], -g[0] * sd

    x = start + sd * minimize(f, np.zeros(len(sd)), jac=True, method="L-BFGS-B", bounds=[(-6, 6)] * len(sd), options={"maxiter": 400, "ftol": 1e-13, "gtol": 1e-6}).x
    h = 0.1 * np.diag(sd)  # wide steps: the noise model has caps, so the density has kinks
    g = value_and_slope(np.vstack([x + h, x - h]))[1] * sd
    curvature = (g[len(sd) :] - g[: len(sd)]) / 0.2
    w, V = np.linalg.eigh((curvature + curvature.T) / 2)
    return x, (V / np.maximum(w, 0.5)) @ V.T * np.outer(sd, sd)


def fit_gaussian(value_and_slope, centre: np.ndarray, C: np.ndarray, start: np.ndarray | None = None, points: int = 64, seed: int = 0) -> tuple[np.ndarray, np.ndarray, float]:
    """Mean and Cholesky factor of the Gaussian that maximises the ELBO, and the bound it reaches.

    ELBO = E_q[log P(Y, theta)] + entropy of q (Section 2.3.2). Draws of q are written as
    mean + L z with the z held fixed, so this is an ordinary smooth maximisation. ``centre``
    and ``C`` only set the scale of the search; ``start`` is where the mean begins.
    """
    n, S = len(centre), np.linalg.cholesky(C)
    z = norm.ppf(np.clip(qmc.Sobol(n, seed=seed).random(points // 2), 1e-9, 1 - 1e-9))
    z = np.vstack([z, -z])
    z = z @ np.linalg.inv(np.linalg.cholesky(z.T @ z / points)).T  # mean 0 and covariance I exactly
    low, diagonal = np.tril_indices(n), np.arange(n)
    on = low[0] == low[1]

    def unpack(u):
        R = np.zeros((n, n))
        R[low] = np.where(on, np.exp(np.where(on, u[n:], 0)), u[n:])
        return u[:n], R

    def f(u):
        m, R = unpack(u)
        with np.errstate(all="ignore"):
            try:
                v, g = value_and_slope(centre + (m + z @ R.T) @ S.T)
            except np.linalg.LinAlgError:
                return 1e10, np.zeros(len(u))
        if not (np.isfinite(v).all() and np.isfinite(g).all()):  # a first, too long step
            return 1e10, np.zeros(len(u))
        g = g @ S
        slope = g.T @ z / points + np.diag(1 / R[diagonal, diagonal])
        slope[diagonal, diagonal] *= R[diagonal, diagonal]
        bound = v.mean() + np.log(R[diagonal, diagonal]).sum() + np.log(np.diag(S)).sum() + 0.5 * n * (LOG_2PI + 1)
        return -bound, -np.concatenate([g.mean(0), slope[low]])

    u0 = np.zeros(n + len(low[0]))
    if start is not None:  # begin elsewhere, and narrow
        u0[:n], u0[n:][on] = np.linalg.solve(S, start - centre), np.log(0.3)
    r = minimize(f, u0, jac=True, method="L-BFGS-B", bounds=[(-60, 60)] * len(u0), options={"maxiter": 300, "ftol": 1e-9})
    m, R = unpack(r.x)
    return centre + S @ m, S @ R, -float(r.fun)


def _log_t(x, m, L, nu):
    e2, n = (np.linalg.solve(L, (x - m).T) ** 2).sum(0), len(m)
    return gammaln((nu + n) / 2) - gammaln(nu / 2) - 0.5 * n * np.log(nu * np.pi) - np.log(np.diag(L)).sum() - 0.5 * (nu + n) * np.log1p(e2 / nu)


def independence_sampler(log_density, m: np.ndarray, L: np.ndarray, seed: int = 0, chains: int = 4, steps: int = 12000, pilot: int = 14000, nu: float = 5) -> tuple[np.ndarray, float, float]:
    """Metropolis-Hastings whose proposals ignore the current point: Student-t draws around a Gaussian fit.

    The target stays exact however rough the fit is; a poor fit only means more rejections.
    First, ``pilot`` weighted draws re-estimate the fit's mean and covariance (0 keeps them).
    Returns draws (steps, chains, parameters), the acceptance rate, and log P(Y).
    """
    rng = np.random.default_rng(seed)

    def draw(n, m, L):
        x = m + 1.2 * rng.standard_normal((n, len(m))) @ L.T / np.sqrt(rng.chisquare(nu, n) / nu)[:, None]
        return x, log_density(x) - _log_t(x, m, 1.2 * L, nu)

    if pilot:
        x, w = draw(pilot, m, L)
        w = np.exp(w - logsumexp(w))
        m, L = w @ x, np.linalg.cholesky(np.cov(x.T, aweights=w))
    x, w = draw(chains * steps, m, L)
    order, u = np.arange(chains * steps).reshape(steps, chains), np.log(rng.uniform(size=(steps, chains)))
    now, kept, accepted = order[0].copy(), np.empty((steps, chains), int), 0
    for t in range(steps):
        take = u[t] < w[order[t]] - w[now]
        now = np.where(take, order[t], now)
        accepted += take.sum()
        kept[t] = now
    return x[kept], accepted / u.size, float(logsumexp(w) - np.log(len(w)))


# --- the state: ensembles and particles for the model as it is --------------------


def ensemble_filter(theta: np.ndarray, p: dict, members: int, seed: int = 0, exact_noise: bool = False, forecast_from: int | None = None) -> tuple[float, dict]:
    """The state's distribution is carried by an ensemble; the analysis uses its sample covariance.

    By default the model noise is drawn at random. With ``exact_noise`` its covariance is
    added exactly and the ensemble redrawn to match, which is the Kalman filter again as
    soon as the ensemble can hold a full covariance: 27 centred members for 26 dimensions.
    """
    rng, s = np.random.default_rng(seed), A._pieces(theta)
    a, q, first, N = s["a"][0], s["q"][0], s["sd0"][0], members
    rank = min(A.D, N - 1)

    def with_covariance(C):
        w, V = np.linalg.eigh(C)
        O = np.linalg.qr(np.column_stack([np.ones(N), rng.standard_normal((N, rank))]))[0][:, 1:]
        return np.sqrt(N) * O @ (V[:, -rank:] * np.sqrt(np.maximum(w[-rank:], 0))).T

    def predict(v):
        if not exact_noise:
            return a * v + np.sqrt(q) * rng.standard_normal(v.shape)
        Z = a * (v - v.mean(0))
        return a * v.mean(0) + with_covariance(Z.T @ Z / N + np.diag(q))

    def analyse(v, j, rows):
        H, G = p["H"][j, rows], A._noise(p, j, rows, s)[0]
        m, Z = v.mean(0), v - v.mean(0)
        Y, miss = Z @ H.T, p["y"][j, rows] - m @ H.T
        S = Y.T @ Y / N + G
        log_p = -0.5 * (miss @ np.linalg.solve(S, miss) + np.linalg.slogdet(S)[1] + len(rows) * LOG_2PI)
        R = Y @ np.linalg.inv(np.linalg.cholesky(G)).T / np.sqrt(N)
        w, V = np.linalg.eigh(R.T @ R)
        w, RV = np.maximum(w, 1e-14), R @ V
        Z = Z + (RV * (((1 + w) ** -0.5 - 1) / w)) @ (RV.T @ Z)  # symmetric square root of the analysis covariance
        return m + np.linalg.solve(S, Y.T @ (v - m) / N).T @ miss + Z, log_p

    v = with_covariance(np.diag(first**2)) if exact_noise else first * rng.standard_normal((N, A.D))
    total, out = 0.0, {}
    for j in range(len(p["days"])):
        v = predict(v)
        known, early = _observed(p, j)
        if forecast_from is not None and forecast_from <= j + 1 < len(p["days"]):
            k = np.arange(p["size"][j + 1])
            f = predict(analyse(v, j, early)[0] if len(early) else v) @ p["H"][j + 1, k].T
            out[j + 1] = f.mean(0)[None], np.sqrt(f.var(0) + np.diag(A._noise(p, j + 1, k, s)[0]))[None]
        if len(known):
            v, log_p = analyse(v, j, known)
            total += log_p
    return total, out


def particle_filter(theta: np.ndarray, p: dict, particles: int, seed: int = 0, forecast_from: int | None = None) -> tuple[float, dict]:
    """Optimal particle filter, (6.64) and (6.65): particles move knowing the day's data, are weighted, then resampled."""
    rng, s, N = np.random.default_rng(seed), A._pieces(theta), particles
    a, q = s["a"][0], s["q"][0, :MOVING]

    def analyse(v, j, rows):
        v = a * v
        if not len(rows):
            v[:, :MOVING] += np.sqrt(q) * rng.standard_normal((N, MOVING))
            return v, 0.0
        H = p["H"][j, rows]
        HQ = H[:, :MOVING] * q
        S = HQ @ H[:, :MOVING].T + A._noise(p, j, rows, s)[0]
        K, miss = np.linalg.solve(S, HQ).T, p["y"][j, rows] - v @ H.T
        w, V = np.linalg.eigh(np.diag(q) - K @ HQ)
        v[:, :MOVING] += miss @ K.T + rng.standard_normal((N, MOVING)) @ (V * np.sqrt(np.maximum(w, 0))).T
        L = np.linalg.cholesky(S)
        log_w = -0.5 * (np.linalg.solve(L, miss.T) ** 2).sum(0) - np.log(np.diag(L)).sum() - 0.5 * len(rows) * LOG_2PI
        return v[_resample(rng, log_w, N)], logsumexp(log_w) - np.log(N)

    v = s["sd0"][0] * rng.standard_normal((N, A.D))
    total, out = 0.0, {}
    for j in range(len(p["days"])):
        known, early = _observed(p, j)
        if forecast_from is not None and forecast_from <= j + 1 < len(p["days"]):
            k, f = np.arange(p["size"][j + 1]), a * analyse(v, j, early)[0]
            f[:, :MOVING] += np.sqrt(q) * rng.standard_normal((N, MOVING))
            f = f @ p["H"][j + 1, k].T
            out[j + 1] = f.mean(0)[None], np.sqrt(f.var(0) + np.diag(A._noise(p, j + 1, k, s)[0]))[None]
        v, log_p = analyse(v, j, known)
        total += log_p
    return total, out


def _resample(rng, log_w: np.ndarray, n: int) -> np.ndarray:
    """Systematic resampling: the picks are spread evenly over the cumulative weights."""
    c = np.cumsum(np.exp(log_w - logsumexp(log_w)))
    return np.minimum(np.searchsorted(c, (np.arange(n) + rng.random()) / n), len(c) - 1)


def coefficients_known(theta: np.ndarray, p: dict) -> dict:
    """The same data with the 19 fixed coefficients set to their final estimates, so that only the moving parts are unknown.

    A diagnostic for ``particle_filter``. It looks ahead, so nothing made from it is a forecast.
    """
    s = A._pieces(theta)
    m, C = np.zeros((1, A.D)), np.diag(s["sd0"][0] ** 2)[None].copy()
    for j in range(len(p["days"])):
        m, C = A._predict(m, C, s)
        if len(rows := _observed(p, j)[0]):
            m, C, _ = A._analyse(m, C, p, j, rows, s)
    H = p["H"].copy()
    H[:, :, MOVING:] = 0
    return {**p, "H": H, "y": p["y"] - p["H"][:, :, MOVING:] @ m[0, MOVING:]}


# --- a model whose noise is not Gaussian ------------------------------------------

# Noise covariance of day j: kappa_j Gamma_j(theta), with log kappa_j = h_j - log lambda_j,
# h_j = c + phi (h_{j-1} - c) + sigma e_j and lambda_j ~ Gamma(nu/2, rate nu/2).
SCALE = ["c", "logit phi", "log sigma", "log(nu - 2)"]
SCALE_MEAN = np.array([0.0, 1.5, np.log(0.3), np.log(8)])
SCALE_SD = np.array([0.5, 1.25, 0.7, 1.0])


def scale_filter(theta: np.ndarray, scale: np.ndarray | None, p: dict, particles: int, seed: int = 0, forecast_from: int | None = None) -> tuple[float, dict]:
    """Bootstrap particle filter for the size of the noise (Section 6.3.7, p. 118), with the state integrated out.

    ``scale`` holds the four numbers named in SCALE; None keeps the size at one, which is
    the current filter. The forecast holds one mean and spread per particle, equally likely.
    """
    rng, N = np.random.default_rng(seed), particles
    s = A._pieces(np.repeat(np.atleast_2d(theta), N, axis=0))
    noise, whole = s["noise"][:, 0].copy(), s["whole"][:, 0].copy()
    if scale is not None:
        c, phi, sigma, nu = scale[0], 1 / (1 + np.exp(-scale[1])), np.exp(scale[2]), 2 + np.exp(scale[3])

    def next_size(h):
        """Move the size one day on and use it for the noise of that day."""
        if scale is None:
            return h
        h = c + phi * (h - c) + sigma * rng.standard_normal(N)
        half = np.clip(0.5 * (h - np.log(rng.gamma(nu / 2, 2 / nu, N))), -10, 10)  # half: these are logs of standard deviations
        s["noise"][:, 0], s["whole"][:, 0] = noise + half, whole + half
        return h

    h = np.zeros(N) if scale is None else c + sigma / np.sqrt(1 - phi**2) * rng.standard_normal(N)
    m, C = np.zeros((N, A.D)), np.zeros((N, A.D, A.D))
    C[:, np.arange(A.D), np.arange(A.D)] = s["sd0"] ** 2
    total, out = 0.0, {}
    for j in range(len(p["days"])):
        m, C = A._predict(m, C, s)
        h = next_size(h)
        known, early = _observed(p, j)
        today = s["noise"][:, 0].copy(), s["whole"][:, 0].copy()
        if forecast_from is not None and forecast_from <= j + 1 < len(p["days"]):
            mm, CC, hh = m, C.copy(), h
            if len(early):
                mm, CC, log_p = A._analyse(m, C, p, j, early, s)
                i = _resample(rng, log_p, N)
                mm, CC, hh = mm[i], CC[i], h[i]
            mm, CC = A._predict(mm, CC, s)
            next_size(hh)
            k = np.arange(p["size"][j + 1])
            G = p["H"][j + 1, k]
            var = np.einsum("nd,bde,ne->bn", G, CC, G) + np.diagonal(A._noise(p, j + 1, k, s), axis1=1, axis2=2)
            out[j + 1] = mm @ G.T, np.sqrt(var)
            s["noise"][:, 0], s["whole"][:, 0] = today
        if len(known):
            m, C, log_p = A._analyse(m, C, p, j, known, s)
            total += logsumexp(log_p) - np.log(N)
            i = _resample(rng, log_p, N)
            m, C, h = m[i], C[i], h[i]
    return total, out


def fit_scale(log_likelihood, rng, rounds: int = 6, tries: int = 64) -> tuple[np.ndarray, np.ndarray]:
    """A well-fitting point for the four SCALE numbers, found by repeated importance sampling.

    ``log_likelihood`` maps a batch of them to log likelihoods, which carry simulation noise.
    Every round flattens the weights until a quarter of the tries counts, so that one lucky
    try cannot decide; each round's weighted mean and covariance place the next. The second
    return value is the spread of the last round. It is the posterior covariance only if no
    flattening was needed, which is not so with a year of data.
    """
    m, S = SCALE_MEAN, np.diag(SCALE_SD**2)
    for _ in range(rounds):
        L = np.linalg.cholesky(1.5 * S)
        x = m + rng.standard_normal((tries, 4)) @ L.T / np.sqrt(rng.chisquare(6, tries) / 6)[:, None]
        w = log_likelihood(x) - 0.5 * (((x - SCALE_MEAN) / SCALE_SD) ** 2).sum(1) - _log_t(x, m, L, 6)
        w, power = w - w.max(), 1.0
        while np.exp(2 * logsumexp(power * w) - logsumexp(2 * power * w)) < tries / 4:
            power *= 0.9
        w = np.exp(power * w - logsumexp(power * w))
        m = w @ x
        S = (w[:, None] * (x - m)).T @ (x - m) + 1e-4 * np.diag(SCALE_SD**2)
    return m, S


# --- from a filter's output to ranges -----------------------------------------------


def ranges(p: dict, out: dict, start: int, inflate: bool) -> np.ndarray:
    """Quantiles of the miss in MW for every hour from day ``start`` on.

    With ``inflate`` the spread is rescaled by past standardised misses, by the same steps
    as in ``assimilation.forecast_days``, which cannot be fed another filter's output.
    """
    centre = {j: m.mean(0) for j, (m, _) in out.items()}
    spread = {j: np.sqrt((sd**2).mean(0) + m.var(0)) for j, (m, sd) in out.items()}
    hot, past, parts = p["Z"][:, 0] > 0, {True: [], False: []}, []
    for j in range(min(out), len(p["days"])):
        if j - 2 in out:
            z = (p["y"][j - 2, : p["size"][j - 2]] - centre[j - 2]) / spread[j - 2]
            past[bool(hot[j - 2])].append(z[np.isfinite(z)])
        if j < start:
            continue
        group = past[bool(hot[j])] if len(past[bool(hot[j])]) >= 30 else past[True] + past[False]
        if inflate and len(group) >= 30:
            q = np.quantile(np.concatenate(group), A.LEVELS)
            parts.append(centre[j][:, None] + spread[j][:, None] * (q - q[3]))
        else:
            parts.append(A.mixture_quantiles(*out[j]))
    return A.UNIT * np.vstack(parts)
