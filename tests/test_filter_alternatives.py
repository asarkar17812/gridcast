import numpy as np
import pandas as pd
import pytest
from scipy.stats import skewnorm

from gridcast import assimilation as A
from gridcast import chains
from gridcast import filter_alternatives as F
from test_assimilation import _dense, _problem

THETA = A.PRIOR_MEAN + 0.4 * A.PRIOR_SD * np.where(np.arange(len(A.THETA)) % 2, 1, -1)


def _gap(got, want):
    """Largest difference between two filters' forecast means and spreads."""
    return max(np.abs(got[j][i] - want[j][i]).max() for j in want for i in (0, 1))


# --- theta ----------------------------------------------------------------------


def test_slope_matches_finite_differences():
    p, h = _problem(J=6, hidden=0.2), 1e-5
    p["y"][2] = np.nan  # a day without data
    many = np.vstack([THETA, A.PRIOR_MEAN])
    value, slope = F.value_and_slope(many, p)
    constant = -np.log(A.PRIOR_SD).sum() - 0.5 * len(THETA) * np.log(2 * np.pi)
    assert np.allclose(value, A.log_posterior(many, p) + constant, rtol=1e-12)
    for i, theta in enumerate(many):
        steps = h * np.eye(len(theta))
        want = (A.log_posterior(theta + steps, p) - A.log_posterior(theta - steps, p)) / (2 * h)
        assert np.allclose(slope[i], want, rtol=1e-5, atol=1e-5)


def test_elbo_recovers_a_gaussian_and_its_evidence():
    rng = np.random.default_rng(0)
    B = rng.standard_normal((3, 3))
    m, P = np.array([1.0, -2.0, 0.5]), np.linalg.inv(B @ B.T + np.eye(3))

    def target(x):  # a normal density times e^7
        e = np.atleast_2d(x) - m
        return 7 - 0.5 * ((e @ P) * e).sum(1) + 0.5 * np.linalg.slogdet(P)[1] - 1.5 * np.log(2 * np.pi), -e @ P

    for start in (None, np.array([4.0, 4.0, 4.0])):
        mean, L, bound = F.fit_gaussian(target, np.zeros(3), np.eye(3), start)
        assert np.allclose(mean, m, atol=1e-3) and np.allclose(L @ L.T, np.linalg.inv(P), rtol=1e-2, atol=1e-2)
        assert bound == pytest.approx(7, abs=1e-4)  # equality, because the target is in the family


@pytest.mark.parametrize("pilot", [0, 14000])
def test_sampler_is_exact_even_when_the_gaussian_fit_is_not(pilot):
    first, second = skewnorm(6, 0, 2), skewnorm(-3, 1, 1)

    def log_density(x):
        return first.logpdf(x[:, 0]) + second.logpdf(x[:, 1]) + 3

    x, accepted, evidence = F.independence_sampler(log_density, np.array([1.3, 0.3]), 1.3 * np.eye(2), steps=8000, pilot=pilot)
    assert 0.3 < accepted < 1 and evidence == pytest.approx(3, abs=0.02)
    for k, d in enumerate((first, second)):
        assert chains.rhat(x[:, :, k]) < 1.01 and chains.ess_bulk(x[:, :, k]) > 2000
        assert np.allclose(np.quantile(x[:, :, k], [0.05, 0.5, 0.95]), d.ppf([0.05, 0.5, 0.95]), atol=0.08)


# --- the state ------------------------------------------------------------------


def test_ensemble_with_exact_noise_is_the_kalman_filter_from_27_members_on():
    p = _problem(J=6, hidden=0.1)
    total, want = A.run_filter(THETA, p, forecast_from=2)
    same, got = F.ensemble_filter(THETA, p, 27, exact_noise=True, forecast_from=2)
    assert same == pytest.approx(total[0], rel=1e-9) and _gap(got, want) < 1e-9
    assert _gap(F.ensemble_filter(THETA, p, 20, exact_noise=True, forecast_from=2)[1], want) > 1e-3


def test_random_ensemble_approaches_the_kalman_filter():
    p = _problem(J=6)
    want = A.run_filter(THETA, p, forecast_from=2)[1]
    small, large = (np.mean([_gap(F.ensemble_filter(THETA, p, n, seed, forecast_from=2)[1], want) for seed in range(5)]) for n in (50, 5000))
    assert large < 0.05 and large < small / 5


def test_particle_filter_is_right_when_the_coefficients_are_known():
    p = F.coefficients_known(THETA, _problem(J=5, hidden=0.1))
    total, want = A.run_filter(THETA, p, forecast_from=2)
    log_p, got = F.particle_filter(THETA, p, 20000, forecast_from=2)
    assert log_p == pytest.approx(total[0], abs=0.3) and _gap(got, want) < 0.05


# --- noise of changing size -------------------------------------------------------


def test_scale_filter_with_a_constant_size_is_the_current_filter():
    p = _problem(J=5, hidden=0.1)
    total, want = A.run_filter(THETA, p, forecast_from=2)
    log_p, got = F.scale_filter(THETA, None, p, 3, forecast_from=2)
    assert log_p == pytest.approx(total[0], rel=1e-9) and _gap(got, want) < 1e-9


def test_scale_filter_equals_brute_force_over_many_paths_of_the_size():
    """Three days, with no filter: draw whole paths of the size, take one big Gaussian for each, and average."""
    p = _problem(J=3, seed=3)
    p["y"][0] *= 1.7  # points to a larger size, which then persists
    p["y"][1, : A.SEEN] *= 1.7
    scale, rng, paths = np.array([0.1, 3.0, -0.7, 1.5]), np.random.default_rng(0), 30000
    c, phi, sigma, nu = 0.1, 1 / (1 + np.exp(-3.0)), np.exp(-0.7), 2 + np.exp(1.5)
    h, size = c + sigma / np.sqrt(1 - phi**2) * rng.standard_normal(paths), np.empty((paths, 3))
    for j in range(3):
        h = c + phi * (h - c) + sigma * rng.standard_normal(paths)
        size[:, j] = np.exp(h) / rng.gamma(nu / 2, 2 / nu, paths)
    rows = (25 * np.arange(3)[:, None] + np.arange(24)).ravel()
    noise = np.zeros((3, 72, 72))
    for j in range(3):
        noise[j, 24 * j : 24 * (j + 1), 24 * j : 24 * (j + 1)] = A._noise(p, j, np.arange(24), A._pieces(THETA))[0]
    state, y, seen = _dense(p, THETA)[np.ix_(rows, rows)] - noise.sum(0), p["y"].ravel()[rows], 24 + A.SEEN
    log_all, log_seen, mean, var = np.empty(paths), np.empty(paths), np.empty((paths, 24)), np.empty((paths, 24))
    for i in np.array_split(np.arange(paths), 30):
        S = state + np.einsum("bj,jkl->bkl", size[i], noise)
        for log_p, n in ((log_all, 72), (log_seen, seen)):
            L = np.linalg.cholesky(S[:, :n, :n])
            e = np.linalg.solve(L, np.broadcast_to(y[:n, None], (len(i), n, 1)))[:, :, 0]
            log_p[i] = -0.5 * (e**2).sum(1) - np.log(np.diagonal(L, axis1=1, axis2=2)).sum(1) - 0.5 * n * np.log(2 * np.pi)
        gain = np.linalg.solve(S[:, :seen, :seen], S[:, :seen, 48:]).transpose(0, 2, 1)
        mean[i] = gain @ y[:seen]
        var[i] = np.diagonal(S[:, 48:, 48:] - gain @ S[:, :seen, 48:], axis1=1, axis2=2)
    w = np.exp(log_seen - log_seen.max())
    w /= w.sum()
    total, out = F.scale_filter(THETA, scale, p, 20000, forecast_from=2)
    got_mean, got_var = out[2][0].mean(0), (out[2][1] ** 2).mean(0) + out[2][0].var(0)
    want_mean = w @ mean
    want_var = w @ (var + (mean - want_mean) ** 2)
    assert total == pytest.approx(np.log(np.mean(np.exp(log_all - log_all.max()))) + log_all.max(), abs=0.05)
    assert np.allclose(got_mean, want_mean, atol=0.03) and np.allclose(got_var, want_var, rtol=0.1)


@pytest.mark.parametrize("run", [
    lambda p: F.ensemble_filter(THETA, p, 60, forecast_from=3),
    lambda p: F.particle_filter(THETA, p, 500, forecast_from=3),
    lambda p: F.scale_filter(THETA, F.SCALE_MEAN, p, 50, forecast_from=3),
])
def test_nothing_published_after_the_decision_changes_a_forecast(run):
    p = _problem(J=4)
    later = {**p, "y": p["y"].copy()}
    later["y"][2, A.SEEN : 24] = 9.0
    later["y"][3, :24] = 9.0
    before, after = run(p)[1][3], run(later)[1][3]
    assert np.array_equal(before[0], after[0]) and np.array_equal(before[1], after[1])


def test_scale_fit_gives_the_posterior_when_the_data_say_little():
    want, sd = np.array([-0.2, 2.0, -1.8, 2.3]), 0.8 * F.SCALE_SD

    def log_likelihood(x):  # impossible for some tries, as when a filter breaks down
        return np.where(x[:, 0] > 4, -np.inf, -0.5 * (((x - want) / sd) ** 2).sum(1) - 500)

    m, S = F.fit_scale(log_likelihood, np.random.default_rng(0), tries=6000)
    precision = 1 / sd**2 + 1 / F.SCALE_SD**2
    assert np.allclose(m, (want / sd**2 + F.SCALE_MEAN / F.SCALE_SD**2) / precision, atol=0.06)
    assert np.allclose(np.sqrt(np.diag(S)), precision**-0.5, rtol=0.1)


def test_scale_fit_finds_a_sharp_peak_through_simulation_noise():
    want, rng = np.array([-0.2, 2.0, -1.8, 2.3]), np.random.default_rng(1)
    noisy = lambda x: -0.5 * (((x - want) / 0.1) ** 2).sum(1) + 3 * rng.standard_normal(len(x))
    assert np.allclose(F.fit_scale(noisy, np.random.default_rng(0))[0], want, atol=0.25)


# --- ranges ---------------------------------------------------------------------


@pytest.mark.parametrize("inflate", [True, False])
def test_ranges_are_made_as_in_the_daily_filter(monkeypatch, inflate):
    p = _problem(J=130)
    p["Z"][:, 0] = np.where(np.arange(130) % 3, -1.0, 1.0)  # every third day is hot
    x = pd.DataFrame({"local_day": np.repeat(p["days"], 24), "iso": 0.0})
    monkeypatch.setattr(A, "problem", lambda _: p)
    draws = THETA + 0.05 * np.random.default_rng(0).standard_normal((5, len(THETA)))
    want = A.forecast_days(x, draws, p["days"][125], inflate=inflate).to_numpy()
    out = A.run_filter(draws, p, forecast_from=A.WARM_UP)[1]
    assert np.allclose(F.ranges(p, out, 125, inflate), want, rtol=0, atol=1e-9)
