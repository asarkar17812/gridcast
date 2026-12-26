"""Keep a second copy of what no download brings back, in another folder.

- the daily forecasts, the ledger and the list of upload times
- ``inputs/`` and ``train_YYYY-MM.parquet``  the exact inputs and training table behind each forecast. Without
  them no forecast can be made again, neither for a move to another computer nor for docs/v2_2027_rule.md
- ``history/``                               the fixed tables up to November 2026 that every run starts from, and
  the joined one that remaking a day of the filter needs. Built again, they could differ in some byte

The copy only grows. A file is copied once, after its checksum matches the ledger or, for the history, the list below, and that copy is never
replaced; the copy of the ledger is replaced only by one that continues it, and that of the upload times
only by one that holds every line it has. So damage here cannot spread to the copy. Anything that does not
fit is reported and left alone.
"""
from __future__ import annotations

import os
from pathlib import Path

from gridcast import live
from gridcast.ingestion import bronze

# The tables that load_inputs.py and remake_days.py read, with their checksums. That of load_inputs is the one noted when the model
# was frozen (data/audit/load_frozen.txt). The others were taken on 26 December 2026, when a run from these copies gave the official files.
HISTORY = {
    "load_iso_weather": "88c1523c64634e12ecaf12ee1caa71244d89d2b37f685c21fe36107a8d0ef7d7",
    "load_solar": "0ed8a5abfacc3199d4ef74adcdfdb85ab36ca5d7aef32697bdd00993681502ac",
    "load_blend": "d12874fe4fd9f953bafedbc6cc1169134147bae5aed4e39ede7a69f856039831",
    "nyiso_load_forecast": "9602b26ac7a7159c2e0bd96f83e92bae215a04e7d93cc5c93dcb0db56d1ec79b",
    "panel_zone_j": "057c68f13ffc3fb90cd9de7426c6224b04d237a9ede2a6b85120227892ee1498",
    "load_inputs": "68cc6058521b4bb4742248399a1a9d4e4a5b720a22702ca9444aa01f98074ceb",
}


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

    def once(name: str, here: Path, checksum: str) -> None:
        there = folder / name
        if not here.exists():
            if there.exists():  # if it is gone from both, live_report.py or remake_days.py says so
                problems.append(f"{name} is missing here, but the second copy has it")
            return
        if there.exists() and here.suffix == ".parquet":  # by the end of a year nearly a gigabyte: read in full only once
            if there.stat().st_size != here.stat().st_size:
                problems.append(f"{name} differs from its second copy, which was left alone")
            return
        data = here.read_bytes()
        if live.sha(data) != checksum:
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
    for name, checksum in HISTORY.items():
        here, there = bronze.SILVER / f"{name}.parquet", folder / "history" / f"{name}.parquet"
        good, kept = (live.sha(p.read_bytes()) == checksum if p.exists() else None for p in (here, there))
        if not good:
            state = "is missing" if good is None else "is not the fixed table"
            problems.append(f"{here.name} {state} here, " + ("but the second copy is good" if kept else "and there is no good second copy"))
        elif kept is None:
            there.parent.mkdir(exist_ok=True)
            _write_once_complete(there, here.read_bytes())
            copied.append(f"history/{here.name}")
        if kept is False:
            problems.append(f"the second copy of {here.name} is damaged and was left alone")
    return copied, problems
