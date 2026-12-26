import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import load_inputs
from test_load import _world

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from load_experiments import forecast, heating_sensitivity, neighbors, trend_vs_sign  # noqa: E402


def archive():
    p, tables = _world("2024-11-01", 85)
    x = load_inputs.build(p, tables)
    base = pd.DataFrame(
        x.iso.to_numpy()[:, None] + np.arange(-3, 4) * 50,
        columns="q05 q10 q25 q50 q75 q90 q95".split(), index=x.index,
    )
    return x, base


def test_forecasts_ignore_unavailable_load_and_later_weather():
    x, base = archive()
    day = pd.Timestamp("2025-01-10")
    dirty = x.copy()
    dirty.loc[x.index >= pd.Timestamp("2025-01-09 09:00", tz="America/New_York"), "load"] = 1e6
    dirty.loc[x.local_day > day, "wind"] = 1e6
    original = forecast(x, base, 2025)
    changed = forecast(dirty, base, 2025)
    for name, f in original.items():
        rows = x.index[x.local_day == day]
        pd.testing.assert_frame_equal(f.loc[rows], changed[name].loc[rows])
    assert not original["morning"].equals(changed["morning"])


def test_guard_and_monthly_training_cutoff():
    x, base = archive()
    jan = x.local_day.dt.year == 2025
    x.loc[jan, "iso_day_max"] = 7999
    x.loc[x.local_day == "2025-01-05", "iso_day_max"] = 8000
    f = forecast(x, base, 2025)
    candidate = f["guarded weather"]
    peak = candidate.index[x.loc[candidate.index, "iso_day_max"] == 8000]
    pd.testing.assert_frame_equal(candidate.loc[peak], base.loc[peak])
    assert not candidate.equals(f["frozen"])
    np.testing.assert_allclose(np.diff(candidate, axis=1), 50)
    x.loc[x.local_day >= "2024-12-30", "load"] = 1e6
    pd.testing.assert_frame_equal(candidate, forecast(x, base, 2025)["guarded weather"])
    x.loc[jan, "local_day"] += pd.Timedelta(days=151)
    pd.testing.assert_frame_equal(forecast(x, base, 2025)["guarded weather"], base[jan])


def test_one_feature_heating_variants_ignore_the_other_lag():
    x, base = archive()
    original = forecast(x, base, 2025)
    for lag, unchanged, affected in [(1, "trend", "change"), (2, "change", "trend")]:
        altered = x.copy()
        altered[f"blend_tmean_{lag}"] = x.blend_tmean
        changed = forecast(altered, base, 2025)
        name = f"heating {unchanged} only"
        pd.testing.assert_frame_equal(original[name], changed[name])
        pd.testing.assert_frame_equal(changed[f"heating {affected} only"], original["frozen"])
        assert not original[f"heating {affected} only"].equals(original["frozen"])


def test_heating_pair_uses_fixed_scales_and_same_monthly_cutoff():
    x, base = archive()
    # January's training history ends on December 29. Later labels are unavailable.
    past = x.local_day < "2024-12-30"
    x.loc[~past, "load"] = 1e6
    # Include partial heating, equal temperatures, warm days and missing forecasts.
    jan = x.local_day.dt.year == 2025
    for day, now, older in [(1, 15, 5), (2, 12, 14), (3, 10, 10), (4, 19, 15), (5, 9, np.nan)]:
        x.loc[jan & (x.local_day.dt.day == day), ["blend_tmean", "blend_tmean_2"]] = [now, older]
    forecasts = forecast(x, base, 2025)
    scale = (base.q95 - base.q05) / 4
    error = ((x.load - base.q50) / scale).clip(-3, 3)
    weight = ((18 - x.blend_tmean) / 6).clip(0, 1)
    change = x.blend_tmean - x.blend_tmean_2
    for name, raw in [("trend", change / 5), ("sign", np.sign(change))]:
        feature = (raw * weight).fillna(0).clip(-3, 3)
        a = feature[past]
        slope = a.dot(error[past]) / (a.dot(a) + 2400)
        shift = (slope * feature[jan]).clip(-1, 1) * scale[jan]
        expected = base[jan].add(shift, axis=0)
        pd.testing.assert_frame_equal(forecasts[f"heating {name} only"], expected)


def test_paired_trend_intervals_keep_hours_in_the_same_local_week_together():
    # The first two observations are Sunday night in New York and UTC Monday.
    index = pd.date_range("2025-01-06 03:00", periods=4, freq="h", tz="UTC")
    local = index.tz_convert("America/New_York").tz_localize(None)
    x = pd.DataFrame({"local_day": local.normalize(), "load": [0., 0., 0., np.nan]}, index=index)
    trend = pd.DataFrame(np.full((4, 7), 2.), index=index)
    sign = pd.DataFrame(np.repeat([[2.], [6.], [1.], [999.]], 7, axis=1), index=index)
    forecasts = {"heating trend only": trend, "heating sign only": sign}
    result = trend_vs_sign(x, forecasts)
    # Week savings average 2 and -1 MW, pooled savings average 1 MW.
    assert result["MAE"]["MW"] == pytest.approx([1, -1, 2])
    assert result["range loss"]["MW"] == pytest.approx([.5, -.5, 1])
    assert result["MAE"]["gain"] == pytest.approx([1/3, -1, .5])
    forecasts["heating sign only"] = sign.iloc[:-1]
    with pytest.raises(ValueError, match="identical hours"):
        trend_vs_sign(x, forecasts)


def test_sensitivity_ranks_weeks_by_total_savings_and_rescores_remaining_hours():
    # One hour per week. Removing the three largest savings leaves a losing
    # week and a winning week, even though the last week has the best percentage.
    index = pd.date_range("2026-01-12 12:00", periods=5, freq="7D", tz="UTC")
    x = pd.DataFrame({"local_day": index.tz_localize(None).normalize(), "load": 0.}, index=index)
    def quantiles(values):
        return pd.DataFrame(np.repeat(np.array(values)[:, None], 7, axis=1), index=index)

    f = {"frozen": quantiles([100, 100, 100, 2, 2])}
    for name in ["heating", "heating change only", "heating trend only"]:
        f[name] = quantiles([90, 80, 70, 4, 1])
    result = heating_sensitivity(x, f)["heating"]
    assert result["all"] == pytest.approx(59 / 304)
    assert result["month omitted"] == "2026-01"
    assert result["worst monthly omission"] == pytest.approx(-1 / 4)
    assert result["weeks omitted"] == ["2026-01-12", "2026-01-19", "2026-01-26"]
    assert result["without best three weeks"] == pytest.approx(-1 / 4)


@pytest.mark.parametrize("day", ["2025-03-09", "2025-03-10", "2025-11-02", "2025-11-03"])
def test_neighbor_deadline(day):
    # The archive records naive New York wall times even on clock-change days.
    local = pd.Timestamp(day) + pd.Timedelta(hours=22)
    deadline = pd.Timestamp(day) - pd.DateOffset(days=1) + pd.Timedelta(hours=10)
    files = pd.DataFrame({
        "valid_time": local.tz_localize("America/New_York").tz_convert("UTC"),
        "local_time": local, "zone": "Longil", "value": [100, 999],
        "file_date": [deadline.normalize() - pd.Timedelta(days=1), deadline.normalize()],
        "file_mtime": [deadline, deadline + pd.Timedelta(minutes=1)],
    })
    assert neighbors(files).iloc[0, 0] == 100
