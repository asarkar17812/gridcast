# Alerts, copies and recovery for the daily run

*The Windows tasks, switched off since 30 December 2026. Shortened on 31 December 2026.*

The daily run is now [on Amazon](amazon.md). This page says how each record behaves when something goes wrong, which holds there too, and how to set up the
Windows tasks again if Amazon fails for longer. A lost day of the 2027 test cannot be made good later. All times are New York time. [Words used here](words.md).

**Do not switch a Windows task on while Amazon's schedule is on:** two computers that write lines would break the record. The order of the steps is in
[the way back](amazon.md#if-an-e-mail-comes).

## The tasks

What they share:

- A run leaves what is saved alone and is safe to repeat. A failed upload is tried again by the next run.
- Each task logs to `run.log` in its folder, and only reads what other tasks save.
- Each record has its own ledger and lock, and its own branch. Only the daily forecast's ledger goes to `main`.
- **Only the daily forecast and the first NYISO files raise a message box.** Only the daily forecast and the filter have an e-mail, from the evening check.
- `--copy-to` names a folder for a second copy, best on another disk. After losing the disk, copy it back into the task's folder.
- To pause a task, in PowerShell: `Disable-ScheduledTask -TaskName 'NAME'`. `Enable-ScheduledTask` starts it again.

| Task, after *Gridcast* | Program in `scripts/` | Folder under `data/` | Branch | Times | Lost if it fails |
|---|---|---|---|---|---|
| *daily load forecast* | `forecast_tomorrow.py` | `live` | `main` | 9:30, 10:30, 13:00, 17:00, 21:00, 22:05, 22:50, 23:40 | The day of the 2027 test: the other forecasts build on it |
| *first NYISO files* | `capture_nyiso.py` | `bronze/nyiso_first` | none, private | 3:00, 11:30, 19:00 | A file's first version, after about ten days |
| *evening load forecast* | `evening_forecast.py` | `evening` | `evening-record` | 21:10, 22:10, 23:10 | That evening, and the next day's same-day and noon forecasts |
| *same-day load forecast* | `today_forecast.py` | `today` | `today-record` | 6:10, 6:40, 7:10, 8:10, 9:10 | That day's same-day forecast |
| *noon forecast* | `noon_forecast.py` | `noon` | `noon-record` | 12:10, 12:25, 12:40, 13:10, 14:10, 15:10 | That day's noon forecast |
| *mix of three methods* | `mix_forecast.py` | `mix` | `mix-record` | 9:35, 10:35, 13:05, 17:05, 21:05, 22:10, 22:55, 23:45 | That day's combined forecasts. The frozen model's stand in |
| *combined forecast* | `combined_forecast.py` | `combined` | `combined-record` | after the mix, evening and same-day tasks; also 7:30, 9:50, 11:30, 14:00, 18:00, 21:40, 22:40, 23:50 | The frozen model's forecast stands in, and the day counts |
| *daily score* | `daily_score.py` | `score` | `score-record` | 8:05, 14:05, 20:05 | Nothing for good: it catches up |
| *public forecast* | `public_forecast.py`, `public_combined.py` | `public`, `public_combined` | `public-forecast`, `public-forecast-combined` | 0:25, 6:20, 6:50, 7:20, 8:20, 9:20, 9:40, 10:05, 10:40, 12:20, 12:35, 12:50, 13:10, 13:20, 14:20, 15:20, 17:10, 21:25, 22:25, 23:25 | Nothing in the test: the forecast counts as before |
| *operator and rule* | `operator_and_rule.py` | `others` | `operator-and-rule` | 0:20, 3:20, 6:35, 9:45 | Nothing in the test: the day counts as before |
| *time-stamps* | `time_stamps.py` | `stamps` | `time-stamps` | 6:30, 8:30, 10:45, 12:30, 12:45, 12:55, 13:15, 14:30, 15:30, 17:15, 21:30, 22:30, 23:30 | A stamp. No forecast and no day |

Each set-up block on this page and the linked ones is run in PowerShell from the project folder, on a computer that keeps New York time, with your folder for
`FOLDER`. In the line with `$times`, the part with `StartBoundary` sets plain clock times. Without it Windows stores them with today's distance from UTC, and every run moves by
an hour when the clocks change.

## Who notices what

| Trouble | What happens | When you hear of it |
|---|---|---|
| A download or model fails | The next run tries again. If the main forecast is still missing after a run from 21:00 on, a message box. The evening check too | from 21:00, or when the evening check runs |
| Only the filter's forecast is missing | The next run tries again. No message box, only the evening check | planned hourly from 11:23 to 22:23, in fact hours later |
| The upload or the second copy fails | The next run tries again. From 21:00 on a message box. The evening check sees a missing upload, not a missing copy | the same |
| The computer is off, signed out or offline, or the task does not start | Evening check | the same |
| The ledger shows that a forecast would not count: changed code, other package versions, made too late, a line that does not fit | Evening check | the same |

The [evening check](../.github/workflows/evening_check.yml) runs on GitHub's computers and reads only the public ledger
([`scripts/evening_check.py`](../scripts/evening_check.py)). If something is missing, its run fails.

- **The e-mail** goes to whoever last changed its schedule, if their GitHub settings ask for it: *Settings, Notifications, System, Actions*.
- **To test it,** start *Evening check* on the *Actions* page with *rehearsal* ticked. That e-mail goes to whoever starts it, so it tests the settings and not the schedule.
- **No e-mail is no proof that all is well.** GitHub says that scheduled runs can start late or be dropped when it is busy. The first of each evening was due at
  18:23: on 26 December 2026 it began at 21:41, and on 27 December, with five planned, at 21:58. The others came after midnight or not at all.
- **So since 28 December** it is planned every hour from 11:23. If the delay stays the same, a lost morning is known in the afternoon.
- A real loss can bring up to twelve e-mails. A source that cannot be reached one morning brings some, though later runs mend it.
- It cannot see when a line arrived or whether a forecast file is damaged: `scripts/live_report.py`, on the computer with the files, checks both. It does nothing in a repository of another name.

**The last tries.** If NYISO's servers accept a request and never answer, a run from 20:00 on, which makes do without them, needs more than an hour (tried with
made-up servers). So a run may take two hours. A try is skipped if the one before is still going. An open message box holds nothing up.
*Until 28 December 2026 the last run was that of 21:00, and Windows ended any run after one hour.*

**An upload that was cut off.** If the computer stops while git writes, it can leave a lock or an empty file behind. Now a lock older than ten minutes is removed,
and git forces its files to the disk. *Until 28 December 2026 every later upload would have failed on it.* The author's computer also has
`git config --local core.fsync all`, so that a commit made by hand just before a sudden stop is whole. `git config --local --unset core.fsync` takes it back.

## What is kept twice

With `--copy-to`, each run brings a second folder, best on another disk, up to date ([`second_copy.py`](../src/gridcast/second_copy.py)):

| In the copy | What it is | Its place in the project |
|---|---|---|
| `*.csv` and `ledger.jsonl` | the forecasts and their record | in `forecasts/` |
| the folder `inputs/`, `train_*.parquet`, `uploads.jsonl` | what each forecast was made from, and when its line reached GitHub | in `data/live/` |
| the six files inside `history/` | the fixed tables that every run starts from | directly in `data/silver/`, without the folder |

Nothing in the copy is ever replaced, except the ledger and the upload list by longer ones. Forecasts, inputs and training tables are copied only
if they match the ledger, and the fixed tables only if they match the checksums in `second_copy.py`. Those are checked in full at every run, here and in
the copy, so a missing or damaged one is reported even before the first copy. Inputs and training tables are read in full only when they are copied, and by
their size later. A file that cannot be read or written is reported and does not hold up the others.

The whole is 17 MB today and will grow to about 1 GB by the end of 2027, because each day keeps all inputs since November 2026. The downloads in
`data/bronze` are not in it: a run fetches what it needs again. The copy holds NYISO's values, so it stays private.

## A forecast that would not count

Running the forecast again does nothing while that day's file exists. Before midnight there is one way left, because a day counts by its first
ledger line that meets every rule:

1. Remove the cause: restore the frozen files from git, or the packages with `requirements-lock.txt` and Python 3.10.11.
2. Preserve the affected CSV and its matching daily input snapshot together in a separate private folder before retrying.
   Keep the originals from each disk separately. Move only this attempt's CSV and daily input snapshot out of the active
   locations on both disks. Leave the ledger, the shared monthly training table and the other forecast set alone.
   If the [mix](#the-mix-with-two-other-methods) for that day is saved already, move its CSV out of `data/mix/forecasts` as well, on both disks. Its next run makes it again.
3. Run `.venv\Scripts\python scripts/forecast_tomorrow.py --copy-to FOLDER --upload-ledger`. It adds a second line and
   uploads it.

**On Amazon** the two places in step 2 are `/projects/gridcast` and `/projects/gridcast-copy`. For step 3, start this [by hand](amazon.md#by-hand):
`python /projects/gridcast/scripts/run_jobs.py morning --copy-to /projects/gridcast-copy`. This was not tried there.

This has been tested on made-up days only. Note it in the change list of the [test rules](../forecasts/README.md).

## First versions of other NYISO files

NYISO takes a daily file offline after about ten days, and its archive then holds only the newest version. The forecast's own files are kept as they were
first fetched. [`scripts/capture_nyiso.py`](../scripts/capture_nyiso.py) does the same for seven files that the forecast does not use: day-ahead prices,
hourly and 5-minute real-time prices, 5-minute load, reserve prices, event messages and NYISO's look-ahead.

**How often it matters.** Days from 2023 to 2026 whose archived file was written again more than 12 hours after the day ended, by the archive's file times. That does not show whether a value changed:

<details><summary>Files written again late, by kind of file</summary>

| File | Days | Latest |
|---|---|---|
| Real-time prices, hourly | 72 of 1,434 | 51 days later |
| Real-time prices, 5-minute | 82 of 1,430 | 115 days later |
| Load, 5-minute | 64 of 1,412 | 17 days later |
| Reserve prices | 37 of 1,430 | 6 days later |
| Event messages | 60 of 1,429 | 302 days later |
| Day-ahead prices | none of 1,453 | |

</details>

- **It saves nothing if less than 5 GB is free** on the disk. It changes nothing that the forecast reads.
- **A saved version is never written again.** A revision gets a file of its own next to the first. Each line of `manifest.jsonl` holds NYISO's own time for the file:
  if the first one is long after its day, the file had been revised before it was fetched here.
- **Not kept:** what a growing file showed during its day, since it is fetched once the day is over, and a revision made after the file went offline.
- **A failed run is made good by the next one.** A message box appears only if a file has no copy after seven days. The evening check does not cover this task.
- **These files cannot be downloaded again** (about 1 MB a day), so keep the second copy on another disk. It holds NYISO's values and stays private. After losing the disk, copy it back before the next run.

<details><summary>Set up the task</summary>

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\capture_nyiso.py --copy-to "FOLDER"' -WorkingDirectory "$PWD"
$times = '3:00', '11:30', '19:00' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast first NYISO files' -Action $run -Trigger $times -Settings $rules
```

</details>

## The evening forecast

[Evening forecast](evening_forecast.md), [set-up](evening_forecast.md#files).

- **A try that lacks the newer weather bulletin, some of today's load or the load of one of the six days before saves nothing.** The 23:10 run saves with what it has and names what was missing in its ledger.
- **A missed evening cannot be made good.** The next morning's same-day forecast needs it, so that one is lost too, and with it the noon forecast, which needs a forecast of 06:00.
- **Today's load as first published cannot be fetched again,** so keep its second copy on another disk. After losing the disk, copy it back before the next evening. No try of this is recorded.

## The same-day forecast

[Same-day forecast](today_forecast.md), [set-up](today_forecast.md#files).

- It needs last evening's forecast and the inputs of the 10:00 forecast for that day. Without them it makes none, and says so in its log.
- **A try before 07:00 that lacks a bulletin or some of the load saves nothing.** From 07:00 it saves with what it has, unless it could get nothing new. From 10:00 none is made, and that day is lost to the same-day record.
- No try of copying its second copy back is recorded.

## The noon forecast

[Noon forecast](noon_2027.md), [set-up](noon_2027.md#files).

- It needs a forecast of 06:00 for that day: the [combined](combined_2027.md) one, or the frozen model's if there is none.
- **A try before 12:40 that lacks an hour of this morning's load, or does not believe one, saves nothing.** From 12:40 it saves with what it has and names what was missing in its ledger. From 16:00 none is made.
- **A later try costs hours.** Only hours that begin after it was saved count, so a forecast of 14:10 counts from 15:00.
- The load as first published cannot be fetched again after a lost disk.

## The mix with two other methods

[Mix](mix_2027.md), [set-up and commands](mix_2027.md#set-up). It runs in an environment of its own, `.venv-mix`, because it needs PyTorch.

- **It waits up to 20 minutes for the forecast of 10:00,** because Windows can start both together when the computer comes on late. A try that does not find it saves nothing. After midnight none is made, and that day keeps Gridcast's average in the comparison.
- **It refuses to run** with other package versions, another model or changed frozen code, and says so in its log.
- `.venv\Scripts\python scripts/compare_mix.py --days` lists the days without a mix that counts.
- **If the log says that the ledger was changed or cut,** nothing more is uploaded until it is whole. Take `ledger.jsonl` from the branch, or from the second copy if that one is longer.
- **After losing the disk,** its second copy also holds the pretrained model. Make the environment again. If the ledger on the branch is longer, take that one.

## The combined forecast

The [forecast of record](combined_2027.md) from 1 January 2027, for 10:00, 21:00 and 06:00. It runs in the frozen model's environment.

- **It makes whatever is due and not saved yet,** so start it as often as you like. It belongs after every try of the mix and of the evening and same-day forecasts, with some later tries before midnight.
- **If the mix is missing, so are all three combined forecasts of that day,** because the later ones build on the first. So mend the mix the same day.
- **It mends what a sudden stop can leave behind:** a save cut off halfway, a damaged file, or a ledger that does not continue the one on GitHub. A damaged forecast is made again only while it is due. A ledger is replaced by GitHub's only with `--upload-ledger`, and the log then says MENDED. What was there before is kept under another name.
- **After losing the disk,** if the ledger on the branch is longer, the next run takes that one.

By hand:

```powershell
.venv\Scripts\python scripts/combined_forecast.py --copy-to FOLDER --upload-ledger   # what is due
.venv\Scripts\python scripts/combined_forecast.py --again                            # makes every saved forecast again and compares
```

On the author's computer, since 29 December 2026, it is the second action of the mix, evening and same-day tasks, and has a task of its own. Set up those three first. `FOLDER` here is a folder of its own.

<details><summary>Set up the task and add it to the three others</summary>

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\combined_forecast.py --copy-to "FOLDER" --upload-ledger' -WorkingDirectory "$PWD"
$times = '7:30', '9:50', '11:30', '14:00', '18:00', '21:40', '22:40', '23:50' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast combined forecast' -Action $run -Trigger $times -Settings $rules
foreach ($name in 'Gridcast mix of three methods', 'Gridcast evening load forecast', 'Gridcast same-day load forecast') {
    $task = Get-ScheduledTask -TaskName $name
    $actions = @($task.Actions | Where-Object { $_.Arguments -notlike '*combined_forecast.py*' }) + $run
    $limit = $task.Settings; $limit.ExecutionTimeLimit = 'PT1H'
    Set-ScheduledTask -TaskName $name -Action $actions -Settings $limit | Out-Null
}
```

</details>

## The daily score

One line of the [daily score](../forecasts/README.md#the-daily-score) of the 10:00 forecast for each day that has ended, from January 2027.

- **A day waits until every hour of its load is out,** for up to five days, and holds later days back, so that the lines stay in order. It also waits while GitHub cannot say whether the day's forecast was uploaded in time.
- **After a pause it catches up day by day,** from NYISO's monthly file once the daily one is gone.
- **A line that was written is never changed.** If the ledger is not whole, nothing is added until it has been copied back, from the second copy or the branch.

<details><summary>Set up the task</summary>

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\daily_score.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '8:05', '14:05', '20:05' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast daily score' -Action $run -Trigger $times -Settings $rules
```

</details>

## The public forecasts

[Gridcast's own levels](../forecasts/README.md#gridcasts-own-forecast-is-public) of each saved forecast, and nothing of NYISO's, some minutes after every try of the four forecast tasks (daily, evening, same-day, noon). The second action publishes the [combined forecast](combined_2027.md) of each hour in the same shape.

- **A forecast is published once** and never replaced, here or on the branch. A forecast whose file is not the one its record names is not published, and the log says so.
- **From 1 January 2027 the second action adds to `record.jsonl`** which forecast was the [one of record](../forecasts/README.md#the-forecast-of-record) for each day and hour, once GitHub's upload times settle it. The starts at 00:25 and 10:05 come shortly after the moments that settle which forecast is of record: the start of the day for the forecasts of 10:00 and 21:00, and 10:00 for the one of 06:00.
- **After losing the disk,** the files can also be taken from the branches.
- *Repaired on 27 December 2026:* the second copy kept its first `latest.json`, and each run logged that the file differed. The copy now takes the newer one. The published files and the forecasts in the copy were right throughout.

<details><summary>Set up the task with its two actions</summary>

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\public_forecast.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$also = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\public_combined.py --copy-to "ANOTHER FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '0:25', '6:20', '6:50', '7:20', '8:20', '9:20', '9:40', '10:05', '10:40', '12:20', '12:35', '12:50', '13:10', '13:20', '14:20', '15:20', '17:10', '21:25', '22:25', '23:25' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast public forecast' -Action $run, $also -Trigger $times -Settings $rules
```

</details>

## The operator's forecast and the simple rule

The middle of [NYISO's forecast and of the stronger simple rule](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) for each day that is over. That page says what is copied and what never is.

- **A day is published once** and never replaced, here or on the branch. A day whose file is not the one its record names is not published, and the log says so.
- **To take it all away,** disable the task and delete the branch `operator-and-rule` on GitHub. Nothing else depends on it. The site reads the branch once an hour and stops drawing the two lines at its next reading. Copies that others made by then stay with them.

<details><summary>Set up the task</summary>

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\operator_and_rule.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '0:20', '3:20', '6:35', '9:45' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast operator and rule' -Action $run -Trigger $times -Settings $rules
```

</details>

## The time-stamps

A [second clock](../forecasts/README.md#a-second-clock) for each record: the checksum of its newest line goes to two public time-stamp authorities, and their signed replies are kept and uploaded.

- **Only a checksum leaves this computer.** No account is needed, and a line is stamped once by each authority.
- **An authority that does not answer is asked again by the next run.** A kept stamp is never replaced, here or on the branch.
- **After losing the disk,** the files can also be taken from the branch.
- `.venv\Scripts\python scripts/time_stamps.py --check` reads every stamp again and lists the days stamped in time. With `--openssl-roots FILE` it also verifies each signature with OpenSSL.
- After a change to the rules of the test or the code that applies them, `scripts/time_stamps.py --rules` adds the line that `forecasts/rules.jsonl` needs.

<details><summary>Set up the task</summary>

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\time_stamps.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '6:30', '8:30', '10:45', '12:30', '12:45', '12:55', '13:15', '14:30', '15:30', '17:15', '21:30', '22:30', '23:30' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast time-stamps' -Action $run -Trigger $times -Settings $rules
```

</details>

## Check an existing backup

Between daily runs, run `.venv\Scripts\python scripts/audit_copy.py FOLDER --ledger forecasts/ledger.jsonl`, with an independent ledger from the same point in
time. It only reads. It checks the entire ledger, including its last line, and the contents of every recorded forecast, input snapshot, monthly training table and
fixed history file. For a retry, the CSV, daily inputs and training table must match the same ledger entry. This catches changes that leave the file size unchanged.

A nonzero exit means the check failed. Keep both copies and investigate the reported files before restoring. A newer ledger can also explain a difference. Never
shorten either ledger to make them match. The check cannot spot a forecast absent from both records. It does not check upload times, decide which forecasts count,
or replace a replay.

## After losing the disk

1. Clone the repository and install Python 3.10.11 with `requirements-lock.txt` in `.venv`.
2. Create `data/live` and `data/silver`, and put the files of the copy in their places, **all but the ledger**. The clone brings GitHub's ledger. Use the one
   from the copy only if it is longer and begins with GitHub's.
3. Run `.venv\Scripts\python scripts/remake_days.py --all`. Every saved day should come out *same file byte for byte*. The script ends with 2 until there are seven
   days from two months, which matters only for a move. Days whose files are lost are named, and do not stop the next step.
4. Run `.venv\Scripts\python scripts/forecast_tomorrow.py --copy-to FOLDER --upload-ledger`. The upload needs a sign-in to GitHub that git remembers.
5. Set up the daily task again (below), then the other ten from their sections and linked pages. The combined forecast's goes after the three it is added to.

<details><summary>Set up the daily task</summary>

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\forecast_tomorrow.py --copy-to "FOLDER" --upload-ledger' -WorkingDirectory "$PWD"
$times = '9:30', '10:30', '13:00', '17:00', '21:00', '22:05', '22:50', '23:40' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast daily load forecast' -Action $run -Trigger $times -Settings $rules
```

</details>

On another computer or system the rules for moving the daily run apply first.

**Tried on 26 December 2026** in a new folder with nothing but the code and the second copy: all six saved forecasts came out byte for byte, and a
new run made the forecast for 27 December in 72 seconds from 1.4 MB of new downloads, with inputs equal to the official ones and the same
forecast files. **Not tried:** a loss later in the year, when NYISO has removed older daily files. Past load and load forecasts then come from its archive. Its
weather and solar files have no such second source, and depend on NYISO still listing them.
