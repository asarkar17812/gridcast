"""A second proof of time for the records, beside GitHub's: time-stamps from two public authorities.

    python scripts/time_stamps.py                    stamp the newest line of each record that has no stamp yet
    python scripts/time_stamps.py --copy-to FOLDER   also keep a second copy of data/stamps there
    python scripts/time_stamps.py --upload           also push the new stamps to the branch time-stamps of the git remote
    python scripts/time_stamps.py --check            read every kept stamp again, and say which days were stamped before they began
    python scripts/time_stamps.py --rules            add the checksums of the rule pages and scoring code, as they are now, to forecasts/rules.jsonl
    python scripts/time_stamps.py --rules-changed    which of those files differ from the newest line of forecasts/rules.jsonl

A stamp is a signed reply from a time-stamp authority (RFC 3161): this checksum existed at this time. Only the checksum is sent,
never a forecast, a line or a name. Each line of a record holds the checksum of the line before, so a stamp on the newest line
dates every line up to it. Anyone can check a stamp with OpenSSL; how is in forecasts/README.md under "A second clock".

It has its own folder, lock, list and log under ``data/stamps`` and only reads the records. Nothing that makes a forecast imports
it, and a stamp decides nothing about whether a day counts. Messages go to data/stamps/run.log.
"""
import argparse
import subprocess
import sys
import tempfile
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src")]
from gridcast import combined_run, evening_run, live, noon_run, today_run  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402
from gridcast.upload import Git, blob_id, clear_old_lock  # noqa: E402

AUTHORITIES = {"digicert": "http://timestamp.digicert.com", "sectigo": "http://timestamp.sectigo.com"}  # each is asked for every line
RECORDS = {"daily": lambda: live.OUT / "ledger.jsonl", "evening": evening_run.ledger_path, "today": today_run.ledger_path, "noon": noon_run.ledger_path,
           "score": lambda: bronze.ROOT / "data" / "score" / "ledger.jsonl", "mix": lambda: bronze.ROOT / "data" / "mix" / "ledger.jsonl",
           "public": lambda: bronze.ROOT / "data" / "public" / "ledger.jsonl", "rules": lambda: live.OUT / "rules.jsonl",
           "combined": combined_run.ledger_path, "public combined": lambda: bronze.ROOT / "data" / "public_combined" / "ledger.jsonl"}
# What decides how the forecasts of 2027 are judged: the rules as written, and the code that applies them.
RULES = ("forecasts/README.md", "forecasts/frozen.json", "src/gridcast/load_score.py", "src/gridcast/arrival.py", "scripts/live_report.py", "scripts/daily_score.py",
         "docs/evening_forecast.md", "docs/today_forecast.md", "docs/mild_day_2027.md", "docs/v2_2027_rule.md",
         "scripts/compare_evening.py", "scripts/compare_today.py", "scripts/compare_2027.py",
         "src/gridcast/evening_gains.py", "src/gridcast/evening_gains.json", "src/gridcast/evening.py", "src/gridcast/today.py", "src/gridcast/rain_snow_sun.py", "src/gridcast/mild_day.py",
         "docs/mix_2027.md", "scripts/mix_model.py", "scripts/other_methods.py", "scripts/mix_forecast.py", "scripts/compare_mix.py", "requirements-mix.txt",
         "docs/combined_2027.md", "forecasts/combined_files.json", "src/gridcast/combined.py", "src/gridcast/combined.json", "src/gridcast/combined_run.py", "src/gridcast/of_record.py",
         "scripts/combined_forecast.py", "scripts/compare_combined.py",
         "docs/noon_2027.md", "scripts/compare_noon.py", "src/gridcast/noon.py", "src/gridcast/noon.json", "src/gridcast/noon_run.py")
BRANCH = "time-stamps"
IN_TIME = {"daily": 0, "evening": 0, "today": 7, "noon": 13, "mix": 0,  # hours after midnight by which a day's line should be stamped: before the day, or before the hours the same-day and the noon forecast are judged on
           "combined": {"10:00": 0, "21:00": 0, "06:00": 7}}  # the combined record holds three forecasts for a day, each with its own line
QUERY = bytes.fromhex("30390201013031300d060960864801650304020105000420"), bytes.fromhex("0101ff")  # a request for a SHA-256 checksum, asking for the signer's certificate
NOTE = b"""# Gridcast: time-stamps of the records

Each `.tsr` file here is a signed reply from a public time-stamp authority (RFC 3161). It says that one checksum existed at one
time. The checksum is that of a line in one of Gridcast's records, and each line holds the checksum of the line before, so a
stamp on a line dates every line up to it. `stamps.jsonl` lists the stamps: the record, the day of the line, the line's
checksum, the authority and the time it gave.

To check one, take the line from the record, without its line break, and compare:

    openssl dgst -sha256 line.txt
    openssl ts -verify -digest CHECKSUM -in FILE.tsr -CAfile ROOTS.pem

`ROOTS.pem` is a list of root certificates, such as the one that comes with curl. The stamps are a second clock beside the time
GitHub gives each upload. They decide nothing. The rules are on the main branch in `forecasts/README.md`.
"""


def home() -> Path:
    return bronze.ROOT / "data" / "stamps"


def index_path() -> Path:
    return home() / "stamps.jsonl"


def stamps() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(index_path())]


# --- one stamp ----------------------------------------------------------------


def ask(url: str, checksum: str) -> bytes:
    """The authority's reply for a SHA-256 checksum. One try, and only the checksum leaves this computer."""
    reply = requests.post(url, data=QUERY[0] + bytes.fromhex(checksum) + QUERY[1], headers={"Content-Type": "application/timestamp-query", "User-Agent": bronze.USER_AGENT}, timeout=30)
    reply.raise_for_status()
    return reply.content


def _item(data: bytes, at: int) -> tuple[int, int, int]:
    """The tag of the item that starts at ``at`` in DER-coded data, and where its content starts and ends."""
    tag, first = data[at], data[at + 1]
    if first < 0x80:
        return tag, at + 2, at + 2 + first
    width = first & 0x7F
    return tag, at + 2 + width, at + 2 + width + int.from_bytes(data[at + 2 : at + 2 + width], "big")


def time_in(reply: bytes, checksum: str) -> pd.Timestamp:
    """The time an authority's reply gives for this checksum. Refused if the reply is no granted stamp of it. The signature is
    not checked here: that takes the authority's certificates, and is what ``openssl ts -verify`` does."""
    try:
        tag, start, end = _item(reply, 0)
        status_tag, status_start, _ = _item(reply, start)
        kind, a, b = _item(reply, status_start)
        if tag != 0x30 or end != len(reply) or status_tag != 0x30 or kind != 0x02 or int.from_bytes(reply[a:b], "big") not in (0, 1):
            raise ValueError("the authority did not grant a stamp")
        place = reply.find(bytes.fromhex(checksum))
        if place < 0:
            raise ValueError("the reply is not about this checksum")
        serial, _, after = _item(reply, place + 32)  # in the stamp the checksum is followed by a serial number and the time
        clock, a, b = _item(reply, after)
        if serial != 0x02 or clock != 0x18:
            raise ValueError("the reply holds no time after the checksum")
        text = reply[a:b].decode("ascii")
        return pd.Timestamp(f"{text[:4]}-{text[4:6]}-{text[6:8]} {text[8:10]}:{text[10:12]}:{text[12:].rstrip('Z')}", tz="UTC")
    except (IndexError, UnicodeDecodeError) as exc:
        raise ValueError(f"the reply cannot be read: {exc!r}") from None


def newest(record: str) -> tuple[str, dict] | None:
    """The checksum of the newest whole line of a record, and the line."""
    lines = bronze.read_jsonl(RECORDS[record]())
    return (live.sha(lines[-1][0]), lines[-1][1]) if lines else None


def stamp_all(get=ask, clock=None) -> tuple[list[dict], list[str]]:
    """Ask each authority for a stamp of each record's newest line that it has not stamped yet. Returns the new stamps and what
    went wrong. Trouble with one authority or one record does not stop the others, and the next run asks again."""
    clock = clock or live.now
    with evening_run.only_one_run(home()):
        have, new, problems = {(s["line_sha256"], s["authority"]) for s in stamps()}, [], []
        for record in RECORDS:
            try:
                line = newest(record)
            except OSError as exc:
                problems.append(f"{record}: {exc!r}")
                continue
            if line is None:
                continue
            checksum, entry = line
            for authority, url in AUTHORITIES.items():
                if (checksum, authority) in have:
                    continue
                try:
                    reply = get(url, checksum)
                    time = time_in(reply, checksum)
                    path = home() / record / f"{checksum}.{authority}.tsr"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if not path.exists():
                        draft = path.with_suffix(".part")
                        draft.unlink(missing_ok=True)
                        live._write(draft, reply)
                        live._name_once(draft, path)
                    new.append({"record": record, "day": entry.get("day") or entry.get("taken_at"), "line_sha256": checksum, "authority": authority, "url": url,
                                "time": time.isoformat(timespec="seconds"), "file": path.relative_to(home()).as_posix(), "reply_sha256": live.sha(path.read_bytes()),
                                "asked_at": clock().isoformat(timespec="seconds")})
                    bronze.append_jsonl(index_path(), new[-1])
                except (requests.RequestException, ValueError, OSError) as exc:
                    problems.append(f"{record}, {authority}: {exc!r}"[:200])
        return new, problems


# --- reading the stamps again -------------------------------------------------


def check() -> dict:
    """Every listed stamp read again from its file: is it the listed file, granted, of its line, with the listed time? And for
    each record of forecasts, the days whose line was stamped in time: by a stamp of that line or of a later one, before the
    day began, or for the same-day forecast before 07:00 and for the noon forecast before 13:00."""
    def trouble(s: dict) -> str | None:
        try:
            reply = (home() / s["file"]).read_bytes()
            if live.sha(reply) != s["reply_sha256"]:
                raise ValueError("the file is not the listed one")
            if time_in(reply, s["line_sha256"]) != pd.Timestamp(s["time"]):
                raise ValueError("the stamp gives another time than the list")
        except (OSError, ValueError) as exc:
            return f"{s['file']}: {exc}"

    listed, wrong, by_record = stamps(), [], {}
    with ThreadPoolExecutor(16) as pool:  # some thousand files by the end of a year, and a network disk takes a moment for each
        for s, problem in zip(listed, pool.map(trouble, listed)):
            if problem:
                wrong.append(problem)
            else:
                by_record.setdefault(s["record"], {}).setdefault(s["line_sha256"], []).append(pd.Timestamp(s["time"]))
    out = {"stamps": len(listed), "stamps that cannot be read again": wrong, "records": {}}
    for record, times in by_record.items():
        lines = bronze.read_jsonl(RECORDS[record]())
        out["records"][record] = {"lines": len(lines), "lines with a stamp of their own": sum(live.sha(raw) in times for raw, _ in lines)}
        if record not in IN_TIME:
            continue
        earliest, days = None, {}
        for raw, entry in reversed(lines):  # a stamp on a later line dates this one too
            mine = min(times.get(live.sha(raw), [None]), default=None)
            earliest = mine if earliest is None else earliest if mine is None else min(earliest, mine)
            hours = IN_TIME[record]
            name, after = (f"{entry['day']} of {entry['made']}", hours[entry["made"]]) if isinstance(hours, dict) else (entry["day"], hours)
            limit = pd.Timestamp(entry["day"]).tz_localize(EASTERN) + pd.Timedelta(hours=after)
            days[name] = bool(earliest is not None and earliest < limit) or days.get(name, False)
        out["records"][record] |= {"days stamped in time": sorted(d for d, ok in days.items() if ok), "days not stamped in time": sorted(d for d, ok in days.items() if not ok)}
    return out


# --- the rules ----------------------------------------------------------------


def rule_checksums() -> dict[str, str]:
    return {name: live.sha((bronze.ROOT / name).read_bytes().replace(b"\r\n", b"\n")) for name in RULES}


def rules_changed() -> list[str] | None:
    """The rule files that differ from the newest line of forecasts/rules.jsonl. None if there is no line yet."""
    lines = bronze.read_jsonl(RECORDS["rules"]())
    return sorted(name for name, checksum in rule_checksums().items() if lines[-1][1]["files"].get(name) != checksum) if lines else None


def snapshot(clock=None) -> dict | None:
    """Add the rule files' checksums as they are now to forecasts/rules.jsonl, unless the newest line has them already. The
    file belongs on the main branch: commit it, and the next stamping run dates the line."""
    if rules_changed() == []:
        return None
    lines = bronze.read_jsonl(RECORDS["rules"]())
    entry = {"taken_at": (clock or live.now)().isoformat(timespec="seconds"), "files": rule_checksums(), "previous_line_sha256": live.sha(lines[-1][0]) if lines else None}
    bronze.append_jsonl(RECORDS["rules"](), entry)
    return entry


# --- upload -------------------------------------------------------------------


def upload(root: Path | None = None, remote: str = "origin", branch: str = BRANCH) -> str | None:
    """Push new stamps and the longer list to their own branch. Returns what was done, or None if there was nothing new.
    Nothing there is ever replaced: a stamp that differs from the uploaded one, or a list that does not continue it, is refused."""
    git, tracked = Git(root or bronze.ROOT), f"refs/remotes/{remote}/{branch}"
    clear_old_lock(git, remote, branch)
    parent, there = None, {}
    if git.line("ls-remote", "--heads", remote, f"refs/heads/{branch}"):
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", remote, f"+refs/heads/{branch}:{tracked}")
        parent = git.line("rev-parse", tracked)
        there = {name: blob for _, _, blob, name in (line.replace("\t", " ").split(" ", 3) for line in git.line("ls-tree", "-r", parent).splitlines())}
    names = sorted(path.relative_to(home()).as_posix() for path in [index_path()] * index_path().exists() + list(home().glob("*/*.tsr")))
    with ThreadPoolExecutor(16) as pool:
        files = dict(zip(names, pool.map(lambda name: (home() / name).read_bytes(), names)))
    new = 0
    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        if parent:
            git("read-tree", parent, index=index)
        else:
            git("update-index", "--add", "--cacheinfo", f"100644,{git.line('hash-object', '-w', '--no-filters', '--stdin', data=NOTE)},README.md", index=index)
        for name, data in files.items():
            if there.get(name) == blob_id(data):
                continue
            if name in there and not (name == index_path().name and data.startswith(git("cat-file", "blob", there[name]))):
                raise RuntimeError(f"{name} here is not the uploaded one, so nothing was uploaded")
            blob = git.line("hash-object", "-w", "--no-filters", "--stdin", data=data)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{name}", index=index)
            new += name != index_path().name
        tree = git.line("write-tree", index=index)
    if parent:
        if git.line("rev-parse", f"{parent}^{{tree}}") == tree:
            return None
        changes = [line.split("\t") for line in git.line("diff-tree", "-r", "--name-status", parent, tree).splitlines()]
        if any(kind != "A" and (kind, name) != ("M", index_path().name) for kind, name in changes):
            raise RuntimeError("the upload would have replaced or removed a file, so it was stopped")
    commit = git.line("commit-tree", tree, *(["-p", parent] if parent else []), "-m", f"Time-stamps: {new} new" if parent else "The time-stamps start here")
    git("push", "--quiet", remote, f"{commit}:refs/heads/{branch}")
    done = f"{new} stamp{'s' if new != 1 else ''} uploaded"
    return done if parent else f"branch {branch} started" + (f", {done}" if new else "")


# --- run ----------------------------------------------------------------------


def log(text: str) -> None:
    home().mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (home() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def verified_by_openssl(roots: Path) -> list[str]:
    """Every listed stamp checked by OpenSSL, signature and all, if OpenSSL is on this computer. Returns the ones that fail."""
    failed = []
    for s in stamps():
        r = subprocess.run(["openssl", "ts", "-verify", "-digest", s["line_sha256"], "-in", str(home() / s["file"]), "-CAfile", str(roots)], capture_output=True, text=True)
        if "Verification: OK" not in r.stdout + r.stderr:
            failed.append(s["file"])
    return failed


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload", action="store_true")
    a.add_argument("--check", action="store_true")
    a.add_argument("--openssl-roots", type=Path, help="with --check: also verify every signature with OpenSSL and this list of root certificates")
    a.add_argument("--rules", action="store_true")
    a.add_argument("--rules-changed", action="store_true")
    options = a.parse_args(arguments)
    if options.rules_changed:
        changed = rules_changed()
        print("forecasts/rules.jsonl has no line yet" if changed is None else "the rule files are those of the newest line" if not changed else "changed since the newest line: " + ", ".join(changed))
        return 0
    if options.rules:
        entry = snapshot()
        print("the newest line already has these files" if entry is None else f"added a line to forecasts/rules.jsonl for {len(entry['files'])} files: commit it to the main branch")
        return 0
    if options.check:
        out = check()
        print(f"{out['stamps']} stamps, {len(out['stamps that cannot be read again'])} that cannot be read again")
        for problem in out["stamps that cannot be read again"]:
            print("  " + problem)
        for record, r in out["records"].items():
            late = r.get("days not stamped in time", [])
            print(f"{record}: {r['lines']} lines, {r['lines with a stamp of their own']} with a stamp of their own"
                  + (f"; {len(r['days stamped in time'])} days stamped in time, {len(late)} not" + (": " + ", ".join(late[:10]) if late else "") if record in IN_TIME else ""))
        failed = verified_by_openssl(options.openssl_roots) if options.openssl_roots else []
        if options.openssl_roots:
            print(f"OpenSSL: {out['stamps'] - len(failed)} of {out['stamps']} signatures verified" + (": failed " + ", ".join(failed[:10]) if failed else ""))
        return 1 if out["stamps that cannot be read again"] or failed else 0
    try:
        new, problems = stamp_all()
        log("nothing to stamp" if not new and not problems else ", ".join(f"{s['record']} {s['day']} by {s['authority']}" for s in new) or "no stamp")
        for problem in problems:
            log(f"NO STAMP: {problem}")
        made = True
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
    if options.copy_to:
        try:
            copied, trouble = evening_run.copy(options.copy_to, home())
            if copied:
                log(f"second copy in {options.copy_to}: {copied} file{'s' if copied > 1 else ''}")
        except Exception as exc:  # trouble with the copy never touches the stamps
            trouble = [repr(exc)]
        for problem in trouble:
            log(f"SECOND COPY: {problem}")
    if options.upload:  # also when nothing new was stamped: an upload that failed earlier is made good here
        try:
            done = upload()
            if done:
                log(done)
        except Exception as exc:
            log(f"UPLOAD: {exc!r}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
