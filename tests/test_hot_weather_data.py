"""Hot-day weather archives: units, runs and steps, no sealed year asked for, byte ranges, grids and times. No network."""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hot_weather_data as h  # noqa: E402

utc = lambda s: pd.Timestamp(s, tz="UTC")  # noqa: E731

MOS = """runtime,ftime,model,tmp,dpt,cld,station
2015-07-01 00:00:00,2015-07-01 06:00:00,GFS,212,32,OV,KNYC
2015-07-01 06:00:00,2015-07-01 12:00:00,GFS,212,32,OV,KNYC
2015-07-01 00:00:00,2015-07-01 06:00:00,NAM,86,,CL,KNYC
2015-07-01 12:00:00,2015-07-01 18:00:00,NAM,86,50,CL,KNYC
"""

BLEND = """runtime,ftime,model,tmp,dpt,sky,station
2023-07-01 01:00:00,2023-07-01 06:00:00,NBS,77,68,40,KEWR
2023-07-01 07:00:00,2023-07-01 12:00:00,NBS,77,68,40,KEWR
2026-07-01 00:00:00,2026-07-01 06:00:00,NBS,77,68,40,KEWR
"""


def test_fahrenheit_becomes_celsius_and_only_the_runs_wanted_are_kept():
    assert [h.celsius(f) for f in (32, 212, -40)] == [0, 100, -40]
    out = h.parse_mos(io.StringIO(MOS), True)
    assert list(zip(out["model"], out["run_time"].dt.hour)) == [("GFS", 6), ("NAM", 0)]
    assert out["tmp"].tolist() == [100, 30] and out["dpt"].iloc[0] == 0 and np.isnan(out["dpt"].iloc[1])
    assert out["cld"].tolist() == ["OV", "CL"] and out["available_at"].isna().all()
    blend = h.parse_mos(io.StringIO(BLEND), False)
    assert blend["run_time"].dt.hour.tolist() == [1, 0] and blend["tmp"].tolist() == [25, 25] and blend["sky"].tolist() == [40, 40]


@pytest.mark.parametrize("day, start, end", [
    ("2024-07-15", "2024-07-15 04:00", "2024-07-16 04:00"),  # a normal summer day
    ("2024-03-09", "2024-03-09 05:00", "2024-03-10 05:00"),  # the week the clocks go forward
    ("2024-03-10", "2024-03-10 05:00", "2024-03-11 04:00"),
    ("2024-03-11", "2024-03-11 04:00", "2024-03-12 04:00"),
    ("2024-11-02", "2024-11-02 04:00", "2024-11-03 04:00"),  # and the week they go back
    ("2024-11-03", "2024-11-03 04:00", "2024-11-04 05:00"),
    ("2024-11-04", "2024-11-04 05:00", "2024-11-05 05:00"),
])
def test_the_run_is_06_utc_the_day_before_and_the_steps_enclose_the_local_day(day, start, end):
    d = pd.Timestamp(day)
    assert h.run_of(d) == (d - h.DAY + 6 * h.HOUR).tz_localize("UTC")
    assert h.local_day(d) == (utc(start), utc(end))
    valid = [h.run_of(d) + s * h.HOUR for s in h.steps_for(d)]
    assert h.steps_for(d) == list(range(21, 49, 3))
    assert valid[0] <= utc(start) < valid[1] and valid[-2] < utc(end) <= valid[-1]


def test_the_days_wanted_run_from_april_to_october_with_no_clock_change():
    days = h.target_days()
    assert len(days) == 4 * 214 and (days[0], days[-1]) == (pd.Timestamp("2023-04-01"), pd.Timestamp("2026-10-31"))
    assert {(h.local_day(d)[1] - h.local_day(d)[0]) / h.HOUR for d in days} == {24}


def test_no_request_reaches_into_2020_to_2022():
    jobs = h.mos_jobs() + h.observed_jobs() + h.nyiso_jobs()
    assert len(jobs) == 88 + 20 + 15 + 55
    for j in jobs:
        years = range(pd.Timestamp(j["first"]).year, pd.Timestamp(j["last"]).year + 1)
        assert not set(years) & set(h.SEALED), j
        text = f"{j['url']} {j['params']} {j['key']}"
        assert not any(mark in text for y in h.SEALED for mark in (f"{y}-", f"/{y}", f"{y}0", f"{y}1")), j
    urls = [h.file_url(source, h.run_of(d), s, "geavg") for source in h.BUCKETS for d in h.target_days() for s in h.steps_for(d)]
    assert not any(f".{y}" in u for u in urls for y in h.SEALED)
    for first, last in [("2019-12-31", "2020-01-01"), ("2022-12-31", "2023-01-02"), ("2019-01-01", "2023-01-01")]:
        with pytest.raises(ValueError, match="sealed"):
            h.guard(first, last)
    with pytest.raises(ValueError, match="sealed"):
        h.file_url("hrrr", utc("2022-12-31 06:00"), 24)


INDEX = """1:0:d=2024071406:PRMSL:mean sea level:24 hour fcst:
2:100:d=2024071406:TMP:2 m above ground:24 hour fcst:
3:250:d=2024071406:DPT:2 m above ground:24 hour fcst:
4:400:d=2024071406:TMP:850 mb:24 hour fcst:"""


def test_the_byte_range_of_a_message_is_read_from_the_index():
    assert h.byte_range(INDEX, "TMP") == (100, 249)
    assert h.byte_range(INDEX, "DPT") == (250, 399)
    assert h.byte_range(INDEX, "TMP", "850 mb") == (400, None)
    with pytest.raises(ValueError):
        h.byte_range(INDEX, "RH")


def test_a_point_between_four_grid_points_is_interpolated_from_them():
    lats = 90 - 0.25 * np.arange(721)
    lons = 0.25 * np.arange(1440)
    values = (2 * lats[:, None] + 3 * lons[None, :]).ravel()
    for lat, lon in h.STATIONS.values():
        assert h.bilinear(values, lat, lon) == pytest.approx(2 * lat + 3 * (lon % 360))


def test_nine_points_around_the_nearest_one():
    lat, lon = np.meshgrid(np.linspace(40, 41, 21), np.linspace(285.5, 286.5, 31), indexing="ij")
    points = h.neighbours(lat.ravel(), lon.ravel(), 31, 40.5, -74.0)
    assert len(set(points)) == 9
    assert lat.ravel()[points].mean() == pytest.approx(40.5) and lon.ravel()[points].mean() == pytest.approx(286.0)
    with pytest.raises(ValueError):
        h.neighbours(lat.ravel(), lon.ravel(), 31, 39.0, -74.0)


def fake_day(monkeypatch, uploaded, lack=()):
    """``one_day`` for GEFS with downloads and decoding replaced."""
    def messages(_, url, variables):
        step = int(url.rsplit(".f", 1)[1])
        return None if step in lack else {v: (b"", uploaded(step)) for v in variables}

    monkeypatch.setattr(h, "messages", messages)
    monkeypatch.setattr(h, "gefs_values", lambda found, run, step: {s: {"tmp": 20.0, "dpt": 10.0, "tmp_spread": 1.0} for s in h.STATIONS})
    return h.one_day("gefs", pd.Timestamp("2024-07-15"))


def test_available_at_is_the_latest_upload_and_after_the_run(monkeypatch):
    r = fake_day(monkeypatch, lambda step: utc("2024-07-14 09:00") + step * pd.Timedelta(minutes=1), lack=(33,))
    assert r["missing"] == ["f033 geavg", "f033 gespr"] and len(r["rows"]) == 9 * len(h.STATIONS)
    table = h.gridded_frame("gefs", {r["day"]: r})
    assert (table["available_at"] == utc("2024-07-14 09:48")).all() and (table["available_at"] > table["run_time"]).all()
    assert (table["valid_time"] == table["run_time"] + pd.to_timedelta(table["step"], unit="h")).all()
    with pytest.raises(ValueError, match="before the run"):
        fake_day(monkeypatch, lambda step: utc("2024-07-14 05:00"))


def test_lateness_is_counted_from_ten_o_clock_the_day_before():
    day = pd.Series(pd.to_datetime(["2024-07-14", "2024-07-14", "2024-01-14"]))
    out = h.lateness(day, pd.Series([utc("2024-07-14 13:00"), utc("2024-07-14 15:00"), utc("2024-01-14 14:00")]))
    assert out["runs"] == 3 and out["late"] == 1


def test_a_report_goes_on_its_nearest_hour_and_the_later_of_two_is_kept():
    reports = pd.DataFrame({"station": "NYC", "valid": ["2024-06-30 23:51", "2024-07-01 00:51", "2024-07-01 01:10", "2024-07-01 02:51"],
                            "tmpc": [20.0, 21.0, 22.0, np.nan], "dwpc": [10.0, 10.0, 11.0, 12.0]})
    out = h.hourly(reports)
    assert out["valid_time"].tolist() == [utc("2024-07-01 00:00"), utc("2024-07-01 01:00"), utc("2024-07-01 03:00")]
    assert out["tmpc"].iloc[1] == 22 and (out["station"] == "KNYC").all() and out["available_at"].isna().all()
    gaps = h.missing_hours(out, {2024: (utc("2024-07-01 00:00"), utc("2024-07-01 03:00"))}).set_index("station")
    assert gaps.loc["KNYC", ["hours", "no report", "no tmpc"]].tolist() == [4, 1, 2] and gaps.loc["KJFK", "no report"] == 4


def test_nyiso_weather_keeps_the_city_stations_the_file_date_and_the_time_inside_the_zip():
    text = ('"Forecast Date","Vintage Date","Vintage","Station ID","Max Temp","Min Temp","Max Wet Bulb","Min Wet Bulb",   \n'
            '07/02/2019,07/03/2019,Forecast,JFK,212,32,212,32   \n07/02/2019,07/01/2019,Actual,ALB,50,40,45,35   \n')
    body = io.BytesIO()
    with zipfile.ZipFile(body, "w") as z:
        z.writestr(zipfile.ZipInfo("20190702lfweather.csv", (2019, 7, 2, 8, 0, 4)), text)
    out = h.parse_weather(body.getvalue())
    assert len(out) == 1
    assert out.iloc[0][["site", "kind", "tmax", "tmin"]].tolist() == ["JFK", "forecast", 100, 0]
    assert (out["date"].iloc[0], out["file_date"].iloc[0], out["posted"].iloc[0]) == (
        pd.Timestamp("2019-07-03"), pd.Timestamp("2019-07-02"), pd.Timestamp("2019-07-02 08:00:04"))
    assert h.eastern(out["posted"]).iloc[0] == utc("2019-07-02 12:00:04")


def test_an_error_text_is_not_kept():
    assert not h.good(b"Too many requests from your IP address, slow down.", {"suffix": ".csv"})
    assert h.good(b"runtime,ftime,model", {"suffix": ".csv"}) and h.good(b"PK\x03\x04", {"suffix": ".zip"})
