"""Puts the newest version of the app on Amazon: its data files, its service, then its website.

    python app/api/publish.py

GitHub does this after each change of the app on `main`, once every test has passed. By hand it needs the built app
(`npm run build` in app/client) and an Amazon sign-in (`aws login`). The places it fills are created by app/infra, and it
asks Terraform's state there for their names, unless the variable AMAZON gives them.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import areas
import local
import service

CODE = ["areas.py", "aws.py", "city.py", "kinds.py", "real.py", "record.py", "service.py"]  # what the two functions run. For their first time, app/infra/api.tf names them too
FOREVER = ["_expo/static", "assets"]  # Expo puts a fingerprint in the names of these files, so they never change


def lay_out(folder):
    """Copy everything into `folder`, under the names it gets on Amazon."""
    shutil.copytree(local.WEBSITE, folder / "website")
    (folder / "website/+not-found.html").rename(folder / "website/not-found.html")
    for file in list((folder / "website").rglob("*+*")):  # its script. Amazon's storage reads the plus in an address as a space
        shutil.copy(file, file.with_name(file.name.replace("+", " ")))
    for name in [areas.AREAS, areas.USUAL, service.OUT_BEFORE, service.YEAR, service.PAST, service.SCORES, service.HOTTEST, service.TESTS, service.CURVES, *service.REPLAYED.values(), *service.EARLIER.values(), service.ADDS, service.TOGETHER]:
        file = folder / "data" / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(local.read(name))
    with zipfile.ZipFile(folder / "code.zip", "w", zipfile.ZIP_DEFLATED) as code:
        for name in CODE:
            code.write(Path(__file__).with_name(name), name)


def aws(*arguments):
    subprocess.run(["aws", *map(str, arguments)], check=True, stdout=subprocess.DEVNULL)


def upload(folder, target, *options):
    """Every file, each with its type. A type that is not in the list stops the upload."""
    for ending in sorted({file.suffix for file in folder.rglob("*") if file.is_file()}):
        aws("s3", "cp", folder, target, "--recursive", "--exclude", "*", "--include", f"*{ending}",
            "--content-type", local.TYPES[ending], *options)


def publish(folder, place):
    website, data = f"s3://{place['website']}", f"s3://{place['data']}"
    upload(folder / "data", data)
    for name in ("gridcast-api", "gridcast-refresh"):
        aws("lambda", "update-function-code", "--function-name", name, "--zip-file", f"fileb://{folder / 'code.zip'}")
        aws("lambda", "wait", "function-updated", "--function-name", name)
    aws("cloudfront", "create-invalidation", "--distribution-id", place["distribution"], "--paths", "/api/*")

    # The pages come last, so that all they ask for is there. Old fingerprinted files stay, for pages still open.
    for name in FOREVER:
        upload(folder / "website" / name, f"{website}/{name}", "--cache-control", "public, max-age=31536000, immutable")
    pages = [option for name in FOREVER for option in ("--exclude", f"{name}/*")]
    upload(folder / "website", website, *pages, "--cache-control", "no-cache")
    aws("s3", "sync", folder / "website", website, "--size-only", "--delete", *pages)


def get(address):
    try:
        with urllib.request.urlopen(address, timeout=30) as response:
            return response.read()
    except urllib.error.URLError:
        return None


def outdated(folder, address):
    """The parts of the public address that do not answer with this version."""
    expected = {
        "/": (folder / "website/index.html").read_bytes(),
        **{f"/{name}": (folder / f"website/{name}.html").read_bytes() for name in ("map", "how-it-works", "record", "about")},
        **{path: json.dumps(local.ROUTES[path]()).encode() for path in ("/api/year", "/api/scores", "/api/method", "/api/letters/2026-07")},
    }
    return [path for path, answer in expected.items() if get(address + path) != answer]


def main():
    if not (local.WEBSITE / "index.html").exists():
        sys.exit("The app is not built yet. Run `npm run build` in app/client first.")
    place = json.loads(os.environ.get("AMAZON") or subprocess.run(
        ["terraform", f"-chdir={local.ROOT / 'app/infra'}", "output", "-raw", "publish"],
        check=True, stdout=subprocess.PIPE).stdout)
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        lay_out(folder)
        publish(folder, place)
        for wait in (0, 5, 10, 20, 40, 60):  # Amazon's copies near the visitor need a moment
            time.sleep(wait)
            old = outdated(folder, place["address"])
            if not old:
                return print(f"Online and checked: {place['address']}")
    sys.exit(f"Uploaded, but {place['address']} does not show this version at {', '.join(old)}")


if __name__ == "__main__":
    main()
