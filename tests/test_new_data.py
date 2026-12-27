"""Orders, other zones and riders may use only what was known at 10:00 the day before, and an effect that is there must be found."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import new_data as n  # noqa: E402
from test_load_experiments import archive  # noqa: E402

DAY = pd.Timestamp("2025-01-15")
NOW = pd.Timestamp("2025-01-14 10:00", tz="America/New_York")
ZONES = [n.CITY, *(z for g in n.GROUPS.values() for z in g)]


@pytest.fixture(scope="module")
def world():
    x, base = archive()
    base, rng = base.set_axis(n.ls.LEVELS, axis=1), np.random.default_rng(0)
    day = x.groupby("local_day").ngroup().to_numpy()
    news = rng.normal(0, 0.03, day.max() + 1)[day]  # what buyers know and NYISO does not
    x["load"] = x["iso"] * (1 + news) + rng.normal(0, 20, len(x))
    known = pd.DataFrame({z: x["iso"] for z in ZONES})
    load = known.mul(1 + rng.normal(0, 0.01, (len(x), len(ZONES)))).assign(**{n.CITY: x["load"]})
    orders = pd.concat([pd.DataFrame({"local_day": x["local_day"].to_numpy(), "posted": (x["local_day"] - pd.Timedelta(hours=14, minutes=20)).to_numpy(), "valid_time": x.index, "zone": z,
                                      "orders": (0.97 * x["iso"] * np.exp(news)).to_numpy(), "net": 50.0}) for z in ZONES], ignore_index=True)
    return x, base, load, known, orders


def terms(x, base, load, known, orders):
    quarter = n.four_ideas.shares(base, x)[0]
    return n.order_shares(x, orders, known).join(n.zone_misses(x, load, known)).apply(lambda c: n.in_quarters(c, x, quarter))


def test_nothing_later_than_the_decision_changes_a_term(world):
    x, base, load, known, orders = world
    before = terms(*world)
    late_load = load.index + 2 * pd.Timedelta(hours=1) > NOW
    after_day = x["local_day"] > DAY
    dirty = orders.assign(orders=orders["orders"].mask(orders["local_day"] > DAY, 9e5), net=orders["net"].mask(orders["local_day"] > DAY, 9e5))
    after = terms(x.assign(load=x["load"].mask(late_load, 9e5), iso=x["iso"].mask(after_day, 9e5)), base, load.where(~pd.Series(late_load, index=x.index), 9e5), known.where(~after_day, 9e5), dirty)
    rows = x.index[x["local_day"] == DAY]
    assert before.loc[rows].notna().all().all() and (before.loc[rows].abs().max() > 0).all()
    pd.testing.assert_frame_equal(before.loc[rows], after.loc[rows])
    assert not before.loc[x.index[after_day]].equals(after.loc[x.index[after_day]])


def test_a_file_that_came_after_ten_counts_as_missing(world):
    x, base, load, known, orders = world
    late = orders.assign(posted=orders["posted"].mask(orders["local_day"] == DAY, NOW.tz_localize(None) + pd.Timedelta(minutes=1)))
    rows = x.index[x["local_day"] == DAY]
    assert terms(x, base, load, known, late).loc[rows, n.ORDERS].isna().all().all()


def test_orders_that_know_more_are_found_and_the_week_before_is_not(world, monkeypatch):
    monkeypatch.setattr(n, "PENALTY", 1.0)  # two months of data do not outweigh the real one
    x, base, *_ = world
    t = terms(*world)[n.ORDERS]
    january = x.index[x["local_day"].dt.year == 2025]
    error = lambda q: (q.loc[january, 0.5] - x.loc[january, "load"]).abs().mean()  # noqa: E731
    assert error(n.moved(base, x, t, "2025-01")) < 0.8 * error(base)
    assert error(n.moved(base, x, t.groupby(x["local_hour"]).shift(7), "2025-01")) > 0.95 * error(base)


def test_the_correction_is_the_one_used_before(world):
    x, base, *_ = world
    t = terms(*world)[n.ORDERS]
    pd.testing.assert_frame_equal(n.moved(base, x, t, "2025-01"), n.four_ideas.moved(base, x, t))


def test_usual_is_the_median_of_earlier_days_of_the_same_kind():
    days = pd.date_range("2025-03-03", periods=35)  # a Monday, and no holiday until the end
    v = pd.DataFrame({"a": np.arange(35.0)}, index=days)
    out = n.less_usual(v)["a"]
    monday, saturday = days[28], days[33]
    before = [k for k in range(28) if days[k].dayofweek < 5]
    assert out[monday] == 28 - np.median(before)
    assert out[saturday] == 33 - np.median([k for k in range(5, 33) if days[k].dayofweek >= 5])
    assert np.isnan(out[days[3]])


def test_riders_leave_marked_days_out_and_wait_four_days():
    days = pd.date_range("2024-10-01", "2024-12-20")
    count = pd.Series(4e6, index=days)
    count["2024-11-28"], count["2024-12-05"] = 1e6, 2e6  # Thanksgiving, and a day of its own
    change = n.rider_change(count)
    assert change["2024-11-28"] == 0 and change["2024-12-05"] == pytest.approx(np.log(0.5))
    known = n.known_riders(change)
    assert known["2024-12-08"] == 0 and known["2024-12-09"] == pytest.approx(np.log(0.5) / 7)


def test_blocks_hold_whole_weeks_and_the_cut_is_the_share_saved():
    day = pd.Series(pd.date_range("2018-01-01", periods=364))
    old = np.ones(364)
    share, low, high = n.cut(0.9 * old, old, day, 4, 0.05)
    assert share == pytest.approx(0.1) and low == pytest.approx(0.1) and high == pytest.approx(0.1)


def test_united_nations_weeks_begin_on_a_monday_in_september():
    weeks = pd.DatetimeIndex(n.UN_WEEKS)
    assert (weeks.dayofweek == 0).all() and (weeks.month == 9).all() and list(weeks.year) == list(range(2005, 2020))


def test_no_value_of_nyiso_can_reach_the_tracked_file():
    assert "data/audit/new_data.json" in (n.bronze.ROOT / ".gitignore").read_text(encoding="utf-8")
    assert n.HOME.relative_to(n.bronze.ROOT).as_posix() == "data/research"
