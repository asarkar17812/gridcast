"""Heavy weather: the bulletins are read right, a day is marked only by warnings already sent, and no forecast sees anything later than its hour."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import load_score as ls

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import heavy_weather as hw  # noqa: E402
import structure  # noqa: E402

# One bulletin of NOAA's archive, shortened to the lines that are read
BULLETIN = """\
 KEWR   GFS LAMP GUIDANCE   7/01/2012  1500 UTC
 UTC  16 17 18 19 20 21 22 23 00 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16
 TMP  92 94 95 95 95 94 92 90 88 85 83 81 80 78 77 75 74 72 72 72 75 78 82 84 86
 DPT  63 63 62 62 62 62 61 61 61 61 61 61 60 60 60 60 60 59 59 59 59 58 58 57 57
 PPO   0  0  0  0  0  1  2  3  4  4  3  3  2  2  1  0  0  0  0  0  0  0  0  0  0
 TP2         1  2  6  7  9     9     8     5     3     4     2     1     0     0
 CLD  CL CL CL CL CL CL CL FW FW FW CL CL FW SC SC SC SC SC FW CL CL CL FW SC FW"""


def hours(first: str, days: int, seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Made-up inputs and a forecast that misses by a slow swing and noise."""
    index = pd.date_range(first, periods=days * 24, freq="h", tz=hw.EASTERN).tz_convert("UTC")
    local, rng = index.tz_convert(hw.EASTERN), np.random.default_rng(seed)
    x = pd.DataFrame({"local_day": local.tz_localize(None).normalize(), "local_hour": local.hour}, index=index)
    x["blend_tmean"] = 15 + 12 * np.sin(np.arange(len(x)) / 24 / 58)
    middle = 6000 + 800 * np.sin((x["local_hour"] - 8) / 24 * 2 * np.pi)
    x["load"] = middle + 150 * np.sin(np.arange(len(x)) / 40) + rng.normal(0, 60, len(x))
    f = pd.DataFrame(middle.to_numpy()[:, None] + 200 * np.array([-1, -0.8, -0.4, 0, 0.4, 0.8, 1]), index=index, columns=ls.LEVELS)
    return x, f


def test_a_bulletin_is_read_hour_by_hour():
    rows = pd.DataFrame(hw.data.read_block(BULLETIN.split("\n")))
    assert (rows["station"] == "KEWR").all() and len(rows) == 25 and rows["run"].iloc[0] == pd.Timestamp("2012-07-01 15:00", tz="UTC")
    assert rows["valid_time"].iloc[[0, 8, 24]].tolist() == [pd.Timestamp(t, tz="UTC") for t in ("2012-07-01 16:00", "2012-07-02 00:00", "2012-07-02 16:00")]
    at = rows.set_index("valid_time").loc[pd.Timestamp("2012-07-01 22:00", tz="UTC")]
    assert (at["tmp"], at["dpt"], at["rain_hour"], at["cloud"]) == (92, 61, 2, 0)
    assert rows["thunder"].iloc[:6].tolist()[2:] == [1, 2, 6, 7] and np.isnan(rows["thunder"].iloc[0])


def test_only_the_wanted_stations_are_kept():
    other = BULLETIN.replace("KEWR", "KBOS")
    kept = hw.data.blocks(f"{other}\n\n{BULLETIN}\n\n{other}\n".encode().split(b"\n"))
    assert b"\n".join(kept).decode().strip() == BULLETIN.strip()


def test_a_warning_counts_only_once_it_was_sent(monkeypatch, tmp_path):
    at = lambda *t: pd.DatetimeIndex(t).tz_localize(hw.EASTERN).tz_convert("UTC")  # noqa: E731
    pd.DataFrame({"sent": at("2018-07-01 04:00", "2018-07-03 13:00", "2018-07-04 02:00"), "begins": at("2018-07-01 12:00", "2018-07-03 13:00", "2018-07-04 03:00"),
                  "ends": at("2018-07-02 20:00", "2018-07-03 14:00", "2018-07-04 09:00"), "phenomenon": ["HT", "SV", "CF"], "significance": ["Y", "W", "Y"]}).to_parquet(tmp_path / "alerts.parquet")
    monkeypatch.setattr(hw.data, "HOME", tmp_path)
    x, _ = hours("2018-07-01", 4)
    sets = hw.day_sets(x)
    assert [d.day for d in sets["heat"]] == [1, 2] and [d.day for d in sets["thunderstorms"]] == [3]
    assert [d.day for d in sets["heavy weather"]] == [1, 2]  # the storm of the 3rd was warned of at 13:00, and coastal floods don't count
    assert len(sets["other days"]) == 2


def test_known_misses_at_six_are_those_of_the_study_of_the_structure():
    x, f = hours("2012-01-01", 40)
    miss = structure.by_day(x, hw.same_day.misses(x, f))
    assert np.allclose(hw.known_misses(miss, 6), structure.known(miss, 6).to_numpy())


def test_the_quick_table_by_day_and_hour_is_the_usual_one():
    x, f = hours("2012-02-20", 60)  # through the change to summer time
    values = hw.same_day.misses(x, f)
    ours, usual = hw.grid(x, values.to_numpy()[:, None])[:, :, 0], structure.by_day(x, values)
    assert np.allclose(ours, usual.fillna(0).to_numpy())


@pytest.mark.parametrize("hour", [6, 15])
def test_an_update_never_sees_load_later_than_its_hour(hour):
    x, f = hours("2012-01-01", 200)
    terms = pd.DataFrame({"a": np.sin(np.arange(len(x)) / 30), "b": (x["load"] - f.iloc[:, 3]) / 200})
    day = pd.Timestamp("2012-06-20")
    seen = x["local_day"].lt(day) | (x["local_day"].eq(day) & x["local_hour"].le(hour - hw.AGE))
    other = x.copy()
    other.loc[~seen, "load"] += 900
    a, b = (hw.update(v, f, hour, terms, first="2012-04-01") for v in (x, other))
    until = (x.loc[a.index, "local_day"] <= day).to_numpy()
    assert until.sum() > 24 and np.allclose(a[until], b[until]) and not np.allclose(a[~until], b[~until])
    assert (x.loc[a.index, "local_hour"] >= hour).all()


def test_the_forecast_of_the_day_before_learns_from_whole_months_past():
    x, f = hours("2012-01-01", 120)
    terms, other = pd.DataFrame({"rain": np.sin(np.arange(len(x)) / 30)}, index=x.index), x.copy()
    other.loc[other["local_day"] >= "2012-03-30", "load"] += 900
    a, b = hw.day_before(x, f, terms), hw.day_before(other, f, terms)
    assert np.allclose(a[x["local_day"] < "2012-05-01"], b[x["local_day"] < "2012-05-01"])  # April learns from days that ended by 29 March


def test_the_rule_asks_for_size_clarity_and_no_harm():
    day = lambda cut, statistic=3.0: {"cut": [cut, 0, 0], "statistic": statistic}  # noqa: E731
    good = {"all days": day(0.004), "heavy weather": day(0.02), "other days": day(-0.001)}
    assert hw.passed(good, "heavy weather", 0.01)
    assert not hw.passed(good | {"heavy weather": day(0.009)}, "heavy weather", 0.01)
    assert not hw.passed(good | {"heavy weather": day(0.02, 2.4)}, "heavy weather", 0.01)
    assert not hw.passed(good | {"other days": day(-0.003)}, "heavy weather", 0.01)
    assert not hw.passed(good | {"all days": day(-0.001)}, "heavy weather", 0.01)


def test_the_saved_verdicts_follow_from_the_saved_figures():
    kept = json.loads(hw.AUDIT.read_text(encoding="utf-8"))["2015 to 2019, judged once"]["questions"]
    least = {name: q[4] for name, q in hw.QUESTIONS.items()} | {hw.AT_TEN: 0.01}
    assert set(kept) == set(least)
    for name, q in kept.items():
        assert q["passed"] == hw.passed(q["days"], q["decided by"], least[name]), name
