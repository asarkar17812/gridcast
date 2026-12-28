"""Make and save Gridcast's combined forecast, whichever of its three is due. Safe to run as often as you like, at any hour.

    python scripts/combined_forecast.py                    every forecast that is due and not saved yet
    python scripts/combined_forecast.py --copy-to FOLDER   also keep a second copy of data/combined there
    python scripts/combined_forecast.py --upload-ledger    also push new ledger lines to the branch combined-record of the git remote
    python scripts/combined_forecast.py --try DAY          the forecasts for DAY (YYYY-MM-DD) that can be made now, shown and not saved
    python scripts/combined_forecast.py --again            make every saved forecast again from its ledger line and compare
    python scripts/combined_forecast.py --fix-files        at set-up: write forecasts/combined_files.json, the files fixed for 2027

Tomorrow's of 10:00 is due from 09:00 and needs the mix, tomorrow's of 21:00 needs the evening forecast, and today's of 06:00 needs the
same-day forecast and is not made from 10:00 on. It downloads nothing and needs Gridcast's own packages only. Messages go to
data/combined/run.log. It ends with 0 if all is well, 1 if a forecast that is due was not made, and 2 if only the second copy or the
upload failed. What the files hold, and what the forecast is tested by, is in docs/combined_2027.md.
"""
import argparse
import ast
import json
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src")]
from gridcast import combined_run, evening_run, evening_upload, live  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.upload import Git  # noqa: E402

BRANCH = "combined-record"
NOTE = b"""# Gridcast: the record of its combined forecast

This branch holds one file, `ledger.jsonl`: one line for each combined forecast of New York City's load, made at 10:00 and 21:00 for
the next day and at 06:00 for the same day, with the time it was made and checksums of the forecast and of what it was made
from. A program adds the new lines, so the time GitHub gives each upload shows when a line became public.

What the lines mean, and how the forecast is judged, is on the main branch in `docs/combined_2027.md`.
"""


def log(text: str) -> None:
    """A log that cannot be written must not keep a forecast from being uploaded."""
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    try:
        if sys.stdout is not None:  # None when started without a console
            print(line)
    except (OSError, ValueError):  # a screen that is closed or a full disk behind it
        pass
    try:
        combined_run.home().mkdir(parents=True, exist_ok=True)
        with (combined_run.home() / "run.log").open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def public_ledger(remote: str = "origin") -> bytes | None:
    """The ledger as it is on GitHub, empty if the branch is not there yet, None if GitHub cannot be asked now."""
    git, tracked = Git(bronze.ROOT), f"refs/remotes/{remote}/{BRANCH}"
    try:
        if not git.line("ls-remote", "--heads", remote, f"refs/heads/{BRANCH}"):
            return b""
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", remote, f"+refs/heads/{BRANCH}:{tracked}")
        return git("cat-file", "blob", f"{tracked}:{evening_upload.NAME}") if evening_upload.NAME in git.line("ls-tree", "--name-only", tracked).split() else b""
    except Exception as exc:
        log(f"GitHub's copy of the ledger could not be read: {exc!r}")
        return None


def fix_files() -> dict:
    """The checksums of the files that make a combined forecast, the mix's as its own program names them."""
    names = {}  # read from the mix's program without starting it, because it needs packages of its own
    for node in ast.parse((HERE / "mix_forecast.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("MODEL", "WEIGHTS"):
            names |= ast.literal_eval(node.value)
    out = {"combined": combined_run.model_checksums(), "mix": names}
    (live.OUT / "combined_files.json").write_bytes((json.dumps(out, indent=1) + "\n").encode())
    return out


def try_day(day: pd.Timestamp) -> int:
    """Each forecast for ``day`` that can be made from what is saved, against the frozen model's of the same hour. Nothing is written."""
    code = 0
    for made in (combined_run.TEN, combined_run.EVENING, combined_run.SIX):
        try:
            table, theirs = combined_run.forecast(day, made, combined_run.PARTS[made](day)), combined_run.frozen(day, made)[0]
            apart = table["combined_q50"].to_numpy() - theirs[f"{combined_run.PREFIX[made]}_q50"].to_numpy()
            print(f"{day:%Y-%m-%d} {made}: {apart.min():+.1f} to {apart.max():+.1f} MW against the frozen model's, mean {np.mean(apart):+.1f}")
        except Exception as exc:
            print(f"{day:%Y-%m-%d} {made}: not made: {exc}")
            code = 1
    return code


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--try", dest="day")
    a.add_argument("--again", action="store_true")
    a.add_argument("--fix-files", action="store_true")
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload-ledger", action="store_true")
    options = a.parse_args(arguments)
    if options.fix_files:
        print(json.dumps(fix_files(), indent=1))
        return 0
    if options.day:
        return try_day(pd.Timestamp(options.day))
    if options.again:
        apart = combined_run.again()
        print(json.dumps(apart, indent=1))
        return int(any(isinstance(v, str) or v > 0.01 for v in apart.values()))
    try:
        notes: list[str] = []
        try:
            new, failed = combined_run.run(public=public_ledger() if options.upload_ledger else None, notes=notes)
        finally:
            for note in notes:
                log(f"MENDED: {note}")
        for entry in new:
            log(f"saved {entry['day']} of {entry['made']}" + (f", without: {', '.join(entry['missing'])}" if entry["missing"] else ""))
        for name, exc in failed.items():
            log(f"NOT MADE: {name}: {exc}")
            if not isinstance(exc, combined_run.NotYet):
                log("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
        if not new and not failed:
            log("nothing is due")
        made = not failed
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
    problems = []
    if options.upload_ledger:  # before the copy, whose disk may hang. Also when nothing new was saved: an upload that failed earlier is made good here
        try:
            done = evening_upload.ledger(branch=BRANCH, path=combined_run.ledger_path(), note=NOTE)
            if done:
                log(done)
        except Exception as exc:
            problems.append(f"upload: {exc}")
            log(f"UPLOAD: {str(exc) or repr(exc)}")
        try:
            evening_upload.keep(branch=BRANCH, place=combined_run.home())
        except Exception as exc:  # GitHub keeps the list as well, and the next run asks again
            log(f"GitHub's upload times not saved yet: {exc!r}")
    if options.copy_to:
        try:
            copied, trouble = evening_run.copy(options.copy_to, combined_run.home())
            if copied:
                log(f"second copy in {options.copy_to}: {copied} file{'s' if copied > 1 else ''}")
        except Exception as exc:  # trouble with the copy never touches the forecast
            trouble = [repr(exc)]
        for problem in trouble:
            log(f"SECOND COPY: {problem}")
        problems += trouble
    return 0 if made and not problems else 1 if not made else 2


if __name__ == "__main__":
    sys.exit(main())
