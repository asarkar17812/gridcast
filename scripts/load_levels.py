"""The load model's own forecast for each hour of a finished test: its 5%, 50% and 95% levels, and nothing else.

    python scripts/load_levels.py --year 2026

Needs load_check.py for the same year, which saved the model's forecasts. This copies three of their seven levels to
data/audit/load_levels_YEAR.json, rounded to 1 MW, for the pages that show a past day. They are forecasts made afterwards, in a
test on past days, and the file says so. It holds nothing of NYISO's forecast, of the simple rules or of the load: `levels` is
given only the model's columns and the day and hour of each row.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast.ingestion import bronze  # noqa: E402

SHOWN = {"q05": 0.05, "q50": 0.5, "q95": 0.95}  # the columns that are copied, and the level of each


def levels(model: pd.DataFrame, local_day: pd.Series, local_hour: pd.Series) -> list[dict]:
    """One entry for each day: its hours in order, each with the start of the hour in UTC, the hour of the day in New York and
    the three levels in whole MW. ``model`` has the columns of ``SHOWN`` and is indexed by the start of the hour in UTC."""
    if list(model.columns) != list(SHOWN):
        raise ValueError(f"only the model's own levels {list(SHOWN)} may be given, not {list(model.columns)}")
    if not model.index.is_monotonic_increasing or model.isna().any().any():
        raise ValueError("the forecasts must be in order and complete")
    days = {}
    for start, day, hour, values in zip(model.index, local_day.loc[model.index], local_hour.loc[model.index], model.to_numpy()):
        days.setdefault(f"{day:%Y-%m-%d}", []).append({"start": f"{start.tz_convert('UTC'):%Y-%m-%dT%H:%M:%SZ}", "hour": int(hour), "mw": [int(round(float(v))) for v in values]})
    return [{"day": day, "hours": hours} for day, hours in days.items()]


def written(note: str, year: int, days: list[dict]) -> str:
    """The file's text: one day on each line, so that a change to a day shows as one changed line."""
    head = json.dumps({"note": note, "year": year, "unit": "MW", "levels": list(SHOWN.values())}, ensure_ascii=False)[:-1]
    return head + ', "days": [\n' + ",\n".join(json.dumps(day, separators=(",", ":")) for day in days) + "\n]}\n"


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--year", type=int, required=True)
    year = a.parse_args().year
    model = pd.read_parquet(bronze.SILVER / f"load_model_{year}.parquet", columns=list(SHOWN))
    when = pd.read_parquet(bronze.SILVER / "load_inputs.parquet", columns=["local_day", "local_hour"])
    days = levels(model, when["local_day"], when["local_hour"])
    note = (f"A test on past days, not forecasts saved in advance: the load model's own forecast for each hour of its test of {year}, made afterwards by scripts/load_check.py. "
            "For each hour the 5%, 50% and 95% level in MW, rounded to 1 MW. 'start' is the start of the hour in UTC, 'hour' the hour of the day in New York. "
            "Nothing of NYISO's forecast, of the simple rules or of the load is in this file. Made by scripts/load_levels.py.")
    path = bronze.ROOT / "data" / "audit" / f"load_levels_{year}.json"
    path.write_text(written(note, year, days), encoding="utf-8", newline="\n")
    print(f"{len(days)} days, {sum(len(d['hours']) for d in days)} hours, written to {path.relative_to(bronze.ROOT).as_posix()} ({path.stat().st_size:,} bytes)")
