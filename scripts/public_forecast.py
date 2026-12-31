"""Publish Gridcast's own forecasts, and nothing of NYISO's: for the app's Live page, and for anyone who wants to check them.

    python scripts/public_forecast.py                    publish every saved forecast that is not published yet
    python scripts/public_forecast.py --copy-to FOLDER   also keep a second copy of data/public there
    python scripts/public_forecast.py --upload           also push the new files to the branch public-forecast of the git remote
    python scripts/public_forecast.py --show             which forecasts would be published now, writing nothing

A published forecast holds the day, when it was made, and for each hour the seven levels of Gridcast's own forecast in MW. They are
copied out of the saved forecast by a fixed list of column names. The saved files of 10:00 also hold NYISO's forecast and two
simple rules built from it: none of these, and no load, is ever copied. Why the forecasts are public, and since when, is in
forecasts/README.md.

- ``data/public/days/YYYY-MM-DD.HH.json``  one forecast, written once: HH is the hour it was made at, 10, 21, 06 or 12
- ``data/public/latest.json``              the forecasts for yesterday, today and tomorrow that exist so far
- ``data/public/ledger.jsonl``             one line for each published forecast, with its checksum; each line holds the checksum of the one before

It has its own folder, lock, log and ledger and only reads from the four forecasts. Nothing that makes a forecast imports it, and
a forecast that is not published counts as before. Messages go to data/public/run.log.
"""
import argparse
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src")]
from gridcast import evening_run, live, noon_run, today_run  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402
from gridcast.upload import Git, blob_id, clear_old_lock  # noqa: E402

DAY = pd.Timedelta(days=1)
# The hour a forecast is made at, as it is named in a file: what it is called, and the only columns that are ever copied.
# No other column of a saved forecast is read here.
MADE = {"10": ("10:00", "model"), "21": ("21:00", "evening"), "06": ("06:00", "today"), "12": ("12:00", "noon")}
BRANCH = "public-forecast"
NOTE = b"""# Gridcast: its own forecasts, as they were made

This branch holds Gridcast's forecasts of New York City's hourly electricity use: for each hour seven levels in MW, from the
5% to the 95% level. The fourth is the forecast, and the first and last are its 90% range.

- `days/YYYY-MM-DD.10.json` is the forecast made at 10:00 on the day before, `.21.json` the one made at 21:00 on the day
  before, `.06.json` the one made at 06:00 on the day itself, for the hours from 06:00, and `.12.json` the one made at 12:00
  on the day itself, for the hours from 13:00. A file is written once.
- `latest.json` holds the forecasts for yesterday, today and tomorrow that exist so far.
- `ledger.jsonl` lists each published file with its checksum. Each line holds the checksum of the line before.

The files hold nothing of the grid operator's: not its forecast, not the simple rules built from it, and no measured use.
Gridcast starts from the operator's public forecast, so these numbers are derived from it. What is tested, and how, is on
the main branch in `forecasts/README.md`.
"""


def home() -> Path:
    return bronze.ROOT / "data" / "public"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def published() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


# --- what is saved ------------------------------------------------------------


def noon_forecast(day: pd.Timestamp) -> tuple[pd.DataFrame, dict] | None:
    """The noon forecast for ``day`` and its ledger line, if the file is the one a line names."""
    path = noon_run.file_of(f"{day:%Y-%m-%d}")
    if not path.exists():
        return None
    sha = live.sha(path.read_bytes())
    for entry in noon_run.ledger():
        if entry["day"] == f"{day:%Y-%m-%d}" and entry["forecast_sha256"] == sha:
            return pd.read_csv(path, index_col=0, parse_dates=True), entry
    return None


SAVED = {"10": evening_run.saved_forecast, "21": today_run.evening_forecast, "06": noon_run.morning_forecast, "12": noon_forecast}


def recorded() -> list[tuple[str, str]]:
    """Every day and hour of making that one of the four records has a line for, oldest day first."""
    days = {"10": {e["day"] for e in live.ledger() if e.get("set") == "main"}, "21": {e["day"] for e in evening_run.ledger()}, "06": {e["day"] for e in today_run.ledger()},
            "12": {e["day"] for e in noon_run.ledger()}}
    return sorted((day, made) for made, found in days.items() for day in found)


def public(day: str, made: str, saved: pd.DataFrame, entry: dict) -> dict:
    """What is published of one saved forecast: Gridcast's seven levels for each hour, and nothing else in the file."""
    name, prefix = MADE[made]
    values = saved[[f"{prefix}_q{round(level * 100):02d}" for level in ls.LEVELS]].to_numpy(dtype=float)  # these seven columns and no other
    if not len(values) or not np.isfinite(values).all() or (np.diff(values, axis=1) < 0).any():
        raise ValueError(f"the forecast of {name} for {day} is empty, has a gap or its levels cross")
    local = saved.index.tz_convert(EASTERN)
    hours = [{"start": f"{start:%Y-%m-%dT%H:%M:%SZ}", "hour": int(hour), "mw": [round(float(v), 1) for v in row]} for start, hour, row in zip(saved.index, local.hour, values)]
    return {"day": day, "made": name, "made_at": entry["made_at"], "unit": "MW", "levels": list(ls.LEVELS), "hours": hours, "record_sha256": entry["forecast_sha256"]}


def text_of(forecast: dict) -> bytes:
    return (json.dumps(forecast, separators=(",", ":")) + "\n").encode()


# --- publishing ---------------------------------------------------------------


def waiting() -> list[tuple[str, str]]:
    have = {(e["day"], e["made"]) for e in published()}
    return [(day, made) for day, made in recorded() if (day, MADE[made][0]) not in have]


def latest(now: pd.Timestamp) -> dict:
    """The published forecasts for yesterday, today and tomorrow, newest day first."""
    today = now.tz_localize(None).normalize()
    files = [home() / "days" / f"{day:%Y-%m-%d}.{made}.json" for day in (today + DAY, today, today - DAY) for made in MADE]
    forecasts = [json.loads(path.read_text(encoding="utf-8")) for path in files if path.exists()]
    return {"updated_at": now.isoformat(timespec="seconds"), "unit": "MW", "levels": list(ls.LEVELS), "forecasts": forecasts}


def publish_all(clock=None) -> tuple[list[dict], list[str]]:
    """Write every saved forecast that is not published yet, then ``latest.json``. Returns the new ledger lines and what went
    wrong. A forecast whose file is not the one its record names is left out, and trouble with one does not stop the others."""
    clock = clock or live.now
    with evening_run.only_one_run(home()):
        new, problems = [], []
        for day, made in waiting():
            try:
                found = SAVED[made](pd.Timestamp(day))
                if found is None:
                    problems.append(f"{day}, {MADE[made][0]}: its file is not the one its record names")
                    continue
                text = text_of(public(day, made, *found))
                path = home() / "days" / f"{day}.{made}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                if not path.exists():  # a draft first, then the final name: a published file is never replaced
                    draft = path.with_suffix(".part")
                    draft.unlink(missing_ok=True)
                    live._write(draft, text)
                    live._name_once(draft, path)
                elif path.read_bytes() != text:
                    problems.append(f"{path.name} is here already with other content, and was left alone")
                    continue
                lines = bronze.read_jsonl(ledger_path())
                new.append({"day": day, "made": MADE[made][0], "published_at": clock().isoformat(timespec="seconds"), "file": f"days/{path.name}", "file_sha256": live.sha(text),
                            "record_sha256": found[1]["forecast_sha256"], "code_sha256": live.sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
                            "previous_line_sha256": live.sha(lines[-1][0]) if lines else None})
                bronze.append_jsonl(ledger_path(), new[-1])
            except (OSError, ValueError, KeyError) as exc:
                problems.append(f"{day}, {MADE[made][0]}: {exc!r}"[:200])
        if published():
            now, path = latest(clock()), home() / "latest.json"
            before = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            if before.get("forecasts") != now["forecasts"]:
                draft = path.with_suffix(".part")
                live._write(draft, (json.dumps(now, separators=(",", ":")) + "\n").encode())
                draft.replace(path)
        return new, problems


def upload(root: Path | None = None, remote: str = "origin", branch: str = BRANCH, folder: Path | None = None, note: bytes = NOTE, once: tuple[str, ...] = (),
           what: str = "forecasts", lists: tuple[str, ...] = ()) -> str | None:
    """Push the new forecasts, the longer ledger and ``latest.json`` to their own branch. Returns what was done, or None if
    there was nothing new. A published forecast is never replaced there, and a ledger that does not continue the uploaded one
    is refused.

    scripts/operator_and_rule.py uploads its own folder to its own branch with this: ``folder`` is what is uploaded, ``note`` the
    branch's first page, ``once`` further files that are added once and never replaced, ``what`` the word for a file of ``days``, and
    ``lists`` further lists that may only grow, as the ledger does."""
    place = folder or home()
    git, tracked = Git(root or bronze.ROOT), f"refs/remotes/{remote}/{branch}"
    clear_old_lock(git, remote, branch)
    parent, there = None, {}
    if git.line("ls-remote", "--heads", remote, f"refs/heads/{branch}"):
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", remote, f"+refs/heads/{branch}:{tracked}")
        parent = git.line("rev-parse", tracked)
        there = {name: blob for _, _, blob, name in (line.replace("\t", " ").split(" ", 3) for line in git.line("ls-tree", "-r", parent).splitlines())}
    names = ["ledger.jsonl", "latest.json", *lists, *once, *sorted(f"days/{path.name}" for path in (place / "days").glob("*.json"))]
    grows, new, other = ("ledger.jsonl", *lists), 0, 0
    with tempfile.TemporaryDirectory() as folder:
        index = str(Path(folder) / "index")
        if parent:
            git("read-tree", parent, index=index)
        else:
            git("update-index", "--add", "--cacheinfo", f"100644,{git.line('hash-object', '-w', '--no-filters', '--stdin', data=note)},README.md", index=index)
        for name in names:
            path = place / name
            if not path.exists():
                continue
            data = path.read_bytes()
            if there.get(name) == blob_id(data):
                continue
            if name in there and name != "latest.json" and not (name in grows and data.startswith(git("cat-file", "blob", there[name]))):
                raise RuntimeError(f"{name} here is not the uploaded one, so nothing was uploaded")
            blob = git.line("hash-object", "-w", "--no-filters", "--stdin", data=data)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{name}", index=index)
            new += name.startswith("days/")
            other += name in once
        tree = git.line("write-tree", index=index)
    if parent:
        if git.line("rev-parse", f"{parent}^{{tree}}") == tree:
            return None
        changes = [line.split("\t") for line in git.line("diff-tree", "-r", "--name-status", parent, tree).splitlines()]
        if any(not (kind == "A" and (name.startswith("days/") or name in once)) and not (kind in "AM" and name in ("ledger.jsonl", "latest.json", *lists)) for kind, name in changes):
            raise RuntimeError("the upload would have replaced or removed a published file, so it was stopped")
    commit = git.line("commit-tree", tree, *(["-p", parent] if parent else []), "-m", f"{what.capitalize()}: {new} new" if parent else f"The public {what} start here")
    git("push", "--quiet", remote, f"{commit}:refs/heads/{branch}")
    parts = [f"{new} {what[:-1] if new == 1 else what}"] * bool(new) + [f"{other} other file{'s' if other != 1 else ''}"] * bool(other)
    done = f"{' and '.join(parts)} uploaded" if parts else "the lists uploaded" if lists else "latest.json uploaded" if (place / "latest.json").exists() else "the ledger uploaded"
    return done if parent else f"branch {branch} started" + (f", {done}" if parts else "")


# --- run ----------------------------------------------------------------------


def log(text: str) -> None:
    home().mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (home() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def second_copy(folder: Path) -> tuple[int, list[str]]:
    """Bring a second copy of ``data/public`` up to date. Returns how many files were copied and the problems found.

    The forecasts and the lists are kept as ``evening_run.copy`` keeps them: nothing is replaced, and a list only by a longer one
    that begins with the old. ``latest.json`` is no record but a view of the newest forecasts, so the copy takes the newer one."""
    copied, problems = evening_run.copy(folder, home())
    stale = "latest.json in the copy differs and was left alone"
    if stale in problems:
        target = Path(folder) / "latest.json"
        draft = target.with_name("latest.json.part")
        live._write(draft, (home() / "latest.json").read_bytes())
        os.replace(draft, target)
        problems.remove(stale)
        copied += 1
    return copied, problems


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload", action="store_true")
    a.add_argument("--show", action="store_true")
    options = a.parse_args(arguments)
    if options.show:
        print("\n".join(f"{day}, made at {MADE[made][0]}" for day, made in waiting()) or "every saved forecast is published")
        return 0
    try:
        new, problems = publish_all()
        log(", ".join(f"published {e['day']} of {e['made']}" for e in new) or "nothing new to publish")
        for problem in problems:
            log(f"NOT PUBLISHED: {problem}")
        made = True
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
    if options.upload:  # also when nothing new was published: an upload that failed earlier is made good here, and latest.json follows the day
        try:
            done = upload()
            if done:
                log(done)
        except Exception as exc:
            log(f"UPLOAD: {exc!r}")
    if options.copy_to:
        try:
            copied, trouble = second_copy(options.copy_to)
            if copied:
                log(f"second copy in {options.copy_to}: {copied} file{'s' if copied > 1 else ''}")
        except Exception as exc:  # trouble with the copy never touches what is published
            trouble = [repr(exc)]
        for problem in trouble:
            log(f"SECOND COPY: {problem}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
