"""Look over every daily record: is each forecast there that is due, whole, and on GitHub? Ends with OK or PROBLEM and the reasons.

    python scripts/check_records.py

It looks at the daily, evening, same-day, noon, mix, combined and score records, and at the lists of published forecasts,
of the forecasts of record, of the lines of others and of the time-stamps:
- each record is whole, its lines hold together, and GitHub has the same lines
- the newest files are those that the lines name
- the forecasts that are due by now are saved, published and stamped, and days long over are scored
- the files that NYISO shows for only ten days have a copy here (gridcast/capture.py)
- the project folder holds main's code, unchanged

Lines of today's logs that name trouble are shown as notes: most of it is made good by a later run, and what is not shows above.
It reads only, apart from git fetch, and scores nothing. Ends with 0 for OK and 1 for PROBLEM. It says nothing about whether the
forecasts are any good, and cannot run on a computer that is off. A second alarm outside it watches for that (docs/amazon.md).
"""
import sys
from pathlib import Path
from typing import Callable, NamedTuple

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import operator_and_rule  # noqa: E402
import public_combined  # noqa: E402
import public_forecast  # noqa: E402
import time_stamps  # noqa: E402
from gridcast import capture, combined_run, evening_run, live, noon_run, today_run  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.upload import LEDGER, Git  # noqa: E402

DAY = pd.Timedelta(days=1)
NEWEST = 14  # lines whose files are read again each time
FIRST_SCORED = pd.Timestamp("2027-01-01")
NOTED = pd.Timedelta(hours=8)  # so long after its time to be public it must be noted which forecast is the one of record. The list may wait six hours for a file
UNCOPIED = 3  # days after which a file of NYISO's without a copy is told: nine tries have failed by then, and a week is left to act
TROUBLE = "FAILED", "UPLOAD", "SECOND COPY", "NOT PUBLISHED", "NO STAMP", "WARNING", "AT RISK"


class Record(NamedTuple):
    ledger: Path
    branch: str  # on GitHub
    name: str  # of the ledger there
    file: Callable[[dict], Path | None] | None = None  # the file that a line names, if it names one
    checksum: str = "forecast_sha256"  # the line's field with the file's checksum
    chained: bool = True  # each line holds the checksum of the one before
    due: tuple[tuple, ...] = ()  # (hour, days ahead, which): from this hour on the forecast for that day must be there
    which: str = "set"  # the line's field that tells several forecasts for one day apart


def of_record(e: dict) -> Path | None:
    """The published file of the forecast of record. A day without a forecast, or without its published file, names none."""
    home = {public_combined.BRANCH: public_combined.home, public_forecast.BRANCH: public_forecast.home}
    return home[e["branch"]]() / e["file"] if e["file"] else None


def records() -> dict[str, Record]:
    mix = bronze.ROOT / "data" / "mix"
    return {
        "daily": Record(live.OUT / "ledger.jsonl", "main", "forecasts/ledger.jsonl", lambda e: live.file_of(e["day"], e["set"]), due=tuple((hour, ahead, name) for hour, ahead in ((0, 0), (11, 1)) for name in live.SETS)),
        "mix": Record(mix / "ledger.jsonl", "mix-record", "ledger.jsonl", lambda e: mix / "forecasts" / f"{e['day']}.csv", due=((0, 0), (12, 1))),
        "evening": Record(evening_run.ledger_path(), "evening-record", "ledger.jsonl", lambda e: evening_run.file_of(e["day"]), due=((0, 0), (22, 1))),
        "same-day": Record(today_run.ledger_path(), "today-record", "ledger.jsonl", lambda e: today_run.file_of(e["day"]), due=((0, -1), (8, 0))),
        "noon": Record(noon_run.ledger_path(), "noon-record", "ledger.jsonl", lambda e: noon_run.file_of(e["day"]), due=((noon_run.TOO_LATE, 0),)),  # told once, that evening: a day it lacks stays without one
        "combined": Record(combined_run.ledger_path(), "combined-record", "ledger.jsonl", lambda e: combined_run.file_of(e["day"], e["made"]), which="made",
                           due=((0, 0, combined_run.TEN), (0, 0, combined_run.EVENING), (12, 1, combined_run.TEN), (22, 1, combined_run.EVENING), (8, 0, combined_run.SIX))),
        "score": Record(bronze.ROOT / "data" / "score" / "ledger.jsonl", "score-record", "ledger.jsonl"),
        "published forecasts": Record(public_forecast.ledger_path(), public_forecast.BRANCH, "ledger.jsonl", lambda e: public_forecast.home() / e["file"], "file_sha256"),
        "published combined": Record(public_combined.ledger_path(), public_combined.BRANCH, "ledger.jsonl", lambda e: public_combined.home() / e["file"], "file_sha256"),
        "forecasts of record": Record(public_combined.record_path(), public_combined.BRANCH, "record.jsonl", of_record, "file_sha256"),
        "lines of others": Record(operator_and_rule.ledger_path(), operator_and_rule.BRANCH, "ledger.jsonl", lambda e: operator_and_rule.home() / e["file"], "file_sha256"),
        "time-stamps": Record(time_stamps.index_path(), time_stamps.BRANCH, time_stamps.index_path().name, lambda e: time_stamps.home() / e["file"], "reply_sha256", chained=False),
    }


def broken_chain(lines: list[tuple[bytes, dict]]) -> list[str]:
    out = ["lines before the first were removed"] if lines and lines[0][1].get("previous_line_sha256") else []
    return out + [f"the line after {a[1].get('day')} does not fit it" for a, b in zip(lines, lines[1:]) if b[1].get("previous_line_sha256") != live.sha(a[0])]


def look_at(record: Record, git: Git, now: pd.Timestamp) -> list[str]:
    """What is wrong with one record."""
    lines = bronze.read_jsonl(record.ledger)
    out = broken_chain(lines) if record.chained else []
    here = record.ledger.read_bytes() if record.ledger.exists() else b""
    if len(lines) != len(here.splitlines()):
        out.append("a line cannot be read")
    if git.line("ls-remote", "--heads", "origin", f"refs/heads/{record.branch}"):
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "origin", f"+refs/heads/{record.branch}:refs/remotes/origin/{record.branch}")
        started = git.line("ls-tree", "--name-only", f"refs/remotes/origin/{record.branch}", record.name)  # a new branch has its page before its first line
        if (git("cat-file", "blob", f"refs/remotes/origin/{record.branch}:{record.name}") if started else b"") != here:
            out.append("GitHub does not have the same lines")
    elif here:
        out.append("GitHub does not have this record")
    if record.file is None:
        return out
    for _, e in lines[-NEWEST:]:
        path = record.file(e)
        if path is None:
            continue
        if not path.exists() or live.sha(path.read_bytes()) != e[record.checksum]:
            others = [x for _, x in lines if x is not e and record.file(x) == path]  # a save that was cut off is made again, with a line of its own
            if not (path.exists() and any(live.sha(path.read_bytes()) == x[record.checksum] for x in others)):
                out.append(f"{path.name} is {'not the one its line names' if path.exists() else 'missing'}")
    have = {(e["day"], e.get(record.which)) for _, e in lines}
    today = now.tz_localize(None).normalize()
    for hour, ahead, *which in record.due:
        day, name = f"{today + ahead * DAY:%Y-%m-%d}", which[0] if which else None
        if now.hour >= hour and (day, name) not in have:
            out.append(f"no {f'{name} ' if name else ''}forecast for {day}")
    return out


def not_published(now: pd.Timestamp) -> list[str]:
    out = [f"the forecast for {day}, made at {public_forecast.MADE[made][0]}, is not published" for day, made in public_forecast.waiting()]
    out += [f"the combined forecast of {made} for {day} is not published" for day, made in public_combined.waiting()]
    out += [f"it is not noted which forecast of {made} for {day} was the one of record" for day, made in public_combined.due(now - NOTED)]
    return out + ([f"the lines of others for {', '.join(waiting)} are not published"] if now.hour >= 7 and (waiting := operator_and_rule.waiting(now)) else [])


def scoring(now: pd.Timestamp) -> list[str]:
    """NYISO's load for a day is sometimes late, but not by a week."""
    due = now.tz_localize(None).normalize() - 8 * DAY
    have = [e["day"] for _, e in bronze.read_jsonl(records()["score"].ledger)]
    return [f"no score for {due:%Y-%m-%d} yet"] if due >= FIRST_SCORED and f"{due:%Y-%m-%d}" not in have else []


def stamping() -> list[str]:
    out = time_stamps.check()["stamps that cannot be read again"]
    have = {(s["line_sha256"], s["authority"]) for s in time_stamps.stamps()}
    line = time_stamps.newest("daily")
    return out + [f"the newest daily line has no stamp from {a}" for a in time_stamps.AUTHORITIES if line and (line[0], a) not in have]


def first_files(now: pd.Timestamp) -> list[str]:
    missing = capture.at_risk(lambda: now, UNCOPIED)
    return [f"no copy yet of {', '.join(missing)}. NYISO shows them for about {capture.ONLINE} days"] if missing else []


def code(git: Git) -> list[str]:
    changed = [line[3:] for line in git("status", "--porcelain", "--untracked-files=no").decode().splitlines()]
    changed = [name for name in changed if name != LEDGER]  # it has its lines before they are uploaded, and is compared with GitHub's above
    out = [f"changed here: {', '.join(changed)}"] if changed else []
    return out if git.line("rev-parse", "--abbrev-ref", "HEAD") == "main" else [*out, "the folder is not on the branch main"]


def notes(now: pd.Timestamp) -> list[str]:
    """Today's log lines that name trouble."""
    out = []
    for path in sorted((bronze.ROOT / "data").glob("*/run.log")):
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        out += [f"{path.parent.name}: {line[:300]}" for line in lines if line.startswith(f"{now:%Y-%m-%d}") and any(word in line for word in TROUBLE)]
    return out


def look_over(now: pd.Timestamp) -> list[str]:
    """Everything that is wrong. A check that fails itself is named and does not stop the others."""
    git = Git(bronze.ROOT)
    checks = {name: lambda r=record: look_at(r, git, now) for name, record in records().items()}
    checks |= {"published": lambda: not_published(now), "scores": lambda: scoring(now), "stamps": stamping, "NYISO's first files": lambda: first_files(now), "code": lambda: code(git)}
    out = []
    for name, check in checks.items():
        try:
            found = check()
        except Exception as exc:
            found = [f"could not be checked: {exc!r}"]
        out += [f"{name}: {text}" for text in found]
    return out


def main() -> int:
    now = live.now()
    problems, noted = look_over(now), notes(now)
    print(f"{now:%Y-%m-%d %H:%M} New York time: {'PROBLEM' if problems else 'OK'}")
    print("\n".join([*(f"- {text}" for text in problems), *(f"  note, {text}" for text in noted)]) or "every record is whole, up to date and on GitHub")
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
