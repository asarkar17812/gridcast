import numpy as np
import pandas as pd
import pytest
from scipy.stats import multivariate_normal, norm

from gridcast import assimilation as A


def _problem(J=5, seed=0, hidden=0.0):
    """Synthetic data drawn from the model itself, with some hours missing."""
    rng = np.random.default_rng(seed)
    H = np.zeros((J, 25, A.D))
    hour = np.arange(25) % 24
    w = 2 * np.pi * hour / 24
    H[:, :, :7] = np.column_stack([np.ones(25), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w), np.ones(25), A.daytime(hour)])
    H[:, :, 7:] = rng.normal(0, 0.3, (J, 25, A.STATIC))
    z, Z = rng.normal(0, 0.5, (J, 25, 2)), rng.normal(0, 0.5, (J, 3))
    U = np.tile(np.column_stack([np.ones(25), A.daytime(hour), np.cos(2 * w), np.sin(2 * w)]) * A.WHOLE_DAY, (J, 1, 1))
    size = np.full(J, 24)
    s = A._pieces(A.PRIOR_MEAN)
    a, sd0, q = s["a"][0], s["sd0"][0], s["q"][0]
    v, y = sd0 * rng.standard_normal(A.D), np.full((J, 25), np.nan)
    for j in range(J):
        v = a * v + np.sqrt(q) * rng.standard_normal(A.D)
        G = A._noise({"z": z, "Z": Z, "U": U}, j, np.arange(25), s)[0]
        y[j] = H[j] @ v + np.linalg.cholesky(G) @ rng.standard_normal(25)
    y[:, 24] = np.nan
    y[rng.random(y.shape) < hidden] = np.nan
    return {"days": pd.date_range("2024-01-01", periods=J), "H": H, "y": y, "z": z, "Z": Z, "U": U, "size": size, "hours": np.tile(hour, (J, 1))}


def _dense(p, theta):
    """The same likelihood and forecast without any filter: one big Gaussian over all days (6.9)-(6.13)."""
    s = A._pieces(theta)
    a, sd0, q = s["a"][0], s["sd0"][0], s["q"][0]
    J = len(p["days"])
    V = np.zeros((J * A.D, J * A.D))
    now = np.diag(sd0**2)
    for j in range(J):
        now = a[:, None] * now * a + np.diag(q)
        for k in range(j, J):
            block = now * a ** (k - j)
            V[j * A.D : (j + 1) * A.D, k * A.D : (k + 1) * A.D] = block
            V[k * A.D : (k + 1) * A.D, j * A.D : (j + 1) * A.D] = block.T
    G = np.zeros((J * 25, J * A.D))
    R = np.zeros((J * 25, J * 25))
    for j in range(J):
        G[j * 25 : (j + 1) * 25, j * A.D : (j + 1) * A.D] = p["H"][j]
        R[j * 25 : (j + 1) * 25, j * 25 : (j + 1) * 25] = A._noise(p, j, np.arange(25), s)[0]
    return G @ V @ G.T + R


@pytest.mark.parametrize("hidden", [0.0, 0.3])
def test_filter_likelihood_equals_the_dense_gaussian(hidden):
    p = _problem(hidden=hidden)
    for theta in (A.PRIOR_MEAN, A.PRIOR_MEAN + 0.7 * A.PRIOR_SD * np.where(np.arange(len(A.THETA)) % 2, 1, -1)):
        S, y = _dense(p, theta), p["y"].ravel()
        seen = np.isfinite(y)
        want = multivariate_normal(np.zeros(seen.sum()), S[np.ix_(seen, seen)]).logpdf(y[seen])
        assert A.run_filter(theta, p)[0][0] == pytest.approx(want, rel=1e-9)


def test_forecast_conditions_on_the_day_before_up_to_eight_only():
    p = _problem(J=4)
    S, y = _dense(p, A.PRIOR_MEAN), p["y"].ravel()
    day, hour = np.divmod(np.arange(len(y)), 25)
    used = np.isfinite(y) & ((day < 2) | ((day == 2) & (hour < A.SEEN)))
    ahead = (day == 3) & (hour < 24)
    gain = S[np.ix_(ahead, used)] @ np.linalg.inv(S[np.ix_(used, used)])
    mean, var = gain @ y[used], np.diag(S[np.ix_(ahead, ahead)] - gain @ S[np.ix_(used, ahead)])
    got_mean, got_sd = A.run_filter(A.PRIOR_MEAN, p, forecast_from=3)[1][3]
    assert np.allclose(got_mean[0], mean) and np.allclose(got_sd[0], np.sqrt(var))
    later = {**p, "y": p["y"].copy()}
    later["y"][2, A.SEEN :] = 99.0  # published after the decision
    later["y"][3] = 99.0
    assert np.array_equal(A.run_filter(A.PRIOR_MEAN, later, forecast_from=3)[1][3][0], got_mean)


def test_a_batch_of_parameters_gives_the_same_answers_as_one_at_a_time():
    p, rng = _problem(J=6, hidden=0.1), np.random.default_rng(1)
    many = A.PRIOR_MEAN + 0.5 * A.PRIOR_SD * rng.standard_normal((5, len(A.THETA)))
    total, out = A.run_filter(many, p, forecast_from=2)
    for i, theta in enumerate(many):
        one, single = A.run_filter(theta, p, forecast_from=2)
        assert total[i] == pytest.approx(one[0], rel=1e-10) and np.allclose(out[4][0][i], single[4][0][0])


def test_mixture_quantiles():
    one = A.mixture_quantiles(np.array([[2.0, -1.0]]), np.array([[3.0, 0.5]]))
    assert np.allclose(one[0], norm.ppf(A.LEVELS, 2, 3), atol=1e-6)
    two = A.mixture_quantiles(np.array([[-5.0], [5.0]]), np.ones((2, 1)))
    assert two[0, 3] == pytest.approx(0, abs=1e-6) and two[0, 0] < -5 < 5 < two[0, 6]
