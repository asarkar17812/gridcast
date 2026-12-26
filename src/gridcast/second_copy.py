"""Keep a second copy of the daily forecasts, which are not in version control, in another folder.
The ledger and the list of upload times go with them.

The copy only grows. A forecast is copied once, after its checksum matches the ledger, and
that copy is never replaced; the copy of the ledger is replaced only by one that continues it, and
that of the upload times only by one that holds every line it has. So damage here cannot spread to
the copy. Anything that does not fit is reported and left alone.
"""
from __future__ import annotations

import os
from pathlib import Path

from gridcast import live
from gridcast.ingestion import bronze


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
    recorded = {live.file_of(e["day"], e["set"]).name: e["forecast_sha256"] for _, e in bronze.read_jsonl(live.OUT / "ledger.jsonl")}
    for name, checksum in sorted(recorded.items()):
        here, there = live.OUT / name, folder / name
        data = here.read_bytes() if here.exists() else None
        if data is None:
            if there.exists():  # if it is gone from both, live_report.py says so
                problems.append(f"{name} is missing here, but the second copy has it")
        elif live.sha(data) != checksum:
            problems.append(f"{name} does not match the ledger, so it was not copied")
        elif not there.exists():
            _write_once_complete(there, data)
            copied.append(name)
        elif there.read_bytes() != data:
            problems.append(f"{name} differs from its second copy, which was left alone")
    for here in (live.OUT / "ledger.jsonl", live.LIVE / "uploads.jsonl"):
        there = folder / here.name
        data, old = (p.read_bytes() if p.exists() else b"" for p in (here, there))
        fits = data.startswith(old) if here.name == "ledger.jsonl" else set(old.splitlines()) <= set(data.splitlines())
        if not fits:
            problems.append(f"{here.name} does not continue its second copy, which was left alone")
        elif data != old:
            _write_once_complete(there, data)
            copied.append(here.name)
    return copied, problems
