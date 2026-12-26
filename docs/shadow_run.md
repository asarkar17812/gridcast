# The daily run in shadow on Linux

[`scripts/shadow_run.py`](../scripts/shadow_run.py) does everything the daily run does, on Linux and in a folder of
its own: download, check, join, forecast, save, log. It uses the official code, 10:00 cut-off and frozen models.
**The official record is still written by the Windows task alone.** The shadow cannot add to it: it works on its own
volumes, reads the official files read-only, holds no sign-in for GitHub, and refuses a folder that overlaps the official
ones or has a ledger from another system. `forecast_tomorrow.py`, which writes the record, refuses to run anywhere but on
Windows.

## Use

Needs Docker, the notes in [container.md](container.md) and the private data folders. Run in PowerShell from the project folder.
The first line builds the image; the second makes tomorrow's forecasts, as often as you like:

```powershell
docker build -t gridcast:shadow .
```

```powershell
docker run --rm --read-only --tmpfs /tmp -v gridcast-shadow:/shadow -v gridcast-shadow-bronze:/app/data/bronze -v "${PWD}/data/silver:/app/data/silver:ro" -v "${PWD}/data/bronze:/seed:ro" gridcast:shadow python scripts/shadow_run.py --seed /seed
```

Compare every shadow day with the official one:

```powershell
docker run --rm --network none --read-only --tmpfs /tmp -v gridcast-shadow:/shadow -v "${PWD}/forecasts:/official/forecasts:ro" -v "${PWD}/data/live:/official/data/live:ro" gridcast:shadow python scripts/shadow_run.py --compare
```

Run a past day again, offline, as of the minute of each official forecast and with only the files fetched by then. This reads the
official downloads, because the shadow's own carry the shadow's times:

```powershell
docker run --rm --network none --read-only --tmpfs /tmp -v "${PWD}/data/bronze:/app/data/bronze:ro" -v "${PWD}/data/silver:/app/data/silver:ro" -v "${PWD}/forecasts:/official/forecasts:ro" -v "${PWD}/data/live:/official/data/live:ro" gridcast:shadow python scripts/shadow_run.py --shadow /tmp/none --replay 2026-12-26
```

Results: 0 all is well, 1 something failed or differs, 2 nothing or not everything to compare, 3 inputs equal only up to rounding.

## What had to change in the code

| Promise | Windows, same calls as before | Linux |
|---|---|---|
| Two runs never write at once | `msvcrt.locking` | `fcntl.flock`. Both locks go when a run dies. Never delete `run.lock` |
| A saved day is never replaced | `os.rename`, which refuses | `os.link`, which refuses; then the draft's name is removed and the folder forced to disk |
| A run that died is made good by the next | Draft, ledger line, final name, each on disk before the next | The same |

On both systems, downloads and the month's training table are now forced to disk before anything refers to them, and a
download that a power cut left empty is written again. The volume needs locks and hard links; Docker volumes have both.
The Windows and Linux locks do not see each other, so the two must never share a folder.

## Results, 26 December 2026

| Check | Result |
|---|---|
| Tests on Linux | 334 passed, none skipped |
| Replay of both official days (25 and 26 December) from the raw downloads | All four forecasts are the same files, byte for byte |
| Inputs built on Linux in those replays | **Equal only up to rounding:** at most 7e-15 in a few columns, mostly wet-bulb temperature. The first official file holds only its own day, so the rest of that day's inputs could not be compared |
| A run killed after each of the 170 steps of a save, on Linux | The next run completed the day every time, with an intact ledger |
| Full disk, no network, read-only folder | The run fails, says so in its log, and saves nothing false |
| Two runs at once | One is refused |
| **First live day** (forecast for 27 December, made at 9:35, four minutes after the official one, from its own downloads) | Both forecasts are the same files as the official ones, byte for byte. Inputs equal only up to rounding, at most 4e-15 |
| The same live run, killed right after its first forecast was saved | The next run left that forecast alone and made the missing one. A second run at the same moment was refused, a third found nothing to do |

**The rule for moving the daily run is not met as written.** It asks for equal inputs ([test rules](../forecasts/README.md)). Windows
and Linux compute functions such as the arctangent slightly differently, so this image will keep giving the same answer.
The rule stays as it is, and so does the Windows task.

**Not shown:** a real power cut, network storage of a cloud provider, days with 23 or 25 hours, the first forecast of a new
month, and more than one live day.
