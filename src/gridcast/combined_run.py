"""Make and keep Gridcast's combined forecast (combined.py), at three hours: the official forecast of the 2027 test.

    10:00  tomorrow's, once the mix (scripts/mix_forecast.py) is saved
    21:00  tomorrow's, once the evening forecast (evening_run.py) is saved
    06:00  today's from 06:00 on, once the same-day forecast (today_run.py) is saved

It downloads nothing. The forecasts it starts from, NYISO's load and the weather bulletins are the files that those programs and the
daily run have kept, each read by the checksum in its record. So the combined forecast knows exactly what the frozen model's
forecast of the same hour knows. It writes only to its own folder, and nothing that makes another forecast imports this file: if
it fails, the frozen model's forecast is saved already and stands in (of_record.py).

- ``data/combined/forecasts/YYYY-MM-DD.10.csv``, ``.21.csv``, ``.06.csv``  one forecast for that day, written once
- ``data/combined/ledger.jsonl``  one line for each: when it was made, from what, and its checksum, with the checksum of the line before

A forecast is worked out from its record's line alone (``forecast``), when it is made and whenever it is checked again.
"""
from __future__ import annotations

import json
import platform
from importlib.metadata import version
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from gridcast import combined, evening, evening_gains, evening_run, live, rain_snow_sun, today, today_run
from gridcast import load_score as ls
from gridcast.ingestion import bronze, bulletin, weather
from gridcast.timeutil import EASTERN

DAY = pd.Timedelta(days=1)
TEN, EVENING, SIX = "10:00", "21:00", "06:00"
# A forecast counts as combined only if it was made by these files as they are listed in forecasts/combined_files.json. The programs that
# read and prepare what they work on may be repaired, if every saved forecast then still comes out again (``again``). Each line names them.
MODEL = ("combined.py", "combined.json", "mild_day.py", "rain_snow_sun.py", "evening.py", "evening_gains.py", "evening_gains.json", "today.py")
READING = (*evening_run.READING, "evening_run.py", "today_run.py", "combined_run.py")
COLUMNS = [f"combined_q{round(level * 100):02d}" for level in ls.LEVELS]
PREFIX = {TEN: "model", EVENING: "evening", SIX: "today"}  # the columns of the frozen model's forecasts
FIRST_HOUR = {TEN: 9, EVENING: evening.MADE_AT, SIX: today.MADE_AT}  # a run looks for each from this hour on


class NotYet(RuntimeError):
    """What the forecast starts from is not saved yet."""


def home() -> Path:
    return bronze.ROOT / "data" / "combined"


def mix_home() -> Path:
    return bronze.ROOT / "data" / "mix"


def file_of(day: str, made: str) -> Path:
    return home() / "forecasts" / f"{day}.{made[:2]}.csv"


def ledger_path() -> Path:
    return home() / "ledger.jsonl"


def ledger() -> list[dict]:
    return [entry for _, entry in bronze.read_jsonl(ledger_path())]


# --- the files fixed for 2027 ---------------------------------------------------


def fixed() -> dict[str, dict[str, str]]:
    """``combined``: the checksums of ``MODEL``. ``mix``: those of the mix's two programs and of the pretrained model's two files."""
    return json.loads((live.OUT / "combined_files.json").read_text(encoding="utf-8"))


def versions() -> list[dict[str, str]]:
    """The checksums of ``MODEL`` that count: those in force, and any that were in force earlier in the year ("earlier" in the file). An
    entry is never removed or changed, so that a forecast that counted goes on counting."""
    return [fixed()["combined"], *fixed().get("earlier", [])]


def model_checksums() -> dict[str, str]:
    return evening_run.checksums(MODEL)


# --- saved files, by checksum -----------------------------------------------------


def _named(path: Path, sha: str) -> pd.DataFrame:
    if not path.exists() or live.sha(path.read_bytes()) != sha:
        raise FileNotFoundError(f"{path.name} is not the file with checksum {sha[:12]}")
    return pd.read_csv(path, index_col=0, parse_dates=True)


def _kept(sha: str) -> dict:
    """The list entry of a download that the daily, the evening or the same-day run has kept, if its file still has this checksum."""
    for manifest in (evening_run.home() / "manifest.jsonl", today_run.home() / "manifest.jsonl", bronze.manifest_path(weather.SOURCE)):
        for _, row in bronze.read_jsonl(manifest):
            path = bronze.ROOT / row["path"]
            if row.get("sha256") == sha and path.exists() and live.sha(path.read_bytes()) == sha:
                return row
    raise FileNotFoundError(f"no kept file has the checksum {sha[:12]}")


def _text(sha: str) -> bytes:
    return (bronze.ROOT / _kept(sha)["path"]).read_bytes()


def _station(sha: str) -> pd.DataFrame:
    return evening.station_weather(bulletin.parse(_text(sha)))


def _load(sha: str) -> pd.Series:
    return evening_run.city_load(_kept(sha))


def _levels(table: pd.DataFrame, prefix: str = "combined") -> np.ndarray:
    return table[[f"{prefix}_q{round(level * 100):02d}" for level in ls.LEVELS]].to_numpy(dtype=float)


def _either(day: str, made: str, sha: str) -> tuple[pd.DatetimeIndex, np.ndarray]:
    """The hours and levels of the forecast with this checksum: a combined one, or the frozen model's."""
    path = file_of(day, made)
    if path.exists() and live.sha(path.read_bytes()) == sha:
        table = _named(path, sha)
        return table.index, _levels(table)
    table = _named({TEN: live.file_of(day, "main"), EVENING: evening_run.file_of(day)}[made], sha)
    return table.index, _levels(table, PREFIX[made])


def _inputs(day: pd.Timestamp, sha: str) -> pd.DataFrame:
    x = evening_run.saved_inputs(day, {"inputs_sha256": sha})
    if x is None:
        raise FileNotFoundError(f"the inputs of 10:00 for {day:%Y-%m-%d} are not the file with checksum {sha[:12]}")
    return x


def saved(day: pd.Timestamp, made: str) -> tuple[pd.DataFrame, dict] | None:
    """A combined forecast and its ledger line, if its file is the one a line names."""
    path = file_of(f"{day:%Y-%m-%d}", made)
    if not path.exists():
        return None
    sha = live.sha(path.read_bytes())
    for entry in ledger():
        if (entry["day"], entry["made"], entry["forecast_sha256"]) == (f"{day:%Y-%m-%d}", made, sha):
            return pd.read_csv(path, index_col=0, parse_dates=True), entry
    return None


def frozen(day: pd.Timestamp, made: str) -> tuple[pd.DataFrame, dict] | None:
    """The frozen model's forecast of the same hour and its ledger line."""
    if made == TEN:
        return evening_run.saved_forecast(day)
    if made == EVENING:
        return today_run.evening_forecast(day)
    path = today_run.file_of(f"{day:%Y-%m-%d}")
    sha = live.sha(path.read_bytes()) if path.exists() else None
    line = next((e for e in today_run.ledger() if (e["day"], e["forecast_sha256"]) == (f"{day:%Y-%m-%d}", sha)), None)
    return None if line is None else (pd.read_csv(path, index_col=0, parse_dates=True), line)


# --- what a forecast is made from ---------------------------------------------------


def _taken(line: dict, *keys: str) -> dict:
    return {key: line[key] for key in keys if key in line}


def parts_of_ten(day: pd.Timestamp) -> dict:
    morning = frozen(day, TEN)
    if morning is None:
        raise NotYet("the frozen model's forecast of 10:00 is not saved yet")
    path = mix_home() / "forecasts" / f"{day:%Y-%m-%d}.csv"
    sha = live.sha(path.read_bytes()) if path.exists() else None
    line = next((e for _, e in bronze.read_jsonl(mix_home() / "ledger.jsonl") if (e["day"], e["forecast_sha256"]) == (f"{day:%Y-%m-%d}", sha)), None)
    if line is None:
        raise NotYet("the mix is not saved yet")
    if line["model_sha256"] != fixed()["mix"]:
        raise ValueError("the mix was not made by the files fixed for 2027")
    if line["morning_forecast_sha256"] != morning[1]["forecast_sha256"]:
        raise ValueError("the mix was made from another forecast of 10:00 than the saved one")
    x = _inputs(day, morning[1]["inputs_sha256"])
    parts = {"morning_forecast_sha256": morning[1]["forecast_sha256"], "morning_inputs_sha256": morning[1]["inputs_sha256"], "mix_forecast_sha256": sha, "missing": []}
    parts["starts_from"] = "the mix without its pretrained model" if combined.without_series(x).any() else "the mix"
    first = evening_run.first_bulletin(day, x)
    if first is None:
        parts["missing"].append("the bulletin behind the forecast of 10:00")
    else:
        parts["first_bulletin_sha256"] = live.sha(first[0])
    return parts


def parts_of_evening(day: pd.Timestamp) -> dict:
    ten, present = saved(day, TEN), frozen(day, EVENING)
    if ten is None:
        raise NotYet("the combined forecast of 10:00 is not saved")
    if present is None:
        raise NotYet("the frozen model's evening forecast is not saved yet")
    line, past, theirs = present[1], {}, []
    if line["morning_forecast_sha256"] != ten[1]["morning_forecast_sha256"]:
        raise ValueError("the evening forecast was made from another forecast of 10:00")
    for text, sha in sorted(line.get("morning_forecasts_sha256", {}).items()):  # the days whose load the evening run could use
        mine = saved(pd.Timestamp(text), TEN)
        past[text] = sha if mine is None else mine[1]["forecast_sha256"]
        theirs += [text] if mine is None else []
    parts = {"ten_forecast_sha256": ten[1]["forecast_sha256"], "frozen_forecast_sha256": line["forecast_sha256"]}
    parts |= _taken(line, "morning_forecast_sha256", "morning_inputs_sha256", "first_bulletin_sha256", "newer_bulletin_sha256", "newer_bulletin_run", "load_sha256", "load_hours", "earlier_load_sha256")
    return parts | {"past_forecasts_sha256": past, "past_frozen_days": theirs, "missing": list(line["missing"])}


def parts_of_six(day: pd.Timestamp) -> dict:
    last, present = saved(day, EVENING), frozen(day, SIX)
    if last is None:
        raise NotYet("the combined evening forecast is not saved")
    if present is None:
        raise NotYet("the frozen model's same-day forecast is not saved yet")
    line, before = present[1], saved(day - DAY, EVENING)
    if line["evening_forecast_sha256"] != last[1]["frozen_forecast_sha256"]:
        raise ValueError("the same-day forecast was made from another evening forecast")
    parts = {"evening_forecast_sha256": last[1]["forecast_sha256"], "frozen_forecast_sha256": line["forecast_sha256"]}
    parts |= _taken(line, "morning_forecast_sha256", "morning_inputs_sha256", "load_sha256", "load_hours", "yesterday_load_sha256", "yesterday_evening_forecast_sha256", "older_bulletin_sha256", "newer_bulletin_sha256",
                    "newer_bulletin_run")
    if before is not None and "yesterday_load_sha256" in parts:
        parts["yesterday_evening_forecast_sha256"] = before[1]["forecast_sha256"]
    return parts | {"missing": list(line["missing"])}


PARTS = {TEN: parts_of_ten, EVENING: parts_of_evening, SIX: parts_of_six}


# --- the forecast from its parts -------------------------------------------------------


def _ten(day: pd.Timestamp, parts: dict) -> pd.DataFrame:
    x, mix = _inputs(day, parts["morning_inputs_sha256"]), _named(mix_home() / "forecasts" / f"{day:%Y-%m-%d}.csv", parts["mix_forecast_sha256"])
    if list(mix.index) != list(x.index):
        raise ValueError("the mix and the inputs have other hours")
    begin = combined.start(x, *(_levels(mix, part) for part in ("mix", "weather", "network")))
    sky = pd.DataFrame(columns=list(rain_snow_sun.FIELDS.values()), index=x.index[:0], dtype=float)
    if "first_bulletin_sha256" in parts:
        sky = rain_snow_sun.hourly(rain_snow_sun.read(_text(parts["first_bulletin_sha256"])), day)
    return pd.DataFrame(combined.at_ten(x, begin, sky), index=x.index)


def _past(day: pd.Timestamp, parts: dict) -> pd.Series | None:
    """What was known at 21:00 of the misses of the last seven days, as ``evening_run.past_misses`` finds it, against the forecasts named."""
    frames = []
    for text, sha in sorted(parts["past_forecasts_sha256"].items()):
        one, (hours, q) = pd.Timestamp(text), _either(text, TEN, sha)
        mine = one == day - DAY
        load = _load(parts["load_sha256"] if mine else parts["earlier_load_sha256"][text])
        local = load.index.tz_convert(EASTERN)
        load = load[(local.normalize().tz_localize(None) == one) & (local.hour <= (evening_gains.LAST_HOUR if mine else 23))]
        frames.append(pd.DataFrame({"load": load.reindex(hours).to_numpy(), "middle": q[:, ls.MIDDLE], "low": q[:, 0], "high": q[:, -1]}, index=hours))
    return evening_run.known_from(frames, day) if frames else None


def _evening(day: pd.Timestamp, parts: dict) -> pd.DataFrame:
    x, changed = _inputs(day, parts["morning_inputs_sha256"]), None
    ten = _levels(_named(file_of(f"{day:%Y-%m-%d}", TEN), parts["ten_forecast_sha256"]))
    if "newer_bulletin_sha256" in parts:
        changed = evening.change(_station(parts["newer_bulletin_sha256"]), _station(parts["first_bulletin_sha256"]), day)
    return pd.DataFrame(combined.at_evening(x, ten, changed, _past(day, parts)), index=x.index)


def _six(day: pd.Timestamp, parts: dict) -> pd.DataFrame:
    x, changed, so_far, late = _inputs(day, parts["morning_inputs_sha256"]), None, float("nan"), float("nan")
    local, q = x.index.tz_convert(EASTERN).hour, _levels(_named(file_of(f"{day:%Y-%m-%d}", EVENING), parts["evening_forecast_sha256"]))
    if "load_sha256" in parts:
        so_far = today.so_far(_load(parts["load_sha256"]).reindex(x.index).where(local <= today.LAST_KNOWN).to_numpy(), q, local)
    if "yesterday_load_sha256" in parts:
        hours, before = _either(f"{day - DAY:%Y-%m-%d}", EVENING, parts["yesterday_evening_forecast_sha256"])
        late = today.late_yesterday(_load(parts["yesterday_load_sha256"]).reindex(hours).to_numpy(), before, hours.tz_convert(EASTERN).hour)
    if "newer_bulletin_sha256" in parts:
        changed = evening.change(_station(parts["newer_bulletin_sha256"]), _station(parts["older_bulletin_sha256"]), day)
    rows = local >= today.MADE_AT
    return pd.DataFrame(combined.at_six(x[rows], q[rows], changed, so_far, late), index=x.index[rows])


def forecast(day: pd.Timestamp, made: str, parts: dict) -> pd.DataFrame:
    """The forecast from the files that ``parts`` names by checksum, and from nothing else. A ledger line has all of them."""
    q = {TEN: _ten, EVENING: _evening, SIX: _six}[made](day, parts).set_axis(COLUMNS, axis=1)
    if not len(q) or not np.isfinite(q.to_numpy()).all() or (np.diff(q.to_numpy(), axis=1) < 0).any():
        raise ValueError("the forecast is missing or its levels cross")
    q.insert(0, "local_hour", q.index.tz_convert(EASTERN).hour)
    return q.rename_axis("valid_time_utc")


def again() -> dict[str, float | str]:
    """How far each saved forecast is from the same one made again from its ledger line, in MW, or which file is lost. Reads only."""
    out = {}
    for entry in ledger():
        day, path = pd.Timestamp(entry["day"]), file_of(entry["day"], entry["made"])
        try:
            kept = _named(path, entry["forecast_sha256"])
            out[f"{entry['day']} {entry['made']}"] = float(np.abs(forecast(day, entry["made"], entry)[COLUMNS].to_numpy().round(2) - kept[COLUMNS].to_numpy()).max())
        except (OSError, KeyError) as exc:
            out[f"{entry['day']} {entry['made']}"] = str(exc)
    return out


# --- record --------------------------------------------------------------------------------


def _aside(path: Path) -> Path:
    """Give a file that no longer fits its record another name, so that a good one can take its place."""
    k = next(k for k in range(1, 1000) if not path.with_name(f"{path.name}.{k}.aside").exists())
    return path.rename(path.with_name(f"{path.name}.{k}.aside"))


def mend(public: bytes) -> str | None:
    """Put the public ledger in the place of the one here, if the one here does not continue it: an older copy, or a damaged one. Otherwise
    every later upload would be refused, and no later forecast would count. The one found here is kept under another name. A forecast
    whose line is lost that way is made again while it is due. Returns what was done, or None."""
    path = ledger_path()
    here = path.read_bytes() if path.exists() else b""
    if here.startswith(public):
        return None
    kept = _aside(path).name if path.exists() else None
    draft = path.with_suffix(".part")
    live._write(draft, public)
    draft.replace(path)
    return "the ledger here did not continue the public one, which was put in its place" + (f"; the old one is kept as {kept}" if kept else "")


def save(table: pd.DataFrame, parts: dict, day: pd.Timestamp, made: str, made_at: pd.Timestamp) -> dict:
    """Write the forecast once. Draft first, then the ledger line, then the final name, each forced to disk."""
    final = file_of(f"{day:%Y-%m-%d}", made)
    final.parent.mkdir(parents=True, exist_ok=True)
    if final.exists():  # damaged, or its line is lost: nothing is thrown away
        _aside(final)
    text, lines = table.round(2).to_csv(lineterminator="\n").encode(), bronze.read_jsonl(ledger_path())
    entry = {"day": f"{day:%Y-%m-%d}", "made": made, "made_at": made_at.isoformat(timespec="seconds"), **parts, "forecast_sha256": live.sha(text), "model_sha256": model_checksums(),
             "reading_code_sha256": evening_run.checksums(READING),
             "versions": {p: version(p) for p in ("numpy", "pandas", "scipy")} | {"python": platform.python_version()}, "system": f"{platform.system()} {platform.machine()}",
             "previous_line_sha256": live.sha(lines[-1][0]) if lines else None}
    draft = final.with_suffix(".csv.part")
    draft.unlink(missing_ok=True)
    live._write(draft, text)
    bronze.append_jsonl(ledger_path(), entry)
    live._name_once(draft, final)
    return entry


def finish_interrupted() -> None:
    """Complete a save that stopped between the ledger line and the final name. A draft that cannot be read or renamed now is left for the next run."""
    for entry in ledger():
        final = file_of(entry["day"], entry["made"])
        draft = final.with_suffix(".csv.part")
        try:
            if not final.exists() and draft.exists() and live.sha(draft.read_bytes()) == entry["forecast_sha256"]:
                live._name_once(draft, final)
        except OSError:
            pass


def due(now: pd.Timestamp) -> list[tuple[pd.Timestamp, str]]:
    """The forecasts that can be made at ``now`` (New York time) and are not saved, in the order they build on each other."""
    this = now.tz_localize(None).normalize()
    wanted = [(this, SIX)] * (FIRST_HOUR[SIX] <= now.hour < today_run.TOO_LATE) + [(this + DAY, made) for made in (TEN, EVENING) if now.hour >= FIRST_HOUR[made]]
    return [(day, made) for day, made in wanted if saved(day, made) is None]


def too_late(day: pd.Timestamp, made: str) -> pd.Timestamp:
    """A forecast must be public before this moment to be the one of record: the start of the day, and 10:00 for the forecast of 06:00."""
    return (day + pd.Timedelta(hours=today_run.TOO_LATE if made == SIX else 0)).tz_localize(EASTERN)


def run(clock: Callable[[], pd.Timestamp] = live.now, public: bytes | None = None, notes: list[str] | None = None) -> tuple[list[dict], dict[str, Exception]]:
    """Make and save every forecast that is due. Returns the new ledger lines, and for each forecast that could not be made the reason.
    ``public`` is the ledger on GitHub, if it could be read; what had to be mended is put into ``notes``."""
    notes = [] if notes is None else notes
    with evening_run.only_one_run(home()):
        if public is not None and (done := mend(public)):
            notes.append(done)
        finish_interrupted()
        new, failed = [], {}
        for day, made in due(clock()):
            try:
                if model_checksums() != fixed()["combined"]:
                    raise RuntimeError("the files here are not those fixed for 2027")
                parts = PARTS[made](day)
                table, made_at = forecast(day, made, parts), clock()
                if made_at >= too_late(day, made):
                    raise RuntimeError("it is too late: a forecast now would not count")
                new.append(save(table, parts, day, made, made_at))
            except Exception as exc:  # one that fails must not stop the next
                failed[f"{day:%Y-%m-%d} {made}"] = exc
        return new, failed
