"""Two comparisons on the forecasts of 2027, for the next version of Gridcast. Their rules were fixed before 2027 began:

    docs/v2_2027_rule.md     the weather-driven model alone instead of the average of three
    docs/mild_day_2027.md    the average with a correction for mild days (src/gridcast/mild_day.py)

    python scripts/compare_2027.py --rehearse        practice days of December 2026: makes both forecasts, scores nothing
    python scripts/compare_2027.py --score           once, from 1 March 2028, after the final score of the 2027 test
    python scripts/compare_2027.py --score --second  once, from 1 March 2029, for a comparison that is still open

Neither forecast is saved by the daily run. Both are made here from its saved files, whose checksums were public before
each day began. The result is written to data/audit/compare_2027.json (or compare_2028.json) before anything is shown.
"""
import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import integrate, optimize, stats

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import live_report  # noqa: E402
import remake_days  # noqa: E402
from gridcast import live, load_models, mild_day  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402

DAY = pd.Timedelta(days=1)
START = pd.Timestamp("2027-01-04")  # a Monday
# look: last day (a Sunday), first day on which it may be made, whole weeks
LOOKS = {1: (pd.Timestamp("2027-12-26"), pd.Timestamp("2028-03-01"), 51), 2: (pd.Timestamp("2028-12-31"), pd.Timestamp("2029-03-01"), 104)}
MILD_DAY = "9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778"  # checksum of src/gridcast/mild_day.py, line endings normalised
ENOUGH, ENOUGH_SUMMER, ENOUGH_CHANGED = 300, 75, 200  # days in each year
LIMIT = 1.0  # MW, for a day and level made again
TOGETHER, TOGETHER_MILD = 1.07, 1.3  # weeks are not independent; the gains of the correction hang together more, as the weather does
FIRST, SPENT, TOTAL = 2.178, stats.norm.sf(2.178), 0.025  # boundary of the first look, the error it uses up, the error of both
SHARE = (0.29, 0.64)  # of the first year in the summed variance
AVERAGE, SINGLE, CORRECTED, RULE = "average of three", "weather-driven", "mild-day correction", "stronger simple rule"


# --- the test -----------------------------------------------------------------


def statistic(new: np.ndarray, old: np.ndarray, limit: float = 0.0, together: float = TOGETHER) -> float:
    """How many standard errors the weekly losses ``new`` lie below ``old``, allowing for a loss of ``-limit``. ``together`` widens the
    standard error because weeks are not independent."""
    d, n = new - (1 - limit) * old, len(new)
    spread = math.sqrt(n / (n - 1) * ((d - d.mean()) ** 2).sum()) if n > 1 else 0.0
    return float(-d.sum() / (together * spread)) if spread else 0.0


def first_boundary(weeks: int) -> float:
    return float(stats.t.isf(SPENT, weeks - 1))


def second_boundary(weeks: int, share: float) -> float:
    """The boundary at which both looks together let through 2.5% if there is no gain. ``share`` is the first year's part of the
    summed squared deviations; the two looks are then normal with correlation sqrt(share)."""
    g = min(max(share, SHARE[0]), SHARE[1])
    late = lambda c: integrate.quad(lambda u: stats.norm.pdf(u) * stats.norm.sf((c - math.sqrt(g) * u) / math.sqrt(1 - g)), -10, FIRST)[0]  # noqa: E731
    return float(stats.t.isf(stats.norm.sf(optimize.brentq(lambda c: late(c) - (TOTAL - SPENT), 1.5, 3.0)), weeks - 1))


def first_share(new: np.ndarray, old: np.ndarray, limit: float, early: np.ndarray) -> float:
    d = new - (1 - limit) * old
    square = (d - d.mean()) ** 2
    return float(square[early].sum() / square.sum()) if square.sum() else 0.5


def weekly(losses: pd.DataFrame, day: pd.Series) -> pd.DataFrame:
    """Summed loss of every method by week, Monday to Sunday. A week without a single hour has no row."""
    return losses.groupby(day.dt.to_period("W-SUN")).sum()


def cut(new: np.ndarray, old: np.ndarray) -> float:
    return float(1 - new.sum() / old.sum())


def passes(losses: pd.DataFrame, day: pd.Series, new: str, old: str, limit: float, look: int, together: float = TOGETHER) -> dict:
    w = weekly(losses, day)
    a, b, early = w[new].to_numpy(), w[old].to_numpy(), w.index.start_time <= LOOKS[1][0]
    share = first_share(a, b, limit, early)
    bound = first_boundary(len(w)) if look == 1 else second_boundary(len(w), share)
    value = statistic(a, b, limit, together)
    return {"cut": cut(a, b), "limit": limit, "weeks": len(w), "statistic": value, "boundary": bound, "holds": value >= bound} | ({"first_years_share": share} if look == 2 else {})


def judge_single(losses: pd.DataFrame, day: pd.Series, look: int) -> dict:
    """docs/v2_2027_rule.md. The first claim is read at the first look only, and the second only if the first holds."""
    out = {}
    if look == 1:
        out["claim 1"] = passes(losses, day, SINGLE, RULE, 0.0, 1)
        if not out["claim 1"]["holds"]:
            return out | {"answer": "not better than the simple rule: the average stays, and the comparison ends", "open": False}
    summer = losses[day.dt.month.isin([6, 7, 8])].sum()
    claim = out["claim 2"] = passes(losses, day, SINGLE, AVERAGE, -0.02, look) | {"june to august against the simple rule": float(1 - summer[SINGLE] / summer[RULE])}
    if claim["holds"] and summer[SINGLE] < summer[RULE]:
        said = "the single model may replace the average in the next version"
    elif look == 1 and claim["cut"] < -0.02:
        said = "estimated more than 2% worse than the average: the average stays, and the comparison ends"
    else:
        said = "insufficient evidence: the average stays" + (", and the comparison runs on" if look == 1 else "")
    return out | {"answer": said, "open": said.endswith("runs on")}


def judge_mild(losses: pd.DataFrame, day: pd.Series, look: int) -> dict:
    """docs/mild_day_2027.md"""
    claim = passes(losses, day, CORRECTED, AVERAGE, 0.0, look, TOGETHER_MILD)
    if claim["holds"]:
        said = "better than the average: the correction may be used in the next version"
    elif look == 1 and claim["cut"] <= 0:
        said = "no gain: the correction is dropped"
    else:
        said = "not shown" + (", and the comparison runs on" if look == 1 else ": the correction is dropped")
    return {"claim": claim, "answer": said, "open": said.endswith("runs on")}


def enough(days: pd.DatetimeIndex, may_change: pd.DatetimeIndex, look: int) -> dict[str, list[str]]:
    """What each comparison lacks. The first look asks for days of 2027, the second for as many of 2028."""
    year = 2026 + look
    have, summer, changed = (int(v.sum()) for v in (days.year == year, (days.year == year) & days.month.isin([6, 7, 8]), may_change.year == year))
    few = lambda n, needed, what: [f"{n} days {what}{year}, {needed} are needed"] if n < needed else []  # noqa: E731
    all_year = few(have, ENOUGH, "in ")
    return {"single": all_year + few(summer, ENOUGH_SUMMER, "in June to August "), "mild_day": all_year + few(changed, ENOUGH_CHANGED, "that the correction may change in ")}


# --- the forecasts, from saved files ------------------------------------------


def quantiles(saved: pd.DataFrame, method: str) -> pd.DataFrame:
    return saved[[f"{method}_q{round(level * 100):02d}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1)


def saved_day(entry: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The day's inputs, without its load, and its saved forecast."""
    x = pd.read_parquet(remake_days.inputs_file(entry["day"], "main"))
    x = x[x["local_day"] == pd.Timestamp(entry["day"])].drop(columns="load", errors="ignore")
    f = pd.read_csv(live.file_of(entry["day"], "main"), index_col=0, parse_dates=True)
    if list(f.index) != list(x.index):
        raise ValueError(f"{entry['day']}: the inputs and the forecast have other hours")
    return x, f


def _part(job: tuple[str, str, pd.DataFrame]) -> np.ndarray:
    name, month, rows = job
    train = pd.read_parquet(live.LIVE / f"train_{month}.parquet")
    return np.asarray(load_models.PARTS[name](train.drop(columns="load"), train["load"], rows), dtype=float)


def parts_again(x: pd.DataFrame, workers: int = 3) -> dict[str, pd.DataFrame]:
    """The three models once more, one fit a month. Each hour is forecast on its own, so a month at once equals day by day."""
    months = {m: rows for m, rows in x.groupby(x["local_day"].dt.strftime("%Y-%m"))}
    jobs = [(name, m, rows) for name in load_models.PARTS for m, rows in months.items()]
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            made = list(pool.map(_part, jobs))
    else:
        made = [_part(job) for job in jobs]
    empty = pd.DataFrame(columns=ls.LEVELS, index=x.index[:0], dtype=float)
    return {name: pd.concat([empty, *(pd.DataFrame(q, index=rows.index, columns=ls.LEVELS) for (n, _, rows), q in zip(jobs, made) if n == name)]).reindex(x.index) for name in load_models.PARTS}


def differences(parts: dict[str, pd.DataFrame], average: pd.DataFrame, day: pd.Series) -> pd.Series:
    """For each day, the largest over the seven levels of the mean absolute difference between the average made again and the
    saved one, over the day's hours. Missing if an hour is missing."""
    gap = (sum(parts.values()) / len(parts)).round(2).sub(average).abs()
    return gap.groupby(day).agg(lambda v: v.mean(skipna=False)).max(axis=1, skipna=False)


def forecasts(entries: list[dict], without_table: frozenset = frozenset(), workers: int = 3) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], pd.Series]:
    """Inputs, the four forecasts, and how far the average made again is from the saved one. Days ``without_table`` have
    lost their training table: the three models cannot be made again there, but the correction does not need them."""
    x, saved = (pd.concat(t) for t in zip(*(saved_day(e) for e in entries)))
    average = quantiles(saved, "model")
    parts = {k: v.reindex(x.index) for k, v in parts_again(x[~x["local_day"].isin(without_table)], workers).items()}
    corrected = pd.DataFrame(mild_day.forecast(x, average.to_numpy()), index=x.index, columns=ls.LEVELS)
    return x, {AVERAGE: average, SINGLE: parts[SINGLE], CORRECTED: corrected, RULE: quantiles(saved, "strong_rule")}, differences(parts, average, x["local_day"])


# --- the load that was used for the final score -------------------------------


def load_as_scored(first: pd.Timestamp, last: pd.Timestamp, until: pd.Timestamp) -> pd.Series:
    """NYISO's monthly load files as they were stored here at a moment. Nothing is downloaded."""
    rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE) if pd.Timestamp(r["retrieved_at"]) <= until}
    load = pd.concat([nyiso.parse_month("load", rows[f"load/{m.strftime('%Y%m')}"]) for m in pd.period_range(first, last, freq="M")])
    return load[load["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()


def moments(scored_on: pd.Timestamp) -> list[pd.Timestamp]:
    """The end of the day of the final score, and every time on that day at which a load file was stored, latest first.
    The final score keeps no checksum of its load files, so a file stored later that day has to be told apart by its result."""
    start, end = scored_on.tz_localize(live.EASTERN), (scored_on + DAY).tz_localize(live.EASTERN) - pd.Timedelta(seconds=1)
    stored = {pd.Timestamp(r["retrieved_at"]) for r in bronze.read_manifest(nyiso.SOURCE) if r["key"].startswith("load/")}
    return [end, *sorted((t for t in stored if start <= t <= end), reverse=True)]


def without_stuck(load: pd.Series) -> pd.Series:
    load = load[~load.index.duplicated()]
    return load.where(~live_report.stuck(load))


def files_changed(main: pd.DataFrame) -> bool:
    """Did the frozen files change before the end of 2028? Then the newest day recorded after 2027 does not count, for that reason."""
    later = main[main["day"] > live_report.TEST[1]]
    newest = later.loc[later["day"] == later["day"].max(), "does not count"]
    return bool(len(newest) and (newest != "").all() and newest.str.contains("made with changed code").any())


def unlike_final(days: list[str], lost: list[str], load: pd.Series, final: dict) -> list[str]:
    """The average and the simple rule on the counting days of 2027 must give the hours and the loss that the final score wrote
    down. If forecast files were ``lost`` since, the loss cannot be compared, but the missing hours must fit those days."""
    saved = pd.concat([pd.read_csv(live.file_of(d, "main"), index_col=0, parse_dates=True) for d in days])
    y = load.reindex(saved.index)
    y = y[y.notna() & ~ls.frozen(y.index)]
    told, out = final["main"]["scores"][live_report.names_of()["strong_rule"]]["all hours"], []
    for method in ("model", "strong_rule"):
        s, here = told[live_report.names_of()[method]], ls.pinball(y.to_numpy(), quantiles(saved.loc[y.index], method).to_numpy())
        same = len(y) == s["hours"] and abs(here.mean() - s["pinball"]) <= 1e-6
        if not same and not 0 < s["hours"] - len(y) <= 25 * len(lost):
            out.append(f"{method}: {len(y)} hours with range loss {here.mean():.4f}, in the final score {s['hours']} hours with {s['pinball']:.4f}")
    return out


def scored_load(days: list[str], lost: list[str], final: dict) -> pd.Series:
    for until in moments(pd.Timestamp(final["scored_on"])):
        load = without_stuck(load_as_scored(*live_report.TEST, until))
        if not (other := unlike_final(days, lost, load, final)):
            return load
    raise SystemExit("These are not the days or the load of the final score. " + "; ".join(other))


# --- commands -----------------------------------------------------------------


def not_as_fixed() -> list[str]:
    """The code of the average, its packages and the correction. Other packages do not touch a forecast."""
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    out = [f"the code of '{s}' is not the frozen one" for s in ("main", "timing") if live.code_checksums(s) != frozen[s]]
    here = {p: live.version(p) for p in ("numpy", "pandas", "scipy", "lightgbm")} | {"python": live.platform.python_version()}
    out += [f"{p} {here[p]} instead of {v}" for p, v in frozen["versions"].items() if here[p] != v]
    sha = live.sha(Path(mild_day.__file__).read_bytes().replace(b"\r\n", b"\n"))
    return out + ([] if sha == MILD_DAY else ["mild_day.py is not the file named in the rule"])


def rehearse() -> int:
    """Everything up to the forecasts, on days before the test. No measured load is read."""
    entries = [e for d, e in sorted(remake_days.recorded()["main"].items()) if pd.Timestamp(d) < live_report.TEST[0]]
    problems = not_as_fixed() + [bad for e in entries for bad in remake_days.damaged(e)]
    x, f, gap = forecasts(entries)
    alone = max(float((_part((SINGLE, d[:7], x[x["local_day"] == d])) - f[SINGLE][x["local_day"] == d]).abs().to_numpy().max()) for d in (e["day"] for e in entries))
    moved = (f[CORRECTED] - f[AVERAGE])[ls.LEVELS[ls.MIDDLE]].groupby(x["local_day"]).agg(["min", "mean", "max"])
    for d, worst in gap.items():
        print(f"{d:%Y-%m-%d}  average made again: mean difference at most {worst:.4f} MW.  Mild-day correction: {moved.loc[d, 'min']:+.1f} to {moved.loc[d, 'max']:+.1f} MW, mean {moved.loc[d, 'mean']:+.1f}")
    print(f"a month at once against day by day: at most {alone:.2g} MW")
    problems += [f"{d:%Y-%m-%d} is above {LIMIT:g} MW" for d in gap.index[~(gap <= LIMIT)]] + ([] if alone < 0.01 else ["forecasts depend on the other days of the month"])
    for text in problems:
        print(f"PROBLEM: {text}")
    print("Nothing was scored.")
    return int(bool(problems))


def result(look: int, today: pd.Timestamp, workers: int = 3) -> dict:
    """Both comparisons. Nothing is printed here."""
    last, begins, weeks = LOOKS[look]
    final = json.loads((bronze.ROOT / "data" / "audit" / "load_2027.json").read_text(encoding="utf-8"))
    table = live_report.check()
    if (table["does not count"].str.contains(live_report.UNKNOWN).any() or table.attrs["github"]) and today < begins + live_report.PATIENCE:
        raise SystemExit("GitHub's list of uploads cannot be read in full. Try again later. After 30 days the list saved here decides, as for the final score.")
    main = table[(table["set"] == "main") & table["day"].between(live_report.TEST[0], max(last, live_report.TEST[1]))]
    good = sorted(main.loc[main["does not count"] == "", "day"])
    gone = sorted(set(main.loc[main["does not count"].isin(["file is missing", "file does not match"]), "day"]) - set(good))
    names = lambda days: [f"{d:%Y-%m-%d}" for d in days]  # noqa: E731
    in_2027 = lambda days: names(d for d in days if d <= live_report.TEST[1])  # noqa: E731
    load = scored_load(in_2027(good), in_2027(gone), final)
    if look == 2:
        if not any(d > last - pd.Timedelta(days=31) for d in good):
            raise SystemExit("The daily run ended before December 2028, so there is no second look.")
        if files_changed(main):
            raise SystemExit("The frozen files changed before the end of 2028, so there is no second look.")
        joined = without_stuck(live_report.actual_load(pd.Timestamp("2027-12-01"), last))  # with December, for a run of equal values across New Year
        load = pd.concat([load, joined[joined.index > load.index.max()]])

    recorded = {pd.Timestamp(d): e for d, e in remake_days.recorded()["main"].items()}
    inside = lambda days: [d for d in days if START <= d <= last]  # noqa: E731
    damaged = {d: remake_days.damaged(recorded[d]) for d in inside(good)}
    lost = [d for d, bad in damaged.items() if any(not b.startswith("train_") for b in bad)]
    without_table = frozenset(d for d, bad in damaged.items() if bad and d not in lost)
    x, f, gap = forecasts([recorded[d] for d in damaged if d not in lost], without_table, workers)
    y = load.reindex(x.index)
    hours = y.notna() & ~ls.frozen(x.index)
    y, day, may_change = y[hours], x.loc[hours, "local_day"], pd.DatetimeIndex(x.loc[hours & mild_day.applies(x), "local_day"].unique())
    apart = gap.index[~(gap <= LIMIT)]  # days without a training table are among them
    out = {"look": look, "made_on": f"{today:%Y-%m-%d}", "weeks_in_period": weeks, "days_with_lost_files": names(sorted(inside(gone) + lost)),
           "days_not_made_again_within_1_MW": names(apart), "largest_difference_on_the_others_MW": float(gap.drop(apart).max()) if len(gap) > len(apart) else None}
    for name, judge, new, rivals, left_out in (("single", judge_single, SINGLE, (RULE, AVERAGE), apart), ("mild_day", judge_mild, CORRECTED, (AVERAGE,), [])):
        k = ~day.isin(left_out)
        yk, q = y[k], {m: f[m].loc[y.index[k]] for m in (new, *rivals)}
        losses = pd.DataFrame({m: ls.pinball(yk.to_numpy(), v.to_numpy()) for m, v in q.items()}, index=yk.index)
        lacking = enough(pd.DatetimeIndex(day[k].unique()), may_change, look)[name]
        said = {"answer": "incomplete: " + "; ".join(lacking), "open": False} if lacking else judge(losses, day[k], look)
        out[name] = said | {"days": int(day[k].nunique()), "hours": len(yk)}
        if not len(yk):
            continue
        miss = {m: np.abs(v.to_numpy()[:, ls.MIDDLE] - yk.to_numpy()) for m, v in q.items()}
        cuts = {m: {"range loss": ls.gain(losses[new].to_numpy(), losses[m].to_numpy(), yk.index), "mean error": ls.gain(miss[new], miss[m], yk.index)} for m in rivals}
        out[name] |= {"deciding nothing": {"scores": {m: ls.summary(yk, v) for m, v in q.items()}, "cuts with 95% intervals from resampled weeks": cuts}}
    return out


def score(look: int) -> None:
    audit, today = bronze.ROOT / "data" / "audit", live.now().tz_localize(None).normalize()
    kept = audit / f"compare_{2026 + look}.json"
    if kept.exists():
        raise SystemExit(f"This was made on {json.loads(kept.read_text(encoding='utf-8'))['made_on']} and is made only once: see {kept.name} in data/audit.")
    if today < LOOKS[look][1] or not (audit / "load_2027.json").exists():
        raise SystemExit(f"Not before {LOOKS[look][1]:%d %B %Y}, and only after the final score of the 2027 test. Until then neither forecast is made or scored.")
    still = [n for n in ("single", "mild_day") if look == 1 or json.loads((audit / "compare_2027.json").read_text(encoding="utf-8"))[n]["open"]]
    if not still:
        raise SystemExit("Both comparisons ended at the first look.")
    if problems := not_as_fixed():
        raise SystemExit("Nothing is made: " + "; ".join(problems))
    made = result(look, today)
    made = {k: v for k, v in made.items() if k not in ("single", "mild_day") or k in still}
    made["code"] = {p.name: live.sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in (HERE / "compare_2027.py", HERE / "live_report.py", HERE / "remake_days.py", Path(mild_day.__file__))}
    draft = kept.with_suffix(".part")
    draft.write_text(json.dumps(made, indent=1), encoding="utf-8", newline="\n")
    os.replace(draft, kept)  # nothing is seen before the result is on disk, or it could be made again
    print(kept.read_text(encoding="utf-8"))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = a.add_mutually_exclusive_group(required=True)
    what.add_argument("--rehearse", action="store_true")
    what.add_argument("--score", action="store_true")
    a.add_argument("--second", action="store_true")
    options = a.parse_args()
    if options.rehearse:
        sys.exit(rehearse())
    score(2 if options.second else 1)
