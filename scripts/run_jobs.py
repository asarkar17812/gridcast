"""Run one group of the daily programs, one after another. For a computer that is started for each group, as on Amazon.

    python scripts/run_jobs.py morning                    tomorrow's forecast of 10:00, the mix, the combined forecast, then what follows
    python scripts/run_jobs.py evening | today | noon     the forecasts made from 21:00, from 06:00 and from 12:00
    python scripts/run_jobs.py score | operator | first   the daily score, the lines of others, NYISO's files as first published
    python scripts/run_jobs.py check | again              look over all records, or make saved forecasts again and compare
    python scripts/run_jobs.py morning --copy-to FOLDER   also keep a second copy, each program's in a folder of its own there
    python scripts/run_jobs.py morning --bucket NAME/MINE afterwards also copy every private file to this folder of a bucket (to_amazon.py)
    python scripts/run_jobs.py check --alarm TOPIC        with these two: send what is wrong to this topic (to_amazon.py)
    python scripts/run_jobs.py --list                     the groups and their programs

Every program is safe to run again: what is saved is left alone, and an upload that failed is made good. So a group is started
several times a day, and one that fails holds up only those that need its forecast. A program that hangs is stopped after its time.

The environment names the two other Pythons: GRIDCAST_MIX_PYTHON, with the packages of requirements-mix.txt, and
GRIDCAST_TOOLS_PYTHON, with those of requirements-amazon.txt. Ends with 0 if all is well, otherwise with the lowest of the
programs' codes that is not 0. docs/amazon.md says when each group runs.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = {  # program: its options, the folder of its second copy, the minutes it may take, the program whose failure makes it useless
    "forecast_tomorrow": (["--official", "--upload-ledger"], "forecasts", 120, None),  # with servers that never answer, a late run takes over an hour
    "mix_forecast": (["--upload-ledger"], "mix", 30, "forecast_tomorrow"),
    "evening_forecast": (["--upload-ledger"], "evening", 30, None),  # with NYISO's two sites and NOAA silent, over 20 minutes. The last try, at 23:10, must be over by midnight
    "today_forecast": (["--upload-ledger"], "today", 30, None),
    "noon_forecast": (["--upload-ledger"], "noon", 20, None),
    "combined_forecast": (["--upload-ledger"], "combined", 10, None),
    "public_forecast": (["--upload"], "public", 10, None),
    "public_combined": (["--upload"], "public_combined", 10, None),  # after public_forecast, whose files its list may name
    "daily_score": (["--upload"], "score", 20, None),
    "operator_and_rule": (["--upload"], "others", 10, None),
    "capture_nyiso": ([], "first", 30, None),
    "time_stamps": (["--upload"], "stamps", 10, None),
    "check_records": ([], None, 20, None),
    "made_again": ([], None, 60, None),
    "remake_days": (["--newest", "3"], None, 60, None),  # without it, up to 32 days on the last of a month: most of an hour
}
JOBS = {
    "morning": ["forecast_tomorrow", "mix_forecast", "combined_forecast", "public_forecast", "public_combined", "time_stamps"],
    "evening": ["evening_forecast", "combined_forecast", "public_forecast", "public_combined", "time_stamps"],
    "today": ["today_forecast", "combined_forecast", "public_forecast", "public_combined", "time_stamps"],
    "noon": ["noon_forecast", "public_forecast", "time_stamps"],  # its first tries may end with 1: they wait for a better reading
    "score": ["daily_score", "time_stamps"],
    "operator": ["operator_and_rule", "public_combined"],  # after midnight it is known which forecasts for the new day are those of record
    "first": ["capture_nyiso"],
    "check": ["check_records"],
    "again": ["remake_days", "made_again"],  # once a night: the second makes every forecast since December again
}
STOPPED = 124  # what a program that took too long counts as


def say(text: str) -> None:
    print(text, flush=True)  # so that it stands before what the next program prints


def python_for(program: str) -> str:
    return os.environ.get("GRIDCAST_MIX_PYTHON", sys.executable) if program == "mix_forecast" else sys.executable


def run(command: list[str], minutes: float, name: str, data: str | None = None) -> tuple[int, str]:
    """Run one program and return its code and what it printed, which is shown as well."""
    say(f"--- {name}")
    began, out = time.monotonic(), ""
    try:
        r = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60 * minutes, input=data, text=True, encoding="utf-8", errors="replace")
        code, out = r.returncode, r.stdout
    except subprocess.TimeoutExpired as exc:
        code, out = STOPPED, exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else exc.stdout or ""
    except OSError as exc:  # its Python is missing
        code, out = 1, f"{exc!r}\n"
    say(out.rstrip() or "(nothing printed)")
    say(f"--- {name} ended with {code} after {time.monotonic() - began:.0f} s" + (", stopped because it took too long" if code == STOPPED else ""))
    return code, out


def run_job(job: str, copy_to: Path | None) -> tuple[dict[str, int], str]:
    """Run the programs of a group in order. Returns their codes and all they printed."""
    codes, said = {}, ""
    for name in JOBS[job]:
        options, folder, minutes, needs = STEPS[name]
        if codes.get(needs) in (1, STOPPED):
            say(f"--- {name} left out, because {needs} made no forecast")
            continue
        command = [python_for(name), str(ROOT / "scripts" / f"{name}.py"), *options]
        if copy_to and folder:
            copy_to.mkdir(parents=True, exist_ok=True)
            command += ["--copy-to", str(copy_to / folder)]
        code, out = run(command, minutes, name)
        codes[name] = code
        said += out
    return codes, said


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("job", nargs="?", choices=JOBS)
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--bucket")
    a.add_argument("--alarm")
    a.add_argument("--list", action="store_true")
    options = a.parse_args(arguments)
    if options.list or not options.job:
        say("\n".join(f"{job:9s}{', '.join(programs)}" for job, programs in JOBS.items()))
        return 0 if options.list else 1
    codes, said = run_job(options.job, options.copy_to)
    amazon = [os.environ.get("GRIDCAST_TOOLS_PYTHON", sys.executable), str(ROOT / "scripts" / "to_amazon.py")]
    if options.bucket:
        codes["to_amazon"], out = run([*amazon, "--bucket", options.bucket], 30, "to_amazon")
        said += out if codes["to_amazon"] else ""
    if options.alarm and options.job in ("check", "again") and any(codes.values()):
        codes["alarm"], _ = run([*amazon, "--alarm", options.alarm], 5, "alarm", data=said)
    return min((c for c in codes.values() if c), default=0)


if __name__ == "__main__":
    sys.exit(main())
