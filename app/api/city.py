"""New York City's electricity use and weather, from two US government services that anyone may use without a key.

    use       https://www.eia.gov/electricity/gridmonitor    each hour of a day, published the next morning (public domain)
    weather   https://www.weather.gov/documentation          Central Park, forecast for each hour (public domain)

What the thermometer in Central Park showed in the past weeks comes from Iowa State University's copy of the same service.
`gather` returns one small file, which aws.py keeps in its bucket and local.py on this computer. Nothing in it is NYISO's file.
"""
import csv
import gzip
import http.client
import io
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

USE = "https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_SUBREGION_{}.csv"
FORECAST = "https://api.weather.gov/gridpoints/OKX/34,45/forecast/hourly"  # the square that holds Central Park
OTHERS = "https://raw.githubusercontent.com/asarkar17812/gridcast/operator-and-rule/"  # the grid operator's forecast and the simple rule's
PRACTICED = "https://raw.githubusercontent.com/asarkar17812/gridcast/main/data/audit/practice_days_2026.json"
PUBLIC = "https://raw.githubusercontent.com/asarkar17812/gridcast/public-forecast/"  # Gridcast's forecasts, from its daily run
OWN, LIST = PUBLIC + "latest.json", PUBLIC + "ledger.jsonl"  # the newest ones, and the list of all
OFFICIAL = "https://raw.githubusercontent.com/asarkar17812/gridcast/public-forecast-combined/"  # the official ones from 2027 on, by another model. Those above are the backup then
MEASURED = ("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=NYC&data=tmpf&{}&{}&tz=Etc/UTC"
            "&format=onlycomma&latlon=no&missing=empty&report_type=3")
DAILY = "https://mesonet.agron.iastate.edu/json/cli.py?station=KNYC&year={}"  # the weather service's report on each day, in the same place
REGION = b"ZONJ"  # New York City, in the names that the files use
WEEKS = 5  # kept of each. The live estimate looks back three weeks and two days


def key(at):
    """The name of the hour that begins at this moment: '2026-12-27T14', in UTC."""
    return f"{at.astimezone(timezone.utc):%Y-%m-%dT%H}"


PAUSE = 5  # seconds


def opened(request, timeout):
    """The answer of a server. One that takes no connection, or is too slow, is asked once more after a moment: Iowa State's often answers then."""
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError:  # that is an answer
        raise
    except (urllib.error.URLError, TimeoutError) as error:
        print(f"Asked again after {getattr(error, 'reason', error)}: {getattr(request, 'full_url', request)}")
    time.sleep(PAUSE)
    return urllib.request.urlopen(request, timeout=max(timeout, 20))


def patience(address):
    """Seconds to wait for a server at first. Iowa State's is often slow, and Amazon ends the whole hourly run after two minutes."""
    return 10 if "mesonet.agron" in address else 25


def get(address, since=None):
    """The file and when it was last changed, or None if it hasn't been since then."""
    headers = {"Accept-Encoding": "gzip", **({"If-Modified-Since": since} if since else {})}
    if address == FORECAST:
        headers["User-Agent"] = "electricity-weather-app/1.0"  # the weather service wants each app to name itself
    try:
        with opened(urllib.request.Request(address, headers=headers), timeout=patience(address)) as response:
            body = response.read()
            return gzip.decompress(body) if response.headers["Content-Encoding"] == "gzip" else body, response.headers["Last-Modified"]
    except urllib.error.HTTPError as error:
        if error.code == 304:
            return None
        raise


def used(body):
    """Megawatts for each hour, from the lines of one region. Each line ends with the end of its hour, in UTC. The city has never used less
    than 3,000 or more than 12,000, so a number far outside is a mistake in the file, and the hour counts as missing."""
    lines = [line.decode() for line in body.splitlines() if REGION in line]
    hours = {}
    for *_, megawatts, _, end in csv.reader(lines):
        if megawatts and 1000 < float(megawatts) < 20000:
            hours[key(datetime.strptime(end, "%m/%d/%Y %I:%M:%S %p").replace(tzinfo=timezone.utc) - timedelta(hours=1))] = int(float(megawatts))
    return hours


def halves(now):
    """The half year we are in, and the one before while the new file is still short."""
    def name(at):
        return f"{at.year}_{'Jan_Jun' if at.month < 7 else 'Jul_Dec'}"
    return list(dict.fromkeys([name(now - timedelta(weeks=WEEKS)), name(now)]))


def measured(body):
    """Degrees Fahrenheit, read at nine minutes to each full hour."""
    return {key(datetime.fromisoformat(row["valid"]).replace(tzinfo=timezone.utc)): float(row["tmpf"])
            for row in csv.DictReader(io.StringIO(body.decode())) if row["tmpf"]}


def sky(words, chance):
    """What the picture shows. Rain or snow only if it is more likely than not."""
    words = words.lower()
    if chance >= 50 and any(word in words for word in ("snow", "flurries", "sleet", "ice", "freezing", "wintry")):
        return "snow"
    if chance >= 50 and "thunder" in words:
        return "storm"
    if chance >= 50 and any(word in words for word in ("rain", "showers", "drizzle", "storm")):
        return "rain"
    return "clear" if any(word in words for word in ("clear", "sunny", "partly")) and "mostly cloudy" not in words else "clouds"


def expected(body):
    hours = {}
    for hour in json.loads(body)["properties"]["periods"]:
        words, chance = re.sub(r"\bChance (?!Of\b)", "Chance Of ", hour["shortForecast"]), (hour["probabilityOfPrecipitation"] or {}).get("value") or 0
        hours[key(datetime.fromisoformat(hour["startTime"]))] = {"degrees": hour["temperature"], "words": words, "sky": sky(words, chance)}
    return hours


def gather(old, now, get=get):
    """The newest of everything, and what went wrong. Where a service doesn't answer, what was known before stays."""
    new, problems = json.loads(json.dumps(old or {"changed": {}, "use": {}, "measured": {}, "expected": {}})), []

    def use(half):
        if answer := get(USE.format(half), new["changed"].get(half)):
            body, changed = answer
            new["use"] |= used(body)
            if changed:
                new["changed"][half] = changed

    def thermometer():
        first = min(now - timedelta(days=2), datetime.fromisoformat(f"{max(new['measured'])}:00+00:00")) if new["measured"] else now - timedelta(weeks=WEEKS)
        days = [f"year{i}={at.year}&month{i}={at.month}&day{i}={at.day}" for i, at in enumerate((first, now + timedelta(days=1)), start=1)]
        new["measured"] |= measured(get(MEASURED.format(*days))[0])

    def forecast():
        new["expected"] |= expected(get(FORECAST)[0])

    for step in (*(lambda half=half: use(half) for half in halves(now)), thermometer, forecast):
        try:
            step()
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as error:  # an answer can also break off
            problems.append(f"{type(error).__name__}: {error}")
    oldest = key(now - timedelta(weeks=WEEKS))
    for name in ("use", "measured", "expected"):
        new[name] = {hour: new[name][hour] for hour in sorted(new[name]) if hour >= oldest}
    new["changed"] = {half: new["changed"][half] for half in halves(now) if half in new["changed"]}
    return new, problems
