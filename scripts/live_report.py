"""How the daily forecasts are doing.

    python scripts/live_report.py            which days are saved, missed or do not count
    python scripts/live_report.py --score    errors so far, for days whose load is known

The rules are in forecasts/README.md.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import live  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402

DAY = pd.Timedelta(days=1)
TEST = pd.Timestamp("2027-01-01"), pd.Timestamp("2027-12-31")
METHODS = {
    "main": {"iso": "ISO as published", "benchmark": "ISO, bias removed", "strong_rule": "ISO, stronger simple rule", "model": "FROZEN MODEL"},
    "filter": {"filter": "BAYESIAN FILTER"},
}


def ledger_only() -> bool:
    """True in a public copy, which has the ledger but none of the daily files."""
    return not any(live.OUT.glob("*.csv"))


def check() -> pd.DataFrame:
    """One row per ledger line, with the reasons it does not count, if any.

    This finds damage and partial edits. It cannot find a full rewrite by the
    owner of the files: see "What the record does not prove" in forecasts/README.md.
    """
    records, rows, bare = bronze.read_jsonl(live.OUT / "ledger.jsonl"), [], ledger_only()
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    for i, (line, e) in enumerate(records):
        path, reasons = live.file_of(e["day"], e["set"]), []
        if bare:
            pass  # said once for the whole copy, not once a day
        elif not path.exists():
            reasons.append("file is missing")
        elif live.sha(path.read_bytes().replace(b"\r\n", b"\n")) != e["forecast_sha256"]:
            reasons.append("file does not match")
        if i + 1 < len(records) and records[i + 1][1]["previous_line_sha256"] != live.sha(line):
            reasons.append("this ledger line was changed, or lines after it were removed")
        code = e.get("model_code_sha256")  # the first practice line has none
        if not e["frozen_code"] or (code and code != live.sha(json.dumps(frozen[e["set"]], sort_keys=True).encode())):
            reasons.append("made with changed code")
        if not code and pd.Timestamp(e["day"]) >= TEST[0]:
            reasons.append("no checksum of the code")
        if pd.Timestamp(e["made_at"]) >= pd.Timestamp(e["day"]).tz_localize(live.EASTERN):
            reasons.append("made after the day began")
        rows.append({"day": pd.Timestamp(e["day"]), "set": e["set"], "made_at": e["made_at"], "without": ", ".join(e["missing_inputs"]),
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


def score(good: pd.DataFrame, sets: tuple[str, ...], title: str, against: tuple[str, ...] = ("strong_rule",)) -> None:
    """Errors of every method, with its gains over each method named in ``against``."""
    have = good.groupby("day")["set"].agg(set)
    today = live.now().tz_localize(None).normalize()
    days = [d for d, s in have.items() if s >= set(sets) and d < today]
    if not days:
        print(f"\n{title}: no finished days")
        return
    f = pd.concat([pd.concat([pd.read_csv(live.file_of(f"{d:%Y-%m-%d}", s), index_col=0, parse_dates=True) for s in sets], axis=1) for d in days])
    f = f.loc[:, ~f.columns.duplicated()]
    load = actual_load(min(days), max(days))
    load = load.where(~stuck(load)).reindex(f.index)
    x = pd.DataFrame({"load": load, "iso": f["iso_forecast"], "local_day": pd.to_datetime(f.index.tz_convert(live.EASTERN).strftime("%Y-%m-%d"))}, index=f.index)
    names = {k: v for s in sets for k, v in METHODS[s].items()}
    tables = {label: f[[f"{m}_q{round(q * 100):02d}" for q in ls.LEVELS]].set_axis(ls.LEVELS, axis=1) for m, label in names.items()}
    print(f"\n{title}: {len(days)} days, {min(days):%Y-%m-%d} to {max(days):%Y-%m-%d}; {int(np.isnan(load).sum())} hours without a usable load value left out")
    for rival in against:
        print(f"\n  cuts against: {names[rival]}")
        ls.show(ls.compare(x, tables, names[rival]))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--score", action="store_true")
    args = a.parse_args()
    table, today = check(), live.now().tz_localize(None).normalize()
    if ledger_only():
        print("No daily files here, only the ledger: whether they match it cannot be checked. The public copy is like this; see forecasts/README.md.")
        if args.score:
            sys.exit("Scoring needs the daily files.")
    print(f"first forecast {table['day'].min():%Y-%m-%d}, latest {table['day'].max():%Y-%m-%d}")
    good = table[table["does not count"] == ""]
    for name in METHODS:
        mine = good[good["set"] == name]
        begun = mine["day"].min() if len(mine) else today + DAY
        missed = pd.date_range(begun, today).difference(pd.DatetimeIndex(mine["day"]))
        print(f"  {name:7s} {'in the ledger' if ledger_only() else 'counting'} {len(mine)}, missed {len(missed)}" + (f": {', '.join(f'{d:%Y-%m-%d}' for d in missed[-10:])}" if len(missed) else ""))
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
        test = good[good["day"].between(*TEST)]
        label = "2027 TEST" if today > TEST[1] else "2027 TEST, INTERIM"
        score(test, ("main",), f"{label}, main question")
        score(test, ("main", "filter"), f"{label}, second question", ("strong_rule", "model"))
        score(good[good["day"] < TEST[0]], ("main",), "practice days")
