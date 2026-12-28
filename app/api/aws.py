"""The app's service on Amazon: two small functions that AWS Lambda runs, and the bucket they read.

`api` answers the app's requests. `refresh` runs once an hour: it copies the public ledger from GitHub into the bucket, so
that the app shows each new forecast's entry, does the same with Gridcast's newest forecasts and with the daily scores of
2027, gathers the weather and the city's electricity use for the live page, and notes for the record page what each day was like. boto3 comes with Lambda, so nothing has to be
installed.
"""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

import boto3

import city
import kinds
import record
import service

LEDGER_URL = "https://raw.githubusercontent.com/asarkar17812/gridcast/main/forecasts/ledger.jsonl"
DAILY_URL = "https://raw.githubusercontent.com/asarkar17812/gridcast/score-record/ledger.jsonl"
bucket = boto3.resource("s3").Bucket(os.environ["BUCKET"])


NEW = (service.FORECAST, service.PUBLIC, service.DAILY, service.DAYS)  # what the hourly run makes. Before its first time, it is empty


def known(name):
    return any(item.key == name for item in bucket.objects.filter(Prefix=name))


def read(name):
    return b"" if name in NEW and not known(name) else bucket.Object(name).get()["Body"].read()


def now():
    return datetime.now(timezone.utc)


ROUTES = {
    "/api/examples": lambda: service.examples(read, [item.key for item in bucket.objects.filter(Prefix="examples/")]),
    "/api/live": lambda: service.live(read, now()),
    "/api/year": lambda: service.year(read),
    "/api/scores": lambda: service.scores(read),
    "/api/method": lambda: service.method(read),
    "/api/daily": lambda: service.daily(read),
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
    with urllib.request.urlopen(address, timeout=20) as response:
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


def refresh_forecast():
    new = fetch(city.OWN)
    days = service.forecasts(new)  # a damaged file stops here, and the copy stays
    bucket.Object(service.FORECAST).put(Body=new)
    return {"forecast until": max(days, default=None)}


def refresh_public():
    days = record.public_days(fetch(city.LIST), json.loads(read(service.PUBLIC) or b"{}"), lambda name: fetch(city.PUBLIC + name))
    bucket.Object(service.PUBLIC).put(Body=json.dumps(days).encode())
    return {"public until": max(days, default=None)}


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


def refresh(event, context):
    """Each of the six runs whatever happens to the others. What went wrong stands in Amazon's log, and Amazon tries again."""
    done, problems = {}, []
    for step in (refresh_ledger, refresh_forecast, refresh_public, refresh_daily, refresh_city, refresh_days):
        try:
            done |= step()
        except Exception as error:
            print(f"{step.__name__}: {type(error).__name__}: {error}")  # Amazon's log shows only that something in the group failed
            problems.append(error)
    if problems:
        raise ExceptionGroup("Not everything is up to date", problems)
    return done
