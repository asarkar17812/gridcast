"""Does a disk keep the promises that saving a forecast rests on?

A local disk does. A network disk may not: a mounted S3 bucket, for one, has neither locks nor hard links. So a run
on a disk of unknown make asks here first, and stops before it can save anything, instead of losing a day later.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from gridcast import live

# the same lock as live.only_one_run, taken by another process
OTHER_PROCESS = """
import os, sys
f = open(sys.argv[1], "a+b")
if os.name == "nt":
    import msvcrt
    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
else:
    import fcntl
    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
"""


def _other_process_gets(lock: Path) -> bool:
    return subprocess.run([sys.executable, "-c", OTHER_PROCESS, str(lock)], stderr=subprocess.DEVNULL, timeout=60).returncode == 0


def broken_promises(folder: Path) -> list[str]:
    """What the disk that holds ``folder`` does not do. It cannot tell whether other computers see the lock, nor what a power cut leaves."""
    out = []
    with tempfile.TemporaryDirectory(prefix="disk-check-", dir=folder) as name:
        here = Path(name)
        draft, final = here / "draft", here / "final"
        try:
            live._write(draft, b"first")
            live._name_once(draft, final)
            if final.read_bytes() != b"first" or draft.exists():
                out.append("a finished file does not get its final name")
        except OSError as exc:
            return [f"a file cannot be saved under its final name: {exc!r}"]
        live._write(draft, b"second")
        try:
            live._name_once(draft, final)
            out.append("a saved file can be replaced")
        except OSError:
            if final.read_bytes() != b"first":
                out.append("a saved file can be replaced")
        take, let_go = live._locks()
        with (here / "lock").open("a+b") as f:
            f.seek(0)
            try:
                take(f)
            except OSError as exc:
                return [*out, f"there are no locks: {exc!r}"]
            if _other_process_gets(here / "lock"):
                out.append("two runs can hold the lock at once")
            f.seek(0)
            let_go(f)
        if not _other_process_gets(here / "lock"):
            out.append("a lock is not free again after its run")
    return out
