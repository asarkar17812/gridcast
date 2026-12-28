"""Which of Gridcast's two forecasts is the one of record: the combined one, or the frozen model's in its place.

The rule is in forecasts/README.md. For a day and one of the three hours, the combined forecast (combined_run.py) is the one of
record if

- its file is the one that its ledger line names, with every hour and level, and was made by the files fixed for 2027, and
- that line was on GitHub in time, by the time GitHub gives the upload and not by the author's clock: before the day begins
  for the forecasts of 10:00 and 21:00, before 10:00 on the day for the one of 06:00.

Otherwise the frozen model's forecast of the same hour is. Whether a day counts in the test is not decided here: it follows from the
frozen model's file alone, as it did before there was a combined forecast. So the choice can neither add a day nor drop one.
"""
from __future__ import annotations

import pandas as pd

from gridcast import combined_run, evening_upload, live, today
from gridcast import load_score as ls
from gridcast.ingestion import bronze
from gridcast.timeutil import EASTERN

COMBINED, FROZEN = "combined", "frozen"
BRANCH = "combined-record"
HOURS = (combined_run.TEN, combined_run.EVENING, combined_run.SIX)


class NotKnownYet(RuntimeError):
    """The combined forecast can still come, or GitHub's list of uploads cannot be read now."""


def uploads() -> tuple[dict[bytes, str], str | None]:
    """GitHub's time of the first push that held each line of the combined ledger, and what went wrong if it could not be asked."""
    return evening_upload.first_seen(branch=BRANCH, place=combined_run.home())


def hours_of(day: pd.Timestamp, made: str) -> pd.DatetimeIndex:
    hours = pd.date_range(day.tz_localize(EASTERN), (day + pd.Timedelta(days=1)).tz_localize(EASTERN), freq="h", inclusive="left").tz_convert("UTC")
    return hours[hours.tz_convert(EASTERN).hour >= today.MADE_AT] if made == combined_run.SIX else hours


def _whole(table: pd.DataFrame, day: pd.Timestamp, made: str) -> bool:
    q = table.reindex(columns=combined_run.COLUMNS).to_numpy(dtype=float)
    return list(table.index) == list(hours_of(day, made)) and bool((q[:, 1:] >= q[:, :-1]).all())  # a missing value is not >=


def choose(day: str | pd.Timestamp, made: str, now: pd.Timestamp | None = None, seen: tuple[dict[bytes, str], str | None] | None = None) -> dict:
    """The forecast of record for ``day`` made at ``made`` (one of ``HOURS``): ``day``, ``made``, ``model`` ("combined" or "frozen"), ``file``,
    ``forecast_sha256``, ``made_at``, ``public_at`` for a combined one, and ``why`` if the frozen model's stands in. ``model`` is None
    if there is neither. ``seen`` is what ``uploads`` gives, for a program that asks about many days."""
    if made not in HOURS:
        raise ValueError(f"made is one of {HOURS}")
    day, now = pd.Timestamp(day), now or live.now()
    text, end, why = f"{day:%Y-%m-%d}", combined_run.too_late(day, made), []
    lines, (public, problem) = bronze.read_jsonl(combined_run.ledger_path()), seen or uploads()
    for i, (line, entry) in enumerate(lines):
        if (entry["day"], entry["made"]) != (text, made):
            continue
        path = combined_run.file_of(text, made)
        if not path.exists() or live.sha(path.read_bytes()) != entry["forecast_sha256"]:
            why.append("its file is missing or is not the one its record names")
        elif not _whole(pd.read_csv(path, index_col=0, parse_dates=True), day, made):
            why.append("its file lacks hours or levels")
        elif entry["model_sha256"] != combined_run.fixed()["combined"]:
            why.append("it was made by other files than those fixed for 2027")
        elif i + 1 < len(lines) and lines[i + 1][1]["previous_line_sha256"] != live.sha(line):
            why.append("its line in the record was changed")
        elif (when := public.get(line)) is not None and pd.Timestamp(when) < end:
            return {"day": text, "made": made, "model": COMBINED, "file": path.name, "forecast_sha256": entry["forecast_sha256"], "made_at": entry["made_at"], "public_at": str(when)}
        elif when is None and problem:
            raise NotKnownYet(problem)
        elif when is None and now < end:
            raise NotKnownYet("its line is not on GitHub yet")
        else:
            why.append("its line reached GitHub too late" if when is not None else "its line never reached GitHub")
    if now < end:
        raise NotKnownYet("the combined forecast can still come")
    out = {"day": text, "made": made, "model": None, "file": None, "forecast_sha256": None, "made_at": None, "why": why[0] if why else "there is no combined forecast"}
    found = combined_run.frozen(day, made)
    if found is not None:
        out |= {"model": FROZEN, "file": live.file_of(text, "main").name if made == combined_run.TEN else f"{text}.csv", "forecast_sha256": found[1]["forecast_sha256"], "made_at": found[1].get("made_at")}
    return out


def levels(choice: dict) -> pd.DataFrame:
    """The seven levels of the forecast that ``choose`` named, by the start of the hour."""
    day, made = pd.Timestamp(choice["day"]), choice["made"]
    mine = choice["model"] == COMBINED
    found = combined_run.saved(day, made) if mine else combined_run.frozen(day, made)
    if found is None or found[1]["forecast_sha256"] != choice["forecast_sha256"]:
        raise FileNotFoundError(f"the forecast of record for {choice['day']} of {made} cannot be read")
    prefix = "combined" if mine else combined_run.PREFIX[made]
    return found[0][[f"{prefix}_q{round(level * 100):02d}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1)
