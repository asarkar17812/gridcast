"""python -m pytest app/api      needs pytest; boto3 is replaced by a stand-in, so nothing is sent anywhere."""
import hashlib
import json
import re
import sys
import threading
import types
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import local
import publish
import service

NOON = datetime(2026, 12, 26, 17, tzinfo=timezone.utc)  # in New York


def ledger(*days, late=()):
    """A ledger that fits together: one main line a day, made at 9:30 AM the day before, or a minute too late."""
    lines, before = [], None
    for day in days:
        made = service.midnight(day) + (timedelta(minutes=1) if day in late else -timedelta(hours=14.5))
        line = json.dumps({"day": day, "set": "main", "made_at": service.new_york(made).isoformat(), "forecast_sha256": "f" * 64, "previous_line_sha256": before})
        before = hashlib.sha256(line.encode()).hexdigest()
        lines.append(line.encode() + b"\n")
    return b"".join(lines)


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


def test_the_example_days_are_ready_to_show():
    days = service.examples(local.read, local.example_names())["days"]
    assert [day["date"] for day in days] == list(service.DAYS)  # an ordinary day first, the clock changes last
    assert [day["name"] for day in days if day["odd"]] == ["Clocks go forward", "Clocks go back"]
    assert [day["name"] for day in days if day["caution"]] == ["Hot summer day", "Storm in summer"]
    assert "14 days expected to be busiest" in days[1]["caution"] and "75% of the time" in days[1]["caution"]
    for day in days:
        names = [hour["name"] for hour in day["hours"]]
        assert len(set(names)) == len(names) in (23, 24, 25)  # no two hours of a day share a name
        assert day["hours"][day["peak"]]["q50"] == max(hour["q50"] for hour in day["hours"])
        assert f"{sum(not hour['outside'] for hour in day['hours'])}" in day["verdict"]
    autumn = next(day for day in days if day["date"] == "2026-11-01")
    assert [hour["name"] for hour in autumn["hours"]][:4] == ["12 AM", "1 AM EDT", "1 AM EST", "2 AM"]


def test_a_day_that_is_not_marked_as_made_up_stops_everything():
    day = json.loads(local.read(local.example_names()[0]))
    for wrong in ({"simulated": False}, {"simulated": "true"}, {"source": "NYISO"}):
        with pytest.raises(ValueError, match="made up"):
            service.examples(lambda name: local.read(name) if name == service.HOTTEST else json.dumps(day | wrong), ["examples/x.json"])


def test_the_scores_are_the_ones_in_the_readme():
    got = service.scores(local.read)
    assert [(g["name"], g["operator_mw"], g["gridcast_mw"], g["verdict"]) for g in got["groups"]] == [
        ("All hours", 130, 119, "8% smaller misses"),
        ("Outside summer", 104, 90, "14% smaller misses"),
        ("Summer (June to August)", 197, 196, "No clear difference"),
        ("Busiest 5% of hours", 317, 325, "No clear difference"),
    ]
    assert got["summary"] == ("The grid operator's forecast missed by 130 megawatts on average, and Gridcast by 119. "
                              "Overall, its misses were 8% smaller. In summer, there was no clear difference.")
    assert got["simple_rule"] == {"verdict": "4% smaller misses", "interval": "3 to 6% smaller"}
    assert (got["inside_90"], got["hottest"]) == (89, {"days": 14, "inside_90": 75})


@pytest.mark.parametrize("gain, verdict, interval", [
    ([0.08, 0.04, 0.13], "8% smaller misses", "4 to 13% smaller"),
    ([-0.08, -0.13, -0.04], "8% larger misses", "4 to 13% larger"),
    ([0.08, -0.01, 0.13], "No clear difference", "1% larger to 13% smaller"),
    ([0.02, -0.001, 0.04], "No clear difference", "the same to 4% smaller"),
])
def test_smaller_is_said_only_if_the_whole_interval_says_so(gain, verdict, interval):
    assert service._change(gain) == {"verdict": verdict, "interval": interval}


def test_the_record_says_whether_tomorrow_is_in():
    before = service.record(lambda name: ledger("2026-12-25", "2026-12-26"), NOON)
    assert before["tomorrow"] == {"title": "Sunday, December 27, 2026", "made": None}
    after = service.record(lambda name: ledger("2026-12-25", "2026-12-26", "2026-12-27"), NOON)
    assert after["tomorrow"]["made"] == "Dec 26, 9:30 AM"
    assert after["last"] == "The newest real forecast is for Sunday, December 27. It was saved on Saturday, December 26 at 9:30 AM, New York time."
    assert (after["days"], after["missed"], after["broken"], after["newest"][0]["day"]) == (3, 0, None, "2026-12-27")


def test_the_record_counts_gaps_and_late_days_and_leaves_out_a_line_still_being_written():
    saved = ledger("2027-01-01", "2027-01-03", "2027-01-04", late=["2027-01-03"]) + b'{"day": "2027-01-05", "set": "ma'
    got = service.record(lambda name: saved, NOON)
    assert (got["days"], got["entries"], got["missed"]) == (3, 3, 2)  # the 2nd is missing and the 3rd came a minute late
    empty = service.record(lambda name: b"", NOON)
    assert (empty["days"], empty["last"]) == (0, None)


def test_a_changed_line_shows():
    lines = service.entries(ledger("2027-01-01", "2027-01-02", "2027-01-03"))
    assert service.broken(lines) is None
    assert service.broken([lines[0].replace(b"ffff", b"0000"), *lines[1:]]) == 2
    assert service.broken(lines[1:]) == 1


def test_the_public_ledger_fits_together():
    assert service.broken(service.entries(local.read(service.LEDGER))) is None


def test_the_app_carries_the_newest_answers():
    assert json.loads(local.SAVED.read_text(encoding="utf-8")) == json.loads(json.dumps(local.saved())), "Run: python app/api/local.py --save"


def test_the_words_are_plain():
    """Stock words of adverts and of writing by AI, and dashes for drama. The app says what is so, without praise."""
    stock = re.compile("delve|leverag|harness|unlock|unleash|empower|elevat|streamlin|seamless|effortless|crucial|pivotal|landscape|journey|"
                       "ecosystem|tapestry|testament|showcas|underscor|cutting-edge|state-of-the-art|game-chang|honest|robust|\u2014", re.I)
    texts = [Path(service.__file__), *(local.SAVED.parent.rglob("*.ts*")), *local.EXAMPLES.values()]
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
    for route in local.ROUTES:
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

class Bucket(dict):
    """The four things that aws.py asks of a bucket."""
    def Object(self, key):
        return types.SimpleNamespace(get=lambda: {"Body": types.SimpleNamespace(read=lambda: self[key])}, put=lambda Body: self.update({key: Body}))

    @property
    def objects(self):
        return types.SimpleNamespace(filter=lambda Prefix: [types.SimpleNamespace(key=key) for key in self if key.startswith(Prefix)])


@pytest.fixture
def aws(monkeypatch):
    bucket = Bucket({name: local.read(name) for name in (*local.example_names(), service.SCORES, service.HOTTEST, service.LEDGER)})
    boto3 = types.SimpleNamespace(resource=lambda kind: types.SimpleNamespace(Bucket=lambda name: bucket))
    monkeypatch.setitem(sys.modules, "boto3", boto3)
    monkeypatch.setenv("BUCKET", "data")
    monkeypatch.delitem(sys.modules, "aws", raising=False)
    import aws
    return aws


def test_amazon_gives_the_same_answers_as_this_computer(aws):
    for route in ("/api/examples", "/api/scores"):
        answer = aws.api({"rawPath": route}, None)
        assert answer["statusCode"] == 200 and json.loads(answer["body"]) == json.loads(json.dumps(local.ROUTES[route]()))
    assert json.loads(aws.api({"rawPath": "/api/record"}, None)["body"])["days"] >= 3
    assert aws.api({"rawPath": "/api/ledger.jsonl"}, None)["statusCode"] == 404


def test_the_copy_of_the_ledger_only_grows(aws, monkeypatch):
    old = ledger("2027-01-01", "2027-01-02")
    longer = ledger("2027-01-01", "2027-01-02", "2027-01-03")
    aws.bucket[service.LEDGER] = old
    monkeypatch.setattr(aws, "fetch", lambda: longer)
    assert aws.refresh({}, None) == {"entries": 3, "new": 1}
    assert aws.bucket[service.LEDGER] == longer
    for wrong in (old, ledger("2027-01-01", "2027-01-05", "2027-01-06"), longer + b'{"previous_line_sha256": "0"}\n'):
        monkeypatch.setattr(aws, "fetch", lambda: wrong)
        with pytest.raises(ValueError, match="so the copy stays"):
            aws.refresh({}, None)
    assert aws.bucket[service.LEDGER] == longer


# Publishing --------------------------------------------------------------------------------------------------------------

@pytest.fixture
def built(tmp_path, monkeypatch):
    """A built app of one file of each sort, laid out for Amazon."""
    for name in ("+not-found.html", "about.html", "index.html", "record.html", "scores.html", "_expo/static/app-1f.js", "assets/font-2e.ttf"):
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
    assert {file.relative_to(built / "data").as_posix() for file in (built / "data").rglob("*.json")} == {
        *local.example_names(), service.SCORES, service.HOTTEST}
    assert not any("ledger" in argument for call in calls for argument in call)
    copies = [(call[3], call[call.index("--include") + 1]) for call in calls if call[1] == "cp"]
    assert copies == [("s3://data", "*.json"), ("s3://site/_expo/static", "*.js"), ("s3://site/assets", "*.ttf"),
                      ("s3://site", "*.html"), ("s3://site", "*.js"), ("s3://site", "*.ttf")]
    assert all(call[-4:] == ["--exclude", "_expo/static/*", "--exclude", "assets/*"] for call in calls if call[:2] == ["s3", "sync"] and "s3://site" in call)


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
    (built / "website/scores.html").write_text("newer")
    assert publish.outdated(built, address) == ["/scores"]
    server.shutdown()
    server.server_close()
    assert len(publish.outdated(built, address)) == 6
