"""Make and save tomorrow's load forecast. Safe to run as often as you like.

    python scripts/forecast_tomorrow.py
    python scripts/forecast_tomorrow.py --copy-to FOLDER    also keep a second copy there

Windows Task Scheduler runs this several times a day; whatever is saved already
is left alone. Messages go to data/live/run.log. If the evening run fails and
tomorrow has no main forecast yet, a message box says so while there is time. The
evening run also says so if the second copy has a problem.
"""
import argparse
import ctypes
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import live, second_copy  # noqa: E402


def log(text: str) -> None:
    live.LIVE.mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (live.LIVE / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def warn(text: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, text, "Gridcast", 0x30)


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


def main(arguments: list[str] | None = None) -> int:
    """0 if all is well, 1 if the forecast failed, 2 if only the second copy has a problem."""
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--copy-to", type=Path)
    folder = a.parse_args(arguments).copy_to
    made = make_forecast()
    problems = copy(folder) if folder else []  # before any message box, which waits for a click
    if not made:
        warn_if_day_is_at_risk()
    if problems and live.now().hour >= 20:
        warn(f"The second copy of the load forecasts in {folder} has a problem:\n\n" + "\n".join(problems[:5]) + "\n\nThe forecasts themselves are not affected. See data\\live\\run.log.")
    return 1 if not made else 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
