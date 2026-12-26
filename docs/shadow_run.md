# The daily run in shadow on Linux

[`scripts/shadow_run.py`](../scripts/shadow_run.py) does everything the daily run does, on Linux and in a folder of
its own: download, check, join, forecast, save, log. It uses the official code, 10:00 cut-off and frozen models.
**The official record is still written by the Windows task alone.** The shadow run cannot add to it: it works on
its own volume, reads the official files read-only, holds no sign-in for GitHub, refuses a ledger that has lines from
another system, and `forecast_tomorrow.py`, which writes the record, refuses to run anywhere but on Windows.

## Use

Needs the image from [container.md](container.md) and the private data folders. Run in PowerShell from the project folder:

```powershell
docker build -t gridcast:shadow .
```

```powershell
docker run --rm --read-only --tmpfs /tmp -v gridcast-shadow:/shadow -v gridcast-shadow-bronze:/app/data/bronze -v "${PWD}/data/silver:/app/data/silver:ro" -v "${PWD}/data/bronze:/seed:ro" gridcast:shadow python scripts/shadow_run.py --seed /seed
```

```powershell
docker run --rm --network none --read-only --tmpfs /tmp -v gridcast-shadow:/shadow -v "${PWD}/forecasts:/official/forecasts:ro" -v "${PWD}/data/live:/official/data/live:ro" gridcast:shadow python scripts/shadow_run.py --compare
```

The first command after building makes tomorrow's forecasts; run it as often as you like. The second compares every shadow day with
the official one. `--replay 2026-12-26` runs a past day again as of the minute of its official forecast, offline, with only
the files that had been fetched by then.

## What had to change in the code

| Promise | Windows, unchanged | Linux |
|---|---|---|
| Two runs never write at once | `msvcrt.locking` | `fcntl.flock`; the system frees both when a run dies |
| A saved day is never replaced | `os.rename`, which refuses | `os.link`, which refuses, then the draft's name is removed and the folder is forced to disk |
| A run that died is made good | Draft, ledger line, final name, in this order | The same order |

The lock needs a volume whose file system has locks and hard links. Docker volumes do. A shared Windows folder was not tested.

## Results, 26 December 2026

@RESULTS@
