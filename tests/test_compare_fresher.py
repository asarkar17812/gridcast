"""The fresher-bulletin candidates made again: a forecast made again is the saved one, a candidate differs by its bulletin and
its weights, and two made-up years give a known answer."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import requests

from gridcast import evening, evening_run, fresher, live, today, today_run
from gridcast.ingestion import bronze, bulletin
from gridcast.load_score import LEVELS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_fresher as cf  # noqa: E402
import live_report  # noqa: E402
from test_compare_2027 import world, years  # noqa: E402, F401
from test_compare_evening import evenings  # noqa: E402, F401
from test_compare_today import PER_DAY, mornings  # noqa: E402, F401
from test_evening import DAY, FIRST, NEWER, evening_of  # noqa: E402, F401
from test_live import at  # noqa: E402
from test_today import morning_of  # noqa: E402, F401

ONE = pd.Timedelta(days=1)
TEXT = f"{DAY:%Y-%m-%d}"


def line_of(program, day=TEXT):
    return next(e for e in program.ledger() if e["day"] == day and "morning_inputs_sha256" in e)


def saved_levels(program, prefix):
    return pd.read_csv(program.file_of(TEXT), index_col=0, parse_dates=True)[cf.ct.names(prefix)].to_numpy()


def test_the_page_names_this_script_and_the_candidates_file():
    page = (Path(__file__).resolve().parents[1] / "docs" / "fresher_bulletin_2027.md").read_text(encoding="utf-8")
    assert live.sha(Path(cf.__file__).read_bytes().replace(b"\r\n", b"\n")) in page
    assert evening_run.checksums(tuple(cf.FILES)) == cf.FILES and all(v in page for v in cf.FILES.values()) and len(cf.FILES) == 9


# --- made again ---------------------------------------------------------------


def test_the_saved_forecasts_are_made_again_exactly(morning_of):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    out = cf.check()
    e, s = out["evening forecast"], out["same-day forecast"]
    assert e["days made again"] == 1 and s["days made again"] == 1 and e["days that differ by more than 0.01 MW"] == s["days that differ by more than 0.01 MW"] == []
    assert e["largest difference from the saved forecast, MW"] <= 0.005 and s["largest difference from the saved forecast, MW"] <= 0.005
    assert list(e["days with a file that cannot be read"]) == ["2027-01-11"] and s["days with a file that cannot be read"] == {}  # that evening's line was written by hand and names nothing
    moved = saved_levels(evening_run, "evening")[:, 3] - 5000
    assert np.abs(moved).min() > 1  # the saved forecast is not the forecast of 10:00, so the check is not empty
    assert np.abs(saved_levels(today_run, "today")[:, 3] - saved_levels(evening_run, "evening")[6:, 3]).min() > 1


def test_rain_snow_and_sun_are_made_again_as_well(evening_of, monkeypatch):  # noqa: F811
    monkeypatch.setattr(cf.rss, "WEIGHTS", dict.fromkeys(cf.rss.WEIGHTS, 0.2))  # the tests' evening has none; this one has
    evening_run.run(at("2027-01-11 21:10"))
    out = cf.check()["evening forecast"]
    assert out["days made again"] == 1 and out["largest difference from the saved forecast, MW"] <= 0.005
    monkeypatch.setattr(cf.rss, "WEIGHTS", dict.fromkeys(cf.rss.WEIGHTS, 0.0))
    assert cf.check()["evening forecast"]["days that differ by more than 0.01 MW"] == [TEXT]  # without them it is another forecast


def test_the_candidate_of_each_forecast_is_made_with_its_own_formula_and_bulletin(morning_of, monkeypatch):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    monkeypatch.setattr(cf, "forecast_peak", lambda day: 6000.0)  # the tests' file of 10:00 holds no forecast of NYISO's
    asked = []
    for which, program, again, formula in (("evening", evening_run, cf.evening_again, fresher.evening_forecast), ("same-day", today_run, cf.today_again, fresher.same_day_forecast)):
        entry = line_of(program)
        info, f, lost = cf.forecasts(which, [DAY], {DAY: (b"", entry)}, lambda run: asked.append(run))
        assert lost == {} and bool(info["own"].all()) and not info["fresh"].any()
        np.testing.assert_allclose(f[cf.CANDIDATE].to_numpy(), again(DAY, entry, None, formula).to_numpy())
        np.testing.assert_allclose(f[cf.FORECAST].to_numpy(), saved_levels(program, "evening" if which == "evening" else "today"))
        assert np.abs(f[cf.CANDIDATE].to_numpy() - f[cf.FORECAST].to_numpy()).max() > 0.5
    assert asked == [fresher.start(DAY - ONE, 21), fresher.start(DAY, 6)]  # 19:00 the evening before, and 04:00
    older = cf.station(NEWER)
    info, f, _ = cf.forecasts("same-day", [DAY], {DAY: (b"", line_of(today_run))}, lambda run: older.assign(temp=older["temp"] + 1.5))
    assert bool(info["fresh"].all())
    np.testing.assert_allclose(f[cf.CANDIDATE].to_numpy(), cf.today_again(DAY, line_of(today_run), older.assign(temp=older["temp"] + 1.5), fresher.same_day_forecast).to_numpy())


def test_a_day_whose_forecast_cannot_be_made_again_exactly_is_left_out(morning_of, monkeypatch):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    monkeypatch.setattr(today, "WEIGHTS", dict(today.WEIGHTS, today=0.5))  # the saved forecast was made with another model
    monkeypatch.setattr(cf, "forecast_peak", lambda day: 6000.0)
    info, _, lost = cf.forecasts("same-day", [DAY], {DAY: (b"", line_of(today_run))}, lambda run: None)
    assert len(info) == 0 and lost == {TEXT: "made again with its own bulletin and weights, the forecast is not the saved one"}


def test_a_bulletin_whose_text_cannot_be_read_does_not_count(monkeypatch):
    run = pd.Timestamp("2027-01-12 09:00", tz="UTC")
    monkeypatch.setattr(cf.fb, "stored", lambda: {run: {"run": run.isoformat(), "uploaded": run.isoformat(), "text": " KNYC    NBM  NBS GUIDANCE     1/12/2027  0900 UTC\n FHR  06 09\n"}})
    assert cf.bulletins()(run) is None


def test_the_factor_of_the_page(monkeypatch):
    from test_compare_2027 import weeks

    losses, day = weeks(51, **{cf.CANDIDATE: (0.03, 0.05)})
    named = losses.rename(columns={cf.c.AVERAGE: cf.FORECAST})
    said = cf.judge(named, day, 1, "evening forecast")
    assert said["test"]["statistic"] == pytest.approx(cf.c.statistic(named[cf.CANDIDATE].to_numpy(), named[cf.FORECAST].to_numpy(), 0.0, 1.3))
    assert said["answer"] == "better than the evening forecast: the fresher bulletin belongs in its next version" and said["open"] is False
    losses, day = weeks(51, **{cf.CANDIDATE: (0.01, 0.10)})
    named = losses.rename(columns={cf.c.AVERAGE: cf.FORECAST})
    assert cf.judge(named, day, 1, "evening forecast")["open"] is True and cf.judge(named, day, 2, "evening forecast")["answer"] == "not shown: the candidate is dropped"
    losses, day = weeks(51, **{cf.CANDIDATE: (-0.001, 0.05)})
    assert cf.judge(losses.rename(columns={cf.c.AVERAGE: cf.FORECAST}), day, 1, "evening forecast")["answer"] == "no gain: the candidate is dropped"


def test_with_the_forecasts_own_weights_a_candidate_differs_only_by_its_bulletin(morning_of, monkeypatch):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    monkeypatch.setattr(fresher, "EVENING", evening.WEIGHTS)
    monkeypatch.setattr(fresher, "SAME_DAY", today.WEIGHTS)
    e, s = line_of(evening_run), line_of(today_run)
    first, older = cf.station(FIRST), cf.station(NEWER)
    np.testing.assert_allclose(cf.evening_again(DAY, e, None, fresher.evening_forecast).to_numpy().round(2), saved_levels(evening_run, "evening"), atol=0.005)
    np.testing.assert_allclose(cf.today_again(DAY, s, None, fresher.same_day_forecast).to_numpy().round(2), saved_levels(today_run, "today"), atol=0.005)
    # the evening candidate with a fresher bulletin that says what the first one said: the weather news is gone, the rest stays
    same = cf.evening_again(DAY, e, first, fresher.evening_forecast).to_numpy()[:, 3]
    np.testing.assert_allclose(same - saved_levels(evening_run, "evening")[:, 3], 75 * 3 * evening.WEIGHTS["cold dry"], atol=0.01)  # the saved one had five degrees colder, held at three terms' worth
    # the same-day candidate with a fresher bulletin a degree and a half warmer than the older one: two terms' worth on a cold day
    warmer = cf.today_again(DAY, s, older.assign(temp=older["temp"] + 1.5), fresher.same_day_forecast).to_numpy()[:, 3]
    np.testing.assert_allclose(warmer - saved_levels(today_run, "today")[:, 3], 75 * 2 * today.WEIGHTS["cold dry"], atol=0.01)


def test_the_candidates_own_weights_give_another_forecast(morning_of):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    e, s = line_of(evening_run), line_of(today_run)
    assert np.abs(cf.evening_again(DAY, e, None, fresher.evening_forecast).to_numpy() - saved_levels(evening_run, "evening")).max() > 0.5
    made = cf.today_again(DAY, s, None, fresher.same_day_forecast)
    assert np.abs(made.to_numpy() - saved_levels(today_run, "today")).max() > 0.5 and list(made.index.tz_convert("America/New_York").hour) == list(range(6, 24))


def test_a_lost_file_is_named_and_not_made_up(morning_of):  # noqa: F811
    today_run.run(at("2027-01-12 06:10"))
    e, s = line_of(evening_run), line_of(today_run)
    next((evening_run.home() / "load").rglob("*.csv")).write_bytes(b"damaged")
    with pytest.raises(cf.Lost, match="no kept file"):
        cf.evening_again(DAY, e)
    assert "2027-01-12" in cf.check()["evening forecast"]["days with a file that cannot be read"]
    newer = next(p for p in (today_run.home() / "bulletin").rglob("*.txt"))
    newer.unlink()  # the same-day run's own newer bulletin is gone
    with pytest.raises(cf.Lost):
        cf.today_again(DAY, s)
    cf.today_again(DAY, s, cf.station(NEWER), fresher.same_day_forecast)  # it does not matter when the fresher one counts
    with pytest.raises(cf.Lost, match="names no"):
        cf.evening_again(DAY, {"day": TEXT})


def test_without_its_own_bulletins_the_morning_takes_the_evenings_newer_one_as_the_older(morning_of, monkeypatch):  # noqa: F811
    monkeypatch.setattr(evening_run, "from_noaa", lambda run: None)  # the bulletin of 00 UTC never comes
    entry = today_run.run(at("2027-01-12 07:10"))
    assert "older_bulletin_sha256" not in entry and "newer_bulletin_sha256" not in entry
    assert cf.older_bulletin(DAY, entry) == NEWER  # the evening forecast's newer bulletin, of 18 UTC
    np.testing.assert_allclose(cf.today_again(DAY, entry).to_numpy().round(2), saved_levels(today_run, "today"), atol=0.005)  # the run had no weather news
    older = cf.station(NEWER)
    warmer = cf.today_again(DAY, entry, older.assign(temp=older["temp"] + 1.5), today.forecast).to_numpy()[:, 3]
    np.testing.assert_allclose(warmer - saved_levels(today_run, "today")[:, 3], 75 * 2 * today.WEIGHTS["cold dry"], atol=0.01)
    other = dict(entry, evening_forecast_sha256="another forecast")
    assert cf.older_bulletin(DAY, other) is None


# --- when the fresher bulletin counts -----------------------------------------


def test_text_and_upload_time_are_taken_together_as_first_saved_or_else_from_the_archive(tmp_path, monkeypatch):
    block = NEWER[NEWER.index(b" KNYC"):].decode("ascii")
    run, late, missing, unkept = (pd.Timestamp(t, tz="UTC") for t in ("2027-01-11 18:00", "2027-01-12 00:00", "2027-01-12 09:00", "2027-01-13 00:00"))
    row = lambda r, minutes: {"run": r.isoformat(), "uploaded": (r + pd.Timedelta(minutes=minutes)).isoformat(), "text": block}  # noqa: E731
    monkeypatch.setattr(cf.fb, "stored", lambda: {run: row(run, 40), late: row(late, 121), missing: {"run": missing.isoformat(), "missing": True}})
    asked = []
    monkeypatch.setattr(cf.fb, "fetch_one", lambda r: asked.append(r) or (row(r, 50) if r == unkept else {"run": r.isoformat(), "missing": True}))
    table = cf.bulletins()
    assert table(run).equals(cf.station(NEWER)) and table(late) is None and asked == []  # kept ones are not asked for again
    assert table(missing) is None and table(unkept) is not None and asked == [missing, unkept]

    def down(r):
        raise requests.ConnectionError("the archive cannot be asked")

    monkeypatch.setattr(cf.fb, "fetch_one", down)
    with pytest.raises(requests.ConnectionError):
        cf.bulletins()(unkept)


# --- two whole years, with candidates of a known gain --------------------------


@pytest.fixture
def both(world, mornings, monkeypatch):  # noqa: F811
    """Each candidate is its forecast moved 5 MW towards the load. The fresher bulletin counts on all days but those of March 2027."""
    for kept in (world / "data" / "audit").glob("fresher_*"):
        kept.unlink()
    for name in ("evening_2027.json", "today_2027.json"):
        (world / "data" / "audit" / name).write_text(json.dumps({"answer": "better: the forecast stays"}))
    load = live_report.actual_load(pd.Timestamp("2027-01-01"), pd.Timestamp("2028-12-31"))
    monkeypatch.setattr(cf.ct, "kept_load", lambda sha: load)
    monkeypatch.setattr(cf.ce, "kept_load", lambda sha: load)
    monkeypatch.setattr(cf.ce, "morning_miss", lambda x: 0.0)

    def again(program, prefix):
        def made(day, entry, fresh=None, formula=None):
            saved = pd.read_csv(program.file_of(f"{day:%Y-%m-%d}"), index_col=0, parse_dates=True)
            return (saved[cf.ct.names(prefix)] - (0 if formula is None else 5)).set_axis(LEVELS, axis=1)  # made again it is the saved one
        return made

    monkeypatch.setattr(cf, "evening_again", again(evening_run, "evening"))
    monkeypatch.setattr(cf, "today_again", again(today_run, "today"))
    monkeypatch.setattr(cf, "bulletins", lambda: lambda run: None if (run.year, run.month) == (2027, 3) else "a bulletin")
    monkeypatch.setattr(evening_run, "checksums", lambda files: dict(cf.FILES) if set(files) == set(cf.FILES) else {})
    return world


def test_a_whole_year_gives_the_known_answer_once(both, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2028-02-29 23:00"))
    with pytest.raises(SystemExit, match="Not before 01 March 2028"):
        cf.score(1)
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    with monkeypatch.context() as m:
        m.setattr(evening_run, "checksums", lambda files: dict(cf.FILES, **{"ingestion/bulletin.py": "another"}))
        with pytest.raises(SystemExit, match="not the ones named on their page"):
            cf.score(1)
    with monkeypatch.context() as m:
        m.setattr(live, "code_checksums", lambda which: {"load_score.py": "another"})
        with pytest.raises(SystemExit, match="not the frozen one"):
            cf.score(1)

    def full(*_):
        raise OSError("the disk is full")

    with monkeypatch.context() as m:
        m.setattr(cf.os, "replace", full)
        with pytest.raises(OSError, match="full"):
            cf.score(1)
    assert capsys.readouterr().out == "" and not (both / "data" / "audit" / "fresher_2027.json").exists()  # nothing is shown that is not on disk
    cf.score(1)
    kept = json.loads((both / "data" / "audit" / "fresher_2027.json").read_text())
    e, s = kept["evening"], kept["same-day"]
    for one, hours, without in ((e, 24, 32), (s, PER_DAY, 31)):  # the evening bulletin for 1 April starts on 31 March
        assert "belongs in its next version" in one["answer"] and one["test"]["weeks"] == 51 and one["open"] is False
        assert one["days"] == 357 and one["days on which the fresher bulletin counted"] == 357 - without and one["deciding nothing"]["hours"] == 357 * hours
        scores = one["deciding nothing"]["scores"]
        assert scores[cf.FORECAST]["mae"] - scores[cf.CANDIDATE]["mae"] == pytest.approx(5, abs=0.3)
        assert one["days left out because a file the candidate needs cannot be read"] == {} and one["deciding nothing"]["cut by case"]["9,000 MW or more"] is None
        assert one["deciding nothing"]["cut without the days on which the daily run had no newer bulletin of its own"] is None  # the made-up lines name none
    assert kept["open"] is False and set(kept["code"]) >= {"compare_fresher.py", "fresher_bulletin.py"}
    with pytest.raises(SystemExit, match="made only once"):
        cf.score(1)
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    with pytest.raises(SystemExit, match="ended at the first look"):
        cf.score(2)


def test_too_few_days_with_the_fresher_bulletin_give_no_answer(both, monkeypatch):
    monkeypatch.setattr(cf, "bulletins", lambda: lambda run: None if run.month in (3, 4, 5) else "a bulletin")
    made = cf.result(1, pd.Timestamp("2028-03-02"))
    assert made["evening"]["answer"] == "incomplete: 357 days in 2027 and 264 with the fresher bulletin, 300 and 270 are needed" and "test" not in made["evening"]
    assert made["same-day"]["answer"] == "incomplete: 357 days in 2027 and 265 with the fresher bulletin, 300 and 270 are needed" and made["open"] is False


def test_a_day_with_a_lost_file_is_left_out_and_named(both, monkeypatch):
    whole = cf.evening_again

    def again(day, entry, fresh=None, formula=None):
        if day == pd.Timestamp("2027-06-01"):
            raise cf.Lost("no kept file with checksum abc")
        return whole(day, entry, fresh, formula)

    monkeypatch.setattr(cf, "evening_again", again)
    made = cf.result(1, pd.Timestamp("2028-03-02"))
    assert made["evening"]["days"] == 356 and list(made["evening"]["days left out because a file the candidate needs cannot be read"]) == ["2027-06-01"] and made["same-day"]["days"] == 357


def test_only_a_candidate_left_open_is_read_again(both, monkeypatch):
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    first = {"open": True, "evening": {"open": True}, "same-day": {"open": False}}
    (both / "data" / "audit" / "fresher_2027.json").write_text(json.dumps(first))
    cf.score(2)
    kept = json.loads((both / "data" / "audit" / "fresher_2028.json").read_text())
    assert "same-day" not in kept and kept["evening"]["test"]["weeks"] == 104 and kept["evening"]["days"] == 728 and "first_years_share" in kept["evening"]["test"]
    closed = {"answer": "not shown: the evening forecast was dropped or stopped before December 2028, so there is no second look", "open": False}
    (both / "data" / "audit" / "fresher_2028.json").unlink()
    (both / "data" / "audit" / "evening_2027.json").write_text(json.dumps({"answer": "no gain: the evening forecast is dropped"}))
    cf.score(2)
    assert json.loads((both / "data" / "audit" / "fresher_2028.json").read_text())["evening"] == closed
    (both / "data" / "audit" / "evening_2027.json").write_text(json.dumps({"answer": "better: the forecast stays"}))
    whole = evening_run.ledger()
    with monkeypatch.context() as m:
        m.setattr(evening_run, "ledger", lambda: [e for e in whole if e["day"] <= "2028-11-30"])  # it stopped in November
        assert cf.result(2, pd.Timestamp("2029-03-02"), first)["evening"] == closed
    (both / "data" / "audit" / "evening_2027.json").unlink()  # its own first look was never made: that is not "dropped"
    with pytest.raises(SystemExit, match="has not been made"):
        cf.result(2, pd.Timestamp("2029-03-02"), first)


def test_no_result_while_githubs_lists_cannot_be_read(both, monkeypatch, capsys):
    table = live_report.check()
    unasked = table.copy()
    unasked.attrs = dict(table.attrs, github="GitHub could not be asked")
    monkeypatch.setattr(live_report, "check", lambda: unasked)
    with pytest.raises(SystemExit, match="cannot be read in full. Try again later"):
        cf.result(1, pd.Timestamp("2028-03-30"))
    with pytest.raises(SystemExit, match="cannot be read in full"):
        cf.interim(pd.Timestamp("2027-05-01"))
    assert capsys.readouterr().out == ""  # the interim look shows nothing either
    assert cf.result(1, pd.Timestamp("2028-03-31"))["evening"]["days"] == 357  # after thirty days the lists saved here decide


def test_the_interim_look_decides_and_keeps_nothing(both, capsys):
    with pytest.raises(SystemExit, match="Not before 01 May 2027"):
        cf.interim(pd.Timestamp("2027-04-30"))
    cf.interim(pd.Timestamp("2027-05-01"))
    shown = capsys.readouterr().out
    assert shown.count("INTERIM, 01 January to 30 April 2027") == 2 and "it decides nothing" in shown and '"answer"' not in shown and '"test"' not in shown
    assert shown.count('"days": 120') == 2 and '"days on which the fresher bulletin counted": 88' in shown and '"days on which the fresher bulletin counted": 89' in shown
    assert not list((both / "data" / "audit").glob("fresher_*"))
