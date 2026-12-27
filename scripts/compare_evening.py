"""The evening forecast against the forecast of 10:00, and against a simple rule made at the same hour.

The rule was fixed before the first day that counts: docs/evening_forecast.md, "How it will be judged".

    python scripts/compare_evening.py --interim         January to April 2027, from 1 May 2027: labelled interim, deciding and keeping nothing
    python scripts/compare_evening.py --score           once, from 1 March 2028, after the final score of the 2027 test
    python scripts/compare_evening.py --score --second  once, from 1 March 2029, if the first look left it open

The evening forecasts are read as they were saved, never made again. Which days of the daily forecast count, and which load
they are scored with, is decided as in scripts/compare_2027.py. The result is written to data/audit/evening_2027.json (or
2028) before anything is shown.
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
import live_report  # noqa: E402
from gridcast import evening, evening_run, evening_upload, live  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
# the model files that a forecast which counts was made with: the checksums on the page
MODEL = {"evening_gains.py": "b620f8004aee3dd568d6a57ab2055a2b1e226f99d1f83fc057fbb5607e0a0507", "evening_gains.json": "d888a406e7e8fd9ee846bcd1e0c74a5b66ee4a7b84c0eb7e51a58481ba1c71e5", "evening.py": "15093b45e77ab117ce9314e040a3f712aa412c0694e486017e770c4699affc32", "rain_snow_sun.py": "97d6e35b5e87990e5feaf0c010dd0cc8555390be8c62538419376c60021df2e8", "mild_day.py": "9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778"}
TOGETHER, ENOUGH = 1.3, 300
INTERIM = pd.Timestamp("2027-01-01"), pd.Timestamp("2027-04-30"), pd.Timestamp("2027-05-01")  # first day, last day, first day it may be quoted
EVENING, AVERAGE, LATE, EARLY = "evening forecast", "forecast of 10:00", "simple rule of 21:00", "simple rule of 10:00"
LOST = "days left out of question B because a file the evening run read cannot be read"
SEASONS = {12: "December to February", 1: "December to February", 2: "December to February", 3: "March to May", 4: "March to May", 5: "March to May",
           6: "June to August", 7: "June to August", 8: "June to August", 9: "September to November", 10: "September to November", 11: "September to November"}
LEVELS = {"peak below 7,000 MW": (0, 7000), "7,000 to 8,000 MW": (7000, 8000), "8,000 to 9,000 MW": (8000, 9000), "9,000 MW or more": (9000, np.inf)}


# --- which evening forecasts count --------------------------------------------


def evening_days() -> tuple[dict[pd.Timestamp, tuple[bytes, dict]], dict[str, str]]:
    """For each day that counts, its ledger line, and for the other days in the ledger why they do not.

    A day's first line whose file is the one it names decides. It counts if it was made from 21:00 on the day before and
    before the day began, with the model files of the page, and the line after it still fits it."""
    lines = bronze.read_jsonl(evening_run.ledger_path())
    broken = {i for i, ((line, _), (_, after)) in enumerate(zip(lines, lines[1:])) if after["previous_line_sha256"] != live.sha(line)}
    good, bad, decided = {}, {}, set()
    for i, (line, e) in enumerate(lines):
        day, path = pd.Timestamp(e["day"]), evening_run.file_of(e["day"])
        if day in decided:
            continue
        if not path.exists() or live.sha(path.read_bytes()) != e["forecast_sha256"]:
            bad[e["day"]] = "file does not match" if path.exists() else "file is missing"  # a later line may be the file's
            continue
        decided.add(day)
        begins, made = day.tz_localize(EASTERN), pd.Timestamp(e["made_at"])
        reason = ("ledger line was changed, or lines after it were removed" if i in broken else "made with other model files" if e.get("model_code_sha256") != MODEL else
                  "made before 21:00" if made < begins - pd.Timedelta(hours=24 - evening.MADE_AT) else "made after the day began" if made >= begins else "")
        bad.pop(e["day"], None)
        if reason:
            bad[e["day"]] = reason
        else:
            good[day] = (line, e)
    return good, bad


def first_public() -> tuple[dict[bytes, pd.Timestamp], str | None]:
    """GitHub's own time of the first push to the branch ``evening-record`` that held each ledger line, and what went wrong
    if GitHub could not be asked now. The list that each evening's run saved on this computer is always read as well."""
    seen, problem = evening_upload.first_seen()
    return {line: pd.Timestamp(when) for line, when in seen.items()}, problem


# --- the simple rule made at 21:00 --------------------------------------------


def kept_load(sha: str) -> pd.Series | None:
    """New York City's hourly load in the file that the evening run kept under this checksum."""
    for _, row in bronze.read_jsonl(evening_run.home() / "manifest.jsonl"):
        path = bronze.ROOT / row["path"]
        if row["sha256"] == sha and row["key"].startswith("load/") and path.exists() and live.sha(path.read_bytes()) == sha:
            table = nyiso.parse_month("load", row)
            return table[table["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    return None


def morning_miss(x: pd.DataFrame | None) -> float:
    """The morning's miss that the simple rule used at 10:00, from tomorrow's saved inputs."""
    return float(x["miss_morning"].iloc[0]) if x is not None and "miss_morning" in x and len(x) else float("nan")


def read_again(day: pd.Timestamp, entry: dict, official: dict) -> tuple:
    """What the simple rule of 21:00 is made from, as it can be read now: today's saved forecast of 10:00, the load file the
    evening run kept, and tomorrow's saved inputs. Each is None if it is not there."""
    return evening_run.saved_forecast(day - DAY), kept_load(entry["load_sha256"]) if "load_sha256" in entry else None, evening_run.saved_inputs(day, official)


def rule_shift(day: pd.Timestamp, entry: dict, official: dict, read: tuple | None = None) -> float | None:
    """By how many MW the simple rule moves at 21:00: a quarter of NYISO's mean miss today, over the hours that start from
    00:00 to 19:00, less the morning's miss it used at 10:00. None if either is missing: the rule then stays as it was."""
    before, load, x = read or read_again(day, entry, official)
    if before is None or load is None:
        return None
    hours = before[0].index
    miss = (load.reindex(hours) - before[0]["iso_forecast"])[hours.tz_convert(EASTERN).hour <= evening.LAST_HOUR]
    t, e = float(miss.mean()), morning_miss(x)
    return 0.25 * (t - e) if np.isfinite(t) and np.isfinite(e) else None


def lost_file(day: pd.Timestamp, entry: dict, official: dict, read: tuple | None = None) -> bool:
    """Did the evening run have a load file, and can that file, tomorrow's saved inputs or today's forecast of 10:00 not be
    read any more? The simple rule of 21:00 could then not be made as it would have been."""
    before, load, x = read or read_again(day, entry, official)
    return "load_sha256" in entry and (load is None or x is None or before is None)  # a run without a load file left the rule as it was at 10:00


# --- forecasts and scores -----------------------------------------------------


def forecasts(days: list[pd.Timestamp], lines: dict, official: dict) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], list[str], list[str]]:
    """For the hours of ``days``: the day and NYISO's forecast peak, the four forecasts, the days on which the simple rule
    could not be moved at 21:00, and the days on which a file it needs cannot be read any more. On those the rule of 21:00 is
    left empty: unmoved it would be too easy to beat."""
    info, parts, unmoved, lost = [], {EVENING: [], AVERAGE: [], LATE: [], EARLY: []}, [], []
    for day in days:
        saved = pd.read_csv(live.file_of(f"{day:%Y-%m-%d}", "main"), index_col=0, parse_dates=True)
        made = pd.read_csv(evening_run.file_of(f"{day:%Y-%m-%d}"), index_col=0, parse_dates=True)
        if list(made.index) != list(saved.index):
            raise ValueError(f"{day:%Y-%m-%d}: the two forecasts have other hours")
        early = c.quantiles(saved, "strong_rule")
        parts[EVENING].append(made[[f"evening_q{round(level * 100):02d}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1))
        parts[AVERAGE].append(c.quantiles(saved, "model"))
        parts[EARLY].append(early)
        read = read_again(day, lines[day][1], official[day])
        gone = lost_file(day, lines[day][1], official[day], read)
        shift = None if gone else rule_shift(day, lines[day][1], official[day], read)
        if gone:
            lost.append(f"{day:%Y-%m-%d}")
        elif shift is None:
            unmoved.append(f"{day:%Y-%m-%d}")
        parts[LATE].append(early * np.nan if gone else early + (shift or 0.0))
        info.append(pd.DataFrame({"local_day": day, "peak": saved["iso_forecast"].max()}, index=saved.index))
    return pd.concat(info), {k: pd.concat(v) for k, v in parts.items()}, unmoved, lost


def measured(info: pd.DataFrame, f: dict[str, pd.DataFrame], load: pd.Series) -> tuple[dict, pd.DataFrame, pd.Series]:
    """Scores and cuts that decide nothing, the hourly losses, and each hour's day. The simple rule of 21:00 is scored on the
    hours it has."""
    y = load.reindex(info.index)
    hours = (y.notna() & ~ls.frozen(info.index)).to_numpy()
    y, day, peak, index = y[hours], info.loc[hours, "local_day"], info.loc[hours, "peak"], info.index[hours]
    q = {k: v[hours] for k, v in f.items()}
    losses = pd.DataFrame({k: ls.pinball(y.to_numpy(), v.to_numpy()) for k, v in q.items()}, index=index)
    miss = {k: np.abs(v.to_numpy()[:, ls.MIDDLE] - y.to_numpy()) for k, v in q.items()}
    cut = lambda k, m: ls.gain(losses[EVENING].to_numpy()[m], losses[k].to_numpy()[m], index[m]) if m.any() else None  # noqa: E731
    error = lambda k, m: ls.gain(miss[EVENING][m], miss[k][m], index[m]) if m.any() else None  # noqa: E731
    every = np.ones(len(y), dtype=bool)
    has = {k: losses[k].notna().to_numpy() for k in q}  # all hours, but for the rule of 21:00 on days with a lost file
    cases = {name: cut(AVERAGE, (day.dt.month.map(SEASONS) == name).to_numpy()) for name in dict.fromkeys(SEASONS.values())}
    cases |= {name: cut(AVERAGE, (peak.ge(low) & peak.lt(high)).to_numpy()) for name, (low, high) in LEVELS.items()}
    out = {"days": int(day.nunique()), "hours": len(y), "scores": {k: ls.summary(y[has[k]], v[has[k]]) if has[k].any() else None for k, v in q.items()},
           "cuts with 95% intervals from resampled weeks": {f"against the {k}": {"range loss": cut(k, has[k]), "mean error": error(k, has[k])} for k in (AVERAGE, LATE, EARLY)},
           "cut against the forecast of 10:00 by case": cases, "better in all cases": bool(all(v is not None and v[0] > 0 for v in cases.values()))}
    return out, losses, day


def judge(losses: pd.DataFrame, day: pd.Series, look: int, rule_days: int | None = None) -> dict:
    """The answers to A and B. ``rule_days`` is the number of days of the look's year on which the simple rule of 21:00 can be
    made: with fewer than 300, question B gets no answer."""
    has = losses[LATE].notna().to_numpy()  # without the days on which a file the rule needs cannot be read
    a = c.passes(losses, day, EVENING, AVERAGE, 0.0, look, TOGETHER)
    left = rule_days if rule_days is not None else (ENOUGH if has.any() else 0)
    if left < ENOUGH:
        b = {"holds": False, "answer": f"incomplete: {left} days in {2026 + look} on which the rule can be made, {ENOUGH} are needed"}
    else:
        b = c.passes(losses[has], day[has], EVENING, LATE, 0.0, look, TOGETHER)
        b["answer"] = "better than the simple rule made at the same hour" if b["holds"] else "not shown against the simple rule made at the same hour"
    if a["holds"]:
        said = "better than the forecast of 10:00: the evening forecast stays"
    elif look == 2 or a["cut"] <= 0:
        said = ("no gain" if a["cut"] <= 0 else "not shown") + ": the evening forecast is dropped"
    else:
        said = "not shown, and the comparison runs on"
    return {"A": a, "B": b, "answer": said, "open": said.endswith("runs on")}


def counting(first: pd.Timestamp, last: pd.Timestamp) -> tuple[list[pd.Timestamp], dict, dict, dict, pd.DataFrame]:
    """The days from ``first`` to ``last`` that count for both forecasts, the evening lines, what is left out and why, the daily
    forecast's ledger lines, and the daily forecast's table of days."""
    table = live_report.check()
    lines, without = evening_days()
    main = table[(table["set"] == "main") & table["day"].between(first, last)]
    good = set(main.loc[main["does not count"] == "", "day"])
    official = {pd.Timestamp(e["day"]): e for e in live.ledger() if e["set"] == "main"}
    recorded = {e["day"] for e in evening_run.ledger()}
    left_out = {"evening forecasts that do not count": {d: why for d, why in without.items() if first <= pd.Timestamp(d) <= last},
                "days without any evening forecast": sorted(f"{d:%Y-%m-%d}" for d in good if f"{d:%Y-%m-%d}" not in recorded),
                "days of the daily forecast that do not count": int(len(pd.date_range(first, min(last, live.now().tz_localize(None).normalize() - DAY))) - len(good))}
    return sorted(d for d in good if d in lines), lines, left_out, official, table


def unread(table: pd.DataFrame) -> bool:
    """Could GitHub's list of the daily ledger's uploads not be read in full? Days would then drop out unseen."""
    return bool(table["does not count"].str.contains(live_report.UNKNOWN).any() or table.attrs["github"])


def interim(today: pd.Timestamp) -> None:
    """January to April 2027 with the load as published now. It decides nothing and is not kept."""
    first, last, from_day = INTERIM
    if today < from_day:
        raise SystemExit(f"Not before {from_day:%d %B %Y}. Until then no figure of 2027 is made or shown.")
    days, lines, left_out, official, table = counting(first, last)
    if unread(table):
        raise SystemExit("GitHub's list of uploads cannot be read in full. Try again later.")
    if not days:
        raise SystemExit("No day counts for both forecasts.")
    info, f, unmoved, lost = forecasts(days, lines, official)
    load = c.without_stuck(live_report.actual_load(first - DAY, last))
    out, _, _ = measured(info, f, load)
    print(f"INTERIM, {first:%d %B} to {last:%d %B %Y}: it decides nothing. {out['days']} days, {out['hours']} hours.")
    print(json.dumps(left_out | {"days on which the simple rule of 21:00 could not be moved": len(unmoved), LOST: lost} | {k: v for k, v in out.items() if k not in ("days", "hours")}, indent=1))


def result(look: int, today: pd.Timestamp) -> dict:
    """The comparison. Nothing is printed here."""
    last, begins, weeks = c.LOOKS[look]
    final = json.loads((bronze.ROOT / "data" / "audit" / "load_2027.json").read_text(encoding="utf-8"))
    days, lines, left_out, official, table = counting(c.START, last)
    public, problem = first_public()
    if (unread(table) or problem) and today < begins + live_report.PATIENCE:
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

    info, f, unmoved, lost = forecasts(days, lines, official)
    out, losses, day = measured(info, f, load)
    this_year = int((pd.DatetimeIndex(day.unique()).year == 2026 + look).sum())
    rule_days = int((pd.DatetimeIndex(day[losses[LATE].notna().to_numpy()].unique()).year == 2026 + look).sum())
    said = {"answer": f"incomplete: {this_year} days in {2026 + look}, {ENOUGH} are needed", "open": False} if this_year < ENOUGH else judge(losses, day, look, rule_days)
    before = [d for d in days if (when := public.get(lines[d][0])) is not None and when < d.tz_localize(EASTERN)]
    apart = {"days whose line was public before they began": len(before), "GitHub's list of pushes could not be read, so only the list saved here was used": bool(problem)}
    if before:
        k = day.isin(before).to_numpy()
        apart["cut against the forecast of 10:00 on those days"] = ls.gain(losses[EVENING].to_numpy()[k], losses[AVERAGE].to_numpy()[k], losses.index[k])
    versions = {p: live.version(p) for p in ("numpy", "pandas", "scipy")} | {"python": live.platform.python_version()}
    return ({"look": look, "made_on": f"{today:%Y-%m-%d}", "weeks_in_period": weeks} | said | apart | left_out
            | {"days on which the simple rule of 21:00 could not be moved": len(unmoved), LOST: lost, "deciding nothing": out, "versions": versions})


def score(look: int) -> None:
    audit, today = bronze.ROOT / "data" / "audit", live.now().tz_localize(None).normalize()
    kept, first = audit / f"evening_{2026 + look}.json", audit / "evening_2027.json"
    if kept.exists():
        raise SystemExit(f"This was made on {json.loads(kept.read_text(encoding='utf-8'))['made_on']} and is made only once: see {kept.name} in data/audit.")
    if today < c.LOOKS[look][1] or not (audit / "load_2027.json").exists():
        raise SystemExit(f"Not before {c.LOOKS[look][1]:%d %B %Y}, and only after the final score of the 2027 test.")
    if look == 2 and not (first.exists() and json.loads(first.read_text(encoding="utf-8"))["open"]):
        raise SystemExit("The comparison ended at the first look, or that look was never made.")
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    if live.code_checksums("main") != frozen["main"]:
        raise SystemExit("Nothing is made: the scoring code is not the frozen one.")
    made = result(look, today)
    made["code"] = {p.name: live.sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in (HERE / "compare_evening.py", HERE / "compare_2027.py", HERE / "live_report.py")}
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
