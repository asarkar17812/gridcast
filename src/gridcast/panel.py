"""One complete hourly table for a zone, plus the decision-time rules.

Reference decision: at 10:00 Eastern on day D-1, forecast every hour of local
day D. ``available_at`` for a measured hour is its start plus two hours: one for
the hour to finish and one as a publication margin.

The files hold final values. Some were corrected after the day, so lagged load
and price here are slightly cleaner than a live system would have seen.
"""
from __future__ import annotations

import pandas as pd

from gridcast.ingestion import bronze
from gridcast.timeutil import EASTERN

DECISION_HOUR = 10
MEASUREMENT_DELAY = pd.Timedelta(hours=2)


def _silver(name: str, zone: str) -> pd.DataFrame:
    return pd.read_parquet(bronze.SILVER / f"nyiso_{name}.parquet", filters=[("zone", "==", zone)])


def _posted_in_time(frame: pd.DataFrame) -> pd.Series:
    """Was the file last written before the decision for this row's local day?

    Both sides are New York wall-clock time.
    """
    decision = frame["local_time"].dt.normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=DECISION_HOUR)
    return frame["file_mtime"] <= decision


def build(zone: str = "N.Y.C.", start: str = "2023-01-01", end: str = "2026-11-30") -> pd.DataFrame:
    """Hourly UTC-indexed panel over whole local days, start to end inclusive.

    ``iso_load_forecast`` comes from the newest forecast file posted before the
    decision: normally the one dated D, else an older one that also covers D.
    ``dam_posted`` is False on the few days when prices for D came out too late.
    """
    index = pd.date_range(
        pd.Timestamp(start, tz=EASTERN),
        pd.Timestamp(end, tz=EASTERN) + pd.DateOffset(days=1),
        freq="h",
        inclusive="left",
    ).tz_convert("UTC")
    out = pd.DataFrame(index=index.rename("valid_time"))
    for name in ["load", "dam_lbmp", "rt_lbmp"]:
        d = _silver(name, zone).set_index("valid_time")
        out[name] = d["value"].reindex(index)
        if name == "dam_lbmp":
            out["dam_posted"] = _posted_in_time(d).reindex(index, fill_value=False)

    f = _silver("load_forecast", zone)
    f = f[_posted_in_time(f)].sort_values("file_date").drop_duplicates("valid_time", keep="last").set_index("valid_time")
    out["iso_load_forecast"] = f["value"].reindex(index)
    out["iso_file_age_days"] = (f["local_time"].dt.normalize() - f["file_date"]).dt.days.reindex(index)

    local = index.tz_convert(EASTERN)
    out["local_day"] = pd.to_datetime(local.strftime("%Y-%m-%d"))
    out["local_hour"] = local.hour
    out["decision_time"] = decision_time(out["local_day"]).to_numpy()
    out["decision_time"] = out["decision_time"].dt.tz_localize("UTC")
    return out


def decision_time(local_day: pd.Series) -> pd.Series:
    naive = local_day - pd.Timedelta(days=1) + pd.Timedelta(hours=DECISION_HOUR)
    return naive.dt.tz_localize(EASTERN).dt.tz_convert("UTC").dt.tz_localize(None)
