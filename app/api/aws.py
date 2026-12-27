"""The app's service on Amazon: two small functions that AWS Lambda runs, and the bucket they read.

`api` answers the app's requests. `refresh` runs once an hour: it copies the public ledger from GitHub into the bucket, so
that the app shows each new forecast's entry. boto3 comes with Lambda, so nothing has to be installed.
"""
import json
import os
import urllib.request
from datetime import datetime, timezone

import boto3

import service

LEDGER_URL = "https://raw.githubusercontent.com/asarkar17812/gridcast/main/forecasts/ledger.jsonl"
bucket = boto3.resource("s3").Bucket(os.environ["BUCKET"])


def read(name):
    return bucket.Object(name).get()["Body"].read()


ROUTES = {
    "/api/examples": lambda: service.examples(read, [item.key for item in bucket.objects.filter(Prefix="examples/")]),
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


def refresh(event, context):
    """The record only ever grows. A ledger that changes or loses an old line, or does not fit together, is refused."""
    old, new = read(service.LEDGER), fetch()
    if not new.startswith(old):
        raise ValueError("GitHub's ledger does not continue the copy here, so the copy stays")
    if number := service.broken(service.entries(new)):
        raise ValueError(f"Entry {number} of GitHub's ledger does not fit the one before it, so the copy stays")
    if new != old:
        bucket.Object(service.LEDGER).put(Body=new)
    return {"entries": len(service.entries(new)), "new": len(service.entries(new)) - len(service.entries(old))}
