"""Immutable, content-addressed raw downloads with an append-only manifest.

A re-download whose bytes are unchanged writes nothing new; changed bytes are
kept next to the old ones, so source revisions stay visible.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[3]
BRONZE = ROOT / "data" / "bronze"
SILVER = ROOT / "data" / "silver"
USER_AGENT = "Mozilla/5.0 (compatible; data-audit/0.1)"
_lock = threading.Lock()


def manifest_path(source: str) -> Path:
    return BRONZE / source / "manifest.jsonl"


def read_jsonl(path: Path) -> list[tuple[bytes, dict]]:
    """Every readable line with its record. A line cut off by a crash or a full disk is not a record."""
    out = []
    for line in path.read_bytes().splitlines() if path.exists() else []:
        try:
            out.append((line, json.loads(line.decode("utf-8-sig"))))
        except ValueError:
            continue
    return out


def append_jsonl(path: Path, record: dict) -> None:
    """Add one line and force it to disk. If the last line was cut off, start a new one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab+") as f:
        if f.tell():
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                f.write(b"\n")
        f.write(json.dumps(record).encode() + b"\n")
        f.flush()
        os.fsync(f.fileno())


def read_manifest(source: str) -> list[dict]:
    return [record for _, record in read_jsonl(manifest_path(source))]


def latest(source: str, key: str) -> dict | None:
    rows = [r for r in read_manifest(source) if r["key"] == key]
    return rows[-1] if rows else None


def get(url: str, params: dict | None = None, attempts: int = 4) -> requests.Response:
    """GET, retrying connection errors, 429 and 5xx. Other 4xx fail at once."""
    for attempt in range(attempts):
        try:
            r = requests.get(url, params=params, timeout=90, headers={"User-Agent": USER_AGENT})
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                return r
            error: Exception = requests.HTTPError(f"{r.status_code} for {url}")
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError) as exc:
            error = exc
        time.sleep(2**attempt)
    raise error


def _intact(path: Path, body: bytes) -> bool:
    """A power cut can leave a file empty or full of zeros that the list already names."""
    return path.exists() and path.read_bytes() == body


def store(source: str, key: str, suffix: str, response: requests.Response) -> dict:
    body = response.content
    sha = hashlib.sha256(body).hexdigest()
    with _lock:
        previous = latest(source, key)
        path = BRONZE / source / key / f"{sha[:12]}{suffix}"
        if previous and previous["sha256"] == sha and _intact(ROOT / previous["path"], body):
            return previous
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:  # on disk before the list names it
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        if previous and previous["sha256"] == sha:
            return previous
        row = {
            "key": key,
            "url": response.url,
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha,
            "bytes": len(body),
            "last_modified": response.headers.get("Last-Modified") or response.headers.get("Date"),  # the second can only look later
            "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        append_jsonl(manifest_path(source), row)
        return row
