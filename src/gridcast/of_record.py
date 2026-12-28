"""Which of Gridcast's two forecasts is the one of record: the combined one, or the frozen model's in its place.

The rule is in forecasts/README.md. For a day and one of the three hours, the combined forecast (combined_run.py) is the one of
record if

- its file is the one that its ledger line names, with every hour and level, and was made by the files fixed for 2027, and
- that line was on GitHub in time, by the time GitHub gives the upload and not by the author's clock: before the day begins
  for the forecasts of 10:00 and 21:00, before 10:00 on the day for the one of 06:00.

Otherwise the frozen model's forecast of the same hour is, and it says why. Nothing is guessed: while GitHub's list cannot be read, or does not
show the whole record, or shows a line that is missing here, there is no answer. Whether a day counts in the test is not decided here: it follows from the
frozen model's file alone, as it did before there was a combined forecast. So the choice can neither add a day nor drop one.
"""
from __future__ import annotations

import json

import pandas as pd

from gridcast import combined_run, evening_upload, live, today
from gridcast import load_score as ls
from gridcast.ingestion import bronze
from gridcast.timeutil import EASTERN

COMBINED, FROZEN = "combined", "frozen"
BRANCH = "combined-record"
LAG = pd.Timedelta(hours=1)  # GitHub's list can be a little behind: so long after the last moment a line that is not on it may still appear
HOURS = (combined_run.TEN, combined_run.EVENING, combined_run.SIX)


class NotKnownYet(RuntimeError):
    """The combined forecast can still come, or GitHub's list of uploads cannot be read now."""


def uploads() -> tuple[dict[bytes, str], str | None]:
    """GitHub's time of the first push that held each line of the combined ledger, and why its list cannot settle a line that is late
    or missing on it: it could not be read, or it does not reach back to the start of the branch."""
    try:
        seen, problem = evening_upload.first_seen(branch=BRANCH, place=combined_run.home())
        pushes = [*evening_upload.saved(combined_run.home()), *([] if problem else evening_upload.listed(branch=BRANCH))]
    except Exception as exc:  # git that does not answer in time, say
        return {}, f"the uploads to {BRANCH} could not be read ({exc!r})"
    if not problem and pushes and not any(u["activity_type"] == "branch_creation" for u in pushes):
        problem = f"GitHub's list of the uploads to {BRANCH} does not reach back to its start"
    return seen, problem


def hours_of(day: pd.Timestamp, made: str) -> pd.DatetimeIndex:
    hours = pd.date_range(day.tz_localize(EASTERN), (day + pd.Timedelta(days=1)).tz_localize(EASTERN), freq="h", inclusive="left").tz_convert("UTC")
    return hours[hours.tz_convert(EASTERN).hour >= today.MADE_AT] if made == combined_run.SIX else hours


def _whole(table: pd.DataFrame, day: pd.Timestamp, made: str) -> bool:
    q = table.reindex(columns=combined_run.COLUMNS).to_numpy(dtype=float)
    return list(table.index) == list(hours_of(day, made)) and bool((q[:, 1:] >= q[:, :-1]).all())  # a missing value is not >=


def choose(day: str | pd.Timestamp, made: str, now: pd.Timestamp | None = None, seen: tuple[dict[bytes, str], str | None] | None = None, lines: list[tuple[bytes, dict]] | None = None) -> dict:
    """The forecast of record for ``day`` made at ``made`` (one of ``HOURS``): ``day``, ``made``, ``model`` ("combined" or "frozen"), ``file``,
    ``forecast_sha256``, ``made_at``, ``public_at`` for a combined one, and ``why`` if the frozen model's stands in. ``model`` is None
    if there is neither. A program that asks about many days passes ``seen``, what ``uploads`` gives, and ``lines``, the combined ledger as ``bronze.read_jsonl`` reads it."""
    if made not in HOURS:
        raise ValueError(f"made is one of {HOURS}")
    day, now = pd.Timestamp(day), now or live.now()
    text, end, why = f"{day:%Y-%m-%d}", combined_run.too_late(day, made), []
    lines, (public, problem) = bronze.read_jsonl(combined_run.ledger_path()) if lines is None else lines, seen or uploads()
    for i, (line, entry) in enumerate(lines):
        if (entry["day"], entry["made"]) != (text, made):
            continue
        path = combined_run.file_of(text, made)
        if not path.exists() or live.sha(path.read_bytes()) != entry["forecast_sha256"]:
            why.append("its file is missing or is not the one its record names")
        elif not _whole(pd.read_csv(path, index_col=0, parse_dates=True), day, made):
            why.append("its file lacks hours or levels")
        elif entry["model_sha256"] not in combined_run.versions():
            why.append("it was made by other files than those fixed for 2027")
        elif i + 1 < len(lines) and lines[i + 1][1]["previous_line_sha256"] != live.sha(line):
            why.append("its line in the record was changed")
        elif (when := public.get(line)) is not None and pd.Timestamp(when) < end:
            return {"day": text, "made": made, "model": COMBINED, "file": path.name, "forecast_sha256": entry["forecast_sha256"], "made_at": entry["made_at"], "public_at": str(when)}
        elif problem:  # a line dated late by a list with gaps may have been there earlier
            raise NotKnownYet(problem)
        elif when is None and now < end + LAG:
            raise NotKnownYet("its line is not on GitHub yet")
        else:
            why.append("its line reached GitHub too late" if when is not None else "its line never reached GitHub")
    if now < end:
        raise NotKnownYet("the combined forecast can still come")
    here = {line for line, _ in lines}
    for line in public.keys() - here:
        try:
            other = json.loads(line)
        except ValueError:
            continue
        if (other.get("day"), other.get("made")) == (text, made):
            raise NotKnownYet("GitHub has a line for this forecast that is missing in the ledger here")
    if problem and not why:
        raise NotKnownYet(problem)
    out = {"day": text, "made": made, "model": None, "file": None, "forecast_sha256": None, "made_at": None, "why": why[0] if why else "there is no combined forecast"}
    found = combined_run.frozen(day, made)
    if found is not None:
        out |= {"model": FROZEN, "file": live.file_of(text, "main").name if made == combined_run.TEN else f"{text}.csv", "forecast_sha256": found[1]["forecast_sha256"], "made_at": found[1].get("made_at")}
    return out


def levels(choice: dict) -> pd.DataFrame:
    """The seven levels of the forecast that ``choose`` named, by the start of the hour."""
    day, made = pd.Timestamp(choice["day"]), choice["made"]
    if choice["model"] == COMBINED:
        path, prefix = combined_run.file_of(choice["day"], made), "combined"
        table = pd.read_csv(path, index_col=0, parse_dates=True) if path.exists() and live.sha(path.read_bytes()) == choice["forecast_sha256"] else None
    else:
        found, prefix = combined_run.frozen(day, made), combined_run.PREFIX[made]
        table = found[0] if found is not None and found[1]["forecast_sha256"] == choice["forecast_sha256"] else None
    if table is None:
        raise FileNotFoundError(f"the forecast of record for {choice['day']} of {made} cannot be read")
    return table[[f"{prefix}_q{round(level * 100):02d}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1)
