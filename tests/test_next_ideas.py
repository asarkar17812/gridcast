"""Four untried ideas: what each forecast may know at its hour, how the parts are put together, and what counts as a pass."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evening_hourly  # noqa: E402
import next_ideas as n  # noqa: E402

LAST = {10: ("2012-07-05", 8), 21: ("2012-07-05", 19), 6: ("2012-07-06", 4)}


def hours(first="2012-06-01", days=60, seed=0):
    index = pd.date_range(pd.Timestamp(first, tz="America/New_York"), periods=24 * days, freq="h").tz_convert("UTC")
    local, rng = index.tz_convert("America/New_York"), np.random.default_rng(seed)
    x = pd.DataFrame({"local_day": local.tz_localize(None).normalize(), "local_hour": local.hour, "load": 6000 + rng.normal(0, 200, len(index))}, index)
    x = x.assign(temp=20 + rng.normal(0, 5, len(x)), wet=15 + rng.normal(0, 5, len(x)), weekday=x["local_day"].dt.weekday, holiday=0.0, bridge=0.0)
    return x.assign(blend_tmean=20.0, blend_tmean_1=20.0, iso=6000.0)


@pytest.mark.parametrize("made_at", [10, 21, 6])
def test_load_is_known_two_hours_after_its_hour_begins(made_at):
    x = hours()
    row = x.iloc[n.last_known(x["local_day"].to_numpy(), x["local_hour"].to_numpy(), pd.Timestamp("2012-07-06"), made_at)]
    assert (str(row["local_day"].date()), row["local_hour"]) == LAST[made_at]


@pytest.mark.parametrize("setting", list(n.SETTINGS))
def test_a_pretrained_model_never_gets_later_load_or_weather(setting, monkeypatch):
    seen = []
    monkeypatch.setattr(n, "levels_of", lambda name, load, known, ahead: seen.append((load.copy(), known.copy())) or np.tile(np.arange(7.0), (ahead, 1)))
    x, day = hours(), pd.Timestamp("2012-07-06")
    q = n.series_days(x, [day], setting)
    made_at = n.SETTINGS[setting][3]
    known = (x["local_day"] < LAST[made_at][0]) | ((x["local_day"] == LAST[made_at][0]) & (x["local_hour"] <= LAST[made_at][1]))
    spoilt = x.assign(load=x["load"].where(known, 1e6), temp=x["temp"].where(x["local_day"] <= day, 99), wet=x["wet"].where(x["local_day"] <= day, 99))
    n.series_days(spoilt, [day], setting)
    for a, b in zip(*seen):
        assert np.array_equal(a, b, equal_nan=True)
    assert len(seen[0][0]) == known.sum() - 2 * setting.endswith(n.MISSING) and len(q) == (19 + 2 * setting.endswith(n.MISSING) if made_at == 6 else 24)


def test_missing_weather_is_filled_with_the_day_before_only_when_asked():
    x = hours()
    x.loc[x["local_day"].isin(pd.to_datetime(["2012-06-20", "2012-06-21"])), "temp"] = np.nan
    assert n.covariates(x, n.BASE)["temp"].isna().sum() == 48
    z = n.covariates(x, n.BASE, True)["temp"]
    assert np.allclose(z[x["local_day"] == "2012-06-21"], x.loc[x["local_day"] == "2012-06-19", "temp"])


def test_the_known_misses_at_21_are_those_of_the_live_evening_forecast():
    rng = np.random.default_rng(1)
    miss = pd.DataFrame(rng.normal(size=(30, 24)), pd.date_range("2012-01-01", periods=30))
    miss = miss.mask(rng.random(miss.shape) < 0.1)
    pd.testing.assert_frame_equal(n.known_misses(miss, 21), evening_hourly.known(miss, 21))
    morning = n.known_misses(miss, 6)
    assert [c for c in morning if c.startswith("D, ")] == [f"D, hour {h}" for h in range(5)]


@pytest.mark.parametrize("made_at", [21, 6])
def test_a_later_forecast_sees_no_load_after_its_hour(made_at, monkeypatch):
    monkeypatch.setitem(n.GAINS_FROM, "choose", "2011-03")
    monkeypatch.setitem(n.SPANS, "choose", ("2011-04-01", "2011-05-30"))
    x = hours("2011-01-01", 150)
    f = pd.DataFrame(6000 + 100 * np.linspace(-1, 1, 7) * np.ones((len(x), 1)), x.index, n.NAMES)
    day = pd.Timestamp("2011-05-10")
    on, hour = (day, 4) if made_at == 6 else (day - n.DAY, 19)
    known = (x["local_day"] < on) | ((x["local_day"] == on) & (x["local_hour"] <= hour))
    rows = (x["local_day"] == day) & (x["local_hour"] >= (6 if made_at == 6 else 0))
    a, b = (n.later(t, f, made_at, "choose")[rows] for t in (x, x.assign(load=x["load"].where(known, 9000))))
    assert np.allclose(a, b) and not np.allclose(a, f[rows])


def test_the_new_run_weighs_most_right_after_the_last_known_hour():
    x = hours(days=2)
    assert n.lead(x, 21)[:2].tolist() == [5, 6] and n.lead(x, 6)[6] == 2
    w = n.fading(np.array([0, 6, 1000]), (0.8, 0.3, 6))
    assert w.round(3).tolist() == [0.8, 0.484, 0.3]


def test_a_mean_takes_weights_by_the_hour():
    a, b = (pd.DataFrame(np.full((2, 7), v), columns=n.NAMES) for v in (0.0, 1.0))
    assert n.mean([a, b])["0.5"].tolist() == [0.5, 0.5]
    assert n.mean([a, b], [np.array([1.0, 0.25]), np.array([0.0, 0.75])])["0.5"].tolist() == [0.0, 0.75]


def table(cut, statistic, summer=0.01, high=0.05):
    return {"cut": [cut, cut - 0.02, cut + 0.02], "statistic": statistic, "June to August": {"cut": [summer, summer - 0.02, high]}}


def test_the_rule_on_the_page():
    judged = {"at 21:00": {"against one": table(0.03, 3), "against two": table(0.02, 2.6)}, "at 06:00": {"against one": table(0.03, 3), "against two": table(0.02, 1.2)},
              "better fed": {"against the mix": table(0.03, 3, summer=-0.01, high=0.01)}, "second pretrained model": {"against the mix": table(0.04, 5)},
              "taught on all zones": {"against the mix": table(0.001, 0.4), "by itself, against": table(0.1, 9)}}
    recent = {k: {q: table(0.01, 0.5) for q in v} for k, v in judged.items()}
    assert n.verdicts(judged, recent) == {"at 21:00": "shown", "at 06:00": "taken along", "better fed": "taken along", "second pretrained model": "taken along", "taught on all zones": "dropped"}
    recent["at 21:00"]["against two"] = table(-0.001, -0.1)
    assert n.verdicts(judged, recent)["at 21:00"] == "dropped"
    del recent["at 06:00"]
    with pytest.raises(SystemExit):
        n.verdicts(judged, recent)


def test_a_mark_tells_the_network_the_zone():
    pytest.importorskip("torch")
    rng, days = np.random.default_rng(2), 400

    def one(level):
        z = rng.normal(size=(days, 3)).astype(np.float32)
        return {"z": z, "zn": z[:5], "left": (level + rng.normal(0, 0.3, (days, 24))).astype(np.float32), "usual": np.tile(np.linspace(-1, 1, 7, dtype=np.float32), (24, 1)), "weight": np.ones(days),
                "month": np.arange(days) // 30, "index": pd.RangeIndex(120), "begin": np.zeros(120), "unit": np.ones(120), "place": (np.repeat(np.arange(5), 24), np.tile(np.arange(24), 5))}

    q = n.taught({"A": one(-1.0), "B": one(1.0)}, ["A", "B"], steps=150, hidden=16, nets=5)
    assert q["A"]["0.5"].mean() == pytest.approx(-1, abs=0.15) and q["B"]["0.5"].mean() == pytest.approx(1, abs=0.15)
    assert (q["A"].diff(axis=1).iloc[:, 1:] > 0).all(axis=None)


def test_a_bulletin_that_the_city_passed_over_was_late(tmp_path, monkeypatch):
    utc = lambda t: pd.Timestamp(t, tz="UTC")  # noqa: E731
    days = pd.to_datetime(["2025-03-02", "2025-03-03"])
    # for 2 March the city took the bulletin of 01 UTC on 1 March. For 3 March it took the one of 19 UTC, out at 20:10
    pd.DataFrame({"local_day": days, "available_at": [utc("2025-03-01 03:00"), utc("2025-03-01 21:00")]}).to_parquet(tmp_path / "load_blend.parquet")
    monkeypatch.setattr(n.az.bronze, "SILVER", tmp_path)
    runs = pd.date_range(utc("2025-02-28 01:00"), utc("2025-03-02 19:00"), freq="6h")
    out = n.az.upload_times(runs)
    for day, run in zip(days, ("2025-03-01 01:00", "2025-03-01 19:00")):
        assert n.az.weather.choose_nbm_run(day, runs, out) == utc(run)
        assert n.az.weather.nbm_available_at(utc(run), out) == pd.read_parquet(tmp_path / "load_blend.parquet").set_index("local_day")["available_at"][day]
