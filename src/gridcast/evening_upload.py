"""Publish the evening forecast's ledger, and nothing else, on a branch of its own.

Showing when an evening forecast was made needs a copy of its checksum in other hands before the day begins. So after each
evening run the ledger's new lines are committed and pushed to the branch ``evening-record``, which holds that one file and a
note. GitHub's own time of each push then dates the lines.

It never pushes to the main branch and never reads or changes anything there, so it cannot get in the way of the daily
ledger's upload, however the two runs fall together. Nothing is ever force-pushed, and a ledger that does not continue the
uploaded one is refused. The forecasts themselves stay on this computer.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from gridcast import evening_run
from gridcast.ingestion import bronze
from gridcast.upload import Git

BRANCH, NAME = "evening-record", "ledger.jsonl"
NOTE = b"""# Gridcast: the record of the evening forecast

This branch holds one file, `ledger.jsonl`: one line for each evening forecast of New York City's load, with the time it was
made and checksums of the forecast and of what it was made from. A program adds the new lines every evening, so the time
GitHub gives each upload shows when a line became public. The forecasts themselves are not published.

What the lines mean, and how the forecast will be judged, is on the main branch in `docs/evening_forecast.md`.
"""


def ledger(root: Path = bronze.ROOT, remote: str = "origin") -> str | None:
    """Upload new lines of the evening ledger. Returns what was done, or None if there was nothing new."""
    git, tracked, path = Git(root), f"refs/remotes/{remote}/{BRANCH}", evening_run.ledger_path()
    here, parent, there = path.read_bytes() if path.exists() else b"", None, b""
    if git.line("ls-remote", "--heads", remote, f"refs/heads/{BRANCH}"):
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", remote, f"+refs/heads/{BRANCH}:{tracked}")
        parent = git.line("rev-parse", tracked)
        if NAME in git.line("ls-tree", "--name-only", parent).split():
            there = git("cat-file", "blob", f"{parent}:{NAME}")
        if here == there:
            return None
    if not here.startswith(there) or (here and not here.endswith(b"\n")):
        raise RuntimeError("the evening ledger here does not continue the uploaded one, so it was not uploaded")
    lines = here[len(there):].count(b"\n")

    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        if parent:
            git("read-tree", parent, index=index)
        else:
            note = git.line("hash-object", "-w", "--no-filters", "--stdin", data=NOTE)
            git("update-index", "--add", "--cacheinfo", f"100644,{note},README.md", index=index)
        if here:
            blob = git.line("hash-object", "-w", "--no-filters", "--stdin", data=here)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{NAME}", index=index)
        tree = git.line("write-tree", index=index)
    if parent and git.line("diff-tree", "-r", "--name-only", parent, tree) != NAME:
        raise RuntimeError("the upload would have changed more than the evening ledger, so it was stopped")
    message = f"Evening ledger: {lines} new line{'s' if lines > 1 else ''}" if lines else "The record of the evening forecast starts here"
    commit = git.line("commit-tree", tree, *(["-p", parent] if parent else []), "-m", message)
    git("push", "--quiet", remote, f"{commit}:refs/heads/{BRANCH}")
    return f"{lines} evening ledger line{'s' if lines > 1 else ''} uploaded" if lines else f"branch {BRANCH} started"
