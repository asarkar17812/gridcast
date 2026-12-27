"""Publish the evening forecast's ledger, and nothing else, on a branch of its own.

Showing when an evening forecast was made needs a copy of its checksum in other hands before the day begins. So after each
evening run the ledger's new lines are committed and pushed to the branch ``evening-record``, which holds that one file and a
note. GitHub's own time of each push then dates the lines.

It never pushes to the main branch and never reads or changes anything there, so it cannot get in the way of the daily
ledger's upload, however the two runs fall together. Nothing is ever force-pushed, and a ledger that does not continue the
uploaded one is refused. The forecasts themselves stay on this computer.

``keep`` saves GitHub's own list of the pushes to that branch in ``data/evening/uploads.jsonl``, in case GitHub ever stops
listing old ones, and gives each pushed commit a name so that git never throws it away.
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

from gridcast import evening_run
from gridcast.arrival import REPOSITORY
from gridcast.ingestion import bronze
from gridcast.upload import Git

BRANCH, NAME = "evening-record", "ledger.jsonl"
NOTE = b"""# Gridcast: the record of the evening forecast

This branch holds one file, `ledger.jsonl`: one line for each evening forecast of New York City's load, with the time it was
made and checksums of the forecast and of what it was made from. A program adds the new lines every evening, so the time
GitHub gives each upload shows when a line became public. The forecasts themselves are not published.

What the lines mean, and how the forecast will be judged, is on the main branch in `docs/evening_forecast.md`.
"""


def _clear_old_lock(git: Git, remote: str, branch: str = BRANCH) -> None:
    """A git that was killed can leave the lock of this branch's own name behind, which would stop every later upload.
    No upload takes ten minutes, so an older one is nobody's."""
    lock = git.root / git.line("rev-parse", "--git-common-dir") / "refs" / "remotes" / remote / f"{branch}.lock"
    try:
        if lock.exists() and time.time() - lock.stat().st_mtime > 600:
            lock.unlink()
    except OSError:
        pass  # the upload itself will say what is wrong


def ledger(root: Path = bronze.ROOT, remote: str = "origin", branch: str = BRANCH, path: Path | None = None, note: bytes = NOTE) -> str | None:
    """Upload new lines of a ledger to its branch. Returns what was done, or None if there was nothing new.

    Without further arguments it is the evening forecast's ledger. The same-day forecast gives its own branch, file and note."""
    git, tracked, path = Git(root), f"refs/remotes/{remote}/{branch}", path or evening_run.ledger_path()
    _clear_old_lock(git, remote, branch)
    here, parent, there = path.read_bytes() if path.exists() else b"", None, b""
    if git.line("ls-remote", "--heads", remote, f"refs/heads/{branch}"):
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", remote, f"+refs/heads/{branch}:{tracked}")
        parent = git.line("rev-parse", tracked)
        if NAME in git.line("ls-tree", "--name-only", parent).split():
            there = git("cat-file", "blob", f"{parent}:{NAME}")
        if here == there:
            return None
    if not here.startswith(there) or (here and not here.endswith(b"\n")):
        raise RuntimeError("the ledger here does not continue the uploaded one, so it was not uploaded")
    lines = here[len(there):].count(b"\n")

    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        if parent:
            git("read-tree", parent, index=index)
        else:
            blob = git.line("hash-object", "-w", "--no-filters", "--stdin", data=note)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},README.md", index=index)
        if here:
            blob = git.line("hash-object", "-w", "--no-filters", "--stdin", data=here)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{NAME}", index=index)
        tree = git.line("write-tree", index=index)
    if parent and git.line("diff-tree", "-r", "--name-only", parent, tree) != NAME:
        raise RuntimeError("the upload would have changed more than the ledger, so it was stopped")
    kind = branch.split("-")[0]
    message = f"{kind.capitalize()} ledger: {lines} new line{'s' if lines > 1 else ''}" if lines else "The record starts here"
    commit = git.line("commit-tree", tree, *(["-p", parent] if parent else []), "-m", message)
    git("push", "--quiet", remote, f"{commit}:refs/heads/{branch}")
    return f"{lines} {kind} ledger line{'s' if lines > 1 else ''} uploaded" if lines else f"branch {branch} started"


# --- when each line became public ---------------------------------------------


def listed(known: frozenset = frozenset(), branch: str = BRANCH) -> list[dict]:
    """GitHub's own list of the pushes to the branch, oldest first. With ``known`` ids, only as far back as a page that holds one."""
    url, params, out = f"https://api.github.com/repos/{REPOSITORY}/activity", {"ref": f"refs/heads/{branch}", "per_page": 100}, []
    while url:
        reply = bronze.get(url, params)
        page = [{k: u[k] for k in ("id", "timestamp", "activity_type", "after")} for u in reply.json()]
        out += page
        url, params = None if known & {u["id"] for u in page} else reply.links.get("next", {}).get("url"), None
    return out[::-1]


def saved(place: Path | None = None) -> list[dict]:
    return [u for _, u in bronze.read_jsonl((place or evening_run.home()) / "uploads.jsonl")]


def keep(root: Path = bronze.ROOT, branch: str = BRANCH, place: Path | None = None) -> int:
    """Save what GitHub lists and is not saved yet. Returns how many pushes were new."""
    place = place or evening_run.home()
    have = frozenset(u["id"] for u in saved(place))
    new, git = [u for u in listed(have, branch) if u["id"] not in have], Git(root)
    for u in new:
        if u["after"].strip("0"):
            try:
                git("update-ref", f"refs/uploads/{branch.split('-')[0]}/{u['id']}", u["after"])
            except RuntimeError:
                pass  # the commit is not here; its time is still worth keeping
        bronze.append_jsonl(place / "uploads.jsonl", u)
    return len(new)


def first_seen(root: Path = bronze.ROOT, remote: str = "origin", branch: str = BRANCH, place: Path | None = None) -> tuple[dict[bytes, object], str | None]:
    """GitHub's time of the first push that held each ledger line, from its list now and the list saved here; and what went
    wrong, if GitHub could not be asked. The times are text, as GitHub gives them."""
    git, problem, now = Git(root), None, []
    try:
        now = listed(frozenset(), branch)
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", remote, f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}")
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:  # requests' errors are OSErrors too
        problem = f"GitHub's list of the pushes to the branch {branch} could not be read ({exc})"
    seen: dict[bytes, object] = {}
    for push in sorted({u["id"]: u for u in [*saved(place), *now]}.values(), key=lambda u: u["timestamp"]):
        try:
            text = git("cat-file", "blob", f"{push['after']}:{NAME}")
        except RuntimeError:  # the first push held only the note, or the commit is not here
            continue
        for line in text.splitlines():
            seen.setdefault(line, push["timestamp"])
    return seen, problem
