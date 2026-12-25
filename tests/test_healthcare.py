import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import requests

from gridcast.ingestion import bronze, healthcare as hc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_healthcare as audit  # noqa: E402


def _row(day, pfi, total, occupied, county="KINGS", icu=(4, 2)):
    record = {"as_of_date": f"{day}T00:00:00.000", "facility_pfi": pfi, "facility_name": "H", "facility_county": county}
    if total is None:  # a silent feed: totals absent, available and ICU filled with zero
        return record | {"total_staffed_acute_care_2": "0.0", "total_staffed_icu_beds": "0.0", "total_staffed_icu_beds_1": "0.0", "total_staffed_icu_beds_2": "0.0"}
    return record | {
        "total_staffed_acute_care": str(total),
        "total_staffed_acute_care_1": str(occupied),
        "total_staffed_acute_care_2": str(total - occupied),
        "total_staffed_icu_beds": str(icu[0]),
        "total_staffed_icu_beds_1": str(icu[1]),
        "total_staffed_icu_beds_2": str(icu[0] - icu[1]),
    }


def test_null_duplicate_hides_a_missing_day_and_loses_to_the_reported_row():
    raw = pd.DataFrame(
        [_row("2026-01-01", "1", None, None), _row("2026-01-01", "1", 100, 90), _row("2026-01-03", "1", 100, 80), _row("2026-01-04", "1", 0, 0)]
    )
    silver = hc.clean_hcda(raw)
    assert len(silver) == 4 and silver["occurrence"].tolist() == [0, 1, 0, 0]
    days = hc.facility_days(silver)
    assert days["status"].tolist() == ["usable", "missing", "usable", "zero_beds"]
    assert days["acute_ratio"].round(2).tolist()[::2] == [0.9, 0.8]
    assert days["acute_ratio"].isna().tolist() == [False, True, False, True]


def test_silent_feed_does_not_become_an_empty_icu():
    days = hc.facility_days(hc.clean_hcda(pd.DataFrame([_row("2026-01-01", "1", 100, 90), _row("2026-01-02", "1", None, None)])))
    assert days["status"].tolist() == ["usable", "null"]
    assert days["icu_ratio"].isna().tolist() == [False, True]


def test_nyc_flag_follows_the_facility_when_its_county_label_changes():
    raw = pd.DataFrame([_row("2025-12-08", "001630", 9, 3, "NASSAU"), _row("2025-12-09", "001630", 9, 3, "QUEENS"), _row("2025-12-09", "2", 9, 3, "ERIE")])
    silver = hc.clean_hcda(raw)
    assert silver.groupby("facility_pfi")["nyc"].agg(["all", "any"]).loc["001630"].all()
    assert not silver.loc[silver["facility_pfi"] == "2", "nyc"].any()


def test_suffixes_mean_different_things_in_the_two_state_tables():
    assert hc.MEASURES["total_staffed_icu_beds_1"] == "icu_occupied"
    assert hc.HERDS_MEASURES["total_staffed_icu_beds_1"] == "icu_total"


def test_run_lengths_ignore_nulls():
    assert hc.run_lengths(pd.Series([5, 5, np.nan, np.nan, 5, 6, 6, 6])).tolist() == [2, 2, 0, 0, 1, 3, 3, 3]


def _response(body, url="u"):
    r = requests.Response()
    r.status_code, r.url, r._content_consumed = 200, url, True
    r._content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return r


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    monkeypatch.setattr(bronze, "BRONZE", tmp_path / "data" / "bronze")


def _serve(monkeypatch, stamps):
    table, calls = [{"id": i} for i in range(5)], []

    def get(url, params=None):
        calls.append(url)
        if "/api/views/" in url:
            return _response({"rowsUpdatedAt": stamps.pop(0)})
        assert params["$order"].endswith(",:id")
        return _response(table[params["$offset"]:params["$offset"] + params["$limit"]])

    monkeypatch.setattr(hc, "PAGE", 2)
    monkeypatch.setattr(bronze, "get", get)
    return calls


def test_paging_returns_every_row_once_and_is_cached(store, monkeypatch):
    calls = _serve(monkeypatch, [7, 7])
    assert hc.load_table(hc.fetch_table(("h", "abcd"), "id"))["id"].tolist() == [0, 1, 2, 3, 4]
    n = len(calls)
    assert len(hc.load_table(hc.fetch_table(("h", "abcd"), "id"))) == 5 and len(calls) == n


def test_download_is_rejected_if_the_source_changes_midway(store, monkeypatch):
    _serve(monkeypatch, [7, 8, 8, 8])
    with pytest.raises(RuntimeError):
        hc.fetch_table(("h", "abcd"), "id")
    assert len(hc.fetch_table(("h", "abcd"), "id")) == 3  # nothing half-finished was cached


def test_archive_keeps_only_new_york(store, monkeypatch):
    body = b'hospital_pk,state,address\n1,NY,"1 Main St, Floor 2"\n2,CA,x\n'
    monkeypatch.setattr(hc.requests, "get", lambda *a, **k: _response(body, hc.HHS_ARCHIVE))
    row = hc.fetch_hhs_archive_ny()
    kept = pd.read_csv(bronze.ROOT / row["path"], dtype=str)
    assert kept.to_dict("records") == [{"hospital_pk": "1", "state": "NY", "address": "1 Main St, Floor 2"}]


@pytest.mark.parametrize("h", audit.HORIZONS)
def test_features_use_nothing_after_the_origin(h):
    days = pd.date_range("2026-01-01", periods=60)
    ratio = pd.DataFrame({"a": np.random.default_rng(0).random(60)}, index=days)
    target = days[50]
    later = ratio.copy()
    later.loc[target - pd.Timedelta(days=h - 1):] = 99.0  # everything after the origin
    for name, before in audit.features(ratio, h).items():
        assert before.loc[target].equals(audit.features(later, h)[name].loc[target]), name


def test_forecasts_do_not_change_when_the_future_does():
    days = pd.date_range("2026-01-01", periods=120)
    ratio = pd.DataFrame(np.random.default_rng(1).normal(0.8, 0.05, (120, 3)), days, list("abc"))
    start, cut = pd.Timestamp("2026-04-01"), pd.Timestamp("2026-04-10")
    changed = ratio.copy()
    changed.loc[cut:] = 0.1
    a, b = (audit.forecasts(r, start) for r in (ratio, changed))
    a, b = (f[f["date"] < cut] for f in (a, b))
    pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True))


def test_exceedance_uses_residual_distribution():
    point = pd.DataFrame({"a": [0.85, 0.95]})
    residuals = pd.DataFrame({"a": [-0.1, 0.0, 0.06, 0.1]})
    assert audit.exceedance(point, residuals, 0.9)["a"].tolist() == [0.5, 0.75]


def test_weekend_silence_is_one_null_saturday_and_one_missing_sunday():
    raw = [_row("2025-09-12", "001286", 343, 293)] + 2 * [_row("2025-09-13", "001286", None, None)] + [_row("2025-09-15", "001286", 343, 294)]
    days = hc.facility_days(hc.clean_hcda(pd.DataFrame(raw)))
    assert dict(zip(days["date"].dt.day_name(), days["status"])) == {"Friday": "usable", "Saturday": "null", "Sunday": "missing", "Monday": "usable"}


def test_predecessor_starts_when_its_counts_are_filled():
    fields = list(hc.HERDS_MEASURES)
    raw = pd.DataFrame(
        [{"as_of_date": f"{day}T00:00:00.000", "facility_pfi": "1"} | dict(zip(fields, counts))
         for day, counts in [("2021-01-04", "0000"), ("2021-01-05", ("200", "150", "20", "15")), ("2021-05-19", ("210", "160", "21", "16"))]]
    )
    herds = hc.clean_herds(raw)
    assert [str(d.date()) for d in herds["date"]] == ["2021-01-05", "2021-05-19"]
    assert herds[["acute_occupied", "icu_occupied"]].iloc[0].tolist() == [150, 15]


def test_sentinel_id_is_not_counted_as_a_facility():
    silver = hc.clean_hcda(pd.DataFrame([_row("2026-06-11", "1", 100, 90), _row("2026-06-11", hc.SENTINEL_PFI, None, None, "NAN")]))
    found = audit.integrity(silver, hc.facility_days(silver))
    assert (found["rows"], found["facilities"], found["sentinel_rows"]) == (2, 1, 1)


def test_stale_mask_is_computed_per_series():
    # facility 1 has a stuck ICU count (with a silent day inside the run), facility 2 a stuck acute count
    rows = [_row(f"2026-01-{d:02d}", "1", *((None, None) if d == 4 else (100, 60 + d)), icu=(20, 18)) for d in range(1, 9)]
    rows += [_row(f"2026-01-{d:02d}", "2", 100, 70, icu=(20, d)) for d in range(1, 9)]
    days = hc.facility_days(hc.clean_hcda(pd.DataFrame(rows)))
    stuck = {unit: audit.stale(days, unit).groupby(days["facility_pfi"]).sum().to_dict() for unit in ("acute", "icu")}
    assert stuck == {"acute": {"1": 0, "2": 8}, "icu": {"1": 7, "2": 0}}
    acute, _ = audit.occupancy(days, "acute")
    icu, dropped = audit.occupancy(days, "icu")
    assert list(acute.columns) == ["1"] and list(icu.columns) == ["2"]
    assert dropped == {"reports": 7, "share": round(7 / 15, 4), "at_or_above_90pct": 7}


@pytest.fixture(scope="module")
def weekly_forecasts():
    """Six facilities with a strong weekday pattern plus noise: the same-weekday average is the simple method to beat."""
    days = pd.date_range("2026-01-01", periods=200)
    noise = np.random.default_rng(2).normal(0, 0.03, (200, 6))
    pattern = np.array([0.0, 0.05, 0.1, 0.05, 0.0, -0.1, -0.1])[days.dayofweek][:, None]
    return audit.forecasts(pd.DataFrame(0.85 + pattern + noise, days, list("abcdef")), pd.Timestamp("2026-05-01"))


def test_every_simple_method_is_scored_and_the_model_faces_the_best_one(weekly_forecasts):
    ratio = pd.DataFrame({"a": np.random.default_rng(0).random(60)}, pd.date_range("2026-01-01", periods=60))
    assert set(audit.SIMPLE) == set(audit.features(ratio, 1))  # nothing the model is given goes unscored
    for h, row in audit.score(weekly_forecasts).items():
        mae = {m: row[f"mae_pp_{m}"] for m in audit.SIMPLE}
        assert row["best_simple"] == min(mae, key=mae.get) == "weekday_4w"
        assert row["pooled_skill"] == pytest.approx(1 - row["mae_pp_pooled"] / mae["weekday_4w"], abs=1e-3)
        for event in ("event_0.90", "event_0.95"):
            brier = {m: row[event][f"brier_{m}"] for m in (*audit.SIMPLE, "climatology")}
            assert brier[row[event]["best_simple"]] == min(brier.values())


def test_printed_summary_names_the_best_simple_method(weekly_forecasts):
    text = audit.summary({"panel": {"by_horizon": audit.score(weekly_forecasts)}})
    ratio_lines = text.split("event_0.90")[0].splitlines()[2:-1]
    assert len(ratio_lines) == 7 and all("weekday_4w" in line for line in ratio_lines)


def test_facility_interval_shows_a_gain_that_rests_on_one_facility():
    grid = pd.MultiIndex.from_product([pd.date_range("2026-01-05", periods=70), range(10)], names=["date", "facility_pfi"]).to_frame(index=False)
    simple = np.where(grid["facility_pfi"] == 0, 10.0, 1.0)
    pooled = np.where(grid["facility_pfi"] == 0, 7.0, 1.1)  # better in one facility, slightly worse in the other nine
    found = audit.compare(pd.DataFrame({"persistence": simple, "pooled": pooled}), grid)
    assert found["pooled_skill"] > 0 and found["pooled_skill_95ci_weeks"][0] > 0
    assert found["pooled_skill_95ci_facilities"][0] < 0 < found["pooled_skill_95ci_facilities"][1]


def test_house_number_key_survives_spaces_around_the_hyphen():
    address = pd.Series(["270 - 05 76TH AVENUE", "270-05 76th Avenue", "196 -198 NORTH STREET", "5 - 7TH AVENUE", "123B Main St", "ONE HEALTHY WAY"])
    key = audit.street_key(address, pd.Series(["11040-1234"] * 6))
    assert key[:5].tolist() == ["27005|11040", "27005|11040", "196198|11040", "5|11040", "123|11040"] and pd.isna(key[5])


def test_address_bridge_flags_ambiguity_from_either_side():
    hospitals = pd.DataFrame({"hospital_pk": ["A", "B", "C", "D"], "address": ["1 Elm St", "1 ELM STREET", "2 Oak St", "3 Fir St"], "zip": "10001"})
    reference = pd.DataFrame({"pfi": ["1", "2", "3", "4"], "address1": ["1 Elm Street", "2 Oak Street", "2 Oak Street", "3 Fir Street"], "fac_zip": "10001"})
    bridge = audit.address_bridge(hospitals, reference)
    assert bridge.set_index(["hospital_pk", "pfi"])["ambiguous"].to_dict() == {
        ("A", "1"): True, ("B", "1"): True, ("C", "2"): True, ("C", "3"): True, ("D", "4"): False
    }
