"""A finished test day by day: three mean misses a day, no forecast, no load, and no means from a few hours."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from gridcast import load_score as ls

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import load_by_day as lbd  # noqa: E402


def made_up(days: int = 3):
    hours = pd.date_range("2026-01-01 05:00", periods=24 * days, freq="h", tz="UTC")
    local = hours.tz_convert("America/New_York")
    x = pd.DataFrame({"local_day": local.normalize().tz_localize(None), "local_hour": local.hour, "load": 5000.0 + local.hour}, index=hours)
    levels = lambda above: pd.DataFrame({q: x["load"] + above + 400 * (q - 0.5) for q in ls.LEVELS}, index=hours)  # noqa: E731
    return x, {"gridcast": levels(60.0), "operator": levels(-110.0), "simple_rule": levels(90.0)}


def test_each_day_has_its_three_means_and_the_hours_inside_the_range():
    x, forecasts = made_up()
    out = lbd.by_day(x, forecasts)
    assert [d["day"] for d in out["days"]] == ["2026-01-01", "2026-01-02", "2026-01-03"] and all(d["hours"] == 24 for d in out["days"])
    assert out["days"][0]["mean_miss_mw"] == {"gridcast": 60.0, "operator": 110.0, "simple_rule": 90.0} and out["days"][0]["hours_in_90"] == 24
    assert out["all"] == {"days": 3, "hours": 72, "mean_miss_mw": {"gridcast": 60.0, "operator": 110.0, "simple_rule": 90.0}, "hours_in_90": 72}
    assert set(out["days"][0]) == {"day", "hours", "mean_miss_mw", "hours_in_90"}  # no forecast, no load, no hourly figure


def test_a_day_with_few_usable_hours_has_no_means_but_counts_in_the_whole():
    x, forecasts = made_up()
    x.loc[x.index[24 + 11 : 48], "load"] = np.nan  # the second day keeps eleven hours
    forecasts["gridcast"].iloc[:24] += 500.0  # and on the first day the load is below the whole range
    out = lbd.by_day(x, forecasts)
    second = out["days"][1]
    assert second["hours"] == 11 and second["mean_miss_mw"] is None and second["hours_in_90"] is None
    assert out["days"][0]["hours_in_90"] == 0 and out["days"][0]["mean_miss_mw"]["gridcast"] == 560.0
    assert out["all"]["hours"] == 59 and out["all"]["mean_miss_mw"]["operator"] == 110.0 and out["all"]["hours_in_90"] == 35
