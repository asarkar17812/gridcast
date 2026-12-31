"""Keep the private files a second time in a bucket on Amazon, or send a message to a topic there.

    python scripts/to_amazon.py --bucket NAME/FOLDER          copy every new or changed file of data/ and forecasts/
    python scripts/to_amazon.py --bucket NAME/FOLDER --check  compare the checksum of every file with the one in the bucket
    python scripts/to_amazon.py --alarm TOPIC                 send what comes in on the standard input, for example by e-mail

The files hold NYISO's values, so the bucket must be private. It must also keep old versions: a file that is changed or damaged
here then replaces nothing for good. Amazon works out each file's checksum again on arrival and refuses one that was damaged on the
way. Nothing is ever deleted there. A file that the bucket has and this computer has lost is reported.

It runs in an environment of its own (requirements-amazon.txt), so that the packages of the forecasts stay as they are.
Ends with 0 if all is well and 2 if a file could not be copied, differs or is gone.
"""
import argparse
import base64
import hashlib
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = "data", "forecasts"
SUBJECT = "Gridcast: something needs a look"
HELP = """

The jobs try again by themselves. If a second e-mail comes, these are the steps, all in a browser:
https://github.com/asarkar17812/gridcast/blob/main/docs/amazon.md#if-an-e-mail-comes"""
LONGEST = 200_000  # characters. A topic takes 256 KB


def files(root: Path) -> dict[str, Path]:
    """Every file worth keeping, by its place in the project folder. Locks and unfinished files are not.

    Nearly every download has a folder of its own, and a network disk takes a moment for each. So many folders are read at once."""
    def look(folder: str) -> tuple[list[str], list[str]]:
        with os.scandir(folder) as entries:
            found = list(entries)
        return [e.path for e in found if e.is_dir(follow_symlinks=False)], [e.path for e in found if e.is_file()]

    out, folders = {}, [str(root / folder) for folder in FOLDERS if (root / folder).is_dir()]
    with ThreadPoolExecutor(16) as pool:
        while folders:
            looked, folders = list(pool.map(look, folders)), []
            for inner, here in looked:
                folders += inner
                for path in map(Path, here):
                    if path.name != "run.lock" and path.suffix not in (".part", ".pyc"):
                        out[path.relative_to(root).as_posix()] = path
    return out


def stored(s3, bucket: str, folder: str) -> dict[str, dict]:
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=folder + "/")
    return {o["Key"][len(folder) + 1 :]: o for page in pages for o in page.get("Contents", [])}


def checksum(data: bytes) -> str:
    return base64.b64encode(hashlib.sha256(data).digest()).decode()


def is_new(path: Path, there: dict | None) -> bool:
    if there is None:
        return True
    now = path.stat()
    return now.st_size != there["Size"] or now.st_mtime > there["LastModified"].timestamp()


def in_parallel(work, names: list[str]) -> list[str]:
    """Do ``work`` for each name. Returns what went wrong; one file never stops the others."""
    def one(name: str) -> str | None:
        try:
            return work(name)
        except Exception as exc:
            return f"{name}: {exc!r}"

    with ThreadPoolExecutor(16) as pool:
        return [problem for problem in pool.map(one, names) if problem]


def copy(s3, bucket: str, folder: str, root: Path = ROOT) -> tuple[int, list[str]]:
    """Bring the bucket up to date. Returns how many files were copied and the problems found."""
    here, there = files(root), stored(s3, bucket, folder)
    with ThreadPoolExecutor(16) as pool:
        changed = pool.map(lambda name: is_new(here[name], there.get(name)), here)
        new = [name for name, is_changed in zip(here, changed) if is_changed]

    def send(name: str) -> None:
        data = here[name].read_bytes()
        s3.put_object(Bucket=bucket, Key=f"{folder}/{name}", Body=data, ChecksumSHA256=checksum(data))

    problems = in_parallel(send, new)
    copied = len(new) - len(problems)
    return copied, problems + [f"{name} is in the bucket, but gone here" for name in sorted(there.keys() - here.keys())]


def check(s3, bucket: str, folder: str, root: Path = ROOT) -> tuple[int, list[str]]:
    """Compare every file with the checksum that Amazon worked out. Returns how many were compared and the problems found."""
    here, there = files(root), stored(s3, bucket, folder)

    def same(name: str) -> str | None:
        if name not in there:
            return f"{name} is not in the bucket"
        theirs = s3.head_object(Bucket=bucket, Key=f"{folder}/{name}", ChecksumMode="ENABLED").get("ChecksumSHA256")
        return None if theirs == checksum(here[name].read_bytes()) else f"{name} differs from the bucket's"

    return len(here), in_parallel(same, sorted(here)) + [f"{name} is in the bucket, but gone here" for name in sorted(there.keys() - here.keys())]


def alarm(sns, topic: str, text: str) -> None:
    sns.publish(TopicArn=topic, Subject=SUBJECT, Message=(text[-LONGEST:] or "No details were given.") + HELP)


def main(arguments: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--bucket")
    a.add_argument("--check", action="store_true")
    a.add_argument("--alarm")
    options = a.parse_args(arguments)
    if options.alarm:
        alarm(boto3.client("sns"), options.alarm, sys.stdin.read())
        print("alarm sent")
        return 0
    bucket, _, folder = (options.bucket or "").partition("/")
    if not folder:
        a.error("name a bucket with a folder in it, or a topic")
    count, problems = (check if options.check else copy)(boto3.client("s3"), bucket, folder.rstrip("/"))
    print(f"{count} file{'' if count == 1 else 's'} {'compared with' if options.check else 'copied to'} the bucket, {len(problems)} problem{'' if len(problems) == 1 else 's'}")
    for problem in problems[:50]:
        print(f"SECOND COPY: {problem}")
    return 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
