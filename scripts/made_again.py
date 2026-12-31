"""Are the saved evening, same-day, noon and combined forecasts the ones their saved files give?

    python scripts/made_again.py

Each forecast is made again from the files whose checksums its ledger line names, step by step as its run program made it, and
compared with the forecast that was saved. Nothing is scored and no load of the forecast hours is read, so this may be run at
any time. A difference, or a file that can no longer be read, is named, and it then ends with 1. It reads only; the
forecasts and their records are not touched. The combined forecasts are made again by their own program
(gridcast/combined_run.py, ``again``).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src")]
from gridcast import combined_run, evening, evening_gains, evening_run, live, noon_run, today, today_run  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast import rain_snow_sun as rss  # noqa: E402
from gridcast.ingestion import bronze, bulletin, weather  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)


class Lost(Exception):
    """A file that the forecast was made from can no longer be read."""


# --- saved files, by the checksums the ledgers name ---------------------------


def manifests(*programs: str) -> list[Path]:
    places = {"evening": evening_run.home() / "manifest.jsonl", "today": today_run.home() / "manifest.jsonl", "noon": noon_run.home() / "manifest.jsonl", "daily": bronze.manifest_path(weather.SOURCE)}
    return [places[p] for p in programs]


def kept_row(sha: str, *programs: str) -> dict:
    """The list entry of a kept download whose file still has this checksum."""
    for manifest in manifests(*programs):
        for _, row in bronze.read_jsonl(manifest):
            path = bronze.ROOT / row["path"]
            if row.get("sha256") == sha and path.exists() and live.sha(path.read_bytes()) == sha:
                return row
    raise Lost(f"no kept file with checksum {sha[:12]}")


def kept(sha: str, *programs: str) -> bytes:
    return (bronze.ROOT / kept_row(sha, *programs)["path"]).read_bytes()


def city_load(row: dict) -> pd.Series:
    """New York City's hourly load in a kept file of NYISO's, read as the runs read it."""
    return evening_run.city_load(row)


def saved_table(path: Path, sha: str) -> pd.DataFrame:
    """A saved forecast, if the file is the one with this checksum."""
    if not path.exists() or live.sha(path.read_bytes()) != sha:
        raise Lost(f"{path.name} is not the file with checksum {sha[:12]}")
    return pd.read_csv(path, index_col=0, parse_dates=True)


def saved_inputs(day: pd.Timestamp, sha: str) -> pd.DataFrame:
    x = evening_run.saved_inputs(day, {"inputs_sha256": sha})
    if x is None:
        raise Lost(f"the inputs of 10:00 for {day:%Y-%m-%d} are not the file with checksum {sha[:12]}")
    return x


def station(text: bytes) -> pd.DataFrame:
    return evening.station_weather(bulletin.parse(text))


def named(entry: dict, key: str) -> str:
    """The checksum a ledger line gives under ``key``. A line that does not say what it started from cannot be made again."""
    if key not in entry:
        raise Lost(f"the ledger line names no {key}")
    return entry[key]


# --- a forecast made again ----------------------------------------------------


def evening_again(day: pd.Timestamp, entry: dict) -> pd.DataFrame:
    """The evening forecast for ``day`` from the files its ledger line names, as ``evening_run.make`` made it."""
    saved = saved_table(live.file_of(f"{day:%Y-%m-%d}", "main"), named(entry, "morning_forecast_sha256"))
    x = saved_inputs(day, named(entry, "morning_inputs_sha256"))
    sky, changed = pd.DataFrame(columns=list(rss.FIELDS.values()), index=x.index[:0], dtype=float), None
    if "first_bulletin_sha256" in entry:  # without it the run had neither rain, snow and sun nor weather news
        first = kept(entry["first_bulletin_sha256"], "daily")
        sky = rss.hourly(rss.read(first), day)
        if "newer_bulletin_sha256" in entry:
            changed = evening.change(station(kept(entry["newer_bulletin_sha256"], "evening")), station(first), day)
    if "evening_gains.py" in entry.get("model_code_sha256", {}):  # each hour of the last days by itself
        return pd.DataFrame(evening_gains.forecast(x, evening_run.levels(saved), sky, changed, seen_again(day, entry)), index=x.index, columns=ls.LEVELS)
    so_far = float("nan")  # a line from before that: one weight on the mean of today's misses
    if "load_sha256" in entry:  # without it the run had no news from the load
        before = evening_run.saved_forecast(day - DAY)
        if before is None:
            raise Lost(f"the forecast of 10:00 for {day - DAY:%Y-%m-%d} is not the file the daily ledger names")
        load, hours = city_load(kept_row(entry["load_sha256"], "evening")), before[0].index
        local = load.index.tz_convert(EASTERN)
        load = load[(local.normalize().tz_localize(None) == day - DAY) & (local.hour <= evening.LAST_HOUR)]
        so_far = evening.so_far(load.reindex(hours).to_numpy(), evening_run.levels(before[0]), hours.tz_convert(EASTERN).hour)
    return pd.DataFrame(evening.forecast(x, evening_run.levels(saved), sky, changed, so_far), index=x.index, columns=ls.LEVELS)


def seen_again(day: pd.Timestamp, entry: dict) -> pd.Series | None:
    """What the run knew of the load of the last seven days, from the files the line names, as ``evening_run.past_misses`` read it."""
    if "morning_forecasts_sha256" not in entry:  # the run had nothing from the load
        return None
    frames = []
    for text, sha in sorted(entry["morning_forecasts_sha256"].items()):
        one = pd.Timestamp(text)
        mine = one == day - DAY
        file = named(entry, "load_sha256") if mine else named(named(entry, "earlier_load_sha256"), text)
        load = city_load(kept_row(file, "evening"))
        local = load.index.tz_convert(EASTERN)
        load = load[(local.normalize().tz_localize(None) == one) & (local.hour <= (evening_gains.LAST_HOUR if mine else 23))]
        frames.append(evening_run.frame_of(saved_table(live.file_of(text, "main"), sha), load))
    return evening_run.known_from(frames, day)


def today_again(day: pd.Timestamp, entry: dict) -> pd.DataFrame:
    """The same-day forecast for ``day`` from the files its ledger line names, as ``today_run.make`` made it."""
    saved = saved_table(evening_run.file_of(f"{day:%Y-%m-%d}"), named(entry, "evening_forecast_sha256"))
    x = saved_inputs(day, named(entry, "morning_inputs_sha256"))
    hours = saved.index
    local = hours.tz_convert(EASTERN).hour
    so_far = late = float("nan")
    if "load_sha256" in entry:
        load = city_load(kept_row(entry["load_sha256"], "today"))
        so_far = today.so_far(load.reindex(hours).where(local <= today.LAST_KNOWN).to_numpy(), today_run.levels(saved), local)
    if "yesterday_evening_forecast_sha256" in entry and "yesterday_load_sha256" in entry:
        before = saved_table(evening_run.file_of(f"{day - DAY:%Y-%m-%d}"), entry["yesterday_evening_forecast_sha256"])
        load = city_load(kept_row(entry["yesterday_load_sha256"], "today"))
        late = today.late_yesterday(load.reindex(before.index).to_numpy(), today_run.levels(before), before.index.tz_convert(EASTERN).hour)
    changed = None
    if "newer_bulletin_sha256" in entry:  # the line names both bulletins or neither
        newer, older = (station(kept(entry[key], "today", "evening")) for key in ("newer_bulletin_sha256", "older_bulletin_sha256"))
        changed = evening.change(newer, older, day)
    rows = local >= today.MADE_AT
    return pd.DataFrame(today.forecast(x[rows], today_run.levels(saved)[rows], changed, so_far, late), index=hours[rows], columns=ls.LEVELS)


def noon_again(day: pd.Timestamp, entry: dict) -> pd.DataFrame:
    """The noon forecast for ``day`` from the files its ledger line names, as ``noon_run.make`` made it."""
    model, text = named(entry, "starts_from"), f"{day:%Y-%m-%d}"
    (six, first), (last, second) = noon_run.files(model, text)
    saved, night = noon_run.levels(saved_table(six, named(entry, "morning_forecast_sha256")), first), None
    if "evening_forecast_sha256" in entry:  # without it the run knew no miss from before 06:00
        night = noon_run.levels(saved_table(last, entry["evening_forecast_sha256"]), second)
        night = night[night.index < saved.index[0]]
    return noon_run.from_load(model, saved, night, city_load(kept_row(named(entry, "load_sha256"), "noon")))[0]


# --- the check: are the forecasts made again the saved ones? -------------------


def first_lines(lines: list[tuple[bytes, dict]], file_of) -> dict[pd.Timestamp, dict]:
    """For each day, its first ledger line whose file is the one it names."""
    out = {}
    for _, e in lines:
        path = file_of(e["day"])
        if pd.Timestamp(e["day"]) not in out and path.exists() and live.sha(path.read_bytes()) == e["forecast_sha256"]:
            out[pd.Timestamp(e["day"])] = e
    return out


def check() -> dict:
    """How far each saved forecast is from the same forecast made again, in MW. Nothing is scored."""
    out = {}
    for name, lines, file_of, again, prefix in (("evening forecast", bronze.read_jsonl(evening_run.ledger_path()), evening_run.file_of, evening_again, "evening"),
                                               ("same-day forecast", bronze.read_jsonl(today_run.ledger_path()), today_run.file_of, today_again, "today"),
                                               ("noon forecast", bronze.read_jsonl(noon_run.ledger_path()), noon_run.file_of, noon_again, "noon")):
        apart, lost = {}, {}
        for day, entry in first_lines(lines, file_of).items():
            saved = pd.read_csv(file_of(entry["day"]), index_col=0, parse_dates=True)[[f"{prefix}_q{round(level * 100):02d}" for level in ls.LEVELS]].to_numpy()
            try:
                made = again(day, entry)
            except Lost as exc:
                lost[entry["day"]] = str(exc)
                continue
            apart[entry["day"]] = float(np.abs(made.to_numpy().round(2) - saved).max()) if made.shape == saved.shape else float("inf")
        out[name] = {"days made again": len(apart), "largest difference from the saved forecast, MW": max(apart.values(), default=None),
                     "days that differ by more than 0.01 MW": sorted(d for d, v in apart.items() if v > 0.01), "days with a file that cannot be read": lost}
    mine = combined_run.again()  # by day and hour of making: the difference in MW, or which file is lost
    apart = {name: v for name, v in mine.items() if not isinstance(v, str)}
    out["combined forecast"] = {"days made again": len(apart), "largest difference from the saved forecast, MW": max(apart.values(), default=None),  # here a "day" is a day and its hour of making
                                "days that differ by more than 0.01 MW": sorted(name for name, v in apart.items() if v > 0.01),
                                "days with a file that cannot be read": {name: v for name, v in mine.items() if isinstance(v, str)}}
    return out


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=1))
    sys.exit(int(any(r["days that differ by more than 0.01 MW"] or r["days with a file that cannot be read"] for r in result.values())))
