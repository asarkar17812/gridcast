"""The evening ledger goes to a branch of its own and never near the main branch. The remote is a second repository on the same disk."""
import os
import shutil
import time

import pytest

from gridcast import evening_run, evening_upload, upload
from gridcast.ingestion import bronze
from test_upload import add_line, git, place, uploaded  # noqa: F401

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
BRANCH = evening_upload.BRANCH


@pytest.fixture
def evening(place, monkeypatch):  # noqa: F811
    here, there = place
    monkeypatch.setattr(bronze, "ROOT", here)
    (here / ".gitignore").write_bytes(b"forecasts/*.csv\ndata/evening/\n")
    git(here, "commit", "--quiet", "-am", "the evening folder is private")
    git(here, "push", "--quiet", "origin", "main")
    evening_run.home().joinpath("forecasts").mkdir(parents=True)
    evening_run.home().joinpath("forecasts", "2027-01-12.csv").write_text("private")
    return here, there


def write(*lines):
    evening_run.ledger_path().write_bytes(b"".join(line.encode() + b"\n" for line in lines))


def on_github(there, name="ledger.jsonl"):
    import subprocess
    return subprocess.run(["git", "-C", str(there), "show", f"{BRANCH}:{name}"], check=True, capture_output=True).stdout


def test_new_lines_go_to_their_own_branch_and_nowhere_else(evening):
    here, there = evening
    main = git(there, "rev-parse", "main")
    write("one")
    assert evening_upload.ledger(here) == "1 evening ledger line uploaded"
    assert on_github(there) == b"one\n" and b"evening forecast" in on_github(there, "README.md")
    assert git(there, "ls-tree", "-r", "--name-only", BRANCH).split() == ["README.md", "ledger.jsonl"]  # no forecast, no code
    assert evening_upload.ledger(here) is None
    write("one", "two", "three")
    assert evening_upload.ledger(here) == "2 evening ledger lines uploaded"
    assert on_github(there) == b"one\ntwo\nthree\n" and git(there, "rev-list", "--count", BRANCH) == "2"
    assert git(there, "log", "--name-only", "--format=", f"{BRANCH}~1..{BRANCH}").split() == ["ledger.jsonl"]
    # the main branch, here and there, and this folder's files are as they were
    assert git(there, "rev-parse", "main") == main == git(here, "rev-parse", "main") and git(here, "status", "--porcelain") == ""
    assert git(here, "branch", "--list", BRANCH) == ""


def test_the_branch_can_be_started_before_the_first_forecast(evening):
    here, there = evening
    assert evening_upload.ledger(here) == f"branch {BRANCH} started"
    assert git(there, "ls-tree", "-r", "--name-only", BRANCH).split() == ["README.md"] and evening_upload.ledger(here) is None
    write("one")
    assert evening_upload.ledger(here) == "1 evening ledger line uploaded" and on_github(there) == b"one\n"
    assert git(there, "rev-list", "--count", BRANCH) == "2"


@pytest.mark.parametrize("lines", [("changed", "two"), ("one",), ()])
def test_a_ledger_that_does_not_continue_the_uploaded_one_is_refused(evening, lines):
    here, there = evening
    write("one", "two")
    evening_upload.ledger(here)
    before = git(there, "rev-parse", BRANCH)
    write(*lines)
    with pytest.raises(RuntimeError, match="does not continue"):
        evening_upload.ledger(here)
    assert git(there, "rev-parse", BRANCH) == before


def test_a_line_cut_off_by_a_crash_is_not_uploaded(evening):
    here, there = evening
    evening_run.ledger_path().write_bytes(b'one\n{"day": "2027-01-1')
    with pytest.raises(RuntimeError, match="does not continue"):
        evening_upload.ledger(here)
    assert git(there, "branch", "--list", BRANCH) == ""


def test_the_two_uploads_never_meet(evening):
    """Whichever runs first, the other still goes through, because they push to different branches."""
    here, there = evening
    write("one")
    add_line(here)  # a new line of the daily ledger, not uploaded yet
    assert evening_upload.ledger(here) == "1 evening ledger line uploaded"
    assert upload.ledger(here) == "1 ledger line uploaded" and uploaded(there) == b"one\ntwo\n"
    add_line(here, "three")
    assert upload.ledger(here) == "1 ledger line uploaded"
    write("one", "two")
    assert evening_upload.ledger(here) == "1 evening ledger line uploaded"
    assert git(there, "rev-list", "--count", "main") == "4" and git(there, "rev-list", "--count", BRANCH) == "2"
    assert "ledger.jsonl" not in git(there, "ls-tree", "--name-only", "main").split()


# --- when each line became public ---------------------------------------------


def pushes(there, *times):
    """What GitHub would list: one push for each commit of the branch, oldest first, at the given times."""
    commits = git(there, "rev-list", "--reverse", BRANCH).split()
    return [{"id": i + 1, "timestamp": when, "activity_type": "push", "after": commit} for i, (commit, when) in enumerate(zip(commits, times))]


def test_githubs_list_is_kept_here_and_still_dates_a_line_when_github_forgets(evening, monkeypatch):
    here, there = evening
    write("one")
    evening_upload.ledger(here)
    write("one", "two")
    evening_upload.ledger(here)
    listed = pushes(there, "2027-01-11T21:11:00Z", "2027-01-12T21:11:00Z")
    monkeypatch.setattr(evening_upload, "listed", lambda known=frozenset(): listed)
    assert evening_upload.keep(here) == 2 and evening_upload.keep(here) == 0
    assert git(here, "rev-parse", "refs/uploads/evening/1") == listed[0]["after"] and len(evening_upload.saved()) == 2
    seen, problem = evening_upload.first_seen(here)
    assert problem is None and seen == {b"one": "2027-01-11T21:11:00Z", b"two": "2027-01-12T21:11:00Z"}
    monkeypatch.setattr(evening_upload, "listed", lambda known=frozenset(): listed[1:])  # GitHub lists only the newest push
    assert evening_upload.first_seen(here)[0][b"one"] == "2027-01-11T21:11:00Z"

    def down(known=frozenset()):
        raise OSError("no network")

    monkeypatch.setattr(evening_upload, "listed", down)
    seen, problem = evening_upload.first_seen(here)
    assert "could not be read" in problem and seen[b"two"] == "2027-01-12T21:11:00Z"
    assert git(here, "status", "--porcelain") == "" and git(here, "rev-parse", "main") == git(there, "rev-parse", "main")


def test_a_lock_that_a_killed_git_left_behind_does_not_stop_later_uploads(evening):
    here, there = evening
    write("one")
    evening_upload.ledger(here)
    lock = here / ".git" / "refs" / "remotes" / "origin" / f"{BRANCH}.lock"
    lock.write_bytes(b"")
    write("one", "two")
    try:
        evening_upload.ledger(here)
    except RuntimeError:
        pass
    assert lock.exists()  # a lock this fresh may be another upload's, so it is left alone
    old = time.time() - 1200
    os.utime(lock, (old, old))
    write("one", "two", "three")
    assert "uploaded" in evening_upload.ledger(here) and not lock.exists() and on_github(there) == b"one\ntwo\nthree\n"
