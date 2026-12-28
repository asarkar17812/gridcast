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

Results: 0 all is well, 1 something failed or differs, 2 nothing or not everything to compare, or only the second copy has a problem, 3 inputs equal
only up to rounding, which the rule for a move allows since 28 December 2026.

## What had to change in the code

| Promise | Windows, same calls as before | Linux |
|---|---|---|
| Two runs never write at once | `msvcrt.locking` | `fcntl.flock`. Both locks go when a run dies. Never delete `run.lock` |
| A saved day is never replaced | `os.rename`, which refuses | `os.link`, which refuses; then the draft's name is removed and the folder forced to disk |
| A run that died is made good by the next | Draft, ledger line, final name, each on disk before the next | The same |

On both systems, downloads, inputs and the month's training table are now forced to disk before anything refers to them, and a
damaged download is replaced when it is fetched again. The Windows and Linux locks do not see each other, so the two must never
share a folder.

## Storage

Everything a run saves lies on one mounted disk. The downloads may lie on another, because they can be fetched again. That needs no code of its own, and all promises above hold as they are. Copying the files from
and to object storage around each run was the other choice. It would need its own lock and its own rule against overwriting.

- **The disk is checked first.** Each run tries on it what saving needs: a name that cannot be taken twice, and a lock that a second
  process sees ([`storage.py`](../src/gridcast/storage.py)). If either fails, it stops before saving anything. A mounted S3 bucket has neither.
- **What it needs to start:** the six tables of `history/` in the [second copy](daily_run.md), as `data/silver`. It downloads the rest.
- **Second copy:** `--copy-to FOLDER`, a folder mounted into the container, best on another disk. The official copy is refused.
- **Alert:** a failed run ends with 1. That it did not run at all is seen by
  `python scripts/evening_check.py --ledger /shadow/forecasts/ledger.jsonl`, started on a schedule of its own.

## Results, 26 December 2026

| Check | Result |
|---|---|
| Tests on Linux | 399 passed, none skipped |
| Replay of both official days (25 and 26 December) from the raw downloads | All four forecasts are the same files, byte for byte |
| Inputs built on Linux in those replays | **Equal only up to rounding:** at most 7e-15 in a few columns, mostly wet-bulb temperature. The first official file holds only its own day, so the rest of that day's inputs could not be compared |
| A run killed after each of the 170 steps of a save, on Linux | The next run completed the day every time, with an intact ledger |
| Full disk, no network, read-only folder | The run fails, says so in its log, and saves nothing false |
| Two runs at once | One is refused |
| **First live day** (forecast for 27 December, made at 9:35, four minutes after the official one, from its own downloads) | Both forecasts are the same files as the official ones, byte for byte. Inputs equal only up to rounding, at most 4e-15 |
| The same live run, killed right after its first forecast was saved | The next run left that forecast alone and made the missing one. A second run at the same moment was refused, a third found nothing to do |

**On a network disk** (NFS 4.1, the protocol of Amazon's EFS, from a server in another container on the same computer):

| Check | Result |
|---|---|
| Crash, lock, copy and shadow tests on that disk | 139 passed |
| Two systems at once | The second is refused, and cannot replace a day that the first saved |
| A run is killed | Its lock is free at once |
| Its computer drops off the network | Its lock is free after 88 seconds |
| A complete run from the six tables and its own downloads | 81 seconds, both forecasts the same files as the official ones, inputs equal only up to rounding |

**The rule for moving the daily run was not met as it was written then.** It asked for equal inputs ([test rules](../forecasts/README.md)). Windows
and Linux compute functions such as the arctangent slightly differently, so this image will keep giving the same answer.

*Changed on 28 December 2026, before the test, by the author's decision:* the rule now allows differences of up to 0.000000001 in the inputs. In return it asks for
the seven newest shared days, every one of them, instead of one shared day. A day that fails starts the count again and is reported all the same. It also asks for forecasts within
1 MW and for the old run to be off first. Until all of that is shown, the Windows task stays where it is.

**Not shown:** a real power cut, Amazon's own service, days with 23 or 25 hours, the first forecast of a new
month, and more than one live day.
