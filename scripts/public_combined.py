"""Publish Gridcast's combined forecasts, and say for each day which forecast was the one of record: for the site, and for anyone who wants to check.

    python scripts/public_combined.py                    publish every saved combined forecast that is not published yet, and note the forecasts of record that are known by now
    python scripts/public_combined.py --copy-to FOLDER   also keep a second copy of data/public_combined there
    python scripts/public_combined.py --upload           also push the new files to the branch public-forecast-combined of the git remote
    python scripts/public_combined.py --show             what would be published and noted now, writing nothing

A published forecast has the fields of scripts/public_forecast.py: the day, when it was made, and for each hour the seven levels in MW. The combined
forecast's saved files hold Gridcast's own levels and nothing of NYISO's, and only those seven columns are copied.

- ``data/public_combined/days/YYYY-MM-DD.HH.json``  one forecast, written once: HH is the hour it was made at, 10, 21 or 06
- ``data/public_combined/latest.json``              the combined forecasts for yesterday, today and tomorrow that exist so far
- ``data/public_combined/ledger.jsonl``             one line for each published forecast, with its checksum; each line holds the checksum of the one before
- ``data/public_combined/record.jsonl``             from 1 January 2027: for each day and hour of making, which forecast was the one of record

Which forecast is the one of record is decided by gridcast/of_record.py and by nothing here: the combined one if its line was on GitHub in
time, otherwise the frozen model's of the same hour. A line of ``record.jsonl`` is written once that is known, names the published file of that
forecast and its branch, and is never changed. Whether a day counts in the test is not said here: forecasts/README.md.

It has its own folder, lock, log and branch and only reads from the forecasts. Messages go to data/public_combined/run.log.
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
from gridcast import combined_run, evening_run, live, of_record  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
BRANCH = "public-forecast-combined"
FIRST = pd.Timestamp("2027-01-01")  # the first day of the test. Before it the frozen model's forecast was the one of record, so no line is written for an earlier day
PATIENCE = pd.Timedelta(hours=6)  # so long a line waits for the published file of the frozen model's forecast, then it is written without
NOTE = b"""# Gridcast: its combined forecasts, and which forecast was the one of record

This branch holds Gridcast's combined forecasts of New York City's hourly electricity use: for each hour seven levels in MW,
from the 5% to the 95% level. The fourth is the forecast, and the first and last are its 90% range.

- `days/YYYY-MM-DD.10.json` is the forecast made at 10:00 on the day before, `.21.json` the one made at 21:00 on the day
  before, and `.06.json` the one made at 06:00 on the day itself, for the hours from 06:00. A file is written once.
- `latest.json` holds the forecasts for yesterday, today and tomorrow that exist so far.
- `ledger.jsonl` lists each published file with its checksum. Each line holds the checksum of the line before.
- `record.jsonl` says, from 1 January 2027, which forecast was the one of record for each day and hour of making: the
  combined one (`combined`), or the model of 24 December 2026 in its place (`frozen`), whose files are on the branch
  `public-forecast`. A line is written once and names the published file and its checksum.

The files hold nothing of the grid operator's. What is tested, and how, is on the main branch in `forecasts/README.md`.
"""


def home() -> Path:
    return bronze.ROOT / "data" / "public_combined"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def record_path() -> Path:
    return home() / "record.jsonl"


def published() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


def noted() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(record_path())]


def name_of(day: str, made: str) -> str:
    return f"days/{day}.{made[:2]}.json"


def public(day: str, made: str, saved: pd.DataFrame, entry: dict) -> dict:
    """What is published of one saved combined forecast: its seven levels for each hour, and nothing else in the file."""
    values = saved[combined_run.COLUMNS].to_numpy(dtype=float)  # these seven columns and no other
    if not len(values) or not np.isfinite(values).all() or (np.diff(values, axis=1) < 0).any():
        raise ValueError(f"the combined forecast of {made} for {day} is empty, has a gap or its levels cross")
    local = saved.index.tz_convert(EASTERN)
    hours = [{"start": f"{start:%Y-%m-%dT%H:%M:%SZ}", "hour": int(hour), "mw": [round(float(v), 1) for v in row]} for start, hour, row in zip(saved.index, local.hour, values)]
    return {"day": day, "made": made, "made_at": entry["made_at"], "unit": "MW", "levels": list(ls.LEVELS), "hours": hours, "record_sha256": entry["forecast_sha256"]}


def waiting() -> list[tuple[str, str]]:
    """The combined forecasts that have a ledger line and are not published yet, in the order they were made."""
    have = {(e["day"], e["made"]) for e in published()}
    return [(e["day"], e["made"]) for e in combined_run.ledger() if (e["day"], e["made"]) not in have]


def latest(now: pd.Timestamp) -> dict:
    """The published combined forecasts for yesterday, today and tomorrow, newest day first."""
    today = now.tz_localize(None).normalize()
    files = [home() / name_of(f"{day:%Y-%m-%d}", made) for day in (today + DAY, today, today - DAY) for made in of_record.HOURS]
    forecasts = [json.loads(path.read_text(encoding="utf-8")) for path in files if path.exists()]
    return {"updated_at": now.isoformat(timespec="seconds"), "unit": "MW", "levels": list(ls.LEVELS), "forecasts": forecasts}


def _write_once(path: Path, text: bytes) -> bool:
    """False if the file is here already with other content."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path.read_bytes() == text
    draft = path.with_suffix(".part")
    draft.unlink(missing_ok=True)
    live._write(draft, text)
    live._name_once(draft, path)
    return True


def publish_all(clock=None) -> tuple[list[dict], list[str]]:
    """Write every saved combined forecast that is not published yet, then ``latest.json``. Returns the new ledger lines and what went
    wrong. A forecast whose file is not the one its record names is left out, and trouble with one does not stop the others."""
    clock = clock or live.now
    with evening_run.only_one_run(home()):
        new, problems = [], []
        for day, made in waiting():
            try:
                found = combined_run.saved(pd.Timestamp(day), made)
                if found is None:
                    problems.append(f"{day}, {made}: its file is not the one its record names")
                    continue
                text = pf.text_of(public(day, made, *found))
                path = home() / name_of(day, made)
                if not _write_once(path, text):
                    problems.append(f"{path.name} is here already with other content, and was left alone")
                    continue
                lines = bronze.read_jsonl(ledger_path())
                new.append({"day": day, "made": made, "published_at": clock().isoformat(timespec="seconds"), "file": name_of(day, made), "file_sha256": live.sha(text),
                            "record_sha256": found[1]["forecast_sha256"], "code_sha256": live.sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
                            "previous_line_sha256": live.sha(lines[-1][0]) if lines else None})
                bronze.append_jsonl(ledger_path(), new[-1])
            except (OSError, ValueError, KeyError) as exc:
                problems.append(f"{day}, {made}: {exc!r}"[:200])
        if published():
            now, path = latest(clock()), home() / "latest.json"
            before = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            if before.get("forecasts") != now["forecasts"]:
                draft = path.with_suffix(".part")
                live._write(draft, (json.dumps(now, separators=(",", ":")) + "\n").encode())
                draft.replace(path)
        return new, problems


def due(now: pd.Timestamp) -> list[tuple[str, str]]:
    """The days and hours of making from the first day of the test whose time to be public has passed, in the order in which that
    time passes, without those noted already."""
    have = {(e["day"], e["made"]) for e in noted()}
    wanted = [(day, made) for day in pd.date_range(FIRST, now.tz_localize(None).normalize()) for made in of_record.HOURS if combined_run.too_late(day, made) <= now]
    wanted.sort(key=lambda w: (combined_run.too_late(*w), of_record.HOURS.index(w[1])))
    return [(f"{day:%Y-%m-%d}", made) for day, made in wanted if (f"{day:%Y-%m-%d}", made) not in have]


def note_all(clock=None, seen=None) -> tuple[list[dict], str | None]:
    """Add the lines of ``record.jsonl`` that can be written now, in order. Returns the new lines and what the next one waits for, if
    anything. A line that cannot be written yet holds the later ones back, so that the list stays in order."""
    clock = clock or live.now
    with evening_run.only_one_run(home()):
        new, now = [], clock()
        wanted = due(now)
        if not wanted:
            return new, None
        seen = seen or of_record.uploads()  # asked once for all days
        for day, made in wanted:
            try:
                choice = of_record.choose(day, made, now, seen)
            except of_record.NotKnownYet as exc:
                return new, f"{day}, {made}: {exc}"
            mine = choice["model"] == of_record.COMBINED
            path = (home() if mine else pf.home()) / name_of(day, made) if choice["model"] else None
            if path is not None and not path.exists():
                if mine or now < combined_run.too_late(pd.Timestamp(day), made) + PATIENCE:
                    return new, f"{day}, {made}: the forecast of record is not published yet"
                path = None  # the frozen model's forecast was never published: the line says which it was, without a file
            lines = bronze.read_jsonl(record_path())
            entry = {"day": day, "made": made, "model": choice["model"], "branch": (BRANCH if mine else pf.BRANCH) if path else None, "file": name_of(day, made) if path else None,
                     "file_sha256": live.sha(path.read_bytes()) if path else None, "record_sha256": choice["forecast_sha256"]} | ({} if mine else {"why": choice["why"]}) | {
                     "decided_at": now.isoformat(timespec="seconds"), "previous_line_sha256": live.sha(lines[-1][0]) if lines else None}
            bronze.append_jsonl(record_path(), entry)
            new.append(entry)
        return new, None


def upload(root: Path | None = None, remote: str = "origin") -> str | None:
    """Push the new forecasts and the longer lists to their own branch. A published forecast is never replaced there, and a list only grows."""
    return pf.upload(root, remote, BRANCH, folder=home(), note=NOTE, lists=("record.jsonl",))


def log(text: str) -> None:
    home().mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (home() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def second_copy(folder: Path) -> tuple[int, list[str]]:
    """A second copy of ``data/public_combined``: nothing is replaced but ``latest.json``, which is a view of the newest forecasts and no record."""
    copied, problems = evening_run.copy(folder, home())
    stale = "latest.json in the copy differs and was left alone"
    if stale in problems:
        target = Path(folder) / "latest.json"
        draft = target.with_name("latest.json.part")
        live._write(draft, (home() / "latest.json").read_bytes())
        draft.replace(target)
        problems.remove(stale)
        copied += 1
    return copied, problems


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload", action="store_true")
    a.add_argument("--show", action="store_true")
    options = a.parse_args(arguments)
    if options.show:
        print("\n".join(f"{day}, made at {made}" for day, made in waiting()) or "every saved combined forecast is published")
        print("\n".join(f"to note: {day}, {made}" for day, made in due(live.now())) or "every forecast of record that is due is noted")
        return 0
    try:
        new, problems = publish_all()
        log(", ".join(f"published {e['day']} of {e['made']}" for e in new) or "nothing new to publish")
        for problem in problems:
            log(f"NOT PUBLISHED: {problem}")
        lines, waits = note_all()
        if lines:
            log(", ".join(f"{e['day']} of {e['made']}: {e['model'] or 'no forecast'} was of record" for e in lines))
        if waits:
            log(f"not noted yet: {waits}")
        made = True
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
    if options.upload:  # also when nothing new was published: an upload that failed earlier is made good here, and latest.json follows the day
        try:
            done = upload()
            if done:
                log(done)
        except Exception as exc:
            log(f"UPLOAD: {exc!r}")
    if options.copy_to:
        try:
            copied, trouble = second_copy(options.copy_to)
            if copied:
                log(f"second copy in {options.copy_to}: {copied} file{'s' if copied > 1 else ''}")
        except Exception as exc:  # trouble with the copy never touches what is published
            trouble = [repr(exc)]
        for problem in trouble:
            log(f"SECOND COPY: {problem}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
