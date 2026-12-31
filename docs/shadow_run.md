# The daily run in shadow on Linux

*Tried from 26 to 30 December 2026, before the test. Shortened on 31 December 2026; no result was changed.*

A *shadow run* does everything the daily run does, on Linux and in a folder of its own: download, check, join, forecast, save, log. On the first live day its two
forecasts were the same files as the official ones, byte for byte. Its inputs were equal only up to rounding, which did not meet the rule for a move as written
then. [Words used here](words.md).

[`scripts/shadow_run.py`](../scripts/shadow_run.py) uses the official code, 10:00 cut-off and frozen models. **It cannot add to the official record,** which is written
in one place alone, since 30 December 2026 [on Amazon](amazon.md), before that by a Windows task. The shadow works on its own volumes, reads the official files
read-only, holds no sign-in for GitHub, and refuses a folder that overlaps the official ones or has a ledger from another system. `forecast_tomorrow.py`, which
writes the record, runs on Linux only with `--official`.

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

Three promises of saving had to hold on Linux too: one writer at a time, a saved day never replaced, and a cut-off run made good by the next.
**Never delete `run.lock`.** The Windows and Linux locks do not see each other, so the two must never share a folder.

<details><summary>How each system keeps them</summary>

| Promise | Windows, same calls as before | Linux |
|---|---|---|
| Two runs never write at once | `msvcrt.locking` | `fcntl.flock`. Both locks go when a run dies |
| A saved day is never replaced | `os.rename`, which refuses | `os.link`, which refuses; then the draft's name is removed and the folder forced to disk |
| A run that died is made good by the next | Draft, ledger line, final name, each on disk before the next | The same |

On both systems, downloads, inputs and the month's training table are now forced to disk before anything refers to them, and a
damaged download is replaced when it is fetched again.

</details>

## Storage

Everything a run saves lies on one mounted disk. The downloads may lie on another, because they can be fetched again. Copying files from and to object storage
around each run was the other choice; it would need its own lock and its own rule against overwriting.

- **The disk is checked first.** Each run tries on it what saving needs: a name that cannot be taken twice, and a lock that a second process sees
  ([`storage.py`](../src/gridcast/storage.py)). If either fails, it stops before saving anything. A mounted S3 bucket has neither.
- **What it needs to start:** the six tables of `history/` in the [second copy](daily_run.md), as `data/silver`. It downloads the rest.
- **Second copy:** `--copy-to FOLDER`, a folder mounted into the container, best on another disk. The official copy is refused.
- **Alert:** a failed run ends with 1. That it did not run at all is seen by `python scripts/evening_check.py --ledger /shadow/forecasts/ledger.jsonl`, started on a
  schedule of its own.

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
1 MW and for the old run to be off first. Before the test a smaller check was allowed, and the run moved on 30 December. If the new run fails
after a move, the run may go back to the old computer without new checks.

**Not shown:** a real power cut, days with 23 or 25 hours, the first forecast of a new
month, and more than one live day.

*Note added on 31 December: for the days shared later, see the [test rules](../forecasts/README.md#repairs-and-changes).*

## On Amazon

*A trial from 28 to 30 December 2026. Since then the [official jobs](amazon.md) run on Amazon, and it is no longer needed.* The same container ran on Amazon beside
the Windows computer, to show whether the daily run could move there. It saved its own forecasts and could not write to the official record.
[`infra/trial_run.yaml`](../infra/trial_run.yaml) describes all of it, apart from the app and its Terraform.

**To remove it:** empty the bucket, delete the stack, then delete the role `gridcast-shadow-setup`, made once by hand. This deletes the trial's own forecasts and downloads, which nothing else uses.

| Check on Amazon | Result |
|---|---|
| The disk keeps the promises that saving needs | Yes: a name that cannot be taken twice, and a lock that a second process sees |
| NYISO and the National Weather Service answer Amazon's addresses | Yes, no download failed |
| The complete run, before the morning files were out and thrown away afterward | Both forecasts made in 93 seconds with at most 0.62 GB of memory |

**The mix on Linux,** 28 December 2026, not on Amazon yet: made again for that one day from the official saved inputs and training table, it differs from the official
file by at most 0.04 MW on average over the day's hours, at any level, and by at most 0.1 MW in a single hour. The network inside it differs by up to 0.11 and 0.31 MW.
It took 36 seconds and 1 GB of memory on four processors, download of the pretrained model included.

<details><summary>How the trial was set up, and how to change it</summary>

- **When:** 9:34, 10:34, 13:04, 17:04 and 21:04, New York time, three or four minutes after the tries of the Windows task. A later try does nothing if the day is saved.
- **What runs:** the image of one commit, named in the stack and built there from this public repository. The build runs the tests of the run first. One processor, 2 GB.
- **Then the mix:** [the mix of three methods](mix_2027.md) from the forecast just made, with `shadow_run.py --mix`. It has an environment of its own in the image
  (`docker build --target mix .`), with PyTorch's edition for the processor alone. It is kept in the trial's own `mix` folder and does not count for that page's comparison.
- **Where it saves:** an encrypted network disk (EFS). Only the container can reach it, and nothing can connect to the container.
- **What it lacks on purpose:** a sign-in for GitHub, an alert and a second copy. A move needs all three.

**To change it:** update the stack `gridcast-shadow` with a new template or another `Commit`, then start the build `gridcast-shadow`. Do both before the next run, because the
run needs an image with that commit's name. The stack works through the role `gridcast-shadow-setup`. It may change only what carries the stack's name,
and the parts that Amazon does not let one limit by name: network rules, disks and task descriptions.

</details>
