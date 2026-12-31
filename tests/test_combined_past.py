"""The combined forecast on the days of the finished test of 2026: the test's own figures must come out again, and the files say what they are."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import combined_past as cp  # noqa: E402
from gridcast import load_score as ls  # noqa: E402

AUDIT = ROOT / "data" / "audit"


def saved(name):
    path = AUDIT / name
    if not path.exists():
        pytest.skip("the file is not here, as in the container")
    return json.loads(path.read_text(encoding="utf-8"))


def made_up():
    hours = pd.date_range("2026-01-05 05:00", periods=24 * 28, freq="h", tz="UTC")
    local = hours.tz_convert("America/New_York")
    load = 5000 + 10.0 * local.hour + np.arange(len(hours)) % 7
    day = pd.Series(local.normalize().tz_localize(None), index=hours)
    x = pd.DataFrame({"load": load, "local_day": day, "local_hour": local.hour, "iso": load + 30, "iso_day_max": np.where(day < "2026-01-19", 7000.0, 9500.0)}, index=hours)
    off = lambda by: pd.DataFrame({level: load + by + 100 * (level - 0.5) for level in ls.LEVELS}, index=hours)  # noqa: E731
    return x, {cp.OPERATOR: off(30), cp.BENCHMARK: off(20), cp.SIMPLE: off(-20), cp.FROZEN: off(15), cp.COMBINED: off(10)}


def test_every_kind_of_hour_has_the_forecast_beside_each_other_one():
    x, f = made_up()
    out = cp.by_kind(x, f)
    assert set(out) == {"against ISO as published", "against benchmark", "against ISO, stronger simple rule", "against frozen model", "by month"}
    whole = out["against ISO as published"]["all hours"]
    assert set(whole) == {cp.OPERATOR, cp.COMBINED} and whole[cp.COMBINED]["mae"] == pytest.approx(10) and whole[cp.COMBINED]["mae_gain"][0] == pytest.approx(2 / 3)
    assert out["against frozen model"]["all hours"][cp.COMBINED]["mae_gain"][0] == pytest.approx(1 / 3)
    assert set(out["by month"]) == {"2026-01", "2026-02"} and set(out["by month"]["2026-01"]) == {"final", "benchmark"}


def test_days_are_sorted_by_the_peak_that_nyiso_expects():
    out = cp.by_peak(*made_up())
    assert {name: r["days"] for name, r in out.items() if r["days"]} == {"below 8,000 MW": 14, "9,000 MW or more": 14}
    assert out["9,000 MW or more"]["model"]["mae"] == pytest.approx(10) and out["9,000 MW or more"]["benchmark"]["mae"] == pytest.approx(20)


def test_another_test_is_noticed():
    found = {"a": {"hours": 10, "mae": 5.0}, "b": {"hours": 10, "mae": 5.0}, "c": {"hours": 9, "mae": 5.0}}
    assert cp.differs(found, {"a": {"hours": 10, "mae": 5.0}, "b": {"hours": 10, "mae": 5.01}, "c": {"hours": 10, "mae": 5.0}}, ["a", "b", "c"]) == ["b", "c"]


def test_the_public_files_belong_to_the_finished_test_and_say_that_they_are_no_test():
    kinds, test = saved("combined_2026.json"), saved("load_2026.json")
    for against in ("against ISO as published", "against ISO, stronger simple rule"):
        name = against.removeprefix("against ")
        assert kinds[against].keys() == test[against].keys()
        for part, r in kinds[against].items():
            assert r[name] == test[against][part][name] and r["combined"]["hours"] == r[name]["hours"]
    for part, r in kinds["against frozen model"].items():
        assert r["frozen model"]["mae"] == test["against benchmark"][part]["FINAL MODEL (average of three)"]["mae"]
    for name in ("combined_2026.json", "combined_days_2026.json", "combined_by_day_2026.json", "combined_levels_2026.json"):
        assert "Made afterwards on past days" in saved(name)["note"] and "Its parts were chosen on 2025 and 2026" in saved(name)["note"]


def test_days_and_hours_are_those_of_the_finished_test():
    days, old, levels, peaks = saved("combined_by_day_2026.json"), saved("load_by_day_2026.json"), saved("combined_levels_2026.json"), saved("combined_days_2026.json")
    assert len(days["days"]) == len(old["days"]) == days["all"]["days"] == 334 and days["all"]["hours"] == old["all"]["hours"]
    for new, was in zip(days["days"], old["days"]):
        assert (new["day"], new["hours"]) == (was["day"], was["hours"])
        assert new["mean_miss_mw"] is was["mean_miss_mw"] is None or {k: new["mean_miss_mw"][k] for k in ("operator", "simple_rule", "frozen")} == \
            {"operator": was["mean_miss_mw"]["operator"], "simple_rule": was["mean_miss_mw"]["simple_rule"], "frozen": was["mean_miss_mw"]["gridcast"]}
    assert set(levels) == {"note", "year", "unit", "levels", "days"} and [d["day"] for d in levels["days"]] == [d["day"] for d in days["days"]]
    for day in levels["days"]:
        assert set(day) == {"day", "hours"}
        for hour in day["hours"]:
            assert set(hour) == {"start", "hour", "mw"} and len(hour["mw"]) == 3 and hour["mw"] == sorted(hour["mw"])
    assert {k: v["days"] for k, v in peaks.items() if k != "note"} == {k: v["days"] for k, v in saved("load_days_2026.json").items()}
