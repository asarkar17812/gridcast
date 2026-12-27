"""The app's service on Amazon: two small functions that AWS Lambda runs, and the bucket they read.

`api` answers the app's requests. `refresh` runs once an hour: it copies the public ledger from GitHub into the bucket, so
that the app shows each new forecast's entry, and gathers the city's electricity use and weather for the live page. boto3
comes with Lambda, so nothing has to be installed.
"""
import json
import os
import urllib.request
from datetime import datetime, timezone

import boto3

import city
import service

LEDGER_URL = "https://raw.githubusercontent.com/asarkar17812/gridcast/main/forecasts/ledger.jsonl"
bucket = boto3.resource("s3").Bucket(os.environ["BUCKET"])


def read(name):
    return bucket.Object(name).get()["Body"].read()


ROUTES = {
    "/api/examples": lambda: service.examples(read, [item.key for item in bucket.objects.filter(Prefix="examples/")]),
    "/api/live": lambda: service.live(read, datetime.now(timezone.utc)),
    "/api/year": lambda: service.year(read),
    "/api/scores": lambda: service.scores(read),
    "/api/record": lambda: service.record(read, datetime.now(timezone.utc)),
}


def api(event, context):
    route = ROUTES.get(event["rawPath"])
    return {
        "statusCode": 200 if route else 404,
        # Five minutes: copies near the visitor answer most requests, and a new entry still shows soon.
        "headers": {"content-type": "application/json", "cache-control": "public, max-age=300"},
        "body": json.dumps(route() if route else {"error": "not found"}),
    }


def fetch():
    with urllib.request.urlopen(LEDGER_URL, timeout=20) as response:
        return response.read()


def refresh_ledger():
    """The record only ever grows. A ledger that changes or loses an old line, or does not fit together, is refused."""
    old, new = read(service.LEDGER), fetch()
    if not new.startswith(old):
        raise ValueError("GitHub's ledger does not continue the copy here, so the copy stays")
    if number := service.broken(service.entries(new)):
        raise ValueError(f"Entry {number} of GitHub's ledger does not fit the one before it, so the copy stays")
    if new != old:
        bucket.Object(service.LEDGER).put(Body=new)
    return {"entries": len(service.entries(new)), "new": len(service.entries(new)) - len(service.entries(old))}


def refresh_city():
    known = any(item.key == service.CITY for item in bucket.objects.filter(Prefix=service.CITY))
    new, problems = city.gather(json.loads(read(service.CITY)) if known else None, datetime.now(timezone.utc))
    bucket.Object(service.CITY).put(Body=json.dumps(new).encode())
    if problems:
        raise OSError("; ".join(problems))
    return {"use until": max(new["use"], default=None)}


def refresh(event, context):
    """Each of the two runs whatever happens to the other. What went wrong stands in Amazon's log, and Amazon tries again."""
    done, problems = {}, []
    for step in (refresh_ledger, refresh_city):
        try:
            done |= step()
        except Exception as error:
            problems.append(error)
    if problems:
        raise ExceptionGroup("Not everything is up to date", problems)
    return done
