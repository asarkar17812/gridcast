"""The same-day forecast against the evening forecast, and against a simple rule made at the same hour.

The rule was fixed before the first day that counts: docs/today_forecast.md, "How it will be judged".

    python scripts/compare_today.py --interim         January to April 2027, from 1 May 2027: labelled interim, deciding and keeping nothing
    python scripts/compare_today.py --score           once, from 1 March 2028, after the final score of the 2027 test
    python scripts/compare_today.py --score --second  once, from 1 March 2029, if the first look left it open

The forecasts are read as they were saved, never made again, and only the hours that began after the same-day forecast was
saved are scored. Which days of the other two forecasts count, and which load they are scored with, is decided as in
scripts/compare_evening.py and scripts/compare_2027.py. The result is written to data/audit/today_2027.json (or 2028) before
anything is shown.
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
import live_report  # noqa: E402
import today_forecast  # noqa: E402
from gridcast import evening_run, evening_upload, live, today, today_run  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
# the model files that a forecast which counts was made with: the checksums on the page
MODEL = {"today.py": "af514af94a516ab37ec13f83f95cfba6c43b31746f1429af58531fef081f7091", "evening.py": "15093b45e77ab117ce9314e040a3f712aa412c0694e486017e770c4699affc32"}
TOGETHER, ENOUGH = 1.3, 300
TODAY, EVENING, RULE = "same-day forecast", "evening forecast", "simple rule of 06:00"
NO_NIGHT, LOST = "days on which the simple rule of 06:00 knew no hour of the night", "days left out of question B because the load file the run kept cannot be read"


# --- which same-day forecasts count -------------------------------------------


def today_days() -> tuple[dict[pd.Timestamp, tuple[bytes, dict]], dict[str, str]]:
    """For each day that counts, its ledger line, and for the other days in the ledger why they do not.

    A day's first line whose file is the one it names decides. It counts if it was made on the day itself, from 06:00 and
    before 10:00, with the model files of the page, and the line after it still fits it."""
    lines = bronze.read_jsonl(today_run.ledger_path())
    broken = {i for i, ((line, _), (_, after)) in enumerate(zip(lines, lines[1:])) if after["previous_line_sha256"] != live.sha(line)}
    good, bad, decided = {}, {}, set()
    for i, (line, e) in enumerate(lines):
        day, path = pd.Timestamp(e["day"]), today_run.file_of(e["day"])
        if day in decided:
            continue
        if not path.exists() or live.sha(path.read_bytes()) != e["forecast_sha256"]:
            bad[e["day"]] = "file does not match" if path.exists() else "file is missing"  # a later line may be the file's
            continue
        decided.add(day)
        made = pd.Timestamp(e["made_at"]).tz_convert(EASTERN)
        reason = ("ledger line was changed, or lines after it were removed" if i in broken else "made with other model files" if e.get("model_code_sha256") != MODEL else
                  "made on another day" if made.tz_localize(None).normalize() != day else "made before 06:00" if made.hour < today.MADE_AT else
                  "made from 10:00" if made.hour >= today_run.TOO_LATE else "")
        bad.pop(e["day"], None)
        if reason:
            bad[e["day"]] = reason
        else:
            good[day] = (line, e)
    return good, bad


def first_public() -> tuple[dict[bytes, pd.Timestamp], str | None]:
    """GitHub's own time of the first push to the branch ``today-record`` that held each ledger line, and what went wrong if
    GitHub could not be asked now. The list that each morning's run saved on this computer is always read as well."""
    seen, problem = evening_upload.first_seen(branch=today_forecast.BRANCH, place=today_run.home())
    return {line: pd.Timestamp(when) for line, when in seen.items()}, problem


# --- the simple rule made at 06:00 --------------------------------------------


def kept_load(sha: str) -> pd.Series | None:
    """New York City's hourly load in the file that the same-day run kept under this checksum."""
    for _, row in bronze.read_jsonl(today_run.home() / "manifest.jsonl"):
        path = bronze.ROOT / row["path"]
        if row["sha256"] == sha and row["key"].startswith("load/") and path.exists() and live.sha(path.read_bytes()) == sha:
            table = nyiso.parse_month("load", row)
            return table[table["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    return None


def night_miss(saved: pd.DataFrame, load: pd.Series | None) -> float | None:
    """The mean of load less NYISO's forecast over the hours of the day that start by 04:00, with the load of the file the run
    kept. None if no such hour is known: the rule's middle is then NYISO's forecast."""
    if load is None:
        return None
    night = saved.index[saved.index.tz_convert(EASTERN).hour <= today.LAST_KNOWN]
    miss = float((load.reindex(night) - saved.loc[night, "iso_forecast"]).mean())
    return miss if np.isfinite(miss) else None


# --- forecasts and scores -----------------------------------------------------


def names(prefix: str) -> list[str]:
    return [f"{prefix}_q{round(level * 100):02d}" for level in ls.LEVELS]


def forecasts(days: list[pd.Timestamp], lines: dict) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], list[str], list[str]]:
    """For the hours of the same-day forecasts of ``days``: the day, NYISO's forecast peak and when the forecast was saved; the
    three forecasts; the days on which the simple rule knew no hour of the night; and the days whose kept load file cannot be
    read any more. On those the rule is left empty: without the file it would stay at NYISO's forecast and be too easy to beat."""
    info, parts, unmoved, lost = [], {TODAY: [], EVENING: [], RULE: []}, [], []
    for day in days:
        text = f"{day:%Y-%m-%d}"
        saved = pd.read_csv(live.file_of(text, "main"), index_col=0, parse_dates=True)
        before = pd.read_csv(evening_run.file_of(text), index_col=0, parse_dates=True)
        made = pd.read_csv(today_run.file_of(text), index_col=0, parse_dates=True)
        hours, entry = made.index, lines[day][1]
        if list(before.index) != list(saved.index) or not hours.is_unique or not hours.isin(saved.index).all():
            raise ValueError(f"{text}: the forecasts have other hours")
        load = kept_load(entry["load_sha256"]) if "load_sha256" in entry else None
        gone = "load_sha256" in entry and load is None
        miss = night_miss(saved, load)
        if gone:
            lost.append(text)
        elif miss is None:
            unmoved.append(text)
        rule = c.quantiles(saved, "strong_rule").loc[hours]
        rule = rule.add(saved.loc[hours, "iso_forecast"] + (miss or 0.0) - rule.iloc[:, ls.MIDDLE], axis=0)
        parts[TODAY].append(made[names("today")].set_axis(ls.LEVELS, axis=1))
        parts[EVENING].append(before.loc[hours, names("evening")].set_axis(ls.LEVELS, axis=1))
        parts[RULE].append(rule * np.nan if gone else rule)
        info.append(pd.DataFrame({"local_day": day, "peak": saved["iso_forecast"].max(), "saved": pd.Timestamp(entry["made_at"]).tz_convert("UTC")}, index=hours))
    return pd.concat(info), {k: pd.concat(v) for k, v in parts.items()}, unmoved, lost


def after(moments: pd.Series) -> np.ndarray:
    """For each hour, did it begin after its moment? An hour without a moment did not."""
    return (pd.Series(moments.index, index=moments.index) > pd.to_datetime(moments, utc=True)).to_numpy()


def measured(info: pd.DataFrame, f: dict[str, pd.DataFrame], load: pd.Series) -> tuple[dict, pd.DataFrame, pd.Series]:
    """Scores and cuts that decide nothing, the hourly losses, and each hour's day. Only hours that began after the same-day
    forecast was saved, have a load, and are not left out by the 2027 test. The simple rule is scored on the hours it has."""
    y = load.reindex(info.index)
    hours = (y.notna() & ~ls.frozen(info.index)).to_numpy() & after(info["saved"])
    y, day, peak, index = y[hours], info.loc[hours, "local_day"], info.loc[hours, "peak"], info.index[hours]
    q = {k: v[hours] for k, v in f.items()}
    losses = pd.DataFrame({k: ls.pinball(y.to_numpy(), v.to_numpy()) for k, v in q.items()}, index=index)
    miss = {k: np.abs(v.to_numpy()[:, ls.MIDDLE] - y.to_numpy()) for k, v in q.items()}
    cut = lambda k, m: ls.gain(losses[TODAY].to_numpy()[m], losses[k].to_numpy()[m], index[m]) if m.any() else None  # noqa: E731
    error = lambda k, m: ls.gain(miss[TODAY][m], miss[k][m], index[m]) if m.any() else None  # noqa: E731
    every = np.ones(len(y), dtype=bool)
    has = {TODAY: every, EVENING: every, RULE: losses[RULE].notna().to_numpy()}
    cases = {name: cut(EVENING, (day.dt.month.map(ce.SEASONS) == name).to_numpy()) for name in dict.fromkeys(ce.SEASONS.values())}
    cases |= {name: cut(EVENING, (peak.ge(low) & peak.lt(high)).to_numpy()) for name, (low, high) in ce.LEVELS.items()}
    out = {"days": int(day.nunique()), "hours": len(y), "scores": {k: ls.summary(y[has[k]], v[has[k]]) if has[k].any() else None for k, v in q.items()},
           "cuts with 95% intervals from resampled weeks": {f"against the {k}": {"range loss": cut(k, has[k]), "mean error": error(k, has[k])} for k in (EVENING, RULE)},
           "cut against the evening forecast by case": cases, "better in all cases": bool(all(v is not None and v[0] > 0 for v in cases.values()))}
    return out, losses, day


def judge(losses: pd.DataFrame, day: pd.Series, look: int, rule_days: int | None = None) -> dict:
    """The answers to A and B. ``rule_days`` is the number of days of the look's year on which the simple rule of 06:00 can be
    made: with fewer than 300, question B gets no answer."""
    has = losses[RULE].notna().to_numpy()  # without the days whose kept load file cannot be read
    a = c.passes(losses, day, TODAY, EVENING, 0.0, look, TOGETHER)
    left = rule_days if rule_days is not None else (ENOUGH if has.any() else 0)
    if left < ENOUGH:
        b = {"holds": False, "answer": f"incomplete: {left} days in {2026 + look} on which the rule can be made, {ENOUGH} are needed"}
    else:
        b = c.passes(losses[has], day[has], TODAY, RULE, 0.0, look, TOGETHER)
        b["answer"] = "better than the simple rule made at the same hour" if b["holds"] else "not shown against the simple rule made at the same hour"
    if a["holds"]:
        said = "better than the evening forecast: the same-day forecast stays"
    elif look == 2 or a["cut"] <= 0:
        said = ("no gain" if a["cut"] <= 0 else "not shown") + ": the same-day forecast is dropped"
    else:
        said = "not shown, and the comparison runs on"
    return {"A": a, "B": b, "answer": said, "open": said.endswith("runs on")}


def counting(first: pd.Timestamp, last: pd.Timestamp, today_is: pd.Timestamp) -> tuple[list[pd.Timestamp], dict, dict, pd.DataFrame]:
    """The days from ``first`` to ``last`` that count for all three forecasts, the same-day lines, what is left out and why, and
    the daily forecast's table of days."""
    table = live_report.check()
    lines, without = today_days()
    main = table[(table["set"] == "main") & table["day"].between(first, last)]
    both = set(main.loc[main["does not count"] == "", "day"]) & set(ce.evening_days()[0])
    recorded = {e["day"] for e in today_run.ledger()}
    left_out = {"same-day forecasts that do not count": {d: why for d, why in without.items() if first <= pd.Timestamp(d) <= last},
                "days without any same-day forecast": sorted(f"{d:%Y-%m-%d}" for d in both if f"{d:%Y-%m-%d}" not in recorded),
                "days on which the forecast of 10:00 or the evening forecast does not count": int(len(pd.date_range(first, min(last, today_is - DAY))) - len(both))}
    return sorted(d for d in both if d in lines), lines, left_out, table


def interim(today_is: pd.Timestamp) -> None:
    """January to April 2027 with the load as published now. It decides nothing and is not kept."""
    first, last, from_day = ce.INTERIM
    if today_is < from_day:
        raise SystemExit(f"Not before {from_day:%d %B %Y}. Until then no figure of 2027 is made or shown.")
    days, lines, left_out, table = counting(first, last, today_is)
    if ce.unread(table):
        raise SystemExit("GitHub's list of uploads cannot be read in full. Try again later.")
    if not days:
        raise SystemExit("No day counts for all three forecasts.")
    info, f, unmoved, lost = forecasts(days, lines)
    load = c.without_stuck(live_report.actual_load(first - DAY, last))
    out, _, _ = measured(info, f, load)
    print(f"INTERIM, {first:%d %B} to {last:%d %B %Y}: it decides nothing. {out['days']} days, {out['hours']} hours.")
    print(json.dumps(left_out | {NO_NIGHT: len(unmoved), LOST: lost} | {k: v for k, v in out.items() if k not in ("days", "hours")}, indent=1))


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
    info, f, unmoved, lost = forecasts(days, lines)
    out, losses, day = measured(info, f, load)
    this_year = int((pd.DatetimeIndex(day.unique()).year == 2026 + look).sum())
    rule_days = int((pd.DatetimeIndex(day[losses[RULE].notna().to_numpy()].unique()).year == 2026 + look).sum())
    said = short(this_year) if this_year < ENOUGH else judge(losses, day, look, rule_days)
    seen = after(day.map(lambda d: public.get(lines[d][0])))
    apart = {"hours that began after their line was public": int(seen.sum()), "GitHub's list of pushes could not be read, so only the list saved here was used": bool(problem)}
    if seen.any():
        apart["cut against the evening forecast on those hours"] = ls.gain(losses[TODAY].to_numpy()[seen], losses[EVENING].to_numpy()[seen], losses.index[seen])
    return head | said | apart | left_out | {NO_NIGHT: len(unmoved), LOST: lost, "deciding nothing": out, "versions": versions}


def score(look: int) -> None:
    audit, today_is = bronze.ROOT / "data" / "audit", live.now().tz_localize(None).normalize()
    kept, first = audit / f"today_{2026 + look}.json", audit / "today_2027.json"
    if kept.exists():
        raise SystemExit(f"This was made on {json.loads(kept.read_text(encoding='utf-8'))['made_on']} and is made only once: see {kept.name} in data/audit.")
    if today_is < c.LOOKS[look][1] or not (audit / "load_2027.json").exists():
        raise SystemExit(f"Not before {c.LOOKS[look][1]:%d %B %Y}, and only after the final score of the 2027 test.")
    if look == 2 and not (first.exists() and json.loads(first.read_text(encoding="utf-8"))["open"]):
        raise SystemExit("The comparison ended at the first look, or that look was never made.")
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    if live.code_checksums("main") != frozen["main"]:
        raise SystemExit("Nothing is made: the scoring code is not the frozen one.")
    made = result(look, today_is)
    made["code"] = {p.name: live.sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in (HERE / "compare_today.py", HERE / "compare_evening.py", HERE / "compare_2027.py", HERE / "live_report.py")}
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
