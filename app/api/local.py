"""The app's service on this computer, reading this repository. It needs nothing but Python 3.10 or newer.

    python app/api/local.py          http://127.0.0.1:8000, reachable from this computer only
    python app/api/local.py --lan    also from a phone on the same network, to try the app there
    python app/api/local.py --save   only writes the answers that the app carries with it, after they have changed

Once the app is built (see ../README.md), the first address shows it too. What is new every day comes from the internet, at most once
an hour, and is kept in .city.json, .forecast.json, .public.json, .others.json and .days.json. The daily scores of 2027 show if a copy of them lies
in .score.jsonl, and drafts of the map page's numbers, if there are any, from
.local.json, .outages.json and .past_outages.json.
"""
import json
import sys
import urllib.error
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import areas
import city
import kinds
import real
import record
import service

ROOT = Path(__file__).resolve().parents[2]
WEBSITE = Path(__file__).resolve().parents[1] / "client" / "dist"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css", ".json": "application/json",
         ".ico": "image/x-icon", ".png": "image/png", ".svg": "image/svg+xml", ".ttf": "font/ttf", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}
NOW = Path(__file__).with_name(".city.json")  # electricity use and weather, asked for at most once an hour
OWN = Path(__file__).with_name(".forecast.json")  # Gridcast's forecasts, the same
PUBLIC = Path(__file__).with_name(".public.json")  # those of the record, the same
DAYS = Path(__file__).with_name(".days.json")  # and what its days were like
OTHERS = Path(__file__).with_name(".others.json")  # and the two other forecasts


def official(name):
    """A file of the official model's, or None if there is none on GitHub."""
    try:
        return city.get(city.OFFICIAL + name)[0]
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise


def old(file):
    return not file.exists() or datetime.now(timezone.utc).timestamp() - file.stat().st_mtime > 3600


def read_own(file):
    """Gridcast's forecasts: the newest ones, and those of the record. In both files the official model's stand beside the backup model's."""
    if old(OWN) or old(PUBLIC):
        kept = json.loads(PUBLIC.read_bytes()) if PUBLIC.exists() else {}
        try:
            public = record.public_days(city.get(city.LIST)[0], kept, lambda name: city.get(city.PUBLIC + name)[0])
            new = record.with_official(json.loads(city.get(city.OWN)[0]), kept | public, official)
        except (OSError, ValueError) as error:
            print(f"Gridcast's forecasts: {error}")
        else:
            OWN.write_text(json.dumps(new[0]), encoding="utf-8")
            PUBLIC.write_text(json.dumps(new[1]), encoding="utf-8")
    return file.read_bytes() if file.exists() else b""


def read_others():
    if old(OTHERS):
        kept = OTHERS.read_bytes() if OTHERS.exists() else b"{}"
        try:
            kept = json.dumps(record.other_days(city.get(city.OTHERS + "ledger.jsonl")[0], json.loads(kept), lambda name: city.get(city.OTHERS + name)[0])).encode()
        except (OSError, ValueError) as error:
            print(f"The two other forecasts: {error}")
        OTHERS.write_bytes(kept)
    return OTHERS.read_bytes()


def read_city():
    now = datetime.now(timezone.utc)
    if old(NOW):
        new, problems = city.gather(json.loads(NOW.read_bytes()) if NOW.exists() else None, now)
        NOW.write_text(json.dumps(new), encoding="utf-8")
        print(*problems, sep="\n", end="")
    return NOW.read_bytes()


def read_days():
    if old(DAYS):
        kept, now, weather = json.loads(DAYS.read_bytes()) if DAYS.exists() else {}, datetime.now(timezone.utc), {}
        try:
            for year in kinds.years(kept, now):
                weather |= kinds.reported(city.get(city.DAILY.format(year))[0])
        except (OSError, ValueError) as error:
            print(f"The daily reports: {error}")
        DAYS.write_text(json.dumps(kinds.follow(kept, json.loads(read_city())["use"], weather, now)), encoding="utf-8")
    return DAYS.read_bytes()


def read_draft(name):
    """Numbers of the map page that are not online, for whoever works on it."""
    file = Path(__file__).with_name(f".{name}")
    return file.read_bytes() if file.exists() else b""


def read(name):
    if name == service.DAYS:
        return read_days()
    if name == service.CITY:
        return read_city()
    if name == service.FORECAST:
        return read_own(OWN)
    if name == service.PUBLIC:
        return read_own(PUBLIC)
    if name == service.DAILY:
        file = Path(__file__).with_name(".score.jsonl")
        return file.read_bytes() if file.exists() else b""
    if name == service.OTHERS:
        return read_others()
    if name in (service.LOCAL, service.OUTAGES, service.OUT_BEFORE):
        return read_draft(name)
    if name == service.PRACTICED:
        file = ROOT / "data/audit/practice_days_2026.json"
        return file.read_bytes() if file.exists() else b""
    if name == areas.LOCAL:
        return json.dumps(areas.make(read, datetime.now(timezone.utc))).encode()
    if name in (areas.AREAS, areas.USUAL, service.YEAR, service.PAST):
        return Path(__file__).with_name(name).read_bytes()
    return (ROOT / ("forecasts" if name == service.LEDGER else "data/audit") / name).read_bytes()


ROUTES = {
    "/api/live": lambda: service.live(read, datetime.now(timezone.utc)),
    "/api/local": lambda: service.by_district(read, datetime.now(timezone.utc), drafts=True),
    "/api/outages": lambda: service.outages(read, datetime.now(timezone.utc), drafts=True),
    "/api/year": lambda: service.year(read),
    "/api/real": lambda: real.real(read),
    "/api/scores": lambda: service.scores(read),
    "/api/method": lambda: service.method(read),
    "/api/daily": lambda: service.daily(read, datetime.now(timezone.utc)),
    "/api/record": lambda: record.record(read, datetime.now(timezone.utc)),
    **{f"/api/days/{year}": lambda year=year: record.days(read, year, datetime.now(timezone.utc)) for year in record.YEARS},
    **{f"/api/letters/{month}": lambda month=month: record.letters(read, month, datetime.now(timezone.utc)) for month in record.MONTHS},
}


SAVED = Path(__file__).resolve().parents[1] / "client" / "src" / "saved.json"


def saved():
    """What changes only with a new version of the app. The app shows it at once, also without a connection."""
    return {name: ROUTES[f"/api/{name}"]() for name in ("real", "year", "scores", "method")}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ROUTES:
            return self.answer(200, ".json", json.dumps(ROUTES[path]()).encode())
        # A requested path is only compared with the files that are there, never turned into a file name.
        files = {f"/{file.relative_to(WEBSITE).as_posix()}": file for file in WEBSITE.rglob("*") if file.is_file()}
        file = files.get("/index.html" if path == "/" else path) or files.get(f"{path}.html")  # /record is the file record.html
        if file:
            return self.answer(200, file.suffix, file.read_bytes())
        if (lost := files.get("/+not-found.html")) and not path.startswith("/api/"):
            return self.answer(404, ".html", lost.read_bytes())
        self.answer(404, ".json", b'{"error": "not found"}')

    def answer(self, status, kind, body):
        self.send_response(status)
        self.send_header("content-type", TYPES.get(kind, "application/octet-stream"))
        self.send_header("content-length", str(len(body)))
        self.send_header("cache-control", "no-store")
        self.send_header("access-control-allow-origin", "*")  # while developing, the app comes from another port
        self.end_headers()
        self.wfile.write(body)


def main(options):
    if "--save" in options:
        return SAVED.write_text(json.dumps(saved(), indent=1) + "\n", encoding="utf-8")
    host = "0.0.0.0" if "--lan" in options else "127.0.0.1"
    print("Gridcast's service: http://127.0.0.1:8000" + (" (and for phones on this network)" if host == "0.0.0.0" else ""))
    ThreadingHTTPServer((host, 8000), Handler).serve_forever()


if __name__ == "__main__":
    main(sys.argv[1:])
