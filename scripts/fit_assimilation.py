"""Sample the posterior of the filter's parameters.

    python scripts/fit_assimilation.py                          report only, to data/audit/assimilation.json (about 40 minutes)
    python scripts/fit_assimilation.py --replace-daily-filter   also store the draws for daily use

The second form makes a new filter: during the 2027 test its forecasts would not
count. Needs load_check.py for 2024 and 2025, whose forecasts are compared here.

Several searches must first agree on one mode. A pilot run then measures the shape
of the posterior, and the main run uses that shape as a fixed proposal covariance.

Three posteriors: from data before 2024 and before 2025, to score those years
honestly, and from all data to the end of 2025, which the daily run uses.
Nothing from 2026 on is used to fit or to choose anything.
"""
import os

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"  # one core per chain
import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import assimilation as da  # noqa: E402
from gridcast import chains  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

ENDS, CHAINS, PILOT, TUNE, STEPS, KEEP = ("2024-01-01", "2025-01-01", "2026-01-01"), 4, 3000, 1000, 12000, 200


def data(before: str) -> pd.DataFrame:
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    return x[(x["local_day"] >= "2023-02-01") & (x["local_day"] < before)]


def laplace(end):
    return da.map_and_laplace(da.problem(data(end)))


def chain(job):
    end, centre, C, seed, tune, steps = job
    return da.rwmh(da.problem(data(end)), centre, C, seed, tune, steps, CHAINS)


def score(job):
    year, draws = job
    return da.forecast_days(data(f"{year + 1}-01-01"), draws, pd.Timestamp(f"{year}-01-01"))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--replace-daily-filter", action="store_true")
    args, t = a.parse_args(), time.time()
    rivals = {year: pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet") for year in (2024, 2025)}  # first: fail now, not in 40 minutes
    with ProcessPoolExecutor(12) as pool:
        start = dict(zip(ENDS, pool.map(laplace, ENDS)))
        pilot = pool.map(chain, [(e, *start[e][:2], 500 + i, 500, PILOT) for i, e in enumerate(ENDS)])
        shape = {}
        for e, (x, _, _) in zip(ENDS, pilot):
            x = x[PILOT // 4 :].reshape(-1, x.shape[2])
            shape[e] = x.mean(0), np.cov(x.T)
        runs = list(pool.map(chain, [(e, *shape[e], 1000 + i, TUNE, STEPS) for i, e in enumerate(ENDS)]))
        report, draws = {}, {}
        for i, end in enumerate(ENDS):
            x, accepted, step = runs[i]
            checks = {n: {"map": start[end][0][k], "mean": x[:, :, k].mean(), "sd": x[:, :, k].std(), "prior_sd": da.PRIOR_SD[k],
                          "rhat": chains.rhat(x[:, :, k]), "ess_bulk": chains.ess_bulk(x[:, :, k]), "ess_tail": chains.ess_tail(x[:, :, k])}
                      for k, n in enumerate(da.THETA)}
            passed = start[end][2] < 0.5 and all(c["rhat"] < 1.01 and min(c["ess_bulk"], c["ess_tail"]) > 400 for c in checks.values())
            report[end] = {"parameters": checks, "passed": passed, "searches_apart_in_sd": start[end][2], "acceptance": accepted.tolist(), "step": step.tolist(),
                           "correlation": np.corrcoef(x.reshape(-1, x.shape[2]).T).tolist()}
            flat = x.reshape(-1, x.shape[2])
            draws[end] = flat[np.linspace(0, len(flat) - 1, KEEP).astype(int)]
            print(f"\ndata before {end}: {'converged' if passed else 'NOT CONVERGED'}; searches ended {start[end][2]:.2f} sd apart; acceptance {np.round(report[end]['acceptance'], 2)}")
            for n, c in checks.items():
                print(f"  {n:28s} mean {c['mean']:6.2f}  sd {c['sd']:.2f} (prior {c['prior_sd']:.2f})  MAP {c['map']:6.2f}  R-hat {c['rhat']:.4f}  ESS {c['ess_bulk']:.0f}/{c['ess_tail']:.0f}")
        forecasts = dict(zip((2024, 2025), pool.map(score, [(2024, draws[ENDS[0]]), (2025, draws[ENDS[1]])])))
    x, name = data(ENDS[2]), "ISO, bias removed (benchmark)"
    for year, f in forecasts.items():
        frozen = rivals[year].set_axis(ls.LEVELS, axis=1)
        result = ls.compare(x, {name: ls.rolling_forecast(ls.debiased_iso, x, year), "frozen model": frozen, "Bayesian filter": f}, name)
        report[f"score {year}"] = result
        print(f"\n===== {year}")
        ls.show({k: result[k] for k in ("all hours", "June-August", "other months")})
    if args.replace_daily_filter:
        da.POSTERIOR.write_text(json.dumps({"parameters": da.THETA, "data": f"2023-02-01 to 2025-12-31, {CHAINS} chains of {STEPS} steps",
                                            "converged": report[ENDS[2]]["passed"], "draws": np.round(draws[ENDS[2]], 5).tolist()}) + "\n", encoding="utf-8", newline="\n")
    (bronze.ROOT / "data" / "audit" / "assimilation.json").write_text(json.dumps(report, indent=1, default=float), encoding="utf-8", newline="\n")
    print(f"\n{time.time() - t:.0f}s")
