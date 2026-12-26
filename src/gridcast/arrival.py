"""When each ledger line reached GitHub, by GitHub's clock and not this computer's.

GitHub lists every upload to a public repository, with its time and the commit it brought.
The commit fixes the ledger's content, so a line arrived with the first upload whose ledger
holds it. Anyone can check that against the repository's activity page.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from gridcast import live
from gridcast.ingestion import bronze
from gridcast.upload import LEDGER, Git

REPOSITORY = "asarkar17812/gridcast"  # fixed, so that a fork or another remote is judged by the same list


def listed(known: frozenset = frozenset()) -> list[dict]:
    """GitHub's own list of uploads to the main branch, oldest first. With ``known`` ids, only as far back as a page that holds one."""
    url, params, out = f"https://api.github.com/repos/{REPOSITORY}/activity", {"ref": "refs/heads/main", "per_page": 100}, []
    while url:
        r = bronze.get(url, params)
        page = [{k: u[k] for k in ("id", "timestamp", "activity_type", "after")} for u in r.json()]
        out += page
        url, params = None if known & {u["id"] for u in page} else r.links.get("next", {}).get("url"), None
    return out[::-1]


def saved() -> list[dict]:
    return [u for _, u in bronze.read_jsonl(live.LIVE / "uploads.jsonl")]


def keep(root: Path = bronze.ROOT) -> int:
    """Save what GitHub lists and is not saved yet, in case it ever stops listing it. Returns how many were new.

    Each commit gets a name of its own, so git never throws it away, not even after a forced upload.
    """
    have = frozenset(u["id"] for u in saved())
    new = [u for u in listed(have) if u["id"] not in have]
    git = Git(root)
    for u in new:
        if u["after"].strip("0"):
            try:
                git("update-ref", f"refs/uploads/{u['id']}", u["after"])
            except RuntimeError:
                pass  # the commit is not here (yet); its time is still worth keeping
        bronze.append_jsonl(live.LIVE / "uploads.jsonl", u)
    return len(new)


def first_seen(uploads: list[dict], root: Path = bronze.ROOT) -> tuple[dict[bytes, pd.Timestamp], list[dict]]:
    """The time of the first upload that held each ledger line, and the uploads whose commit is not here."""
    uploads = sorted((u for u in uploads if u["after"].strip("0")), key=lambda u: pd.Timestamp(u["timestamp"]))
    seen, missing = {}, []
    for start in range(0, len(uploads), 50):  # a few at a time: by the end of a year each holds a megabyte
        some = uploads[start : start + 50]
        reply = Git(root)("cat-file", "--batch", data="".join(f"{u['after']}:{LEDGER}\n" for u in some).encode())
        for u in some:
            head, _, reply = reply.partition(b"\n")
            if head.endswith(b" missing"):
                missing.append(u)
                continue
            size = int(head.split()[-1])
            for line in reply[:size].splitlines():
                seen.setdefault(line, pd.Timestamp(u["timestamp"]))
            reply = reply[size + 1 :]
    # git says the same when the commit is here but holds no ledger: that upload is read, and brought no line
    known = Git(root)("cat-file", "--batch-check", data="".join(f"{u['after']}\n" for u in missing).encode()).splitlines()
    return seen, [u for u, answer in zip(missing, known) if answer.endswith(b" missing")]


class Record:
    """What is known now about when ledger lines reached GitHub."""

    def __init__(self, root: Path = bronze.ROOT):
        self.problem, now = None, []
        try:
            now = listed()
        except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:  # requests' errors are OSErrors too
            self.problem = f"GitHub's list of uploads could not be read ({exc})"
        ids, kept = {u["id"] for u in now}, saved()
        try:
            self.now, self.unreadable = first_seen(now, root)
            if more := [u for u in kept if u["id"] not in ids]:
                self.all, self.unreadable = first_seen(now + more, root)
            else:
                self.all = self.now
        except (RuntimeError, OSError) as exc:  # not a git checkout
            self.now, self.all, self.unreadable = {}, {}, []
            self.problem = f"the uploaded ledgers cannot be read here ({exc})"

    def before(self, line: bytes, moment: pd.Timestamp) -> bool | None:
        """Was the line on GitHub before ``moment``? None if that cannot be told now."""
        when = self.all.get(line)
        if when is not None and when < moment:
            return True
        # an upload that cannot be read here may have held the line, if it came after the line was made: the day before
        if self.problem or any(moment - pd.Timedelta(days=2) < pd.Timestamp(u["timestamp"]) < moment for u in self.unreadable):
            return None
        return False

    def only_saved(self, line: bytes, moment: pd.Timestamp) -> bool:
        """True if that rests on the list saved here, because GitHub does not show it (any more)."""
        return bool(self.before(line, moment)) and not (line in self.now and self.now[line] < moment)
