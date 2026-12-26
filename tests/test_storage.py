"""The disk check must pass a good disk and name what a bad one does not do."""
import os

import pytest

from gridcast import live, storage


def test_a_local_disk_keeps_every_promise_and_nothing_is_left_behind(tmp_path):
    assert storage.broken_promises(tmp_path) == [] and list(tmp_path.iterdir()) == []


def no_links(draft, final):
    raise PermissionError("Operation not permitted")  # what a mounted S3 bucket says to os.link


@pytest.mark.parametrize("name_once, said", [
    (os.replace, "a saved file can be replaced"),
    (no_links, "cannot be saved under its final name"),
    (lambda draft, final: final.write_bytes(draft.read_bytes()), "does not get its final name"),
])
def test_a_disk_that_does_not_keep_a_saved_file_is_noticed(tmp_path, monkeypatch, name_once, said):
    monkeypatch.setattr(live, "_name_once", name_once)
    assert any(said in p for p in storage.broken_promises(tmp_path)) and list(tmp_path.iterdir()) == []


def refuse(f):
    raise OSError("Function not implemented")


@pytest.mark.parametrize("locks, said", [
    ((lambda f: None, lambda f: None), "two runs can hold the lock at once"),
    ((refuse, lambda f: None), "there are no locks"),
])
def test_a_disk_without_working_locks_is_noticed(tmp_path, monkeypatch, locks, said):
    monkeypatch.setattr(live, "_locks", lambda: locks)
    found = storage.broken_promises(tmp_path)
    assert len(found) == 1 and said in found[0] and list(tmp_path.iterdir()) == []


def test_a_lock_that_stays_is_noticed(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "_other_process_gets", lambda lock: False)
    assert storage.broken_promises(tmp_path) == ["a lock is not free again after its run"]
