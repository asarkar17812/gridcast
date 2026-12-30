# All daily jobs on Amazon

*Since 30 December 2026* the official forecasts and everything that belongs to them are made here. Until then a Windows computer made them
([daily_run.md](daily_run.md)). The rules for the move and what its checks showed are in the [test rules](../forecasts/README.md).

[`infra/daily_run.yaml`](../infra/daily_run.yaml) describes everything below. It is a stack of its own, `gridcast-daily`, apart from the app and its Terraform.

- **The project folder** is a clone of this repository on an encrypted network disk (EFS), with `data/` and `forecasts/` filled as on any other computer. The programs
  run from it, so what runs is a commit of this repository. New code arrives only when somebody [brings it in](#by-hand).
- **The container** brings Python and the packages (`docker build --target amazon .`): the frozen environment, that of the mix, and a small one for the copy to the bucket.
  It is started for each job and gone afterward. Nothing can connect to it.
- **The jobs** are groups of the same programs as on Windows, run one after another by [`scripts/run_jobs.py`](../scripts/run_jobs.py).

| Job | New York time | Programs |
|---|---|---|
| `morning` | 9:30, 10:30, 13:00, 17:00, 21:00, 22:05, 22:50, 23:40 | Tomorrow's forecast of 10:00, the mix, the combined forecast, then publishing and time-stamps |
| `evening` | 21:10, 22:10, 23:10 | The forecast made from 21:00, the combined one, publishing, time-stamps |
| `today` | 6:10, 6:40, 7:10, 8:10, 9:10 | The forecast made from 06:00, the combined one, publishing, time-stamps |
| `noon` | 12:10, 12:25, 12:40, 13:10, 14:10, 15:10 | The forecast made from 12:00, publishing, time-stamps |
| `score` | 8:05, 14:05, 20:05 | The daily score, time-stamps |
| `operator` | 0:20, 3:20, 9:45 | The lines of the grid operator and of the simple rule, for days that are over. Then `public_combined.py`, which notes after midnight which forecasts for the new day are the ones of record |
| `first` | 3:00, 11:30, 19:00 | NYISO's files as first published |
| `check` | 8:20, 12:20, 22:20 | [`scripts/check_records.py`](../scripts/check_records.py) looks over all records. `made_again.py` makes every saved evening, same-day, noon and combined forecast again and compares |
| `again` | 2:20 | `remake_days.py` does the same for the newest forecasts of 10:00 |

Publishing means `public_forecast.py` and, where the combined forecast is made, `public_combined.py` after it. A later try does nothing if all is done.

## The sign-in to GitHub

It is a deploy key: a key that can change this one repository and nothing else. It was made on the disk, and its secret half has never left it.
Only its public half was given to GitHub, by the owner, under
[Settings, Deploy keys](https://github.com/asarkar17812/gridcast/settings/keys). Deleting it there ends the access at once. The container
knows GitHub by the key that [GitHub publishes](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints), so nobody can pose as it.

## What is kept twice

| Copy | What | How long |
|---|---|---|
| A second folder on the same disk | What the programs copy with `--copy-to`, checked against their ledgers | Always |
| A private bucket, [`scripts/to_amazon.py`](../scripts/to_amazon.py) | Every file of `data/` and `forecasts/`, after every job | Always; a file that changes keeps its old versions for 180 days |
| Amazon's own copy of the disk | Everything, once a day | 35 days |

The jobs may add to the bucket and read it, but not delete there. All three are in one Amazon account: closing it loses them all.

## Who notices a failure

1. **A small function outside the container** reads the public records at 11:05, 15:20, 18:20, 21:20, 22:25 and 23:25. If a forecast that is due is not on GitHub, it sends an e-mail.
   It also notices when nothing ran at all.
2. **The jobs `check` and `again`** look deeper, at every record and at whether saved forecasts still come out of their saved files, and send an e-mail with what they find.
3. **GitHub's [evening check](daily_run.md)** is independent of Amazon.

## What needs a person

The jobs above need nobody: no computer of the author's and no Claude. The Amazon account is on the paid plan, so it has no end date, but it needs a card that works. Three things need a person:

| When | What | Who says so |
|---|---|---|
| From 1 May 2027 | The interim look, if wanted: `compare_combined.py --interim` | [The rules](combined_2027.md) |
| From 1 March 2028 | The final score, once: `live_report.py --score`, then the comparisons | [The test rules](../forecasts/README.md) |
| When a source changes its files or a program has a fault | A repair | The e-mails below |

## If an e-mail comes

Until 23:40 the jobs try again by themselves, so one e-mail in the morning often settles itself. If a second one comes, take the first of these ways that works. A day without a line on GitHub before midnight, New York time, is lost and stays lost.

1. **Read what the last job said.** On Amazon's console, in the region of the stack: CloudWatch, *Log groups*, `/gridcast-daily/run`, the newest stream. Each program ends with a line `--- NAME ended with CODE`, and the lines before a code that is not 0 say why.
   If a source didn't answer, the next try settles it. If there is no newer stream, no job has started: start one as [below](#by-hand).
2. **If a program has a fault,** repair it on `main`, bring the code in and run the job, both as [below](#by-hand). Claude can do this step or all of them: "Gridcast's alarm came, please look." It needs the connector to Amazon, whose sign-in lasts twelve hours.
3. **Go back to the Windows computer,** if Amazon itself is the trouble for longer. The [test rules](../forecasts/README.md) allow it without new checks. It must be on and signed in. The order matters, because two computers that write lines would break the record:
   - Switch the schedule off, by the stack's parameter `Schedule` set to `DISABLED`. Then look in the cluster `gridcast-daily` that no task is running. A job that seems dead is often only slow.
   - In PowerShell, in the project folder: `git pull --ff-only origin main`. If it refuses because `forecasts/ledger.jsonl` is changed here, stop:
     the computer then holds lines of its own. Look at them with `git fetch origin main` and `git diff origin/main -- forecasts/ledger.jsonl`. Only if GitHub has
     every line of the computer's file, run `git checkout -- forecasts/ledger.jsonl` and pull again.
   - Then `aws login`, then `aws s3 sync s3://NAME/gridcast . --exclude forecasts/ledger.jsonl` with the bucket's name, then `git checkout -- data/audit`. The daily ledger and the files in `data/audit` that are public come with the code, from GitHub.
   - `python scripts/check_records.py` must name nothing but forecasts that are due. If it says that GitHub has other lines, stop there.
   - Switch the tasks on again: `Get-ScheduledTask "Gridcast*" | Enable-ScheduledTask`.
   - Note the day and the reason in the test rules.

   Tried on 29 and 30 December 2026 in a folder of its own, without the last two steps: ready in three and a half minutes, and every saved forecast came out the same again.

A file is in the bucket a minute or two after its line is on GitHub. If a job dies in between, the file is still on Amazon's disk, and the next job brings it to the bucket. The way back to the computer misses it if no job runs anymore.

## By hand

On Amazon's console, under Elastic Container Service: open the cluster `gridcast-daily` and choose *Run new task*. Launch type Fargate, task definition `gridcast-daily-by-hand`, two or more subnets of the default network, the security group
whose name begins with `gridcast-daily`, and a public address. Under the overrides of the container `run`, enter one of these as its command. The console wants commas between the words. The log is in the group `/gridcast-daily/run`.

| To | Command |
|---|---|
| Run a job now | `python /projects/gridcast/scripts/run_jobs.py morning --copy-to /projects/gridcast-copy` |
| Bring the code to the newest `main`. It stops if the daily ledger here has lines that GitHub lacks. A plain `git pull` can refuse, because the jobs write that file themselves | In `/projects/gridcast`: `git fetch -q origin main && git diff --quiet origin/main -- forecasts/ledger.jsonl && git checkout -q -- forecasts/ledger.jsonl && git merge -q --ff-only origin/main` |
| Compare every file with the bucket | `/opt/venv-tools/bin/python /projects/gridcast/scripts/to_amazon.py --bucket NAME/gridcast --check` |
| See whether saved forecasts come out again | `python /projects/gridcast/scripts/made_again.py`, and `remake_days.py --all` |
| Check the mix on ten days of November 2026, one at a time because four at once need too much memory. Nine minutes | In `/projects/gridcast`: `$GRIDCAST_MIX_PYTHON -c "import sys; sys.path[:0] = ['src', 'scripts']; import mix_forecast as m; sys.exit(m.november(1))"` |

**New packages** need a new image: update the stack with another `Commit`, then start the build `gridcast-daily`. Do both between two jobs.

**If the disk is lost:** clone this repository into `gridcast` on a new one, copy the bucket's folder `gridcast` over it, make a new key, and give its public half to GitHub.

**To remove it:** switch the schedule off, then delete the stack and the role `gridcast-daily-setup`. The disk and the bucket stay until they are deleted by hand. They hold
files that no download brings back.
