"""Is the next day's forecast on record, and would it count? Meant to run on another computer than the forecast.

    python scripts/evening_check.py                  the ledger of this checkout
    python scripts/evening_check.py --ledger FILE    another one, for example that of a shadow run

From 11:00 New York time tomorrow's forecast is due, before that today's. Ends with 0 if both sets are there
and nothing in the ledger speaks against them, otherwise with 1 and the reasons. The ledger does not show when a
line reached GitHub, nor what is in the forecast files. scripts/live_report.py checks both.

GitHub runs this every hour from late morning to evening (.github/workflows/evening_check.yml) and can send an e-mail if it
fails. A computer that is off, signed out or without a network cannot report that itself. It needs only Python.
"""
import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

FORECASTS = Path(__file__).resolve().parents[1] / "forecasts"
EASTERN = ZoneInfo("America/New_York")
TEST = "2027-01-01"
DUE = 11  # the runs of 9:30 and 10:30 are over, those in LATER are still to come
LATER = "13:00", "17:00", "21:00", "22:05", "22:50", "23:40"  # the daily run's later tries, as in docs/daily_run.md
SETS = {"main": "the frozen model, for the main question", "filter": "the Bayesian filter, for the second question"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def records(ledger: bytes) -> list[tuple[bytes, dict]]:
    out = []
    for line in ledger.splitlines():
        try:
            entry = json.loads(line.decode("utf-8-sig"))
        except ValueError:  # cut off by a crash
            continue
        out.append((line, entry))
    return out


def faults(lines: list[tuple[bytes, dict]], i: int, frozen: dict) -> list[str]:
    """Why a ledger line would not count, as far as the ledger shows it. scripts/live_report.py has all the rules."""
    line, e = lines[i]
    out = ["ledger lines before it were removed"] if i == 0 and e.get("previous_line_sha256") else []
    code = {e["set"]: e.get("model_code_sha256"), "timing": e.get("timing_code_sha256")}
    if not e.get("frozen_code") or any(c and c != sha(json.dumps(frozen[s], sort_keys=True).encode()) for s, c in code.items()):
        out.append("made with changed code")
    if not all(code.values()) and e["day"] >= TEST:  # the first practice lines lack them
        out.append("no checksum of the code")
    if e.get("versions") != frozen["versions"]:
        out.append("made with other package versions")
    if dt.datetime.fromisoformat(e["made_at"]) >= dt.datetime.combine(dt.date.fromisoformat(e["day"]), dt.time(), EASTERN):
        out.append("made after the day began")
    if i + 1 < len(lines) and lines[i + 1][1].get("previous_line_sha256") != sha(line):
        out.append("the line after it does not fit it")
    return out


def due(now: dt.datetime) -> dt.date:
    """GitHub may start a check hours late. After midnight it then asks for the day that has begun, not for the next."""
    now = now.astimezone(EASTERN)
    return now.date() + dt.timedelta(days=now.hour >= DUE)


def problems(ledger: bytes, frozen: dict, day: dt.date) -> list[str]:
    lines, out = records(ledger), []
    for name, what in SETS.items():
        mine = [faults(lines, i, frozen) for i, (_, e) in enumerate(lines) if e.get("day") == f"{day}" and e.get("set") == name]
        if not mine:
            out.append(f"no {name} forecast for {day} ({what})")
        elif all(mine):  # one good line is enough
            out.append(f"the {name} forecast for {day} would not count: {'; '.join(mine[-1])}")
    return out


MISSING = """There is time until midnight in New York. If the computer that makes the forecasts is off or nobody is signed in, switch it on
and sign in: it starts the missed run by itself about ten minutes later. {tries}
To see why it failed, open data\\live\\run.log there. To try again at once, run:
    .venv\\Scripts\\python.exe scripts\\forecast_tomorrow.py --upload-ledger"""
USELESS = """There is time until midnight in New York, but running the forecast again changes nothing while that day's file exists.
See "A forecast that would not count" in docs/daily_run.md."""


def tries(now: dt.datetime) -> str:
    left = [t for t in LATER if t > f"{now:%H:%M}"]
    return f"If it is on, it tries again at {', '.join(left)}." if left else "If it is on, its last try has begun or is over, so look now."


def main(arguments: list[str] | None = None, now: dt.datetime | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--ledger", type=Path, default=FORECASTS / "ledger.jsonl")
    options = a.parse_args(arguments)
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(EASTERN)
    day = due(now)
    found = problems(options.ledger.read_bytes(), json.loads((FORECASTS / "frozen.json").read_text(encoding="utf-8")), day)
    status = "PROBLEM" if found else "both on record"
    if not found and day <= now.date():
        status = "both in this ledger now. That day has begun, and this cannot tell whether they were in time"
    print(f"{now:%Y-%m-%d %H:%M} New York time, forecasts for {day}: {status}")
    for text in found:
        print(f"::error title=Gridcast::{text}")  # GitHub shows such a line at the top of the run's page
    if found and day > now.date():
        print("\n".join(text for text, words in ((MISSING.format(tries=tries(now)), "no "), (USELESS, "the ")) if any(f.startswith(words) for f in found)))
    elif found:
        print("That day has begun, so nothing can be made good. See why, so that the next one is not lost too.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
