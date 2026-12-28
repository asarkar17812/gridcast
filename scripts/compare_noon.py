"""The noon forecast against the forecast of 06:00, and against a simple rule brought up to date at noon.

The rule was fixed before the first day that counts: docs/noon_2027.md, "How it will be judged".

    python scripts/compare_noon.py --interim         January to April 2027, from 1 May 2027: labelled interim, deciding and keeping nothing
    python scripts/compare_noon.py --score           once, from 1 March 2028, after the final score of the 2027 test
    python scripts/compare_noon.py --score --second  once, from 1 March 2029, if the first look left it open

The forecast of 06:00 is on each day the one that the noon forecast started from, as its ledger line names it: the combined one, or the
frozen model's. The forecasts are read as they were saved, never made again, and only the hours that began after the noon forecast was
saved are scored. Which days of the other forecasts count, and which load they are scored with, is decided as in scripts/compare_today.py.
The simple rule is made here, from the ranges saved at 10:00 the day before and from the load file that the noon run kept. The
result is written to data/audit/noon_2027.json (or 2028) before anything is shown.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import compare_2027 as c  # noqa: E402
import compare_evening as ce  # noqa: E402
import compare_today as ct  # noqa: E402
import live_report  # noqa: E402
import noon_forecast  # noqa: E402
from gridcast import evening_run, evening_upload, live, noon, noon_run  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

# the model files that a forecast which counts was made with: the checksums on the page
MODEL = {"noon.py": "cf3876576c2bd8f9b03b47465b6105a8783737518328532e28c5240f0a96787e", "noon.json": "ec36e7c9ab42ca9d59c2517fa2b4a4ab8f1561d3a4cf536ca5f32f41711f54cd"}
TOGETHER, ENOUGH = 1.3, 300
NOON, MORNING, RULE = "noon forecast", "forecast of 06:00", "simple rule brought up to date at noon"
TRUSTING = "simple rule that believes every jump"  # shown beside it: the look at the readings can also cost the rule a real change
STARTS = "days by the forecast of 06:00 that the noon forecast started from"
LOST = "days left out of question B because the load file the run kept cannot be read"


# --- which noon forecasts count -------------------------------------------------


def started_from(entry: dict) -> pd.DataFrame | None:
    """The levels of the forecast of 06:00 that this noon forecast started from, if its file is still the one the ledger line names."""
    path, prefix = noon_run.files(entry["starts_from"], entry["day"])[0]
    if not path.exists() or live.sha(path.read_bytes()) != entry["morning_forecast_sha256"]:
        return None
    return noon_run.levels(pd.read_csv(path, index_col=0, parse_dates=True), prefix)


def noon_days() -> tuple[dict[pd.Timestamp, tuple[bytes, dict]], dict[str, str]]:
    """For each day that counts, its ledger line, and for the other days in the ledger why they do not.

    A day's first line whose file is the one it names decides. It counts if it was made on the day itself, from 12:00 and
    before 16:00, with the model files of the page, the line after it still fits it, and the forecast of 06:00 it started from is there."""
    lines = bronze.read_jsonl(noon_run.ledger_path())
    broken = {i for i, ((line, _), (_, after)) in enumerate(zip(lines, lines[1:])) if after["previous_line_sha256"] != live.sha(line)}
    good, bad, decided = {}, {}, set()
    for i, (line, e) in enumerate(lines):
        day, path = pd.Timestamp(e["day"]), noon_run.file_of(e["day"])
        if day in decided:
            continue
        if not path.exists() or live.sha(path.read_bytes()) != e["forecast_sha256"]:
            bad[e["day"]] = "file does not match" if path.exists() else "file is missing"  # a later line may be the file's
            continue
        decided.add(day)
        made = pd.Timestamp(e["made_at"]).tz_convert(EASTERN)
        reason = ("ledger line was changed, or lines after it were removed" if i in broken else "made with other model files" if e.get("model_code_sha256") != MODEL else
                  "made on another day" if made.tz_localize(None).normalize() != day else "made before 12:00" if made.hour < noon.MADE_AT else
                  "made from 16:00" if made.hour >= noon_run.TOO_LATE else "the forecast of 06:00 it started from is not the one its line names" if started_from(e) is None else "")
        bad.pop(e["day"], None)
        if reason:
            bad[e["day"]] = reason
        else:
            good[day] = (line, e)
    return good, bad


def first_public() -> tuple[dict[bytes, pd.Timestamp], str | None]:
    """GitHub's own time of the first push to the branch ``noon-record`` that held each ledger line, and what went wrong if GitHub
    could not be asked now. The list that each run saved on this computer is always read as well."""
    seen, problem = evening_upload.first_seen(branch=noon_forecast.BRANCH, place=noon_run.home())
    return {line: pd.Timestamp(when) for line, when in seen.items()}, problem


# --- the simple rule brought up to date at noon -----------------------------------


def kept_load(sha: str) -> pd.Series | None:
    """New York City's hourly load in the file that the noon run kept under this checksum."""
    for _, row in bronze.read_jsonl(noon_run.home() / "manifest.jsonl"):
        path = bronze.ROOT / row["path"]
        if row["sha256"] == sha and row["key"].startswith("load/") and path.exists() and live.sha(path.read_bytes()) == sha:
            return evening_run.city_load(row)
    return None


def rule_at_noon(saved: pd.DataFrame, load: pd.Series, hours: pd.DatetimeIndex, largest: tuple[float, float] | None = None) -> pd.DataFrame:
    """The stronger simple rule as saved at 10:00 the day before, brought up to date by its own misses of this morning in the way of the
    noon forecast, with numbers of its own learnt in the same way. Readings are looked at in the same way too, unless ``largest`` gives
    other limits on a jump."""
    q, local, numbers = c.quantiles(saved, "strong_rule"), saved.index.tz_convert(EASTERN).hour.to_numpy(), noon.NUMBERS["rule"]
    z = noon.known(noon.believed(noon.misses(load.reindex(saved.index).to_numpy(), q.to_numpy(), local), largest or numbers["largest jumps"])[0])
    return pd.DataFrame(noon.forecast(q.loc[hours].to_numpy(), hours.tz_convert(EASTERN).hour, z, numbers), index=hours, columns=ls.LEVELS)


# --- forecasts and scores -----------------------------------------------------------


def forecasts(days: list[pd.Timestamp], lines: dict) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], list[str]]:
    """For the hours of the noon forecasts of ``days``: the day, NYISO's forecast peak and when the forecast was saved; the forecast and
    what it is compared with; and the days whose kept load file cannot be read any more. On those the rule is left empty."""
    info, parts, lost = [], {NOON: [], MORNING: [], RULE: [], TRUSTING: []}, []
    for day in days:
        text = f"{day:%Y-%m-%d}"
        saved = pd.read_csv(live.file_of(text, "main"), index_col=0, parse_dates=True)
        made = pd.read_csv(noon_run.file_of(text), index_col=0, parse_dates=True)
        hours, entry = made.index, lines[day][1]
        before = started_from(entry)
        if not hours.is_unique or not hours.isin(before.index).all() or not hours.isin(saved.index).all():
            raise ValueError(f"{text}: the forecasts have other hours")
        load = kept_load(entry["load_sha256"])
        if load is None:
            lost.append(text)
        parts[NOON].append(made[ct.names("noon")].set_axis(ls.LEVELS, axis=1))
        parts[MORNING].append(before.loc[hours])
        for name, largest in ((RULE, None), (TRUSTING, (np.inf, np.inf))):
            parts[name].append(pd.DataFrame(np.nan, hours, ls.LEVELS) if load is None else rule_at_noon(saved, load, hours, largest))
        info.append(pd.DataFrame({"local_day": day, "peak": saved["iso_forecast"].max(), "saved": pd.Timestamp(entry["made_at"]).tz_convert("UTC")}, index=hours))
    return pd.concat(info), {k: pd.concat(v) for k, v in parts.items()}, lost


def starts(days: list[pd.Timestamp], lines: dict) -> dict[str, int]:
    return pd.Series([lines[d][1]["starts_from"] for d in days]).value_counts().to_dict()


def measured(info: pd.DataFrame, f: dict[str, pd.DataFrame], load: pd.Series) -> tuple[dict, pd.DataFrame, pd.Series]:
    """Scores and cuts that decide nothing, the hourly losses, and each hour's day. Only hours that began after the noon forecast was
    saved, have a load, and are not left out by the 2027 test. The simple rule is scored on the hours it has."""
    y = load.reindex(info.index)
    hours = (y.notna() & ~ls.frozen(info.index)).to_numpy() & ct.after(info["saved"])
    y, day, peak, index = y[hours], info.loc[hours, "local_day"], info.loc[hours, "peak"], info.index[hours]
    q = {k: v[hours] for k, v in f.items()}
    losses = pd.DataFrame({k: ls.pinball(y.to_numpy(), v.to_numpy()) for k, v in q.items()}, index=index)
    miss = {k: np.abs(v.to_numpy()[:, ls.MIDDLE] - y.to_numpy()) for k, v in q.items()}
    has = {k: losses[k].notna().to_numpy() for k in losses}
    cut = lambda values, k, m: ls.gain(np.asarray(values[NOON])[m], np.asarray(values[k])[m], index[m]) if m.any() else None  # noqa: E731
    rows = {name: (day.dt.month.map(ce.SEASONS) == name).to_numpy() for name in dict.fromkeys(ce.SEASONS.values())}
    rows |= {name: (peak.ge(low) & peak.lt(high)).to_numpy() for name, (low, high) in ce.LEVELS.items()}
    cases = {name: cut(losses, MORNING, m) for name, m in rows.items()}
    out = {"days": int(day.nunique()), "hours": len(y), "scores": {k: ls.summary(y[has[k]], v[has[k]]) if has[k].any() else None for k, v in q.items()},
           "cuts with 95% intervals from resampled weeks": {f"against the {k}": {"range loss": cut(losses, k, has[k]), "mean error": cut(miss, k, has[k])} for k in (MORNING, RULE, TRUSTING)},
           "cut against the forecast of 06:00 by case": cases, "better in all cases": bool(all(v is not None and v[0] > 0 for v in cases.values()))}
    return out, losses, day


def judge(losses: pd.DataFrame, day: pd.Series, look: int, rule_days: int | None = None) -> dict:
    """The answers to A and B. ``rule_days`` is the number of days of the look's year on which the simple rule can be made: with fewer
    than 300, question B gets no answer."""
    has = losses[RULE].notna().to_numpy()  # without the days whose kept load file cannot be read
    a = c.passes(losses, day, NOON, MORNING, 0.0, look, TOGETHER)
    left = rule_days if rule_days is not None else (ENOUGH if has.any() else 0)
    if left < ENOUGH:
        b = {"holds": False, "answer": f"incomplete: {left} days in {2026 + look} on which the rule can be made, {ENOUGH} are needed"}
    else:
        b = c.passes(losses[has], day[has], NOON, RULE, 0.0, look, TOGETHER)
        b["answer"] = f"{'better than' if b['holds'] else 'not shown against'} the {RULE}"
    if a["holds"]:
        said = "better than the forecast of 06:00: the noon forecast stays"
    elif look == 2 or a["cut"] <= 0:
        said = ("no gain" if a["cut"] <= 0 else "not shown") + ": the noon forecast is dropped"
    else:
        said = "not shown, and the comparison runs on"
    return {"A": a, "B": b, "answer": said, "open": said.endswith("runs on")}


def counting(first: pd.Timestamp, last: pd.Timestamp, today_is: pd.Timestamp) -> tuple[list[pd.Timestamp], dict, dict, pd.DataFrame]:
    """The days from ``first`` to ``last`` that count for all four forecasts, the noon forecast's lines, what is left out and why, and the
    daily forecast's table of days."""
    others, _, left_out, table = ct.counting(first, last, today_is)
    lines, without = noon_days()
    recorded = {e["day"] for e in noon_run.ledger()}
    left_out |= {"noon forecasts that do not count": {d: why for d, why in without.items() if first <= pd.Timestamp(d) <= last},
                 "days without any noon forecast": sorted(f"{d:%Y-%m-%d}" for d in others if f"{d:%Y-%m-%d}" not in recorded)}
    return [d for d in others if d in lines], lines, left_out, table


def interim(today_is: pd.Timestamp) -> None:
    """January to April 2027 with the load as published now. It decides nothing and is not kept."""
    first, last, from_day = ce.INTERIM
    if today_is < from_day:
        raise SystemExit(f"Not before {from_day:%d %B %Y}. Until then no figure of 2027 is made or shown.")
    days, lines, left_out, table = counting(first, last, today_is)
    if ce.unread(table):
        raise SystemExit("GitHub's list of uploads cannot be read in full. Try again later.")
    if not days:
        raise SystemExit("No day counts for all four forecasts.")
    info, f, lost = forecasts(days, lines)
    load = c.without_stuck(live_report.actual_load(first - ct.DAY, last))
    out, _, _ = measured(info, f, load)
    print(f"INTERIM, {first:%d %B} to {last:%d %B %Y}: it decides nothing. {out['days']} days, {out['hours']} hours.")
    print(json.dumps(left_out | {LOST: lost, STARTS: starts(days, lines)} | {k: v for k, v in out.items() if k not in ("days", "hours")}, indent=1))


def result(look: int, today_is: pd.Timestamp) -> dict:
    """The comparison. Nothing is printed here."""
    last, begins, weeks = c.LOOKS[look]
    final = json.loads((bronze.ROOT / "data" / "audit" / "load_2027.json").read_text(encoding="utf-8"))
    days, lines, left_out, table = counting(c.START, last, today_is)
    public, problem = first_public()
    if (ce.unread(table) or problem) and today_is < begins + live_report.PATIENCE:
        raise SystemExit((problem or "GitHub's list of uploads cannot be read in full") + ". Try again later. After 30 days the lists saved on this computer decide, as for the final score.")
    main = table[(table["set"] == "main") & table["day"].between(live_report.TEST[0], max(last, live_report.TEST[1]))]
    good = sorted(main.loc[main["does not count"] == "", "day"])
    gone = sorted(set(main.loc[main["does not count"].isin(["file is missing", "file does not match"]), "day"]) - set(good))
    in_2027 = lambda some: [f"{d:%Y-%m-%d}" for d in some if d <= live_report.TEST[1]]  # noqa: E731
    load = c.scored_load(in_2027(good), in_2027(gone), final)
    if look == 2:
        if not any(d > last - pd.Timedelta(days=31) for d in good):
            raise SystemExit("The daily run ended before December 2028, so there is no second look.")
        if c.files_changed(main):
            raise SystemExit("The frozen files changed before the end of 2028, so there is no second look.")
        later = c.without_stuck(live_report.actual_load(pd.Timestamp("2027-12-01"), last))
        load = pd.concat([load, later[later.index > load.index.max()]])

    head = {"look": look, "made_on": f"{today_is:%Y-%m-%d}", "weeks_in_period": weeks}
    versions = {p: live.version(p) for p in ("numpy", "pandas", "scipy")} | {"python": live.platform.python_version()}
    short = lambda n: {"answer": f"incomplete: {n} days in {2026 + look}, {ENOUGH} are needed", "open": False}  # noqa: E731
    if not days:
        return head | short(0) | left_out | {"versions": versions}
    info, f, lost = forecasts(days, lines)
    out, losses, day = measured(info, f, load)
    this_year = int((pd.DatetimeIndex(day.unique()).year == 2026 + look).sum())
    rule_days = int((pd.DatetimeIndex(day[losses[RULE].notna().to_numpy()].unique()).year == 2026 + look).sum())
    said = short(this_year) if this_year < ENOUGH else judge(losses, day, look, rule_days)
    seen = ct.after(day.map(lambda d: public.get(lines[d][0])))
    apart = {"hours that began after their line was public": int(seen.sum()), "GitHub's list of pushes could not be read, so only the list saved here was used": bool(problem)}
    if seen.any():
        apart["cut against the forecast of 06:00 on those hours"] = ls.gain(losses[NOON].to_numpy()[seen], losses[MORNING].to_numpy()[seen], losses.index[seen])
    return head | said | apart | left_out | {LOST: lost, STARTS: starts(days, lines), "deciding nothing": out, "versions": versions}


def score(look: int) -> None:
    audit, today_is = bronze.ROOT / "data" / "audit", live.now().tz_localize(None).normalize()
    kept, first = audit / f"noon_{2026 + look}.json", audit / "noon_2027.json"
    if kept.exists():
        raise SystemExit(f"This was made on {json.loads(kept.read_text(encoding='utf-8'))['made_on']} and is made only once: see {kept.name} in data/audit.")
    if today_is < c.LOOKS[look][1] or not (audit / "load_2027.json").exists():
        raise SystemExit(f"Not before {c.LOOKS[look][1]:%d %B %Y}, and only after the final score of the 2027 test.")
    if look == 2 and not (first.exists() and json.loads(first.read_text(encoding="utf-8"))["open"]):
        raise SystemExit("The comparison ended at the first look, or that look was never made.")
    if noon_run.model_checksums() != MODEL:
        raise SystemExit("Nothing is made: the numbers of the simple rule are not the ones on the page.")
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    if live.code_checksums("main") != frozen["main"]:
        raise SystemExit("Nothing is made: the scoring code is not the frozen one.")
    made = result(look, today_is)
    made["code"] = {p: live.sha((HERE / p).read_bytes().replace(b"\r\n", b"\n")) for p in ("compare_noon.py", "compare_today.py", "compare_evening.py", "compare_2027.py", "live_report.py")}
    draft = kept.with_suffix(".part")
    draft.write_text(json.dumps(made, indent=1), encoding="utf-8", newline="\n")
    os.replace(draft, kept)  # nothing is seen before the result is on disk, or it could be made again
    print(kept.read_text(encoding="utf-8"))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = a.add_mutually_exclusive_group(required=True)
    what.add_argument("--interim", action="store_true")
    what.add_argument("--score", action="store_true")
    a.add_argument("--second", action="store_true")
    options = a.parse_args()
    if options.interim:
        interim(live.now().tz_localize(None).normalize())
    else:
        score(2 if options.second else 1)
