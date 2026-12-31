"""The app's service on Amazon: two small functions that AWS Lambda runs, and the bucket they read.

`api` answers the app's requests. `refresh` runs once an hour: it copies the public ledger from GitHub into the bucket, so
that the app shows each new forecast's entry, does the same with Gridcast's newest forecasts and with the daily scores of
2027, of the practice days before it and with the two other forecasts of the record page, gathers the weather and the city's electricity use for the live page, notes for the record page what each day was
like, and splits the forecasts over the city's districts for the local map. boto3 comes with Lambda, so nothing has to be installed.
"""
import json
import os
import socket
import urllib.error
from datetime import datetime, timezone

import boto3

import areas
import city
import kinds
import real
import record
import service

LEDGER_URL = "https://raw.githubusercontent.com/asarkar17812/gridcast/main/forecasts/ledger.jsonl"
DAILY_URL = "https://raw.githubusercontent.com/asarkar17812/gridcast/score-record/ledger.jsonl"
bucket = boto3.resource("s3").Bucket(os.environ["BUCKET"])

# The functions have no IPv6. Python would try such an address last and report only that, and the real fault would stay hidden
addresses = socket.getaddrinfo
socket.getaddrinfo = lambda host, port, family=0, *rest, **more: addresses(host, port, socket.AF_INET, *rest, **more)


NEW = (service.FORECAST, service.PUBLIC, service.DAILY, service.DAYS, service.PRACTICED, service.OTHERS, areas.LOCAL)  # what the hourly run makes. Before its first time, it is empty


def known(name):
    return any(item.key == name for item in bucket.objects.filter(Prefix=name))


def read(name):
    return b"" if name in NEW and not known(name) else bucket.Object(name).get()["Body"].read()


def now():
    return datetime.now(timezone.utc)


ROUTES = {
    "/api/live": lambda: service.live(read, now()),
    "/api/year": lambda: service.year(read),
    "/api/real": lambda: real.real(read),
    "/api/scores": lambda: service.scores(read),
    "/api/method": lambda: service.method(read),
    "/api/daily": lambda: service.daily(read, now()),
    "/api/record": lambda: record.record(read, now()),
    **{f"/api/days/{year}": lambda year=year: record.days(read, year, now()) for year in record.YEARS},
    **{f"/api/letters/{month}": lambda month=month: record.letters(read, month, now()) for month in record.MONTHS},
}


def api(event, context):
    route = ROUTES.get(event["rawPath"])
    return {
        "statusCode": 200 if route else 404,
        # Five minutes: copies near the visitor answer most requests, and a new entry still shows soon.
        "headers": {"content-type": "application/json", "cache-control": "public, max-age=300"},
        "body": json.dumps(route() if route else {"error": "not found"}),
    }


def fetch(address):
    with city.opened(address, timeout=20) as response:
        return response.read()


def copy(name, old, new):
    """A record only ever grows. One that changes or loses an old line, or does not fit together, is refused."""
    if not new.startswith(old):
        raise ValueError(f"GitHub's {name} does not continue the copy here, so the copy stays")
    if number := service.broken(service.entries(new)):
        raise ValueError(f"Line {number} of GitHub's {name} does not fit the one before it, so the copy stays")
    if new != old:
        bucket.Object(name).put(Body=new)
    return len(service.entries(new))


def refresh_ledger():
    return {"entries": copy(service.LEDGER, read(service.LEDGER), fetch(LEDGER_URL))}


def refresh_daily():
    try:
        new = fetch(DAILY_URL)
    except urllib.error.HTTPError as error:
        if error.code != 404 or known(service.DAILY):
            raise
        return {"scores": 0}  # the first comes on 2 January 2027
    return {"scores": copy(service.DAILY, read(service.DAILY), new)}


def _beside(name, new):
    """The backup model's forecasts change, and the official model's in the same file stay until refresh_official."""
    kept = {each: value for each, value in json.loads(read(name) or b"{}").items() if each == service.OFFICIAL}
    bucket.Object(name).put(Body=json.dumps(new | kept).encode())


def refresh_forecast():
    new = fetch(city.OWN)
    days = service.forecasts(new)  # a damaged file stops here, and the copy stays
    _beside(service.FORECAST, json.loads(new))
    return {"forecast until": max(days, default=None)}


def refresh_public():
    days = record.public_days(fetch(city.LIST), json.loads(read(service.PUBLIC) or b"{}"), lambda name: fetch(city.PUBLIC + name))
    _beside(service.PUBLIC, days)
    return {"public until": max(days, default=None)}


def fetch_if_there(address):
    try:
        return fetch(address)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise


def refresh_official():
    names = service.FORECAST, service.PUBLIC
    new = record.with_official(*(json.loads(read(name) or b"{}") for name in names), lambda name: fetch_if_there(city.OFFICIAL + name))
    for name, each in zip(names, new):
        bucket.Object(name).put(Body=json.dumps(each).encode())
    return {"official until": max(new[1].get(service.OFFICIAL, {}), default=None)}


def refresh_practice():
    """How far off the forecasts of the practice days were. The file on GitHub grows until 1 January 2027."""
    new = fetch(city.PRACTICED)
    days = json.loads(new)["days"]
    bucket.Object(service.PRACTICED).put(Body=new)
    return {"practice days": len(days)}


def refresh_others():
    """The two other forecasts of the record page. Once their list is gone from GitHub, the copy here goes too, and the lines with it."""
    try:
        listed = fetch(city.OTHERS + "ledger.jsonl")
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        days = {}
    else:
        days = record.other_days(listed, json.loads(read(service.OTHERS) or b"{}"), lambda name: fetch(city.OTHERS + name))
    bucket.Object(service.OTHERS).put(Body=json.dumps(days, separators=(",", ":")).encode())
    return {"others until": max(days, default=None)}


def refresh_city():
    new, problems = city.gather(json.loads(read(service.CITY)) if known(service.CITY) else None, now())
    bucket.Object(service.CITY).put(Body=json.dumps(new).encode())
    if problems:
        raise OSError("; ".join(problems))
    return {"use until": max(new["use"], default=None)}


def refresh_days():
    """What the city used on each day of the record, and what kind of day it was."""
    old, weather, at = json.loads(read(service.DAYS) or b"{}"), {}, now()
    for year in kinds.years(old, at):
        weather |= kinds.reported(fetch(city.DAILY.format(year)))
    days = kinds.follow(old, json.loads(read(service.CITY))["use"], weather, at)
    bucket.Object(service.DAYS).put(Body=json.dumps(days).encode())
    return {"days until": max(days, default=None)}


def refresh_local():
    """The forecasts of today and tomorrow, split over the city's districts. It needs nothing from outside."""
    new = areas.make(read, now())
    bucket.Object(areas.LOCAL).put(Body=json.dumps(new, separators=(",", ":")).encode())
    return {"districts until": max((day["day"] for day in new["days"]), default=None)}


def refresh(event, context):
    """Each of the ten runs whatever happens to the others. What went wrong stands in Amazon's log, and Amazon tries again."""
    done, problems = {}, []
    for step in (refresh_ledger, refresh_forecast, refresh_public, refresh_official, refresh_daily, refresh_practice, refresh_others, refresh_city, refresh_days, refresh_local):
        try:
            done |= step()
        except Exception as error:
            print(f"{step.__name__}: {type(error).__name__}: {error}")  # Amazon's log shows only that something in the group failed
            problems.append(error)
    if problems:
        raise ExceptionGroup("Not everything is up to date", problems)
    return done
