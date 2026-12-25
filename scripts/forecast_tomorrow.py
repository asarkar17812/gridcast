"""Make and save tomorrow's load forecast. Safe to run as often as you like.

    python scripts/forecast_tomorrow.py

Windows Task Scheduler runs this several times a day; whatever is saved already
is left alone. Messages go to data/live/run.log. If the evening run fails and
tomorrow has no main forecast yet, a message box says so while there is time.
"""
import ctypes
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import live  # noqa: E402


def log(text: str) -> None:
    live.LIVE.mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (live.LIVE / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def warn_if_day_is_at_risk() -> None:
    tomorrow = live.now().tz_localize(None).normalize() + live.DAY
    if live.now().hour >= 20 and not live.file_of(f"{tomorrow:%Y-%m-%d}", "main").exists():
        text = f"No load forecast is saved for {tomorrow:%B %d} yet.\n\nSee data\\live\\run.log, then run scripts\\forecast_tomorrow.py before midnight."
        ctypes.windll.user32.MessageBoxW(None, text, "Gridcast", 0x30)


if __name__ == "__main__":
    try:
        entries = live.run()
        for e in entries:
            log(f"saved {e['day']} {e['set']}" + (f", without: {', '.join(e['missing_inputs'])}" if e["missing_inputs"] else ""))
        if not entries:
            log("already saved, nothing to do")
    except Exception as exc:
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
        warn_if_day_is_at_risk()
        sys.exit(1)
