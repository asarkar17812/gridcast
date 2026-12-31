import importlib.util
import json
import runpy
import sys
from pathlib import Path

import pandas as pd
import pytest
import requests

from gridcast.ingestion import bronze, nyiso, weather

RUN_01Z = pd.Timestamp("2026-01-14 01:00", tz="UTC")
RUN_19Z, RUN_13Z = RUN_01Z - pd.Timedelta(hours=6), RUN_01Z - pd.Timedelta(hours=12)
DAY = pd.DatetimeIndex(["2026-01-15"])
AFTER_DECISION = pd.Timestamp("2026-01-14 15:01", tz="UTC")  # 10:01 Eastern on D-1


def _ecmwf_row(tmp_path, monkeypatch, run="20260607", hours=72, **overrides):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    times = pd.date_range(run, periods=hours, freq="h").strftime("%Y-%m-%dT%H:%M").tolist()
    body = {
        "utc_offset_seconds": 0,
        "hourly_units": {"wind_speed_10m": "m/s"},
        "hourly": {"time": times, **{v: list(range(hours)) for v in weather.VARIABLES}},
        **overrides,
    }
    (tmp_path / "run.json").write_text(json.dumps(body), encoding="utf-8")
    return {"key": f"ecmwf_ifs/{run}00", "path": "run.json", "sha256": "a" * 64}


def _native(run, first_lead=5, periods=23, value=0.0):
    run = pd.to_datetime(run, utc=True)
    valid = pd.date_range(run + pd.Timedelta(hours=first_lead), periods=periods, freq="3h")
    return pd.DataFrame(
        {
            "run": run,
            "valid_time": valid,
            "temperature_2m": [value + i for i in range(periods)],
            "dew_point_2m": 0.0,
            "wind_speed_10m": 0.0,
            "cloud_cover": 0.0,
            "sha": "b" * 64,
        }
    )


def _decision(day):
    return (pd.Timestamp(day) - pd.Timedelta(hours=14)).tz_localize("America/New_York").tz_convert("UTC")


def _three_bulletins():
    return pd.concat([_native(RUN_13Z, value=300), _native(RUN_19Z, value=200), _native(RUN_01Z, value=100)])


def _empty_bronze(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(bronze, "BRONZE", tmp_path / "data" / "bronze")
    (tmp_path / "data" / "bronze" / "weather").mkdir(parents=True)


def _response(status, body=b"", last_modified=None):
    r = requests.Response()
    r.status_code, r._content, r.url = status, body, "https://example.test/"
    if last_modified is not None:
        r.headers["Last-Modified"] = last_modified.strftime("%a, %d %b %Y %H:%M:%S GMT")
    return r


@pytest.mark.parametrize(
    "day, hours, first",
    [("2026-06-08", 24, 4), ("2026-01-15", 24, 5), ("2026-03-08", 23, 5), ("2026-11-01", 25, 4)],
)
def test_local_day_has_the_right_utc_hours(day, hours, first):
    index = weather.local_day_hours(day)
    assert len(index) == hours
    assert index[0] == pd.Timestamp(day, tz="UTC") + pd.Timedelta(hours=first)


def test_ecmwf_run_yields_the_next_local_day_with_its_own_lead(tmp_path, monkeypatch):
    out = weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch))
    assert out["local_day"].unique().tolist() == [pd.Timestamp("2026-06-08")]
    assert out["lead_hours"].tolist() == list(range(28, 52))
    # the synthetic value equals the hour index within the run, i.e. the lead
    assert out["temperature_2m"].tolist() == out["lead_hours"].tolist()
    assert not out["hindcast"].any()


def test_every_row_is_available_before_the_decision_in_both_offsets(tmp_path, monkeypatch):
    for run in ("20260607", "20260114"):
        out = weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch, run=run))
        assert (out["available_at"] <= _decision(out["local_day"].iloc[0])).all()
        assert (out["available_at"] > out["run_time"]).all()


def test_runs_before_cycle_49r1_went_live_are_marked_as_hindcasts(tmp_path, monkeypatch):
    before = weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch, run="20241112"))
    after = weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch, run="20241113"))
    assert before["hindcast"].all() and not after["hindcast"].any()


def test_unexpected_units_are_rejected(tmp_path, monkeypatch):
    row = _ecmwf_row(tmp_path, monkeypatch, hourly_units={"wind_speed_10m": "km/h"})
    with pytest.raises(ValueError, match="units"):
        weather.parse_ecmwf_run(row)


def test_nbm_interpolates_within_one_run_and_flags_it():
    out = weather.nbm_day_ahead(_native("2026-01-14 01:00"), pd.DatetimeIndex(["2026-01-15"]))
    assert len(out) == 24 and out["temperature_2m"].notna().all()
    assert out["temperature_2m"].diff().dropna().round(9).eq(round(1 / 3, 9)).all()
    assert out.loc[~out["interpolated"], "valid_time"].dt.hour.mod(3).eq(0).all()
    assert out["interpolated"].sum() == 16
    assert out["shortwave_radiation"].isna().all()


def test_nbm_never_uses_a_bulletin_after_01_utc_and_falls_back_to_an_older_one():
    native = pd.concat(
        [
            _native("2026-01-13 19:00", value=100),
            _native("2026-01-14 07:00", value=500),
            _native("2026-01-15 01:00", value=900),
        ]
    )
    out = weather.nbm_day_ahead(native, pd.DatetimeIndex(["2026-01-15"]))
    assert out["run_time"].unique().tolist() == [pd.Timestamp("2026-01-13 19:00", tz="UTC")]
    assert out["temperature_2m"].between(100, 200).all()


def test_nbm_prefers_00_over_01_utc_only_when_it_is_the_newest():
    native = pd.concat([_native("2026-05-05 00:00"), _native("2026-05-05 01:00", value=50)])
    out = weather.nbm_day_ahead(native, pd.DatetimeIndex(["2026-05-06"]))
    assert out["run_time"].iloc[0] == pd.Timestamp("2026-05-05 01:00", tz="UTC")


def test_station_reports_are_assigned_to_the_next_full_hour(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    (tmp_path / "s.csv").write_text(
        "station,valid,tmpc\nNYC,2026-01-01 00:51,1.5\nNYC,2026-01-01 01:51,\nNYC,2026-01-01 02:51,3.0\n"
    )
    out = weather.parse_station({"path": "s.csv"})
    assert out.to_dict() == {pd.Timestamp("2026-01-01 01:00", tz="UTC"): 1.5, pd.Timestamp("2026-01-01 03:00", tz="UTC"): 3.0}


# --- available_at ---------------------------------------------------------------


def test_hindcasts_have_no_available_at_so_the_decision_filter_drops_them(tmp_path, monkeypatch):
    hindcast = weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch, run="20241112"))
    issued = weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch, run="20241113"))
    both = pd.concat([hindcast, issued], ignore_index=True)
    assert both["available_at"].dtype == "datetime64[ns, UTC]"
    usable = both[both["available_at"] <= weather.decision_time(pd.DatetimeIndex(both["local_day"]))]
    assert hindcast["available_at"].isna().all()
    assert usable["run_time"].unique().tolist() == [pd.Timestamp("2024-11-13", tz="UTC")]


@pytest.mark.parametrize("day", ["2026-01-15", "2026-03-08", "2026-03-09", "2026-06-08", "2026-11-01", "2026-11-02"])
def test_nbm_rows_are_available_before_the_decision_and_use_the_01_utc_bulletin(day):
    day = pd.Timestamp(day)
    bulletins = pd.date_range(day - pd.Timedelta(hours=47), day + pd.Timedelta(hours=19), freq="6h")
    out = weather.nbm_day_ahead(pd.concat([_native(r) for r in bulletins]), pd.DatetimeIndex([day]))
    assert (out["available_at"] <= _decision(day)).all() and (out["available_at"] > out["run_time"]).all()
    assert out["run_time"].unique().tolist() == [(day - pd.Timedelta(hours=23)).tz_localize("UTC")]


def test_nbm_available_at_is_the_upload_time_with_a_floor_and_a_default():
    hours = {k: (weather.nbm_available_at(RUN_01Z, u) - RUN_01Z) / pd.Timedelta(hours=1) for k, u in {
        "early": {RUN_01Z: RUN_01Z + pd.Timedelta(hours=1)},
        "late": {RUN_01Z: RUN_01Z + pd.Timedelta(hours=9)},
        "not in the bucket": {RUN_01Z: pd.NaT},
        "never looked up": {},
    }.items()}
    assert hours == {"early": 2, "late": 9, "not in the bucket": 6, "never looked up": 6}


def test_late_nbm_bulletin_is_replaced_by_the_newest_older_one_that_was_in_time():
    late = {RUN_01Z: AFTER_DECISION, RUN_19Z: AFTER_DECISION}
    out = weather.nbm_day_ahead(_three_bulletins(), DAY, late)
    assert out["run_time"].unique().tolist() == [RUN_13Z]
    assert out["temperature_2m"].between(300, 400).all()
    assert (out["available_at"] <= _decision(DAY[0])).all()
    in_time = {RUN_01Z: AFTER_DECISION - pd.Timedelta(minutes=1)}
    assert weather.nbm_day_ahead(_three_bulletins(), DAY, in_time)["run_time"].iloc[0] == RUN_01Z


def test_late_nbm_bulletin_without_an_older_one_stays_and_shows_it_was_late():
    out = weather.nbm_day_ahead(_native(RUN_01Z), DAY, {RUN_01Z: AFTER_DECISION})
    assert len(out) == 24 and (out["available_at"] == AFTER_DECISION).all()


def test_report_counts_the_hours_not_available_at_the_decision(tmp_path, monkeypatch, capsys):
    path = Path(__file__).resolve().parents[1] / "scripts" / "backfill_weather.py"
    spec = importlib.util.spec_from_file_location("backfill_weather", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    forecast = pd.concat([
        weather.nbm_day_ahead(_native(RUN_01Z), DAY, {RUN_01Z: AFTER_DECISION}),
        weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch, run="20241112")),
        weather.parse_ecmwf_run(_ecmwf_row(tmp_path, monkeypatch, run="20241113")),
    ])
    observed = pd.DataFrame({"valid_time": forecast["valid_time"], "station_temperature_2m": 0.0, "temperature_2m": 0.0})
    script.report(forecast, observed, [], [RUN_01Z])
    lines = capsys.readouterr().out.splitlines()
    assert any("['2026-01-14 01Z']" in line for line in lines)
    counts = {line.split(":")[0]: line.split(", ")[1] for line in lines if "not available at" in line}
    assert counts == {
        "nbm": "24 not available at the decision",
        "ecmwf_ifs hindcast": "24 not available at the decision",
        "ecmwf_ifs": "0 not available at the decision",
    }


def test_lead_table_leaves_hindcasts_out(tmp_path, monkeypatch):
    rows = {}
    for run in ("20241112", "20241113"):
        row = _ecmwf_row(tmp_path, monkeypatch, run=run)
        rows[row["key"]] = {**row, "path": f"{run}.json"}
        (tmp_path / "run.json").rename(tmp_path / f"{run}.json")
    monkeypatch.setattr(weather, "_have", lambda: rows)
    monkeypatch.setattr(weather, "load_nbm", lambda start, end: _native(RUN_01Z))
    leads = weather.load_all_leads("2024-11-13", "2024-11-14")
    assert leads.loc[leads["source"] == "ecmwf_ifs", "run"].unique().tolist() == [pd.Timestamp("2024-11-13", tz="UTC")]


# --- download -------------------------------------------------------------------


def _fake_bucket(monkeypatch, uploads):
    """HEAD answers from ``uploads``; anything not in it is a 404. Returns the list of URLs asked for."""
    asked = []

    def head(self, url, **kwargs):
        asked.append(url)
        run = pd.to_datetime(url.split("blend.")[1][:11], format="%Y%m%d/%H", utc=True)
        return _response(200, last_modified=uploads[run]) if run in uploads else _response(404)

    monkeypatch.setattr(requests.Session, "head", head)
    return asked


def test_upload_times_are_looked_up_once_and_further_back_when_a_bulletin_was_late(tmp_path, monkeypatch):
    _empty_bronze(tmp_path, monkeypatch)
    monkeypatch.setattr(weather, "load_nbm", lambda start, end: _three_bulletins())
    uploads = {RUN_01Z: AFTER_DECISION, RUN_19Z: AFTER_DECISION}  # 13 UTC is not in the bucket
    asked = _fake_bucket(monkeypatch, uploads)
    for _ in range(2):
        assert weather.fetch_nbm_uploads("2026-01-15", "2026-01-15") == [RUN_01Z]
        assert [url.split("/", 3)[3] for url in asked] == [
            "blend.20260114/01/text/blend_nbstx.t01z",
            "blend.20260113/19/text/blend_nbstx.t19z",
            "blend.20260113/13/text/blend_nbstx.t13z",
        ]
    stored = weather.read_nbm_uploads()
    assert {r: t for r, t in stored.items() if pd.notna(t)} == uploads and set(stored) == {RUN_01Z, RUN_19Z, RUN_13Z}


def test_recent_bulletin_missing_from_the_bucket_is_asked_for_again(tmp_path, monkeypatch):
    _empty_bronze(tmp_path, monkeypatch)
    today = pd.Timestamp.now("UTC").tz_localize(None).normalize()
    monkeypatch.setattr(weather, "load_nbm", lambda start, end: _native(today - pd.Timedelta(hours=23)))
    asked = _fake_bucket(monkeypatch, {})
    for expected in (1, 2):
        weather.fetch_nbm_uploads(today, today)
        assert len(asked) == expected


@pytest.mark.parametrize(
    "retrieved_at, fetched_again",
    [
        ("2026-06-10T15:00:00+00:00", ["asos", "era5", "nbm", "nbm_kjfk", "nbm_klga"]),  # end date not over yet
        ("2026-06-14T15:00:00+00:00", ["era5"]),  # over, but ERA5 lags by about a week
        ("2026-07-01T00:00:00+00:00", []),
    ],
)
def test_yearly_file_fetched_too_early_is_fetched_again(tmp_path, monkeypatch, retrieved_at, fetched_again):
    _empty_bronze(tmp_path, monkeypatch)
    keys = [f"{name}/2026_to_20260611" for name in ("nbm", "nbm_klga", "nbm_kjfk", "asos", "era5")]
    rows = [{"key": k, "path": "old", "sha256": "0", "retrieved_at": retrieved_at} for k in keys]
    bronze.manifest_path("weather").write_text("".join(json.dumps(r) + "\n" for r in rows))
    monkeypatch.setattr(bronze, "get", lambda url, params=None: _response(200, b"complete"))
    weather.fetch_yearly("2026-01-01", "2026-06-10")
    new = [r["key"].split("/")[0] for r in bronze.read_manifest("weather")[5:]]
    assert sorted(new) == fetched_again


def test_unavailable_and_all_null_runs_are_missing_and_not_stored(tmp_path, monkeypatch):
    _empty_bronze(tmp_path, monkeypatch)

    def get(url, params):
        if params["run"].startswith("2026-06-07"):
            reason = b'{"error":true,"reason":"The requested model run is not available. Model: ecmwf_ifs, run: 2026-06-07T00:00Z"}'
            raise requests.HTTPError(response=_response(400, reason))
        value = None if params["run"].startswith("2026-06-08") else 1.0
        return _response(200, json.dumps({"hourly": {v: [value, None] for v in weather.VARIABLES}}).encode())

    monkeypatch.setattr(bronze, "get", get)
    for _ in range(2):  # still reported when run again from the cache
        missing = weather.fetch_ecmwf(pd.date_range("2026-06-08", "2026-06-10"))
        assert missing == [pd.Timestamp("2026-06-07"), pd.Timestamp("2026-06-08")]
    assert [r["key"] for r in bronze.read_manifest("weather")] == ["ecmwf_ifs/2026060900"]


def test_other_bad_requests_are_not_a_missing_run(tmp_path, monkeypatch):
    _empty_bronze(tmp_path, monkeypatch)

    def get(url, params):
        raise requests.HTTPError(response=_response(400, b'{"error":true,"reason":"Invalid value: bogus"}'))

    monkeypatch.setattr(bronze, "get", get)
    with pytest.raises(requests.HTTPError):
        weather.fetch_ecmwf(pd.DatetimeIndex(["2026-06-08"]))


# --- nulls inside a bulletin ------------------------------------------------------


def test_filling_a_single_null_value_is_flagged_as_interpolated():
    native = _native(RUN_01Z)
    noon = pd.Timestamp("2026-01-15 12:00", tz="UTC")
    native.loc[native["valid_time"] == noon, "cloud_cover"] = None
    out = weather.nbm_day_ahead(native, DAY).set_index("valid_time")
    assert out.loc[noon, "interpolated"]
    assert out.loc[noon, "temperature_2m"] == native.set_index("valid_time").loc[noon, "temperature_2m"]
    assert out["interpolated"].sum() == 17  # 16 hours between bulletin steps, plus this one


def test_the_deadline_is_ten_in_new_york_in_winter_and_in_summer():
    assert weather.decision_time(pd.Timestamp("2026-01-15")) == pd.Timestamp("2026-01-14 15:00", tz="UTC")
    assert weather.decision_time(pd.Timestamp("2026-07-15")) == pd.Timestamp("2026-07-14 14:00", tz="UTC")


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def test_the_load_model_gets_its_weather_even_when_open_meteo_refuses(tmp_path, monkeypatch):
    done = []
    monkeypatch.setattr(sys, "argv", ["backfill_weather.py"])
    for name in ("fetch_yearly", "fetch_nbm_uploads"):
        monkeypatch.setattr(weather, name, lambda *a, name=name: done.append(name))

    def refuse(days):
        raise requests.HTTPError("429")

    monkeypatch.setattr(weather, "fetch_ecmwf", refuse)
    with pytest.raises(requests.HTTPError):
        runpy.run_path(str(SCRIPTS / "backfill_weather.py"), run_name="__main__")
    assert done == ["fetch_yearly", "fetch_nbm_uploads"]


def test_the_load_inputs_are_not_built_without_the_upload_times(tmp_path, monkeypatch):
    """Without them every bulletin would count as in time, also a late one. That happened when a download broke off."""
    _empty_bronze(tmp_path, monkeypatch)
    for module, name in ((nyiso, "fetch_portal_range"), (weather, "fetch_yearly")):
        monkeypatch.setattr(module, name, lambda *a: pytest.fail("went on without the upload times"))
    with pytest.raises(SystemExit, match="Run scripts/backfill_weather.py first"):
        runpy.run_path(str(SCRIPTS / "build_load_inputs.py"), run_name="__main__")
