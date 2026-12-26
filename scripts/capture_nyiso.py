"""Keep the first version of the NYISO files that the daily forecast does not save. Safe to run as often as you like.

    python scripts/capture_nyiso.py
    python scripts/capture_nyiso.py --copy-to FOLDER    also keep a second copy there

Its own scheduled task runs this three times a day, apart from the daily forecast (docs/daily_run.md). Messages go to
data/bronze/nyiso_first/run.log. NYISO shows a daily file for about ten days, so a failed run is made good by the next.
Only if a file has no copy after a week does a message box say so, while there is time.

Ends with 0 if all is well, 1 if something could not be fetched, 2 if only the second copy has a problem.
"""
import argparse
import ctypes
import os
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import capture, live  # noqa: E402


def log(text: str) -> None:
    capture.home().mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (capture.home() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def warn(text: str) -> None:
    if os.name == "nt":
        ctypes.windll.user32.MessageBoxW(None, text, "Gridcast", 0x30)


def fetch() -> bool:
    try:
        saved, problems = capture.run()
    except Exception as exc:
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
        return False
    revised = [name for name in saved if name.endswith("(revised)")]
    log((f"{len(saved)} files saved" if saved else "nothing new") + (f", among them {', '.join(revised)}" if revised else ""))
    for problem in problems:
        log(f"NOT SAVED: {problem}")
    return not problems


def copy(folder: Path) -> bool:
    try:
        copied, problems = capture.copy(folder)
    except Exception as exc:
        copied, problems = 0, [f"could not be updated: {exc!r}"]
    if copied:
        log(f"second copy in {folder}: {copied} files copied")
    for problem in problems:
        log(f"SECOND COPY: {problem}")
    return not problems


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--copy-to", type=Path)
    options = a.parse_args(arguments)
    fetched = fetch()
    copied = copy(options.copy_to) if options.copy_to else True
    late = capture.at_risk()
    if late:  # last, because a message box waits for a click
        log(f"AT RISK: no copy of {', '.join(late)}")
        warn("NYISO will soon take these files offline, and no copy is saved:\n\n" + "\n".join(late[:10]) + f"\n\nSee {capture.home() / 'run.log'}, then run scripts\\capture_nyiso.py. The daily forecast is not affected.")
    return 1 if not fetched else 0 if copied else 2


if __name__ == "__main__":
    sys.exit(main())
