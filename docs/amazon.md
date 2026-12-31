# All daily jobs on Amazon

*Running since 30 December 2026. Before that a [Windows computer](daily_run.md) did this work. Shortened and given two figures on 31 December 2026.*

Gridcast's daily forecasts and their records are made on Amazon, with no computer of the author's. A schedule starts a container for each job, and e-mails
report forecasts that are missing and records that do not hold together. [Words used here](words.md).

<img src="images/amazon_jobs.svg" width="820" alt="Flow chart of one daily job. A schedule names a job at set New York times and starts a container, which sees the network disk with the project folder: code, data and forecasts. The job's programs run one after another from the project folder, with files from NYISO and the Weather Service. They put records and Gridcast's own forecasts on GitHub, and after each job data and forecasts are copied to a private bucket. A small function outside reads GitHub 7 times a day and sends an e-mail if something is missing. The checking jobs send an e-mail if something is wrong.">

**If an e-mail has come, go to [the steps](#if-an-e-mail-comes).** The rules for the move and what its checks showed are in the [test rules](../forecasts/README.md).

## How it is built, and why

- **Containers that run only when a job is due.** There is no server to keep up to date, and only the minutes used are paid for.
- **A folder on a network disk.** The programs find their files as they did on the computer, so the same code runs in both places.
- **Several tries for each forecast.** A later try mends what failed before and otherwise does nothing.
- **A watcher outside.** It reads only what is public on GitHub, so it notices even if nothing here runs.
- **Few rights.** The key to GitHub opens this one repository, and the jobs can add to the second copy but not delete from it.

## What runs, and where

[`infra/daily_run.yaml`](../infra/daily_run.yaml) describes it all as one stack, `gridcast-daily`, apart from the app and its Terraform.

- **The project folder** on the network disk (EFS, encrypted) is a clone of this repository, so what runs is a commit of it. New code arrives only when somebody [brings it in](#by-hand).
- **The container** (`docker build --target amazon .`; one processor, 2 GB) brings only Python and the packages. Nothing can connect to it.
- **A job** is a group of programs that [`scripts/run_jobs.py`](../scripts/run_jobs.py) runs one after another. `python scripts/run_jobs.py --list` prints the groups.

| Job | New York time | Programs |
|---|---|---|
| `morning` | 9:30, 10:30, 13:00, 17:00, 21:00, 22:05, 22:50, 23:40 | Tomorrow's forecast of 10:00, the mix, the combined forecast, then publishing and time-stamps |
| `evening` | 21:10, 22:10, 23:10 | The forecast made from 21:00, the combined one, publishing, time-stamps |
| `today` | 6:10, 6:40, 7:10, 8:10, 9:10 | The forecast made from 06:00, the combined one, publishing, time-stamps |
| `noon` | 12:10, 12:25, 12:40, 13:10, 14:10, 15:10 | The forecast made from 12:00, publishing, time-stamps |
| `score` | 8:05, 14:05, 20:05 | The daily score, time-stamps |
| `operator` | 0:20, 3:20, 9:45 | The lines of the grid operator and of the simple rule, for days that are over. Then `public_combined.py`, which notes after midnight which forecasts for the new day are the ones of record |
| `first` | 3:00, 11:30, 19:00 | NYISO's files as first published |
| `check` | 8:20, 12:20, 22:20 | [`scripts/check_records.py`](../scripts/check_records.py) looks over the records, and tells which of NYISO's first-published files have had no copy for three days |
| `again` | 2:20 | `remake_days.py` makes the forecasts of 10:00 of the newest three days again and compares. `made_again.py` does the same for every saved evening, same-day, noon and combined forecast |

- **Publishing** means `public_forecast.py` and, after a combined forecast, `public_combined.py`. A later try does nothing if all is done.
- **A program that hangs** is stopped after its time. One that fails holds up only what needs its forecast: without the forecast of 10:00, the mix is left out.
- **If NYISO's archive lacks the file of electricity use,** or stopped writing it, the later forecasts and the daily score take the same file from NYISO's newer site.
- **Output** goes to `data/` and `forecasts/` on the disk, the [other copies](#what-is-kept-twice) and GitHub. What the programs print is in CloudWatch, log group `/gridcast-daily/run`, for 400 days.
- **To stop the jobs,** set the stack's parameter `Schedule` to `DISABLED`. `Alarm` does the same for Amazon's e-mails.

## Who notices a failure

| Who | Looks at | E-mail |
|---|---|---|
| A small function outside the container, at 7:45, 11:05, 15:20, 18:20, 21:20, 22:25 and 23:25. It also notices when nothing ran at all | The public records. At 7:45 for today's same-day forecasts, later for tomorrow's of 10:00, at 22:25 and 23:25 also for tomorrow's evening ones | *a forecast is not on GitHub* |
| The jobs `check` and `again` | The records, and whether saved forecasts still come out of their saved files. The other jobs send no e-mail themselves | *something needs a look* |
| GitHub's [evening check](daily_run.md#who-notices-what), independent of Amazon | The public ledger of the frozen model and the filter | GitHub's |

The function does not look for the noon forecast, the score or the published files.

## What needs a person

The jobs need nobody: no computer of the author's and no Claude. The Amazon account is on the paid plan, so it has no end date, but it needs a card that works. Three things need a person:

| When | What | Who says so |
|---|---|---|
| From 1 May 2027 | The interim look, if wanted: `compare_combined.py --interim` | [The rules](combined_2027.md) |
| From 1 March 2028 | The final score, once: `live_report.py --score`, then the comparisons | [The test rules](../forecasts/README.md) |
| When a source changes its files or a program has a fault | A repair | The e-mails above |

## If an e-mail comes

<img src="images/alarm.svg" width="820" alt="Flow chart of what to do if an e-mail comes. Does the e-mail say that something needs a look? If so, look at what it names: later tries do not mend a record. If not, a forecast is not on GitHub. Is it the first such e-mail today, and before 21:00? If so, wait: the jobs try again by themselves, for tomorrow until 23:40, for today until 9:10. If not, read the log. Has a job started since? If not, start a job by hand. If one has, did a source not answer? If so, the next try settles it, and after 23:40 start one by hand. If not, did GitHub refuse the upload? If so, check the deploy key: with a new one, the next job uploads what was saved. If not, is a program at fault? If so, repair it on main, bring the code in and run the job. If not, and Amazon itself is in trouble for longer, go back to the Windows computer, in the order on this page. A day without a line on GitHub before midnight, New York time, stays lost.">

**Which e-mail is it?**

- ***A forecast is not on GitHub.*** The jobs try again by themselves, until 23:40 for tomorrow's forecasts and until 9:10 for today's. So one such e-mail in the morning often settles itself. If a second one comes, or the first comes after 21:00, start with step 1 at once: few tries are left.
- ***Something needs a look.*** It names a record that is not whole, or a saved forecast that no longer comes out. Waiting does not mend that. Look at what it names, then go on with step 1 or 3.

Take the first of these ways that works. A day without a line on GitHub before midnight, New York time, is lost and stays lost.
Two forecasts close earlier: from 10:00 no same-day forecast is made, and from 16:00 no noon forecast.

1. **Read what the last job said.** On Amazon's console, in the region of the stack: CloudWatch, *Log groups*, `/gridcast-daily/run`, the newest stream. Each program ends with a line `--- NAME ended with CODE`, and the lines before a code that is not 0 say why.
   If a source didn't answer, the next try settles it. If there is no newer stream, no job has started: start one as [below](#by-hand).
2. **If GitHub refuses the upload,** look under [Settings, Deploy keys](https://github.com/asarkar17812/gridcast/settings/keys) whether the key is still there and may write. If not, a [new key](#the-sign-in-to-github) is needed. The next job then uploads what was saved, if that is still before midnight.
3. **If a program has a fault,** repair it on `main`, bring the code in and run the job, both as [below](#by-hand). Claude can do this step or all of them: "Gridcast's alarm came, please look." It needs the connector to Amazon, whose sign-in lasts twelve hours.
4. **Go back to the Windows computer,** if Amazon itself is the trouble for longer. The [test rules](../forecasts/README.md) allow it without new checks. It must be on and signed in. The order matters, because two computers that write lines would break the record:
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

- **A job started with the first command** does not copy to the bucket. The next scheduled job does.
- **New packages** need a new image: update the stack with another `Commit`, then start the build `gridcast-daily`. Do both between two jobs.
- **If the disk is lost:** clone this repository into `gridcast` on a new one, copy the bucket's folder `gridcast` over it, make a new key, and give its public half to GitHub. The bucket's copy was tried with the way back to the computer, on 29 and 30 December 2026. A new disk and a new key were not.

## What is kept twice

| Copy | What | How long |
|---|---|---|
| A second folder on the same disk | What the programs copy with `--copy-to`, checked against their ledgers | Always |
| A private bucket, [`scripts/to_amazon.py`](../scripts/to_amazon.py) | Every file of `data/` and `forecasts/`, after every scheduled job | Always; a file that changes keeps its old versions for 180 days |
| Amazon's own copy of the disk | Everything, once a day | 35 days |

The jobs may add to the bucket and read it, but not delete there. All three are in one Amazon account: closing it loses them all.

## The sign-in to GitHub

It is a deploy key: a key that can change this one repository and nothing else. It was made on the disk, and its secret half has never left it.
Only its public half was given to GitHub, by the owner, under
[Settings, Deploy keys](https://github.com/asarkar17812/gridcast/settings/keys). Deleting it there ends the access at once. The container
knows GitHub by the key that [GitHub publishes](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints), so nobody can pose as it.

## Cost, and taking it all down

**Amazon charges for** the running container and its public address, the disk and its daily copies, the bucket, the images and their builds, the logs, the
function, the schedules and the e-mails. That comes to about $3 a month, an estimate of 28 December 2026 from list prices. The warning about the whole account's bill is [the app's](../app/README.md#put-it-on-amazon).

**Made outside the stack:** the role `gridcast-daily-setup`, the deploy key, the project folder on the disk, and the e-mail topic. The topic is the app's
([`app/infra/alarm.tf`](../app/infra/alarm.tf)), and its address gets mail only after a click on Amazon's link.
**Once Terraform manages the topic, `terraform destroy` in `app/infra` removes it, and Amazon's e-mails about these jobs stop with it.** On 31 December 2026 it does not yet: the topic was made outside it.

**To remove it** (not tried): switch the schedule off, then delete the stack, the role `gridcast-daily-setup` and the deploy key on GitHub. The disk and the bucket stay until they are deleted by hand. They hold
files that no download brings back.
