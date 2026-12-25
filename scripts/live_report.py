"""How the daily forecasts are doing.

    python scripts/live_report.py            which days are saved, missed or do not count
    python scripts/live_report.py --score    errors so far, for days whose load is known

The rules are in forecasts/README.md, and this script applies them. From 1 March
2028 ``--score`` makes the final score, once, and keeps it in data/audit/load_2027.json.
"""
import argparse
import io
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import live  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402

DAY = pd.Timedelta(days=1)
TEST = pd.Timestamp("2027-01-01"), pd.Timestamp("2027-12-31")
INTERIM_END, FINAL = pd.Timestamp("2027-04-30"), pd.Timestamp("2028-03-01")
ENOUGH = 300  # counting days, or the result is incomplete
METHODS = {
    "main": {"iso": "ISO as published", "benchmark": "ISO, bias removed", "strong_rule": "ISO, stronger simple rule", "model": "FROZEN MODEL"},
    "filter": {"filter": "BAYESIAN FILTER"},
}


def ledger_only() -> bool:
    """True in a public copy, which has the ledger but none of the daily files."""
    return not any(live.OUT.glob("*.csv"))


def whole(text: bytes, day: str, methods: list[str]) -> bool:
    """Every hour of the local day once, and seven finite levels in rising order for every method."""
    try:
        f = pd.read_csv(io.BytesIO(text), index_col=0, parse_dates=True)
        start = pd.Timestamp(day).tz_localize(live.EASTERN)
        end = (pd.Timestamp(day) + DAY).tz_localize(live.EASTERN)
        hours = pd.date_range(start, end, freq="h", inclusive="left").tz_convert("UTC")
        q = [f[[f"{m}_q{round(level * 100):02d}" for level in ls.LEVELS]].to_numpy(dtype=float) for m in methods]
    except (KeyError, ValueError, TypeError):
        return False
    return list(f.index) == list(hours) and all(np.isfinite(a).all() and (np.diff(a, axis=1) >= 0).all() for a in q)


def check() -> pd.DataFrame:
    """One row per ledger line, with the reasons it does not count, if any.

    This finds damage and partial edits. It cannot find a full rewrite by the
    owner of the files: see "What the record does not prove" in forecasts/README.md.
    """
    records, rows, bare, seen = bronze.read_jsonl(live.OUT / "ledger.jsonl"), [], ledger_only(), set()
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    for i, (line, e) in enumerate(records):
        path, reasons = live.file_of(e["day"], e["set"]), []
        if bare:
            pass  # said once for the whole copy, not once a day
        elif not path.exists():
            reasons.append("file is missing")
        elif live.sha(path.read_bytes().replace(b"\r\n", b"\n")) != e["forecast_sha256"]:
            reasons.append("file does not match")
        elif not whole(path.read_bytes(), e["day"], list(METHODS.get(e["set"], e["methods"]))):
            reasons.append("file lacks hours, methods or levels")
        if (e["day"], e["set"]) in seen:
            reasons.append("recorded before")
        elif not reasons:  # a line that fits no file must not block a later one that does
            seen.add((e["day"], e["set"]))
        if i == 0 and e["previous_line_sha256"]:
            reasons.append("ledger lines before it were removed")
        if i + 1 < len(records) and records[i + 1][1]["previous_line_sha256"] != live.sha(line):
            reasons.append("this ledger line was changed, or lines after it were removed")
        code = {e["set"]: e.get("model_code_sha256"), "timing": e.get("timing_code_sha256")}  # the first practice lines lack these
        if not e["frozen_code"] or any(c and c != live.sha(json.dumps(frozen[s], sort_keys=True).encode()) for s, c in code.items()):
            reasons.append("made with changed code")
        if not all(code.values()) and pd.Timestamp(e["day"]) >= TEST[0]:
            reasons.append("no checksum of the code")
        if e["versions"] != frozen["versions"]:
            reasons.append("made with other package versions")
        if pd.Timestamp(e["made_at"]) >= pd.Timestamp(e["day"]).tz_localize(live.EASTERN):
            reasons.append("made after the day began")
        rows.append({"day": pd.Timestamp(e["day"]), "set": e["set"], "made_at": e["made_at"], "by_10am": e["by_10am"], "without": ", ".join(e["missing_inputs"]),
                     "does not count": "; ".join(reasons), "download_code": e.get("download_code_sha256", "")[:8], "versions": str(e["versions"])})
    return pd.DataFrame(rows)


def stuck(load: pd.Series) -> pd.Series:
    """Hours in a run of three or more identical values: the meter reading is frozen, not real."""
    run = (load != load.shift()).cumsum()
    return run.map(run.value_counts()) >= 3


def actual_load(first: pd.Timestamp, last: pd.Timestamp) -> pd.Series:
    """NYISO's load as published now, from freshly downloaded monthly files."""
    parts = [nyiso.parse_month("load", nyiso.fetch_month("load", m.strftime("%Y%m"), refresh=True)) for m in pd.period_range(first, last, freq="M")]
    load = pd.concat(parts)
    return load[load["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()


def tally(table: pd.DataFrame, sets: tuple[str, ...], today: pd.Timestamp) -> dict:
    """How many days of the test count for a question that needs ``sets``, so far and in June to August."""
    good = table[table["does not count"] == ""]
    have = good.groupby("day")["set"].agg(set)
    due = pd.date_range(TEST[0], min(TEST[1], today))
    counting = pd.DatetimeIndex([d for d in due if have.get(d, set()) >= set(sets)])
    summer = lambda days: int(days.month.isin([6, 7, 8]).sum())  # noqa: E731
    return {"days_due": len(due), "days_counting": len(counting), "days_not_counting": len(due) - len(counting),
            "june_to_august_not_counting": summer(due) - summer(counting), "enough_days": len(counting) >= ENOUGH}


def answer(result: dict, name: str, rival: str, days: dict) -> str:
    """What the rules allow to be said at the end about ``name`` against ``rival``."""
    if not days["enough_days"]:
        return f"incomplete: {days['days_counting']} days count, {ENOUGH} are needed"
    s = result[names_of()[rival]]["all hours"][names_of()[name]]
    return "yes" if all(s[k][0] > 0 and s[k][1] > 0 for k in ("mae_gain", "pinball_gain")) else "not shown"


def names_of() -> dict[str, str]:
    return {k: v for methods in METHODS.values() for k, v in methods.items()}


def score(good: pd.DataFrame, sets: tuple[str, ...], title: str, against: tuple[str, ...] = ("strong_rule",), load: pd.Series | None = None) -> dict:
    """Errors of every method, with its gains over each method named in ``against``. Slices without hours are left out."""
    have = good.groupby("day")["set"].agg(set)
    today = live.now().tz_localize(None).normalize()
    days = [d for d, s in have.items() if s >= set(sets) and d < today]
    if not days:
        print(f"\n{title}: no finished days")
        return {}
    f = pd.concat([pd.concat([pd.read_csv(live.file_of(f"{d:%Y-%m-%d}", s), index_col=0, parse_dates=True) for s in sets], axis=1) for d in days])
    f = f.loc[:, ~f.columns.duplicated()]
    load = actual_load(min(days), max(days)) if load is None else load
    load = load.where(~stuck(load)).reindex(f.index)
    x = pd.DataFrame({"load": load, "iso": f["iso_forecast"], "local_day": pd.to_datetime(f.index.tz_convert(live.EASTERN).strftime("%Y-%m-%d"))}, index=f.index)
    names = {k: v for s in sets for k, v in METHODS[s].items()}
    tables = {label: f[[f"{m}_q{round(q * 100):02d}" for q in ls.LEVELS]].set_axis(ls.LEVELS, axis=1) for m, label in names.items()}
    print(f"\n{title}: {len(days)} days, {min(days):%Y-%m-%d} to {max(days):%Y-%m-%d}; {int(np.isnan(load).sum())} hours without a usable load value left out")
    results = {}
    for rival in against:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # means of slices without hours, which are dropped here
            result = ls.compare(x, tables, names[rival])
        empty = [part for part, t in result.items() if not next(iter(t.values()))["hours"]]
        results[names[rival]] = {part: t for part, t in result.items() if part not in empty}
        print(f"\n  cuts against: {names[rival]}")
        ls.show(results[names[rival]])
    if empty:
        print(f"\n  no hours yet: {', '.join(empty)}")
    return results


def looks(test: pd.DataFrame, today: pd.Timestamp) -> list[tuple[str, pd.DataFrame]]:
    """What may be shown before the final score. Only the finished interim period may be quoted."""
    out = [("2027 TEST, INTERIM, 1 January to 30 April", test[test["day"] <= INTERIM_END])] if today > INTERIM_END else []
    if today != INTERIM_END + DAY:  # that day both would be the same
        out.append(("2027 SO FAR, not to be quoted before the final score", test))
    return out


def final_score(table: pd.DataFrame, today: pd.Timestamp) -> dict:
    """Both questions, answered as the rules say."""
    test = table[(table["does not count"] == "") & table["day"].between(*TEST)]
    out, load = {"scored_on": f"{today:%Y-%m-%d}"}, actual_load(*TEST)  # one download for both questions, before any answer is shown
    for question, sets, pairs in (("main", ("main",), [("model", "strong_rule")]),
                                  ("second", ("main", "filter"), [("filter", "strong_rule"), ("filter", "model")])):
        days = tally(table, sets, today)
        result = score(test, sets, f"2027 TEST, FINAL, {question} question", tuple(rival for _, rival in pairs), load)
        out[question] = days | {"answers": {f"{a} better than {b}": answer(result, a, b, days) for a, b in pairs}, "scores": result}
        for asked, said in out[question]["answers"].items():
            print(f"\n  {asked}? {said}")
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--score", action="store_true")
    args = a.parse_args()
    table, today = check(), live.now().tz_localize(None).normalize()
    if ledger_only():
        print("No daily files here, only the ledger: whether they match it cannot be checked. The public copy is like this; see forecasts/README.md.")
        if args.score:
            sys.exit("Scoring needs the daily files.")
    kept = bronze.ROOT / "data" / "audit" / "load_2027.json"
    if args.score and kept.exists():
        sys.exit(f"The final score was made on {json.loads(kept.read_text(encoding='utf-8'))['scored_on']} and is made only once: see {kept.name} in data/audit.")
    print(f"first forecast {table['day'].min():%Y-%m-%d}, latest {table['day'].max():%Y-%m-%d}")
    good = table[table["does not count"] == ""]
    for name in METHODS:
        mine = good[good["set"] == name]
        begun = mine["day"].min() if len(mine) else today + DAY
        missed = pd.date_range(begun, today).difference(pd.DatetimeIndex(mine["day"]))
        print(f"  {name:7s} {'in the ledger' if ledger_only() else 'counting'} {len(mine)}, missed {len(missed)}" + (f": {', '.join(f'{d:%Y-%m-%d}' for d in missed[-10:])}" if len(missed) else ""))
    print(f"  made by 10:00: {int(good['by_10am'].sum())} of {len(good)}. The others ran later that day with the same 10:00 cut-off for inputs")
    if today >= TEST[0]:
        for title, sets in (("main question", ("main",)), ("second question", ("main", "filter"))):
            t = tally(table, sets, today)
            print(f"  2027 {title}: {t['days_counting']} of {t['days_due']} days count{' if their files are sound' if ledger_only() else ''}, {t['days_not_counting']} do not ({t['june_to_august_not_counting']} of those in June to August)")
    odd = table[(table["does not count"] != "") | (table["without"] != "")]
    if len(odd):
        print(odd[["day", "set", "made_at", "without", "does not count"]].to_string(index=False))
    for column in ("download_code", "versions"):
        known = table[table[column] != ""]
        if known[column].nunique() > 1:
            print(f"{column} changed during the record:\n" + known.groupby(column)["day"].agg(["min", "max"]).to_string())
    last = bronze.read_jsonl(live.OUT / "ledger.jsonl")[-1][0]
    print(f"checksum of the newest ledger line (it dates the record only if someone else holds it before the day begins): {live.sha(last)}")
    if args.score:
        if today >= FINAL:
            kept.write_text(json.dumps(final_score(table, today), indent=1), encoding="utf-8", newline="\n")
            sys.exit()
        for label, days in looks(good[good["day"].between(*TEST)], today):
            score(days, ("main",), f"{label}, main question")
            score(days, ("main", "filter"), f"{label}, second question", ("strong_rule", "model"))
        score(good[good["day"] < TEST[0]], ("main",), "practice days")
