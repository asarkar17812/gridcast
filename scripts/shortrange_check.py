"""Does a real short-range price forecast earn the battery more than having none?

    python scripts/shortrange_check.py             (needs build_intraday.py; under two minutes)
    python scripts/shortrange_check.py --year 2024 (development year)

Rules fixed before the first run on held-out data:
- Our forecasts were developed on 2023-24 and are scored on 2025. The main one is
  whichever earned most on 2024. No fitted forecast is scored on 2026.
- NYISO's published look-ahead exists only from 2025-12-06 and reaches only the
  hour being bid for. We extend it to the next four hours by letting its gap to
  the day-ahead price fade as real gaps faded in 2023-24. Those fade rates are
  the only thing fitted, and all of its value in price bids comes from them.
- "day-ahead prices only" is the benchmark, run through identical code.

Added after that run, because a later review showed the benchmark was weak:
- "day-ahead, bids raised": both bid prices lifted by one fixed share, with no
  forecast. The share is chosen on 2024, also for the NYISO test. With --year 2024
  it is a flat 10%, set in the code.
- "five minutes late": the battery responds to the previous five-minute price.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import dispatch, forecasters, intraday  # noqa: E402
from gridcast import shortrange as sr  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

BASE, EXACT, RAISED = "day-ahead prices only", "next 5 hours known exactly", "day-ahead, bids raised"
LATE = ", five minutes late"
SHARES = (0.0, 0.05, 0.10, 0.15, 0.20, 0.25)


def day_ahead(p: pd.DataFrame, q: pd.DataFrame) -> np.ndarray:
    return dispatch.day_ahead_view(p["dam_lbmp"].to_numpy(), sr.LEADS)[p.index.isin(q.index)]


def best_raise(p: pd.DataFrame, year: int) -> tuple[float, dict]:
    """The fixed bid increase that earned most in ``year`` with no forecast, over both wear costs."""
    q, history = p[p["local_day"].dt.year == year], p[p["local_day"].dt.year < year]
    names = {f"{s:.0%}": s for s in SHARES}
    cash = sr.battery_value({n: day_ahead(p, q) for n in names}, q, history, {n: {"raise_by": s} for n, s in names.items()})
    gain = {n: float(np.mean([cash[n, "price bids", c].sum() / cash["0%", "price bids", c].sum() - 1 for c in sr.COSTS])) for n in names}
    return names[max(gain, key=gain.get)], gain


def accuracy(views: dict, q: pd.DataFrame, actual: pd.DataFrame) -> dict:
    out = {}
    print(f"  {'mean error ($/MWh) by hours after the one being bid for':58s}" + "".join(f"{k:>8d}" for k in range(sr.LEADS)))
    for name, v in views.items():
        err = pd.DataFrame(v, index=q.index) - actual.to_numpy()
        out[name] = {"mae": err.abs().mean().tolist(), "rmse": (err**2).mean().pow(0.5).tolist()}
        print(f"  {name:58s}" + "".join(f"{m:8.2f}" for m in out[name]["mae"]))
    return out


def value(views: dict, q: pd.DataFrame, history: pd.DataFrame, options: dict, main: str) -> dict:
    cash, out = sr.battery_value(views, q, history, options), {}

    def compare(label: str, new: np.ndarray, old: np.ndarray) -> list[float]:
        m, lo, hi = sr.weekly_interval(new - old, old)
        print(f"    {label:80s}{m:+6.1%} [{lo:+.1%}, {hi:+.1%}]")
        return [m, lo, hi]

    for c in sr.COSTS:
        best, fine = cash["perfect foresight", "best hourly", c], cash["perfect foresight", "best 5-minute", c]
        print(f"\n  wear cost ${c:g}/MWh. Perfect foresight: ${best.sum() / 1e3:.0f}k hourly, ${fine.sum() / 1e3:.0f}k at five minutes")
        for mode in sr.MODES:
            base = cash[BASE, mode, c]
            for name in views:
                if (name, mode, c) not in cash:
                    continue
                x = cash[name, mode, c]
                m, lo, hi = sr.weekly_interval(x - base, base)
                out[f"{mode} | ${c:g} | {name}"] = {"usd": x.sum(), "share_hourly": x.sum() / best.sum(), "share_5min": x.sum() / fine.sum(),
                                                    "gain_vs_day_ahead": [m, lo, hi], "gain_usd": (x - base).sum()}
                tail = "" if name == BASE else f"  gain {m:+6.1%} [{lo:+.1%}, {hi:+.1%}]"
                print(f"  {mode:15s}{name:50s}${x.sum() / 1e3:5.0f}k  {x.sum() / best.sum():4.0%}{tail}")
        bids, fixed = (lambda n: cash[n, "price bids", c]), cash[BASE, "fixed schedule", c]
        gain, order = bids(main) - bids(BASE), np.argsort(bids(main) - bids(BASE))[::-1]
        print("  checks")
        out[f"checks | ${c:g}"] = {
            "main_vs_raised": compare(f"{main} against raised bids without a forecast", bids(main), bids(RAISED)),
            "bids_vs_fixed": compare("price bids against fixed schedule, both on day-ahead prices", bids(BASE), fixed),
            "bids_vs_fixed_late": compare("the same, price bids responding five minutes late", bids(BASE + LATE), fixed),
            "main_late": compare(f"{main} against day-ahead only, both five minutes late", bids(main + LATE), bids(BASE + LATE)),
            "share_of_gain_from_best_5_days": float(gain[order[:5]].sum() / gain.sum()),
            "gain_without_best_5_days": float(gain[order[5:]].sum() / bids(BASE)[order[5:]].sum()),
        }
        print(f"    best 5 days supply {out[f'checks | ${c:g}']['share_of_gain_from_best_5_days']:.0%} of the {main} gain; without them {out[f'checks | ${c:g}']['gain_without_best_5_days']:+.1%}")
    return out


def with_checks(views: dict, main: str, share: float) -> tuple[dict, dict]:
    """Add the raised-bid benchmark and the late-response runs."""
    views = views | {RAISED: views[BASE], BASE + LATE: views[BASE], main + LATE: views[main]}
    return views, {RAISED: {"raise_by": share}, BASE + LATE: {"delay": 1}, main + LATE: {"delay": 1}}


def ours(p, x, y, year: int) -> dict:
    q, history = p[p["local_day"].dt.year == year], p[p["local_day"].dt.year < year]
    views = {BASE: day_ahead(p, q)}
    for name, fit_predict in forecasters.ALL.items():
        views[name] = sr.rolling_forecast(fit_predict, x, p, year).to_numpy()
    print(f"OUR FORECASTS, {year}, {len(q):,} hours. Main forecast: {forecasters.MAIN}")
    result = {"accuracy": accuracy(views, q, y.loc[q.index])}
    share, tried = best_raise(p, 2024) if year > 2024 else (0.10, {})
    print(f"  no-forecast bid increase chosen on 2024: {share:.0%}  " + "  ".join(f"{n}: {g:+.1%}" for n, g in tried.items()))
    views, options = with_checks(views | {EXACT: y.loc[q.index].fillna(0).to_numpy()}, forecasters.MAIN, share)
    return result | {"raise": share, "raise_tried_on_2024": tried, "battery": value(views, q, history, options, forecasters.MAIN)}


def nyiso(p, y, share: float) -> dict:
    old = p[p["local_day"].dt.year < 2025]
    gap = old["rt_lbmp"] - old["dam_lbmp"]
    gap = gap.clip(*gap.quantile([0.01, 0.99]))
    fade = [1.0] + [float(np.polyfit(gap[:-k], gap[k:], 1)[0]) for k in range(1, sr.LEADS)]
    q = p[p["local_day"] >= "2025-12-07"]
    base, main = day_ahead(p, q), "NYISO look-ahead + our fade"
    ahead = (q["nyiso_lookahead"] - q["dam_lbmp"]).fillna(0).to_numpy()  # no run published: day-ahead price
    only = base.copy()
    only[:, 0] += ahead
    views = {BASE: base, main: base + ahead[:, None] * np.array(fade), "NYISO look-ahead, bid hour only": only}
    print(f"\nNYISO'S OWN LOOK-AHEAD, {q['local_day'].min():%Y-%m-%d} to {q['local_day'].max():%Y-%m-%d}, {len(q):,} hours, {int(q['nyiso_lookahead'].isna().sum())} without a run")
    print("  share of a price gap left after 1-4 hours, from 2023-24:", np.round(fade[1:], 2))
    result = {"fade": fade, "accuracy": accuracy(views, q, y.loc[q.index])}
    views, options = with_checks(views | {EXACT: y.loc[q.index].fillna(0).to_numpy()}, main, share)
    return result | {"battery": value(views, q, old, options, main)}


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--year", type=int, default=2025)
    year = a.parse_args().year
    p, tables = intraday.load_silver()
    x, y = intraday.features(p, tables), sr.targets(p)
    result = {"ours": ours(p, x, y, year)}
    if year == 2025:
        result["nyiso"] = nyiso(p, y, result["ours"]["raise"])
    path = bronze.ROOT / "data" / "audit" / f"shortrange_{year}.json"
    path.write_text(json.dumps(result, indent=1, default=float), encoding="utf-8", newline="\n")
