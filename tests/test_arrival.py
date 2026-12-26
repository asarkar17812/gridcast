"""GitHub's list of uploads is made up here; the commits it names are real ones on this disk."""
import json
import shutil
import subprocess

import pandas as pd
import pytest
import requests

from gridcast import arrival, live
from gridcast.upload import LEDGER

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="needs git")


class GitHub:
    def __init__(self, folder):
        self.folder, self.uploads, self.page, self.asked, self.down = folder, [], 100, [], False

    def git(self, *arguments):
        return subprocess.run(["git", "-C", str(self.folder), *arguments], check=True, capture_output=True, text=True).stdout.strip()

    def upload(self, ledger, when, kind="push"):
        """Commit this ledger and list it as uploaded at ``when``, New York time."""
        (self.folder / LEDGER).write_bytes(ledger)
        self.git("commit", "--quiet", "--allow-empty", "-am", "x")
        self.listed(self.git("rev-parse", "HEAD"), when, kind)

    def listed(self, commit, when, kind="push"):
        stamp = pd.Timestamp(when, tz=live.EASTERN).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
        self.uploads.insert(0, {"id": len(self.uploads) + 1, "timestamp": stamp, "activity_type": kind, "before": "0" * 40, "after": commit, "ref": "refs/heads/main"})

    def get(self, url, params=None):
        """Newest first, in pages, as GitHub does it."""
        if self.down:
            raise requests.ConnectionError("down")
        assert url.startswith("https://api.github.com/repos/someone/project/activity")
        assert (params is None) == ("from=" in url) and (params is None or params["ref"] == "refs/heads/main")
        start = int(url.split("from=")[1]) if "from=" in url else 0
        self.asked.append(start)
        r = requests.Response()
        r.status_code, r._content = 200, json.dumps(self.uploads[start : start + self.page]).encode()
        if start + self.page < len(self.uploads):
            r.headers["Link"] = f'<https://api.github.com/repos/someone/project/activity?from={start + self.page}>; rel="next"'
        return r


@pytest.fixture
def github(tmp_path, monkeypatch):
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Tester")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "tester@example.com")
    folder = tmp_path / "here"
    (folder / "forecasts").mkdir(parents=True)
    (folder / ".gitattributes").write_bytes(b"forecasts/ledger.jsonl -text\n")
    (folder / LEDGER).write_bytes(b"")
    here = GitHub(folder)
    subprocess.run(["git", "init", "--quiet", "-b", "main", str(folder)], check=True)
    here.git("add", ".")
    here.git("commit", "--quiet", "-m", "start")
    monkeypatch.setattr(arrival, "REPOSITORY", "someone/project")
    monkeypatch.setattr(arrival.bronze, "get", here.get)
    monkeypatch.setattr(live, "LIVE", tmp_path / "live")
    return here


def midnight(day):
    return pd.Timestamp(day, tz=live.EASTERN)


def test_a_line_arrives_with_the_first_upload_that_holds_it(github):
    github.upload(b"one\n", "2027-02-09 09:31")
    github.upload(b"one\ntwo\n", "2027-02-10 00:00")
    github.upload(b"one\ntwo\nthree\n", "2027-02-10 23:59")
    record = arrival.Record(github.folder)
    assert record.problem is None and record.unreadable == []
    assert record.before(b"one", midnight("2027-02-10")) and record.before(b"three", midnight("2027-02-11"))
    assert record.before(b"two", midnight("2027-02-10")) is False  # midnight itself is too late
    assert record.before(b"four", midnight("2027-02-10")) is False


def test_an_edited_line_does_not_inherit_the_time_of_the_one_it_replaced(github):
    github.upload(b"one\ntwo\n", "2027-02-09 09:31")
    github.upload(b"one\nTWO\n", "2027-02-10 08:00", "force_push")
    record = arrival.Record(github.folder)
    assert record.before(b"one", midnight("2027-02-10")) and record.before(b"TWO", midnight("2027-02-10")) is False


@pytest.mark.parametrize("day, minute_before", [("2027-03-14", "2027-03-14 04:59:59"), ("2027-03-15", "2027-03-15 03:59:59"), ("2027-11-08", "2027-11-08 04:59:59")])
def test_midnight_is_new_yorks_around_clock_changes(github, day, minute_before):
    github.upload(b"one\n", pd.Timestamp(minute_before, tz="UTC").tz_convert(live.EASTERN).tz_localize(None))
    assert arrival.Record(github.folder).before(b"one", midnight(day))
    assert not arrival.Record(github.folder).before(b"one", midnight(day) - pd.Timedelta(seconds=1))


def test_every_page_is_read_and_a_daily_run_stops_at_what_it_has(github):
    github.page = 2
    for i in range(5):
        github.upload(b"line\n" * (i + 1), f"2027-02-0{i + 1} 09:31")
    assert [u["id"] for u in arrival.listed()] == [1, 2, 3, 4, 5] and github.asked == [0, 2, 4]
    assert arrival.keep(github.folder) == 5 and arrival.keep(github.folder) == 0
    github.asked.clear()
    github.upload(b"more\n", "2027-02-06 09:31")
    assert arrival.keep(github.folder) == 1 and github.asked == [0] and [u["id"] for u in arrival.saved()] == [1, 2, 3, 4, 5, 6]


def test_without_github_the_saved_list_can_confirm_but_never_rule_out(github):
    github.upload(b"one\n", "2027-02-09 09:31")
    arrival.keep(github.folder)
    github.upload(b"one\ntwo\n", "2027-02-10 09:31")
    github.down = True
    record = arrival.Record(github.folder)
    assert "could not be read" in record.problem
    assert record.before(b"one", midnight("2027-02-10")) and record.only_saved(b"one", midnight("2027-02-10"))
    assert record.before(b"two", midnight("2027-02-11")) is None


@pytest.mark.parametrize("answer", [{"message": "moved"}, None, ["a"], [{"id": 1}]])
def test_an_unexpected_answer_is_a_problem_and_not_a_crash(github, monkeypatch, answer):
    reply = requests.Response()
    reply.status_code, reply._content = 200, json.dumps(answer).encode()
    monkeypatch.setattr(arrival.bronze, "get", lambda *a: reply)
    assert "could not be read" in arrival.Record(github.folder).problem


def test_what_github_no_longer_lists_counts_and_is_marked(github):
    github.upload(b"one\n", "2027-02-09 09:31")
    arrival.keep(github.folder)
    github.upload(b"one\ntwo\n", "2027-02-10 09:31")
    del github.uploads[-1]
    record = arrival.Record(github.folder)
    assert record.problem is None and record.before(b"one", midnight("2027-02-10")) and record.only_saved(b"one", midnight("2027-02-10"))
    assert record.before(b"two", midnight("2027-02-11")) and not record.only_saved(b"two", midnight("2027-02-11"))


def test_a_commit_that_is_not_here_leaves_the_question_open(github):
    github.upload(b"one\n", "2027-02-09 09:31")
    github.listed("0" * 40, "2027-02-09 10:00", "branch_deletion")
    github.listed("ab" * 20, "2027-02-10 08:00")
    github.listed("cd" * 20, "2027-01-02 08:00")  # long before: it cannot have held these lines
    github.upload(b"one\ntwo\n", "2027-02-11 11:00")
    record = arrival.Record(github.folder)
    assert len(record.unreadable) == 2 and record.before(b"one", midnight("2027-02-10")) and record.before(b"two", midnight("2027-02-12"))
    assert record.before(b"two", midnight("2027-02-11")) is None  # the unread upload may have held it
    assert record.before(b"two", midnight("2027-02-10")) is False  # that one came too late as well


def test_an_upload_without_a_ledger_is_not_an_unreadable_one(github):
    github.upload(b"one\n", "2027-02-09 09:31")
    github.git("rm", "--quiet", "--cached", LEDGER)
    github.git("commit", "--quiet", "-m", "lost")
    github.listed(github.git("rev-parse", "HEAD"), "2027-02-09 10:00")
    record = arrival.Record(github.folder)
    assert record.unreadable == [] and record.before(b"one", midnight("2027-02-10")) and record.before(b"two", midnight("2027-02-10")) is False


def test_a_forced_upload_does_not_lose_the_commits_before_it(github):
    start = github.git("rev-parse", "HEAD")
    github.upload(b"one\n", "2027-02-09 09:31")
    first = github.uploads[0]["after"]
    arrival.keep(github.folder)
    github.git("checkout", "--quiet", "--orphan", "new")
    github.upload(b"one\n", "2027-02-20 09:31", "force_push")
    for branch in ("main",):
        github.git("branch", "--quiet", "-D", branch)
    github.git("reflog", "expire", "--expire=now", "--all")
    github.git("gc", "--quiet", "--prune=now")
    assert start and github.git("cat-file", "-t", first) == "commit"
    assert arrival.Record(github.folder).before(b"one", midnight("2027-02-10"))


def test_many_uploads_are_read_in_parts(github, monkeypatch):
    github.upload(b"one\n", "2027-02-09 09:31")
    first = github.uploads[0]["after"]
    for i in range(120):
        github.listed(first, f"2027-02-10 {i // 60:02d}:{i % 60:02d}")
    github.upload(b"one\ntwo\n", "2027-02-11 09:31")
    seen, _ = arrival.first_seen(github.uploads, github.folder)
    assert seen[b"one"] == pd.Timestamp("2027-02-09 14:31", tz="UTC") and seen[b"two"] == pd.Timestamp("2027-02-11 14:31", tz="UTC")


def test_a_copy_without_git_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "LIVE", tmp_path / "live")
    monkeypatch.setattr(arrival, "listed", lambda: [{"id": 1, "timestamp": "2027-02-09T14:31:00Z", "after": "ab" * 20}])
    record = arrival.Record(tmp_path)
    assert record.problem and record.before(b"one", midnight("2027-02-10")) is None
