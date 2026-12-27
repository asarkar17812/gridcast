"""The rerun of the hourly gains for the evening forecast: how a missing hour is read, and the two rules."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evening_hourly as eh  # noqa: E402
import structure  # noqa: E402


def misses(days: int = 12, seed: int = 0) -> pd.DataFrame:
    """One row a day, one column an hour, as ``structure.by_day`` gives it."""
    return pd.DataFrame(np.random.default_rng(seed).normal(size=(days, 24)), index=pd.date_range("2025-03-01", periods=days), columns=range(24))


def test_with_every_hour_there_it_is_what_the_other_study_knows():
    miss = misses()
    mine, theirs = eh.known(miss), structure.known(miss, 21)
    assert set(mine.columns) == set(theirs.columns) and mine.shape[1] == 20 + 24 + 5
    pd.testing.assert_frame_equal(mine[theirs.columns], theirs)


def test_the_model_file_reads_what_is_known_as_this_script_does():
    from gridcast import evening_gains

    miss = misses(40, seed=3)
    miss.iloc[5, [0, 7, 8, 19]] = np.nan
    miss.iloc[9] = np.nan
    miss.iloc[20, 12:] = np.nan
    pd.testing.assert_frame_equal(evening_gains.known(miss), eh.known(miss)[evening_gains.KNOWN])
    assert sorted(evening_gains.KNOWN) == sorted(eh.known(miss).columns)


def test_a_missing_hour_takes_the_miss_of_the_hour_before():
    miss = misses()
    day = miss.index[5]
    miss.loc[day, [0, 7, 8, 19]] = np.nan  # the first hour, two in a row and the last known one
    after, two_after = eh.known(miss).loc[day + pd.Timedelta(days=1)], eh.known(miss).loc[day + pd.Timedelta(days=2)]
    before = miss.loc[day - pd.Timedelta(days=1)]
    assert after["D-1, hour 0"] == before[23]  # across midnight: the last hour of the day before
    assert after["D-1, hour 7"] == after["D-1, hour 8"] == miss.loc[day, 6]
    assert after["D-1, hour 19"] == miss.loc[day, 18]
    assert two_after["D-2, hour 19"] == miss.loc[day, 18] and two_after["D-2, hour 20"] == miss.loc[day, 20]
    theirs = structure.known(miss, 21).loc[day + pd.Timedelta(days=1)]
    assert theirs["D-1, hour 19"] == 0.0  # the other study's plan counted it as no miss


def test_with_no_earlier_hour_it_counts_as_no_miss_and_a_mean_uses_the_hours_it_has():
    miss = misses()
    first, third = miss.index[0], miss.index[2]
    known = eh.known(miss)
    assert (known.loc[first] == 0).all()  # nothing is known before the first day
    assert known.loc[miss.index[1], "D-2, hour 0"] == 0.0 and known.loc[miss.index[1], "D-1, hour 0"] == miss.loc[first, 0]
    miss.loc[third, range(12)] = np.nan
    miss.loc[miss.index[3]] = np.nan  # a day without any load
    known = eh.known(miss)
    assert known.loc[third + pd.Timedelta(days=3), "D-3, mean"] == pytest.approx(miss.loc[third, 12:].mean())
    assert known.loc[miss.index[3] + pd.Timedelta(days=3), "D-3, mean"] == 0.0
    assert known.loc[miss.index[4], "D-1, hour 5"] == miss.loc[third, 23]  # carried over the whole empty day
    assert not known.isna().any().any()


def test_only_the_evening_is_rerun_and_the_other_studys_code_is_put_back():
    with pytest.raises(ValueError):
        eh.known(misses(), 6)
    theirs = structure.known
    with pytest.raises(RuntimeError):
        with eh.repaired():
            assert structure.known is eh.known
            raise RuntimeError("stopped half way")
    assert structure.known is theirs


def table(cuts: dict, low: float = 0.001, high: float = 0.05) -> dict:
    names = ["all hours", "2025", "2026", "December to February", "March to May", "June to August", "September to November",
             "below 7,000 MW", "7,000 to 8,000 MW", "8,000 to 9,000 MW", "9,000 MW or more"]
    out = {n: {"hours": 100, "loss": [30.0, 29.0], "cut": list(cuts.get(n, (0.03, low, high)))} for n in names}
    ten = [n for n in names if n != "all hours"]
    return out | {"better in all cases": all(out[n]["cut"][0] > 0 for n in ten) and out["all hours"]["cut"][1] > 0 and out["June to August"]["cut"][1] > 0}


def test_the_new_evening_forecast_passes_only_if_better_in_all_cases_and_by_two_percent():
    assert eh.passes(table({}))
    assert not eh.passes(table({"all hours": (0.019, 0.01, 0.03)}))  # too small
    assert not eh.passes(table({"September to November": (-0.001, -0.02, 0.02)}))  # one case worse
    assert not eh.passes(table({"June to August": (0.02, -0.001, 0.04)}))  # summer not established


def test_the_same_day_forecast_suffers_if_worse_overall_in_summer_or_clearly_in_one_case():
    assert eh.does_not_suffer(table({}))
    assert eh.does_not_suffer(table({"March to May": (-0.004, -0.02, 0.01)}))  # a little worse, but not established
    assert not eh.does_not_suffer(table({"March to May": (-0.02, -0.03, -0.001)}))
    assert not eh.does_not_suffer(table({"all hours": (-0.001, -0.01, 0.01)}))
    assert not eh.does_not_suffer(table({"June to August": (0.0, -0.01, 0.01)}))
