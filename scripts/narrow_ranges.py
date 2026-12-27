"""Do narrower ranges lower the range loss of the forecast made at 06:00? The plan is docs/narrow_ranges.md. Exploratory, on years already seen.

    python scripts/narrow_ranges.py

Needs what scripts/same_day.py needs. Results go to data/audit/narrow_ranges.json:
cuts and hours inside the ranges as shares (0.05 is 5%) and range losses in MW, none of NYISO's values.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
import same_day  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast import today  # noqa: E402

DAY = pd.Timedelta(days=1)
HOUR = today.MADE_AT  # 06:00 New York time
FIRST = pd.Period("2024-03", "M")  # the first month whose forecast of 06:00 has weights from earlier months
GRID = np.round(np.arange(0.40, 1.2001, 0.05), 2)
RANGES = {"50%": (2, 4), "80%": (1, 5), "90%": (0, 6)}  # the levels each range runs between


def months(x: pd.DataFrame, first: pd.Period = FIRST):
    """For each month from ``first``: the rows to fit on and the rows to forecast. As four_ideas.months, but from earlier on."""
    good = ls.usable(x)
    for m in pd.period_range(first, x["local_day"].max(), freq="M"):
        yield (good & (x["local_day"] < m.start_time - 2 * DAY)).to_numpy(), (x["local_day"].dt.to_period("M") == m).to_numpy()


def scale(k, near, far) -> np.ndarray:
    """The factor for an hour ``k`` hours after 06:00: ``near`` at 06:00, ``far`` from eight hours on."""
    return near + (far - near) * np.clip(np.asarray(k, dtype=float) / today.NEAR, 0, 1)


def narrowed(q: np.ndarray, k: np.ndarray, near, far) -> np.ndarray:
    """Every level's distance from the middle multiplied by the factor of its hour. The middle stays."""
    middle = q[:, [ls.MIDDLE]]
    return middle + scale(k, near, far)[:, None] * (q - middle)


def best(y: np.ndarray, q: np.ndarray, k: np.ndarray) -> tuple[float, float]:
    """The pair of factors with the lowest summed range loss. Of equal pairs, the one nearest to 1 and 1."""
    found = None
    for near in GRID:
        for far in GRID:
            key = (float(ls.pinball(y, narrowed(q, k, near, far)).sum()), abs(near - 1) + abs(far - 1))
            if found is None or key < found[0]:
                found = key, (float(near), float(far))
    return found[1]


def narrow(x: pd.DataFrame, f: pd.DataFrame, first: pd.Period = FIRST) -> tuple[pd.DataFrame, dict[str, tuple[float, float]]]:
    """``f`` with narrower ranges in the scored months, for the hours from 06:00, and each month's pair of factors. A month's
    pair comes from the hours from 06:00 of earlier days, none before ``first``. Hours before 06:00 stay as they are."""
    k = (x["local_hour"] - HOUR).to_numpy()
    covered = (k >= 0) & (x["local_day"] >= first.start_time).to_numpy()
    y, q, pairs = x["load"].to_numpy(), f.to_numpy(), {}
    near, far = np.ones(len(x)), np.ones(len(x))
    for (past, now), month in zip(four_ideas.months(x), pd.period_range(f"{four_ideas.SCORED[0]}-01", x["local_day"].max(), freq="M")):
        fit = past & covered
        pairs[str(month)] = best(y[fit], q[fit], k[fit]) if fit.any() else (1.0, 1.0)
        near[now & (k >= 0)], far[now & (k >= 0)] = pairs[str(month)]
    return pd.DataFrame(narrowed(q, np.clip(k, 0, None), near, far), index=f.index, columns=f.columns), pairs


def inside(y: np.ndarray, q: np.ndarray) -> dict[str, float]:
    """The share of hours whose load lies inside each range."""
    return {name: float(np.mean((y >= q[:, low]) & (y <= q[:, high]))) for name, (low, high) in RANGES.items()}


def main() -> None:
    base, x, _ = four_ideas.load()
    runs = all_cases.bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    start = evening_fit.candidate() + all_cases.additions(base, x, runs, used)["C: 21:00, with today's load"]  # the evening forecast as screened
    stored = pd.read_parquet(four_ideas.SILVER / "load_parts.parquet")
    rule = same_day.simple_rule(x, stored[[f"simple rule|{level}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1).loc[x.index], HOUR)
    f = same_day.forecasts(x, start, runs, HOUR, months(x))  # the forecast of 06:00, from March 2024 on
    scored = x["local_day"].dt.year.isin(four_ideas.SCORED)
    if not np.array_equal(f[scored].to_numpy(), same_day.forecasts(x, start, runs, HOUR)[scored].to_numpy()):
        raise SystemExit("In the scored years this is not the forecast of 06:00 as it was screened.")
    new, pairs = narrow(x, f)
    rule_new, rule_pairs = narrow(x, rule)

    k = x["local_hour"] >= HOUR
    part = lambda t: t[k]  # noqa: E731
    rows = x.index[k & ls.usable(x) & scored]
    y, ahead = x.loc[rows, "load"].to_numpy(), (x.loc[rows, "local_hour"] - HOUR).to_numpy()
    cut = lambda m: ls.gain(ls.pinball(y[m], new.loc[rows[m]].to_numpy()), ls.pinball(y[m], f.loc[rows[m]].to_numpy()), rows[m])  # noqa: E731
    fit = (k & ls.usable(x) & (x["local_day"] >= FIRST.start_time)).to_numpy()
    out = {"factors at 06:00 and from 14:00, by month": pairs,
           "factors from all months": best(x["load"].to_numpy()[fit], f.to_numpy()[fit], (x["local_hour"] - HOUR).to_numpy()[fit]),
           "against the forecast of 06:00": all_cases.table(part(new), part(f), x[k]),
           "share of hours inside the ranges": {name: {"before": inside(y[m.to_numpy()], f.loc[rows[m.to_numpy()]].to_numpy()), "after": inside(y[m.to_numpy()], new.loc[rows[m.to_numpy()]].to_numpy())}
                                                for name, m in all_cases.cases(x.loc[rows]).items()},
           "against the forecast of 06:00, by hours ahead": {label: cut((ahead >= low) & (ahead < high)) for label, (low, high) in same_day.AHEAD.items()},
           "against the forecast of 06:00, on the hours from 07:00": cut(ahead >= 1),
           "the simple rule's factors, by month": rule_pairs,
           "the simple rule narrowed against the simple rule": all_cases.table(part(rule_new), part(rule), x[k])["all hours"],
           "narrowed forecast against the narrowed simple rule": all_cases.table(part(new), part(rule_new), x[k]),
           "forecast against the simple rule, neither narrowed": all_cases.table(part(f), part(rule), x[k])["all hours"]}
    (four_ideas.ROOT / "data" / "audit" / "narrow_ranges.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")

    t = out["against the forecast of 06:00"]
    print("factors by month: " + "  ".join(f"{m[2:]} {a:.2f}/{b:.2f}" for m, (a, b) in pairs.items()))
    print("factors from all months:", out["factors from all months"])
    for name in t:
        if name != "better in all cases":
            c, s = t[name]["cut"], out["share of hours inside the ranges"][name]
            print(f"{name:30s} {t[name]['hours']:6d} hours  cut {c[0]:+.1%} [{c[1]:+.1%}, {c[2]:+.1%}]   inside 50/80/90%: " + " ".join(f"{s['before'][r]:.1%}" for r in RANGES) + "  ->  " + " ".join(f"{s['after'][r]:.1%}" for r in RANGES))
    print("better in all cases:", t["better in all cases"])
    print("by hours ahead: " + ", ".join(f"{n} {v[0]:+.1%} [{v[1]:+.1%}, {v[2]:+.1%}]" for n, v in out["against the forecast of 06:00, by hours ahead"].items()))
    seven = out["against the forecast of 06:00, on the hours from 07:00"]
    print(f"hours from 07:00: {seven[0]:+.1%} [{seven[1]:+.1%}, {seven[2]:+.1%}]")
    for name in ("the simple rule narrowed against the simple rule", "forecast against the simple rule, neither narrowed"):
        c = out[name]["cut"]
        print(f"{name}: {c[0]:+.1%} [{c[1]:+.1%}, {c[2]:+.1%}]")
    r = out["narrowed forecast against the narrowed simple rule"]
    print("narrowed forecast against the narrowed simple rule: " + "  ".join(f"{r[n]['cut'][0]:+.1%}" for n in r if n != "better in all cases") + f"   all cases: {r['better in all cases']}")
    print("     all hours [{:+.1%}, {:+.1%}]  June to August [{:+.1%}, {:+.1%}]".format(*r["all hours"]["cut"][1:], *r["June to August"]["cut"][1:]))


if __name__ == "__main__":
    main()
