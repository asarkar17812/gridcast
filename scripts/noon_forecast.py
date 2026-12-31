"""Make and save today's noon forecast. Safe to run as often as you like from 12:00 to 16:00.

    python scripts/noon_forecast.py                    today's, once
    python scripts/noon_forecast.py --copy-to FOLDER   also keep a second copy of data/noon there
    python scripts/noon_forecast.py --upload-ledger    also push new ledger lines to the branch noon-record of the git remote
    python scripts/noon_forecast.py --try DAY          make the one for DAY (YYYY-MM-DD) now and show it, saving no forecast

It keeps its own files under data/noon and never writes to the records of the other forecasts. Messages go to
data/noon/run.log. ``--try`` keeps the downloads it needs and writes no forecast and no ledger line.
"""
import argparse
import sys
import traceback
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import evening_run, evening_upload, live, noon_run  # noqa: E402

BRANCH = "noon-record"
NOTE = b"""# Gridcast: the record of the noon forecast

This branch holds one file, `ledger.jsonl`: one line for each noon forecast of New York City's load, with the time it was
made and checksums of the forecast and of what it was made from. A program adds the new lines every day, so the time
GitHub gives each upload shows when a line became public. The levels of each forecast are on the branch `public-forecast`.

What the lines mean, and how the forecast will be judged, is on the main branch in `docs/noon_2027.md`.
"""


def log(text: str) -> None:
    noon_run.home().mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (noon_run.home() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--try", dest="day")
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload-ledger", action="store_true")
    options = a.parse_args(arguments)
    if options.day:
        day = pd.Timestamp(options.day)
        with evening_run.only_one_run(noon_run.home()):  # it keeps downloads, and their list must not be written by two at once
            table, parts = noon_run.make(day)
        start = noon_run.beginning(day)[1].loc[table.index, 0.5]
        moved = table["noon_q50"] - start
        print(f"{options.day}: moved by {moved.min():+.1f} to {moved.max():+.1f} MW against the forecast of 06:00, mean {moved.mean():+.1f}")
        print({k: (v[:12] if isinstance(v, str) and len(v) == 64 else v) for k, v in parts.items()})
        return 0
    try:
        entry = noon_run.run()
        log("already saved, nothing to do" if entry is None else f"saved {entry['day']}, from the {entry['starts_from']} forecast of 06:00" + (f" (the combined one: {entry['why_not_the_combined']})" if "why_not_the_combined" in entry else "") + (f", without: {', '.join(entry['missing'])}" if entry["missing"] else ""))
        made = True
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        if "the next run tries again" not in str(exc):
            log(traceback.format_exc())
    problems = []
    if options.copy_to:
        try:
            copied, problems = noon_run.copy(options.copy_to)
            if copied:
                log(f"second copy in {options.copy_to}: {copied} file{'s' if copied > 1 else ''}")
        except Exception as exc:  # trouble with the copy never touches the forecast
            problems = [repr(exc)]
        for problem in problems:
            log(f"SECOND COPY: {problem}")
    if options.upload_ledger:  # also when nothing new was saved: an upload that failed earlier is made good here
        try:
            done = evening_upload.ledger(branch=BRANCH, path=noon_run.ledger_path(), note=NOTE)
            if done:
                log(done)
        except Exception as exc:
            problems.append(f"upload: {exc}")
            log(f"UPLOAD: {str(exc) or repr(exc)}")
        try:
            evening_upload.keep(branch=BRANCH, place=noon_run.home())
        except Exception as exc:  # GitHub keeps the list as well, and the next run asks again
            log(f"GitHub's upload times not saved yet: {exc!r}")
    return 0 if made and not problems else 1 if not made else 2


if __name__ == "__main__":
    sys.exit(main())
