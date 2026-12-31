import importlib.util
import os
from pathlib import Path

import pandas as pd
import pytest

from gridcast import live, second_copy
from gridcast.ingestion import bronze


def save(day, name, text):
    data = text.encode()
    live.file_of(day, name).write_bytes(data)
    bronze.append_jsonl(live.OUT / "ledger.jsonl", {"day": day, "set": name, "forecast_sha256": live.sha(data)})


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path / "forecasts")
    monkeypatch.setattr(live, "LIVE", tmp_path / "live")
    monkeypatch.setattr(bronze, "SILVER", tmp_path / "silver")
    monkeypatch.setattr(second_copy, "HISTORY", {})
    live.OUT.mkdir()
    save("2027-02-10", "main", "a,1\n")
    save("2027-02-10", "filter", "b,2\n")
    return tmp_path / "copy"


def same(folder, *names):
    return all((folder / n).read_bytes() == (live.OUT / n).read_bytes() for n in names)


def test_only_new_files_are_copied(folder):
    first = ["2027-02-10.filter.csv", "2027-02-10.main.csv", "ledger.jsonl"]
    assert second_copy.update(folder) == (first, []) and same(folder, *first)
    assert second_copy.update(folder) == ([], [])
    save("2027-02-11", "main", "c,3\n")
    assert second_copy.update(folder) == (["2027-02-11.main.csv", "ledger.jsonl"], [])
    assert same(folder, "2027-02-11.main.csv", *first) and sorted(p.name for p in folder.iterdir()) == sorted([*first, "2027-02-11.main.csv"])


def test_a_damaged_file_is_not_copied_and_never_replaces_a_good_copy(folder):
    second_copy.update(folder)
    live.file_of("2027-02-10", "main").write_bytes(b"damaged")
    save("2027-02-11", "main", "c,3\n")
    live.file_of("2027-02-11", "main").write_bytes(b"")
    copied, problems = second_copy.update(folder)
    assert copied == ["ledger.jsonl"] and len(problems) == 2 and all("does not match the ledger" in p for p in problems)
    assert (folder / "2027-02-10.main.csv").read_bytes() == b"a,1\n" and not (folder / "2027-02-11.main.csv").exists()


def test_lost_files_and_damaged_copies_are_reported(folder):
    second_copy.update(folder)
    live.file_of("2027-02-10", "main").unlink()
    (folder / "2027-02-10.filter.csv").write_bytes(b"damaged")
    assert second_copy.update(folder) == ([], ["2027-02-10.filter.csv differs from its second copy, which was left alone", "2027-02-10.main.csv is missing here, but the second copy has it"])
    (folder / "2027-02-10.main.csv").unlink()
    assert len(second_copy.update(folder)[1]) == 1  # gone from both: nothing the copy can do


@pytest.mark.parametrize("change", [lambda b: b[:-20], lambda b: b.replace(b"main", b"MAIN"), lambda b: b""])
def test_a_shortened_or_edited_ledger_does_not_replace_its_copy(folder, change):
    second_copy.update(folder)
    path = live.OUT / "ledger.jsonl"
    good = path.read_bytes()
    path.write_bytes(change(good))
    assert any("does not continue" in p for p in second_copy.update(folder)[1])
    assert (folder / "ledger.jsonl").read_bytes() == good


def test_the_list_of_upload_times_is_copied_too(folder):
    bronze.append_jsonl(live.LIVE / "uploads.jsonl", {"id": 1})
    assert "uploads.jsonl" in second_copy.update(folder)[0]
    bronze.append_jsonl(live.LIVE / "uploads.jsonl", {"id": 2})
    assert second_copy.update(folder) == (["uploads.jsonl"], []) and (folder / "uploads.jsonl").read_bytes().count(b"\n") == 2
    path = live.LIVE / "uploads.jsonl"
    path.write_bytes(path.read_bytes()[:-4] + b"\n")  # damaged, then the lost entry is fetched again: nothing is lacking
    bronze.append_jsonl(path, {"id": 2})
    assert second_copy.update(folder) == (["uploads.jsonl"], [])
    path.unlink()
    assert second_copy.update(folder) == ([], ["uploads.jsonl does not continue its second copy, which was left alone"])


def test_a_copy_cut_off_half_way_is_finished_next_time(folder, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(second_copy.os, "replace", lambda a, b: (_ for _ in ()).throw(OSError("power cut")))
        copied, problems = second_copy.update(folder)
        assert copied == [] and len(problems) == 3 and all("power cut" in p for p in problems)
    assert not list(folder.glob("*.*"))  # nor a draft: on a full disk it would take the space of the next record
    assert len(second_copy.update(folder)[0]) == 3 and not list(folder.glob("*.part"))


def behind(day, name, text, file=None, table=b"table"):
    """A forecast with the inputs and the training table it was made from."""
    snapshot, training = live.LIVE / "inputs" / (file or f"{day}.{name}.parquet"), live.LIVE / f"train_{day[:7]}.parquet"
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_bytes(f"inputs of {text}".encode())
    training.write_bytes(table)
    live.file_of(day, name).write_bytes(text.encode())
    bronze.append_jsonl(live.OUT / "ledger.jsonl", {"day": day, "set": name, "forecast_sha256": live.sha(text.encode()),
                                                    "inputs_sha256": live.sha(snapshot.read_bytes()), "training_sha256": live.sha(table)})


def test_what_a_forecast_was_made_from_is_copied_too(folder):
    behind("2027-02-11", "main", "c", file="2027-02-11.parquet")  # the first official day has this older name
    behind("2027-02-12", "main", "d")
    copied, problems = second_copy.update(folder)
    assert problems == [] and second_copy.update(folder) == ([], [])
    assert copied[-3:] == ["inputs/2027-02-11.parquet", "inputs/2027-02-12.main.parquet", "train_2027-02.parquet"]
    assert all((folder / n).read_bytes() == (live.LIVE / n).read_bytes() for n in copied[-3:])


def test_damaged_or_lost_inputs_are_reported_and_never_replace_a_good_copy(folder):
    behind("2027-02-11", "main", "c")
    second_copy.update(folder)
    behind("2027-02-12", "main", "d")
    (live.LIVE / "inputs" / "2027-02-12.main.parquet").write_bytes(b"damaged")
    (live.LIVE / "inputs" / "2027-02-11.main.parquet").write_bytes(b"cut")
    (live.LIVE / "train_2027-02.parquet").unlink()
    copied, problems = second_copy.update(folder)
    assert copied == ["2027-02-12.main.csv", "ledger.jsonl"]
    assert problems == ["inputs/2027-02-11.main.parquet differs from its second copy, which was left alone",
                        "inputs/2027-02-12.main.parquet does not match the ledger, so it was not copied",
                        "train_2027-02.parquet is missing here, but the second copy has it"]
    assert (folder / "inputs" / "2027-02-11.main.parquet").read_bytes() == b"inputs of c" and (folder / "train_2027-02.parquet").read_bytes() == b"table"


@pytest.fixture
def history(folder, monkeypatch):
    """Two made-up tables with known checksums. Returns their places here and in the copy."""
    monkeypatch.setattr(second_copy, "HISTORY", {n: live.sha(f"good {n}".encode()) for n in ("joined", "other")})
    bronze.SILVER.mkdir()
    for name in second_copy.HISTORY:
        (bronze.SILVER / f"{name}.parquet").write_bytes(f"good {name}".encode())
    (bronze.SILVER / "unlisted.parquet").write_bytes(b"can be built again")
    return bronze.SILVER / "joined.parquet", folder / "history" / "joined.parquet"


BAD = {"missing": None, "empty": b"", "cut off": b"good j", "changed, same size": b"good JOINED"}


def put(path, data):
    path.unlink() if data is None else path.write_bytes(data)


def test_the_fixed_history_is_copied_once(folder, history):
    assert second_copy.update(folder)[0][-2:] == ["history/joined.parquet", "history/other.parquet"]
    assert second_copy.update(folder) == ([], []) and history[1].read_bytes() == b"good joined"
    assert sorted(p.name for p in history[1].parent.iterdir()) == ["joined.parquet", "other.parquet"]


@pytest.mark.parametrize("bad", BAD.values(), ids=BAD)
def test_bad_history_before_the_first_copy_is_reported_and_not_copied(folder, history, bad):
    here, there = history
    put(here, bad)
    copied, problems = second_copy.update(folder)
    assert "history/other.parquet" in copied and not there.exists()  # the rest is still saved
    said = "is missing" if bad is None else "is not the fixed table"
    assert problems == [f"joined.parquet {said} here, and there is no good second copy"] == second_copy.update(folder)[1]  # every time, not once
    here.write_bytes(b"good joined")
    assert second_copy.update(folder) == (["history/joined.parquet"], [])


@pytest.mark.parametrize("bad", BAD.values(), ids=BAD)
def test_bad_history_later_leaves_the_good_copy_alone(folder, history, bad):
    here, there = history
    second_copy.update(folder)
    put(here, bad)
    copied, problems = second_copy.update(folder)
    assert copied == [] and len(problems) == 1 and problems[0].endswith("here, but the second copy is good")
    assert there.read_bytes() == b"good joined"


@pytest.mark.parametrize("bad", [b for b in BAD.values() if b is not None], ids=[n for n in BAD if n != "missing"])
def test_a_bad_copy_of_the_history_is_never_taken_for_a_good_one(folder, history, bad):
    here, there = history
    second_copy.update(folder)
    there.write_bytes(bad)
    assert second_copy.update(folder) == ([], ["the second copy of joined.parquet is damaged and was left alone"])
    here.write_bytes(bad)  # both damaged alike: they are equal, and that must not reassure
    assert second_copy.update(folder) == ([], ["joined.parquet is not the fixed table here, and there is no good second copy", "the second copy of joined.parquet is damaged and was left alone"])
    here.unlink()
    assert second_copy.update(folder)[1][0] == "joined.parquet is missing here, and there is no good second copy" and there.read_bytes() == bad


def test_the_joined_table_has_the_checksum_noted_when_the_model_was_frozen():
    noted = (Path(__file__).parents[1] / "data" / "audit" / "load_frozen.txt").read_text(encoding="utf-8").splitlines()
    assert [line.split()[0] for line in noted if line.endswith("data/silver/load_inputs.parquet")] == [second_copy.HISTORY["load_inputs"]]


def refuses(monkeypatch, bad):
    """The copy step cannot write files for which ``bad`` is true, as if another program held them or the disk were full."""
    write = second_copy._write_once_complete

    def held(path, data):
        if bad(path):
            raise PermissionError("in use")
        write(path, data)

    monkeypatch.setattr(second_copy, "_write_once_complete", held)


def test_a_full_disk_costs_the_large_files_and_not_the_record(folder, monkeypatch):
    behind("2027-02-11", "main", "c")
    refuses(monkeypatch, lambda path: path.suffix == ".parquet")
    copied, problems = second_copy.update(folder)
    assert same(folder, "2027-02-11.main.csv", "ledger.jsonl") and "ledger.jsonl" in copied
    assert [p.split(" ")[0] for p in problems] == ["inputs/2027-02-11.main.parquet", "train_2027-02.parquet"]


def test_one_file_that_cannot_be_copied_does_not_cost_the_others(folder, history, monkeypatch):
    behind("2027-02-11", "main", "c")
    with monkeypatch.context() as m:
        refuses(m, lambda path: path.name == "2027-02-10.filter.csv")
        copied, problems = second_copy.update(folder)
        assert problems == ["2027-02-10.filter.csv could not be compared or copied: PermissionError('in use')"]
        assert {"2027-02-11.main.csv", "ledger.jsonl", "inputs/2027-02-11.main.parquet", "train_2027-02.parquet", "history/other.parquet"} <= set(copied)
    assert second_copy.update(folder) == (["2027-02-10.filter.csv"], [])


def test_a_drive_that_goes_away_is_said_once(folder, monkeypatch):
    def gone(path, data):
        folder.rmdir()
        raise OSError("device not ready")

    monkeypatch.setattr(second_copy, "_write_once_complete", gone)
    with pytest.raises(OSError, match="device not ready"):
        second_copy.update(folder)


def test_a_copy_that_reads_back_wrong_is_not_kept(folder, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(second_copy.Path, "read_bytes", lambda self, read=Path.read_bytes: read(self)[:-1] if self.suffix == ".part" else read(self))
        copied, problems = second_copy.update(folder)
    assert copied == [] and len(problems) == 3 and "reads back differently" in problems[0] and list(folder.iterdir()) == []
    assert len(second_copy.update(folder)[0]) == 3


def test_a_save_cut_off_at_the_end_does_not_keep_the_earlier_files_from_their_first_copy(folder):
    behind("2027-02-11", "main", "c")
    behind("2027-02-12", "main", "d")
    behind("2027-02-13", "main", "cut off")
    live.file_of("2027-02-13", "main").unlink()  # its ledger line is the last of the month, its file never got its name
    copied, problems = second_copy.update(folder)
    assert problems == [] and copied[-3:] == ["inputs/2027-02-11.main.parquet", "inputs/2027-02-12.main.parquet", "train_2027-02.parquet"]
    assert (folder / "train_2027-02.parquet").read_bytes() == b"table"


def test_a_file_behind_a_finished_forecast_that_is_on_neither_disk_is_reported_every_time(folder):
    behind("2027-02-11", "main", "c")
    behind("2027-02-12", "main", "d")
    (live.LIVE / "inputs" / "2027-02-11.main.parquet").unlink()
    (live.LIVE / "train_2027-02.parquet").unlink()
    copied, problems = second_copy.update(folder)
    assert problems == ["inputs/2027-02-11.main.parquet is missing here and has no second copy: 2027-02-11.main.csv cannot be made again",
                        "train_2027-02.parquet is missing here and has no second copy: 2027-02-11.main.csv and 1 more cannot be made again"]
    assert "inputs/2027-02-12.main.parquet" in copied and "ledger.jsonl" in copied
    assert second_copy.update(folder) == ([], problems)
    live.file_of("2027-02-12", "main").unlink()  # its copy still shows that it was finished
    assert problems[1] in second_copy.update(folder)[1]


def test_nothing_is_missed_of_an_attempt_that_was_never_finished(folder):
    behind("2027-03-01", "main", "cut off")  # the first of its month, so no other forecast needs the table
    live.file_of("2027-03-01", "main").unlink()
    assert second_copy.update(folder)[1] == [] and not (folder / "train_2027-03.parquet").exists()
    (live.LIVE / "train_2027-03.parquet").unlink()
    (live.LIVE / "inputs" / "2027-03-01.main.parquet").unlink()
    assert second_copy.update(folder) == ([], [])


def test_a_damaged_forecast_still_gets_its_inputs_copied(folder):
    behind("2027-02-11", "main", "c")
    live.file_of("2027-02-11", "main").write_bytes(b"damaged")  # now they are what can bring it back
    copied, problems = second_copy.update(folder)
    assert problems == ["2027-02-11.main.csv does not match the ledger, so it was not copied"]
    assert {"inputs/2027-02-11.main.parquet", "train_2027-02.parquet"} <= set(copied)


@pytest.mark.parametrize("new", [b"other", b"another one"], ids=["same length", "other length"])
def test_a_training_table_that_changed_within_the_month_is_reported_for_the_forecasts_that_lost_theirs(folder, new):
    behind("2027-02-11", "main", "c")
    behind("2027-02-12", "main", "d", table=new)
    copied, problems = second_copy.update(folder)
    assert "train_2027-02.parquet" in copied and problems == ["train_2027-02.parquet is not the one that 2027-02-11.main.csv was made from"]
    (folder / "train_2027-02.parquet").write_bytes(b"table")  # the copy was made before the change
    copied, problems = second_copy.update(folder)
    assert copied == [] and problems == ["train_2027-02.parquet differs from its second copy, which was left alone"]  # each has its table, but only once


def test_the_older_name_of_the_first_inputs_is_known_in_the_copy_too(folder):
    behind("2027-02-11", "main", "c", file="2027-02-11.parquet")
    second_copy.update(folder)
    (live.LIVE / "inputs" / "2027-02-11.parquet").unlink()
    assert second_copy.update(folder)[1] == ["inputs/2027-02-11.parquet is missing here, but the second copy has it"]


def test_inputs_of_an_attempt_that_failed_do_not_block_the_right_ones(folder):
    behind("2027-02-11", "main", "first attempt")
    live.file_of("2027-02-11", "main").unlink()  # it never got its final name, and its draft was lost
    copied, problems = second_copy.update(folder)
    assert problems == [] and not (folder / "inputs").exists()
    behind("2027-02-11", "main", "second attempt")
    assert second_copy.update(folder)[1] == [] and (folder / "inputs" / "2027-02-11.main.parquet").read_bytes() == b"inputs of second attempt"
    assert second_copy.update(folder) == ([], [])


# ---- the daily script ----


@pytest.fixture
def script(folder, monkeypatch):
    path = os.path.join(os.path.dirname(__file__), "..", "scripts", "forecast_tomorrow.py")
    spec = importlib.util.spec_from_file_location("forecast_tomorrow", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.boxes, module.real_warn = [], module.warn
    monkeypatch.setattr(module, "warn", module.boxes.append)
    monkeypatch.setattr(module, "WINDOWS", True)
    monkeypatch.setattr(module.arrival, "keep", lambda: 0)
    monkeypatch.setattr(live, "run", lambda: [])
    monkeypatch.setattr(live, "now", lambda: pd.Timestamp("2027-02-09 13:00", tz=live.EASTERN))
    return module


def test_every_run_catches_up_with_the_copy_even_when_the_forecast_fails(script, folder, monkeypatch):
    def fails():
        raise RuntimeError("server down")

    monkeypatch.setattr(live, "run", fails)
    assert script.main(["--copy-to", str(folder)]) == 1 and same(folder, "ledger.jsonl", "2027-02-10.main.csv")
    monkeypatch.setattr(live, "run", lambda: [])
    assert script.main(["--copy-to", str(folder)]) == 0 and script.main([]) == 0 and script.boxes == []


def test_linux_writes_the_official_record_only_when_told_to(script, folder, monkeypatch, capsys):
    monkeypatch.setattr(script, "WINDOWS", False)
    runs = []
    monkeypatch.setattr(live, "run", lambda: runs.append(1) or [])
    monkeypatch.setattr(script.upload, "ledger", lambda: runs.append("sent"))
    with pytest.raises(SystemExit):
        script.main(["--copy-to", str(folder), "--upload-ledger"])
    assert runs == [] and "shadow_run.py" in capsys.readouterr().err
    assert script.main(["--official", "--copy-to", str(folder), "--upload-ledger"]) == 0 and runs == [1, "sent"]


def test_without_a_screen_a_warning_goes_to_the_log(script, folder, monkeypatch):
    monkeypatch.setattr(script, "WINDOWS", False)
    monkeypatch.setattr(script.subprocess, "Popen", lambda *a, **k: pytest.fail("no message box here"))
    script.real_warn("The newest lines are not on GitHub.\n\nRun it again.")
    assert "WARNING: The newest lines are not on GitHub. Run it again." in (live.LIVE / "run.log").read_text(encoding="utf-8")


def test_a_missing_drive_is_logged_and_shown_in_the_evening_only(script, tmp_path, monkeypatch):
    gone = tmp_path / "no such drive" / "copy"
    assert script.main(["--copy-to", str(gone)]) == 2 and script.boxes == []
    monkeypatch.setattr(live, "now", lambda: pd.Timestamp("2027-02-09 21:00", tz=live.EASTERN))
    assert script.main(["--copy-to", str(gone)]) == 2 and "not affected" in script.boxes[0]
    assert "SECOND COPY: could not be updated" in (live.LIVE / "run.log").read_text(encoding="utf-8")


def test_the_urgent_box_comes_before_the_one_that_can_wait(script, tmp_path, monkeypatch):
    monkeypatch.setattr(script.upload, "ledger", lambda: (_ for _ in ()).throw(RuntimeError("no connection")))
    monkeypatch.setattr(live, "now", lambda: pd.Timestamp("2027-02-09 21:00", tz=live.EASTERN))
    assert script.main(["--copy-to", str(tmp_path / "no such drive" / "copy"), "--upload-ledger"]) == 2
    assert ["not on GitHub" in b for b in script.boxes] == [True, False] and "second copy" in script.boxes[1]


def test_a_failed_upload_costs_neither_the_forecast_nor_the_copy(script, folder, monkeypatch):
    def fails():
        raise RuntimeError("git push: no connection")

    monkeypatch.setattr(script.upload, "ledger", fails)
    assert script.main(["--copy-to", str(folder)]) == 0  # no upload unless asked for
    assert script.main(["--copy-to", str(folder), "--upload-ledger"]) == 2 and script.boxes == [] and same(folder, "ledger.jsonl")
    monkeypatch.setattr(live, "now", lambda: pd.Timestamp("2027-02-09 21:00", tz=live.EASTERN))
    assert script.main(["--upload-ledger"]) == 2 and "no connection" in script.boxes[0]
    monkeypatch.setattr(script.upload, "ledger", lambda: "1 ledger line uploaded")
    assert script.main(["--upload-ledger"]) == 0 and len(script.boxes) == 1
    monkeypatch.setattr(script.arrival, "keep", fails)
    assert script.main(["--upload-ledger"]) == 0 and len(script.boxes) == 1  # GitHub keeps the list, so this can wait
    text = (live.LIVE / "run.log").read_text(encoding="utf-8")
    assert "1 ledger line uploaded" in text and "upload times not saved yet" in text
