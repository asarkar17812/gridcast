import numpy as np
import pandas as pd
import pytest

from gridcast import forecasters, intraday
from gridcast.timeutil import EASTERN


@pytest.fixture(scope="module")
def data():
    hours = pd.date_range("2024-01-01 05:00", periods=24 * 130, freq="h", tz="UTC")
    rng, local = np.random.default_rng(0), hours.tz_convert(EASTERN)
    dam = 40 + 15 * np.sin(local.hour / 24 * 2 * np.pi) + rng.normal(0, 2, len(hours))
    ratio = np.exp(pd.Series(rng.normal(0, 0.25, len(hours))).ewm(span=4).mean().to_numpy() * 2) * np.where(rng.random(len(hours)) < 0.03, 4, 1)
    p = pd.DataFrame({"dam_lbmp": dam, "rt_lbmp": dam * ratio, "load": 5500.0, "iso_load_forecast": 5500 + 5 * dam}, index=hours)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    five = pd.date_range(hours[0] + pd.Timedelta(minutes=5), periods=len(hours) * 12, freq="5min")
    price = np.repeat(p["rt_lbmp"].to_numpy(), 12)
    zones = {z: price * rng.uniform(0.9, 1.1, len(five)) for z in ("nyc", "longil", "hudvl", "capitl", "west")}
    tables = {
        "rt5": pd.DataFrame(zones, index=five),
        "load5": pd.DataFrame({"load": 5600 + rng.normal(0, 50, len(five))}, index=five),
        "reserve5": pd.DataFrame({"reserve30": np.maximum(rng.normal(-5, 5, len(five)), 0)}, index=five),
        "alerts": pd.DataFrame({"time": five[::5000], "on": [i % 2 == 0 for i in range(len(five[::5000]))]}),
    }
    x = intraday.features(p, tables)
    y = pd.DataFrame({k: p["rt_lbmp"].shift(-k) for k in range(intraday.LEADS)})
    return x.iloc[:2800], y.iloc[:2800], x.iloc[2900:3000]


@pytest.mark.parametrize("name", forecasters.ALL)
def test_each_hour_is_forecast_on_its_own(data, name):
    """Rows after an hour must not influence it: the block passed in covers a whole month."""
    xt, yt, x = data
    whole = forecasters.ALL[name](xt, yt, x)
    part = forecasters.ALL[name](xt, yt, x.iloc[:7])
    assert whole.shape == (len(x), intraday.LEADS) and np.isfinite(whole).all()
    assert np.allclose(whole[:7], part, rtol=1e-9)


@pytest.mark.parametrize("name", ["boosted trees", "linear", "spike-aware"])
def test_forecasts_scale_with_prices(data, name):
    xt, yt, x = data
    money = [c for c in x if c.startswith(("dam_", "gap_", "price_", "nyc_over", "reserve_", "spread_")) and c != "dam_rank"]
    twice = lambda f: f.assign(**{c: 2 * f[c] for c in money})  # noqa: E731
    assert np.allclose(forecasters.ALL[name](twice(xt), 2 * yt, twice(x)), 2 * forecasters.ALL[name](xt, yt, x), rtol=1e-6)
