"""Make and save tomorrow's load forecast. Safe to run as often as you like.

    python scripts/forecast_tomorrow.py
    python scripts/forecast_tomorrow.py --copy-to FOLDER    also keep a second copy there
    python scripts/forecast_tomorrow.py --upload-ledger     also push new ledger lines to the git remote

This makes the official record, and two places that add to it would part. So on Linux it
runs only with --official, for the one place that makes the record there (docs/amazon.md).
To practise use shadow_run.py, which keeps its own files.

A schedule runs this several times a day; whatever is saved already is left alone.
Messages go to data/live/run.log. If the evening run fails and tomorrow has no main
forecast yet, a warning says so while there is time: a message box on Windows, a line in
the log elsewhere. The evening run also says so if the second copy or the upload has a
problem.
"""
import argparse
import os
import subprocess
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import arrival, live, second_copy, upload  # noqa: E402

WINDOWS = os.name == "nt"


def log(text: str) -> None:
    live.LIVE.mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (live.LIVE / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


BOX = "import ctypes, sys; ctypes.windll.user32.MessageBoxW(None, sys.argv[1], 'Gridcast', 0x30)"


def warn(text: str) -> None:
    """A message box in a process of its own. Inside this one it would hold the run until somebody clicks, and Windows
    skips the next try while a run is still open. Nobody sits at a Linux server, so there it is a line in the log."""
    if not WINDOWS:
        log("WARNING: " + " ".join(text.split()))
        return
    subprocess.Popen([sys.executable, "-c", BOX, f"{live.now():%H:%M}: {text}"])


def warn_if_day_is_at_risk() -> None:
    tomorrow = live.now().tz_localize(None).normalize() + live.DAY
    if live.now().hour >= 20 and not live.file_of(f"{tomorrow:%Y-%m-%d}", "main").exists():
        warn(f"No load forecast is saved for {tomorrow:%B %d} yet.\n\nSee data\\live\\run.log, then run scripts\\forecast_tomorrow.py before midnight.")


def make_forecast() -> bool:
    try:
        entries = live.run()
        for e in entries:
            log(f"saved {e['day']} {e['set']}" + (f", without: {', '.join(e['missing_inputs'])}" if e["missing_inputs"] else ""))
        if not entries:
            log("already saved, nothing to do")
        return True
    except Exception as exc:
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
        return False


def copy(folder: Path) -> list[str]:
    """Bring the second copy up to date. Trouble here never touches the forecast itself."""
    try:
        copied, problems = second_copy.update(folder)
    except Exception as exc:
        copied, problems = [], [f"could not be updated: {exc!r}"]
    if copied:
        log(f"second copy in {folder}: {', '.join(copied)}")
    for problem in problems:
        log(f"SECOND COPY: {problem}")
    return problems


def upload_ledger() -> list[str]:
    """Push new ledger lines. The next run tries again if this one cannot."""
    try:
        done = upload.ledger()
    except Exception as exc:
        problem = str(exc) or repr(exc)
        log(f"UPLOAD: {problem}")
        return [problem]
    if done:
        log(done)
    try:
        arrival.keep()
    except Exception as exc:  # GitHub keeps the list as well, and the next run asks again
        log(f"GitHub's upload times not saved yet: {exc!r}")
    return []


def main(arguments: list[str] | None = None) -> int:
    """0 if all is well, 1 if the forecast failed, 2 if only the second copy or the upload did."""
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload-ledger", action="store_true")
    a.add_argument("--official", action="store_true")
    options = a.parse_args(arguments)
    if not WINDOWS and not options.official:
        a.error("this adds to the official record. To practise, use scripts/shadow_run.py. Only where the record is made here, add --official")
    folder, made = options.copy_to, make_forecast()
    problems = copy(folder) if folder else []
    unsent = upload_ledger() if options.upload_ledger else []
    if not made:
        warn_if_day_is_at_risk()
    if unsent and live.now().hour >= 20:
        warn("The newest ledger lines are not on GitHub. A forecast whose line is not there by midnight does not count in the 2027 test:\n\n" + unsent[0] + "\n\nRun scripts\\forecast_tomorrow.py --upload-ledger before midnight. See data\\live\\run.log.")
    if problems and live.now().hour >= 20:
        warn(f"The second copy of the load forecasts in {folder} has a problem:\n\n" + "\n".join(problems[:5]) + "\n\nThe forecasts themselves are not affected. See data\\live\\run.log.")
    return 1 if not made else 2 if problems or unsent else 0


if __name__ == "__main__":
    sys.exit(main())
