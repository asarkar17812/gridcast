"""How the daily forecasts are doing.

    python scripts/live_report.py            which days are saved, missed or do not count
    python scripts/live_report.py --score    errors so far, for days whose load is known

The rules are in forecasts/README.md, and this script applies them. It asks GitHub when
each ledger line was uploaded. From 1 March 2028 ``--score`` makes the final score, once,
and keeps it in data/audit/load_2027.json.
"""
import argparse
import contextlib
import io
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import arrival, live  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402

DAY = pd.Timedelta(days=1)
TEST = pd.Timestamp("2027-01-01"), pd.Timestamp("2027-12-31")
INTERIM_END, FINAL = pd.Timestamp("2027-04-30"), pd.Timestamp("2028-03-01")
ENOUGH = 300  # counting days, or the result is incomplete
PATIENCE = 30 * DAY  # how long the final score waits for uploads that cannot be read
UNKNOWN = "not known whether it was on GitHub in time"
SEASONS = {12: "Dec-Feb", 1: "Dec-Feb", 2: "Dec-Feb", 3: "Mar-May", 4: "Mar-May", 5: "Mar-May", 6: "Jun-Aug", 7: "Jun-Aug", 8: "Jun-Aug", 9: "Sep-Nov", 10: "Sep-Nov", 11: "Sep-Nov"}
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

    This finds damage and partial edits, and for days of the test a line that GitHub did not
    have in time. What it cannot find is in "What the record does not prove" in forecasts/README.md.
    """
    records, rows, bare, seen, github = bronze.read_jsonl(live.OUT / "ledger.jsonl"), [], ledger_only(), set(), arrival.Record()
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    for i, (line, e) in enumerate(records):
        path, reasons, begins = live.file_of(e["day"], e["set"]), [], pd.Timestamp(e["day"]).tz_localize(live.EASTERN)
        if bare:
            pass  # said once for the whole copy, not once a day
        elif not path.exists():
            reasons.append("file is missing")
        elif live.sha(path.read_bytes().replace(b"\r\n", b"\n")) != e["forecast_sha256"]:
            reasons.append("file does not match")
        elif not whole(path.read_bytes(), e["day"], list(METHODS.get(e["set"], e["methods"]))):
            reasons.append("file lacks hours, methods or levels")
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
        if pd.Timestamp(e["made_at"]) >= begins:
            reasons.append("made after the day began")
        in_time = github.before(line, begins)
        if not in_time and pd.Timestamp(e["day"]) >= TEST[0]:  # practice days are only counted below
            reasons.append("not on GitHub before the day began" if in_time is False else UNKNOWN)
        if (e["day"], e["set"]) in seen:
            reasons.append("recorded before")
        elif not reasons:  # a line that does not count must not block a later one that does
            seen.add((e["day"], e["set"]))
        rows.append({"day": pd.Timestamp(e["day"]), "set": e["set"], "made_at": e["made_at"], "by_10am": e["by_10am"], "without": ", ".join(e["missing_inputs"]),
                     "does not count": "; ".join(reasons), "on_github": bool(in_time), "only_saved": github.only_saved(line, begins),
                     "download_code": e.get("download_code_sha256", "")[:8], "versions": str(e["versions"]), "system": e.get("system", ""),
                     "unlike_lock": str(e["unlike_lock"]) if "unlike_lock" in e else "", "lock_file": e.get("lock_sha256", "")[:8]})
    out = pd.DataFrame(rows)
    out.attrs |= {"github": github.problem or "", "unreadable": len(github.unreadable), "lock": frozen["lock"][:8]}
    return out


def stuck(load: pd.Series) -> pd.Series:
    """Hours in a run of three or more identical values: the meter reading is frozen, not real."""
    run = (load != load.shift()).cumsum()
    return run.map(run.value_counts()) >= 3


def actual_load(first: pd.Timestamp, last: pd.Timestamp) -> pd.Series:
    """NYISO's load as published now, from freshly downloaded monthly files."""
    parts = [nyiso.parse_month("load", nyiso.fetch_month("load", m.strftime("%Y%m"), refresh=True)) for m in pd.period_range(first, last, freq="M")]
    load = pd.concat(parts)
    return load[load["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()


def counted(table: pd.DataFrame, sets: tuple[str, ...], today: pd.Timestamp) -> pd.Series:
    """For every day of the test so far: does it count for a question that needs ``sets``?"""
    have = table[table["does not count"] == ""].groupby("day")["set"].agg(set)
    due = pd.date_range(TEST[0], min(TEST[1], today))
    return pd.Series([have.get(d, set()) >= set(sets) for d in due], index=due, dtype=bool)


def expected_high(first: pd.Timestamp, last: pd.Timestamp) -> pd.Series:
    """The day's high as NYISO forecast it the day before, in degrees C, averaged over the three sites.
    NYISO's portal has it for missed days too; without the portal, the files on disk are used."""
    try:
        f = live._iso_weather(first - DAY, last - DAY)
    except requests.RequestException:
        f = live._iso_weather(first - DAY, last - DAY, offline=True)
    f = f[(f["kind"] == "forecast") & (f["date"] == f["file_date"] + DAY)]
    return f.groupby("date")["tmax"].mean()


def left_out(counts: pd.Series, load: pd.Series | None = None, high: pd.Series | None = None) -> dict[str, dict[str, list[int]]]:
    """Which kinds of day do not count: [days that do not, all days] by month and season and, where given,
    by the day's highest load and its expected high, in quarters of the days so far and for the top 5%."""
    days, out = counts.index, {}
    pair = lambda mask: [int((mask & ~counts).sum()), int(mask.sum())]  # noqa: E731
    for name, kind in (("month", days.strftime("%B")), ("season", days.month.map(SEASONS))):
        out[name] = {k: pair(pd.Series(kind == k, index=days)) for k in kind.unique()}
    peak = None if load is None else load.groupby(pd.to_datetime(load.index.tz_convert(live.EASTERN).strftime("%Y-%m-%d"))).max()
    for name, values in (("highest load of the day", peak), ("expected high temperature", high)):
        if values is None:
            continue
        rank = values.reindex(days).rank(method="first", pct=True)
        bands = {"lowest quarter": (0, 0.25), "second quarter": (0.25, 0.5), "third quarter": (0.5, 0.75), "highest quarter": (0.75, 1), "highest 5%": (0.95, 1)}
        out[name] = {k: pair((rank > a) & (rank <= b)) for k, (a, b) in bands.items()} | {"not known": pair(rank.isna())}
    return out


def show_left_out(kinds: dict[str, dict[str, list[int]]]) -> None:
    for name, table in kinds.items():
        print(f"    by {name}: " + ", ".join(f"{k} {a} of {b}" for k, (a, b) in table.items() if b))


def tally(table: pd.DataFrame, sets: tuple[str, ...], today: pd.Timestamp) -> dict:
    """How many days of the test count for a question that needs ``sets``, so far and in June to August."""
    counts = counted(table, sets, today)
    due, counting = counts.index, counts.index[counts]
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
    load, high = actual_load(*TEST), expected_high(*TEST)  # one download for both questions, before any answer is shown
    out = {"scored_on": f"{today:%Y-%m-%d}", "days_dated_only_by_the_saved_list": int(test.loc[test["only_saved"], "day"].nunique())}
    for question, sets, pairs in (("main", ("main",), [("model", "strong_rule")]),
                                  ("second", ("main", "filter"), [("filter", "strong_rule"), ("filter", "model")])):
        days = tally(table, sets, today)
        result = score(test, sets, f"2027 TEST, FINAL, {question} question", tuple(rival for _, rival in pairs), load)
        kinds = left_out(counted(table, sets, today), load, high)
        print("\n  days that do not count")
        show_left_out(kinds)
        out[question] = days | {"left_out": kinds, "answers": {f"{a} better than {b}": answer(result, a, b, days) for a, b in pairs}, "scores": result}
        for asked, said in out[question]["answers"].items():
            print(f"\n  {asked}? {said}")
    return out


def main(arguments: list[str] | None = None) -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--score", action="store_true")
    args = a.parse_args(arguments)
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
        begun = table.loc[table["set"] == name, "day"].min() if (table["set"] == name).any() else today + DAY
        missed = pd.date_range(begun, today).difference(pd.DatetimeIndex(mine["day"]))
        print(f"  {name:7s} counting {len(mine)}{' if their files are sound' if ledger_only() else ''}, missed or not counting {len(missed)}" + (f": {', '.join(f'{d:%Y-%m-%d}' for d in missed[-10:])}" if len(missed) else ""))
    print(f"  made by 10:00: {int(good['by_10am'].sum())} of {len(good)}. The others ran later that day with the same 10:00 cut-off for inputs")
    print(f"  on GitHub before the day began: {int(table['on_github'].sum())} of {len(table)} ledger lines")
    if table["only_saved"].any():
        print(f"  {int(table['only_saved'].sum())} of those only by the list saved on this computer: GitHub does not show it now")
    if table.attrs["github"]:
        print(f"  {table.attrs['github']}")
    if table.attrs["unreadable"]:
        print(f"  {table.attrs['unreadable']} uploads brought commits that are not here: run git fetch, or git fetch origin <commit> for one that a forced upload replaced")
    if (table["lock_file"].replace("", table.attrs["lock"]) != table.attrs["lock"]).any():
        print("  some forecasts were made with another package list than the one in frozen.json. That is allowed, and only reported")
    if today >= TEST[0]:
        for title, sets in (("main question", ("main",)), ("second question", ("main", "filter"))):
            t = tally(table, sets, today)
            print(f"  2027 {title}: {t['days_counting']} of {t['days_due']} days count{' if their files are sound' if ledger_only() else ''}, {t['days_not_counting']} do not ({t['june_to_august_not_counting']} of those in June to August)")
            if t["days_not_counting"]:
                show_left_out(left_out(counted(table, sets, today)))
    odd = table[(table["does not count"] != "") | (table["without"] != "")]
    if len(odd):
        print(odd[["day", "set", "made_at", "without", "does not count"]].to_string(index=False))
    for column in ("download_code", "versions", "system", "unlike_lock", "lock_file"):
        known = table[table[column] != ""]
        if known[column].nunique() > 1:
            print(f"{column} changed during the record:\n" + known.groupby(column)["day"].agg(["min", "max"]).to_string())
    last = bronze.read_jsonl(live.OUT / "ledger.jsonl")[-1][0]
    print(f"checksum of the newest ledger line (it dates the record only if someone else holds it before the day begins): {live.sha(last)}")
    if args.score:
        if today >= FINAL:
            if (table["does not count"].str.contains(UNKNOWN).any() or table.attrs["github"]) and today < FINAL + PATIENCE:
                sys.exit(f"The final score is made once. Until {FINAL + PATIENCE:%Y-%m-%d} it waits for uploads that cannot be read; then the list saved here decides.")
            frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
            versions = {p: live.version(p) for p in ("numpy", "pandas", "scipy", "lightgbm")} | {"python": live.platform.python_version()}
            if any(live.code_checksums(s) != frozen[s] for s in ("main", "timing")) or versions != frozen["versions"]:
                sys.exit("The scoring code or the packages are not the frozen ones, so no final score is made.")
            shown = io.StringIO()
            with contextlib.redirect_stdout(shown):  # nothing is seen before the result is on disk, or it could be made again
                result = final_score(table, today) | {"code": {f: live.sha((Path(__file__).resolve().parents[1] / f).read_bytes().replace(b"\r\n", b"\n"))
                                                               for f in ("scripts/live_report.py", "src/gridcast/arrival.py", "src/gridcast/load_score.py")}, "versions": versions}
            draft = kept.with_suffix(".part")
            draft.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
            os.replace(draft, kept)
            print(shown.getvalue())
            sys.exit()
        for label, days in looks(good[good["day"].between(*TEST)], today):
            score(days, ("main",), f"{label}, main question")
            score(days, ("main", "filter"), f"{label}, second question", ("strong_rule", "model"))
        score(good[good["day"] < TEST[0]], ("main",), "practice days")


if __name__ == "__main__":
    main()
