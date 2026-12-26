"""Check private forecast files against an independently obtained ledger and fixed history.

    python scripts/audit_copy.py FOLDER --ledger forecasts/ledger.jsonl

Run between writes. No repairs, downloads or scoring. Upload times and eligibility are separate.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast import live, second_copy  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402


def audit(folder: Path, reference: Path) -> list[str]:
    problems = []
    if not folder.is_dir():
        return ["backup folder is missing"]
    if (folder / "ledger.jsonl").exists() and reference.samefile(folder / "ledger.jsonl"):
        return ["use an independent ledger outside the backup"]
    ledger = reference.read_bytes()
    if not ledger.strip():
        return ["empty source ledger"]
    attempts = {}
    expected = {folder / "ledger.jsonl": live.sha(ledger)}
    previous = None
    for number, raw in enumerate(ledger.splitlines(), 1):
        try:
            entry = json.loads(raw.decode("utf-8-sig"))
            day, name = entry["day"], entry["set"]
            if date.fromisoformat(day).isoformat() != day or name not in live.SETS:
                raise ValueError
            if entry["previous_line_sha256"] != previous:
                problems.append(f"broken source ledger chain at line {number}")
            files = second_copy.files_of(folder, folder, day, name)
            checksums = {path: entry[key] for key, path in files.items()}
            attempts.setdefault((day, name), []).append(checksums)
            previous = live.sha(raw)
        except (KeyError, ValueError, TypeError):
            problems.append(f"unreadable or incomplete source ledger line {number}")

    for name, checksum in second_copy.HISTORY.items():
        expected[folder / "history" / f"{name}.parquet"] = checksum

    # A retry can change both forecast and inputs. They must match a single
    # complete attempt, as in remake_days.recorded. Hash shared tables once.
    digests = {}

    def mismatch(path, checksum):
        if path not in digests:
            digests[path] = live.sha(path.read_bytes()) if path.is_file() else None
        if digests[path] is None:
            return f"missing: {path.relative_to(folder)}"
        if digests[path] != checksum:
            return f"checksum mismatch: {path.relative_to(folder)}"
        return None

    for path, checksum in expected.items():
        if error := mismatch(path, checksum):
            problems.append(error)
    for (day, name), choices in attempts.items():
        for choice in choices:
            errors = [error for path, checksum in choice.items() if (error := mismatch(path, checksum))]
            if not errors:
                break
        else:
            if len(choices) > 1:
                problems.append(f"{day} {name}: no single ledger entry matches the complete file set")
            else:
                problems.extend(errors)
    if reference.read_bytes() != ledger:
        problems.append("source ledger changed during audit, repeat between runs")
    return list(dict.fromkeys(problems))


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--ledger", type=Path, default=bronze.ROOT / "forecasts/ledger.jsonl",
                        help="independent ledger for the same date, default: this checkout")
    options = parser.parse_args(args)
    try:
        errors = audit(options.folder, options.ledger)
    except OSError as exc:
        errors = [str(exc)]
    for error in errors:
        print(error)
    if not errors:
        print("Forecast files match the ledger and fixed history. Upload times and replay were not checked.")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
