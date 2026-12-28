"""The published levels of a finished test: three of the model's own levels for each hour, and nothing that is not the model's."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import load_levels as ll  # noqa: E402


def made_up():
    hours = pd.date_range("2026-03-07 05:00", periods=47, freq="h", tz="UTC")  # 7 March, and 8 March 2026 with its 23 hours
    local = hours.tz_convert("America/New_York")
    model = pd.DataFrame({"q05": 5000.4, "q50": 5200.5 + local.hour, "q95": 5400.6}, index=hours)
    return model, pd.Series(local.normalize().tz_localize(None), index=hours), pd.Series(local.hour, index=hours)


def test_each_hour_has_its_start_its_hour_and_three_whole_numbers():
    model, day, hour = made_up()
    out = ll.levels(model, day, hour)
    assert [d["day"] for d in out] == ["2026-03-07", "2026-03-08"] and len(out[0]["hours"]) == 24
    assert out[0]["hours"][0] == {"start": "2026-03-07T05:00:00Z", "hour": 0, "mw": [5000, 5200, 5401]}
    assert out[0]["hours"][13] == {"start": "2026-03-07T18:00:00Z", "hour": 13, "mw": [5000, 5214, 5401]}
    assert len(out[1]["hours"]) == 23 and [h["hour"] for h in out[1]["hours"]][:4] == [0, 1, 3, 4]  # the clocks go forward on 8 March 2026


def test_anything_but_the_models_own_levels_is_refused():
    model, day, hour = made_up()
    with pytest.raises(ValueError, match="only the model's own levels"):
        ll.levels(model.assign(iso=7777.0), day, hour)
    with pytest.raises(ValueError, match="only the model's own levels"):
        ll.levels(model.rename(columns={"q50": "load"}), day, hour)
    with pytest.raises(ValueError, match="in order and complete"):
        ll.levels(model.iloc[::-1], day, hour)


def test_the_text_reads_back_and_has_one_day_on_each_line():
    model, day, hour = made_up()
    text = ll.written("a note", 2026, ll.levels(model, day, hour))
    back = json.loads(text)
    assert list(back) == ["note", "year", "unit", "levels", "days"] and back["levels"] == [0.05, 0.5, 0.95] and back["unit"] == "MW"
    assert len(text.splitlines()) == 4 and len(back["days"]) == 2


def test_the_published_file_holds_only_what_it_says():
    path = ROOT / "data" / "audit" / "load_levels_2026.json"
    if not path.exists():
        pytest.skip("the file is not here, as in the container")
    saved = json.loads(path.read_text(encoding="utf-8"))
    by_day = json.loads((ROOT / "data" / "audit" / "load_by_day_2026.json").read_text(encoding="utf-8"))
    assert list(saved) == ["note", "year", "unit", "levels", "days"] and "not forecasts saved in advance" in saved["note"]
    assert [(d["day"], len(d["hours"])) for d in saved["days"]] == [(d["day"], d["hours"]) for d in by_day["days"]]  # the same days and hours as the scores by day
    starts = []
    for day in saved["days"]:
        assert set(day) == {"day", "hours"}
        for hour in day["hours"]:
            assert set(hour) == {"start", "hour", "mw"} and len(hour["mw"]) == 3 and all(type(v) is int for v in hour["mw"]) and hour["mw"] == sorted(hour["mw"])
            starts.append(hour["start"])
    assert starts == sorted(set(starts)) and len(starts) == by_day["all"]["hours"]
