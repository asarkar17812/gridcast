"""A fresher bulletin: which one it is, when it counts, and that without one the terms are those of the earlier screens."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import all_cases  # noqa: E402
import fresher_bulletin as fb  # noqa: E402
import same_day as s  # noqa: E402
from gridcast import evening  # noqa: E402
from gridcast.ingestion import bulletin  # noqa: E402
from test_all_cases import runs_for, used  # noqa: E402
from test_evening import text_of  # noqa: E402
from test_four_ideas import world  # noqa: E402, F401

DAY = pd.Timestamp("2025-01-15")
utc = lambda text: pd.Timestamp(text, tz="UTC")  # noqa: E731


def test_the_fresher_bulletin_starts_two_hours_before_the_forecast():
    assert fb.made(pd.Timestamp("2027-01-11"), 21) - fb.AGE == utc("2027-01-12 00:00")  # 19:00 in winter
    assert fb.made(pd.Timestamp("2027-07-11"), 21) - fb.AGE == utc("2027-07-11 23:00")  # 19:00 in summer
    assert fb.made(pd.Timestamp("2027-01-12"), 6) - fb.AGE == utc("2027-01-12 09:00")
    assert fb.made(pd.Timestamp("2027-07-12"), 6) - fb.AGE == utc("2027-07-12 08:00")
    assert fb.made(pd.Timestamp("2027-03-14"), 6) - fb.AGE == utc("2027-03-14 08:00")  # the clocks went forward that night
    assert fb.made(pd.Timestamp("2027-11-07"), 6) - fb.AGE == utc("2027-11-07 09:00")  # and back


def test_two_bulletins_are_wanted_for_each_day_and_none_is_fetched_twice(tmp_path, monkeypatch):
    days = pd.date_range("2027-03-13", "2027-03-15")
    wanted = fb.wanted_for(days)
    assert wanted == [utc(t) for t in ("2027-03-13 00:00", "2027-03-13 09:00", "2027-03-14 00:00", "2027-03-14 08:00", "2027-03-14 23:00", "2027-03-15 08:00")]
    monkeypatch.setattr(fb, "STORE", tmp_path / "kept" / "nbs.jsonl")
    asked = []
    monkeypatch.setattr(fb, "fetch_one", lambda run: asked.append(run) or {"run": run.isoformat(), "uploaded": (run + pd.Timedelta(minutes=40)).isoformat(), "text": "x"})
    fb.fetch(days[:2])
    fb.fetch(days)
    assert sorted(asked) == wanted and len(asked) == len(set(asked)) and sorted(fb.stored()) == wanted


def test_what_was_saved_first_stays_and_a_missing_bulletin_is_asked_for_again(tmp_path, monkeypatch):
    days = pd.date_range("2027-01-12", "2027-01-12")
    first, second = fb.wanted_for(days)
    monkeypatch.setattr(fb, "STORE", tmp_path / "nbs.jsonl")
    replies = {first: {"run": first.isoformat(), "missing": True}, second: {"run": second.isoformat(), "uploaded": "2027-01-12T09:40:00+00:00", "text": "as first saved"}}
    asked = []
    monkeypatch.setattr(fb, "fetch_one", lambda run: asked.append(run) or replies[run])
    fb.fetch(days)
    replies = {first: {"run": first.isoformat(), "uploaded": "2027-01-12T00:45:00+00:00", "text": "there after all"}, second: {"run": second.isoformat(), "uploaded": "2027-01-13T20:00:00+00:00", "text": "uploaded again"}}
    fb.fetch(days)
    assert asked == [first, second, first]  # only the one that was missing is asked for again
    kept = fb.stored()
    assert kept[first]["text"] == "there after all" and (kept[second]["text"], kept[second]["uploaded"]) == ("as first saved", "2027-01-12T09:40:00+00:00")
    with fb.STORE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"run": second.isoformat(), "uploaded": "2027-01-13T20:00:00+00:00", "text": "uploaded again"}) + "\n" + '{"run": "2027-01-1')  # a later copy, and a line cut off
    assert fb.stored() == kept


def test_only_a_plain_not_found_means_that_the_archive_does_not_hold_a_bulletin(monkeypatch):
    import requests

    class Session:
        def __init__(self, status):
            self.status = status

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def head(self, *_, **__):
            reply = requests.Response()
            reply.status_code = self.status
            return reply

    run = utc("2027-01-12 09:00")
    monkeypatch.setattr(bulletin, "_session", lambda: Session(404))
    assert fb.fetch_one(run) == {"run": run.isoformat(), "missing": True}
    monkeypatch.setattr(bulletin, "_session", lambda: Session(403))  # a refusal says nothing about what the archive holds
    with __import__("pytest").raises(requests.HTTPError):
        fb.fetch_one(run)


def test_a_bulletin_counts_only_if_it_was_uploaded_within_two_hours():
    block = text_of("2027-01-12 09:00", 32).decode("ascii")
    block = block[block.index(" KNYC"):] if " KNYC" in block else block
    run = utc("2027-01-12 09:00")
    row = lambda uploaded: {"run": run.isoformat(), "uploaded": uploaded, "text": block}  # noqa: E731
    assert list(fb.counted({run: row("2027-01-12T11:00:00+00:00")})) == [run]
    assert fb.counted({run: row("2027-01-12T11:00:01+00:00")}) == {}
    assert fb.counted({run: {"run": run.isoformat(), "missing": True}}) == {}


def test_central_parks_block_is_read_as_the_whole_bulletin_is():
    text = text_of("2027-01-12 09:00", 32)
    whole = evening.station_weather(bulletin.parse(text))
    start = text.index(b"KNYC") - 1
    end = text.find(b"NBM", start + 20)
    end = len(text) if end < 0 else text.rfind(b"\n", 0, end) + 1
    pd.testing.assert_frame_equal(fb.read(text[start:end].decode("ascii")), whole)
    assert len(whole) > 5 and whole["temp"].notna().all()


def test_without_a_fresher_bulletin_the_terms_are_those_of_the_screens(world):  # noqa: F811
    x, base, _, _ = world
    runs = runs_for(x)
    pd.testing.assert_frame_equal(fb.evening_terms(x, runs, used(x), {}), all_cases.weather_terms(x, runs, used(x), 21))
    pd.testing.assert_frame_equal(fb.morning_terms(x, runs, {}), s.weather_terms(x, runs, 6))
    pd.testing.assert_frame_equal(fb.morning_terms(x, runs, {}, {}), s.weather_terms(x, runs, 6))


def test_at_ten_it_is_the_bulletin_of_eight_and_without_it_the_earlier_screens_terms(world):  # noqa: F811
    x, base, _, _ = world
    runs, day = runs_for(x), x["local_day"] == DAY
    assert fb.made(pd.Timestamp("2027-01-11"), fb.TEN) - fb.AGE == utc("2027-01-11 13:00") and fb.made(pd.Timestamp("2027-07-11"), fb.TEN) - fb.AGE == utc("2027-07-11 12:00")
    screened = all_cases.weather_terms(x, runs, used(x), fb.TEN)
    pd.testing.assert_frame_equal(fb.evening_terms(x, runs, used(x), {}, fb.TEN), screened)
    at, starts = fb.made(DAY - pd.Timedelta(days=1), fb.TEN), pd.DatetimeIndex(sorted(runs))
    now = runs[starts[starts.searchsorted(at - evening.OLD, side="right") - 1]]
    warmer = now.assign(temp=now["temp"] + 3.0)
    made = fb.evening_terms(x, runs, used(x), {at - fb.AGE: warmer}, fb.TEN)
    pd.testing.assert_frame_equal(made[~day], screened[~day])
    np.testing.assert_allclose((made["cold dry"] - screened["cold dry"])[day], 3 / 0.75 * evening.seasons(x)[1][day])
    pd.testing.assert_frame_equal(fb.evening_terms(x, runs, used(x), {fb.made(DAY - pd.Timedelta(days=1), 21) - fb.AGE: warmer}, fb.TEN), screened)  # the evening's bulletin is not looked at
    pd.testing.assert_frame_equal(fb.evening_terms(x, runs, used(x), {at - fb.AGE + pd.Timedelta(hours=1): warmer}, fb.TEN), screened)  # nor one that starts later


def test_a_fresher_bulletin_is_used_on_its_day_and_only_there(world):  # noqa: F811
    x, base, _, _ = world
    runs, day = runs_for(x), x["local_day"] == DAY
    starts = pd.DatetimeIndex(sorted(runs))
    for terms, at, screened in ((lambda fresh: fb.evening_terms(x, runs, used(x), fresh), fb.made(DAY - pd.Timedelta(days=1), 21), all_cases.weather_terms(x, runs, used(x), 21)),
                                (lambda fresh: fb.morning_terms(x, runs, fresh), fb.made(DAY, 6), s.weather_terms(x, runs, 6))):
        now = runs[starts[starts.searchsorted(at - evening.OLD, side="right") - 1]]  # the bulletin used now
        warmer = now.assign(temp=now["temp"] + 3.0, wet=now["wet"] + 3.0)
        made = terms({at - fb.AGE: warmer})
        pd.testing.assert_frame_equal(made[~day], screened[~day])
        np.testing.assert_allclose((made["cold dry"] - screened["cold dry"])[day], 3 / 0.75 * evening.seasons(x)[1][day])  # three degrees warmer, on a cold day
        assert (made["cold dry"] != screened["cold dry"])[day].all()
        pd.testing.assert_frame_equal(terms({at - fb.AGE + pd.Timedelta(hours=1): warmer}), screened)  # one that starts later is not looked at
        pd.testing.assert_frame_equal(terms({at - fb.AGE - pd.Timedelta(hours=1): warmer}), screened)  # nor is another hour's


def test_the_two_ways_to_tell_freshness_from_hours(world):  # noqa: F811
    x, base, _, _ = world
    runs, day = runs_for(x), x["local_day"] == DAY
    starts = pd.DatetimeIndex(sorted(runs))
    at = fb.made(DAY, 6)
    now = runs[starts[starts.searchsorted(at - evening.OLD, side="right") - 1]]
    late = now[now.index >= at + pd.Timedelta(hours=4)]  # a bulletin of 04:00 has no value before 10:00
    fresh = {at - fb.AGE: late.assign(temp=late["temp"] + 4.0)}
    cold, screened = evening.seasons(x)[1][day], s.weather_terms(x, runs, 6)
    # the day's mean again: four degrees warmer in the hours the fresher bulletin has, as now in the others
    whole = fb.morning_terms_otherwise(x, runs, fresh, "whole day")
    share = (whole["cold dry"] - screened["cold dry"])[day] / (4 / 0.75 * cold)
    assert 0.4 < share.iloc[0] < 0.9 and np.allclose(share, share.iloc[0])
    # the bulletin used now, cut to those hours: nothing is fresher, only the hours differ
    cut = fb.morning_terms_otherwise(x, runs, fresh, "same hours")
    assert not np.allclose(cut.loc[day, "cold dry"], screened.loc[day, "cold dry"])
    np.testing.assert_allclose(fb.morning_terms(x, runs, fresh).loc[day, "cold dry"] - cut.loc[day, "cold dry"], 4 / 0.75 * cold)
    for how in ("whole day", "same hours"):
        pd.testing.assert_frame_equal(fb.morning_terms_otherwise(x, runs, fresh, how)[~day], screened[~day])
        pd.testing.assert_frame_equal(fb.morning_terms_otherwise(x, runs, {}, how), screened)


def test_together_the_morning_is_compared_with_the_evenings_fresher_bulletin(world):  # noqa: F811
    x, base, _, _ = world
    runs, day = runs_for(x), x["local_day"] == DAY
    starts = pd.DatetimeIndex(sorted(runs))
    morning, before = fb.made(DAY, 6), fb.made(DAY - pd.Timedelta(days=1), 21)
    old = runs[starts[starts.searchsorted(before - evening.OLD, side="right") - 1]]
    fresh = {morning - fb.AGE: old.assign(temp=old["temp"] + 5.0), before - fb.AGE: old.assign(temp=old["temp"] + 2.0)}
    alone, together = fb.morning_terms(x, runs, fresh), fb.morning_terms(x, runs, fresh, fresh)
    cold = evening.seasons(x)[1][day]
    np.testing.assert_allclose(alone.loc[day, "cold dry"], 5 / 0.75 * cold)  # against the bulletin the evening forecast used as screened
    np.testing.assert_allclose(together.loc[day, "cold dry"], 3 / 0.75 * cold)  # against the bulletin of 19:00
