"""The mild-day correction: what it may change, and that it is the one tried on 2025 and 2026."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import mild_day

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import load_experiments  # noqa: E402
from test_load_experiments import archive  # noqa: E402


def day(**changes):
    """One mild winter day on which nothing changes, except what is named."""
    hours = pd.date_range("2027-01-12", periods=24, freq="h")
    plain = dict(local_day=pd.Timestamp("2027-01-12"), iso_day_max=6500.0, blend_tmean=5.0, blend_tmean_1=5.0, blend_tmean_2=5.0, wind=4.0, cloud=50.0, site_spread=1.0)
    return pd.DataFrame(plain | changes, index=hours)


Q = np.tile(5000.0 + 50 * np.arange(-3, 4), (24, 1))  # a quarter of the range is 75 MW


def test_it_moves_all_levels_alike_and_by_the_published_amount():
    # five degrees warmer than two days before, on a heating day: load is taken 0.244 quarters lower
    np.testing.assert_allclose(mild_day.forecast(day(blend_tmean_2=0.0), Q) - Q, -0.244 * 75)
    # the same rise on a cooling day outside summer, at 24 degrees or more: higher by as much
    warm = day(local_day=pd.Timestamp("2027-05-12"), blend_tmean=25.0, blend_tmean_1=25.0, blend_tmean_2=20.0)
    np.testing.assert_allclose(mild_day.forecast(warm, Q) - Q, 0.244 * 75)
    np.testing.assert_allclose(mild_day.forecast(day(blend_tmean=18.0, wind=20.0), Q), Q)  # the sign turns here


def test_it_never_moves_by_more_than_a_quarter_of_the_range():
    wild = day(blend_tmean_1=40.0, blend_tmean_2=40.0, wind=60.0, cloud=100.0, site_spread=-20.0)
    np.testing.assert_allclose(mild_day.forecast(wild, Q) - Q, 75)


@pytest.mark.parametrize("changes", [
    {"local_day": pd.Timestamp("2027-06-01")}, {"local_day": pd.Timestamp("2027-08-31")}, {"iso_day_max": 8000.0}, {"iso_day_max": np.nan},
    {"blend_tmean": np.nan},
])
def test_it_stays_out_of_summer_high_load_and_missing_forecasts(changes):
    np.testing.assert_array_equal(mild_day.forecast(day(**({"blend_tmean_2": -5.0, "wind": 9.0} | changes)), Q), Q)


def test_one_missing_input_only_removes_its_own_term():
    np.testing.assert_allclose(mild_day.forecast(day(blend_tmean_2=0.0, wind=np.nan, cloud=np.nan), Q) - Q, -0.244 * 75)


def test_it_is_the_guarded_weather_correction_of_the_experiments(monkeypatch):
    """Same terms, same fit, same guard. Only the weights are fitted once instead of every month."""
    x, base = archive()
    rng = np.random.default_rng(0)
    for name, low, high in (("blend_tmean", 0, 30), ("blend_tmean_1", 0, 30), ("blend_tmean_2", 0, 30), ("wind", 0, 12), ("cloud", 0, 100), ("site_spread", 0, 5)):
        x[name] = rng.uniform(low, high, len(x))
    x["load"] = x["iso"] + 20 * (x["wind"] - 6) + rng.normal(0, 60, len(x))
    x.loc[x["local_day"].between("2025-01-10", "2025-01-12"), "iso_day_max"] = 8000.0
    old = load_experiments.forecast(x, base, 2025)["guarded weather"]
    past = load_experiments.ls.usable(x) & (x["local_day"] < "2024-12-30")
    monkeypatch.setattr(mild_day, "WEIGHTS", mild_day.fit(x[past], base[past].to_numpy(), x.loc[past, "load"]))
    january = old.index[x.loc[old.index, "local_day"] < "2025-02-01"]
    new = mild_day.forecast(x.loc[january], base.loc[january].to_numpy())
    np.testing.assert_allclose(new, old.loc[january].to_numpy(), atol=1e-6)
    assert np.abs(new - base.loc[january].to_numpy()).max() > 5
