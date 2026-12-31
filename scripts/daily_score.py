"""The daily score of the forecast of 10:00: one line a day, public, deciding nothing.

    python scripts/daily_score.py                    every day of the 2027 test that has ended and has no line yet, oldest first
    python scripts/daily_score.py --copy-to FOLDER   also keep a second copy of data/score there
    python scripts/daily_score.py --upload           also push the new lines to the branch score-record of the git remote
    python scripts/daily_score.py --try DAY          work out DAY's line and show it without its figures, writing nothing

What a line holds, and why it decides nothing, is in forecasts/README.md under "The daily score". A line holds the day's mean
absolute error of Gridcast's forecast of record, of the operator's forecast, of the stronger simple rule and of the frozen model,
and the same over the days so far. The forecast of record is the combined forecast, or the frozen model's in its place:
gridcast/of_record.py decides which, and the line says which. It holds no forecast, no load and no hourly figure, so nothing of
NYISO's can be worked back from it.

It has its own folder, list, lock, log and ledger, all under ``data/score``, and writes nowhere else. From the daily forecast
it only reads, and nothing that makes a forecast imports it. Messages go to data/score/run.log.
"""
import argparse
import io
import sys
import traceback
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import live_report  # noqa: E402
from gridcast import evening_run, evening_upload, live, of_record  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
FIRST, LAST = live_report.TEST  # 1 January to 31 December 2027: no line is written for another day
RECORD = "gridcast"  # the name in a line of the forecast of record: the combined forecast, or the frozen model's in its place
METHODS = {"operator": "iso", "simple_rule": "strong_rule", "frozen": "model"}  # the other names in a line, and their columns in the frozen model's daily file
NAMES = (RECORD, *METHODS)
PATIENCE = pd.Timedelta(days=5)  # after a day has ended: until then a line waits for every hour, then hours without a value are left out
GIVE_UP = pd.Timedelta(days=30)  # after a day has ended: if its load still cannot be read, or its upload still cannot be judged, the line says so
ENOUGH_HOURS = 12  # a mean over fewer hours would come close to an hourly figure, so none is given
BRANCH = "score-record"
NOTE = b"""# Gridcast: the daily score

This branch holds one file, `ledger.jsonl`: one line for each day of the 2027 test, written once the day's electricity use
is known. A line gives the average miss, in MW, of Gridcast's forecast of 10:00 (`gridcast`), of the grid operator's own
forecast (`operator`) and of the simple rule the test compares Gridcast with (`simple_rule`), and the same over the days so far.
`gridcast` is the forecast of record: the combined forecast, or the model of 24 December 2026 in its place, and `record` says
which it was. That model's own miss is given every day as `frozen`.

The score is unfinished and decides nothing. The test's answer is given once, after the year has ended. The rules are on the
main branch in `forecasts/README.md`.
"""


class NotYet(Exception):
    """The line cannot be made now. A later run tries again."""


class Damaged(Exception):
    """The score's own ledger is not whole. Nothing is added until it has been repaired from its second copy or the public branch."""


def home() -> Path:
    return bronze.ROOT / "data" / "score"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def lines() -> list[dict]:
    """The lines so far, if the ledger is whole: one for each day from 1 January 2027 without a gap, each holding the checksum
    of the line before. A last line that was cut off while it was written is no line."""
    out, before = [], None
    for i, (raw, entry) in enumerate(bronze.read_jsonl(ledger_path())):
        if entry.get("day") != f"{FIRST + i * DAY:%Y-%m-%d}" or entry.get("previous_line_sha256") != (live.sha(before) if before else None):
            raise Damaged(f"line {i + 1} of the score's ledger does not follow the one before")
        out.append(entry)
        before = raw
    return out


def load_of(day: pd.Timestamp, months: dict | None = None) -> tuple[pd.Series, str]:
    """New York City's hourly load on ``day`` from NYISO as it is now, and the checksum of the copy kept here: the file for the
    day or, once NYISO has taken that away after about ten days, the day's file inside the one for its month. ``months`` holds
    the months' files that this run has already fetched, so that each is asked for once."""
    written = lambda reply: reply.headers.get("Last-Modified") or reply.headers.get("Date")  # noqa: E731
    months, month, key = {} if months is None else months, f"{day:%Y%m}", f"load/{day:%Y%m%d}"
    try:
        reply = evening_run.load_file(day)
        row = evening_run._keep(key, ".csv", reply.content, reply.url, written(reply), home())
    except requests.RequestException:
        if month not in months:
            reply = bronze.get(nyiso.month_url("load", month))
            if not reply.content.startswith(b"PK"):  # error pages can come with status 200
                raise requests.RequestException(f"not a zip: {reply.url}") from None
            months[month] = reply
        name = f"{day:%Y%m%d}{nyiso.REPORTS['load'][1]}.csv"
        with zipfile.ZipFile(io.BytesIO(months[month].content)) as packed:
            if name not in packed.namelist():
                raise requests.RequestException(f"NYISO's file for the month has no {name}") from None
            row = evening_run._keep(key, ".csv", packed.read(name), f"{months[month].url}#{name}", written(months[month]), home())
    table = nyiso.parse_month("load", row)
    local = table["valid_time"].dt.tz_convert(EASTERN).dt.tz_localize(None).dt.normalize()
    table = table[(table["zone"] == "N.Y.C.") & (local == day)]
    if table.empty:
        raise requests.RequestException(f"NYISO's file has no load for {day:%Y-%m-%d}")
    return pd.to_numeric(table.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index(), errors="coerce"), row["sha256"]  # a value that is no number is no load


def misses(forecast: pd.DataFrame, load: pd.Series, record: pd.Series | None = None) -> tuple[int, dict[str, float] | None]:
    """The day's usable hours, and each method's mean absolute error over them in MW. ``load`` also holds the days around, so
    that a stuck meter across midnight is seen. Hours without a value or with a stuck one are left out for every method.
    ``record`` is the middle of the forecast of record by the start of the hour; without it the frozen model's is."""
    y = load.where(~live_report.stuck(load)).reindex(forecast.index)
    ok = ls.usable(pd.DataFrame({"load": y})).to_numpy()
    if ok.sum() < ENOUGH_HOURS:
        return int(ok.sum()), None
    middle = {RECORD: forecast["model_q50"] if record is None else record.reindex(forecast.index)} | {name: forecast[f"{method}_q50"] for name, method in METHODS.items()}
    if not np.isfinite(middle[RECORD].to_numpy(dtype=float)).all():
        raise ValueError("the forecast of record lacks an hour of the day")
    return int(ok.sum()), {name: round(float(np.abs(q.to_numpy(dtype=float)[ok] - y.to_numpy()[ok]).mean()), 2) for name, q in middle.items()}


def so_far(earlier: list[dict], line: dict) -> dict:
    """The means over the usable hours of the counting days up to this line that have means. They follow from the lines themselves."""
    counting = [e for e in [*earlier, line] if e["counts"]]
    scored = [e for e in counting if e.get("mean_miss_mw")]
    hours = sum(e["hours"] for e in scored)
    return {"days": len(counting), "hours": hours,
            "mean_miss_mw": {name: round(sum(e["mean_miss_mw"][name] * e["hours"] for e in scored) / hours, 2) for name in NAMES} if hours else None}


def make(day: pd.Timestamp, table: pd.DataFrame, now: pd.Timestamp, fetch=None, seen=None) -> dict:
    """The line for ``day``, without what ``save`` adds. ``table`` is ``live_report.check()``; ``fetch`` reads a day's load; ``seen`` is
    ``of_record.uploads()``, for a run that makes many lines."""
    text, fetch, ended = f"{day:%Y-%m-%d}", fetch or load_of, (day + DAY).tz_localize(EASTERN)
    rows = table[(table["set"] == "main") & (table["day"] == day)]
    if table.attrs.get("github"):  # trouble with GitHub as a whole says nothing about this day, so it is waited for without end
        raise NotYet("GitHub's list of uploads cannot be read, so it is not known whether the day counts")
    counts, open_ = (rows["does not count"] == "").any(), (rows["does not count"] == live_report.UNKNOWN).any()  # open: only the upload's time is not known
    if open_ and not counts:
        if now < ended + GIVE_UP:
            raise NotYet("it is not known yet whether the day's forecast was on GitHub in time")
        return {"day": text, "counts": False, "why": live_report.UNKNOWN}
    if not counts:
        return {"day": text, "counts": False, "why": "; ".join(dict.fromkeys(rows["does not count"])) if len(rows) else "no forecast was saved"}
    path = live.file_of(text, "main")
    forecast = pd.read_csv(path, index_col=0, parse_dates=True)
    checksum = live.sha(path.read_bytes().replace(b"\r\n", b"\n"))
    try:
        own, sha = fetch(day)
    except Exception as exc:  # also a file that came but cannot be read: whatever it is, the day must not hold the others back for good
        if now < ended + GIVE_UP:
            raise NotYet(f"NYISO's load cannot be read ({type(exc).__name__}: {exc})"[:200]) from None
        return {"day": text, "counts": True, "hours": 0, "mean_miss_mw": None, "why": "NYISO's load for the day could not be read", "forecast_sha256": checksum}
    around = []
    for other in (day - DAY, day + DAY):  # only to see a stuck meter across midnight; the day does not wait for them
        try:
            around.append(fetch(other)[0])
        except Exception:
            pass
    load = pd.concat([own, *around])
    load = load[~load.index.duplicated()].sort_index()
    if load.reindex(forecast.index).isna().any() and now < ended + PATIENCE:
        raise NotYet("not every hour of the day is out yet")
    try:  # last, so that a day waits for its load first, as it did before there was a forecast of record
        choice = of_record.choose(day, of_record.HOURS[0], now, seen)
    except of_record.NotKnownYet as exc:
        if now < ended + GIVE_UP:
            raise NotYet(f"it is not known yet which forecast was the one of record ({exc})"[:200]) from None
        choice = {"model": of_record.FROZEN, "why": "it stayed unknown for 30 days which forecast was the one of record"}  # the rule: such a day has the frozen model's forecast
    combined = choice["model"] == of_record.COMBINED  # otherwise the frozen model's, whose file decided above that the day counts
    hours, miss = misses(forecast, load, of_record.levels(choice)[ls.LEVELS[ls.MIDDLE]] if combined else None)
    few = {} if miss else {"why": f"fewer than {ENOUGH_HOURS} usable hours"}
    which = {"record": of_record.COMBINED} if combined else {"record": of_record.FROZEN, "stand_in": choice.get("why")}
    return {"day": text, "counts": True, "hours": hours, "mean_miss_mw": miss} | few | which | {
        "forecast_sha256": checksum, "record_sha256": choice["forecast_sha256"] if combined else checksum, "load_sha256": sha}


def save(line: dict, made_at: pd.Timestamp) -> dict:
    """Add the line to the ledger, with the means so far and the checksum of the line before. A line is never changed."""
    home().mkdir(parents=True, exist_ok=True)
    before = bronze.read_jsonl(ledger_path())
    if line["day"] != f"{FIRST + len(lines()) * DAY:%Y-%m-%d}":
        raise Damaged(f"{line['day']} is not the day after the last line")
    entry = line | {"so_far": so_far([e for _, e in before], line), "unfinished": True, "made_at": made_at.isoformat(timespec="seconds"),
                    "score_code_sha256": live.sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")), "previous_line_sha256": live.sha(before[-1][0]) if before else None}
    bronze.append_jsonl(ledger_path(), entry)
    return entry


def run(clock=None) -> tuple[list[dict], str | None]:
    """Write the lines that can be written now, oldest day first, and say what the next one waits for, if anything. A day
    that cannot be scored yet holds the later ones back, so that the lines stay in order."""
    clock = clock or live.now
    with evening_run.only_one_run(home()):
        now = clock()
        done = {e["day"] for e in lines()}
        days = [d for d in pd.date_range(FIRST, min(LAST, now.tz_localize(None).normalize() - DAY)) if f"{d:%Y-%m-%d}" not in done]
        if not days:
            return [], None
        table, new, kept, months, seen = live_report.check(), [], {}, {}, of_record.uploads()  # GitHub is asked once for all days

        def fetch(day: pd.Timestamp) -> tuple[pd.Series, str]:  # each file is asked for once in a run
            if day not in kept:
                kept[day] = load_of(day, months)
            return kept[day]

        for day in days:
            try:
                new.append(save(make(day, table, now, fetch, seen), clock()))
            except NotYet as exc:
                return new, f"{day:%Y-%m-%d}: {exc}"
        return new, None


def shape(line: dict) -> dict:
    """The line with every figure hidden: what a trial may show."""
    hide = lambda v: {k: hide(w) for k, w in v.items()} if isinstance(v, dict) else "a number" if isinstance(v, float) else v  # noqa: E731
    return {k: (v[:12] if k.endswith("sha256") and v else hide(v) if k in ("mean_miss_mw", "so_far") else v) for k, v in line.items()}


def log(text: str) -> None:
    home().mkdir(parents=True, exist_ok=True)
    line = f"{live.now():%Y-%m-%d %H:%M:%S}  {text}"
    with (home() / "run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout is not None:  # None when started without a console
        print(line)


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--try", dest="day")
    a.add_argument("--copy-to", type=Path)
    a.add_argument("--upload", action="store_true")
    options = a.parse_args(arguments)
    if options.day:
        with evening_run.only_one_run(home()):  # it keeps downloads, and their list must not be written by two at once
            line = make(pd.Timestamp(options.day), live_report.check(), live.now())
        print(shape(line | {"so_far": so_far(lines(), line)}))
        return 0
    try:
        new, waiting = run()
        log("nothing to do" if not new and not waiting else ", ".join(f"wrote {e['day']}" for e in new) or "nothing written")
        if waiting:
            log(f"waiting: {waiting}")
        made = True
    except Exception as exc:
        made = False
        log(f"FAILED: {exc!r}")
        log(traceback.format_exc())
    if options.copy_to:
        try:
            copied, problems = evening_run.copy(options.copy_to, home())
            if copied:
                log(f"second copy in {options.copy_to}: {copied} file{'s' if copied > 1 else ''}")
        except Exception as exc:  # trouble with the copy never touches the score
            problems = [repr(exc)]
        for problem in problems:
            log(f"SECOND COPY: {problem}")
    if options.upload:  # also when nothing new was written: an upload that failed earlier is made good here
        try:
            done = evening_upload.ledger(branch=BRANCH, path=ledger_path(), note=NOTE)
            if done:
                log(done)
        except Exception as exc:
            log(f"UPLOAD: {exc!r}")
        try:
            evening_upload.keep(branch=BRANCH, place=home())
        except Exception as exc:
            log(f"UPLOAD: GitHub's list of the pushes could not be saved: {exc!r}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
