import numpy as np
import pandas as pd
import pytest

from gridcast import dispatch, intraday, shortrange
from gridcast.battery import Battery, cash_flow, optimise
from gridcast.timeutil import EASTERN

DAYS = 12
DAY, HOUR = np.repeat(np.arange(DAYS), 24), np.tile(np.arange(24), DAYS)


def _prices(seed):
    rng = np.random.default_rng(seed)
    dam = 50 + 25 * np.sin((HOUR - 9) / 24 * 2 * np.pi) + rng.normal(0, 3, len(DAY))
    bins = dam[:, None] * rng.lognormal(-0.08, 0.4, (len(DAY), 1)) * rng.lognormal(-0.02, 0.2, (len(DAY), 12))
    return dam, bins


NODES, WEIGHT = dispatch.ratio_nodes(np.random.default_rng(5).lognormal(0, 0.4, 24 * 400), np.tile(np.arange(24), 400))


def test_replanning_on_day_ahead_prices_alone_reproduces_the_fixed_plan():
    dam, bins = _prices(0)
    b = Battery()
    want = np.bincount(DAY, cash_flow(*optimise(dam, DAY, b), bins.mean(1), b))
    for leads in (1, 5):
        assert np.allclose(dispatch.fixed_schedule(dispatch.day_ahead_view(dam, leads), dam, bins.mean(1), DAY, b), want, atol=0.1)


def test_knowing_every_hour_reaches_perfect_foresight():
    dam, bins = _prices(1)
    rt, b = bins.mean(1), Battery()
    view = np.array([[rt[i + k] if i + k < len(rt) else 0.0 for k in range(24)] for i in range(len(rt))])
    best = np.bincount(DAY, cash_flow(*optimise(rt, DAY, b), rt, b))
    assert np.allclose(dispatch.fixed_schedule(view, dam, rt, DAY, b), best, atol=0.1)


@pytest.mark.parametrize("mode", ["fixed", "bids"])
def test_a_forecast_row_only_affects_its_own_hour_and_later(mode):
    dam, bins = _prices(2)
    b, view = Battery(), dispatch.day_ahead_view(dam, 3)
    changed = view.copy()
    changed[5 * 24 :] *= 3  # everything from day 5 on
    run = (lambda v: dispatch.fixed_schedule(v, dam, bins.mean(1), DAY, b)) if mode == "fixed" else (
        lambda v: dispatch.price_bids(v, dam, bins, DAY, HOUR, NODES, WEIGHT, b))
    a, c = run(view), run(changed)
    assert np.array_equal(a[:5], c[:5]) and not np.allclose(a[5:], c[5:])


def _bids(dam, bins):
    """Selling and buying price of each hour, and the battery's level before each five-minute bin, in order of time."""
    trace = {}
    dispatch.price_bids(dispatch.day_ahead_view(dam, 3), dam, bins, DAY, HOUR, NODES, WEIGHT, Battery(), trace=trace)
    return trace["sell_at"].ravel(), trace["buy_at"].ravel(), trace["level"][:, :-1].ravel()


def test_price_bids_never_use_prices_that_come_after_the_bid():
    """Bids for an hour close 75 minutes before it, after nine of the twelve five-minute bins of the hour two before.

    By then the battery's level after the ninth bin is known, but only the first eight prices are published.
    """
    dam, bins = _prices(3)
    sell, buy, level = _bids(dam, bins)
    ninth_told_nothing = 0
    for hour in range(3 * 24, 4 * 24):
        close = (hour - 2) * 12 + 9
        for spoilt_from in (8, 9):
            late = bins.copy()
            late[hour - 2, spoilt_from:], late[hour - 1 :] = 1e4, 1e4
            late_sell, late_buy, late_level = _bids(dam, late)
            assert np.array_equal(level[:close], late_level[:close]) and not np.array_equal(level, late_level)
            assert np.array_equal(sell[:hour], late_sell[:hour]) and np.array_equal(buy[:hour], late_buy[:hour])
            same_level = level[close] == late_level[close]
            assert same_level or spoilt_from == 8  # the ninth price may show in the level, a later one may not
            if same_level:
                assert sell[hour] == late_sell[hour] and buy[hour] == late_buy[hour]
                ninth_told_nothing += spoilt_from == 8
    assert ninth_told_nothing >= 6  # enough hours in which the ninth price itself is put to the test


def test_price_bids_do_use_the_last_price_before_they_close():
    """The test above would also pass if the bids ignored prices altogether."""
    dam, bins = _prices(3)
    hour, sell, buy, _ = 3 * 24 + 9, *_bids(dam, bins)
    known = bins.copy()
    known[hour - 2, 7] *= 3
    new_sell, new_buy, _ = _bids(dam, known)
    assert np.array_equal(sell[:hour], new_sell[:hour]) and np.array_equal(buy[:hour], new_buy[:hour])
    assert sell[hour] != new_sell[hour] and buy[hour] != new_buy[hour]


@pytest.mark.parametrize("cost", [0.0, 5.0])
def test_price_bids_stay_below_five_minute_perfect_foresight(cost):
    dam, bins = _prices(4)
    b = Battery(throughput_cost=cost)
    got = dispatch.price_bids(dam[:, None], dam, bins, DAY, HOUR, NODES, WEIGHT, b)
    fine = Battery(power_mw=b.power_mw / 12, throughput_cost=cost)  # one bin moves a twelfth of an hour's energy
    flat, days = bins.ravel(), np.repeat(DAY, 12)
    best = np.bincount(days, cash_flow(*optimise(flat, days, fine), flat, fine))
    plan = np.bincount(DAY, cash_flow(*optimise(dam, DAY, b), bins.mean(1), b))
    assert (got <= best + 1e-6).all() and got.sum() > plan.sum()  # reacting to prices must beat a blind plan


def test_value_recursion_matches_brute_force():
    b = Battery(eta_charge=1.0, eta_discharge=1.0)  # whole-MWh moves, so a coarse grid is exact
    v, rng = dispatch._Value(b, step=1.0), np.random.default_rng(0)
    price, weight = rng.uniform(-20, 100, (4, 3)), np.array([0.2, 0.5, 0.3])
    value, slow = v.end[None], v.end.copy()
    for hour in range(4):
        value = v.back(value, price[[hour]], weight)
        slow = np.array([
            sum(w * max(slow[j] + p * (i - j) for j in range(21) if abs(i - j) <= 10) for p, w in zip(price[hour], weight))
            for i in range(21)
        ])
    assert np.allclose(value[0], slow)


def test_ratio_nodes_average_one_and_keep_the_tail():
    assert np.allclose(NODES @ WEIGHT, 1) and WEIGHT.sum() == pytest.approx(1)
    assert (np.diff(NODES, axis=1) > 0).all() and NODES[:, -1].mean() > 2.2


# ---- what is known at bid close ----

HOURS = pd.date_range("2025-07-01 12:00", periods=6, freq="h", tz="UTC")


def test_five_minute_prices_stop_eighty_minutes_before_the_hour():
    stamps = pd.date_range("2025-07-01 00:00", "2025-07-02", freq="5min", tz="UTC")
    minutes = pd.Series((stamps - stamps[0]).total_seconds() / 60, index=stamps)
    known = intraday.known_at_bid_close(minutes, HOURS)
    start = (HOURS - stamps[0]).total_seconds() / 60
    assert (start - known.to_numpy() == 80).all()


def test_stale_five_minute_value_is_not_used():
    s = pd.Series([1.0], index=[HOURS[0] - pd.Timedelta(minutes=150)])
    assert intraday.known_at_bid_close(s, HOURS[:1]).isna().all()


def test_lookahead_uses_the_run_published_before_bids_close():
    runs = pd.date_range("2025-07-01 08:00", "2025-07-01 18:00", freq="15min", tz="UTC")
    rows = [(r, r + pd.Timedelta(minutes=15 * (s + 1)), float((r - runs[0]).total_seconds() / 60)) for r in runs for s in range(1, 11)]
    ahead = pd.DataFrame(rows, columns=["run", "end", "htp"])
    got = intraday.lookahead_for_hour(ahead, HOURS)
    run = runs[0] + pd.to_timedelta(got.to_numpy(), unit="min")
    assert (HOURS - run == pd.Timedelta(minutes=105)).all()
    assert intraday.lookahead_for_hour(ahead[ahead["run"] != run[0]], HOURS).isna().tolist() == [True] + [False] * 5


def test_five_minute_grid_conserves_the_hourly_price():
    stamps = [pd.Timestamp("2025-07-01 11:55", tz="UTC") + pd.Timedelta(minutes=m) for m in (0, 5, 12, 15, 20, 40, 65)]
    price = pd.Series([1.0, 10, 20, 30, 40, 50, 60], index=stamps)
    hourly = pd.Series([(5 * 20 + 2 * 20 + 3 * 30 + 5 * 40 + 20 * 50 + 25 * 60) / 60], index=HOURS[:1])
    exact = (7 * 20 + 3 * 30 + 5 * 40 + 20 * 50 + 25 * 60) / 60
    grid = intraday.five_minute_grid(price, hourly * 0 + exact)
    assert grid.mean(axis=1).iloc[0] == pytest.approx(exact)
    assert grid.iloc[0, 0] == pytest.approx(20) and grid.iloc[0, 1] == pytest.approx((2 * 20 + 3 * 30) / 5)


def test_storm_alerts_survive_commas_and_empty_files():
    text = "Timestamp,Message\n07/01/2025 14:05:00,**System now operating in thunderstorm alert.**, zone J\n\n07/01/2025 17:00:00,**System no longer operating in thunderstorm alert.**\n"
    a = intraday.storm_alerts(text)
    assert a["on"].tolist() == [True, False]
    assert a["time"].iloc[0] == pd.Timestamp("2025-07-01 14:05", tz=EASTERN)
    assert len(intraday.storm_alerts("")) == 0


def test_no_feature_changes_when_everything_after_bid_close_is_corrupted():
    hours = pd.date_range("2025-03-05 05:00", periods=24 * 9, freq="h", tz="UTC")  # includes the spring clock change
    rng, local = np.random.default_rng(0), hours.tz_convert(EASTERN)
    p = pd.DataFrame({c: rng.uniform(20, 90, len(hours)) for c in ("dam_lbmp", "rt_lbmp", "load", "iso_load_forecast")}, index=hours)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    five = pd.date_range(hours[0], hours[-1] + pd.Timedelta(hours=1), freq="5min")
    series = lambda *names: pd.DataFrame({n: rng.uniform(20, 90, len(five)) for n in names}, index=five)  # noqa: E731
    tables = {
        "rt5": series("nyc", "longil", "hudvl", "capitl", "west"),
        "load5": series("load"),
        "reserve5": series("reserve30"),
        "alerts": pd.DataFrame({"time": five[::97], "on": [i % 2 == 0 for i in range(len(five[::97]))]}),
    }
    clean = intraday.features(p, tables)
    for i in (60, 101, 150):
        moment = hours[i] + pd.Timedelta(minutes=45)  # bids for the hour starting two hours after hours[i] close now
        dirty = intraday.features(*intraday.cut_after(p, tables, moment))
        known = hours - intraday.BID_CLOSE <= moment
        assert hours[known][-1] == hours[i + 2]
        pd.testing.assert_frame_equal(clean[known], dirty[known])
        assert not clean[~known].equals(dirty[~known])


def test_an_offer_is_always_in_when_the_battery_holds_energy(monkeypatch):
    dam, bins = _prices(6)
    b, seen = Battery(), {}
    run = lambda t: dispatch.price_bids(dam[:, None], dam, bins, DAY, HOUR, NODES, WEIGHT, b, trace=t)  # noqa: E731
    run(seen)
    start = seen["level"][:, :-1:12][:, :22]  # the closing hours are run to a level, not to a price
    assert np.isfinite(seen["sell_at"][:, :22]).all() and np.isfinite(seen["buy_at"][:, :22]).all()
    assert (seen["sell_at"][:, :22] >= seen["buy_at"][:, :22]).all()
    monkeypatch.setattr(dispatch, "MIN_OFFER", 0.0)
    run(seen)
    assert (np.isinf(seen["sell_at"][:, :22]) & (start > 1)).any()  # what the rule prevents


def test_equal_plans_do_not_depend_on_the_solver():
    dam = np.tile(np.r_[np.full(12, 20.0), np.full(12, 60.0)], 5)  # many equally good plans
    rt = np.random.default_rng(0).uniform(10, 100, 120)
    day = np.repeat(np.arange(5), 24)
    a = dispatch.fixed_schedule(dam[:, None], dam, rt, day, Battery())
    assert np.array_equal(a, dispatch.fixed_schedule(dam[:, None], dam, rt, day, Battery()))


def test_history_must_end_before_the_scored_period():
    p = pd.DataFrame({"local_day": pd.to_datetime(["2024-01-01"]), "rt_lbmp": 1.0, "dam_lbmp": 1.0, "local_hour": 0})
    with pytest.raises(ValueError, match="overlaps"):
        shortrange.battery_value({}, p, p)


def test_raised_bids_and_delay_do_what_they_say():
    dam, bins = _prices(7)
    b, plain, raised = Battery(), {}, {}
    args = (dam[:, None], dam, bins, DAY, HOUR, NODES, WEIGHT, b)
    base = dispatch.price_bids(*args, trace=plain)
    dispatch.price_bids(*args, raise_by=0.1, trace=raised)
    assert np.allclose(raised["sell_at"][:, 0], 1.1 * plain["sell_at"][:, 0])
    flat = np.repeat(bins.mean(1)[:, None], 12, axis=1) * 0 + 50.0
    still = (dam[:, None], dam, flat, DAY, HOUR, NODES, WEIGHT, b)
    assert np.array_equal(dispatch.price_bids(*still), dispatch.price_bids(*still, delay=1))  # nothing to be late for
    assert dispatch.price_bids(*args, delay=1).sum() < base.sum()


def test_price_bids_ignore_the_forecast_for_the_hour_itself():
    dam, bins = _prices(8)
    view = dispatch.day_ahead_view(dam, 3)
    other = view.copy()
    other[:, 0] = np.random.default_rng(0).uniform(-500, 5000, len(dam))
    run = lambda v: dispatch.price_bids(v, dam, bins, DAY, HOUR, NODES, WEIGHT, Battery())  # noqa: E731
    assert np.array_equal(run(view), run(other))


@pytest.mark.parametrize("wear", [0.0, 5.0])
def test_value_step_takes_the_best_move_at_any_price(wear):
    """Below zero, selling and buying can both look attractive. Compare with trying every reachable level."""
    b = Battery(throughput_cost=wear)
    v, rng = dispatch._Value(b), np.random.default_rng(0)
    for _ in range(40):
        later = np.r_[0, np.cumsum(rng.uniform(-150, 300, len(v.grid) - 1) * v.step)]  # any shape, not only concave
        price = rng.uniform(-150, 300)
        want = []
        for g in v.grid:
            to = np.r_[g, max(g - v.down, 0), min(g + v.up, b.energy_mwh), v.grid[(v.grid > g - v.down) & (v.grid < g + v.up)]]
            sold, bought = np.maximum(g - to, 0) * b.eta_discharge, np.maximum(to - g, 0) / b.eta_charge
            want.append(np.max(np.interp(to, v.grid, later) + price * (sold - bought) - wear * (sold + bought)))
        assert np.allclose(v.back(later[None], np.array([[price]]), np.ones(1))[0], want)
