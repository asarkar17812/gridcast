import io
import zipfile

import pandas as pd
import pytest

from gridcast.ingestion import bronze, nyiso
from gridcast.timeutil import eastern_to_utc


def _month(tmp_path, monkeypatch, name, text):
    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, text)
    (tmp_path / "m.zip").write_bytes(buf.getvalue())
    return {"path": "m.zip", "sha256": "0" * 64}


def test_autumn_repeated_hour_maps_to_two_distinct_utc_hours(tmp_path, monkeypatch):
    text = "Time Stamp,Name,PTID,LBMP ($/MWHr)\n" + "".join(
        f"11/05/2023 {h},N.Y.C.,61761,{p}\n" for h, p in [("00:00", 1), ("01:00", 2), ("01:00", 3), ("02:00", 4)]
    )
    row = _month(tmp_path, monkeypatch, "20231105damlbmp_zone.csv", text)
    out = nyiso.parse_month("dam_lbmp", row)
    assert out["valid_time"].dt.strftime("%H").tolist() == ["04", "05", "06", "07"]
    assert out["value"].tolist() == [1, 2, 3, 4]


def test_explicit_zone_label_agrees_with_order_rule(tmp_path, monkeypatch):
    text = "Time Stamp,Time Zone,Name,PTID,Integrated Load\n" + "".join(
        f"11/05/2023 {h}:00,{z},N.Y.C.,61761,{v}\n"
        for h, z, v in [("00:00", "EDT", 1), ("01:00", "EDT", 2), ("01:00", "EST", 3), ("02:00", "EST", 4)]
    )
    row = _month(tmp_path, monkeypatch, "20231105palIntegrated.csv", text)
    out = nyiso.parse_month("load", row)
    by_order = eastern_to_utc(out["local_time"], out["occurrence"])
    assert out["valid_time"].tolist() == by_order.tolist()


def test_nonexistent_spring_hour_is_flagged_not_shifted():
    s = pd.Series(pd.to_datetime(["2023-03-12 01:00", "2023-03-12 02:00", "2023-03-12 03:00"]))
    out = eastern_to_utc(s, pd.Series([0, 0, 0]))
    assert out.isna().tolist() == [False, True, False]
    assert (out[2] - out[0]) == pd.Timedelta(hours=1)


def test_negative_prices_and_duplicates_survive_parsing(tmp_path, monkeypatch):
    text = "Time Stamp,Name,PTID,LBMP ($/MWHr)\n07/01/2024 05:00,N.Y.C.,61761,-12.5\n07/01/2024 05:00,N.Y.C.,61761,-12.5\n"
    row = _month(tmp_path, monkeypatch, "20240701rtlbmp_zone.csv", text)
    out = nyiso.parse_month("rt_lbmp", row)
    assert out["value"].tolist() == [-12.5, -12.5]
    assert out["occurrence"].tolist() == [0, 1]


@pytest.mark.parametrize("report", nyiso.REPORTS)
def test_month_url_shape(report):
    assert nyiso.month_url(report, "202301").startswith("https://mis.nyiso.com/public/csv/")


def test_missing_days_and_portal_file_parse_like_the_archive(tmp_path, monkeypatch):
    body = "Time Stamp,Name,PTID,LBMP ($/MWHr)\n07/01/2026 00:00,N.Y.C.,61761,50.5\n"
    legacy = nyiso.parse_month("rt_lbmp", _month(tmp_path, monkeypatch, "20260701rtlbmp_zone.csv", body))
    assert nyiso.missing_days(legacy, "2026-07", "2026-07")[0] == pd.Timestamp("2026-07-02")
    assert len(nyiso.missing_days(legacy, "2026-07", "2026-07")) == 30
    (tmp_path / "p.csv").write_text(body)
    row = {"path": "p.csv", "key": "portal/rt_lbmp/20260701", "sha256": "1" * 64, "last_modified": "Thu, 02 Jul 2026 04:02:23 GMT"}
    portal = nyiso.parse_month("rt_lbmp", row)
    same = ["zone", "ptid", "value", "occurrence", "file_date", "local_time", "valid_time"]
    pd.testing.assert_frame_equal(portal[same], legacy[same], check_dtype=False)
    assert portal["file_mtime"].iloc[0] == pd.Timestamp("2026-07-02 00:02:23")
    assert (portal["archive"].iloc[0], legacy["archive"].iloc[0]) == ("portal", "legacy")


def test_portal_file_from_an_unexpected_host_is_refused(monkeypatch):
    class Reply:
        def json(self):
            return [{"fileDate": "2026-07-01", "fileUrl": "https://example.com/x.csv"}]

    monkeypatch.setattr(bronze, "latest", lambda *a: None)
    monkeypatch.setattr(bronze, "get", lambda *a, **k: Reply())
    with pytest.raises(ValueError, match="unexpected file host"):
        nyiso.fetch_portal_day("rt_lbmp", pd.Timestamp("2026-07-01"))
