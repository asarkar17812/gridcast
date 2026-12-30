"""Practise the whole daily run on another system: download, check, join, forecast, save. Never touches the official record.

    python scripts/shadow_run.py                       make and save tomorrow's forecasts in this run's own folder
    python scripts/shadow_run.py --copy-to FOLDER      also keep a second copy there, as the official run does
    python scripts/shadow_run.py --mix                 then the mix of three methods from this run's own forecast. In its own
                                                       environment, with the packages of requirements-mix.txt
    python scripts/shadow_run.py --compare             every shadow day against the official one
    python scripts/shadow_run.py --replay 2026-12-26   a past day again, offline, from the files fetched before each of its
                                                       official forecasts. Needs the official data/bronze, not the shadow's own

The official record is written in one place only (docs/amazon.md). This run works in SHADOW (--shadow, /shadow), reads the
official files in OFFICIAL (--official, /official: its forecasts and data/live, mounted read-only), and has no way to
upload. Its code, its 10:00 cut-off and its frozen models are the official ones. It refuses a folder that overlaps the
official ones or whose ledger holds lines from another system, and a disk without the locks and names that saving rests
on (storage.py). If data/bronze is empty, --seed FOLDER copies the downloads of the official computer once.

Ends with 0 if all is well, 1 if a run failed or something differs from the official files, 2 if there is nothing or not
everything to compare or if only the second copy has a problem, and 3 if the inputs agree only up to rounding, which the rule for moving the daily run allows.
"""
import argparse
import os
import platform
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd
import requests

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import forecast_tomorrow  # noqa: E402
from gridcast import live, storage  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.second_copy import files_of  # noqa: E402

LIMIT = 1.0  # MW, mean absolute difference for each day, level and method: the rule in forecasts/README.md
ROUNDING = 1e-9  # the same rule: a table that differs by no more was computed alike, and is reported as "equal up to rounding", never as equal
SHARED = 7  # the newest days that both runs made, every one of them: the same rule
HERE = f"{platform.system()} {platform.machine()}"
FROZEN = live.OUT / "frozen.json"


def refuse_others(folder: Path, ledger: str, official: Path) -> None:
    """Stop if ``folder`` overlaps the official files, or if the ledger in it comes from another system."""
    mine = folder.resolve()
    for theirs in (live.OUT.resolve(), live.LIVE.resolve(), (bronze.ROOT / "data").resolve(), official.resolve()):
        if mine == theirs or theirs in mine.parents or mine in theirs.parents:
            raise SystemExit(f"{folder} overlaps the official files in {theirs}")
    others = {e.get("system", "unknown") for _, e in bronze.read_jsonl(folder / ledger)} - {HERE}
    if others:
        raise SystemExit(f"the ledger in {folder} holds lines from {', '.join(sorted(others))}: a shadow run must not add to it")


def own_folder(shadow: Path, official: Path) -> None:
    """Point the daily run at the shadow's own folder, after making sure that it is one."""
    refuse_others(shadow, "forecasts/ledger.jsonl", official)
    live.OUT, live.LIVE = shadow / "forecasts", shadow / "live"
    live.OUT.mkdir(parents=True, exist_ok=True)


def seed(folder: Path) -> None:
    """Copy the official downloads once. The list of files is read first and gets its name last, so a copy that was cut
    off starts again, and a download made meanwhile is not listed without its file."""
    for source in ("nyiso", "weather"):
        final = bronze.manifest_path(source)
        if final.exists():
            continue
        listed = (folder / source / final.name).read_bytes()
        shutil.copytree(folder / source, final.parent, dirs_exist_ok=True, ignore=shutil.ignore_patterns(final.name))
        live._write(final.with_suffix(".part"), listed)
        os.replace(final.with_suffix(".part"), final)


# --- comparing ----------------------------------------------------------------


def differences(a: pd.DataFrame, b: pd.DataFrame) -> dict[str, tuple[int, float]]:
    """Where two tables differ: hours or columns that only one has, and for each column how many cells and by how much at most."""
    out = {}
    hours, columns = a.index.symmetric_difference(b.index), set(a).symmetric_difference(b)
    if len(hours) or a.index.has_duplicates or b.index.has_duplicates:
        out["hours in one table only"] = (len(hours), float("inf"))
    out |= {f"column {c} in one table only": (len(b), float("inf")) for c in sorted(columns)}
    shared = a.index.intersection(b.index)
    for column in (c for c in b if c in a):
        x, y = a.loc[shared, column], b.loc[shared, column]
        unlike = x.ne(y) & ~(x.isna() & y.isna())
        if unlike.any():
            numbers = pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y)
            gap = (x - y).abs()[unlike] if numbers else pd.Series([float("nan")])
            out[column] = (int(unlike.sum()), float("inf") if gap.isna().any() else float(gap.max()))  # a value that one side lacks is no rounding
    return out


def verdict(a: pd.DataFrame, b: pd.DataFrame) -> tuple[int, str]:
    """0 if two tables are equal, 3 if they are up to rounding, 1 if they are not."""
    unlike = differences(a, b)
    if not unlike:
        return 0, "equal"
    close = all(d <= ROUNDING for _, d in unlike.values())
    return 3 if close else 1, ("equal up to rounding: " if close else "DIFFERENT: ") + ", ".join(f"{c} ({n}, up to {d:.1g})" for c, (n, d) in unlike.items())


def official_lines(official: Path) -> dict[tuple[str, str], dict]:
    path = official / "forecasts" / "ledger.jsonl"
    lines = bronze.read_jsonl(path)
    if path.exists() and len(lines) < len(path.read_bytes().splitlines()):
        print("note: the official ledger has a line that cannot be read")
    return {(e["day"], e["set"]): e for _, e in reversed(lines)}  # a day recorded twice counts by its first line


def broken(files: dict[str, Path], line: dict) -> list[str]:
    return [p.name for key, p in files.items() if not p.exists() or live.sha(p.read_bytes()) != line[key]]


def compare(official: Path) -> int:
    """The two checks for a move, day by day: the inputs built here, and the forecasts made from them."""
    theirs, mine, codes = official_lines(official), {(e["day"], e["set"]): e for e in reversed(live.ledger())}, []
    agreed = set()  # the forecasts that pass both checks
    for (day, name), line in sorted(mine.items()):
        said = f"{day} {name:7s}"
        if (day, name) not in theirs:
            print(f"{said} no official forecast to compare with")
            continue
        ours, saved = files_of(live.OUT, live.LIVE, day, name), files_of(official / "forecasts", official / "data" / "live", day, name)
        if not ours["forecast_sha256"].exists():
            print(f"{said} not finished yet: run the shadow again")
            continue
        wrong = [f"shadow {n}" for n in broken(ours, line)] + [f"official {n}" for n in broken(saved, theirs[day, name])]
        if wrong:
            codes.append(1)
            print(f"{said} CANNOT BE COMPARED, missing or not as in its own ledger: {', '.join(wrong)}")
            continue
        code_inputs, inputs = verdict(*(pd.read_parquet(f["inputs_sha256"]) for f in (ours, saved)))
        code_table, table = verdict(*(pd.read_parquet(f["training_sha256"]) for f in (ours, saved)))
        a, b = (pd.read_csv(f["forecast_sha256"], index_col=0) for f in (ours, saved))
        same_shape = list(a.index) == list(b.index) and list(a) == list(b)
        gap = float((a - b).abs().mean(skipna=False).max(skipna=False)) if same_shape else float("inf")
        here = [code_inputs, code_table, 0 if gap <= LIMIT else 1]
        codes += here
        if 1 not in here:
            agreed.add((day, name))
        same = ours["forecast_sha256"].read_bytes() == saved["forecast_sha256"].read_bytes()
        t = theirs[day, name]
        print(f"{said} inputs {inputs}; training table {table}; forecasts within {gap:.4f} MW" + (", same file byte for byte" if same else "")
              + f"; made {line['made_at'][:19]}, official {t['made_at'][:19]}"
              + ("" if line["missing_inputs"] == t["missing_inputs"] else f"; without {line['missing_inputs']}, official without {t['missing_inputs']}"))
    days = {d for d, _ in mine}
    lacking = [f"{d} {n}" for d, n in theirs if d in days and (d, n) not in mine]
    alone = len([k for k in mine if k not in theirs])
    print(f"{len(mine) - alone} of {len(mine)} shadow forecasts have an official partner" + (f"; the shadow lacks {', '.join(lacking)}" if lacking else ""))
    shared = sorted(days & {d for d, _ in theirs}, reverse=True)
    if missed := sorted({d for d, _ in theirs if min(days) < d < max(days)} - days) if days else []:
        print(f"Days in between that only the official run made: {', '.join(missed)}")
    # The rule asks for the newest shared days, every one of them: a day with a forecast that fails or is missing starts the count again.
    in_a_row = next((n for n, d in enumerate(shared) if any(k not in agreed for k in theirs if k[0] == d)), len(shared))
    print(f"The newest {in_a_row} of {len(shared)} shared days agree without a break. The rule for a move asks for {SHARED}: "
          + ("met here. The saved days must be made again as well (scripts/remake_days.py)." if in_a_row >= SHARED else "NOT MET yet."))
    if 1 in codes:
        print("Something differs from the official run.")
        return 1
    if not codes or lacking or len(codes) < 3 * (len(mine) - alone):
        return 2
    print("Everything compared agrees" + (", the inputs up to rounding, as the rule for a move allows." if 3 in codes else "."))
    return 3 if 3 in codes else 0


# --- the mix ------------------------------------------------------------------


def mix(shadow: Path) -> int:
    """scripts/mix_forecast.py on this run's own forecast of 10:00, in a folder of its own. It uploads nothing.
    It does not wait for that forecast, because the run that makes it has ended before."""
    import mix_forecast  # needs packages that the daily run does not have

    mix_forecast.home = lambda: shadow / "mix"
    try:
        if fetched := mix_forecast.get_model():
            mix_forecast.log(f"fetched and checked: {', '.join(fetched)}")
        entry = mix_forecast.run()
    except Exception as exc:
        mix_forecast.log(f"FAILED: {exc!r}")
        return 1
    mix_forecast.log("already saved, nothing to do" if entry is None else f"saved {entry['day']}")
    return 0


# --- a past day ---------------------------------------------------------------


def replay(day: str, official: Path) -> int:
    """Run the official code as if it were the minute of each official forecast, with only the files fetched by then.

    The models are fitted on the official training table of the month, which was fixed at the month's first forecast.
    A table built from the day's own inputs is compared too, but later corrections of the load may rightly change it.
    """
    lines = {name: e for (d, name), e in official_lines(official).items() if d == day and name in live.SETS}
    if not lines:
        raise SystemExit(f"the official ledger does not hold {day}")
    everything, gather, sets, moment, tables = bronze.read_manifest, live.inputs, dict(live.SETS), None, []
    table = official / "data" / "live" / f"train_{day[:7]}.parquet"
    if any(live.sha(table.read_bytes()) != e["training_sha256"] for e in lines.values()):
        raise SystemExit(f"{table.name} is not the one in the official ledger")
    live.LIVE.mkdir(parents=True, exist_ok=True)
    shutil.copy(table, live.LIVE)

    def no_network(*_, **__):
        raise requests.ConnectionError("a replay is offline")

    def known(source: str) -> list[dict]:
        return [r for r in everything(source) if pd.Timestamp(r["retrieved_at"]) <= moment]

    def inputs(target: pd.Timestamp, last_try: bool = False) -> pd.DataFrame:
        x = gather(target, last_try=True)  # so that it goes on with what is on disk
        x.attrs["failed_downloads"] = []  # every download fails here, on purpose
        tables.append(live.training_table(x, target, live.LIVE / "built here"))
        return x

    requests.adapters.HTTPAdapter.send, bronze.time.sleep = no_network, lambda seconds: None
    bronze.read_manifest, live.inputs = known, inputs
    for name, line in sorted(lines.items(), key=lambda item: item[1]["made_at"]):
        moment = pd.Timestamp(line["made_at"]).tz_convert(live.EASTERN)
        print(f"replaying {day} {name} as of {moment:%Y-%m-%d %H:%M:%S} New York time, with {len(known('nyiso'))} of {len(everything('nyiso'))} NYISO files")
        live.SETS.clear()
        live.SETS[name] = sets[name]
        shutil.rmtree(live.LIVE / "built here", ignore_errors=True)
        live.run(clock=lambda: moment, wait=False)
        print(f"training table built here: {verdict(tables[-1], pd.read_parquet(table))[1]}")
    live.SETS.update(sets)
    return compare(official)


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--shadow", type=Path, default=Path("/shadow"))
    a.add_argument("--official", type=Path, default=Path("/official"))
    a.add_argument("--seed", type=Path)
    a.add_argument("--copy-to", type=Path)
    what = a.add_mutually_exclusive_group()
    what.add_argument("--replay", metavar="DAY")
    what.add_argument("--compare", action="store_true")
    what.add_argument("--mix", action="store_true")
    options = a.parse_args(arguments)
    if options.replay:  # leaves nothing behind: its clock is not the real one
        with tempfile.TemporaryDirectory(dir=options.shadow if options.shadow.exists() else None) as folder:
            own_folder(Path(folder) / "replay", options.official)
            shutil.copy(FROZEN, live.OUT)
            return replay(options.replay, options.official)
    if options.copy_to:  # before anything points elsewhere: the official second copy must not receive a shadow day
        refuse_others(options.copy_to, "ledger.jsonl", options.official)
    own_folder(options.shadow, options.official)
    if options.compare:
        return compare(options.official)
    if options.mix:
        return mix(options.shadow)
    try:
        if bad := storage.broken_promises(options.shadow):
            raise RuntimeError(f"the disk of {options.shadow} is not fit for this: {'; '.join(bad)}")
        with live.only_one_run():
            shutil.copy(FROZEN, live.OUT)
            if options.seed:
                seed(options.seed)
    except Exception as exc:
        forecast_tomorrow.log(f"FAILED before the run: {exc!r}")
        return 1
    made = forecast_tomorrow.make_forecast()
    problems = forecast_tomorrow.copy(options.copy_to) if options.copy_to else []
    return 1 if not made else 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
