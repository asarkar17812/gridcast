"""The step that joins the months of other methods into the tables that the studies read."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import together  # noqa: E402

LEVELS = [str(level) for level in together.ls.LEVELS]


@pytest.fixture
def months(tmp_path, monkeypatch):
    monkeypatch.setattr(together, "METHODS", tmp_path)
    monkeypatch.setattr(together, "TABLES", {"old": ("2012-10", "2012-12"), "recent": ("2025-01", "2025-02")})
    (tmp_path / "recent").mkdir()

    def write(name, month, value):
        hours = pd.date_range(f"{month}-01 05:00", periods=3, freq="h", tz="UTC", name="valid_time")
        pd.DataFrame(np.full((3, 7), value), hours, LEVELS).to_parquet(tmp_path / "recent" / f"{name}-{month}.parquet")

    for name, add in (("neural network", 0.0), ("pretrained, time series", 100.0)):
        for month, value in (("2025-01", 5000.0), ("2025-02", 6000.0), ("2024-12", 1.0)):
            write(name, month, value + add)
    return tmp_path


def test_the_months_become_one_table_and_2024_stays_out(months):
    together.make_tables()
    table = pd.read_parquet(months / "forecasts_recent.parquet")
    assert len(table) == 6 and table.index.is_monotonic_increasing and set(table.dtypes) == {np.dtype("float32")}
    assert together.levels_of(table, "neural network").iloc[0].eq(5000).all() and together.levels_of(table, together.SERIES).iloc[-1].eq(6100).all()
    assert not (months / "forecasts_old.parquet").exists()  # none of its months are there


def test_a_missing_month_stops_it(months):
    (months / "recent" / "neural network-2025-02.parquet").unlink()
    with pytest.raises(SystemExit, match="neural network-2025-02"):
        together.make_tables()
    assert not (months / "forecasts_recent.parquet").exists()


def test_a_table_that_exists_is_left_alone(months):
    (months / "forecasts_recent.parquet").write_bytes(b"kept")
    together.make_tables()
    assert (months / "forecasts_recent.parquet").read_bytes() == b"kept"
