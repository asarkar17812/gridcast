"""The hourly gains may use only what is known when a forecast is made, contain the present method, and find a miss that lasts."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import structure as s  # noqa: E402
from gridcast.load_models import weather as weather_part  # noqa: E402
from test_four_ideas import world  # noqa: E402, F401

DAY = pd.Timestamp("2025-01-15")
MADE = {10: "2025-01-14 10:00", 21: "2025-01-14 21:00", 6: "2025-01-15 06:00"}


@pytest.mark.parametrize("made_at", MADE)
def test_nothing_later_than_its_hour_changes_a_forecast(world, made_at):  # noqa: F811
    x, base, _, _ = world
    made, rows = pd.Timestamp(MADE[made_at], tz="America/New_York"), x.index[x["local_day"] == DAY]
    before = s.hourly_gain(x, base, made_at, "2025-01")
    dirty = x.copy()
    dirty.loc[x.index + pd.Timedelta(hours=2) > made, "load"] = 1e5  # load not yet known when the forecast is made
    pd.testing.assert_frame_equal(before.loc[rows], s.hourly_gain(dirty, base, made_at, "2025-01").loc[rows])
    last = x.copy()
    last.loc[made.tz_convert("UTC") - pd.Timedelta(hours=2), "load"] += 200  # the last hour that is known does count
    assert not before.loc[rows].equals(s.hourly_gain(last, base, made_at, "2025-01").loc[rows])
    early = rows[x.loc[rows, "local_hour"] < (made_at if made_at == 6 else 0)]
    pd.testing.assert_frame_equal(before.loc[early], base.loc[early])  # the hours that are over stay as they were
    assert before.loc[x["local_day"] < "2025-01-01"].equals(base.loc[x["local_day"] < "2025-01-01"])  # nothing to learn from yet


def test_one_equal_gain_on_the_hours_of_today_is_the_present_evening_term(world, monkeypatch):  # noqa: F811
    x, base, _, _ = world
    weight = s.evening.WEIGHTS["today"]
    names = s.known(s.by_day(x, s.same_day.misses(x, base)), 21).columns
    equal = np.r_[0.0, [weight / 11 if n in {f"D-1, hour {h}" for h in range(9, 20)} else 0.0 for n in names]]
    monkeypatch.setattr(s, "gains", lambda *_: equal)
    mine = s.hourly_gain(x, base, 21, "2025-01")
    theirs = s.published(x, base, s.all_cases.load_terms(x, base, 21)[["today"]], {"today": weight}, 1.0)
    january = x["local_day"] >= "2025-01-01"
    np.testing.assert_allclose(mine[january], theirs[january], atol=1e-8)
    assert np.abs((mine - base)[january].to_numpy()).max() > 1


def test_a_miss_that_lasts_is_carried_on_and_noise_gains_nothing(world):  # noqa: F811
    x, base, _, _ = world
    rng, january = np.random.default_rng(1), x["local_day"] >= "2025-01-01"
    lasting = np.zeros(len(x))
    for i, e in enumerate(rng.normal(size=len(x))):
        lasting[i] = 0.97 * lasting[i - 1] + 18 * e if i else e  # about 75 MW wide, with a memory of a day and a half
    cut = {}
    for name, miss in (("lasting", lasting), ("noise", 75 * rng.normal(size=len(x)))):
        y = x.assign(load=base[0.5] + miss)
        rows = january & (y["local_hour"] >= 6)
        error = lambda q: (q.loc[rows, 0.5] - y.loc[rows, "load"]).abs().mean()  # noqa: E731, B023
        cut[name] = 1 - error(s.hourly_gain(y, base, 6, "2025-01")) / error(base)
    assert cut["lasting"] > 0.15 and cut["noise"] <= 0


def test_other_years_are_learnt_from(world):  # noqa: F811
    x, base, _, _ = world
    miss, size = s.by_day(x, s.same_day.misses(x, base)), s.by_day(x, (base.iloc[:, -1] - base.iloc[:, 0]) / 4)
    none = tuple(v.iloc[:0] for v in (s.known(miss, 21), miss, size))
    alone, more = (s.hourly_gain(x, base, 21, "2025-01", (b[0].to_numpy(), b[1], b[2])) for b in (none, (s.known(miss, 21), -miss, size)))
    pd.testing.assert_frame_equal(alone, s.hourly_gain(x, base, 21, "2025-01"))
    assert (more - base).abs().to_numpy().sum() < (alone - base).abs().to_numpy().sum()  # years that say the opposite hold it back


def test_the_fast_scale_is_the_frozen_one():
    rng = np.random.default_rng(2)
    a = np.column_stack([np.ones(3000), rng.random((3000, 5)), rng.random((3000, 4)) < 0.3]).astype(float)
    true = np.array([40, 30, 0, 10, 0, 5, 20, 0, 0, 15.0])
    r = rng.normal(size=3000) * (a @ true)
    np.testing.assert_allclose(s.quick_scale(a, r), weather_part.fit_scale(a, r), atol=1e-6)


def test_equal_weights_are_the_average_and_the_rule_needs_all_three():
    x = pd.DataFrame(np.arange(6.0).reshape(3, 2))
    parts = {"linear": x, "boosted trees": 2 * x, "weather-driven": 6 * x}
    np.testing.assert_allclose(s.mix(parts, s.PLAIN), 3 * x)
    np.testing.assert_allclose(s.mix(parts, s.WEIGHTS), 4.75 * x)
    assert sum(s.WEIGHTS.values()) == 1
    good = {"statistic": 2.6, "cases": {"all hours": {"cut": (0.02, 0, 0)}, "June to August": {"cut": (0.0, 0, 0)}}}
    assert s.passed(good, 0.02) and not s.passed(good, 0.021) and not s.passed(good | {"statistic": 2.4}, 0.02)
    assert not s.passed(good | {"cases": good["cases"] | {"June to August": {"cut": (-0.001, 0, 0)}}}, 0.02)
