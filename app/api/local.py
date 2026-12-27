"""The app's service on this computer, reading this repository. It needs nothing but Python 3.10 or newer.

    python app/api/local.py          http://127.0.0.1:8000, reachable from this computer only
    python app/api/local.py --lan    also from a phone on the same network, to try the app there
    python app/api/local.py --save   only writes the answers that the app carries with it, after they have changed

Once the app is built (see ../README.md), the first address shows it too.
"""
import json
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import service

ROOT = Path(__file__).resolve().parents[2]
WEBSITE = Path(__file__).resolve().parents[1] / "client" / "dist"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css", ".json": "application/json",
         ".ico": "image/x-icon", ".png": "image/png", ".svg": "image/svg+xml", ".ttf": "font/ttf"}
FOLDERS = {"examples": ROOT / "demo" / "fixtures", "ledger.jsonl": ROOT / "forecasts"}  # everything else: data/audit


def read(name):
    folder, _, file = name.rpartition("/")
    return (FOLDERS.get(folder or name, ROOT / "data" / "audit") / file).read_bytes()


def example_names():
    return [f"examples/{path.name}" for path in FOLDERS["examples"].glob("????-??-??.json")]


ROUTES = {
    "/api/examples": lambda: service.examples(read, example_names()),
    "/api/scores": lambda: service.scores(read),
    "/api/record": lambda: service.record(read, datetime.now(timezone.utc)),
}


SAVED = Path(__file__).resolve().parents[1] / "client" / "src" / "saved.json"


def saved():
    """What changes only with a new version of the app. The app shows it at once, also without a connection."""
    return {name: ROUTES[f"/api/{name}"]() for name in ("examples", "scores")}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ROUTES:
            return self.answer(200, ".json", json.dumps(ROUTES[path]()).encode())
        # A requested path is only compared with the files that are there, never turned into a file name.
        files = {f"/{file.relative_to(WEBSITE).as_posix()}": file for file in WEBSITE.rglob("*") if file.is_file()}
        file = files.get("/index.html" if path == "/" else path) or files.get(f"{path}.html")  # /scores is the file scores.html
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
