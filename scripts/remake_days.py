"""Make saved days again from their saved inputs, and measure how far the result is from the forecasts that were saved.

    python scripts/remake_days.py                 the newest days that decide whether the daily run may move here
    python scripts/remake_days.py --all           every saved day
    python scripts/remake_days.py --newest 3      only the newest three: the nightly look on Amazon, which says nothing about a move
    python scripts/remake_days.py --year 2026     the frozen model for a tested year, against the stored result (about 2 minutes)
                                                  needs data/silver/load_model_2026.parquet, from load_check.py

The rule is in forecasts/README.md: the seven newest saved days, and more if they lie in one month, must come out
within 1 MW on average for each day, level and method. First every daily file is compared with its checksum in the
ledger, the fixed history with data/audit/load_frozen.txt, and the code and packages with frozen.json.
Nothing is written: no forecast, no ledger line, no file.

Ends with 0 if the rule is met, 1 if a check fails or a difference is above the limit, and 2 if all is well so far
but too few days are saved.
"""
import argparse
import json
import platform
import sys
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import live, load_models, load_score  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

LIMIT, NEEDED = 1.0, 7  # MW, days


def not_frozen() -> list[str]:
    """What here differs from the code and versions that may make forecasts."""
    frozen = json.loads((live.OUT / "frozen.json").read_text())
    out = [f"the code of '{s}' is not the frozen one" for s in (*live.SETS, "timing") if live.code_checksums(s) != frozen[s]]
    here = {p: live.version(p) for p in ("numpy", "pandas", "scipy", "lightgbm")} | {"python": platform.python_version()}
    out += [f"{p} {here[p]} instead of {v}" for p, v in frozen["versions"].items() if here[p] != v]
    return out + [f"{p} {v or 'missing'}, not as in requirements-lock.txt" for p, v in live.unlike_lock().items()]


def other_history() -> list[str]:
    """The fixed history is not in the ledger. Its checksum was noted when the model was frozen."""
    path = bronze.SILVER / "load_inputs.parquet"
    noted = next(line.split()[0] for line in (bronze.ROOT / "data" / "audit" / "load_frozen.txt").read_text().splitlines() if line.endswith(path.name))
    if not path.exists():
        return [f"{path.name} is missing"]
    return [] if live.sha(path.read_bytes()) == noted else [f"{path.name} is not the one the model was tested with"]


def inputs_file(day: str, name: str) -> Path:
    """The first saved day has one file without the name of a set."""
    path = live.LIVE / "inputs" / f"{day}.{name}.parquet"
    return path if path.exists() else live.LIVE / "inputs" / f"{day}.parquet"


@lru_cache
def history() -> pd.DataFrame:
    """The fixed inputs from the first training day to the end of November 2026, which every live run starts from.
    Saved days hold only what came later."""
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    return x[x["local_day"] >= live.FIRST_TRAINING_DAY]


def remade(entry: dict) -> tuple[pd.DataFrame, bool]:
    """One saved day again: the absolute difference in MW from the saved file for every hour, method and level,
    and whether the whole file would be the same byte for byte."""
    day, name = pd.Timestamp(entry["day"]), entry["set"]
    x = pd.read_parquet(inputs_file(entry["day"], name))
    x = x if "load" in x else x.assign(load=np.nan)  # the first saved file holds only the day itself, whose load nobody knew
    if name == "filter":  # it carries its state through every past day
        old = history()
        x = pd.concat([old[old["local_day"] < x["local_day"].min()], x])
    if not (live.LIVE / f"train_{day:%Y-%m}.parquet").exists():
        raise FileNotFoundError(f"the training table of {day:%Y-%m} is not here, and it must not be made anew")
    new = live.forecast(x, day, live.SETS[name]).round(2)
    saved = pd.read_csv(live.file_of(entry["day"], name), index_col=0, parse_dates=True)
    levels = [c for c in new if "_q" in c]
    if list(saved.index) != list(new.index) or [c for c in saved if "_q" in c] != levels:
        raise ValueError(f"{entry['day']} {name}: other hours or columns than the saved file")
    return (new[levels] - saved[levels]).abs(), live.sha(new.to_csv(lineterminator="\n").encode()) == entry["forecast_sha256"]


def damaged(entry: dict) -> list[str]:
    """Files of a saved day that are missing or are not the ones the ledger names."""
    files = {"forecast_sha256": live.file_of(entry["day"], entry["set"]), "inputs_sha256": inputs_file(entry["day"], entry["set"]), "training_sha256": live.LIVE / f"train_{entry['day'][:7]}.parquet"}
    return [f"{path.name} " + ("differs from the ledger" if path.exists() else "is missing") for key, path in files.items() if not path.exists() or live.sha(path.read_bytes()) != entry[key]]


def recorded() -> dict[str, dict[str, dict]]:
    """For each set, the ledger line of every saved day. A day recorded twice counts by the first line its files match."""
    out = {name: {} for name in live.SETS}
    for e in live.ledger():
        if e["set"] in out and (e["day"] not in out[e["set"]] or (damaged(out[e["set"]][e["day"]]) and not damaged(e))):
            out[e["set"]][e["day"]] = e
    return out


def broken_chain() -> list[str]:
    """Days whose ledger line does not fit the line after it: something was changed or removed there."""
    lines = bronze.read_jsonl(live.OUT / "ledger.jsonl")
    return [e["day"] for (line, e), (_, following) in zip(lines, lines[1:]) if following["previous_line_sha256"] != live.sha(line)]


def deciding(days: Iterable[str]) -> list[str]:
    """The newest seven days, and as many more as it takes to reach a second month: the main model is fitted anew each month."""
    newest = sorted(days, reverse=True)
    count = next((n for n in range(NEEDED, len(newest) + 1) if len({d[:7] for d in newest[:n]}) > 1), len(newest))
    return sorted(newest[:count])


def enough(days: list[str]) -> bool:
    return len(days) >= NEEDED and len({d[:7] for d in days}) > 1


def saved_days(everything: bool, newest: int | None = None) -> int:
    """The rule holds for every method, and a set can be missing on a day, so each set needs its own seven days. With ``newest``
    only so many days of each set are made again. Then the question is not a move, but whether they still come out as they were saved."""
    entries = recorded()
    days = {name: sorted(of)[-newest:] if newest else sorted(of) if everything else deciding(of) for name, of in entries.items()}
    first = min((d for chosen in days.values() for d in chosen), default="")
    problems, largest = not_frozen() + other_history(), 0.0
    problems += [f"the ledger was changed or cut after its line for {day}" for day in broken_chain() if day >= first]
    for text in problems:
        print(f"PROBLEM: {text}")
    for day, name in sorted((d, name) for name, chosen in days.items() for d in chosen):
        bad = damaged(entries[name][day])
        if bad:
            problems.append(day)
            print(f"{day} {name:7s} CANNOT BE CHECKED: {', '.join(bad)}")
            continue
        gap, same = remade(entries[name][day])
        mean, worst = gap.mean(), float(gap.mean().max(skipna=False))
        fine, largest = worst <= LIMIT, max(largest, worst)  # a missing value is not fine
        if not fine:
            problems.append(day)
        print(f"{day} {name:7s} mean difference at most {worst:.4f} MW ({mean.idxmax()}), single hours at most {gap.to_numpy().max():.2f} MW" + (", same file byte for byte" if same else "") + ("" if fine else "  ABOVE THE LIMIT"))
    counts = ", ".join(f"{len(chosen)} days of '{name}'" for name, chosen in days.items())
    print(f"\n{platform.system()} {platform.machine()}, Python {platform.python_version()}: {counts}; largest mean difference {largest:.4f} MW, limit {LIMIT:g} MW")
    if newest:
        fine = not problems and all(days.values())
        print("The newest saved days come out as they were saved." if fine else "A saved day does not come out as it was saved, or there is none.")
        return int(not fine)
    if problems:
        print("The daily run may NOT move here.")
        return 1
    if not all(enough(chosen) for chosen in days.values()):
        print(f"Fine so far, but the rule needs {NEEDED} days from more than one month for each set.")
        return 2
    print("The rule for remade days is met here. The inputs of the seven newest shared days must be compared as well (scripts/shadow_run.py --compare).")
    return 0


def part(job: tuple[str, int]) -> pd.DataFrame:
    return load_score.rolling_forecast(load_models.PARTS[job[0]], history(), job[1])


def tested_year(year: int) -> int:
    """All monthly fits of a year. The stored result was made on Windows when the model was tested."""
    problems = not_frozen() + other_history()
    for text in problems:
        print(f"PROBLEM: {text}")
    if problems:
        return 1
    with ProcessPoolExecutor(len(load_models.PARTS)) as pool:
        new = sum(pool.map(part, [(name, year) for name in load_models.PARTS])) / len(load_models.PARTS)
    stored = pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet").set_axis(load_score.LEVELS, axis=1)
    gap = (new - stored).abs()
    if len(new) != len(stored) or gap.isna().any(axis=None):
        raise ValueError("other hours than the stored result")
    by_day = gap.groupby(history().loc[gap.index, "local_day"]).mean()
    print(f"{year}: {len(by_day)} days, {by_day.index.to_period('M').nunique()} monthly fits. Mean difference {gap.to_numpy().mean():.2g} MW; "
          f"worst day and level {by_day.to_numpy().max():.2g} MW; worst hour {gap.to_numpy().max():.2g} MW; days above {LIMIT:g} MW: {int((by_day.max(axis=1) > LIMIT).sum())}")
    return int(np.max(by_day.to_numpy()) > LIMIT)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--all", action="store_true")
    a.add_argument("--year", type=int)
    a.add_argument("--newest", type=int, metavar="DAYS")
    options = a.parse_args()
    sys.exit(tested_year(options.year) if options.year else saved_days(options.all, options.newest))
