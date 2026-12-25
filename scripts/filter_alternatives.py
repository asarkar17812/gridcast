"""Would another filter, or another way to fit it, do better than the daily one?

    python scripts/filter_alternatives.py        (about 16 minutes on 12 cores)

Three questions, on 2023 to 2025 only. Nothing here changes the daily filter.

1. Parameters: does an exact sampler whose proposal starts from a Gaussian fitted by
   maximising the ELBO converge on 2023 alone, where random-walk Metropolis-Hastings did not?
2. State: how close do an ensemble Kalman filter and a particle filter come to the exact one?
3. Model: does noise of changing size and heavy tails, handled with particles, give better ranges?

The rule for 3 was set before any score was seen: the new model's forecast, without
inflation, must have a lower range loss than the current filter in both 2024 and 2025,
with both 95% intervals above zero.

2024 and 2025 are development years: the current filter was built on them. Needs
load_check.py for both, whose forecasts are compared here.
"""
import os

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"  # one core per process
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fit_assimilation import data  # noqa: E402
from gridcast import assimilation as da  # noqa: E402
from gridcast import chains  # noqa: E402
from gridcast import filter_alternatives as fa  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

YEARS, KEEP, CORES = (2024, 2025), 200, 12
_problems = {}


def before(year):
    """Everything up to the end of the year before ``year``."""
    if year not in _problems:
        _problems[year] = da.problem(data(f"{year}-01-01"))
    return _problems[year]


# --- one job per process ---


def fit(job):
    year, start = job
    f, rng = lambda theta: fa.value_and_slope(theta, before(year)), np.random.default_rng([year, start])
    x, C = fa.peak(f, da.PRIOR_MEAN, da.PRIOR_SD)
    return *fa.fit_gaussian(f, x, C, None if start == 0 else da.PRIOR_MEAN + rng.standard_normal(len(x)) * da.PRIOR_SD, seed=start), x, C


def density(job):
    year, theta = job
    return np.concatenate([da.log_posterior(part, before(year)) for part in np.array_split(theta, max(1, len(theta) // 64))])


def scale_likelihood(job):
    """Values that break the filter numerically get probability zero, as in ``da.log_posterior``."""
    year, theta, scale, seed = job
    try:
        return fa.scale_filter(theta, scale, before(year), 200, seed)[0]
    except np.linalg.LinAlgError:
        return -np.inf


def state(job):
    """A filter's forecasts for ``year``. The exact filter's are compared with them in the main process."""
    year, theta, method, size, seed = job
    p = before(year + 1)
    first = int(np.searchsorted(p["days"], pd.Timestamp(f"{year}-01-01")))
    if method.endswith("coefficients known"):
        p = fa.coefficients_known(theta, p)
    exact = da.run_filter(theta, p, forecast_from=first)[1]
    if method.startswith("particles"):
        out = fa.particle_filter(theta, p, size, seed, forecast_from=first)[1]
    else:
        out = fa.ensemble_filter(theta, p, size, seed, exact_noise=method.endswith("exact noise"), forecast_from=first)[1]
    return da.UNIT * np.sqrt(np.mean(np.concatenate([(out[j][0] - exact[j][0])[0] ** 2 for j in exact])))


def ranges(job):
    """Quantiles for ``year`` with and without inflation, from the scale model or (``scale`` None) the current filter."""
    year, theta, scale = job
    x, first, p = data(f"{year + 1}-01-01"), pd.Timestamp(f"{year}-01-01"), before(year + 1)
    start, rows = int(np.searchsorted(p["days"], first)), x["local_day"] >= first
    if scale is None:
        out = da.run_filter(theta, p, forecast_from=da.WARM_UP)[1]
    else:
        out = fa.scale_filter(theta, scale, p, 1000, seed=year, forecast_from=da.WARM_UP)[1]
    both = [pd.DataFrame(x.loc[rows, "iso"].to_numpy()[:, None] + fa.ranges(p, out, start, inflate), index=x.index[rows], columns=ls.LEVELS) for inflate in (True, False)]
    if scale is None and not np.allclose(both[0], da.forecast_days(x, theta, first), rtol=0, atol=1e-6):
        raise AssertionError("fa.ranges no longer matches the daily filter's inflation")
    return both


def checks(x):
    """The two convergence numbers over all parameters, for draws (steps, chains, parameters)."""
    each = [x[:, :, k] for k in range(x.shape[2])]
    return {"worst_rhat": max(map(chains.rhat, each)), "smallest_ess": min(min(chains.ess_bulk(c), chains.ess_tail(c)) for c in each)}


def spread_check(year, theta):
    """Mean squared miss over what the uninflated filter's spread implies, on hot and other days of ``year``. 1 is right."""
    p = before(year + 1)
    out = da.run_filter(theta, p, forecast_from=int(np.searchsorted(p["days"], pd.Timestamp(f"{year}-01-01"))))[1]
    size = p["size"]
    z = [((p["y"][j, : size[j]] - m[0]) / sd[0]) ** 2 for j, (m, sd) in out.items()]
    hot = [p["Z"][j, 0] > 0 for j in out]
    return {name: float(np.nanmean(np.concatenate([a for a, h in zip(z, hot) if h == want]))) for name, want in (("hot days", True), ("other days", False))}


def capped_days():
    """Days on which the daily filter's whole-day error sits at its cap: in all, and in July and August 2025."""
    p = before(2026)
    capped = p["Z"] @ da.stored_draws().mean(0)[9:12] > 2.5
    summer = (p["days"].year == 2025) & p["days"].month.isin([7, 8])
    return {"days": len(capped), "capped": int(capped.sum()), "July and August 2025": int(summer.sum()), "capped then": int(capped[summer].sum())}


if __name__ == "__main__":
    t, report = time.time(), {}
    saved = json.loads((bronze.ROOT / "data" / "audit" / "assimilation.json").read_text(encoding="utf-8"))
    constant = -np.log(da.PRIOR_SD).sum() - 0.5 * len(da.THETA) * np.log(2 * np.pi)
    with ProcessPoolExecutor(CORES) as pool:
        print("1. PARAMETERS\n")
        fits = dict(zip([(y, k) for y in YEARS for k in range(3)], pool.map(fit, [(y, k) for y in YEARS for k in range(3)])))
        centre, draws = {}, {}
        for y in YEARS:
            log_density = lambda x: np.concatenate(list(pool.map(density, [(y, part) for part in np.array_split(x, 8 * CORES)]))) + constant  # noqa: B023, E731
            m, L = max((fits[y, k] for k in range(3)), key=lambda f: f[2])[:2]
            z = np.random.default_rng(y).standard_normal((4000, len(m)))
            bound = float((log_density(m + z @ L.T) + 0.5 * (z**2).sum(1)).mean() + np.log(np.diag(L)).sum() + 0.5 * len(m) * np.log(2 * np.pi))
            x, accepted, evidence = fa.independence_sampler(log_density, m, L, seed=y)
            flat = x.reshape(-1, x.shape[2])
            centre[y], draws[y] = flat.mean(0), flat[np.linspace(0, len(flat) - 1, KEEP).astype(int)]
            walk = saved[f"{y}-01-01"]["parameters"]
            r = report[f"parameters, data before {y}"] = {
                "elbo_by_start": [fits[y, k][2] for k in range(3)], "elbo": bound, "log_evidence": evidence, "kl": evidence - bound, "acceptance": accepted,
                **checks(x),
                "random_walk_worst_rhat": max(c["rhat"] for c in walk.values()), "random_walk_smallest_ess": min(min(c["ess_bulk"], c["ess_tail"]) for c in walk.values()),
                "largest_shift_of_a_mean_in_sd": max(abs(walk[n]["mean"] - centre[y][k]) / flat[:, k].std() for k, n in enumerate(da.THETA)),
                "drift_days_5_50_95": np.exp(np.quantile(flat[:, 0], [0.05, 0.5, 0.95])).tolist(),
                "drift_days_5_50_95_of_the_gaussian_fit": np.exp(m[0] + np.sqrt((L @ L.T)[0, 0]) * np.array([-1.645, 0, 1.645])).tolist(),
            }
            print(f"data before {y}: ELBO {bound:.2f} (three starts reach {np.round(r['elbo_by_start'], 2)}), log evidence {evidence:.2f}, so KL {r['kl']:.2f}")
            print(f"  exact sampler: acceptance {accepted:.2f}, worst R-hat {r['worst_rhat']:.4f}, smallest ESS {r['smallest_ess']:.0f}; random walk had {r['random_walk_worst_rhat']:.4f} and {r['random_walk_smallest_ess']:.0f}")
            print(f"  largest shift of a mean {r['largest_shift_of_a_mean_in_sd']:.2f} sd; drift in days (5, 50, 95%) {np.round(r['drift_days_5_50_95'], 1)}, Gaussian fit {np.round(r['drift_days_5_50_95_of_the_gaussian_fit'], 1)}   {time.time() - t:.0f}s", flush=True)
            if y == YEARS[0]:  # what does the ELBO add? The same sampler from the curvature at the peak, and without the pilot
                _, _, _, top, C = fits[y, 0]
                report["other proposals, data before 2024"] = other = {}
                for name, start, pilot in (("ELBO fit, no pilot", (m, L), 0), ("curvature at the peak, pilot", (top, np.linalg.cholesky(C)), 14000), ("curvature at the peak, no pilot", (top, np.linalg.cholesky(C)), 0)):
                    other[name] = checks(fa.independence_sampler(log_density, *start, seed=y, pilot=pilot)[0])
                    print(f"    {name:32s} worst R-hat {other[name]['worst_rhat']:.4f}, smallest ESS {other[name]['smallest_ess']:.0f}", flush=True)

        report["squared misses over implied"] = {y: spread_check(y, centre[y]) for y in YEARS}
        report["whole-day error at its cap"] = capped_days()
        print(f"\nThe current filter before inflation: squared misses over what its spread implies {report['squared misses over implied']}; {report['whole-day error at its cap']}")

        print("\n2. STATE: rms distance in MW from the exact filter's forecast mean, median (largest) of 5 runs\n")
        methods = [("ensemble, exact noise", 26), ("ensemble, exact noise", 27), ("ensemble, random noise", 100), ("ensemble, random noise", 1000), ("ensemble, random noise", 3000),
                   ("particles", 1000), ("particles", 10000), ("particles, coefficients known", 1000)]
        jobs = [(y, centre[y], name, n, seed) for y in YEARS for name, n in methods for seed in range(5)]
        for (y, _, name, n, _), d in zip(jobs, pool.map(state, jobs)):
            report.setdefault(f"state {y}", {}).setdefault(f"{name}, {n}", []).append(float(d))
        for name in report[f"state {YEARS[0]}"]:
            print(f"  {name:38s}" + "".join(f"{y}: {np.median(d):9.2g} ({max(d):.2g})   " for y in YEARS for d in [report[f"state {y}"][name]]))
        print(f"  {time.time() - t:.0f}s", flush=True)

        print("\n3. MODEL: noise of changing size, against the current filter")
        scale = {}
        for y in YEARS:
            seeds = iter(range(10**6))
            log_likelihood = lambda s: np.array(list(pool.map(scale_likelihood, [(y, centre[y], one, next(seeds)) for one in s])))  # noqa: B023, E731
            scale[y] = fa.fit_scale(log_likelihood, np.random.default_rng(y))[0]
            gain = log_likelihood([scale[y]] * 8).mean() - da.run_filter(centre[y], before(y))[0][0]
            report[f"scale, data before {y}"] = {"names": fa.SCALE, "value": scale[y].tolist(), "log_likelihood_gain": float(gain), "days": len(before(y)["days"])}
            print(f"  data before {y}: " + ", ".join(f"{n} {a:.2f}" for n, a in zip(fa.SCALE, scale[y])) + f"; log likelihood {gain:+.0f} over {len(before(y)['days'])} days", flush=True)
        names = ["current filter", "current filter, not inflated", "noise of changing size, inflated", "noise of changing size"]
        out = iter([f for both in pool.map(ranges, [(y, *a) for y in YEARS for a in ((draws[y], None), (centre[y], scale[y]))]) for f in both])
        verdict = []
        for y in YEARS:
            frozen = pd.read_parquet(bronze.SILVER / f"load_model_{y}.parquet").set_axis(ls.LEVELS, axis=1)
            result = ls.compare(data(f"{y + 1}-01-01"), {**{n: next(out) for n in names}, "frozen model": frozen}, names[0])
            report[f"score {y}"] = result
            verdict.append(result["all hours"][names[3]]["pinball_gain"][1] > 0)
            print(f"\n===== {y}")
            ls.show({k: result[k] for k in ("all hours", "June-August")})
    report["rule met"] = all(verdict)
    print(f"\nRule for using the new model in 2027: {'met' if all(verdict) else 'NOT met'}. {time.time() - t:.0f}s")
    (bronze.ROOT / "data" / "audit" / "filter_alternatives.json").write_text(json.dumps(report, indent=1, default=float), encoding="utf-8", newline="\n")
