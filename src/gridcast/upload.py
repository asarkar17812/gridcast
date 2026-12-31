"""Upload the ledger, and nothing else, to the project's git remote.

Showing when a forecast was made needs a copy of its checksum in other hands before the
day begins. So after each run the ledger's new lines are committed and pushed.

The commit is built directly on the remote's newest version with only the ledger replaced.
Unfinished work, other local commits and the private daily files therefore cannot slip in.
Nothing is ever force-pushed, and a ledger that does not continue the uploaded one is refused.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
import time
from pathlib import Path

from gridcast.ingestion import bronze

LEDGER = "forecasts/ledger.jsonl"


class Git:
    def __init__(self, root: Path):
        self.root = root

    def __call__(self, *arguments: str, data: bytes | None = None, index: str | None = None) -> bytes:
        # it runs unattended: fail instead of asking for a sign-in, and open no window
        env = os.environ | {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"} | ({"GIT_INDEX_FILE": index} if index else {})
        # core.fsync: what git writes is on the disk before anything refers to it. A computer that stops a moment later would otherwise
        # leave empty files behind, and every later upload would fail on them
        r = subprocess.run(["git", "-C", str(self.root), "-c", "core.fsync=all", *arguments], input=data if data is not None else b"", capture_output=True, env=env,
                           timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode:
            raise RuntimeError(f"git {arguments[0]}: {r.stderr.decode('utf-8', 'replace').strip()[-300:]}")
        return r.stdout

    def line(self, *arguments: str, **options) -> str:
        return self(*arguments, **options).decode().strip()


def blob_id(data: bytes) -> str:
    """The name git gives a file with this content. Worked out here, so that comparing a folder with a branch starts no git for each file."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def clear_old_lock(git: Git, remote: str, branch: str) -> None:
    """A git that was killed can leave the lock of this branch's own name behind, which would stop every later upload.
    No upload takes ten minutes, so an older one is nobody's."""
    lock = git.root / git.line("rev-parse", "--git-common-dir") / "refs" / "remotes" / remote / f"{branch}.lock"
    try:
        if lock.exists() and time.time() - lock.stat().st_mtime > 600:
            lock.unlink()
    except OSError:
        pass  # the upload itself will say what is wrong


def ledger(root: Path = bronze.ROOT, remote: str = "origin", branch: str = "main") -> str | None:
    """Upload new ledger lines. Returns what was done, or None if there was nothing new."""
    git, tracked = Git(root), f"refs/remotes/{remote}/{branch}"
    clear_old_lock(git, remote, branch)
    git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", remote, f"+refs/heads/{branch}:{tracked}")
    parent, here = git.line("rev-parse", tracked), (root / LEDGER).read_bytes()
    there = git("cat-file", "blob", f"{parent}:{LEDGER}")
    if here == there:
        return None
    if not here.startswith(there) or not here.endswith(b"\n"):
        raise RuntimeError("the ledger here does not continue the uploaded one, so it was not uploaded")
    lines = here[len(there) :].count(b"\n")

    blob = git.line("hash-object", "-w", "--no-filters", "--stdin", data=here)
    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        git("read-tree", parent, index=index)
        git("update-index", "--cacheinfo", f"100644,{blob},{LEDGER}", index=index)
        tree = git.line("write-tree", index=index)
    if git.line("diff-tree", "-r", "--name-only", parent, tree) != LEDGER:
        raise RuntimeError("the upload would have changed more than the ledger, so it was stopped")
    commit = git.line("commit-tree", tree, "-p", parent, "-m", f"Daily ledger: {lines} new line{'s' if lines > 1 else ''}")
    git("push", "--quiet", remote, f"{commit}:refs/heads/{branch}")
    done = f"{lines} ledger line{'s' if lines > 1 else ''} uploaded"

    # keep this computer's branch in step, if it had nothing of its own. The lines are public by now, so trouble here is only told
    try:
        if git.line("rev-parse", f"refs/heads/{branch}") != parent:
            return done + f"; the local {branch} differs from {remote}'s and was left alone"
        git("update-ref", f"refs/heads/{branch}", commit, parent)
        if git.line("rev-parse", "--symbolic-full-name", "HEAD") == f"refs/heads/{branch}":
            git("reset", "--quiet", "--", LEDGER)
    except RuntimeError as exc:
        return done + f"; the local {branch} was not brought along: {exc}"
    return done
