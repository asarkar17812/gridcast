"""Busy days and hard days: what the terms see, what the fits find, and what counts as a pass."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import extreme_days as e  # noqa: E402
import first_years as f  # noqa: E402

DAYS = pd.date_range("2005-06-01", periods=120)


def hours(days=DAYS, **columns):
    x = pd.DataFrame({"local_day": np.repeat(days, 24)})
    return x.assign(**{k: np.repeat(np.broadcast_to(v, len(days)), 24) for k, v in columns.items()})


def ranges(middle, half=100.0):
    return np.asarray(middle, float)[:, None] + half * np.linspace(-1, 1, 7)


def test_a_day_counts_as_busy_from_1_10_and_fully_from_1_25():
    assert e.busy_weight(pd.Series([0.9, 1.10, 1.175, 1.25, 1.6])).round(6).tolist() == [0, 0, 0.5, 1, 1]


def test_the_storm_term_is_zero_at_five_percent_and_held():
    assert e.storm_term(pd.Series([0.0, 5, 17, 100])).round(4).tolist() == [-0.4167, 0, 1, 3]


def test_quiet_days_are_not_corrected():
    x = hours(blend_tmean=25.0, blend_tmean_1=19.0, cloud=80.0)
    b = pd.Series(np.where(np.arange(120) < 60, 1.0, 1.4), DAYS)
    t = e.busy_terms(x, b)
    assert (t.iloc[:60] == 0).all().all() and t.iloc[60:].round(6).drop_duplicates().to_numpy().tolist() == [[2, 2]]


def test_the_correction_finds_what_was_put_in_and_is_capped():
    rng = np.random.default_rng(1)
    days = pd.date_range("2000-01-01", periods=3000)
    terms = pd.DataFrame(rng.normal(size=(3000, 2)), days, ["warmer", "cloudier"])
    x = hours(days)
    q = ranges(np.full(len(x), 6000.0))
    shift = (0.3 * terms["warmer"] - 0.2 * terms["cloudier"]).reindex(x["local_day"]).to_numpy()
    x["load"] = 6000 + 50 * shift + rng.normal(0, 20, len(x))
    found = e.fit_correction(x, q, terms)
    assert found["warmer"] == pytest.approx(0.3, abs=0.02) and found["cloudier"] == pytest.approx(-0.2, abs=0.02)
    assert e.shift_of(terms * 100, found).abs().max() == 1
    assert e.moved(q[:1], np.array([1.0]))[0].tolist() == (q[0] + 50).tolist()  # one quarter of a range of 200


def test_scaling_keeps_the_middle_and_the_fitted_factor_calibrates():
    rng = np.random.default_rng(2)
    x = hours(pd.date_range("2000-01-01", periods=2000))
    level = np.array([-1.645, -1.282, -0.674, 0, 0.674, 1.282, 1.645])
    q = 6000 + 200 * np.tile(level, (len(x), 1))
    wild = pd.DataFrame({"wild": np.arange(2000) % 2}, pd.date_range("2000-01-01", periods=2000), dtype=float)
    x["load"] = 6000 + rng.normal(size=len(x)) * np.where(np.repeat(wild["wild"], 24) > 0, 200, 100)
    n = e.fit_width(x, q, wild)
    assert np.exp(n["constant"]) == pytest.approx(0.5, abs=0.02) and np.exp(n["wild"]) == pytest.approx(2, abs=0.06)
    assert e.scaled(q[:1], np.array([0.5]))[0, e.ls.MIDDLE] == 6000


def test_disagreement_does_not_see_the_days_after():
    rng = np.random.default_rng(3)
    x = hours()
    middles = 6000 + 100 * rng.normal(size=(len(x), 3))
    q = ranges(middles.mean(axis=1))
    whole = e.disagreement(x, middles, q)
    early = x["local_day"] <= DAYS[89]
    assert np.allclose(whole.iloc[:90], e.disagreement(x[early], middles[early], q[early]))
    assert (whole.iloc[:e.FEW_DAYS] == 0).all() and whole.between(-1, 3).all() and whole.iloc[e.FEW_DAYS:].std() > 0


def test_the_last_busy_days_are_those_known_at_ten_the_day_before():
    miss = pd.Series(np.arange(120.0), DAYS)
    b = pd.Series(1.0, DAYS)
    b.iloc[[0, 10, 11, 12, 13, 100]] = 1.3
    t = e.last_busy(miss, b)
    assert t["before"].to_dict() == {DAYS[10]: 0, DAYS[11]: 0, DAYS[12]: 5, DAYS[13]: 7}  # not the day before, and nothing 60 days back


def test_misses_that_persist_are_found():
    days = pd.date_range("2005-06-01", periods=400)
    b = pd.Series(1.3, days)
    level = pd.Series(np.repeat(np.random.default_rng(4).normal(size=40), 10), days)
    assert e.alike(level, b, 1, 1)["correlation"] > 0.7 and abs(e.alike(level, b, 60, 70)["correlation"]) < 0.3
    t = e.last_busy(level, b)
    assert e.slope(t["miss"].to_numpy(), t["before"].to_numpy(), t.index, free=True)["statistic"] > 2.5


def test_fifths_go_from_narrowed_to_widened():
    x = hours(load=0.0)
    s = pd.Series(np.linspace(0.8, 1.4, 120), DAYS)
    q = ranges(np.repeat(np.where(np.arange(120) >= 96, 500.0, 0.0), 24))
    assert e.fifths(x, s, {"rule": q})["rule"] == [1, 1, 1, 1, 0]


def test_a_question_passes_only_with_all_its_marks():
    good = {"cut": [0.03, 0.01, 0.05], "statistic": 3.0}
    names = ("all days", "city alone", "B of 1.25 or more", "B of 1.40 or more", "B of 1.25 or more, city alone")
    cases = {k: dict(good) for k in names}
    share = {"rule": [0.9] * 5, "one factor": [0.95, 0.9, 0.9, 0.9, 0.84]}
    out = {"1. mixture": cases, "2. correction": cases | {"slope": {"statistic": 3.0}},
           "3. width": {"against the mixture": cases, "against one factor for all days": cases, "inside 90%, fifths of days from narrowed to widened": share}}
    seen = {"Gridcast": {"on the mean miss of the last three": {"statistic": -1.0, "interval": [-0.5, 0.2]}}}
    r = e.rule(out, seen)
    assert r["1. mixture"]["passes"] and r["2. correction"]["passes"] and r["3. width"]["passes"] and r["4. foreseen"] == "too little to matter"
    out["1. mixture"] = cases | {"B of 1.40 or more": good | {"cut": [-0.001, -0.02, 0.02]}}
    share["rule"] = [0.9, 0.9, 0.9, 0.9, 0.83]
    r = e.rule(out, seen)
    assert not r["1. mixture"]["passes"] and r["2. correction"]["passes"] and not r["3. width"]["passes"]


def test_whether_a_miss_can_be_foreseen_may_stay_undecided():
    assert e.verdict({"statistic": 2.6, "interval": [0.1, 0.6]}) == e.verdict({"statistic": -2.6, "interval": [-0.6, -0.1]}) == "can be foreseen"
    assert e.verdict({"statistic": 0.5, "interval": [-0.3, 0.4]}) == "undecided"


def test_the_years_to_judge_are_scored_once(tmp_path, monkeypatch):
    monkeypatch.setattr(e, "AUDIT", tmp_path / "a.json")
    e.keep("2003 to 2008", {"x": np.float64(0.1234567), "y": [1.0, np.int64(2)]})
    assert e.kept() == {"2003 to 2008": {"x": 0.12346, "y": [1.0, 2]}}
    for again in (e.judge, e.learn):
        with pytest.raises(SystemExit):
            again()


def test_city_and_island_stand_in_for_the_city_until_it_has_a_load_of_its_own():
    before, after = pd.Timestamp("2005-01-30 12:00"), pd.Timestamp("2005-01-31 12:00")
    load = pd.DataFrame({"zone": ["N.Y.C._LONGIL", "N.Y.C."], "valid_time": [before, after], "value": [8000.0, 5600.0]})
    ahead = pd.DataFrame([(z, r, d, d, t, t, v) for r, (d, t) in enumerate([(before.normalize(), before), (after.normalize(), after)]) for z, v in (("N.Y.C.", 5500.0), ("Longil", 2500.0), ("NYISO", 19000.0))],
                         columns=["zone", "row", "file_date", "file_mtime", "local_time", "valid_time", "value"])
    y, out = f.one_region(load, ahead)
    assert y.round(6).tolist() == [8000 * f.SHARE, 5600]
    assert out[out["zone"] == "N.Y.C."]["value"].round(6).tolist() == [8000 * f.SHARE, 5500]
    assert (out[out["zone"] == "NYISO"]["value"] == 19000).all() and "Longil" not in set(out["zone"])


def test_the_blackout_is_neither_learned_nor_judged():
    days = pd.date_range("2003-08-10", periods=12)
    x = hours(days, iso=6000.0)
    left = set(x.loc[f.whole(x), "local_day"].dt.day)
    assert left == {10, 11, 12, 13, 18, 19, 20, 21}


def test_the_busiest_days_of_all_eras_are_scored_together():
    class Era:
        def __init__(self, days, better):
            self.x = self.z = hours(days, load=6000.0).set_index(pd.date_range(days[0], periods=24 * len(days), freq="h", tz="UTC"))
            self.b = pd.Series(1.5, days)
            self.q = self.average = ranges(np.full(len(self.x), 6050.0) + np.tile([0.0, 1.0], len(self.x) // 2))
            self.mixture = self.average - better

    out = e.busiest({"a": Era(pd.date_range("2005-06-01", periods=30), 25.0), "b": Era(pd.date_range("2025-06-01", periods=20), 25.0)})
    assert out["together"]["B of 1.40 or more"]["days"] == 50 and out["together"]["B of 1.40 or more"]["cut"][0] > 0
    assert out["years"]["2005"]["Gridcast"]["days"] == 30 and out["years"]["2025"]["mixture"]["inside"] == 1
    assert out["years"]["2025"]["Gridcast"]["load against the middle, %"] < 0
