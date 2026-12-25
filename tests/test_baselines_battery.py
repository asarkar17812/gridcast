import numpy as np
import pandas as pd
import pytest

from gridcast import baselines, panel
from gridcast.battery import Battery, cash_flow, fixed_clock, optimise, state_of_charge
from gridcast.ingestion import bronze
from gridcast.panel import MEASUREMENT_DELAY, decision_time
from gridcast.timeutil import EASTERN


def _hours(start, days):
    i = pd.date_range(pd.Timestamp(start, tz=EASTERN), pd.Timestamp(start, tz=EASTERN) + pd.DateOffset(days=days), freq="h", inclusive="left")
    day = pd.Series(pd.to_datetime(i.strftime("%Y-%m-%d")))
    u = i.tz_convert("UTC")
    return u, day, pd.DatetimeIndex(decision_time(day)).tz_localize("UTC")


# ---- information available at the decision time ----

@pytest.mark.parametrize("start", ["2024-01-10", "2024-03-05", "2024-10-30"])  # plain, spring, autumn
def test_day_ahead_forecasts_never_read_unpublished_hours(start):
    u, _, decision = _hours(start, 40)
    base = pd.Series(np.random.default_rng(0).normal(size=len(u)), index=u)
    methods = {
        "latest": lambda s: baselines.latest_same_hour(s, decision),
        "week": lambda s: baselines.days_ago(s, 7),
        "profile": baselines.recent_profile,
    }
    clean = {k: m(base) for k, m in methods.items()}
    for cut in decision.unique():
        tampered = base.where(base.index + MEASUREMENT_DELAY <= cut, 1e9)
        rows = decision == cut
        for k, m in methods.items():
            pd.testing.assert_series_equal(clean[k][rows], m(tampered)[rows])


def test_plain_previous_day_would_leak_for_the_day_ahead_block():
    u, _, decision = _hours("2024-01-10", 3)
    leaks = (u - pd.Timedelta(days=1) + MEASUREMENT_DELAY) > decision
    assert leaks.sum() == 3 * 15  # local hours 9 to 23


@pytest.mark.parametrize("start", ["2023-03-08", "2023-11-01"])
@pytest.mark.parametrize("days", [1, 7])
def test_lags_keep_the_clock_hour_across_dst(start, days):
    u, _, _ = _hours(start, 16)
    hour = pd.Series(u.tz_convert(EASTERN).hour.astype(float), index=u)
    lagged = baselines.days_ago(hour, days)
    ok = lagged.isna() | (lagged == hour)
    # only an hour the earlier day skipped (02:00 in spring) may move, and only to 03:00
    assert ((hour[~ok] == 2) & (lagged[~ok] == 3)).all()
    assert lagged.notna().sum() > 24 * 8


def test_lag_length_and_profile_window():
    u, _, _ = _hours("2024-01-01", 40)  # no clock change
    n = pd.Series(np.arange(len(u), dtype=float), index=u)
    assert (n - baselines.days_ago(n, 7)).dropna().unique().tolist() == [168]
    assert (n - baselines.recent_profile(n)).dropna().unique().tolist() == [pytest.approx(24 * 15.5)]


def test_score_is_absolute_and_weighted():
    s = baselines.score(pd.Series([10.0, 30.0]), pd.Series([12.0, 28.0]))
    assert (s["mae"], s["bias"], s["rmse"]) == (2, 0, 2) and s["wape"] == pytest.approx(0.1)


# ---- panel ----

def _write_silver(path, start, days, forecast_files, dam_written="09:32"):
    u, day, _ = _hours(start, days)
    local = pd.Series(u.tz_convert(EASTERN).tz_localize(None))
    eve = day - pd.Timedelta(days=1)
    base = pd.DataFrame({"zone": "N.Y.C.", "valid_time": u, "local_time": local, "value": 1.0, "file_date": day})
    for name in ["load", "rt_lbmp"]:
        base.assign(file_mtime=day + pd.Timedelta(days=1)).to_parquet(path / f"nyiso_{name}.parquet")
    base.assign(file_mtime=eve + pd.Timedelta(dam_written + ":00")).to_parquet(path / "nyiso_dam_lbmp.parquet")
    # value = age of the file in days; written = when, relative to midnight of the eve of the target day
    pd.concat(
        base.assign(file_date=day - pd.Timedelta(days=age), value=float(age), file_mtime=eve + pd.Timedelta(written))
        for age, written in forecast_files
    ).to_parquet(path / "nyiso_load_forecast.parquet")


@pytest.mark.parametrize(
    "current_written, expected_age",
    [("07:30:00", 0), ("10:00:00", 0), ("13:46:00", 1), ("1 days 05:00:00", 1)],
)
def test_panel_uses_the_newest_iso_forecast_already_posted(tmp_path, monkeypatch, current_written, expected_age):
    monkeypatch.setattr(bronze, "SILVER", tmp_path)
    tomorrow = (-1, "1 days 07:30:00")  # dated after the target day: must never be used
    _write_silver(tmp_path, "2024-01-10", 2, [tomorrow, (0, current_written), (1, "-1 days +07:30:00"), (2, "-2 days +07:30:00")])
    p = panel.build("N.Y.C.", "2024-01-10", "2024-01-11")
    assert len(p) == 48
    assert (p["iso_load_forecast"] == expected_age).all() and (p["iso_file_age_days"] == expected_age).all()


@pytest.mark.parametrize("written, posted", [("09:32", True), ("12:39", False)])
def test_panel_flags_day_ahead_prices_posted_after_the_decision(tmp_path, monkeypatch, written, posted):
    monkeypatch.setattr(bronze, "SILVER", tmp_path)
    _write_silver(tmp_path, "2024-01-10", 1, [(0, "07:30:00")], dam_written=written)
    assert (panel.build("N.Y.C.", "2024-01-10", "2024-01-10")["dam_posted"] == posted).all()


# ---- battery ----

def _random_case(seed, days=20, low=-60):
    rng = np.random.default_rng(seed)
    return rng.uniform(low, 300, 24 * days), np.repeat(np.arange(days), 24)


@pytest.mark.parametrize("seed", range(5))
def test_schedule_respects_physics(seed):
    b = Battery()
    price, day = _random_case(seed)
    c, d = optimise(price, day, b)
    s = state_of_charge(c, d, day, b)
    assert s.min() >= -1e-6 and s.max() <= b.energy_mwh + 1e-6
    assert c.min() >= -1e-9 and d.min() >= -1e-9 and max(c.max(), d.max()) <= b.power_mw + 1e-6
    assert np.allclose(s[23::24], b.start_mwh, atol=1e-6)
    assert not ((c > 1e-6) & (d > 1e-6)).any()


def test_closed_day_example_matches_hand_calculation():
    # Lossless, half full at both ends: buy 10 MWh at $10, sell 10 MWh at $50.
    b = Battery(eta_charge=1, eta_discharge=1)
    price = np.array([10.0, 10, 50, 50])
    c, d = optimise(price, np.zeros(4, int), b)
    assert cash_flow(c, d, price, b).sum() == pytest.approx(10 * (50 - 10))


def test_throughput_cost_is_charged_both_ways_and_changes_the_plan():
    price = np.array([10.0, 10, 50, 50])
    cheap = Battery(eta_charge=1, eta_discharge=1, throughput_cost=5)
    c, d = optimise(price, np.zeros(4, int), cheap)
    assert cash_flow(c, d, price, cheap).sum() == pytest.approx(10 * (50 - 10) - 5 * 20)
    dear = Battery(eta_charge=1, eta_discharge=1, throughput_cost=25)  # 2 x 25 exceeds the $40 spread
    c, d = optimise(price, np.zeros(4, int), dear)
    assert np.allclose(c, 0) and np.allclose(d, 0)


def test_no_trade_when_spread_does_not_cover_losses():
    b = Battery()
    price = np.where(np.arange(24) < 12, 95.0, 100.0)  # 5% spread < 9.75% round-trip loss
    c, d = optimise(price, np.zeros(24, int), b)
    assert np.allclose(c, 0) and np.allclose(d, 0)


@pytest.mark.parametrize("seed", range(3))
def test_oracle_is_an_upper_bound_every_day(seed):
    b = Battery()
    price, day = _random_case(seed)
    noisy = price + np.random.default_rng(99).normal(0, 80, len(price))
    oracle = np.bincount(day, cash_flow(*optimise(price, day, b), price, b))
    for c, d in [optimise(noisy, day, b), fixed_clock(np.tile(np.arange(24), 20), b)]:
        assert (np.bincount(day, cash_flow(c, d, price, b)) <= oracle + 1e-6).all()


def test_fixed_clock_refuses_a_battery_that_needs_longer():
    with pytest.raises(ValueError, match="needs 47.5 MW"):
        fixed_clock(np.arange(24), Battery(energy_mwh=100.0))


def test_fixed_clock_is_feasible():
    b = Battery()
    c, d = fixed_clock(np.arange(24), b)
    s = state_of_charge(c, d, np.zeros(24, int), b)
    assert s.min() >= -1e-9 and s.max() <= b.energy_mwh + 1e-9 and s[-1] == pytest.approx(b.start_mwh)
    assert max(c.max(), d.max()) <= b.power_mw


def test_replanning_with_unchanged_prices_reproduces_the_original_plan_value():
    b = Battery()
    price, day = _random_case(7)
    c, d = optimise(price, day, b)
    level = state_of_charge(c, d, day, b)
    hour = np.tile(np.arange(24), 20)
    late = hour >= 10
    c2, d2 = optimise(price[late], day[late], b, start=np.repeat(level[hour == 9], 14))
    assert cash_flow(c2, d2, price[late], b).sum() == pytest.approx(cash_flow(c, d, price, b)[late].sum())
