"""python -m pytest app/api      needs pytest; boto3 is replaced by a stand-in, so nothing is sent anywhere."""
import contextlib
import hashlib
import json
import re
import socket
import sys
import threading
import types
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from fnmatch import fnmatch
from http.server import ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import areas
import city
import kinds
import local
import publish
import real
import record
import service
import typical

NOON = datetime(2026, 12, 26, 17, tzinfo=timezone.utc)  # in New York


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """What this computer would ask the internet for is empty."""
    for name in ("read_city", "read_days", "read_others"):
        monkeypatch.setattr(local, name, lambda: b"")
    monkeypatch.setattr(local, "read_own", lambda file: b"")


def files(made_up):
    """What reads the made-up files, and this repository's for the others. A practice day has no score, unless one is made up."""
    return lambda name: ({service.PRACTICED: b""} | made_up)[name] if name in (service.PRACTICED, *made_up) else local.read(name)


def ledger(*days, late=()):
    """A ledger that fits together: one main line a day, made at 9:30 AM the day before, or a minute too late."""
    lines, before = [], None
    for day in days:
        made = service.midnight(day) + (timedelta(minutes=1) if day in late else -timedelta(hours=14.5))
        line = json.dumps({"day": day, "set": "main", "made_at": service.new_york(made).isoformat(), "forecast_sha256": "f" * 64, "previous_line_sha256": before})
        before = hashlib.sha256(line.encode()).hexdigest()
        lines.append(line.encode() + b"\n")
    return b"".join(lines)


def daily_scores(*lines):
    """The record that scripts/daily_score.py makes, from made-up misses: three numbers, or the reason why a day doesn't count."""
    out, before, scored = [], None, []
    for i, line in enumerate(lines):
        entry = {"day": f"{date(2027, 1, 1) + timedelta(days=i)}", "counts": not isinstance(line, str)}
        if isinstance(line, str):
            entry["why"] = line
        else:
            entry |= {"hours": 24 if line else 0, "mean_miss_mw": dict(zip(service.WHO, line)) if line else None}
            scored += [line] if line else []
        means = {who: round(sum(miss[k] for miss in scored) / len(scored), 2) for k, who in enumerate(service.WHO)} if scored else None
        entry |= {"so_far": {"days": sum(not isinstance(each, str) for each in lines[:i + 1]), "hours": 24 * len(scored), "mean_miss_mw": means}, "unfinished": True}
        out.append(json.dumps(entry | {"previous_line_sha256": before}).encode())
        before = hashlib.sha256(out[-1]).hexdigest()
    return b"".join(line + b"\n" for line in out)


def test_new_york_time_agrees_with_the_time_zone_tables():
    tables = ZoneInfo("America/New_York")
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for hour in range(3 * 366 * 24):
        at = start + timedelta(hours=hour)
        ours, theirs = service.new_york(at), at.astimezone(tables)
        assert (ours.replace(tzinfo=None), f"{ours:%Z}") == (theirs.replace(tzinfo=None), f"{theirs:%Z}")


@pytest.mark.parametrize("day, utc", [("2027-01-01", 5), ("2027-03-14", 5), ("2027-03-15", 4), ("2027-11-07", 4), ("2027-11-08", 5)])
def test_a_day_begins_at_midnight_in_new_york(day, utc):
    assert service.midnight(day) == datetime.fromisoformat(f"{day}T0{utc}:00:00+00:00")


def test_each_month_of_2026_has_real_days_with_what_happened():
    got = real.real(local.read)
    assert [[day["kind"] for day in month["days"]] for month in got["months"]] == [
        ["normal", "snowy"], ["normal", "snowy"], ["normal", "stormy"], *[["normal", "hot", "stormy"]] * 5, *[["normal", "stormy"]] * 3, []]
    past, scores = json.loads(local.read(service.PAST)), {day["day"]: day["mean_miss_mw"] for day in json.loads(local.read(service.TESTS))["days"]}
    for number, month in enumerate(got["months"], start=1):
        for day in month["days"]:
            assert day["date"] == past["picked"][str(number)][day["kind"]] and day["kind"] in ("normal", *past["days"][day["date"]]["kinds"])
            assert len(day["levels"]) == len(day["used"]) == len(day["sky"]) == 24 and all(low <= middle <= high for low, middle, high in day["levels"])
            assert day["levels"][day["peak"]][1] == max(middle for _, middle, _ in day["levels"])
            assert day["score"] == {who: round(miss) for who, miss in scores[day["date"]].items()} and day["made"].startswith("This forecast was made in December 2026, after the day was over")
            others = [day["score"][who] for who in ("operator", "simple_rule")]
            assert ("Gridcast was closer than the simple rule and" in day["words"]) == (day["score"]["gridcast"] < min(others))
    july = got["months"][6]["days"][1]
    assert july["verdict"] == "The yellow band held 21 of 24 hours, and the other 3 are circled. It aims for about 22. The biggest miss was 750 MW, at 4 PM." and july["busy"] == 75
    assert {name: kind["days"] for name, kind in got["kinds"].items()} == {"normal": 294, "hot": 12, "stormy": 18, "snowy": 10}


@pytest.mark.parametrize("gridcast, operator, simple_rule, words", [
    (80, 90, 85, "Gridcast was closer than the simple rule and the grid operator."), (90, 80, 95, "the grid operator was closer than Gridcast."),
    (90, 80, 85, "the simple rule and the grid operator were closer than Gridcast."), (90, 95, 90, "Gridcast and the simple rule were equally close."),
    (90, 90, 90, "all three were equally close.")])
def test_a_day_says_who_was_closest(gridcast, operator, simple_rule, words):
    assert real.closest({"gridcast": gridcast, "operator": operator, "simple_rule": simple_rule}) == f"On this day, {words}"


def practice(*days, hours=24):
    """The file of the practice days' scores, made up."""
    return json.dumps({"note": "", "days": [{"day": day, "hours": hours, "mean_miss_mw": {"gridcast": 80.4, "operator": 90, "simple_rule": 70}} for day in days]}).encode()


def test_a_practice_day_shows_when_it_was_saved_and_its_score_counts_for_nothing():
    listed, saved = published("2026-12-26", at=30)
    seen = {"2026-12-26": {"used": [5250] * 24, "high": 47, "precip": 0, "snow": 0, "kinds": [], "unknown": []}}
    made_up = {service.LEDGER: ledger("2026-12-25", "2026-12-26"), service.PUBLIC: json.dumps(record.public_days(listed, {}, saved.get)).encode(), service.DAYS: json.dumps(seen).encode()}
    (day,) = real.real(files(made_up))["months"][11]["days"]
    assert (day["date"], day["kind"], day["score"], day["words"]) == ("2026-12-26", "normal", None, None)
    assert day["made"] == "This forecast was practice for the 2027 test. It was saved on December 25, before the day began, and published late, on December 27."
    read = files(made_up | {service.PRACTICED: practice("2026-12-26")})
    (day,) = real.real(read)["months"][11]["days"]
    assert day["score"] == {"gridcast": 80, "operator": 90, "simple_rule": 70}
    assert day["words"] == "This was a practice day for the 2027 test, so its score counts for nothing."  # nobody is named as the closest
    december = record.letters(read, "2026-12", NOON)["days"]
    assert [(day["trial"], day["score"], day["state"]) for day in december] == [(None, None, "practice"), ({"gridcast": 80, "operator": 90, "simple_rule": 70}, None, "practice")]
    year = record.days(read, 2026, NOON)
    assert year["all"] == record.days(files({}), 2026, NOON)["all"] and year["months"][11] == {"over": False, "days": 0, "miss": None}  # it enters no average


def test_the_scores_are_the_ones_in_the_readme():
    got = service.scores(local.read)
    assert [(g["name"], g["operator_mw"], g["gridcast_mw"], g["verdict"]) for g in got["groups"]] == [
        ("All hours", 130, 119, "8% smaller"),
        ("Outside summer", 104, 90, "14% smaller"),
        ("Summer, June to August", 197, 196, "No clear difference"),
        ("The 5% of hours expected to be busiest", 317, 325, "No clear difference"),
    ]
    assert [g["simple_mw"] for g in got["groups"]] == [125, 97, 199, 315]
    assert got["summary"] == ("In a test covering January to November 2026, Gridcast's average miss was 8% smaller than the grid operator's and 4% smaller than "
                              "a simple rule's. There was no clear difference in summer or in the busiest hours.")
    assert got["simple_rule"] == {"verdict": "4% smaller", "interval": "3 to 6%"}
    assert got["hottest"] == {"days": 14, "inside_90": 75}


def test_the_months_show_where_gridcast_was_not_the_closest():
    got = service.scores(local.read)["months"]
    assert [row["name"] for row in got["rows"]] == ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November"]
    assert got["rows"][0] == {"name": "January", "gridcast": 95, "operator": 128, "simple_rule": 108}
    assert got["rows"][6] == {"name": "July", "gridcast": 233, "operator": 224, "simple_rule": 235}
    assert got["words"] == "The grid operator was closest in July, and Gridcast in the other ten months, sometimes by only a few megawatts."


def test_the_method_has_the_numbers_of_the_model_notes():
    """docs/load_model.md states the same results, rounded."""
    got, notes = service.method(local.read), (local.ROOT / "docs/load_model.md").read_text(encoding="utf-8")
    line = lambda name: next(row for row in notes.splitlines() if row.startswith(f"| {name}")).replace("*", "")
    years = got["years"]
    assert [year["name"] for year in years] == ["2024", "2025", "2026"]
    parts = {part["name"]: " | ".join(f"{miss:.1f}" for miss in part["misses"]) for part in got["parts"]}
    for name, part in (("ISO forecast as published", "Grid operator's forecast"), ("ISO, stronger simple rule", "Simple rule"), ("**This model**", "Gridcast, their average")):
        assert f"| {parts[part]} |" in line(name)
    assert "{}% ({:.0f} to {:.0f})".format(*got["first_rule"]) in line("Cut against the benchmark")
    assert f"February 2026 covered {got['weakest']['inside_90']}%" in notes and got["weakest"]["month"] == "February"
    assert "Cut against the stronger rule | " + " | ".join(f"{y['miss'][0]}% ({y['miss'][1]:.0f} to {y['miss'][2]:.0f})" for y in years) in line("Cut against the stronger rule")
    assert [f"{year['inside_90']}%" for year in years] == line("Hours inside the 90% range").strip("| ").split(" | ")[1:]
    assert [row["held"][2] for row in got["held"]] == [89, 89, 93, 75] and sum(row["days"] for row in got["held"][1:]) == got["held"][0]["days"] == 334
    assert got["kinds"][-1]["miss"] == [-2.9, -10.4, 1.6]  # where Gridcast is no better it says so


def test_the_official_model_has_the_numbers_of_its_study():
    """docs/combined_2027.md and docs/together.md state the same results."""
    got = service.method(files({service.PUBLIC: json.dumps({service.OFFICIAL: {}})}))["together"]
    combined, together = ((local.ROOT / f"docs/{name}.md").read_text(encoding="utf-8") for name in ("combined_2027", "together"))
    cell, misses = lambda cut: "{}% ({} to {})".format(*cut), got["misses"]
    whole, *years = got["cuts"]
    assert f"| {cell(whole['simple_rule'])} | {misses['simple_rule']} → {misses['gridcast']} |" in combined
    assert f"| {cell(whole['backup'])} | {misses['backup']} → {misses['gridcast']} |" in together
    assert all(f"| {year['name']} | {cell(year['backup'])} |" in together for year in years)
    assert (got["days"], got["inside_90"]) == (684, 93) and service.method(local.read)["together"] is None


def test_what_each_part_adds_has_the_numbers_of_the_study():
    """docs/what_each_part_adds.md states the same results. The parts add up to the whole."""
    got, study = service.method(local.read)["adds"], (local.ROOT / "docs/what_each_part_adds.md").read_text(encoding="utf-8")
    cell = lambda part: "{} ({} to {})".format(*part)
    lines = {"All together": "| **All steps** | |", "Fixed hourly correction": "| A fixed correction for each hour, all inputs hidden |", "Weather forecasts": "| **Weather forecasts** |",
             "Calendar": "| **Calendar** |", "Newest load": "| **Newest load** |", "Past misses": "| Past misses |", "Operator's other forecasts": "| NYISO's other forecasts |",
             "All three": "| All three averaged |", "Weather-driven": "| **Weather-driven** |", "Linear": "| **Linear** |", "Boosted trees": "| Boosted trees |"}
    rows = [*got["inputs"], *got["models"]]
    assert {row["name"] for row in rows} == set(lines)
    for row in rows:
        assert any(line.startswith(lines[row["name"]]) and cell(row["adds"]) in line for line in study.splitlines()), row
    for total, *parts in (got["inputs"], got["models"]):
        assert sum(part["adds"][0] for part in parts) == pytest.approx(total["adds"][0], abs=0.15)
    assert f"together {cell(got['tested'])}" in study and f"the whole gain was {got['summers'][0]} MW" in study


@pytest.mark.parametrize("gain, verdict, interval", [
    ([0.08, 0.04, 0.13], "8% smaller", "4 to 13%"),
    ([-0.08, -0.13, -0.04], "8% larger", "4 to 13%"),
    ([0.08, -0.01, 0.13], "No clear difference", "1% larger to 13% smaller"),
    ([0.02, -0.001, 0.04], "No clear difference", "the same to 4% smaller"),
])
def test_smaller_is_said_only_if_the_whole_interval_says_so(gain, verdict, interval):
    assert service._change(gain) == {"verdict": verdict, "interval": interval}


# The live page -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("day, rises, sets", [  # by the US Naval Observatory's tables for New York
    ("2026-06-21", "05:25", "20:31"), ("2026-12-21", "07:17", "16:32"), ("2026-03-20", "06:59", "19:08"), ("2026-11-01", "06:26", "16:53")])
def test_the_sun_keeps_its_times(day, rises, sets):
    for at, table in zip(service.sun(day), (rises, sets)):
        minutes = int(table[:2]) * 60 + int(table[3:])
        assert abs(at.hour * 60 + at.minute - minutes) <= 4


def known_city(now, degrees=55, weeks=5):
    """Five weeks in which the city used 5,000 megawatts at every hour, and the same temperature all along."""
    hours = [city.key(now + timedelta(hours=h)) for h in range(-weeks * 168, 60)]
    past = city.key(now - timedelta(hours=30))
    return {"changed": {}, "use": {hour: 5000 for hour in hours if hour <= past}, "measured": {hour: degrees for hour in hours if hour <= city.key(now)},
            "expected": {hour: {"degrees": degrees, "sky": "rain", "words": "Rain"} for hour in hours if hour > city.key(now)}}


def own(*days, made="10:00", middle=5200):
    """The file that the daily run publishes, with the same made-up forecast for each hour."""
    out = []
    for day in days:
        begins, ends = service.midnight(day), service.midnight(str(datetime.fromisoformat(day).date() + timedelta(days=1)))
        starts = [begins + timedelta(hours=h) for h in range(int((ends - begins).total_seconds()) // 3600)]
        out.append({"day": day, "made": made, "made_at": service.new_york(begins - timedelta(hours=14.5)).isoformat(), "hours": [
            {"start": f"{at:%Y-%m-%dT%H:%M:%SZ}", "hour": service.new_york(at).hour, "mw": [middle + step for step in (-200, -150, -80, 0, 80, 150, 200)]} for at in starts]})
    return json.dumps({"updated_at": "2026-12-26T09:41:02-05:00", "unit": "MW", "levels": [0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95], "forecasts": out}).encode()


def live(now, data=None, forecasts=b""):
    files = {service.CITY: json.dumps(data or known_city(now)), service.FORECAST: forecasts}
    return service.live(lambda name: files[name] if name in files else local.read(name), now)


@pytest.mark.parametrize("day, lengths", [("2026-12-26", [24, 24]), ("2027-03-13", [24, 23]), ("2027-11-07", [25, 24])])
def test_the_live_page_has_today_and_tomorrow_whole(day, lengths):
    now = service.midnight(day) + timedelta(hours=12)
    got = live(now, forecasts=own(day, str(datetime.fromisoformat(day).date() + timedelta(days=1))))
    assert (got["next"], got["rough"], got["until"]) == (None, None, None) and all(day["made"].endswith("at 9:30 AM") for day in got["days"])
    assert [len(day["hours"]) for day in got["days"]] == lengths and got["days"][0]["date"] == day
    starts = [hour["start"] for each in got["days"] for hour in each["hours"]]
    assert [b - a for a, b in zip(starts, starts[1:])] == [3600] * (len(starts) - 1)
    assert {hour["q50"] for each in got["days"] for hour in each["hours"]} == {5200}  # the forecast's, not the estimate's
    assert got["days"][1]["hours"][0]["words"] == "Rain"
    assert [(each["month"], each["hot"]) for each in got["days"]] == [(int(each["date"][5:7]), False) for each in got["days"]]


def test_the_street_is_drawn_hot_from_90_degrees():
    now = service.midnight("2027-07-15") + timedelta(hours=12)
    for degrees, hot in ((89, False), (90, True)):
        assert [day["hot"] for day in live(now, known_city(now, degrees), own("2027-07-15", "2027-07-16"))["days"]] == [hot, hot]


def test_without_a_forecast_for_today_a_rough_estimate_says_so():
    now = service.midnight("2026-12-26") + timedelta(hours=12)
    got = live(now, forecasts=own("2026-12-27"))
    assert [(day["made"], day["hours"][0]["q50"]) for day in got["days"]] == [(None, 5000), ("Saturday at 9:30 AM", 5200)]
    assert "rough estimate" in got["rough"] and "217 megawatts" in got["rough"] and "a simple rule by 125" in got["rough"] and "by 119" in got["rough"] and got["until"] == "Friday, December 25"
    assert live(now, forecasts=own("2026-12-26"))["rough"] is None


def test_tomorrow_is_left_out_until_its_forecast_is_there():
    comes = "Tomorrow's forecast comes at about 10 AM."
    for hour, words, neither in ((6, comes, comes), (12, "Tomorrow's forecast is late.", "There's no forecast for tomorrow either.")):
        got = live(service.midnight("2026-12-26") + timedelta(hours=hour), forecasts=own("2026-12-25", "2026-12-26"))
        assert [day["date"] for day in got["days"]] == ["2026-12-26"] and got["next"] == words
        got = live(service.midnight("2026-12-26") + timedelta(hours=hour), forecasts=b"")  # before the first forecast ever
        assert [day["made"] for day in got["days"]] == [None] and got["next"] == neither


def test_the_forecast_of_ten_o_clock_comes_before_the_evenings():
    ten, evening, same_day = own("2026-12-27"), own("2026-12-27", made="21:00", middle=5300), own("2026-12-27", made="06:00", middle=5400)
    both = json.dumps(json.loads(ten) | {"forecasts": [each for file in (evening, same_day, ten) for each in json.loads(file)["forecasts"]]})
    middle = lambda file: {hour["q50"] for _, hours, _ in service.forecasts(file).values() for hour in hours.values()}
    assert (middle(both), middle(evening), middle(same_day)) == ({5200}, {5300}, set())


def test_a_very_busy_day_says_how_often_the_band_held():
    now = service.midnight("2027-07-15") + timedelta(hours=12)
    assert [live(now, forecasts=own("2027-07-15", "2027-07-16", middle=middle))["days"][0]["busy"] for middle in (8999, 9000)] == [None, 75]


@pytest.mark.parametrize("damage", [
    lambda day: day["hours"].pop(), lambda day: day["hours"].reverse(), lambda day: day["hours"][5].update(start=day["hours"][4]["start"]),
    lambda day: day["hours"][5]["mw"].reverse(), lambda day: day["hours"][5].update(mw=[float("nan")] * 7), lambda day: day["hours"][5].update(mw=[0.0] * 7)])
def test_a_damaged_forecast_is_refused(damage):
    file = json.loads(own("2026-12-26", "2026-12-27"))
    assert len(service.forecasts(json.dumps(file))) == 2
    damage(file["forecasts"][1])
    with pytest.raises(ValueError, match="The forecast for 2026-12-27"):
        service.forecasts(json.dumps(file))


def test_the_live_estimate_moves_with_the_temperature():
    now = service.midnight("2027-07-15") + timedelta(hours=12)
    at, degrees = now, {now - timedelta(hours=h): 55 for h in range(5 * 168)}
    use = {hour: 5000 for hour in degrees}
    assert service.estimate(use, degrees, at) == 5000
    hot = degrees | {now - timedelta(hours=h): 85 for h in range(72)}
    assert service.estimate(use, hot, at) == pytest.approx(5000 + 25 * service.WARMTH["above_60"] + 13 * service.WARMTH["above_72"])
    cold = degrees | {now - timedelta(hours=h): 20 for h in range(72)}
    assert service.estimate(use, cold, at) == pytest.approx(5000 + 30 * service.WARMTH["below_50"])


def test_the_live_page_survives_gaps_but_not_a_lost_month():
    now = service.midnight("2026-12-26") + timedelta(hours=12)
    data = known_city(now)
    for hours in range(167, 170):  # the thermometer fell silent for three hours, a week ago
        del data["measured"][city.key(now - timedelta(hours=hours))]
    for hours in range(14 * 24 - 40, 14 * 24 + 40):  # and nobody published the use of three days
        data["use"].pop(city.key(now - timedelta(hours=hours)), None)
    assert len(live(now, data)["days"]) == 1
    lost = data | {"use": dict(list(data["use"].items())[:24])}
    assert live(now, lost)["days"] == []  # nothing to estimate from, and the page says that nothing came
    assert len(live(now, lost, own("2026-12-26"))["days"]) == 1


def test_a_forecast_shows_without_the_weather_too():
    now = service.midnight("2026-12-26") + timedelta(hours=12)
    data = known_city(now)
    for hour in [hour for hour in data["expected"] if hour > "2026-12-27T14"]:  # the weather service fell silent
        del data["expected"][hour]
    today, tomorrow = live(now, data, own("2026-12-26", "2026-12-27"))["days"]
    assert None not in [hour["degrees"] for hour in today["hours"]] and tomorrow["hours"][0]["degrees"] is not None
    assert [tomorrow["hours"][-1][name] for name in ("degrees", "words", "sky", "q50")] == [None, "", "clear", tomorrow["hours"][-1]["q50"]]
    assert live(now, data | {"expected": {}, "measured": {}}, own("2026-12-26"))["days"][0]["hot"] is False and live(now, data)["now"] == now.timestamp()


# The map ----------------------------------------------------------------------------------------------------------------

def split_day(day, hours=24, total=5200, **more):
    """A made-up day of the city by district: every district uses the same, and a tenth of the city's use belongs to none."""
    each = 0.9 * total / len(service.DISTRICTS)
    return {"day": day, "hours": hours, "areas": {name: {"mw": [each] * hours} for name in service.DISTRICTS}, "other": {"mw": [0.1 * total] * hours}} | more


HOMES = json.loads(local.read(service.USUAL))["homes"]


def mapped(now, *days, forecasts=None):
    """What the map gets on a day for which Gridcast forecast 5,200 megawatts at every hour."""
    files = {service.CITY: json.dumps(known_city(now)), service.FORECAST: own(*(day["day"] for day in days)) if forecasts is None else forecasts, service.LOCAL: json.dumps({"version": 1, "days": days}).encode()}
    return service.by_district(lambda name: files[name] if name in files else local.read(name), now)["days"]


def test_the_districts_add_up_to_the_forecast_that_the_live_page_shows():
    assert len(service.DISTRICTS) == 58
    got = mapped(NOON, split_day("2026-12-26", total=5000), split_day("2026-12-27"))  # today's was split from an older forecast
    assert [day["date"] for day in got] == ["2026-12-26", "2026-12-27"]
    for day in got:
        assert [sum(area[hour] for area in day["areas"].values()) for hour in range(24)] == pytest.approx([0.9 * 5200] * 24, abs=3)


def test_the_map_has_no_day_without_a_forecast_or_without_its_districts():
    assert mapped(NOON) == []  # no file yet
    assert mapped(NOON, split_day("2026-12-26"), forecasts=b"") == []  # a rough estimate is not split
    assert mapped(NOON, split_day("2026-12-25")) == []  # over
    summer = service.midnight("2027-03-14") + timedelta(hours=12)
    assert [len(next(iter(day["areas"].values()))) for day in mapped(summer, split_day("2027-03-14", 23))] == [23]


def test_the_map_says_which_part_the_homes_have():
    homes = service.by_district({service.USUAL: json.dumps({"homes": {"101": 0.12}}).encode()}.get, NOON)["homes"]
    assert homes == {"101": 12} and set(HOMES) == service.DISTRICTS and all(0 < part < 1 for part in HOMES.values())


@pytest.mark.parametrize("fault", [{"other": {"mw": [900] * 24}, "areas": {}}, {"other": {"mw": [4000] * 24}}])
def test_districts_that_do_not_fit_the_city_are_refused(fault):
    with pytest.raises(ValueError, match="The districts of 2026-12-26"):
        mapped(NOON, split_day("2026-12-26", **fault))


def odds(*days, **more):
    each = {name: {"chance": 0.034, "usual": 0.02} for name in service.DISTRICTS} | {"414": {"chance": 0.2, "usual": 0.08, "top": True}}
    return {"version": 1, "districts": {"days": [{"day": day, "why": ["heat"], "areas": each | more} for day in days]}}


def out(ahead=None):
    return service.outages(lambda name: local.read(name) if name == service.OUT_BEFORE else json.dumps(ahead).encode() if ahead else b"", NOON)


def test_the_chance_of_reports_is_shown_for_today_and_tomorrow_beside_the_usual_one():
    got = out(odds("2026-12-26", "2026-12-27", "2026-12-28"))
    assert [(day["date"], day["today"], day["why"]) for day in got["days"]] == [("2026-12-26", True, ["heat"]), ("2026-12-27", False, ["heat"])]
    first = got["days"][0]["areas"]
    assert first["101"] == {"chance": 3.4, "usual": 2.0, "top": False, "often": False} and first["414"] == {"chance": 20.0, "usual": 8.0, "top": True, "often": False}
    assert [past["level"] for past in got["past"]] == ["boroughs"]


def test_a_chance_from_the_day_before_stands_until_the_new_one_and_an_older_one_does_not():
    assert [day["date"] for day in out(odds("2026-12-25", "2026-12-26", "2026-12-27"))["days"]] == ["2026-12-26", "2026-12-27"]
    for old in (None, odds("2026-12-24", "2026-12-25", "2026-12-26")):
        assert out(old)["days"] == [] and [past["level"] for past in out(old)["past"]] == ["districts", "boroughs"]


def test_chances_that_cannot_be_leave_the_past_outages(capsys):
    broken = [odds("2026-12-26", **fault) for fault in ({"101": {"chance": 1.2, "usual": 0.1}}, {"101": {"chance": None, "usual": 0.1}}, {"999": {"chance": 0.1, "usual": 0.1}})]
    for ahead in (*broken, {"districts": {"days": [{}]}}, ["half of a file"]):
        assert out(ahead) == out() and "outages.json: " in capsys.readouterr().out


def test_the_record_of_past_outages_holds_together():
    boroughs = {past["level"]: past for past in out()["past"]}["boroughs"]
    assert all(sum(area["months"]) == area["days"] < area["covered"] and area["worst"]["customers"] >= 1000 for area in boroughs["areas"].values())


USE = b"""BA,Date,Hour,Sub-Region,Demand,Local,UTC
NYIS,12/25/2026,1,ZONA,1700,12/25/2026 1:00:00 AM,12/25/2026 6:00:00 AM
NYIS,12/25/2026,1,ZONJ,"4,512",12/25/2026 1:00:00 AM,12/25/2026 6:00:00 AM
NYIS,12/25/2026,2,ZONJ,,12/25/2026 2:00:00 AM,12/25/2026 7:00:00 AM
"""


def test_the_files_are_read_as_they_are_published():
    assert city.used(USE.replace(b'"4,512"', b"4512")) == {"2026-12-25T05": 4512}  # each line names the end of its hour
    assert not any(city.used(USE.replace(b'"4,512"', wild)) for wild in (b"0", b"-12", b"90000", b"nan"))  # a mistake in the file is a missing hour
    assert city.measured(b"station,valid,tmpf\nNYC,2026-12-25 05:51,37.00\nNYC,2026-12-25 06:51,\n") == {"2026-12-25T05": 37}
    hour = {"startTime": "2026-12-25T18:00:00-05:00", "temperature": 41, "shortForecast": "Chance Light Rain", "probabilityOfPrecipitation": {"value": 30}}
    assert city.expected(json.dumps({"properties": {"periods": [hour]}})) == {"2026-12-25T23": {"degrees": 41, "words": "Chance Of Light Rain", "sky": "clouds"}}


@pytest.mark.parametrize("words, chance, sky", [("Mostly Clear", 0, "clear"), ("Partly Sunny", 10, "clear"), ("Mostly Cloudy", 0, "clouds"),
                                                ("Snow Showers Likely", 70, "snow"), ("Light Rain", 80, "rain"), ("Slight Chance Snow", 20, "clouds"),
                                                ("Showers And Thunderstorms Likely", 60, "storm"), ("Chance Showers And Thunderstorms", 40, "clouds")])
def test_the_sky_shows_rain_only_if_it_is_likely(words, chance, sky):
    assert city.sky(words, chance) == sky


def answers(address, since=None):
    if address == city.FORECAST:
        raise OSError("no answer")
    if address.startswith("https://www.eia.gov"):
        return None if since else (USE.replace(b'"4,512"', b"4512"), "Fri, 25 Dec 2026 15:00:00 GMT")
    return b"station,valid,tmpf\nNYC,2026-12-25 05:51,37.00\n", None


def test_what_a_silent_service_had_said_before_stays():
    now = datetime(2026, 12, 26, 17, tzinfo=timezone.utc)
    old = known_city(now) | {"changed": {"2026_Jan_Jun": "long ago"}}
    new, problems = city.gather(old, now, get=answers)
    assert problems == ["OSError: no answer"] and new["expected"] == old["expected"]
    assert new["use"]["2026-12-25T05"] == 4512 and new["measured"]["2026-12-25T05"] == 37
    assert new["changed"] == {"2026_Jul_Dec": "Fri, 25 Dec 2026 15:00:00 GMT"}
    assert min(new["use"]) >= city.key(now - timedelta(weeks=city.WEEKS))
    again, _ = city.gather(new, now, get=answers)  # nothing has changed since
    assert again == new


def test_around_new_year_both_half_years_are_asked_for():
    assert city.halves(datetime(2027, 1, 10, tzinfo=timezone.utc)) == ["2026_Jul_Dec", "2027_Jan_Jun"]
    assert city.halves(datetime(2027, 3, 1, tzinfo=timezone.utc)) == ["2027_Jan_Jun"]


# The year ----------------------------------------------------------------------------------------------------------------

def test_the_federal_holidays_are_the_official_ones():
    assert sorted(day.isoformat() for day in kinds.holidays(2026)) == [  # as the Office of Personnel Management lists them
        "2026-01-01", "2026-01-19", "2026-02-16", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-10-12", "2026-11-11", "2026-11-26", "2026-12-25", "2027-01-01"]
    assert "2021-12-31" in {day.isoformat() for day in kinds.holidays(2021)}  # New Year's Day of 2022 was a Saturday


def test_only_whole_working_days_count():
    start = service.midnight("2026-07-01")  # a Wednesday. The 3rd is a holiday, and the 4th and 5th are a weekend
    use = {city.key(start + timedelta(hours=hour)): 5000 + hour for hour in range(7 * 24 + 5)}
    days = typical.by_day(use)
    assert list(days) == ["2026-07-01", "2026-07-02", "2026-07-06", "2026-07-07"]  # and of the 8th there are only five hours
    assert days["2026-07-01"] == list(range(5000, 5024))


def test_the_daily_report_is_read_as_it_is_published():
    row = {"valid": "2026-07-01", "product": "202607020617-KOKX-CDUS41-CLINYC", "high": 91, "precip": "T", "snow": 0.0}
    early = row | {"valid": "2026-07-03", "product": "202607032020-KOKX-CDUS41-CLINYC"}  # from the day's own afternoon
    got = kinds.reported(json.dumps({"results": [row, row | {"valid": "2026-07-02", "product": "202607030617-KOKX-CDUS41-CLINYC", "precip": "M"}, early]}))
    assert got == {"2026-07-01": {"high": 91, "precip": 0, "snow": 0}, "2026-07-02": {"high": 91, "precip": None, "snow": 0}}


@pytest.mark.parametrize("high, precip, snow, expected", [
    (90, 0, 0, {"hot"}), (89, 0.49, 0, set()), (89, 0.5, 0, {"stormy"}), (90, 0.5, 0, {"hot"}), (32, 0, 0, {"freezing"}), (33, 0.6, 0.1, {"snowy"}), (30, 0.6, 4, {"freezing", "snowy"}),
    (None, 0.6, 0, None), (80, None, 0, None)])
def test_the_weather_makes_a_day_what_the_rules_say(high, precip, snow, expected):
    got = kinds.by_weather({"high": high, "precip": precip, "snow": snow})
    assert {name for name, fits in got.items() if fits} == (expected or set()) and (None in got.values()) == (expected is None)


def peaks(**days):
    """The city's use on some days of July 2026, given by their busiest hours: _1=8000 is the 1st, a Wednesday."""
    return {city.key(service.midnight(f"2026-07-{int(day[1:]):02}") + timedelta(hours=hour)): peak - 100 * abs(hour - 17) for day, peak in days.items() for hour in range(24)}


def test_a_surge_and_a_drop_start_at_ten_percent_against_both_days():
    def on(day, **days):
        return kinds.by_use(datetime(2026, 7, day).date(), peaks(**days))
    assert on(8, _7=8000, _8=8800) == {"surge": True, "drop": False} and on(8, _7=8000, _8=8799) == {"surge": False, "drop": False}
    assert on(8, _7=8000, _8=7200) == {"surge": False, "drop": True} and on(8, _7=8000, _8=7201)["drop"] is False
    # Monday the 6th is compared with Sunday, and with Thursday the 2nd: Friday was a holiday
    assert on(6, _2=9000, _5=7000, _6=9000)["surge"] is False and on(6, _2=8000, _5=7000, _6=9000)["surge"] is True
    assert on(4, _3=7000, _4=8000) == {"surge": True, "drop": False}  # a Saturday, after a holiday
    assert on(8, _8=8000) == {"surge": None, "drop": None}  # nothing is known of the day before


def test_a_days_kinds_stay_once_it_is_settled():
    use, first = peaks(_1=8000, _2=8000, _3=8000, _4=8000), "2026-07-02"
    dry, wet = ({"2026-07-02": {"high": 80, "precip": rain, "snow": 0}} for rain in (0, 2))
    over = service.midnight("2026-07-03")
    before = kinds.follow({}, use, dry, over + timedelta(hours=9), first)
    assert before["2026-07-02"]["kinds"] == [] and list(before) == ["2026-07-02"]
    assert kinds.follow(before, use, {}, over + timedelta(hours=10), first) == before  # the newest report didn't come: the last one counts
    assert kinds.follow(before, use, wet, over + timedelta(days=2), first)["2026-07-02"]["kinds"] == ["stormy"]  # corrected in time
    assert kinds.follow(before, use, wet, over + timedelta(days=3), first)["2026-07-02"]["kinds"] == []  # too late
    unknown = kinds.follow({}, use, {}, over + timedelta(days=4), first)
    assert "stormy" in unknown["2026-07-02"]["unknown"] and not kinds.shows("normal", unknown["2026-07-02"])
    assert kinds.follow(unknown, use, wet, over + timedelta(days=20), first)["2026-07-02"]["kinds"] == ["stormy"]
    assert "stormy" in kinds.follow(unknown, use, wet, over + timedelta(days=30), first)["2026-07-02"]["unknown"]


def test_the_days_shown_are_chosen_without_a_look_at_any_miss():
    past = json.loads(local.read(service.PAST))
    assert kinds.pick(past["days"]) == past["picked"]
    seen = {f"2026-07-{day:02}": {"used": [peak] * 24, "kinds": [], "unknown": []} for day, peak in ((1, 7000), (2, 9000), (4, 8500), (7, 8000), (8, 8100))}
    assert kinds.pick(seen) == {"7": {"normal": "2026-07-07"}}  # of four workdays the lower of the two in the middle. The 4th is a day off
    assert kinds.pick({"2026-07-04": seen["2026-07-04"]}) == {"7": {"normal": "2026-07-04"}}


def test_the_rules_say_what_the_code_does():
    assert set(kinds.RULES) == set(kinds.NAMES) and all(f"{kinds.STEP}%" in kinds.RULES[name] for name in ("surge", "drop"))
    window = (local.SAVED.parent / "parts/window.tsx").read_text(encoding="utf-8")
    assert all(f"  {name}: {{" in window for name in kinds.NAMES)  # each has its drawing and its words on the website


def test_a_day_counts_as_what_the_weather_made_it():
    start, weather = service.midnight("2026-07-01"), {}
    use = {city.key(start + timedelta(hours=hour)): 5000 for hour in range(31 * 24)}
    for n in range(31):
        day = f"2026-07-{n + 1:02}"
        weather[day] = {"high": 80, "precip": 0, "snow": 0}
        if n + 1 in (6, 7, 8, 9):
            weather[day]["high"] = 90
        if n + 1 in (9, 10, 13, 14):  # the 9th was hot too, and counts as that
            weather[day]["precip"] = 0.5
        for hour in range(24):
            use[city.key(service.midnight(day) + timedelta(hours=hour))] += 100 * (weather[day]["high"] == 90) + n
    got = typical.typical(use, weather)["months"][6]
    assert {name: kind["days"] for name, kind in got.items()} == {"normal": 15, "hot": 4, "stormy": 3}
    assert got["hot"]["q50"] == [round(5100 + (5 + 6 + 7 + 8) / 4)] * 24
    assert (got["hot"]["q05"][0], got["hot"]["q95"][0], got["hot"]["all"]) == (5105, 5108, True) and "q25" not in got["hot"]


def test_of_many_days_the_band_holds_nine_in_ten():
    days = {f"2026-07-{n:02}": [1000 + n] * 24 for n in range(1, 22)}
    got = typical.average(days, {day: {"high": 80} for day in days})
    assert not got["all"] and [got[name][0] for name in ("q05", "q25", "q50", "q75", "q95")] == [1002, 1006, 1011, 1016, 1020]


def test_the_year_is_ready_to_show():
    got = service.year(local.read)
    assert [month["month"] for month in got["months"]] == list(range(1, 13))
    for month in got["months"]:
        here = {kind["kind"]: kind for kind in month["kinds"]}
        assert next(iter(here)) == "normal" and all(kind["days"] >= typical.FEWEST for kind in month["kinds"])
        for name, kind in here.items():
            assert kind["title"].endswith(f"{month['name']} day") and kind["lead"] == f"The city's average use on {kind['days']} {name} {month['name']} weekdays."
            assert len(kind["q50"]) == 24 and kind["q50"][kind["peak"]] == max(kind["q50"])
            assert all(low <= middle <= high for low, middle, high in zip(kind["q05"], kind["q50"], kind["q95"]))
            assert ("q25" in kind) != kind["all"] == (kind["days"] < typical.MANY)
            assert name != "hot" or kind["high"] >= 90
    july, december = got["months"][6], got["months"][11]
    assert [kind["kind"] for kind in july["kinds"]] == ["normal", "hot", "stormy"] and [kind["kind"] for kind in december["kinds"]] == ["normal", "stormy", "snowy"]
    assert "more than on a normal July day" in july["kinds"][1]["note"]


# The record --------------------------------------------------------------------------------------------------------------

def test_the_home_table_adds_up():
    home = local.ROUTES["/api/year"]()["home"]
    rows = {row["key"]: row for row in home["rows"]}
    assert (rows["heater"]["kwh"], rows["heater"]["day"], rows["heater"]["month"], rows["heater"]["share"]) == ("12", "$3.96", "$119", 1)  # 1.5 kW x 8 hours x 33 cents
    assert (rows["cooler"]["kwh"], rows["cooler"]["day"], rows["cooler"]["month"]) == ("4.3", "$1.41", "$42")
    assert (rows["fridge"]["kwh"], rows["laptop"]["kwh"], rows["laptop"]["day"]) == ("0.99", "0.04", "1¢")
    assert home["coolers"] == "1,900" and "2.3 million" in home["city"]


def _daily(scores, day="2027-01-20"):
    return service.daily(lambda name: scores if name == service.DAILY else b"", service.midnight(day) + timedelta(hours=12))


def test_the_daily_scores_start_empty_and_then_show_all_three():
    before = _daily(b"")
    assert before["so_far"] is None and not before["days"] and before["words"].startswith("It runs from January 1 to December 31, 2027.")
    first = _daily(daily_scores((81.23, 95.4, 88.01)))
    assert first["so_far"] is None and first["days"][0]["operator"] == 95  # an average needs ten scored days
    assert first["words"].startswith("So far one day is scored. That says little about a year and nothing about summer. The score is unfinished and decides nothing.")
    mixed = _daily(daily_scores(*[(80, 90, 85)] * 8, "not on GitHub before the day began", None, (100, 90, 95), (120, 90, 125)) + b'{"day": "2027-01-13"')  # one still being written
    assert mixed["so_far"] == {"gridcast": 86, "operator": 90, "simple_rule": 90, "days": 10}
    assert [(day["title"], day["counts"], day["why"], day["gridcast"]) for day in mixed["days"][7:11]] == [
        ("Fri, Jan 8", True, None, 80), ("Sat, Jan 9", False, "Gridcast's forecast wasn't on public record before the day began", None), ("Sun, Jan 10", True, None, None), ("Mon, Jan 11", True, None, 100)]
    may, june, july = (_daily(daily_scores(*[(80, 90, 85)] * 9).replace(b"2027-01-", f"2027-{month}-".encode()), f"2027-{month}-20")["words"] for month in ("05", "06", "07"))
    assert "a year and nothing about summer." in may and "little about a year or about summer." in june and "summer" not in july and "decides nothing" in july  # a few days in June are no summer
    assert before["result"] is None and first["result"] == "The result comes once, on or after March\u00a01, 2028."


@pytest.mark.parametrize("day, scored, title, words", [
    ("2026-12-31", 0, "The 2027 test starts on January 1", "It runs from January 1 to December 31, 2027."),
    ("2027-01-01", 0, "The 2027 test has begun", "It runs from January 1 to December 31, 2027."),
    ("2027-01-02", 1, "The 2027 test: 1 day scored so far", "So far one day is scored."),
    ("2027-01-12", 11, "The 2027 test: 11 days scored so far", "So far 11 days are scored."),
    ("2027-12-31", 28, "The 2027 test: 28 days scored so far", "So far 28 days are scored."),
    ("2028-01-01", 28, "The 2027 test: 28 days scored", "The year is over, with 28 days scored so far."),
    ("2028-01-03", 365, "The 2027 test: 365 days scored", "The year is over, with 365 days scored."),
])
def test_the_words_about_the_test_are_right_on_any_day(day, scored, title, words):
    now, scores = service.midnight(day) + timedelta(hours=12), [(80, 90, 85)] * scored
    said = service.daily(lambda name: daily_scores(*scores) if name == service.DAILY else b"", now)["words"]
    top = record.record(in_2027(scores, max(scored, 1), now), now)["test"]
    assert (top["title"].replace("\u00a0", " "), said.replace("\u00a0", " ")[:len(words)]) == (title, words)
    assert ("practice" in top["note"]) == (day < "2027") and ("March\u00a01, 2028" in top["note"]) == (day > "2027")
    if day > "2028" and scored == 365:  # while the last days still wait for their scores, both say "so far"
        waits = in_2027(scores[:-2], 365, now)
        assert "so far" not in top["title"] + said and record.record(waits, now)["test"]["title"].endswith("363\u00a0days scored so far")


def test_a_missing_score_says_why_in_words_for_everybody():
    assert service.plain(None) is None and service.plain("fewer than 12 usable hours") == "too many hours are missing"
    assert service.plain("file is missing; made with changed code; not on GitHub before the day began", True) == (
        "the backup model's saved forecast failed a check and the backup model's forecast wasn't on public record before the day began")
    unknown = service.plain("not known whether it was on GitHub in time", True)
    assert unknown == "it isn't certain that the backup model's forecast was on public record in time"


def test_the_record_ends_with_the_test():
    now = datetime(2028, 1, 3, 17, tzinfo=timezone.utc)
    names = ["2027-12-30", "2027-12-31", "2028-01-01", "2028-01-02", "2028-01-03"]
    got = record.record(lambda name: ledger(*names) if name == service.LEDGER else local.read(name), now)
    assert got["last"] == "2027-12-31" and (got["days"], got["entries"]) == (2, 5)


def _record(saved):
    return record.record(lambda name: saved if name == service.LEDGER else local.read(name), NOON)


def test_the_record_says_whether_tomorrow_is_in():
    before = _record(ledger("2026-12-25", "2026-12-26"))
    assert before["tomorrow"] == {"title": "Sunday, December 27, 2026", "made": None}
    after = _record(ledger("2026-12-25", "2026-12-26", "2026-12-27"))
    assert after["tomorrow"]["made"] == "Dec 26, 9:30 AM"
    assert (after["days"], after["missed"], after["broken"], after["newest"][0]["day"]) == (3, 0, None, "2026-12-27")


def test_the_record_counts_gaps_and_late_days_and_leaves_out_a_line_still_being_written():
    saved = ledger("2027-01-01", "2027-01-03", "2027-01-04", late=["2027-01-03"]) + b'{"day": "2027-01-05", "set": "ma'
    got = _record(saved)
    assert (got["days"], got["entries"], got["missed"]) == (2, 3, 2)  # the 2nd is missing and the 3rd came a minute late
    stopped = record.record(lambda name: saved if name == service.LEDGER else local.read(name), service.midnight("2027-01-09") + timedelta(hours=12))
    assert (stopped["missed"], stopped["last"], stopped["newest"][0]["why"]) == (7, "2027-01-09", "No forecast, no score.")  # also the days since the last forecast
    empty = _record(b"")
    assert (empty["days"], empty["newest"]) == (0, [])


def chained(*lines):
    """A list in which each line holds the code of the one before."""
    out, before = [], None
    for line in lines:
        out.append(json.dumps(line | {"previous_line_sha256": before}).encode())
        before = hashlib.sha256(out[-1]).hexdigest()
    return b"".join(line + b"\n" for line in out)


def published(*days, wrong=None, at=-14.3, middle=5200):
    """GitHub's public list and its files, made up. The file of the day `wrong` was changed after its code was listed."""
    lines, files = [], {}
    for day in days:
        for made in ("10:00", "21:00"):
            name = f"days/{day}.{made[:2]}.json"
            saved = json.loads(own(day, middle=middle))
            files[name] = json.dumps({"levels": saved["levels"], **saved["forecasts"][0], "made": made}).encode()
            published_at = service.new_york(service.midnight(day) + timedelta(hours=at)).isoformat()
            lines.append({"day": day, "made": made, "published_at": published_at, "file": name, "file_sha256": hashlib.sha256(files[name]).hexdigest(), "record_sha256": "c" * 64})
        if day == wrong:
            files[f"days/{day}.10.json"] += b" "
    return chained(*lines), files


def test_the_public_forecasts_are_read_once_and_a_changed_one_is_refused():
    days = [f"2027-01-0{n}" for n in range(1, 10)]
    listed, files = published(*days)
    asked = []
    got = record.public_days(listed, {}, lambda name: asked.append(name) or files[name])
    assert list(got) == days and asked == [f"days/{day}.10.json" for day in days]
    assert len(got["2027-01-09"]["hours"]) == 24 and got["2027-01-09"]["hours"][0][1] == 5200
    assert record.public_days(listed, got, None) == got  # nothing new, so nothing is asked for
    listed, files = published(*days, wrong="2027-01-08")
    with pytest.raises(ValueError, match="days/2027-01-08.10.json is not the one in the public list"):
        record.public_days(listed, {}, files.get)
    with pytest.raises(ValueError, match="does not fit"):
        record.public_days(listed.split(b"\n", 1)[1], {}, files.get)


def official(*days, at=-13.6, decided=None, **others):
    """The official model's files on GitHub, made up: its list, the newest forecasts, and which model's forecast is the one of record."""
    listed, files = published(*days, at=at, middle=5300)
    said = {} if decided is None else {"record.jsonl": chained(*({"day": day, "made": "10:00", "model": model} for day, model in decided.items()))}
    return (files | {"ledger.jsonl": listed, "latest.json": own(*days, middle=5300)} | said | others).get


def both(official, *days, before=None):
    """What the hourly run keeps when the backup model has made a forecast for each of these days."""
    listed, files = published(*days)
    public = record.public_days(listed, {}, files.get) | ({service.OFFICIAL: before} if before else {})
    newest, public = record.with_official(json.loads(own(*days)), public, official)
    return {service.FORECAST: json.dumps(newest).encode(), service.PUBLIC: json.dumps(public).encode(), service.LEDGER: ledger(*days)}


@pytest.mark.parametrize("hour, words", [(10, "This forecast is from Gridcast's backup model. The main model's usually comes before 11\u00a0AM and replaces it."),
                                         (11, "The main model's forecast is late, so this one is from Gridcast's backup model.")])
def test_the_backup_model_shows_until_the_official_forecast_is_there(hour, words):
    now, days = service.midnight("2027-02-05") + timedelta(hours=hour), ("2027-02-05", "2027-02-06")
    shown = lambda files: [(day["hours"][0]["q50"], day["backup"]) for day in service.live(lambda name: ({service.CITY: json.dumps(known_city(now))} | files).get(name) or local.read(name), now)["days"]]
    assert shown(both(official(days[0]), *days)) == [(5300, None), (5200, words)]
    assert shown(both(official(*days), *days)) == [(5300, None), (5300, None)]
    assert shown(both(official(days[1]), *days)) == [(5200, "A forecast by Gridcast's backup model, not a measurement. The main model had no usable forecast in time."), (5300, None)]


def test_only_an_official_forecast_that_was_in_time_counts():
    now, days = service.midnight("2027-02-05") + timedelta(hours=12), ("2027-02-04", "2027-02-05")
    def shown(official):
        letters = record.record(files(both(official, *days)), now)["newest"]
        return [(letter["band"][0][1], letter["backup"], letter["public"]["official"], letter["saved"]["checksum"][0]) for letter in letters[::-1]]
    in_time, stood_in = (5300, None, True, "c"), (5200, "The backup model stood in on this day.", False, "f")
    assert shown(official(*days)) == [in_time, in_time]
    assert shown(official(*days, at=0)) == [stood_in, stood_in]  # published at midnight, when the day had begun
    assert shown(official(*days, decided={days[0]: "frozen"})) == [stood_in, in_time]  # what the daily run decided goes first
    assert shown(official(*days, at=0, decided={days[0]: "combined"})) == [in_time, stood_in]
    late = record.record(files(both(official(days[0]), *days, "2027-02-06")), now)["newest"][0]
    assert (late["day"], late["backup"]) == ("2027-02-06", "The main model's forecast is late, so this one is from Gridcast's backup model.")


def test_without_official_forecasts_nothing_speaks_of_a_backup():
    days = ("2026-12-28", "2026-12-29")
    now = service.midnight(days[1]) + timedelta(hours=9)
    for none in (lambda name: None, official(*days)):  # no such files, or only trials from before the site changed to that model
        kept = both(none, *days, before={"2027-01-01": {}})  # and what was there before goes
        assert service.OFFICIAL not in json.loads(kept[service.FORECAST]) and service.OFFICIAL not in json.loads(kept[service.PUBLIC])
        read = files(kept | {service.CITY: json.dumps(known_city(now))})
        answers = [service.live(read, now), service.scores(read), record.record(read, now), real.real(read)]
        assert "backup" not in json.dumps([*answers, service.method(read)]).replace('"backup": null', "") and not any(answer["official"] for answer in answers)


def test_the_last_practice_days_show_the_official_models_forecast_on_the_live_page_and_the_backups_on_the_record():
    now, days = service.midnight("2026-12-30") + timedelta(hours=2), ("2026-12-29", "2026-12-30")
    def pages(now, *there, backups=days):
        read = files(both(official(*there), *backups) | {service.CITY: json.dumps(known_city(now))})
        page = service.live(read, now)
        return page, [(day["date"], day["hours"][0]["q50"], day["backup"]) for day in page["days"]], {day["day"]: (day["band"][0][1], day["backup"], day["state"]) for day in record.record(read, now)["newest"]}
    page, live, kept = pages(now, days[1])
    assert live == [("2026-12-30", 5300, None)] and page["official"] and page["next"] == "Tomorrow's forecast comes by about 11 AM."
    assert kept == {"2026-12-29": (5200, None, "practice"), "2026-12-30": (5200, "The backup model's forecast, as on every practice day. The Live page shows the main model's.", "practice")}
    _, live, kept = pages(now + timedelta(hours=8), days[1], backups=(*days, "2026-12-31"))
    assert [day[1:] for day in live] == [(5300, None), (5200, "This forecast is from Gridcast's backup model. The main model's usually comes before 11\u00a0AM and replaces it.")]
    assert kept["2026-12-31"][1] is None  # the Live page shows the same one
    _, _, kept = pages(now + timedelta(days=1), days[1], backups=(*days, "2026-12-31"))
    assert kept["2026-12-30"][1] == "The backup model's forecast, as on every practice day. The Live page showed the main model's."


def test_from_then_on_the_days_of_2026_are_a_replay_with_its_model():
    now, days = service.midnight("2026-12-31") + timedelta(hours=12), ("2026-12-30", "2026-12-31", "2027-01-01")
    read = files(both(official(*days), *days) | {service.CITY: json.dumps(known_city(now))})
    page = service.live(read, now)
    assert [(day["date"], day["hours"][0]["q50"], day["backup"]) for day in page["days"]] == [("2026-12-31", 5300, None), ("2027-01-01", 5300, None)] and page["official"]
    assert all(answer["official"] for answer in (service.scores(read), record.record(read, now), real.real(read))) and service.method(read)["together"]
    assert [letter["public"]["official"] for letter in record.record(read, now)["newest"]] == [True, False, False]  # the first day of the test, and two of practice
    said = service.scores(read)
    assert said["summary"] == ("Gridcast's forecasts for January to November 2026 were made afterward. Their average miss was 15% smaller than a simple rule's and 18% smaller than the grid operator's. "
                               "There was no clear difference in the busiest hours.")
    assert said["limits"][0] == service.LIMIT and "It missed by 119\u00a0megawatts on average, 4% less than the simple rule. It was finished before it was scored on 2026" in said["limits"][1]
    assert [group["gridcast_mw"] for group in said["groups"]] == [106, 77, 184, 302] and said["hottest"] == {"days": 14, "inside_90": 77}
    assert said["months"]["words"] == "All three missed by the most in July."  # and not how often Gridcast was the closest
    seen = real.real(read)
    assert seen["limit"] == service.REPLAY and "On this day, Gridcast was closer than the simple rule and the grid operator." in [day["words"] for month in seen["months"] for day in month["days"]]
    whole = record.days(read, 2026, now)
    assert whole["how"] == "replayed" and whole["all"]["miss"] == {"gridcast": 106, "operator": 130, "simple_rule": 125}
    assert record.record(read, now)["past"]["title"] == "Most of 2026, forecast afterward"
    together = service.method(read)["together"]
    assert together["of_2026"] == {"gridcast": 106, "backup": 119, "simple_rule": 125}
    assert [together["held"][n]["held"][2] for n in (0, -1)] == [93, 77] and together["kinds"][0]["miss"] == [14.8, 10.8, 19.4]


def test_the_replay_and_the_test_are_on_the_same_days_against_the_same_two():
    read = files({})
    for name in (service.TESTS, service.CURVES):
        test, replay = (json.loads(read(each))["days"] for each in (name, service.REPLAYED[name]))
        assert [day["day"] for day in test] == [day["day"] for day in replay] and len(test) == 334
        if name == service.TESTS:
            assert all(abs(one["mean_miss_mw"][who] - other["mean_miss_mw"][who]) < 0.01 and one["hours"] == other["hours"] for one, other in zip(test, replay) for who in ("operator", "simple_rule"))


def test_a_practice_day_keeps_the_name_of_the_model_that_forecast_it():
    now, days = service.midnight("2027-01-02") + timedelta(hours=12), ("2026-12-30", "2026-12-31", "2027-01-01")
    seen = {day: json.loads(local.read(service.PAST))["days"]["2026-01-05"] for day in days[:2]}
    read = files(both(official(*days), *days) | {service.CITY: json.dumps(known_city(now)), service.LEDGER: ledger(*days), service.DAYS: json.dumps(seen)})
    december = [day for day in real.real(read)["months"][11]["days"]]
    assert december and all(day["made"].startswith("This forecast was practice for the 2027 test, by the model that is now the backup.") for day in december)
    early = files(both(official(days[1]), days[1]) | {service.PUBLIC: json.dumps({service.OFFICIAL: {}}), service.CITY: json.dumps(known_city(now))})
    assert service.live(early, service.midnight(days[1]) + timedelta(hours=6))["next"] == "Tomorrow's forecast comes by about 11 AM."


def test_which_days_count_follows_from_the_backups_forecast():
    now, days = service.midnight("2027-01-05") + timedelta(hours=12), ("2027-01-01", "2027-01-02", "2027-01-03")
    left_out = b"".join(json.dumps({"day": day, "counts": False, "why": "not on GitHub before the day began", "so_far": {}}).encode() + b"\n" for day in days[:1])
    read = files(both(official(*days), days[0], days[2]) | {service.DAILY: left_out})
    first, second = record.letters(read, "2027-01", now)["days"][:2]
    assert first["why"] == "Not counted: the backup model's forecast wasn't on public record before the day began." and first["public"]["official"]
    assert second["why"] == "This day doesn't count. The test also needs a forecast by the backup model, and there was none." and second["band"][0][1] == 5300  # and the other model's shows


@pytest.mark.parametrize("fault, words", [
    ({"record.jsonl": b'{"day": "2027-02-05", "made": "10:00", "model": "frozen", "previous_line_sha256": "0"}\n'}, "Line 1 of the forecasts of record"),
    ({"days/2027-02-05.10.json": b"{}"}, "days/2027-02-05.10.json is not the one in the public list"), ({"days/2027-02-05.10.json": None}, "days/2027-02-05.10.json of the official forecasts is not on GitHub"),
    ({"latest.json": own("2027-02-05", middle=53)}, "holds numbers that can't be right")])
def test_a_damaged_official_file_is_refused(fault, words):
    with pytest.raises(ValueError, match=words):
        both(official("2027-02-05", **fault), "2027-02-05")


def test_the_daily_scores_say_on_how_many_days_the_backup_stood_in():
    lines = [json.loads(line) for line in daily_scores(*[(80, 90, 85)] * 10).splitlines()]
    for n, line in enumerate(lines):
        line["record"] = "frozen" if n < 2 else "combined"
        line["mean_miss_mw"][service.BACKUP], line["so_far"]["mean_miss_mw"][service.BACKUP] = 81, 81.2
    scores = lambda some: b"".join(json.dumps(line).encode() + b"\n" for line in some)
    assert _daily(scores(lines[:1]))["words"].endswith("On 1\u00a0day Gridcast's main model had no usable forecast in time, so its backup's forecast was scored.") and "On 2\u00a0days Gridcast's main" in _daily(scores(lines))["words"]
    assert set(_daily(scores(lines))["so_far"]) == {*service.WHO, "days"}  # a fourth number is for technical readers only
    backup = lambda some: service.method(files({service.DAILY: scores(some)}))["backup"]
    assert backup(lines) == {"days": 10, "stood_in": 2, "backup": 81, "gridcast": 80, "operator": 90, "simple_rule": 85} and backup(lines[:9]) is None
    assert "backup" not in _daily(daily_scores((80, 90, 85)))["words"]


def beside(*days, wrong=None):
    """The list of the operator's and the simple rule's forecasts, and its files, made up."""
    hours = [{"start": "", "hour": hour, "operator": 5100, "simple_rule": 5150} for hour in range(24)]
    lines, all_files, before = [], {"others_by_hour_2026.json": json.dumps({"days": [{"day": "2026-07-01", "hours": hours}]}).encode()}, None
    for day in days:
        name = f"days/{day}.json"
        all_files[name] = json.dumps({"day": day, "hours": hours}).encode()
        line = json.dumps({"day": day, "file": name, "file_sha256": hashlib.sha256(all_files[name]).hexdigest(), "previous_line_sha256": before}).encode()
        before = hashlib.sha256(line).hexdigest()
        lines.append(line + b"\n")
        if day == wrong:
            all_files[name] += b" "
    return b"".join(lines), all_files


def test_the_two_other_forecasts_are_read_once_and_shown_only_when_a_day_is_over():
    listed, saved = beside("2026-12-25", "2026-12-26")
    asked = []
    got = record.other_days(listed, {}, lambda name: asked.append(name) or saved[name])
    assert asked == ["others_by_hour_2026.json", "days/2026-12-25.json", "days/2026-12-26.json"] and got["2026-12-25"]["hours"] == [[5100, 5150]] * 24
    assert record.other_days(listed, got, None) == got
    with pytest.raises(ValueError, match="days/2026-12-26.json is not the one in the list"):
        record.other_days(*(lambda body, there: (body, {}, there.get))(*beside("2026-12-25", "2026-12-26", wrong="2026-12-26")))
    public, its_files = published("2026-12-25", "2026-12-26")
    read = files({service.LEDGER: ledger("2026-12-25", "2026-12-26"), service.PUBLIC: json.dumps(record.public_days(public, {}, its_files.get)).encode(), service.OTHERS: json.dumps(got).encode()})
    assert [bool(day["others"]) for day in record.letters(read, "2026-12", NOON)["days"]] == [True, False]  # the second is not over
    assert [day["day"] for day in record.letters(read, "2026-07", NOON)["days"] if day["others"]] == ["2026-07-01"]


def test_the_record_shows_the_forecasts_that_are_public():
    saved = ledger("2026-12-25", "2026-12-26", "2026-12-27")
    listed, files = published("2026-12-26", at=30)
    late = record.public_days(listed, {}, files.get)
    listed, files = published("2026-12-27")
    public = json.dumps(late | record.public_days(listed, {}, files.get)).encode()
    newest = record.record(lambda name: {service.PUBLIC: public, service.LEDGER: saved}.get(name) or local.read(name), NOON)["newest"]
    assert [entry["public"] and (entry["public"]["when"], entry["public"]["in_time"]) for entry in newest] == [("Dec 26, 9:42 AM", True), ("Dec 27, 6:00 AM", False), None]
    assert re.fullmatch(r"Forecast peak: \d,\d{3} MW at (\d+ [AP]M|noon|midnight)", newest[0]["peak"]) and len(newest[0]["band"]) == 24 and newest[2]["band"] is None


def in_2027(scores, days, now):
    """The record's files with made-up days from 1 January 2027 on: their scores as in `daily_scores`, and as many forecasts."""
    names = [f"{service.midnight('2027-01-01').date() + timedelta(days=n)}" for n in range(days)]
    listed, files = published(*names)
    seen = {day: {"used": [5250] * 24, "high": 30 + n, "precip": 0, "snow": 0, "kinds": ["freezing"] if n < 3 else [], "unknown": []} for n, day in enumerate(names)}
    made_up = {service.LEDGER: ledger(*names), service.PUBLIC: json.dumps(record.public_days(listed, {}, files.get)).encode(), service.DAILY: daily_scores(*scores), service.DAYS: json.dumps(seen).encode()}
    return lambda name: made_up.get(name) or local.read(name)


def test_the_days_of_2027_have_the_scores_of_the_test_and_no_number_of_our_own():
    now = datetime(2027, 1, 14, 17, tzinfo=timezone.utc)
    read = in_2027([(80, 90, 85)] * 9 + ["not on GitHub before the day began", None], 14, now)
    got = record.days(read, 2027, now)
    assert [day["state"] for day in got["days"]] == ["scored"] * 9 + ["none"] * 2 + ["wait"] * 3
    assert [got["days"][n]["why"] for n in (9, 10, 11, 13)] == ["Not counted: Gridcast's forecast wasn't on public record before the day began.", "No score.", "No score yet. It can take a few days.", None]
    later = now + timedelta(days=9)
    assert [record.days(in_2027([(80, 90, 85)] * 9, 23, later), 2027, later)["days"][n]["why"] for n in (9, 21)] == ["No score yet. The score is late.", "No score yet. It can take a few days."]
    assert got["all"] == {"days": 9, "miss": None} and got["months"][0] == {"over": False, "days": 9, "miss": None}  # an average needs ten scored days
    read = in_2027([(80, 90, 85)] * 9 + [(180, 90, 85)], 14, now)
    got = record.days(read, 2027, now)
    assert got["all"] == {"days": 10, "miss": {"gridcast": 90, "operator": 90, "simple_rule": 85}} and got["kinds"]["freezing"] == {"days": 3, "miss": None}
    old = record.days(read, 2026, now)
    assert old["all"]["days"] == 334 and old["all"] == record.days(local.read, 2026, NOON)["all"]  # the two years are never averaged together
    letter = record.letters(read, "2027-01", now)["days"][0]
    assert letter["used"] == [5250] * 24 and letter["score"] == {"gridcast": 80, "operator": 90, "simple_rule": 85}
    assert set(letter) == {"day", "title", "state", "why", "weather", "kinds", "score", "sunrise", "sunset", "over", "saved", "public", "band", "peak", "used", "trial", "others", "backup"}  # nothing is worked out from what the city used, nor from the two other forecasts


def test_the_days_of_2026_are_those_of_the_test():
    got = record.days(local.read, 2026, NOON)
    assert {day["state"] for day in got["days"][:334]} == {"scored"} and got["days"][334]["day"] == service.BEGINS and got["days"][334]["state"] == "practice"
    assert got["all"] == {"days": 334, "miss": {"gridcast": 119, "operator": 130, "simple_rule": 125}}
    assert got["months"][6]["miss"] == {"gridcast": 233, "operator": 224, "simple_rule": 235} and got["kinds"]["hot"] == {"days": 12, "miss": {"gridcast": 313, "operator": 322, "simple_rule": 314}}
    july = record.letters(local.read, "2026-07", NOON)["days"]
    assert len(july) == 31 and all(len(day["band"]) == len(day["used"]) == 24 and day["saved"] is None for day in july)


def test_a_changed_line_shows():
    lines = service.entries(ledger("2027-01-01", "2027-01-02", "2027-01-03"))
    assert service.broken(lines) is None
    assert service.broken([lines[0].replace(b"ffff", b"0000"), *lines[1:]]) == 2
    assert service.broken(lines[1:]) == 1


def test_the_public_ledger_fits_together():
    assert service.broken(service.entries(local.read(service.LEDGER))) is None


def test_the_app_carries_the_newest_answers(monkeypatch):
    monkeypatch.setattr(local, "read_own", lambda file: json.dumps({service.OFFICIAL: {}}).encode())  # the numbers of the model that makes the forecasts now
    carried, now = json.loads(local.SAVED.read_text(encoding="utf-8")), json.loads(json.dumps(local.saved()))
    for each in (carried, now):
        each["real"]["months"][11]["days"] = []  # December's practice days are new every day
    assert carried == now, "Run: python app/api/local.py --save"


def test_the_words_are_plain():
    """Stock words of adverts and of writing by AI, and dashes for drama. The app says what is so, without praise."""
    stock = re.compile("delve|leverag|harness|unlock|unleash|empower|elevat|streamlin|seamless|effortless|crucial|pivotal|landscape|journey|"
                       "ecosystem|tapestry|testament|showcas|underscor|cutting-edge|state-of-the-art|game-chang|honest|robust|\u2014", re.I)
    texts = [*(Path(module.__file__) for module in (service, record, real, kinds)), *local.SAVED.parent.rglob("*.ts*")]
    assert len(texts) > 10
    assert {file.name: found for file in texts if (found := stock.findall(file.read_text(encoding="utf-8")))} == {}


# On this computer ------------------------------------------------------------------------------------------------------

@pytest.fixture
def address(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("the app")
    (tmp_path / "record.html").write_text("the app")
    monkeypatch.setattr(local, "WEBSITE", tmp_path)
    monkeypatch.setattr(local.Handler, "log_message", lambda *args: None)
    server = ThreadingHTTPServer(("127.0.0.1", 0), local.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_the_local_service_answers_and_shows_the_app(address):
    for route in set(local.ROUTES) - {"/api/live"}:  # that one asks the internet
        with urllib.request.urlopen(address + route) as answer:
            assert json.load(answer)
    for page in ("/", "/record"):
        with urllib.request.urlopen(address + page) as answer:
            assert answer.read() == b"the app"


@pytest.mark.parametrize("path", ["/api/nothing", "/missing.js", "/../local.py", "/%2e%2e/local.py"])
def test_the_local_service_gives_out_nothing_else(address, path):
    with pytest.raises(urllib.error.HTTPError, match="404"):
        urllib.request.urlopen(address + path)


# On Amazon -------------------------------------------------------------------------------------------------------------

DATA = [areas.AREAS, areas.USUAL, service.OUT_BEFORE, service.YEAR, service.PAST, service.SCORES, service.HOTTEST, service.TESTS, service.CURVES, *service.REPLAYED.values(), *service.EARLIER.values(), service.ADDS, service.TOGETHER]  # what never changes by itself


class Bucket(dict):
    """The four things that aws.py asks of a bucket."""
    def Object(self, key):
        return types.SimpleNamespace(get=lambda: {"Body": types.SimpleNamespace(read=lambda: self[key])}, put=lambda Body: self.update({key: Body}))

    @property
    def objects(self):
        return types.SimpleNamespace(filter=lambda Prefix: [types.SimpleNamespace(key=key) for key in self if key.startswith(Prefix)])


@pytest.fixture
def aws(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", socket.getaddrinfo)  # aws.py changes it, and it is put back after the test
    bucket = Bucket({name: local.read(name) for name in (*DATA, service.LEDGER)})
    boto3 = types.SimpleNamespace(resource=lambda kind: types.SimpleNamespace(Bucket=lambda name: bucket))
    monkeypatch.setitem(sys.modules, "boto3", boto3)
    monkeypatch.setenv("BUCKET", "data")
    monkeypatch.delitem(sys.modules, "aws", raising=False)
    import aws
    return aws


def test_amazon_gives_the_same_answers_as_this_computer(aws):
    for route in ("/api/year", "/api/real", "/api/scores", "/api/method", "/api/letters/2026-07"):
        answer = aws.api({"rawPath": route}, None)
        assert answer["statusCode"] == 200 and json.loads(answer["body"]) == json.loads(json.dumps(local.ROUTES[route]()))
    assert json.loads(aws.api({"rawPath": "/api/record"}, None)["body"])["days"] >= 3
    assert json.loads(aws.api({"rawPath": "/api/daily"}, None)["body"])["so_far"] is None  # although the bucket has no such file yet
    assert aws.api({"rawPath": "/api/ledger.jsonl"}, None)["statusCode"] == 404


def test_an_answer_takes_each_file_from_the_bucket_once(aws, monkeypatch):
    aws.bucket[service.DAILY], aws.bucket[service.PUBLIC], taken, read = daily_scores(*[(80, 90, 85)] * 20), b"{}", [], aws.read
    monkeypatch.setattr(aws, "read", lambda name: taken.append(name) or read(name))
    for route in ("/api/daily", "/api/record", "/api/real", "/api/scores"):  # with a line for each day of the year, the first took half a minute
        taken.clear()
        assert aws.api({"rawPath": route}, None)["statusCode"] == 200 and len(taken) == len(set(taken))


@pytest.mark.parametrize("ask", [lambda aws: aws.fetch("https://a.test"), lambda aws: city.get("https://a.test")[0]])
def test_a_server_that_takes_no_connection_is_asked_once_more(aws, monkeypatch, ask):
    faults, waited = [urllib.error.URLError("refused")], []

    def urlopen(request, timeout):
        if faults:
            raise faults.pop()
        return contextlib.nullcontext(types.SimpleNamespace(read=lambda: b"here", headers={"Content-Encoding": None, "Last-Modified": None}))

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(city.time, "sleep", waited.append)
    assert ask(aws) == b"here" and waited == [city.PAUSE]
    faults += [urllib.error.URLError("refused")] * 2
    with pytest.raises(urllib.error.URLError, match="refused"):  # twice in a row: the next hourly run tries again
        ask(aws)
    faults += [urllib.error.HTTPError("https://a.test", 404, "Not Found", {}, None)]
    with pytest.raises(urllib.error.HTTPError):  # an answer is an answer
        ask(aws)
    assert waited == [city.PAUSE] * 2


def test_a_slow_server_is_asked_once_more_with_more_time(aws, monkeypatch):
    given = []

    def urlopen(request, timeout):
        given.append(timeout)
        if len(given) % 2:
            raise TimeoutError("timed out")
        return contextlib.nullcontext(types.SimpleNamespace(read=lambda: b"here", headers={"Content-Encoding": None, "Last-Modified": None}))

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(city.time, "sleep", lambda seconds: None)
    assert aws.fetch(city.DAILY.format(2027)) == b"here" and city.get(city.MEASURED)[0] == b"here"
    assert given == [10, 20] * 2 and 2 * (sum(given[:2]) + city.PAUSE) < 90  # Amazon ends the whole hourly run after 120


def test_amazon_asks_for_no_address_that_it_cannot_reach(aws, monkeypatch):
    asked = []
    monkeypatch.setattr(aws, "addresses", lambda *given: asked.append(given) or [])
    with pytest.raises(OSError):
        socket.create_connection(("a.test", 443))  # as Python's own web code does
    assert asked == [("a.test", 443, socket.AF_INET, socket.SOCK_STREAM)]


def test_the_copy_of_the_ledger_only_grows(aws, monkeypatch):
    old = ledger("2027-01-01", "2027-01-02")
    longer = ledger("2027-01-01", "2027-01-02", "2027-01-03")
    aws.bucket[service.LEDGER] = old
    monkeypatch.setattr(aws, "fetch", lambda address: longer)
    assert aws.refresh_ledger() == {"entries": 3}
    assert aws.bucket[service.LEDGER] == longer
    for wrong in (old, ledger("2027-01-01", "2027-01-05", "2027-01-06"), longer + b'{"previous_line_sha256": "0"}\n'):
        monkeypatch.setattr(aws, "fetch", lambda address: wrong)
        with pytest.raises(ValueError, match="so the copy stays"):
            aws.refresh_ledger()
    assert aws.bucket[service.LEDGER] == longer


def test_the_daily_scores_are_copied_from_their_first_day_on(aws, monkeypatch):
    def nothing(address):
        raise urllib.error.HTTPError(address, 404, "Not Found", {}, None)
    monkeypatch.setattr(aws, "fetch", nothing)
    assert aws.refresh_daily() == {"scores": 0} and service.DAILY not in aws.bucket
    monkeypatch.setattr(aws, "fetch", lambda address: daily_scores((80, 90, 85)) if address == aws.DAILY_URL else None)
    assert aws.refresh_daily() == {"scores": 1}
    assert json.loads(aws.api({"rawPath": "/api/daily"}, None)["body"])["days"][0]["gridcast"] == 80
    monkeypatch.setattr(aws, "fetch", lambda address: daily_scores((79, 90, 85), (80, 90, 85)))
    with pytest.raises(ValueError, match="so the copy stays"):
        aws.refresh_daily()
    monkeypatch.setattr(aws, "fetch", nothing)
    with pytest.raises(urllib.error.HTTPError):  # a record that was there and is gone is a fault
        aws.refresh_daily()
    assert aws.bucket[service.DAILY] == daily_scores((80, 90, 85))


FIXED = json.loads(local.read(areas.AREAS))


def spread(day, weather=None, official=True):
    """One day of made-up forecasts, 5,000 MW and one more in each hour, split over the districts."""
    begins, ends = service.midnight(day), service.midnight(f"{datetime.fromisoformat(day) + timedelta(days=1):%Y-%m-%d}")
    hours = {begins + timedelta(hours=h): {"q50": 5000 + h} for h in range(round((ends - begins).total_seconds() / 3600))}
    return areas.split({day: (NOON, hours, official)}, {"measured": weather or {}}, FIXED, NOON)["days"][0]


@pytest.mark.parametrize("day, hours", [("2027-01-06", 24), ("2027-03-14", 23), ("2027-11-07", 25)])
def test_the_districts_add_up_to_the_citys_forecast(day, hours):
    got = spread(day)
    assert got["hours"] == hours and len(got["areas"]) == 58 and "414" not in got["areas"] and "other" not in got["areas"]
    for h in range(hours):
        assert sum(area["mw"][h] for area in got["areas"].values()) + got["other"]["mw"][h] == pytest.approx(5000 + h, abs=3)  # each is rounded to 0.1
    assert min(min(area["mw"]) for area in got["areas"].values()) > 10
    assert (got["basis"], spread(day, official=False)["basis"]) == ("combined", "frozen")


def test_a_day_is_split_by_its_own_weather_and_kind():
    def all_day(day, warm, known=24):
        return {f"{service.midnight(day) + timedelta(hours=h):%Y-%m-%dT%H}": warm for h in range(known)}
    midtown = lambda day, **more: spread(day, **more)["areas"]["105"]["mw"][11]  # noqa: E731
    assert midtown("2027-07-07") > midtown("2027-07-05") > 0.99 * midtown("2027-07-11")  # a workday, the holiday for the 4th, a Sunday
    assert areas.degrees("2027-07-07", all_day("2027-07-07", 82), FIXED["normal"]) == (20, 0)
    assert areas.degrees("2027-01-06", all_day("2027-01-06", 30), FIXED["normal"]) == (0, 25)
    assert areas.degrees("2027-07-07", all_day("2027-07-07", 82, known=17), FIXED["normal"]) == tuple(FIXED["normal"][6])  # too few hours are known
    assert areas.temperatures({"expected": {"a": {"degrees": 50}, "b": {"degrees": 60}}, "measured": {"a": 51.5}}) == {"a": 51.5, "b": 60}


def test_the_fixed_files_of_the_districts_fit_together():
    usual = json.loads(local.read(areas.USUAL))
    assert {*usual["areas"]} == {*usual["homes"]} == {*FIXED["areas"]} - {"other"}
    assert all(len(hours) == 24 and min(hours) > 10 for area in usual["areas"].values() for month in area.values() for hours in month.values())
    for use in FIXED["kinds"].values():
        assert len(use["base"]) == 12 and len(use["cool"]) == 3 and min(min(hours) for month in use["base"] for hours in month) >= 0
    assert all(kind in FIXED["kinds"] and min(amounts) >= 0 for uses in FIXED["areas"].values() for kind, amounts in uses.items())


def test_the_hourly_run_splits_the_newest_forecasts(aws):
    now = datetime.now(timezone.utc)
    today, tomorrow = (str(service.new_york(now).date() + timedelta(days=n)) for n in (0, 1))
    aws.bucket |= {areas.AREAS: local.read(areas.AREAS), service.CITY: json.dumps(known_city(now)).encode()}
    assert aws.refresh_local() == {"districts until": None}  # no forecast yet
    aws.bucket[service.FORECAST] = own(today, tomorrow)
    assert aws.refresh_local() == {"districts until": tomorrow}
    got = json.loads(aws.bucket[areas.LOCAL])
    assert [(day["day"], day["basis"]) for day in got["days"]] == [(today, "frozen"), (tomorrow, "frozen")]
    assert sum(area["mw"][0] for area in got["days"][0]["areas"].values()) + got["days"][0]["other"]["mw"][0] == pytest.approx(5200, abs=3)


def test_each_part_of_the_hourly_run_works_without_the_others(aws, monkeypatch, capsys):
    now = datetime.now(timezone.utc)
    monkeypatch.setattr(aws, "fetch", lambda address: {aws.LEDGER_URL: ledger("2027-01-05"), city.OWN: b"{", city.LIST: b"{}\n", city.PRACTICED: b"", city.OTHERS + "ledger.jsonl": b"{}\n"}.get(address, daily_scores((80, 90, 85))))  # not a continuation, cut off, and not a list
    monkeypatch.setattr(city.gather, "__defaults__", (answers,))
    with pytest.raises(ExceptionGroup) as problems:
        aws.refresh({}, None)
    assert [type(error) for error in problems.value.exceptions] == [ValueError, json.JSONDecodeError, KeyError, KeyError, json.JSONDecodeError, KeyError, OSError, KeyError]
    assert [line.split(":")[0] for line in capsys.readouterr().out.splitlines()] == ["refresh_ledger", "refresh_forecast", "refresh_public", "refresh_official", "refresh_practice", "refresh_others", "refresh_city", "refresh_days"]
    assert service.CITY in aws.bucket and service.DAILY in aws.bucket  # kept all the same
    aws.bucket[service.CITY] = json.dumps(known_city(now)).encode()
    assert json.loads(aws.api({"rawPath": "/api/live"}, None)["body"])["days"][0]["made"] is None  # a rough estimate, although the bucket has no forecast yet


def test_the_newest_forecasts_are_copied_and_a_damaged_file_is_not(aws, monkeypatch):
    now = datetime.now(timezone.utc)
    today, tomorrow = (str(service.new_york(now).date() + timedelta(days=n)) for n in (0, 1))
    monkeypatch.setattr(aws, "fetch", lambda address: own(today, tomorrow) if address == city.OWN else None)
    assert aws.refresh_forecast() == {"forecast until": tomorrow}
    aws.bucket[service.CITY] = json.dumps(known_city(now)).encode()
    assert [day["hours"][0]["q50"] for day in json.loads(aws.api({"rawPath": "/api/live"}, None)["body"])["days"]] == [5200, 5200]
    damaged = own(today, tomorrow).replace(b"5200", b"52")
    monkeypatch.setattr(aws, "fetch", lambda address: damaged)
    with pytest.raises(ValueError):
        aws.refresh_forecast()
    assert aws.bucket[service.FORECAST] == own(today, tomorrow)


def test_the_public_forecasts_are_copied_for_the_record(aws, monkeypatch):
    days = ("2026-12-25", "2026-12-26")
    listed, files = published(*days)
    aws.bucket[service.LEDGER] = ledger(*days)  # the real one grows every day, and the page shows only its last week
    monkeypatch.setattr(aws, "now", lambda: NOON)
    monkeypatch.setattr(aws, "fetch", lambda address: listed if address == city.LIST else files[address.removeprefix(city.PUBLIC)])
    assert aws.refresh_public() == {"public until": "2026-12-26"}
    assert [entry["public"]["file"] for entry in json.loads(aws.api({"rawPath": "/api/record"}, None)["body"])["newest"] if entry["public"]] == ["days/2026-12-26.10.json", "days/2026-12-25.10.json"]


def test_the_official_forecasts_stand_beside_the_backups_and_go_with_their_branch(aws, monkeypatch):
    days = ("2027-01-01", "2027-01-02")
    listed, backups = published(*days)
    github = {city.LIST: listed, city.OWN: own(*days), **{city.PUBLIC + name: body for name, body in backups.items()}}
    there, asked = official(*days), []

    def fetch(address):
        asked.append(address)
        if (body := github.get(address) or there(address.removeprefix(city.OFFICIAL))) is None:
            raise urllib.error.HTTPError(address, 404, "", None, None)
        return body
    monkeypatch.setattr(aws, "fetch", fetch)
    def hourly():
        asked.clear()
        return aws.refresh_forecast() | aws.refresh_public() | aws.refresh_official()
    assert hourly() == {"forecast until": days[1], "public until": days[1], "official until": days[1]}
    both = [aws.bucket[name] for name in (service.FORECAST, service.PUBLIC)]
    assert all(service.OFFICIAL in json.loads(body) for body in both)
    hourly()
    assert [aws.bucket[name] for name in (service.FORECAST, service.PUBLIC)] == both and not any("/days/" in address for address in asked)  # each file is read once
    aws.refresh_public()
    assert aws.bucket[service.PUBLIC] == both[1]  # one step alone takes nothing from the other
    there = {}.get
    assert hourly()["official until"] is None and aws.bucket[service.FORECAST] == own(*days) and service.OFFICIAL not in json.loads(aws.bucket[service.PUBLIC])


def test_the_two_other_forecasts_go_when_github_has_them_no_more(aws, monkeypatch):
    listed, saved = beside("2026-12-25")
    monkeypatch.setattr(aws, "fetch", lambda address: (saved | {"ledger.jsonl": listed})[address.removeprefix(city.OTHERS)])
    assert aws.refresh_others() == {"others until": "2026-12-25"}
    july = lambda: json.loads(aws.api({"rawPath": "/api/letters/2026-07"}, None)["body"])["days"][0]["others"]
    assert july() == [[5100, 5150]] * 24

    def answer(code):
        def fails(address):
            raise urllib.error.HTTPError(address, code, "", None, None)
        return fails
    monkeypatch.setattr(aws, "fetch", answer(503))
    with pytest.raises(urllib.error.HTTPError):
        aws.refresh_others()
    assert july()  # a silent GitHub takes nothing down
    monkeypatch.setattr(aws, "fetch", answer(404))
    assert aws.refresh_others() == {"others until": None} and july() is None


def test_each_day_of_the_record_gets_its_weather_and_use(aws, monkeypatch):
    now, first = datetime.now(timezone.utc), service.midnight(service.BEGINS)
    hours = int((now - first).total_seconds()) // 3600
    aws.bucket[service.CITY] = json.dumps({"use": {city.key(first + timedelta(hours=hour)): 5000 for hour in range(-96, hours)}}).encode()
    report = {"results": [{"valid": service.BEGINS, "product": "202612260617-KOKX-CDUS41-CLINYC", "high": 31, "precip": 0.4, "snow": 4.0}]}
    monkeypatch.setattr(aws, "fetch", lambda address: json.dumps(report).encode())
    aws.refresh_days()
    seen = json.loads(aws.bucket[service.DAYS])
    assert seen[service.BEGINS]["kinds"] == ["freezing", "snowy"] and seen[service.BEGINS]["used"] == [5000] * 24
    assert f"{service.new_york(now).date()}" not in seen  # today is not over
    aws.bucket[service.DAYS] = b"{}"
    monkeypatch.setattr(aws, "fetch", lambda address: b"<html>Out of service</html>")
    with pytest.raises(ValueError):  # Amazon's log hears of it
        aws.refresh_days()
    assert json.loads(aws.bucket[service.DAYS])[service.BEGINS]["used"] == [5000] * 24  # and what the city used is there all the same


def test_both_functions_get_all_the_code_they_need():
    setup = (local.ROOT / "app/infra/api.tf").read_text(encoding="utf-8")
    assert 'route_key = "GET /api/{name+}"' in setup and any(path.count("/") > 2 for path in local.ROUTES)  # without the plus, Amazon lets only /api/one-part through
    assert all(f'"{name}"' in setup or f"/{name}" in setup for name in publish.CODE)


# Publishing --------------------------------------------------------------------------------------------------------------

@pytest.fixture
def built(tmp_path, monkeypatch):
    """A built app of one file of each sort, laid out for Amazon."""
    for name in ("+not-found.html", "about.html", "how-it-works.html", "index.html", "accuracy.html", "live.html", "map.html", "record.html", "scores.html", "year.html", "_expo/static/app-1f.js", "_expo/static/js/+not-found-3c.js", "assets/font-2e.ttf"):
        file = tmp_path / "dist" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"new {name}")
    monkeypatch.setattr(local, "WEBSITE", tmp_path / "dist")
    publish.lay_out(tmp_path / "laid out")
    return tmp_path / "laid out"


def test_publishing_sends_everything_but_the_ledger_and_the_pages_last(built, monkeypatch):
    calls = []
    monkeypatch.setattr(publish, "aws", lambda *arguments: calls.append([str(argument) for argument in arguments]))
    publish.publish(built, {"website": "site", "data": "data", "distribution": "D1"})
    assert {file.relative_to(built / "data").as_posix() for file in (built / "data").rglob("*.json")} == {*DATA}
    assert not any("ledger" in argument for call in calls for argument in call)
    copies = [(call[3], call[call.index("--include") + 1]) for call in calls if call[1] == "cp"]
    assert copies == [("s3://data", "*.json"), ("s3://site/_expo/static", "*.js"), ("s3://site/assets", "*.ttf"),
                      ("s3://site", "*.html"), ("s3://site", "*.js"), ("s3://site", "*.ttf")]
    assert all(call[-4:] == ["--exclude", "_expo/static/*", "--exclude", "assets/*"] for call in calls if call[:2] == ["s3", "sync"] and "s3://site" in call)


def test_the_page_for_a_wrong_address_finds_its_script(built):
    """Amazon's storage reads a plus in an address as a space, so it must find the script under that name."""
    assert (built / "website/_expo/static/js/ not-found-3c.js").read_text() == "new _expo/static/js/+not-found-3c.js"


def test_github_may_write_each_data_file_and_starts_when_a_public_one_changes(built):
    files = [file.relative_to(built / "data").as_posix() for file in (built / "data").rglob("*.json")]
    allowed = re.findall(r"aws_s3_bucket\.data\.arn}/([^\"]+)\"", (local.ROOT / "app/infra/publish.tf").read_text(encoding="utf-8"))
    assert not [file for file in files if not any(fnmatch(file, pattern) for pattern in allowed)]
    starts = (local.ROOT / ".github/workflows/app.yml").read_text(encoding="utf-8")
    assert not [file for file in files if (local.ROOT / "data/audit" / file).exists() and f"- data/audit/{file}\n" not in starts]


def test_publishing_stops_at_a_file_whose_type_it_does_not_know(built, monkeypatch):
    monkeypatch.setattr(publish, "aws", lambda *arguments: None)
    (built / "website/film.xyz").write_text("?")
    with pytest.raises(KeyError, match="xyz"):
        publish.publish(built, {"website": "site", "data": "data", "distribution": "D1"})


def test_publishing_notices_an_old_version(built, monkeypatch):
    monkeypatch.setattr(local.Handler, "log_message", lambda *args: None)
    server = ThreadingHTTPServer(("127.0.0.1", 0), local.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}"
    assert publish.outdated(built, address) == []
    (built / "website/record.html").write_text("newer")
    assert publish.outdated(built, address) == ["/record"]
    server.shutdown()
    server.server_close()
    assert len(publish.outdated(built, address)) == 9
