"""Publish the grid operator's forecast and the simple rule for days that are over: for the record page, apart from everything else.

    python scripts/operator_and_rule.py                    publish every saved day that has ended and is not published yet
    python scripts/operator_and_rule.py --copy-to FOLDER   also keep a second copy of data/others there
    python scripts/operator_and_rule.py --upload           also push the new files to the branch operator-and-rule of the git remote
    python scripts/operator_and_rule.py --show             which days would be published now, writing nothing
    python scripts/operator_and_rule.py --test-year 2026   write the same for every day of a finished test, from data/silver

A published day holds, for each hour, the middle forecast of NYISO for New York City as it stood in the saved forecast of 10:00
(`operator`) and the middle of the stronger simple rule built on it (`simple_rule`), in whole MW. These two columns are copied
out of the saved file and no other: no range, no other rule, nothing of the filter, no input and no load. A day is published
only after it has ended. Why these two are public, and since when, is in forecasts/README.md under "The operator's forecast and
the simple rule, drawn on the site".

- ``data/others/days/YYYY-MM-DD.json``      one day, written once
- ``data/others/others_by_hour_YYYY.json``  the days of a finished test, made afterwards
- ``data/others/ledger.jsonl``              one line for each published day, with its checksum; each line holds the checksum of the one before

It has its own folder, lock, log, ledger and branch, so that all of it can be taken away without touching anything else. It only
reads from the daily forecast, and nothing that makes or scores a forecast imports it. Messages go to data/others/run.log.
"""
import argparse
import json
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import public_forecast as pf  # noqa: E402
from gridcast import evening_run, live  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
COPIED = {"operator": "iso_q50", "simple_rule": "strong_rule_q50"}  # the name in a published file, and the only columns of a saved forecast that are ever copied
BRANCH = "operator-and-rule"
NOTE = b"""# Gridcast: the grid operator's forecast and the simple rule, for days that are over

This branch holds the two forecasts that Gridcast is compared with, for past days, so that the record page can draw them
beside Gridcast's own. Both are middle forecasts of New York City's hourly electricity use in whole MW.

- `operator` is the day-ahead forecast of the New York Independent System Operator (NYISO) for New York City, as it stood
  at 10:00 on the day before. It is NYISO's forecast, not Gridcast's. Source: NYISO, www.nyiso.com.
- `simple_rule` is that forecast with a correction from its own recent misses. It is the opponent in Gridcast's test.

`days/YYYY-MM-DD.json` holds one day and is written once, after the day has ended. `others_by_hour_2026.json` holds the days
of the test on 2026, made afterwards. `ledger.jsonl` lists each day's file with its checksum.

The branch stands apart from the rest of the repository, so that it can be removed by itself. What is tested, and how, is on
the main branch in `forecasts/README.md`.
"""


def home() -> Path:
    return bronze.ROOT / "data" / "others"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def published() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


def test_file(year: int) -> str:
    return f"others_by_hour_{year}.json"


def hours_of(index: pd.DatetimeIndex, values: dict[str, np.ndarray]) -> list[dict]:
    """For each hour its start in UTC, the hour of the day in New York and the two middle forecasts in whole MW."""
    if not len(index) or any(len(v) != len(index) or not np.isfinite(v).all() for v in values.values()):
        raise ValueError("a forecast is empty or has a gap")
    local = index.tz_convert(EASTERN)
    return [{"start": f"{start:%Y-%m-%dT%H:%M:%SZ}", "hour": int(hour)} | {name: int(round(float(v[i]))) for name, v in values.items()} for i, (start, hour) in enumerate(zip(index.tz_convert("UTC"), local.hour))]


def public(day: str, saved: pd.DataFrame, entry: dict) -> dict:
    """What is published of one saved forecast of 10:00: the two middle forecasts of ``COPIED`` for each hour, and nothing else in the file."""
    return {"day": day, "unit": "MW", "hours": hours_of(saved.index, {name: saved[column].to_numpy(dtype=float) for name, column in COPIED.items()}), "record_sha256": entry["forecast_sha256"]}


def text_of(day: dict) -> bytes:
    return (json.dumps(day, separators=(",", ":")) + "\n").encode()


def waiting(now: pd.Timestamp) -> list[str]:
    """The days with a saved forecast of 10:00 that have ended and are not published yet, oldest first."""
    have, today = {e["day"] for e in published()}, f"{now.tz_convert(EASTERN):%Y-%m-%d}"
    return sorted({e["day"] for e in live.ledger() if e.get("set") == "main" and e["day"] < today} - have)


def publish_all(clock=None) -> tuple[list[dict], list[str]]:
    """Write every saved day that has ended and is not published yet. Returns the new ledger lines and what went wrong. A day
    whose file is not the one its record names is left out, and trouble with one day does not stop the others."""
    clock = clock or live.now
    with evening_run.only_one_run(home()):
        new, problems = [], []
        for day in waiting(clock()):
            try:
                found = evening_run.saved_forecast(pd.Timestamp(day))
                if found is None:
                    problems.append(f"{day}: its file is not the one its record names")
                    continue
                text = text_of(public(day, *found))
                path = home() / "days" / f"{day}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                if not path.exists():  # a draft first, then the final name: a published file is never replaced
                    draft = path.with_suffix(".part")
                    draft.unlink(missing_ok=True)
                    live._write(draft, text)
                    live._name_once(draft, path)
                elif path.read_bytes() != text:
                    problems.append(f"{path.name} is here already with other content, and was left alone")
                    continue
                lines = bronze.read_jsonl(ledger_path())
                new.append({"day": day, "published_at": clock().isoformat(timespec="seconds"), "file": f"days/{path.name}", "file_sha256": live.sha(text), "record_sha256": found[1]["forecast_sha256"],
                            "code_sha256": live.sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")), "previous_line_sha256": live.sha(lines[-1][0]) if lines else None})
                bronze.append_jsonl(ledger_path(), new[-1])
            except (OSError, ValueError, KeyError) as exc:
                problems.append(f"{day}: {exc!r}"[:200])
        return new, problems


def test_year(year: int) -> dict:
    """The same two forecasts for every hour of a finished test, as scripts/load_check.py made them: NYISO's forecast as the
    test's inputs hold it, and the stronger simple rule fitted month by month on earlier days. The hours are those of the
    model's saved test forecasts. It refuses to go on unless its mean misses by day are those of data/audit/load_by_day_YEAR.json."""
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    x = x[x["local_day"] >= "2023-02-01"]  # as in load_check.py
    hours = pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet", columns=["q50"]).index
    values = {"operator": x.loc[hours, "iso"].to_numpy(dtype=float), "simple_rule": ls.rolling_forecast(ls.strong_iso, x, year).loc[hours].to_numpy(dtype=float)[:, ls.MIDDLE]}
    known = {d["day"]: d for d in json.loads((bronze.ROOT / "data" / "audit" / f"load_by_day_{year}.json").read_text(encoding="utf-8"))["days"]}
    load, local_day = x.loc[hours, "load"].to_numpy(dtype=float), x.loc[hours, "local_day"].dt.strftime("%Y-%m-%d").to_numpy()
    days = []
    for day in dict.fromkeys(local_day):
        here = local_day == day
        for name, v in values.items():  # the test is finished: these must be its forecasts, or they are others
            if known[day]["hours"] != int(here.sum()) or abs(float(np.abs(v[here] - load[here]).mean()) - known[day]["mean_miss_mw"][name]) > 0.006:
                raise SystemExit(f"{day}, {name}: not the hours or the mean miss of load_by_day_{year}.json")
        days.append({"day": day, "hours": hours_of(hours[here], {name: v[here] for name, v in values.items()})})
    note = (f"A test on past days: the two forecasts that the load model was compared with in its test of {year}, for each hour, made afterwards by the method of scripts/load_check.py. "
            "'operator' is NYISO's day-ahead forecast for New York City as it stood at 10:00 on the day before (source: NYISO, www.nyiso.com). 'simple_rule' is that forecast with a correction "
            "from its own recent misses. Middle forecasts in whole MW. 'start' is the start of the hour in UTC, 'hour' the hour of the day in New York. Made by scripts/operator_and_rule.py.")
    return {"note": note, "year": year, "unit": "MW", "days": days}


def written(test: dict) -> str:
    """One day on each line, as in data/audit/load_levels_YEAR.json."""
    head = json.dumps({k: v for k, v in test.items() if k != "days"}, ensure_ascii=False)[:-1]
    return head + ', "days": [\n' + ",\n".join(json.dumps(day, separators=(",", ":")) for day in test["days"]) + "\n]}\n"


def upload(root: Path | None = None, remote: str = "origin") -> str | None:
    """Push the new days, the longer ledger and the files of finished tests to their own branch. A published file is never replaced there."""
    once = tuple(sorted(path.name for path in home().glob("others_by_hour_*.json")))
    return pf.upload(root, remote, BRANCH, folder=home(), note=NOTE, once=once, what="days")


def log(text: str) -> None:
    home().mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (home() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload", action="store_true")
    a.add_argument("--show", action="store_true")
    a.add_argument("--test-year", type=int)
    options = a.parse_args(arguments)
    if options.show:
        print("\n".join(waiting(live.now())) or "every saved day that has ended is published")
        return 0
    if options.test_year:
        path = home() / test_file(options.test_year)
        if path.exists():
            print(f"{path.name} is here already and was left alone")
            return 1
        test = test_year(options.test_year)
        home().mkdir(parents=True, exist_ok=True)
        path.write_text(written(test), encoding="utf-8", newline="\n")
        print(f"{len(test['days'])} days, {sum(len(d['hours']) for d in test['days'])} hours, written to {path.relative_to(bronze.ROOT).as_posix()} ({path.stat().st_size:,} bytes)")
        return 0
    try:
        new, problems = publish_all()
        log(", ".join(f"published {e['day']}" for e in new) or "nothing new to publish")
        for problem in problems:
            log(f"NOT PUBLISHED: {problem}")
        made = True
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
    if options.upload:  # also when nothing new was published: an upload that failed earlier is made good here
        try:
            done = upload()
            if done:
                log(done)
        except Exception as exc:
            log(f"UPLOAD: {exc!r}")
    if options.copy_to:
        try:
            copied, trouble = evening_run.copy(options.copy_to, home())
            if copied:
                log(f"second copy in {options.copy_to}: {copied} file{'s' if copied > 1 else ''}")
        except Exception as exc:  # trouble with the copy never touches what is published
            trouble = [repr(exc)]
        for problem in trouble:
            log(f"SECOND COPY: {problem}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
