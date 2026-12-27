"""The other methods may use only what is known at 10:00 on the day before, and the weights of a mixture must be found and be weights."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import other_methods as o  # noqa: E402
from test_load_experiments import archive  # noqa: E402

DAY = pd.Timestamp("2025-01-15")
KNOWN = pd.Timestamp("2025-01-14 09:00", tz="America/New_York")  # hours that start before this are known at 10:00


@pytest.fixture(scope="module")
def world():
    x, _ = archive()
    rng = np.random.default_rng(0)
    day = x.groupby("local_day").ngroup().to_numpy()
    x["temp"] = 5 + 4 * np.sin(day / 6) + rng.normal(0, 1, day.max() + 1)[day]
    expected = 5000 + 600 * np.sin((x["local_hour"] - 8) / 24 * 2 * np.pi) - 40 * x["temp"]
    x["iso"], x["load"] = expected + 200, expected + rng.normal(0, 20, len(x))  # NYISO's forecast is always 200 MW too high
    return x


def month(x):
    """The days before 13 January to learn from, and four days to forecast, without their load."""
    old, now = o.ls.usable(x) & (x["local_day"] < "2025-01-12"), x["local_day"].between("2025-01-13", "2025-01-16")
    block = x.drop(columns="load")
    return block[old].copy(), x.loc[old, "load"].copy(), block[now].copy()


@pytest.mark.parametrize("name", o.TRAINED)
def test_every_method_gives_seven_rising_levels_and_does_not_change_its_inputs(world, name, monkeypatch):
    if "network" in name:
        pytest.importorskip("torch")
    if "forest" in name:
        pytest.importorskip("sklearn")
    if "tables" in name:
        pytest.importorskip("tabicl")
    a, y, b = month(o.known_load(world))
    kept = b.copy()
    q = o.TRAINED[name](a, y, b)
    assert q.shape == (len(b), 7) and np.isfinite(q).all() and (np.diff(q, axis=1) >= 0).all()
    pd.testing.assert_frame_equal(b, kept)
    assert np.abs(q[:, 3] - world.loc[b.index, "load"]).mean() < 100  # half of NYISO's error


def test_known_load_ends_at_nine_on_the_day_before(world):
    before, rows = o.known_load(world), world.index[world["local_day"] == DAY]
    own = [c for c in before if c.startswith("own")]
    dirty = world.copy()
    dirty.loc[dirty.index >= KNOWN, "load"] = 1e5
    dirty.loc[dirty["local_day"] >= DAY, "temp"] = 99.0
    pd.testing.assert_frame_equal(before.loc[rows, own], o.known_load(dirty).loc[rows, own])
    late = world.copy()
    late.loc[late.index == KNOWN - pd.Timedelta(hours=1), "load"] += 500
    moved = (o.known_load(late).loc[rows, own] - before.loc[rows, own]).abs().max()
    assert moved["own morning"] > 0 and moved.drop("own morning").max() == 0


class Echo:
    """Stands in for the pretrained model: keeps what it is given and answers with the hour counted from the end of the known load."""

    def predict_quantiles(self, tasks, prediction_length, quantile_levels, **options):
        self.task, self.options = tasks[0], options
        import types

        q = np.arange(prediction_length)[:, None] + np.zeros(len(quantile_levels))
        return [types.SimpleNamespace(squeeze=lambda _: types.SimpleNamespace(numpy=lambda: q))], None


@pytest.mark.parametrize("day, first, hours", [("2025-01-15", 15, 24), ("2024-11-04", 15, 24), ("2024-12-31", 15, 24)])
def test_the_pretrained_model_is_given_only_what_is_known(world, day, first, hours):
    x, echo, d = world, Echo(), pd.Timestamp(day)
    out = o.pretrained_series(x, [d], o.SERIES["pretrained, time series"], echo, reach=60)
    assert list(out.index) == list(x.index[x["local_day"] == d]) and len(out) == hours
    assert out.iloc[0, 0] == first  # fifteen hours from 09:00 to midnight lie between
    last = x.index[(x["local_day"] == d - o.DAY) & (x["local_hour"] == 8)][0]
    known = x.loc[:last]
    np.testing.assert_allclose(echo.task["target"], known["load"].iloc[-60:], rtol=1e-6)
    np.testing.assert_allclose(echo.task["past_covariates"]["temp"], known["temp"].iloc[-60:], rtol=1e-6)
    np.testing.assert_allclose(echo.task["future_covariates"]["temp"], x.loc[last:, "temp"].iloc[1 : 1 + first + hours], rtol=1e-6)
    assert set(echo.task["past_covariates"]) == {"temp", "wet", "off"} and echo.options == {"cross_learning": False, "snap_integers": False, "clip_nonnegative": False}


def test_weights_are_found_and_are_weights():
    rng = np.random.default_rng(1)
    truth, spread = 5000 + 500 * rng.normal(size=20000), np.array([-164, -128, -67, 0, 67, 128, 164.0])
    one, two = (truth + rng.normal(0, 100, truth.size) for _ in range(2))
    bad = truth + rng.normal(0, 600, truth.size)
    q = [v[:, None] + spread for v in (one, two, bad)]
    w = o.weights(truth, q)
    assert abs(w.sum() - 1) < 1e-9 and (w >= 0).all()
    np.testing.assert_allclose(w, [0.5, 0.5, 0], atol=0.03)  # equally good and independent: half each
    best = min(o.ls.pinball(truth, v).mean() for v in q)
    assert o.ls.pinball(truth, o.mixed(dict(enumerate(q)), dict(enumerate(w)))).mean() < best


def test_rounded_weights_still_add_up_to_one():
    w = o.rounded(("a", "b", "c", "d"), np.array([0.333, 0.333, 0.331, 0.003]))
    assert sum(w.values()) == pytest.approx(1, abs=1e-12) and set(w) == {"a", "b", "c"}


def test_a_mixture_must_beat_everything_it_could_have_been(world):
    x = world[world["local_day"] >= "2024-11-04"]
    x = x.assign(local_day=x["local_day"] - pd.Timedelta(days=147))  # from June on, so that there is a summer
    level = lambda size, seed: (x["load"].to_numpy() + size * np.random.default_rng(seed).normal(size=len(x)))[:, None] + np.linspace(-100, 100, 7)  # noqa: E731
    best, good, plain, poor = level(25, 3), level(50, 0), level(100, 1), level(150, 2)
    rule = lambda gridcast, same, six, seven: o.passes(x, {o.GRIDCAST: gridcast, o.SAME: same, o.SIX: six, o.SEVEN: seven})  # noqa: E731
    assert rule(poor, plain, good, best)[o.SIX]["passes"] and rule(poor, plain, good, best)[o.SEVEN]["passes"]
    assert not rule(plain, good, good, good)[o.SIX]["passes"]  # new weights alone would have done it
    assert rule(plain, plain, good, good)[o.SIX]["passes"] and not rule(plain, plain, good, good)[o.SEVEN]["passes"]  # the seventh method added nothing
    assert not rule(good, plain, plain, plain)[o.SIX]["summer not worse"]


def test_a_missing_forecast_stops_the_study(world, tmp_path, monkeypatch):
    x = world.assign(iso=world["iso"].where(world["local_day"] != "2025-01-20"))
    monkeypatch.setattr(o, "HOME", tmp_path)
    monkeypatch.setattr(o, "RECENT", ("2025-01", "2025-01"))
    monkeypatch.setattr(o, "table_of", lambda _: x)
    (tmp_path / "recent").mkdir()
    january = x[(x["local_day"].dt.year == 2025) & x["iso"].notna()]
    table = pd.DataFrame(1.0, january.index, [str(level) for level in o.LEVELS])
    for n in (*o.TRAINED, *o.SERIES, *o.PARTS, "simple rule"):
        table.to_parquet(tmp_path / "recent" / f"{n}-2025-01.parquet")
    rows, made = o.forecasts("recent", (2025,))
    assert len(rows) == o.ls.usable(january).sum() and all(len(f) == len(rows) for f in made.values())
    table.iloc[:-5].to_parquet(tmp_path / "recent" / "similar days-2025-01.parquet")
    with pytest.raises(SystemExit, match="similar days"):
        o.forecasts("recent", (2025,))


def test_the_held_back_years_are_judged_once(tmp_path, monkeypatch):
    monkeypatch.setattr(o, "AUDIT", tmp_path / "audit.json")
    o.keep("2011 to 2014", {"weights": {}, "loss": 1.2345678})
    o.keep("2015 to 2019", {"a": np.float64(0.5)})
    assert json.loads(o.AUDIT.read_text()) == {"2011 to 2014": {"weights": {}, "loss": 1.23457}, "2015 to 2019": {"a": 0.5}}
    with pytest.raises(SystemExit, match="once"):
        o.judge()
    with pytest.raises(SystemExit, match="fixed"):
        o.develop()
