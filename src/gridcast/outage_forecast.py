"""The daily forecast of reports to 311 that there is no electricity, by community district, for the site's map page.

It gives the chance that people in at least two different buildings of a district report it, for today, tomorrow and the day after, and
beside each the usual chance of the district at that time of year. docs/power_outages.md says what these chances are worth and what they are not.

A small function on Amazon runs this file with outages.json, the weights, beside it (infra/outages.yaml), so it needs nothing but Python itself.
gridcast/outages.py is the same method for tables of many days, with which it was tested; tests/test_outages.py holds the two together.

    python src/gridcast/outage_forecast.py            the forecast as it would be made now
    python src/gridcast/outage_forecast.py 2026-07-02 as it would have been made on the morning of that day
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

NEW_YORK, UTC = ZoneInfo("America/New_York"), timezone.utc
STATIONS = ("KLGA", "KJFK", "KNYC", "KEWR")
BLEND = "https://noaa-nbm-grib2-pds.s3.amazonaws.com/blend.{0:%Y%m%d}/{0:%H}/text/blend_nbstx.t{0:%H}z"  # NOAA's public bucket
CITY = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"  # 311 Service Requests, NYC Open Data
AGENT = {"User-Agent": "daily-forecast/1.0"}
BOROUGHS = {"MANHATTAN": "1", "BRONX": "2", "BROOKLYN": "3", "QUEENS": "4", "STATEN ISLAND": "5"}
DISTRICTS = tuple(f"{b}{n:02d}" for b, count in (("1", 12), ("2", 12), ("3", 18), ("4", 14), ("5", 3)) for n in range(1, count + 1))
AHEAD = (0, 1, 2)  # today, tomorrow, the day after
RUNS = (6, 7)  # the weather run of the morning, by its hour in UTC: that of 6, as in the test since May 2026, or else the next
KNOWN = 2  # days before today up to which the reports are complete
TOP = 0.2  # chances from here on ran too high in the test, so the site says "20% or more"
EVENT = "People in at least two different buildings in the district reported to 311 that they had no electricity"
SOURCES = "NYC Open Data (311 Service Requests) and the National Weather Service (National Blend of Models)"

# --- asking the two sources ---------------------------------------------------------------


def ask(address: str, headers: dict | None = None, method: str = "GET"):
    """The answer's body and headers. A server that is busy or takes no connection is asked again, twice."""
    for wait in (3, 10, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(address, headers=AGENT | (headers or {}), method=method), timeout=60) as reply:
                return reply.read(), reply.headers
        except urllib.error.HTTPError as error:
            if wait is None or error.code not in (429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if wait is None:
                raise
        time.sleep(wait)


HEADER = re.compile(rb"^ ?(\S+) +NBM +(?:V\S+ +)?NBS GUIDANCE +(\d+)/(\d+)/(\d{4}) +(\d{2})00 UTC", re.M)


def block(address: str, size: int, station: str, step: int = 8000) -> str:
    """The station's lines. The file holds every station of the country in the order of their names, so a few small parts lead to it."""
    part = lambda start, length: ask(address, {"Range": f"bytes={start}-{min(start + length, size) - 1}"})[0]  # noqa: E731
    want, low, high = station.encode(), 0, size
    while high - low > step:
        middle = (low + high) // 2
        text = part(middle, step)
        seen = HEADER.search(text, text.find(b"\n") + 1)
        low, high = (low, middle) if seen is None or seen.group(1) > want else (middle, high)
    text = part(low, 3 * step)
    heads = list(HEADER.finditer(text))
    for head, after in zip(heads, [*(h.start() for h in heads[1:]), len(text)]):
        if head.group(1) == want:
            return text[head.start() : after].decode("ascii")
    raise ValueError(f"{station} is not in {address}")


def bulletins(day: date) -> list[str] | None:
    """The four stations' forecasts from the run of that morning. None if there is no such run."""
    for hour in RUNS:
        address = BLEND.format(datetime(day.year, day.month, day.day, hour))
        try:
            size = int(ask(address, method="HEAD")[1]["Content-Length"])
        except urllib.error.HTTPError as error:
            if error.code in (403, 404):
                continue
            raise
        return [block(address, size, station) for station in STATIONS]


def records(**question) -> str:
    return ask(f"{CITY}?" + urllib.parse.urlencode({f"${k}": v for k, v in question.items()}))[0].decode()


def reports(today: date) -> str:
    """Every report of the last year up to the last complete day, as lines with the day, the district and the building."""
    first, end = today - timedelta(days=KNOWN + 364), today - timedelta(days=KNOWN - 1)
    newest = records(select="max(created_date) as newest", where=f"created_date >= '{today - timedelta(days=7)}'")
    if newest.splitlines()[-1].strip('"')[:10] < f"{end}":
        raise ValueError(f"the city's records don't reach {end} yet")
    where = f"agency='HPD' and upper(complaint_type)='ELECTRIC' and upper(descriptor)='POWER OUTAGE' and created_date >= '{first}' and created_date < '{end}'"
    return records(select="unique_key,created_date,community_board,bbl,latitude,longitude", where=where, order="unique_key", limit=200_000)


# --- what they say, in the nine terms of the weather and the six of the reports ------------


def hours(text: str) -> dict[datetime, dict]:
    """One station's forecast by its hour in UTC, in °F, knots, inches and percent, as gridcast.outages.bulletin_rows has it."""
    lines = text.splitlines()
    month, day, year, hour = map(int, HEADER.search(lines[0].encode()).groups()[1:])
    run = datetime(year, month, day, hour, tzinfo=UTC)
    rows = {line[1:4]: line[5:] for line in lines[1:] if len(line) > 5}
    count = len(rows["FHR"].rstrip()) // 3

    def values(name: str) -> list[float | None]:
        cells = (rows.get(name, "")[3 * i : 3 * i + 3].strip() for i in range(count))
        return [float(c) if re.fullmatch(r"-?\d+", c) else None for c in cells]

    out = {}
    for ahead, tmp, dpt, gust, rain, thunder, snow, ice in zip(*(values(n) for n in ("FHR", "TMP", "DPT", "GST", "Q06", "T03", "PSN", "PZR"))):
        inches = None if rain is None or rain >= 900 else rain / 100
        out[run + timedelta(hours=ahead)] = {
            "tmp": tmp, "felt": None if tmp is None or dpt is None else 0.6 * tmp + 0.4 * dpt, "gust": None if gust is None else 1.23 * gust, "thunder": thunder,
            "rain": inches, "snow": None if inches is None else inches * (snow or 0) / 100, "ice": None if inches is None else inches * (ice or 0) / 100}
    return out


def daily(new: list[dict], old: list[dict] | None) -> dict[date, dict]:
    """The days' weather, averaged over the stations. What the newest run no longer gives of today comes from that of the day before."""
    stations = []
    for i, now in enumerate(new):
        before = {at: v for at, v in old[i].items() if at <= min(now)} if old else {}
        both = {at: {k: now.get(at, {}).get(k) if now.get(at, {}).get(k) is not None else before.get(at, {}).get(k) for k in ("tmp", "felt", "gust", "thunder", "rain", "snow", "ice")} for at in {*now, *before}}
        days: dict = {}
        for at, v in both.items():  # rain counts for the day of the middle of its six hours, thunder of its three
            for names, back in ((("tmp", "felt", "gust"), 0.02), (("rain", "snow", "ice"), 3), (("thunder",), 1.5)):
                into = days.setdefault((at - timedelta(hours=back)).astimezone(NEW_YORK).date(), {})
                for name in names:
                    if v[name] is not None:
                        into.setdefault(name, []).append(v[name])
        stations.append({d: {"felt": max(v["felt"], default=None) if "felt" in v else None, "coldest": min(v["tmp"]), **{k: max(v[k]) if k in v else None for k in ("gust", "thunder")},
                             **{k: math.fsum(v[k]) if k in v else None for k in ("rain", "snow", "ice")}} for d, v in days.items() if len(v.get("tmp", ())) >= 6})
    out = {}
    for d in {d for s in stations for d in s}:
        have = {k: [s[d][k] for s in stations if d in s and s[d][k] is not None] for k in ("felt", "coldest", "gust", "thunder", "rain", "snow", "ice")}
        if all(have.values()):
            out[d] = {k: statistics.fmean(v) for k, v in have.items()}
    return out


def weather(today: date, runs: dict[date, list[dict] | None]) -> dict[int, dict]:
    """The weather of today, tomorrow and the day after. Heat builds up in cables and buildings, so the two days before count in it."""
    if not runs.get(today):
        raise ValueError(f"no weather run of the morning of {today}")
    made = {back: daily(runs[d], runs.get(d - timedelta(days=1))) for back in AHEAD if runs.get(d := today - timedelta(days=back))}
    out = {}
    for h in AHEAD:
        day = today + timedelta(days=h)
        w = made[0][day]  # a day that the newest run doesn't hold stops here
        felt = lambda back: made.get(max(back - h, 0), {}).get(day - timedelta(days=back), w)["felt"]  # noqa: E731, B023
        out[h] = w | {"warmth": 0.7 * w["felt"] + 0.2 * felt(1) + 0.1 * felt(2)}
    return out


def terms(w: dict) -> list[float]:
    up = lambda x: max(x, 0.0)  # noqa: E731
    return [up(w["gust"] - 18) / 10, up(w["gust"] - 32) / 10, up(w["warmth"] - 66) / 6, up(w["warmth"] - 76) / 6, math.log1p(2 * up(w["rain"])),
            w["thunder"] / 40, up(25 - w["coldest"]) / 10, math.log1p(4 * up(w["snow"])), math.log1p(10 * up(w["ice"]))]


def lately(lines: str, today: date) -> tuple[dict[str, dict], dict]:
    """How many buildings a day reported by district, over the last year, 28 and 7 complete days, and in the whole city."""
    last, seen, keys = today - timedelta(days=KNOWN), {}, set()
    for r in csv.DictReader(io.StringIO(lines)):
        place = re.match(r"^(\d\d) (.+)$", r["community_board"] or "")
        area = BOROUGHS.get(place[2], "") + place[1] if place else ""
        back = (last - date.fromisoformat(r["created_date"][:10])).days
        if area in DISTRICTS and 0 <= back < 365 and r["unique_key"] not in keys:
            keys.add(r["unique_key"])
            building = r["bbl"] if r["bbl"] not in ("", "0") else r["latitude"] + r["longitude"]
            seen.setdefault((area, back), set()).add(building)
    count = {k: len(v) for k, v in seen.items()}
    mean = lambda areas, days: sum(n for (a, back), n in count.items() if back < days and a in areas) / days  # noqa: E731
    whole = {"year": mean(DISTRICTS, 365), "week": mean(DISTRICTS, 7), "last": mean(DISTRICTS, 1)}
    if not whole["last"]:
        raise ValueError(f"the city's records hold no report at all for {last}, so they are not complete")
    return {a: {"year": mean({a}, 365), "month": mean({a}, 28), "week": mean({a}, 7)} for a in DISTRICTS}, whole


# --- the chances ----------------------------------------------------------------------------


def usual_terms(day: date, r: dict) -> list[float]:
    turn = 2 * math.pi * (day.timetuple().tm_yday - 1) / 365.25
    return [1.0, math.log(r["year"] + 0.02), math.sin(turn), math.cos(turn), math.sin(2 * turn), math.cos(2 * turn)]


def recent_terms(r: dict, city: dict) -> list[float]:
    return [math.log((r["month"] + 0.05) / (r["year"] + 0.05)), math.log((r["week"] + 0.1) / (r["year"] + 0.1)), math.log((city["week"] + 2) / (city["year"] + 2)), math.log((city["last"] + 4) / (city["year"] + 4))]


def dot(a, b) -> float:
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def chance(line: float, size: float) -> float:
    """That at least two buildings report, where the number of buildings varies as a negative binomial around exp(line)."""
    mean = math.exp(line)
    p = 1 - math.exp(-size * math.log1p(mean / size)) * (1 + mean * size / (size + mean))
    return min(max(p, 1e-4), 1 - 1e-4)


REASONS = {"wind": (0, 1), "heat": (2, 3), "rain": (4,), "thunderstorms": (5,), "cold": (6,), "snow and ice": (7, 8)}


def one_day(day: date, w: dict, by_area: dict, city: dict, weights: dict) -> dict:
    """The chance of every district, the usual one, and what raises the first above the second across the city."""
    now, workday = terms(w), [float(day.weekday() == k) for k in range(6)]
    b = weights["weather"]
    areas, pushes = {}, {name: [] for name in (*REASONS, "recent reports")}
    for a, r in by_area.items():
        usual, recent, i = usual_terms(day, r), recent_terms(r, city), int(a[0]) - 1
        by = [x + y for x, y in zip(b[16:25], b[25 + 9 * i : 34 + 9 * i], strict=True)]  # the weather's weights in this borough
        areas[a] = {"chance": chance(dot(b[:16], [*usual, *workday, *recent]) + dot(by, now), weights["weather_size"]), "usual": chance(dot(weights["usual"], usual), weights["usual_size"])}
        for name, which in REASONS.items():
            pushes[name].append(sum(by[k] * now[k] for k in which))
        pushes["recent reports"].append(dot(b[12:16], recent))
    raised = sum(v["chance"] for v in areas.values()) >= 1.2 * sum(v["usual"] for v in areas.values())
    push = {name: statistics.fmean(v) for name, v in pushes.items()}
    return {"areas": areas, "why": [n for n in sorted(push, key=push.get, reverse=True) if push[n] >= math.log(1.1)] if raised else []}


def forecast(today: date, runs: dict[date, list[str] | None], lines: str, weights: dict) -> dict[date, dict]:
    known = {d: [hours(t) for t in texts] if texts else None for d, texts in runs.items()}
    w, (by_area, city) = weather(today, known), lately(lines, today)
    return {(day := today + timedelta(days=h)): one_day(day, w[h], by_area, city, weights[str(h)]) for h in AHEAD}


def for_site(days: dict[date, dict], made: datetime) -> dict:
    """What the site reads. A chance of 20% or more is given as 0.2 with ``top``, or ``usual_top``: the higher ones were too high in the test."""
    def shown(v: dict) -> dict:
        level = lambda p: max(round(min(p, TOP), 3), 0.001)  # noqa: E731  none is ever 0
        return {"chance": level(v["chance"]), "usual": level(v["usual"]), **({"top": True} if v["chance"] >= TOP else {}), **({"usual_top": True} if v["usual"] >= TOP else {})}
    return {"version": 1, "made": f"{made:%Y-%m-%dT%H:%M:%SZ}", "source": SOURCES,
            "districts": {"event": EVENT, "days": [{"day": f"{d}", "areas": {a: shown(v) for a, v in t["areas"].items()}, "why": t["why"]} for d, t in days.items()]}}


def make(today: date, weights: dict) -> dict[date, dict]:
    """The forecast for today and the two days after, with what is public on the morning of ``today``."""
    mornings = [today - timedelta(days=back) for back in range(4)]
    with ThreadPoolExecutor(4) as pool:
        lines, runs = pool.submit(reports, today), dict(zip(mornings, pool.map(bulletins, mornings)))
        return forecast(today, runs, lines.result(), weights)


WEIGHTS = None  # scripts/outages_on_amazon.py puts them here for Amazon, where the program is one file


def weights() -> dict:
    return WEIGHTS or json.loads(Path(__file__).with_name("outages.json").read_text(encoding="utf-8"))["reports"]


# --- on Amazon --------------------------------------------------------------------------------


def run(event, context):
    """Started a few times each morning. Once the day's forecast is there, a later start does nothing."""
    import os

    import boto3  # comes with Amazon's functions

    now, storage, record = datetime.now(UTC), boto3.client("s3"), os.environ["RECORD"]
    today = now.astimezone(NEW_YORK).date()
    own = f"{today}.json"
    if storage.list_objects_v2(Bucket=record, Prefix=own).get("KeyCount"):
        return {"made before": own}
    days = make(today, weights())
    whole = {"made": f"{now:%Y-%m-%dT%H:%M:%SZ}", "days": {f"{d}": t for d, t in days.items()}}  # as it came out, to be scored later
    text = lambda body: {"Body": json.dumps(body, separators=(",", ":")).encode(), "ContentType": "application/json"}  # noqa: E731
    storage.put_object(Bucket=os.environ["BUCKET"], Key="outages.json", **text(for_site(days, now)))
    storage.put_object(Bucket=record, Key=own, IfNoneMatch="*", **text(whole))  # last, and never over one that is there
    return {"made": own, "city": {f"{d}": round(statistics.fmean(v["chance"] for v in t["areas"].values()), 4) for d, t in days.items()}}


if __name__ == "__main__":
    at = datetime.now(UTC)
    print(json.dumps(for_site(make(date.fromisoformat(sys.argv[1]) if sys.argv[1:] else at.astimezone(NEW_YORK).date(), weights()), at), indent=1))
