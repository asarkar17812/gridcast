"""The remote here is a second repository on the same disk."""
import os
import shutil
import subprocess
import time

import pytest

from gridcast import upload

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
LEDGER = upload.LEDGER


def git(folder, *arguments):
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def place(tmp_path, monkeypatch):
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Tester")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "tester@example.com")
    here, there = tmp_path / "here", tmp_path / "there" / ".git"  # git 3 refuses a bare repository in a folder of any other name
    subprocess.run(["git", "init", "--quiet", "--bare", "-b", "main", str(there)], check=True)
    subprocess.run(["git", "init", "--quiet", "-b", "main", str(here)], check=True)
    (here / "forecasts").mkdir()
    (here / LEDGER).write_bytes(b"one\n")
    (here / "code.py").write_bytes(b"x = 1\n")
    (here / ".gitattributes").write_bytes(b"forecasts/ledger.jsonl -text\n")
    (here / ".gitignore").write_bytes(b"forecasts/*.csv\n")
    git(here, "add", ".")
    git(here, "commit", "--quiet", "-m", "start")
    git(here, "remote", "add", "origin", str(there))
    git(here, "push", "--quiet", "-u", "origin", "main")
    return here, there


def add_line(here, text="two"):
    with (here / LEDGER).open("ab") as f:
        f.write(text.encode() + b"\n")


def uploaded(there, path=LEDGER):
    return subprocess.run(["git", "-C", str(there), "show", f"main:{path}"], check=True, capture_output=True).stdout


def test_new_lines_are_uploaded_and_this_computer_stays_in_step(place):
    here, there = place
    assert upload.ledger(here) is None
    (here / "forecasts" / "2027-01-01.main.csv").write_text("private")
    add_line(here)
    assert upload.ledger(here) == "1 ledger line uploaded"
    assert uploaded(there) == b"one\ntwo\n" and "csv" not in git(there, "ls-tree", "-r", "--name-only", "main")
    assert git(here, "status", "--porcelain") == "" and git(here, "rev-parse", "main") == git(there, "rev-parse", "main")
    assert upload.ledger(here) is None and git(there, "rev-list", "--count", "main") == "2"


def test_unfinished_work_and_other_commits_are_not_uploaded(place):
    here, there = place
    (here / "code.py").write_bytes(b"x = 2\n")
    git(here, "commit", "--quiet", "-am", "not ready")
    (here / "code.py").write_bytes(b"x = 3\n")
    (here / "secret.txt").write_text("mine")
    git(here, "add", "secret.txt")
    before = git(here, "rev-parse", "main"), git(here, "status", "--porcelain")
    add_line(here)
    assert "left alone" in upload.ledger(here)
    add_line(here, "three")
    assert "1 ledger line uploaded" in upload.ledger(here)  # and it goes on working while the two differ
    assert uploaded(there) == b"one\ntwo\nthree\n" and uploaded(there, "code.py") == b"x = 1\n"
    assert set(git(there, "log", "--name-only", "--format=", "main~2..main").split()) == {LEDGER}
    assert git(here, "rev-parse", "main") == before[0] and "secret.txt" in git(here, "status", "--porcelain")
    assert (here / "code.py").read_bytes() == b"x = 3\n"


def test_an_edit_made_on_the_website_is_kept(place, tmp_path):
    here, there = place
    web = tmp_path / "web"
    subprocess.run(["git", "clone", "--quiet", str(there), str(web)], check=True)
    (web / "code.py").write_bytes(b"x = 9\n")
    git(web, "commit", "--quiet", "-am", "on the website")
    git(web, "push", "--quiet")
    add_line(here)
    assert "uploaded" in upload.ledger(here)
    assert uploaded(there, "code.py") == b"x = 9\n" and uploaded(there) == b"one\ntwo\n"


@pytest.mark.parametrize("damage", [b"", b"on", b"ONE\ntwo\n", b"one\ntw"])
def test_a_shortened_edited_or_cut_off_ledger_is_refused(place, damage):
    here, there = place
    (here / LEDGER).write_bytes(damage)
    with pytest.raises(RuntimeError, match="does not continue"):
        upload.ledger(here)
    assert uploaded(there) == b"one\n" and git(there, "rev-list", "--count", "main") == "1"


def test_an_unreachable_remote_is_an_error_and_the_next_run_catches_up(place):
    here, there = place
    away = there.with_name("away.git")
    there.rename(away)
    add_line(here)
    with pytest.raises(RuntimeError, match="git fetch"):
        upload.ledger(here)
    add_line(here, "three")
    away.rename(there)
    assert upload.ledger(here) == "2 ledger lines uploaded" and uploaded(there) == b"one\ntwo\nthree\n"


def test_a_lock_that_a_killed_git_left_behind_does_not_stop_later_uploads(place):
    here, there = place
    add_line(here)
    upload.ledger(here)
    lock = here / ".git" / "refs" / "remotes" / "origin" / "main.lock"
    lock.write_bytes(b"")  # git was killed while it wrote where the uploaded version stands
    add_line(here, "three")
    assert "uploaded" in upload.ledger(here)  # nothing new to fetch yet, but from now on there is
    add_line(here, "four")
    with pytest.raises(RuntimeError, match="File exists"):
        upload.ledger(here)
    assert lock.exists()  # a lock this fresh may be another upload's, so it is left alone
    old = time.time() - 700
    os.utime(lock, (old, old))
    assert "uploaded" in upload.ledger(here) and not lock.exists() and uploaded(there) == b"one\ntwo\nthree\nfour\n"


@pytest.mark.parametrize("left", ["refs/heads/main.lock", "index.lock"])
def test_an_upload_is_reported_as_done_even_if_the_local_branch_cannot_follow(place, left):
    here, there = place
    (here / ".git" / left).write_bytes(b"")
    add_line(here)
    assert upload.ledger(here).startswith("1 ledger line uploaded; the local main was not brought along")
    add_line(here, "three")
    assert "1 ledger line uploaded" in upload.ledger(here) and uploaded(there) == b"one\ntwo\nthree\n"


def test_git_forces_everything_it_writes_to_the_disk(place):
    assert upload.Git(place[0]).line("config", "core.fsync") == "all"


def test_the_name_of_a_file_is_the_one_git_gives_it(place):
    here, _ = place
    for data in (b"", b"one\n", bytes(range(256)) * 5):
        (here / "x").write_bytes(data)
        assert upload.blob_id(data) == git(here, "hash-object", "--no-filters", "x")


@pytest.fixture
def git_calls(monkeypatch):
    """The first word of every git command that the uploads start."""
    calls, real = [], upload.Git.__call__
    monkeypatch.setattr(upload.Git, "__call__", lambda self, *words, **options: calls.append(words[0]) or real(self, *words, **options))
    return calls
