"""Keep a second copy of what no download brings back, in another folder.

- the daily forecasts, the ledger and the list of upload times
- ``inputs/`` and ``train_YYYY-MM.parquet``  the exact inputs and training table behind each forecast. Without
  them no forecast can be made again, neither for a move to another computer nor for docs/v2_2027_rule.md
- ``history/``                               the fixed tables up to November 2026 that every run starts from, and
  the joined one that remaking a day of the filter needs. Built again, they could differ in some byte

The copy only grows. A file is copied once, after its checksum matches the ledger, and that copy is never
replaced; the copy of the ledger is replaced only by one that continues it, and that of the upload times
only by one that holds every line it has. So damage here cannot spread to the copy. Anything that does not
fit is reported and left alone.
"""
from __future__ import annotations

import os
from pathlib import Path

from gridcast import live
from gridcast.ingestion import bronze

HISTORY = ("load_iso_weather", "load_solar", "load_blend", "nyiso_load_forecast", "panel_zone_j", "load_inputs")  # what load_inputs.py and remake_days.py read


def files_of(forecasts: Path, data: Path, day: str, name: str) -> dict[str, Path]:
    """A saved day's files by the name of their checksum in the ledger. The first official day has an older name for its inputs."""
    inputs = data / "inputs" / f"{day}.{name}.parquet"
    old = data / "inputs" / f"{day}.parquet"
    return {"forecast_sha256": forecasts / f"{day}.{name}.csv", "inputs_sha256": inputs if inputs.exists() or not old.exists() else old, "training_sha256": data / f"train_{day[:7]}.parquet"}


def _write_once_complete(path: Path, data: bytes) -> None:
    """Under a working name first, so that an interrupted copy is never taken for a finished one."""
    draft = path.with_name(path.name + ".part")
    with draft.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(draft, path)
    if path.read_bytes() != data:
        raise OSError(f"{path.name} reads back differently")


def update(folder: Path) -> tuple[list[str], list[str]]:
    """Copy what is new. Returns the names copied and the problems found."""
    folder.mkdir(exist_ok=True)  # not its parents: a missing drive or folder is a problem to report
    copied, problems = [], []

    def once(name: str, here: Path, checksum: str | None) -> None:
        there = folder / name
        if not here.exists():
            if there.exists():  # if it is gone from both, live_report.py or remake_days.py says so
                problems.append(f"{name} is missing here, but the second copy has it")
            return
        if checksum and there.exists() and here.suffix == ".parquet":  # by the end of a year nearly a gigabyte: read in full only once
            if there.stat().st_size != here.stat().st_size:
                problems.append(f"{name} differs from its second copy, which was left alone")
            return
        data = here.read_bytes()
        if checksum and live.sha(data) != checksum:
            problems.append(f"{name} does not match the ledger, so it was not copied")
        elif not there.exists():
            there.parent.mkdir(exist_ok=True)
            _write_once_complete(there, data)
            copied.append(name)
        elif there.read_bytes() != data:
            problems.append(f"{name} differs from its second copy, which was left alone")

    forecasts, behind = {}, {}
    for _, e in bronze.read_jsonl(live.OUT / "ledger.jsonl"):
        for key, here in files_of(live.OUT, live.LIVE, e["day"], e["set"]).items():
            if key == "forecast_sha256":
                forecasts[here.name] = here, e[key]
            elif key in e:
                behind[here.relative_to(live.LIVE).as_posix()] = here, e[key]
    for name, (here, checksum) in sorted(forecasts.items()):
        once(name, here, checksum)
    for here in (live.OUT / "ledger.jsonl", live.LIVE / "uploads.jsonl"):
        there = folder / here.name
        data, old = (p.read_bytes() if p.exists() else b"" for p in (here, there))
        fits = data.startswith(old) if here.name == "ledger.jsonl" else set(old.splitlines()) <= set(data.splitlines())
        if not fits:
            problems.append(f"{here.name} does not continue its second copy, which was left alone")
        elif data != old:
            _write_once_complete(there, data)
            copied.append(here.name)
    # last, because these are the large ones: a full disk must not cost the record above its copy
    for name, (here, checksum) in sorted(behind.items()):
        once(name, here, checksum)
    for name in HISTORY:
        once(f"history/{name}.parquet", bronze.SILVER / f"{name}.parquet", None)
    return copied, problems
