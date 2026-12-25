import importlib.util
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_energy.py"
spec = importlib.util.spec_from_file_location("audit_energy", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
HOUR = pd.Timedelta(hours=1)


@pytest.fixture
def archive(tmp_path, monkeypatch):
    """An empty bronze folder. Call it with (key, file name, {member: text}) to add a download."""
    monkeypatch.setattr(audit.bronze, "ROOT", tmp_path)
    monkeypatch.setattr(audit.bronze, "BRONZE", tmp_path)
    (tmp_path / "nyiso").mkdir()

    def add(key, name, members):
        with zipfile.ZipFile(tmp_path / name, "w") as z:
            for member, text in members.items():
                z.writestr(zipfile.ZipInfo(member, (2026, 12, 30, 8, 0, 0)), text)
        add_row(key, name)

    def add_row(key, name):
        row = {"key": key, "path": name, "last_modified": "Wed, 30 Dec 2026 13:00:00 GMT"}
        with (tmp_path / "nyiso" / "manifest.jsonl").open("a") as f:
            f.write(json.dumps(row) + "\n")

    add.row = add_row
    return add


@pytest.mark.parametrize("december", [False, True])
def test_new_year_before_january_is_downloaded(archive, tmp_path, monkeypatch, december):
    if december:
        archive("load_forecast/202612", "dec.zip", {"20261231isolf.csv": "a", "20261230isolf.csv": "b"})
    now = classmethod(lambda cls, tz=None: pd.Timestamp("2027-01-01 09:00", tz=tz))
    monkeypatch.setattr(pd.Timestamp, "now", now)
    monkeypatch.setattr(audit, "wayback_copies", list)
    monkeypatch.setattr(audit.requests, "head", lambda url, **_: SimpleNamespace(ok="202612" in url))
    monkeypatch.setattr(audit.bronze, "get", lambda url: url)
    (tmp_path / "live.csv").write_text("a")
    monkeypatch.setattr(audit.bronze, "store", lambda *_: {"path": "live.csv"})

    live = audit.vintages()["live_daily_csvs"]

    assert live["note"] == "current month not downloaded: load_forecast, dam_lbmp"
    assert (live["compared_with_archive"], live["identical"]) == ((2, 1) if december else (0, 0))


def test_publication_skips_downloads_that_are_not_monthly_zips(archive, tmp_path):
    archive("load/202612", "dec.zip", {"20261230palIntegrated.csv": "a"})
    (tmp_path / "day.csv").write_text("a")
    archive.row("portal/rt_lbmp/20260701", "day.csv")
    assert audit.publication({})["zip_header_equals_newest_member_read_as_ET"] == {"EST": "1 of 1"}


def test_years_are_compared_on_january_to_november():
    december = audit.et(audit.HOURS).month == 12
    price = np.where(december, 250.0, 60.0)
    price[[audit.HOURS.get_loc(pd.Timestamp(f"{y}-11-30 23:00", tz=audit.EASTERN)) for y in range(2023, 2027)]] = 210.0
    nyc = pd.DataFrame({c: price for c in ("price", "official", "rebuilt", "n", "low", "high")}, index=audit.HOURS)
    nyc["dam"] = np.where(december, 1000.0, 50.0)
    load = pd.Series(5000.0, audit.HOURS)
    five = pd.DataFrame({"zone": audit.ZONE, "valid_time": audit.HOURS[:2], "value": 1.0})

    out = audit.plausibility(load, nyc, five)

    rt = out["by_year_jan_nov"]["rt"]
    assert {y: r["over_200"] for y, r in rt.items()} == {2023: 1, 2024: 1, 2025: 1, 2026: 1}
    assert {r["mean_daily_range"] for r in rt.values()} == {0.45}  # 150 / 334 or 335 days
    assert out["mean_rt_over_mean_dam_jan_nov"] == dict.fromkeys(range(2023, 2027), 1.2)


def test_eia_mismatch_reports_the_shift_that_matches():
    hours = pd.date_range("2024-10-09", periods=48, freq="h", tz="UTC")
    load = pd.Series(5000.4 + 10 * np.arange(48), hours)
    seen = np.floor(load)
    seen.iloc[5] = np.floor(load.iloc[6])
    seen.iloc[20] = np.floor(load.iloc[22])
    seen.iloc[30] = 1.0
    eia = {"zone_j": seen.set_axis(hours + HOUR), "forecast": load.set_axis(hours + HOUR)}
    forecast = pd.DataFrame({"zone": "NYISO", "lead": 0, "valid_time": hours, "value": load.to_numpy()})

    rows = audit.compare_eia(load, forecast, eia)["hours_differing_by_over_1_mw"]

    assert [r["eia_equals_nyiso_hours_later"] for r in rows] == [1, 2, None]


def prices(*stamps):
    return pd.Series(np.arange(1.0, len(stamps) + 1), pd.to_datetime([f"2024-01-01 {s}" for s in stamps], utc=True))


def test_gap_before_the_first_stamp_of_an_hour_is_not_covered():
    out = audit.hourly_price(prices("00:00", "03:50", "03:55", "04:00")).loc["2024-01-01 03:00+00:00"]
    assert out.covered == pytest.approx(25 / 60)  # at most 15 minutes for the 03:50 price
    assert out.rebuilt == pytest.approx((15 * 2 + 5 * 3 + 5 * 4) / 25)


def test_quarter_hour_intervals_cover_the_hour():
    out = audit.hourly_price(prices("03:00", "03:15", "03:30", "03:45", "04:00")).loc["2024-01-01 03:00+00:00"]
    assert (out.covered, out.rebuilt) == (pytest.approx(1), pytest.approx(3.5))


def test_no_absent_hours_gives_null_not_nan():
    rt = pd.DataFrame({"zone": audit.ZONE, "valid_time": audit.HOURS, "value": 30.0})
    five = pd.DataFrame({"zone": audit.ZONE, "valid_time": audit.HOURS[:3], "value": 30.0})
    summary, _ = audit.rebuild_prices(rt, five, audit.series(rt))
    assert summary["hours_absent_from_official"] == 0
    assert summary["absent_hours_mean"] is None and summary["absent_hours_max"] is None


def test_hours_per_zone_counts_unique_hours():
    d = pd.DataFrame({"zone": audit.ZONE, "valid_time": audit.HOURS[[0, 0, 1]], "value": 1.0, "file_date": audit.START})
    f = d.iloc[:2].assign(local_time=audit.START, occurrence=[0, 1])
    load = audit.coverage({"load": d, "load_forecast": f}, {})["load"]
    assert load["hours_per_zone"] == {audit.ZONE: 2}
    assert load["duplicate_hours_per_zone"] == {audit.ZONE: 1}


@pytest.mark.filterwarnings("ignore::RuntimeWarning")  # years without data
def test_iso_forecast_is_scored_on_the_top_1_percent_of_load():
    hours = pd.date_range("2024-01-01", periods=21 * 24, freq="h", tz=audit.EASTERN)
    load = pd.DataFrame({"zone": audit.ZONE, "valid_time": hours.tz_convert("UTC"), "value": 5000.0 + np.arange(len(hours))})
    f = load.assign(local_time=hours.tz_localize(None), lead=0, file_date=hours.tz_localize(None).normalize())
    f["file_mtime"] = f.file_date - pd.Timedelta(hours=16)
    f.loc[f.index[-4:], "value"] -= 100  # 336 hours have a same hour last week, so the top 1% is 4 hours

    top = audit.iso_forecast(f, load)["accuracy_nyc_top_1pct_load_hours"]

    assert top["hours"] == 4
    assert top["file_for_D"] == {"mae": 100.0, "wape_pct": 1.82, "bias": -100.0}
