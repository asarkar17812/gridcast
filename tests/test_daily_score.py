"""The daily score: what a line holds and what it must not hold, when it is written, and that it is written once."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import combined_run, evening_run, live, of_record
from gridcast.ingestion import bronze

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import daily_score as ds  # noqa: E402
import live_report  # noqa: E402
from test_compare_2027 import world, years  # noqa: E402, F401
from test_live import at  # noqa: E402

DAY = pd.Timedelta(days=1)


@pytest.fixture
def scored(world, monkeypatch):  # noqa: F811
    """The made-up year: the frozen model runs 60 MW high, the operator's forecast 110 and the stronger simple rule 90."""
    for old in (ds.home(), combined_run.home()):  # the made-up year is shared by the tests: what one wrote must not reach the next
        if old.exists():
            for path in sorted(old.rglob("*"), reverse=True):
                path.unlink() if path.is_file() else path.rmdir()
    (live.OUT / "combined_files.json").unlink(missing_ok=True)
    load = live_report.actual_load(pd.Timestamp("2026-12-31"), pd.Timestamp("2028-12-31"))
    asked = []

    def load_of(day, months=None):
        asked.append(day)
        hours = pd.date_range(day.tz_localize("America/New_York"), (day + DAY).tz_localize("America/New_York"), freq="h", inclusive="left").tz_convert("UTC")
        return load.reindex(hours).dropna(), f"file of {day:%Y-%m-%d}"

    monkeypatch.setattr(ds, "load_of", load_of)
    monkeypatch.setattr(of_record, "uploads", lambda: ({}, None))  # GitHub is not asked in a test: no combined forecast was uploaded
    return load, asked


def test_a_line_holds_the_days_three_means_and_the_means_so_far(scored):
    new, waiting = ds.run(at("2027-01-04 08:05"))
    assert [e["day"] for e in new] == ["2027-01-01", "2027-01-02", "2027-01-03"] and waiting is None
    first, last = new[0], new[-1]
    assert first["counts"] is True and first["hours"] == 24 and first["unfinished"] is True and first["previous_line_sha256"] is None
    miss = first["mean_miss_mw"]
    assert list(miss) == ["gridcast", "operator", "simple_rule", "frozen"] and 40 < miss["gridcast"] < 80
    assert miss["frozen"] == miss["gridcast"] and first["record"] == "frozen" and first["stand_in"] == "there is no combined forecast"  # no combined forecast was made in this year
    assert first["record_sha256"] == first["forecast_sha256"]
    assert miss["operator"] - miss["gridcast"] == pytest.approx(50, abs=0.02) and miss["simple_rule"] - miss["gridcast"] == pytest.approx(30, abs=0.02)
    assert first["so_far"] == {"days": 1, "hours": 24, "mean_miss_mw": miss}
    assert last["so_far"]["days"] == 3 and last["so_far"]["hours"] == 72
    for name in ds.NAMES:  # the means so far follow from the lines themselves
        assert last["so_far"]["mean_miss_mw"][name] == pytest.approx(np.mean([e["mean_miss_mw"][name] for e in new]), abs=0.011)
    written = bronze.read_jsonl(ds.ledger_path())
    assert [e for _, e in written] == new and written[1][1]["previous_line_sha256"] == live.sha(written[0][0])


def test_a_line_holds_no_forecast_no_load_and_no_hourly_figure(scored):
    ds.run(at("2027-01-03 08:05"))
    for line in ds.lines():
        assert set(line) == {"day", "counts", "hours", "mean_miss_mw", "record", "stand_in", "forecast_sha256", "record_sha256", "load_sha256", "so_far", "unfinished", "made_at", "score_code_sha256",
                             "previous_line_sha256"}
        numbers = [line["hours"], *line["mean_miss_mw"].values(), line["so_far"]["days"], line["so_far"]["hours"], *line["so_far"]["mean_miss_mw"].values()]
        assert len(numbers) == 11 and all(v < 1000 for v in line["mean_miss_mw"].values())  # misses, not loads of some 5,000 MW
    text = ds.ledger_path().read_text()
    assert "q50" not in text and "iso_forecast" not in text and "load\"" not in text


def test_it_is_written_once_and_only_for_days_of_the_test_that_have_ended(scored):
    assert ds.run(at("2026-12-31 08:05")) == ([], None) and ds.run(at("2027-01-01 23:59")) == ([], None)  # practice days get no line, and today has not ended
    new, _ = ds.run(at("2027-01-02 08:05"))
    assert [e["day"] for e in new] == ["2027-01-01"]
    before = ds.ledger_path().read_bytes()
    assert ds.run(at("2027-01-02 14:05")) == ([], None) and ds.ledger_path().read_bytes() == before
    new, _ = ds.run(at("2027-01-04 08:05"))
    assert [e["day"] for e in new] == ["2027-01-02", "2027-01-03"] and ds.ledger_path().read_bytes().startswith(before)
    late, _ = ds.run(at("2028-02-01 08:05"))
    assert late[-1]["day"] == "2027-12-31" and len(ds.lines()) == 365 and late[-1]["so_far"]["days"] == 365  # nothing for 2028


def test_a_day_waits_until_every_hour_is_out_and_holds_the_later_ones_back(scored, monkeypatch):
    load, _ = scored
    whole, gap = ds.load_of, slice(9, 15)

    def load_of(day, months=None):
        series, sha = whole(day)
        return (series.drop(series.index[gap]), sha) if day == pd.Timestamp("2027-01-02") else (series, sha)  # NYISO lacks six hours in the middle of that day

    monkeypatch.setattr(ds, "load_of", load_of)
    new, waiting = ds.run(at("2027-01-03 08:05"))
    assert [e["day"] for e in new] == ["2027-01-01"] and waiting == "2027-01-02: not every hour of the day is out yet"
    assert ds.run(at("2027-01-07 23:59")) == ([], "2027-01-02: not every hour of the day is out yet")  # also when the last hour is there
    new, waiting = ds.run(at("2027-01-08 08:05"))  # five days after the day ended, the hours that never came are left out
    assert [e["day"] for e in new][:2] == ["2027-01-02", "2027-01-03"] and new[0]["hours"] == 18 and waiting is None and len(new) == 6


def test_a_day_with_few_usable_hours_gets_no_means(scored, monkeypatch):
    whole = ds.load_of

    def load_of(day, months=None):
        series, sha = whole(day)
        return (series.iloc[:11], sha) if day == pd.Timestamp("2027-01-02") else (series, sha)

    monkeypatch.setattr(ds, "load_of", load_of)
    new, _ = ds.run(at("2027-01-09 08:05"))
    short = new[1]
    assert short["hours"] == 11 and short["mean_miss_mw"] is None and short["why"] == "fewer than 12 usable hours" and short["counts"] is True
    assert short["so_far"] == {"days": 2, "hours": 24, "mean_miss_mw": new[0]["mean_miss_mw"]}  # it counts as a day and adds no hours
    assert new[2]["so_far"]["days"] == 3 and new[2]["so_far"]["hours"] == 48


def test_when_nyiso_has_taken_the_days_file_away_the_months_file_is_read(tmp_path, monkeypatch):
    import io
    import zipfile

    import requests
    from test_evening import Reply
    from test_today import csv_for

    monkeypatch.setattr(bronze, "ROOT", tmp_path)
    day = pd.Timestamp("2027-01-05")
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as z:
        for d in pd.date_range("2027-01-04", "2027-01-06"):
            z.writestr(f"{d:%Y%m%d}palIntegrated.csv", csv_for(d, lambda h: 5000 + h + d.day))
    asked = []

    def gone(d):
        raise requests.HTTPError("404")

    monkeypatch.setattr(evening_run, "load_file", gone)
    monkeypatch.setattr(ds.bronze, "get", lambda url: asked.append(url) or Reply(packed.getvalue()))
    months = {}
    load, sha = ds.load_of(day, months)
    assert asked == ["https://mis.nyiso.com/public/csv/palIntegrated/20270101palIntegrated_csv.zip"] and len(load) == 24  # only that day's hours
    assert load[pd.Timestamp("2027-01-05 05:00", tz="UTC")] == 5005 and len(list((ds.home() / "load" / "20270105").glob("*.csv"))) == 1
    assert sha == live.sha(csv_for(day, lambda h: 5000 + h + day.day))  # the checksum is that of the day's own file, as if NYISO still had it
    assert len(ds.load_of(day - ds.DAY, months)[0]) == 24 and len(asked) == 1  # the month's file is asked for once in a run
    with pytest.raises(requests.RequestException, match="has no 20270108palIntegrated.csv"):
        ds.load_of(pd.Timestamp("2027-01-08"), months)
    with zipfile.ZipFile(packed, "a") as z:
        z.writestr("20270107palIntegrated.csv", b"")  # an empty file for another day costs this day nothing
    assert len(ds.load_of(day, {})[0]) == 24
    monkeypatch.setattr(ds.bronze, "get", lambda url: Reply(b"<html>not found</html>"))
    with pytest.raises(requests.RequestException, match="not a zip"):
        ds.load_of(day)


def test_load_that_can_never_be_read_is_named_after_thirty_days(scored, monkeypatch):
    import requests

    def down(day):
        raise requests.ConnectionError("NYISO does not answer")

    table = live_report.check()
    with pytest.raises(ds.NotYet, match="NYISO's load cannot be read"):
        ds.make(pd.Timestamp("2027-01-02"), table, at("2027-02-01 23:59")(), down)
    line = ds.make(pd.Timestamp("2027-01-02"), table, at("2027-02-02 00:00")(), down)
    assert line["counts"] is True and line["hours"] == 0 and line["mean_miss_mw"] is None and line["why"] == "NYISO's load for the day could not be read" and "load_sha256" not in line


def test_a_file_that_cannot_be_read_ends_after_thirty_days_too(scored):
    def unreadable(day):
        raise pd.errors.EmptyDataError("No columns to parse from file")

    table = live_report.check()
    with pytest.raises(ds.NotYet, match="EmptyDataError: No columns"):
        ds.make(pd.Timestamp("2027-01-02"), table, at("2027-01-20 08:05")(), unreadable)
    assert ds.make(pd.Timestamp("2027-01-02"), table, at("2027-02-02 08:05")(), unreadable)["why"] == "NYISO's load for the day could not be read"
    whole = ds.load_of

    def around(day):  # an unreadable file for the day before or after costs nothing
        if day != pd.Timestamp("2027-01-02"):
            raise pd.errors.EmptyDataError("No columns to parse from file")
        return whole(day)

    assert ds.make(pd.Timestamp("2027-01-02"), table, at("2027-01-03 08:05")(), around)["hours"] == 24


def test_an_upload_that_can_never_be_judged_ends_after_thirty_days(scored):
    table = live_report.check().copy()  # the report keeps its table, so the changes below are made to a copy
    table.attrs = dict(table.attrs)
    day = pd.Timestamp("2027-01-02")
    mine = (table["set"] == "main") & (table["day"] == day)
    assert mine.sum() == 1 and (table.loc[mine, "does not count"] == "").all()
    table.loc[mine, "does not count"] = live_report.UNKNOWN
    with pytest.raises(ds.NotYet, match="not known yet whether the day's forecast was on GitHub in time"):
        ds.make(day, table, at("2027-02-01 23:59")())
    assert ds.make(day, table, at("2027-02-02 00:00")()) == {"day": "2027-01-02", "counts": False, "why": live_report.UNKNOWN}
    table.loc[mine, "does not count"] = "made after the day began; " + live_report.UNKNOWN  # another reason settles it at once
    assert ds.make(day, table, at("2027-01-03 08:05")())["why"] == "made after the day began; " + live_report.UNKNOWN
    table.loc[mine, "does not count"] = ""
    table.attrs["github"] = "GitHub does not answer"  # trouble with GitHub as a whole is waited for without end
    with pytest.raises(ds.NotYet, match="GitHub's list of uploads cannot be read"):
        ds.make(day, table, at("2027-12-01 08:05")())


def test_a_day_with_every_hour_stuck_says_why_it_has_no_means(scored, monkeypatch):
    whole = ds.load_of

    def load_of(day, months=None):
        series, sha = whole(day)
        return series * 0 + 5000.0, sha

    monkeypatch.setattr(ds, "load_of", load_of)
    line = ds.make(pd.Timestamp("2027-01-02"), live_report.check(), at("2027-01-03 08:05")())
    assert line["hours"] == 0 and line["mean_miss_mw"] is None and line["why"] == "fewer than 12 usable hours"


def test_a_damaged_ledger_stops_everything(scored):
    ds.run(at("2027-01-04 08:05"))
    whole = ds.ledger_path().read_bytes()
    first, second, third = whole.splitlines()
    with ds.ledger_path().open("ab") as f:
        f.write(b'{"day": "2027-01-0')  # a line cut off while it was written is no line
    assert len(ds.lines()) == 3 and [e["day"] for e in ds.run(at("2027-01-05 08:05"))[0]] == ["2027-01-04"]
    for damaged in (b"\n".join([first, third]) + b"\n", b"\n".join([first, second.replace(b'"hours": 24', b'"hours": 23'), third]) + b"\n", b"\n".join([second, third]) + b"\n"):
        ds.ledger_path().write_bytes(damaged)
        with pytest.raises(ds.Damaged):
            ds.run(at("2027-01-06 08:05"))
        assert ds.ledger_path().read_bytes() == damaged  # nothing is added to it


def test_a_day_that_does_not_count_is_named_and_changes_no_mean(scored, monkeypatch):
    table = live_report.check()
    lost = table.assign(**{"does not count": table["does not count"].mask(table["day"] == "2027-01-02", "not on GitHub before the day began")})
    lost.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: lost)
    new, _ = ds.run(at("2027-01-04 08:05"))
    assert set(new[1]) == {"day", "counts", "why", "so_far", "unfinished", "made_at", "score_code_sha256", "previous_line_sha256"}
    assert new[1]["counts"] is False and new[1]["why"] == "not on GitHub before the day began" and new[1]["so_far"] == new[0]["so_far"]
    assert new[2]["so_far"]["days"] == 2 and new[2]["so_far"]["hours"] == 48
    without = table[table["day"] != "2027-01-03"]
    without.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: without)
    assert ds.make(pd.Timestamp("2027-01-03"), without, at("2027-01-04 08:05")()) == {"day": "2027-01-03", "counts": False, "why": "no forecast was saved"}


def test_while_github_cannot_say_whether_a_day_counts_nothing_is_written(scored, monkeypatch):
    table = live_report.check()
    unknown = table.assign(**{"does not count": table["does not count"].mask(table["day"] == "2027-01-01", live_report.UNKNOWN)})
    unknown.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: unknown)
    assert ds.run(at("2027-01-03 08:05")) == ([], "2027-01-01: it is not known yet whether the day's forecast was on GitHub in time")
    unasked = table.copy()
    unasked.attrs = dict(table.attrs, github="GitHub could not be asked")
    monkeypatch.setattr(live_report, "check", lambda: unasked)
    assert ds.run(at("2027-01-03 08:05")) == ([], "2027-01-01: GitHub's list of uploads cannot be read, so it is not known whether the day counts")
    assert not ds.ledger_path().exists()


def test_hours_without_a_value_or_with_a_stuck_meter_are_left_out_for_every_method(scored):
    hours = pd.date_range("2027-01-05 05:00", periods=24, freq="h", tz="UTC")
    forecast = pd.DataFrame({"model_q50": 5000.0, "iso_q50": 5001.0, "strong_rule_q50": 5002.0}, index=hours)
    load = pd.Series(4900.0 + np.arange(24.0), index=hours)
    load.iloc[3] = np.nan  # no value
    load.iloc[10:13] = 4950.0  # the same value three times: a stuck meter
    before = pd.Series([4899.0, 4900.0], index=hours[:2] - 2 * pd.Timedelta(hours=1))  # yesterday's last hour equals today's first: two alike are no stuck meter
    n, miss = ds.misses(forecast, pd.concat([before, load]))
    keep = np.r_[0:3, 4:10, 13:24]
    assert n == 20 and miss["gridcast"] == pytest.approx(np.abs(5000 - load.iloc[keep]).mean(), abs=0.006)
    assert miss["operator"] - miss["gridcast"] == pytest.approx(1, abs=0.011) and miss["simple_rule"] - miss["gridcast"] == pytest.approx(2, abs=0.011)
    assert miss["frozen"] == miss["gridcast"]  # without a forecast of record given, it is the frozen model's
    n, with_record = ds.misses(forecast, pd.concat([before, load]), pd.Series(5010.0, index=hours))
    assert with_record["gridcast"] - miss["gridcast"] == pytest.approx(10, abs=0.011) and {k: v for k, v in with_record.items() if k != "gridcast"} == {k: v for k, v in miss.items() if k != "gridcast"}
    with pytest.raises(ValueError, match="lacks an hour"):
        ds.misses(forecast, pd.concat([before, load]), pd.Series(5010.0, index=hours[:-1]))
    assert ds.misses(forecast, load * np.nan) == (0, None)


def test_a_trial_shows_the_line_without_its_figures(scored):
    line = ds.make(pd.Timestamp("2027-01-01"), live_report.check(), at("2027-01-02 08:05")())
    shown = ds.shape(line | {"so_far": ds.so_far([], line)})
    assert shown["mean_miss_mw"] == dict.fromkeys(ds.NAMES, "a number") and shown["so_far"]["mean_miss_mw"] == dict.fromkeys(ds.NAMES, "a number")
    assert shown["hours"] == 24 and shown["counts"] is True and not any(isinstance(v, float) for v in json.loads(json.dumps(shown)).values())
    assert not ds.ledger_path().exists()


def test_it_touches_nothing_of_the_forecasts_and_uploads_to_its_own_branch(scored, monkeypatch):
    folder = bronze.ROOT
    before = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and "data/score" not in p.relative_to(folder).as_posix()}
    sent = []
    monkeypatch.setattr(ds.evening_upload, "ledger", lambda **how: sent.append(how) or "uploaded")
    monkeypatch.setattr(ds.evening_upload, "keep", lambda **how: sent.append(how))
    monkeypatch.setattr(live, "now", at("2027-01-03 08:05"))
    assert ds.main(["--upload"]) == 0
    after = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and "data/score" not in p.relative_to(folder).as_posix()}
    assert after == before and len(ds.lines()) == 2
    assert sent[0]["branch"] == "score-record" and sent[0]["path"] == ds.ledger_path() and sent[1] == {"branch": "score-record", "place": ds.home()}
    assert "wrote 2027-01-01, wrote 2027-01-02" in (ds.home() / "run.log").read_text()


# --- the forecast of record -------------------------------------------------------


def combined_of(day: str, above: float, public_at: str | None) -> tuple[dict[bytes, str], None]:
    """A combined forecast of 10:00 for ``day`` that runs ``above`` MW over the frozen model's, and GitHub's time for its line."""
    frozen = pd.read_csv(live.file_of(day, "main"), index_col=0, parse_dates=True)
    table = pd.DataFrame({column: frozen[f"model_q{column[-2:]}"] + above for column in combined_run.COLUMNS}, index=frozen.index).rename_axis("valid_time_utc")
    path = combined_run.file_of(day, "10:00")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(table.round(2).to_csv(lineterminator="\n").encode())
    (live.OUT / "combined_files.json").write_text(json.dumps({"combined": {"combined.py": "fixed"}, "mix": {}}))
    before = bronze.read_jsonl(combined_run.ledger_path())
    bronze.append_jsonl(combined_run.ledger_path(), {"day": day, "made": "10:00", "made_at": f"{pd.Timestamp(day) - DAY:%Y-%m-%d}T10:21:00-05:00", "forecast_sha256": live.sha(path.read_bytes()),
                                                     "model_sha256": {"combined.py": "fixed"}, "previous_line_sha256": live.sha(before[-1][0]) if before else None})
    line = bronze.read_jsonl(combined_run.ledger_path())[-1][0]
    return ({line: public_at} if public_at else {}), None


def test_the_combined_forecast_is_scored_when_it_was_public_in_time_and_the_frozen_one_beside_it(scored, monkeypatch):
    seen = combined_of("2027-01-01", 25.0, "2026-12-31T15:25:00Z")  # public at 10:25 on the day before
    monkeypatch.setattr(of_record, "uploads", lambda: seen)
    (line,), _ = ds.run(at("2027-01-02 08:05"))
    miss = line["mean_miss_mw"]
    assert line["record"] == "combined" and "stand_in" not in line and miss["gridcast"] - miss["frozen"] == pytest.approx(25, abs=0.02)  # both run high, the combined one by 25 MW more
    assert line["record_sha256"] == live.sha(combined_run.file_of("2027-01-01", "10:00").read_bytes()) != line["forecast_sha256"]
    assert line["so_far"]["mean_miss_mw"] == miss and miss["operator"] - miss["frozen"] == pytest.approx(50, abs=0.02)  # the others are as they were


def test_a_combined_forecast_that_came_too_late_is_not_scored_and_the_line_says_why(scored, monkeypatch):
    seen = combined_of("2027-01-01", 25.0, "2027-01-01T05:00:00Z")  # midnight in New York: the day had begun
    monkeypatch.setattr(of_record, "uploads", lambda: seen)
    (line,), _ = ds.run(at("2027-01-02 08:05"))
    assert line["record"] == "frozen" and line["stand_in"] == "its line reached GitHub too late" and line["mean_miss_mw"]["gridcast"] == line["mean_miss_mw"]["frozen"]
    assert line["record_sha256"] == line["forecast_sha256"]


def test_while_it_is_not_known_which_forecast_was_of_record_the_line_waits_and_after_thirty_days_takes_the_frozen_one(scored, monkeypatch):
    combined_of("2027-01-01", 25.0, None)
    monkeypatch.setattr(of_record, "uploads", lambda: ({}, "GitHub's list of the pushes could not be read"))
    new, waiting = ds.run(at("2027-01-02 08:05"))
    assert new == [] and waiting == "2027-01-01: it is not known yet which forecast was the one of record (GitHub's list of the pushes could not be read)"
    assert ds.run(at("2027-01-31 23:59"))[0] == []  # thirty days after the day ended it is given up
    new, waiting = ds.run(at("2027-02-01 00:00"))
    assert len(new) == 1 and new[0]["record"] == "frozen" and new[0]["stand_in"] == "it stayed unknown for 30 days which forecast was the one of record" and new[0]["counts"] is True
    assert new[0]["mean_miss_mw"]["gridcast"] == new[0]["mean_miss_mw"]["frozen"] and new[0]["record_sha256"] == new[0]["forecast_sha256"]  # by the rule such a day has the frozen model's forecast
    assert waiting.startswith("2027-01-02: it is not known yet which forecast was the one of record")  # while GitHub cannot be asked, no later day is guessed either
    monkeypatch.setattr(of_record, "uploads", lambda: ({}, None))
    new, _ = ds.run(at("2027-02-01 08:05"))
    assert new[0]["day"] == "2027-01-02" and new[0]["record"] == "frozen" and new[0]["so_far"]["days"] == 2 and new[0]["so_far"]["hours"] == 48  # it has no combined forecast and goes on
