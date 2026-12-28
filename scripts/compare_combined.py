"""The three questions of 2027 for Gridcast's forecasts of record: the combined ones, with the frozen model's where one of them was not in time.

The rule was fixed before the first day that counts: docs/combined_2027.md, "How it is judged".

    python scripts/compare_combined.py --interim           January to April 2027, from 1 May 2027: labelled interim, deciding and keeping nothing
    python scripts/compare_combined.py --score             once, from 1 March 2028, after the final score of the 2027 test (scripts/live_report.py --score)
    python scripts/compare_combined.py --score --second    once, from 1 March 2029, for the evening or the same-day forecast if its first look left it open
    ... --with-gaps                                        goes on although files of combined forecasts are lost, after the program has listed them

    10:00  against the stronger simple rule, 1 January to 31 December 2027
    21:00  against the forecast of 10:00, and against the simple rule made at 21:00
    06:00  against the evening forecast, and against the simple rule made at 06:00

Nothing is made again. The forecasts are read as they were saved, and gridcast/of_record.py says for each day and hour which of the two is the one of
record. Which days count follows from the frozen model's files, and the load, the hours left out, the opponents and the arithmetic are those of
live_report.py, compare_evening.py and compare_today.py, which answer the same questions for the frozen model's forecasts. The result is written to
data/audit/combined_2027.json (or 2028) before anything is shown.
"""
import argparse
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import compare_2027 as c  # noqa: E402
import compare_evening as ce  # noqa: E402
import compare_today as ct  # noqa: E402
import daily_score  # noqa: E402
import live_report  # noqa: E402
from gridcast import combined_run, live, of_record  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

DAY = pd.Timedelta(days=1)
TEN, EVENING, SIX = of_record.HOURS
RECORD, FROZEN, RULE = "Gridcast, forecast of record", "the frozen model", live_report.METHODS["main"]["strong_rule"]
LATER = {"evening": EVENING, "same-day": SIX}  # the two questions that can have a second look


# --- which forecast is the one of record ----------------------------------------


def choices(days: list[pd.Timestamp], made: str, seen: tuple, decided: bool = False) -> dict[pd.Timestamp, dict]:
    """The forecast of record for each day. Once it is ``decided`` that no more is waited for, a day that GitHub's lists cannot settle has the
    frozen model's."""
    out, lines = {}, bronze.read_jsonl(combined_run.ledger_path())
    for day in days:
        try:
            out[day] = of_record.choose(day, made, seen=seen, lines=lines)
        except of_record.NotKnownYet as exc:
            if not decided:
                raise SystemExit(f"{day:%Y-%m-%d}, {made}: {exc}. Try again later.") from None
            line = combined_run.frozen(day, made)[1]
            out[day] = {"day": f"{day:%Y-%m-%d}", "made": made, "model": of_record.FROZEN, "forecast_sha256": line["forecast_sha256"], "made_at": line.get("made_at"), "why": f"not settled: {exc}"}
    return out


def lost(first: pd.Timestamp, last: pd.Timestamp, public: dict[bytes, str]) -> dict[str, list[str]]:
    """The combined forecasts whose line was on GitHub in time, but whose file is gone or damaged here. The second copy may still have them."""
    out: dict[str, set[str]] = {}
    for line, e in bronze.read_jsonl(combined_run.ledger_path()):
        day, path = pd.Timestamp(e["day"]), combined_run.file_of(e["day"], e["made"])
        if first <= day <= last and line in public and pd.Timestamp(public[line]) < combined_run.too_late(day, e["made"]) and not (path.exists() and live.sha(path.read_bytes()) == e["forecast_sha256"]):
            out.setdefault(e["made"], set()).add(e["day"])
    return {made: sorted(days) for made, days in out.items()}


def levels(chosen: dict[pd.Timestamp, dict], index: pd.DatetimeIndex) -> pd.DataFrame:
    """The forecasts of record for exactly the hours of ``index``."""
    q = pd.concat([of_record.levels(choice) for choice in chosen.values()])
    if list(q.index) != list(index):
        raise ValueError("the forecasts of record have other hours than the frozen model's")
    return q


def stand_ins(chosen: dict[pd.Timestamp, dict]) -> dict:
    """The days on which the frozen model's forecast stood in: how many, by month, and why."""
    theirs = {day: choice for day, choice in chosen.items() if choice["model"] != of_record.COMBINED}
    months = pd.Series(1, index=pd.DatetimeIndex(list(theirs))).groupby(lambda d: f"{d:%Y-%m}").sum()
    return {"days": len(theirs), "by month": {m: int(n) for m, n in months.items()}, "why": {f"{day:%Y-%m-%d}": choice["why"] for day, choice in theirs.items()}}


def unlike_daily_score(chosen: dict[pd.Timestamp, dict]) -> list[str]:
    """The days on which the daily score, written the morning after, took the other forecast. It decides nothing here."""
    then = {e["day"]: e.get("record_sha256") for _, e in bronze.read_jsonl(daily_score.ledger_path())}
    return [f"{day:%Y-%m-%d}" for day, choice in chosen.items() if then.get(f"{day:%Y-%m-%d}") not in (None, choice["forecast_sha256"])]


# --- scores ---------------------------------------------------------------------


def beside(y: pd.Series, new: pd.DataFrame, old: pd.DataFrame, day: pd.Series, peak: pd.Series) -> dict | None:
    """The combined forecast against the frozen model's of the same hour, on days on which the combined one is the one of record. Decides nothing."""
    if not len(y):
        return None
    a, b = new.to_numpy(), old.to_numpy()
    loss = ls.pinball(y.to_numpy(), a), ls.pinball(y.to_numpy(), b)
    miss = np.abs(a[:, ls.MIDDLE] - y.to_numpy()), np.abs(b[:, ls.MIDDLE] - y.to_numpy())
    cut = lambda mask: ls.gain(loss[0][mask], loss[1][mask], y.index[mask]) if mask.any() else None  # noqa: E731
    cases = {name: cut((day.dt.month.map(ce.SEASONS) == name).to_numpy()) for name in dict.fromkeys(ce.SEASONS.values())}
    cases |= {name: cut((peak.ge(low) & peak.lt(high)).to_numpy()) for name, (low, high) in ce.LEVELS.items()}
    return {"days": int(day.nunique()), "hours": len(y), "scores": {RECORD: ls.summary(y, new), FROZEN: ls.summary(y, old)},
            "cut in range loss": cut(np.ones(len(y), dtype=bool)), "cut in mean error": ls.gain(*miss, y.index), "by case": cases}


def aside(info: pd.DataFrame, hours: pd.DatetimeIndex, load: pd.Series, new: pd.DataFrame, old: pd.DataFrame, chosen: dict) -> dict:
    """What is reported beside an answer and decides nothing."""
    mine = info.loc[hours, "local_day"].isin([d for d, choice in chosen.items() if choice["model"] == of_record.COMBINED]).to_numpy()
    rows = hours[mine]
    return {"days on which the frozen model's forecast stood in": stand_ins(chosen),
            "the combined forecast against the frozen model's": beside(load.reindex(rows), new.loc[rows], old.loc[rows], info.loc[rows, "local_day"], info.loc[rows, "peak"])}


def ten(days: list[pd.Timestamp], load: pd.Series, seen: tuple, decided: bool = False) -> dict:
    """The main question, as live_report.py answers it for the frozen model."""
    chosen = choices(days, TEN, seen, decided)
    f = pd.concat([pd.read_csv(live.file_of(f"{d:%Y-%m-%d}", "main"), index_col=0, parse_dates=True) for d in days])
    day = pd.Series(pd.to_datetime(f.index.tz_convert(live.EASTERN).strftime("%Y-%m-%d")), index=f.index)
    x = pd.DataFrame({"load": load.reindex(f.index), "iso": f["iso_forecast"], "local_day": day})
    tables = {label: c.quantiles(f, method) for method, label in live_report.METHODS["main"].items()} | {RECORD: levels(chosen, f.index)}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # means of slices without hours, which are dropped here
        result = ls.compare(x, tables, RULE)
    result = {part: t for part, t in result.items() if t[RECORD]["hours"]}
    if not result:
        return {"days": len(days), "answer": "no hour with a load"}
    s = result["all hours"][RECORD]
    said = "yes" if all(s[k][0] > 0 and s[k][1] > 0 for k in ("mae_gain", "pinball_gain")) else "not shown"
    if len(days) < live_report.ENOUGH:
        said = f"incomplete: {len(days)} days count, {live_report.ENOUGH} are needed"
    info = pd.DataFrame({"local_day": day, "peak": f["iso_forecast"].groupby(day).transform("max")})
    return {"days": len(days), "answer": said, "scores": result} | aside(info, x.index[ls.usable(x)], load, tables[RECORD], tables[live_report.METHODS["main"]["model"]], chosen)


def evening(first: pd.Timestamp, last: pd.Timestamp, load: pd.Series, seen: tuple, look: int, decided: bool = False) -> dict:
    """The two questions of docs/evening_forecast.md, with both of Gridcast's forecasts the ones of record."""
    days, lines, left_out, official, _ = ce.counting(first, last)
    if not days:
        return short(0, look) | left_out
    info, f, unmoved, lost = ce.forecasts(days, lines, official)
    chosen, before, old = choices(days, EVENING, seen, decided), choices(days, TEN, seen, decided), f[ce.EVENING]
    f |= {ce.EVENING: levels(chosen, info.index), ce.AVERAGE: levels(before, info.index)}
    out, losses, day = ce.measured(info, f, load)
    said = answered(ce.judge, losses, day, losses[ce.LATE], look)
    return said | left_out | {"days on which the simple rule of 21:00 could not be moved": len(unmoved), ce.LOST: lost, "deciding nothing": out} | aside(info, losses.index, load, f[ce.EVENING], old, chosen)


def same_day(first: pd.Timestamp, last: pd.Timestamp, load: pd.Series, seen: tuple, look: int, decided: bool = False) -> dict:
    """The two questions of docs/today_forecast.md. An hour counts only if it began after the forecast of record was saved."""
    days, lines, left_out, _ = ct.counting(first, last, live.now().tz_localize(None).normalize())
    if not days:
        return short(0, look) | left_out
    info, f, unmoved, lost = ct.forecasts(days, lines)
    chosen, before, old = choices(days, SIX, seen, decided), choices(days, EVENING, seen, decided), f[ct.TODAY]
    evenings = pd.concat([of_record.levels(choice) for choice in before.values()])
    f |= {ct.TODAY: levels(chosen, info.index), ct.EVENING: evenings.loc[info.index]}
    info["saved"] = info["local_day"].map({day: pd.Timestamp(choice["made_at"]).tz_convert("UTC") for day, choice in chosen.items()})
    out, losses, day = ct.measured(info, f, load)
    said = answered(ct.judge, losses, day, losses[ct.RULE], look)
    theirs = ct.first_public()[0]  # GitHub's times of the frozen model's lines; the combined ones carry theirs
    since = ct.after(day.map({d: pd.Timestamp(choice["public_at"]) if "public_at" in choice else theirs.get(lines[d][0]) for d, choice in chosen.items()}))
    said |= {"hours that began after the line of the forecast of record was public": int(since.sum()),
             "cut against the evening forecast on those hours": ls.gain(losses[ct.TODAY].to_numpy()[since], losses[ct.EVENING].to_numpy()[since], losses.index[since]) if since.any() else None}
    return said | left_out | {ct.NO_NIGHT: len(unmoved), ct.LOST: lost, "deciding nothing": out} | aside(info, losses.index, load, f[ct.TODAY], old, chosen)


def short(days: int, look: int) -> dict:
    return {"answer": f"incomplete: {days} days in {2026 + look}, {ce.ENOUGH} are needed", "open": False}


def answered(judge, losses: pd.DataFrame, day: pd.Series, rule: pd.Series, look: int) -> dict:
    """The answers, if enough days of the look's year have a scored hour."""
    of_year = lambda days: int((pd.DatetimeIndex(days.unique()).year == 2026 + look).sum())  # noqa: E731
    return short(of_year(day), look) if of_year(day) < ce.ENOUGH else judge(losses, day, look, of_year(day[rule.notna().to_numpy()]))


# --- commands -------------------------------------------------------------------


def counting(table: pd.DataFrame, first: pd.Timestamp, last: pd.Timestamp) -> list[pd.Timestamp]:
    main = table[(table["set"] == "main") & table["day"].between(first, last)]
    return sorted(set(main.loc[main["does not count"] == "", "day"]))


def interim(today: pd.Timestamp) -> None:
    """January to April 2027 with the load as published now. It decides nothing and is not kept."""
    first, last, from_day = ce.INTERIM
    if today < from_day:
        raise SystemExit(f"Not before {from_day:%d %B %Y}. Until then no figure of 2027 is made or shown, apart from the daily score.")
    table, seen = live_report.check(), of_record.uploads()
    if ce.unread(table) or seen[1]:
        raise SystemExit((seen[1] or "GitHub's list of uploads cannot be read in full") + ". Try again later.")
    days = counting(table, first, last)
    if not days:
        raise SystemExit("No day counts.")
    load = c.without_stuck(live_report.actual_load(first - DAY, last))
    made = {"10:00": ten(days, load, seen), "21:00": evening(first, last, load, seen, 1), "06:00": same_day(first, last, load, seen, 1)}
    print(f"INTERIM, {first:%d %B} to {last:%d %B %Y}: it decides nothing.")
    print(json.dumps({hour: {k: v for k, v in r.items() if k not in ("answer", "open")} for hour, r in made.items()}, indent=1))


def load_of(look: int, table: pd.DataFrame) -> pd.Series:
    """The load of the final score of 2027, and for a second look the load of 2028 behind it."""
    last = c.LOOKS[look][0]
    final = json.loads((bronze.ROOT / "data" / "audit" / "load_2027.json").read_text(encoding="utf-8"))
    main = table[(table["set"] == "main") & table["day"].between(live_report.TEST[0], max(last, live_report.TEST[1]))]
    good = set(main.loc[main["does not count"] == "", "day"])
    gone = set(main.loc[main["does not count"].isin(["file is missing", "file does not match"]), "day"]) - good
    in_2027 = lambda some: [f"{d:%Y-%m-%d}" for d in sorted(some) if d <= live_report.TEST[1]]  # noqa: E731
    load = c.scored_load(in_2027(good), in_2027(gone), final)
    if look == 1:
        return load
    if not any(d > last - pd.Timedelta(days=31) for d in good):
        raise SystemExit("The daily run ended before December 2028, so there is no second look.")
    if c.files_changed(main):
        raise SystemExit("The frozen files changed before the end of 2028, so there is no second look.")
    later = c.without_stuck(live_report.actual_load(pd.Timestamp("2027-12-01"), last))
    return pd.concat([load, later[later.index > load.index.max()]])


def result(look: int, today: pd.Timestamp, asked: list[str], with_gaps: bool = False) -> dict:
    """The answers. Nothing is printed here."""
    last, begins, weeks = c.LOOKS[look]
    table, (public, problem) = live_report.check(), of_record.uploads()
    decided = today >= begins + live_report.PATIENCE
    if (ce.unread(table) or problem) and not decided:
        raise SystemExit((problem or "GitHub's list of uploads cannot be read in full") + ". Try again later. After 30 days the lists saved with the record decide, as for the final score.")
    gaps = lost(c.START if look == 2 else live_report.TEST[0], max(last, live_report.TEST[1]), public)
    if gaps and not with_gaps:
        raise SystemExit("Nothing is written yet, and no loss was computed. The files of these combined forecasts are lost or damaged:\n" + json.dumps(gaps, indent=1)
                         + "\nBring back what can be brought back, from the second copy. If nothing more can, add --with-gaps: the frozen model's forecasts then stand in.")
    load, seen = load_of(look, table), (public, None)
    out = {"look": look, "combined forecasts whose files are lost": gaps, "made_on": f"{today:%Y-%m-%d}", "GitHub's list of uploads could not be read in full, so the lists saved with the record decided": bool(problem)}
    if look == 1:
        days = counting(table, *live_report.TEST)
        out["10:00"] = ten(days, load, seen, decided) if days else {"days": 0, "answer": f"incomplete: 0 days count, {live_report.ENOUGH} are needed"}
        out["10:00"]["days on which the daily score took the other forecast"] = unlike_daily_score(choices(days, TEN, seen, decided))
    for name, ask in (("evening", evening), ("same-day", same_day)):
        if name in asked:
            out[LATER[name]] = {"weeks_in_period": weeks} | ask(c.START, last, load, seen, look, decided)
    return out | {"versions": {p: live.version(p) for p in ("numpy", "pandas", "scipy")} | {"python": live.platform.python_version()}}


def score(look: int, with_gaps: bool = False) -> None:
    audit, today = bronze.ROOT / "data" / "audit", live.now().tz_localize(None).normalize()
    kept, first = audit / f"combined_{2026 + look}.json", audit / "combined_2027.json"
    if kept.exists():
        raise SystemExit(f"This was made on {json.loads(kept.read_text(encoding='utf-8'))['made_on']} and is made only once: see {kept.name} in data/audit.")
    if today < c.LOOKS[look][1] or not (audit / "load_2027.json").exists():
        raise SystemExit(f"Not before {c.LOOKS[look][1]:%d %B %Y}, and only after the final score of the 2027 test.")
    asked = list(LATER)
    if look == 2:
        told = json.loads(first.read_text(encoding="utf-8")) if first.exists() else {}
        asked = [name for name, hour in LATER.items() if told.get(hour, {}).get("open")]
        if not asked:
            raise SystemExit("Both comparisons ended at the first look, or that look was never made.")
    if problems := c.not_as_fixed():
        raise SystemExit("Nothing is made: " + "; ".join(problems))
    made = result(look, today, asked, with_gaps)
    scripts = [HERE / f"{name}.py" for name in ("compare_combined", "compare_today", "compare_evening", "compare_2027", "live_report")] + [Path(of_record.__file__), Path(combined_run.__file__)]
    made["code"] = {p.name: live.sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in scripts}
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
    a.add_argument("--with-gaps", action="store_true")
    options = a.parse_args()
    if options.interim:
        interim(live.now().tz_localize(None).normalize())
    else:
        score(2 if options.second else 1, options.with_gaps)
