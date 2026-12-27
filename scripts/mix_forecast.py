"""Make and record tomorrow's mix of three methods, for a test on the days of 2027: docs/mix_2027.md. Safe to run as often as you like.

    python scripts/mix_forecast.py                    tomorrow's, once, after the forecast of 10:00 is saved
    python scripts/mix_forecast.py --copy-to FOLDER   also keep a second copy of data/mix there
    python scripts/mix_forecast.py --upload-ledger    also push new ledger lines to the branch mix-record of the git remote
    python scripts/mix_forecast.py --try DAY          make the one for DAY (YYYY-MM-DD) now and show it, saving nothing
    python scripts/mix_forecast.py --get-model        at set-up: fetch the pretrained model, 93 MB, and check it
    python scripts/mix_forecast.py --november         at set-up: ten days of November 2026, against data/mix/mix_november_2026.parquet

It needs the packages in requirements-mix.txt, in an environment of its own. It reads the saved forecast of 10:00, that forecast's
inputs and the month's training table, each by the checksum in the daily ledger, and writes only to its own folder:

- ``data/mix/forecasts/YYYY-MM-DD.csv``  the mix and its three parts, written once
- ``data/mix/ledger.jsonl``              when it was made, from what, and its checksum; each line holds the checksum of the one before
- ``data/mix/model``                     the pretrained model, so that no morning depends on a download
- ``data/mix/run.log``                   messages

Nothing that makes another forecast imports this file. If it fails, the forecast of 10:00 is saved already and stays as it is.
Nothing here is scored: that is scripts/compare_mix.py, from 1 March 2028.
"""
import argparse
import json
import os
import platform
import sys
import tempfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
try:
    import numpy as np
    import pandas as pd

    import mix_model as model
    import remake_days
    from gridcast import evening_run, evening_upload, live
    from gridcast import load_score as ls
    from gridcast.ingestion import bronze
    from gridcast.timeutil import EASTERN
except Exception:  # started without a console, this would otherwise leave no trace at all
    if __name__ == "__main__":
        place = HERE.parent / "data" / "mix"
        place.mkdir(parents=True, exist_ok=True)
        with (place / "run.log").open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  FAILED: the program could not be loaded\n{traceback.format_exc()}\n")
    raise

DAY = pd.Timedelta(days=1)
# What a forecast that counts was made with: the two files of the model, line endings normalised, and the two of the pretrained model.
MODEL = {"mix_model.py": "44a00425b57b34bce73983432277c542f0ed70a88331809d033739f95ebc0af7", "other_methods.py": "09bb571d99aa2e8bb88f46a7792e1ecce4607e28abf54cdbe98671785656e714"}
WEIGHTS = {"config.json": "3cef5aa4c2a8621292c12b2918b43a817a303efca30af38859726c4245a7b014", "model.safetensors": "dc42c2b3f18cfac3838af76fc325a54a88ddf44b170268a80f719b133504ca4c"}
VERSIONS = {"torch": "2.16.0", "chronos-forecasting": "3.0.0", "transformers": "5.27.1", "numpy": "2.5.5", "pandas": "2.3.3", "scipy": "1.18.1"}
PYTHON = "3.12"
NOVEMBER = "e6418c614e726dfd952943b95a9c21891e7a9fbb22ab346417a17b6a252de025"  # checksum of mix_november_2026.parquet, ten days made by this program before the test
SAME = 1.0  # MW: on another computer the ten days may differ by this much on average over a day's hours, at every level
PATIENCE = 20  # minutes that a run waits for the forecast of 10:00, in case both were started together
BRANCH = "mix-record"
NOTE = b"""# Gridcast: the record of a mix with two other methods

This branch holds one file, `ledger.jsonl`: one line for each forecast of New York City's load by a mix of three methods, with
the time it was made and checksums of the forecast and of what it was made from. A program adds the new line every day, so the
time GitHub gives each upload shows when a line became public. The forecasts themselves are not published.

What the lines mean, and how the mix will be judged, is on the main branch in `docs/mix_2027.md`.
"""


def home() -> Path:
    return bronze.ROOT / "data" / "mix"


def file_of(day: str) -> Path:
    return home() / "forecasts" / f"{day}.csv"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def ledger() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


# --- is everything as the rule fixed it? ------------------------------------------------


def plain(path: Path) -> str:
    return live.sha(path.read_bytes().replace(b"\r\n", b"\n"))


def version(package: str) -> str:
    try:
        return live.version(package).split("+")[0]
    except PackageNotFoundError:
        return "missing"


def model_checksums() -> dict[str, str]:
    kept = {name: home() / "model" / name for name in WEIGHTS}
    return {name: plain(HERE / name) for name in MODEL} | {name: live.sha(path.read_bytes()) if path.exists() else "missing" for name, path in kept.items()}


def not_as_fixed() -> list[str]:
    """What here differs from the rule. The network's inputs and the weather-driven part come from the frozen code."""
    out = [f"{p} {version(p)} instead of {v}" for p, v in VERSIONS.items() if version(p) != v]
    out += [] if platform.python_version().startswith(f"{PYTHON}.") else [f"Python {platform.python_version()} instead of {PYTHON}"]
    out += [f"{name} is {'missing: run --get-model' if sha == 'missing' else 'not the file named in the rule'}" for name, sha in model_checksums().items() if sha != (MODEL | WEIGHTS)[name]]
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    return out + [f"the code of '{s}' is not the frozen one" for s in ("main", "timing") if live.code_checksums(s) != frozen[s]]


def get_model() -> list[str]:
    """Fetch the pretrained model's two files from its publisher, at the fixed revision. A file is kept only if it has the checksum of the rule."""
    from huggingface_hub import hf_hub_download

    fetched = []
    for name, wanted in WEIGHTS.items():
        path = home() / "model" / name
        if path.exists() and live.sha(path.read_bytes()) == wanted:
            continue
        with tempfile.TemporaryDirectory() as folder:
            data = Path(hf_hub_download("amazon/chronos-3-mini", name, revision=model.methods.REVISION, cache_dir=folder)).read_bytes()
        if live.sha(data) != wanted:
            raise RuntimeError(f"{name} is not the file named in the rule, so it was not kept")
        path.parent.mkdir(parents=True, exist_ok=True)
        draft = path.with_suffix(".part")
        live._write(draft, data)
        os.replace(draft, path)
        fetched.append(name)
    return fetched


# --- one day ----------------------------------------------------------------------------


def make(day: pd.Timestamp) -> tuple[pd.DataFrame, dict]:
    """The mix for ``day`` and what it was made from: the two tables behind the saved forecast of 10:00."""
    found = evening_run.saved_forecast(day)
    if found is None:
        raise RuntimeError(f"the forecast of 10:00 for {day:%Y-%m-%d} is not saved yet, the next run tries again")
    saved, entry = found
    files = {"inputs_sha256": remake_days.inputs_file(entry["day"], "main"), "training_sha256": live.LIVE / f"train_{day:%Y-%m}.parquet"}
    for key, path in files.items():
        if not path.exists() or live.sha(path.read_bytes()) != entry[key]:
            raise RuntimeError(f"{path.name} {'is not the file' if path.exists() else 'is missing, but is'} named in the daily ledger")
    table = model.forecast(*(pd.read_parquet(path) for path in files.values()), day, home() / "model")
    if list(table.index) != list(saved.index):
        raise ValueError(f"{day:%Y-%m-%d}: the mix and the forecast of 10:00 have other hours")
    return table, {"morning_forecast_sha256": entry["forecast_sha256"]} | {key: entry[key] for key in files}


def save(table: pd.DataFrame, parts: dict, day: pd.Timestamp, made_at: pd.Timestamp) -> dict:
    """Write the forecast once. Draft first, then the ledger line, then the final name, each forced to disk."""
    final = file_of(f"{day:%Y-%m-%d}")
    final.parent.mkdir(parents=True, exist_ok=True)
    text = table.round(2).to_csv(lineterminator="\n").encode()
    lines = bronze.read_jsonl(ledger_path())
    entry = {"day": f"{day:%Y-%m-%d}", "made_at": made_at.isoformat(timespec="seconds"), **parts, "forecast_sha256": live.sha(text), "model_sha256": model_checksums(),
             "run_code_sha256": plain(Path(__file__)), "versions": {p: version(p) for p in VERSIONS} | {"python": platform.python_version()},
             "system": f"{platform.system()} {platform.machine()}", "previous_line_sha256": live.sha(lines[-1][0]) if lines else None}
    draft = final.with_suffix(".csv.part")
    draft.unlink(missing_ok=True)
    live._write(draft, text)
    bronze.append_jsonl(ledger_path(), entry)
    live._name_once(draft, final)
    return entry


def finish_interrupted(being_made: str) -> None:
    """Complete a save that stopped between the ledger line and the final name. An earlier day's draft that cannot be read or
    renamed now is left for the next run, so that it cannot cost the forecast of ``being_made``."""
    for entry in ledger():
        final = file_of(entry["day"])
        draft = final.with_suffix(".csv.part")
        try:
            if not final.exists() and draft.exists() and live.sha(draft.read_bytes()) == entry["forecast_sha256"]:
                live._name_once(draft, final)
        except OSError:
            if entry["day"] == being_made:
                raise


def run(clock: Callable[[], pd.Timestamp] | None = None, patience: int = 0) -> dict | None:
    """Make and save tomorrow's mix if it is not there yet. Returns the new ledger line. It waits up to ``patience`` minutes for
    the forecast of 10:00."""
    clock = clock or live.now
    with evening_run.only_one_run(home()):
        day = clock().tz_localize(None).normalize() + DAY
        finish_interrupted(f"{day:%Y-%m-%d}")
        if file_of(f"{day:%Y-%m-%d}").exists():
            return None
        if problems := not_as_fixed():
            raise RuntimeError("nothing is made: " + "; ".join(problems))
        for _ in range(patience):
            if evening_run.saved_forecast(day) is not None:
                break
            time.sleep(60)
        table, parts = make(day)
        made_at = clock()
        if made_at >= day.tz_localize(EASTERN):
            raise RuntimeError(f"{day:%Y-%m-%d} has already begun: a forecast now would not count")
        return save(table, parts, day, made_at)


# --- at set-up ----------------------------------------------------------------------------


def try_day(day: pd.Timestamp) -> int:
    """The mix for a saved day, shown against the forecast of 10:00. No file and no line is written, and no load of the day is read."""
    problems = not_as_fixed()
    for text in problems:
        print(f"PROBLEM: {text}")
    table, _ = make(day)
    middle = f"_q{round(ls.LEVELS[ls.MIDDLE] * 100):02d}"
    average = evening_run.saved_forecast(day)[0][f"model{middle}"]
    print(f"{day:%Y-%m-%d}, less the forecast of 10:00, mean of the day: " + ", ".join(f"{name} {(table[name + middle] - average).mean():+.1f} MW" for name in (model.MIX, *model.PARTS)))
    print("Nothing was saved or scored.")
    return int(bool(problems))


def _november(job: tuple) -> pd.DataFrame:
    return model.forecast(*job)


def november(workers: int = 4) -> int:
    """Every third day of November 2026 from the fixed history, cut to what was known at 10:00. The file named in the rule holds them as
    they were made on 27 December 2026. On another computer, or with other packages, this tells whether they come out again."""
    for text in remake_days.other_history():
        print(f"NOTE: {text}")  # built again on another system it is the same only up to rounding
    x, first, jobs = remake_days.history(), pd.Timestamp("2026-11-01"), []
    train = x[(x["local_day"] < first - 2 * DAY) & ls.usable(x)]
    for day in pd.date_range(first, "2026-11-30", freq="3D"):
        z = x[x["local_day"].between(first - 3 * DAY, day)]
        late = (z["local_day"] == day) | ((z["local_day"] == day - DAY) & (z["local_hour"] > 8))
        jobs.append((z.assign(load=z["load"].mask(late)), train, day, home() / "model"))
    with ProcessPoolExecutor(workers) as pool:
        return compared(pd.concat(pool.map(_november, jobs)))


def compared(made: pd.DataFrame) -> int:
    """Show the ten days and compare them with the file named in the rule. 0 only if that file is here and they are the same."""
    of_day = made.index.tz_convert(EASTERN).strftime("%Y-%m-%d")
    middle = [f"{name}_q50" for name in (model.MIX, *model.PARTS)]
    print("Mean of the day at the middle level, MW:\n" + made[middle].groupby(of_day).mean().round(1).to_string())
    path = home() / "mix_november_2026.parquet"
    if not path.exists() or live.sha(path.read_bytes()) != NOVEMBER:
        print(f"NOT COMPARED: {path} is {'not the file named in the rule' if path.exists() else 'not here'}")
        return 1
    apart = (made - pd.read_parquet(path)).drop(columns="local_hour").abs().groupby(of_day).mean()
    worst = float(np.max(apart.to_numpy()))
    print(f"Against the file named in the rule: at most {worst:.4f} MW apart, {'the same forecasts' if worst <= SAME else 'NOT the same forecasts'}")
    return int(not worst <= SAME)


# --- run ----------------------------------------------------------------------------------


def log(text: str) -> None:
    """A log that cannot be written must not keep a forecast from being uploaded."""
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    print(line)
    try:
        home().mkdir(parents=True, exist_ok=True)
        with (home() / "run.log").open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError as exc:
        print(f"run.log could not be written: {exc!r}")


def main(arguments: list[str] | None = None) -> int:
    """0 if all is well, 1 if the mix was not made, 2 if only the second copy or the upload failed."""
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--try", dest="day")
    a.add_argument("--get-model", action="store_true")
    a.add_argument("--november", action="store_true")
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload-ledger", action="store_true")
    options = a.parse_args(arguments)
    for name in ("stdout", "stderr"):  # None when started without a console, and the libraries write their progress there
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
    if options.get_model:
        print("fetched and checked: " + ", ".join(fetched) if (fetched := get_model()) else "the pretrained model is here and is the one named in the rule")
        return 0
    if options.november:
        return november()
    if options.day:
        return try_day(pd.Timestamp(options.day))
    try:
        entry = run(patience=PATIENCE)
        log("already saved, nothing to do" if entry is None else f"saved {entry['day']}")
        made = True
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        if "the next run tries again" not in str(exc):
            log(traceback.format_exc())
    problems = []
    if options.upload_ledger:  # before the copy, whose disk may hang. Also when nothing new was saved: an upload that failed earlier is made good here
        try:
            done = evening_upload.ledger(branch=BRANCH, path=ledger_path(), note=NOTE)
            if done:
                log(done)
        except Exception as exc:
            problems.append(f"upload: {exc}")
            log(f"UPLOAD: {str(exc) or repr(exc)}")
        try:
            evening_upload.keep(branch=BRANCH, place=home())
        except Exception as exc:  # GitHub keeps the list as well, and the next run asks again
            log(f"GitHub's upload times not saved yet: {exc!r}")
    if options.copy_to:
        try:
            copied, trouble = evening_run.copy(options.copy_to, home())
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
