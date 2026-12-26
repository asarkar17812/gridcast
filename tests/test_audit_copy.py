import json
import sys
from pathlib import Path

import pytest

from gridcast import live, second_copy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_copy  # noqa: E402


@pytest.fixture
def backup(tmp_path, monkeypatch):
    folder = tmp_path / "backup"
    (folder / "history").mkdir(parents=True)
    (folder / "inputs").mkdir()
    monkeypatch.setattr(second_copy, "HISTORY", {"load_inputs": live.sha(b"history")})
    (folder / "history/load_inputs.parquet").write_bytes(b"history")
    previous = None
    ledger = tmp_path / "reference"
    for day in ("2026-12-25", "2026-12-26"):
        entry = {"day": day, "set": "main", "previous_line_sha256": previous}
        for key, path in second_copy.files_of(folder, folder, day, "main").items():
            path.write_bytes(key.encode())
            entry[key] = live.sha(key.encode())
        line = json.dumps(entry).encode()
        previous = live.sha(line)
        with ledger.open("ab") as f:
            f.write(line + b"\n")
    (folder / "inputs/2026-12-25.main.parquet").rename(folder / "inputs/2026-12-25.parquet")
    (folder / "ledger.jsonl").write_bytes(ledger.read_bytes())
    return folder, ledger


def test_old_filename_shared_training_and_independent_ledger(backup):
    folder, ledger = backup
    assert audit_copy.main([str(folder), "--ledger", str(ledger)]) == 0
    assert audit_copy.main([str(folder), "--ledger", str(folder / "ledger.jsonl")]) == 1


@pytest.mark.parametrize("name", ["inputs/2026-12-26.main.parquet", "history/load_inputs.parquet",
                                  "train_2026-12.parquet", "2026-12-25.main.csv"])
def test_equal_length_damage_and_missing_files(backup, name):
    folder, ledger = backup
    path = folder / name
    bad = b"x" * path.stat().st_size
    path.write_bytes(bad)
    assert len(audit_copy.audit(folder, ledger)) == 1
    assert path.read_bytes() == bad
    path.unlink()
    assert len(audit_copy.audit(folder, ledger)) == 1
    assert not path.exists()


def test_lost_tail_and_broken_chain(backup):
    folder, ledger = backup
    first, second = ledger.read_bytes().splitlines()
    copy = folder / "ledger.jsonl"
    copy.write_bytes(first + b"\n")
    assert audit_copy.audit(folder, ledger) == ["checksum mismatch: ledger.jsonl"]
    for path in (copy, ledger):
        path.write_bytes(second + b"\n")
    assert audit_copy.audit(folder, ledger) == ["broken source ledger chain at line 1"]


@pytest.mark.parametrize("bad", [b"", b"null", b"{", b"{}"])
def test_empty_or_invalid_reference_fails(backup, bad):
    folder, ledger = backup
    ledger.write_bytes(bad)
    assert audit_copy.audit(folder, ledger)


def test_retry_requires_one_coherent_attempt(backup):
    folder, ledger = backup
    last = ledger.read_bytes().splitlines()[-1]
    retry = json.loads(last)
    retry.update(previous_line_sha256=live.sha(last), forecast_sha256=live.sha(b"new forecast"),
                 inputs_sha256=live.sha(b"new inputs"))
    for path in (ledger, folder / "ledger.jsonl"):
        with path.open("ab") as f:
            f.write(json.dumps(retry).encode() + b"\n")
    assert audit_copy.audit(folder, ledger) == []  # original complete attempt
    (folder / "2026-12-26.main.csv").write_bytes(b"new forecast")
    assert "no single ledger entry" in audit_copy.audit(folder, ledger)[0]
    (folder / "inputs/2026-12-26.main.parquet").write_bytes(b"new inputs")
    assert audit_copy.audit(folder, ledger) == []
    (folder / "train_2026-12.parquet").write_bytes(b"bad")
    assert audit_copy.audit(folder, ledger)


def test_month_rollover_and_lost_draft_end_to_end(tmp_path, monkeypatch):
    """Synthetic New Year. No network, production data or trained model."""
    from test_live import at, build_world

    x = build_world(tmp_path, monkeypatch.setattr)
    monkeypatch.setattr(second_copy, "HISTORY", {})
    folder = tmp_path / "backup"
    ledger = live.OUT / "ledger.jsonl"
    live.run(wait=False, clock=at("2026-12-30 09:35"))
    assert not second_copy.update(folder)[1]
    december = (folder / "train_2026-12.parquet").read_bytes()
    publish = live._name_once

    def interrupt(draft, final):
        if final.name.endswith(".other.csv"):
            draft.unlink()
            raise OSError("lost draft")
        publish(draft, final)

    with monkeypatch.context() as m:
        m.setattr(live, "_name_once", interrupt)
        with pytest.raises(RuntimeError, match="lost draft"):
            live.run(wait=False, clock=at("2026-12-31 09:35"))
    assert not second_copy.update(folder)[1]
    january = (folder / "train_2027-01.parquet").read_bytes()
    assert january != december and audit_copy.audit(folder, ledger)

    x.loc[x.local_day == "2027-01-01", "iso"] += 5
    retry = live.run(wait=False, clock=at("2026-12-31 10:30"))
    assert [e["set"] for e in retry] == ["other"]
    assert not second_copy.update(folder)[1]
    assert (folder / "train_2026-12.parquet").read_bytes() == december
    assert (folder / "train_2027-01.parquet").read_bytes() == january
    assert not audit_copy.audit(folder, ledger)
    assert second_copy.update(folder) == ([], [])
