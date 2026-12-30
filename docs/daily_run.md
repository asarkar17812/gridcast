# Alerts, copies and recovery for the daily run

*Since 30 December 2026 the same programs run [on Amazon](amazon.md), and that page says what happens there.* The Windows tasks on this
page are switched off. They are the way back if Amazon fails for longer. What is said here about records, second copies and recovery
holds for both.

Until then the daily forecast was made by a Windows task ([test rules](../forecasts/README.md)). This page is about what happens when
something goes wrong with it. A lost day of the 2027 test cannot be made good later. All times are New York time.

The task, *Gridcast daily load forecast*, runs at 9:30, 10:30, 13:00, 17:00, 21:00, 22:05, 22:50 and 23:40 and logs to `data/live/run.log`.
To pause it, or one of the nine tasks below, run `Disable-ScheduledTask -TaskName 'NAME'` in PowerShell;
`Enable-ScheduledTask` starts it again.

## Who notices what

| Trouble | What happens | When you hear of it |
|---|---|---|
| A download or model fails | The next run tries again. If the main forecast is still missing after a run from 21:00 on, a message box. The evening check too | from 21:00, or when the evening check runs |
| Only the filter's forecast is missing | The next run tries again. No message box, only the evening check | planned hourly from 11:23 to 22:23, in fact hours later |
| The upload or the second copy fails | The next run tries again. From 21:00 on a message box. The evening check sees a missing upload, not a missing copy | the same |
| The computer is off, signed out or offline, or the task does not start | Evening check | the same |
| The ledger shows that a forecast would not count: changed code, other package versions, made too late, a line that does not fit | Evening check | the same |

The [evening check](../.github/workflows/evening_check.yml) runs on GitHub's computers and reads only the public ledger
([`scripts/evening_check.py`](../scripts/evening_check.py)). If something is missing, its run fails, and GitHub sends an e-mail to the person who last
changed its schedule, if their settings ask for it: on GitHub under *Settings, Notifications, System, Actions*, choose e-mail. To see
whether an e-mail arrives, start *Evening check* by hand on the repository's *Actions* page with *rehearsal* ticked. That one goes to
whoever starts it, so it tests the settings and not the schedule.

**No e-mail is no proof that all is well.** GitHub says that scheduled runs can start late or be dropped when it is busy. The first of each
evening was due at 18:23. On 26 December 2026 it began at 21:41, and on 27 December, with five planned, at 21:58. The others came after midnight or not at all. So since
28 December the check is planned every hour from 11:23, when the runs of 9:30 and 10:30 should have saved the forecast. If the delay stays the same, a lost morning
is known in the afternoon. A real loss can bring up to twelve e-mails, and a morning on which a source cannot be reached some, though the later runs then mend it. The check does nothing in a repository
of another name. It cannot see when a line arrived or whether a forecast file is damaged: `scripts/live_report.py`, on the computer with
the files, checks both.

**The last tries.** Until 28 December 2026 the last run was that of 21:00, and Windows ended any run after one hour. If NYISO's servers accept a request and never answer, a run from 20:00 on, which makes do without them, needs
more than an hour (tried with made-up servers), so Windows would have ended it before it saved anything. Now a run may take two hours, and there are three more tries before midnight. One of them is skipped if the run before is still going. The message box is a program of its own, so an open box holds nothing up.

**An upload that was cut off.** If the computer stops while git writes, it can leave a lock or an empty file behind, and until 28 December 2026 every later upload would have failed on it. Now a lock older than ten minutes is removed, and git forces its files to the disk.
On the author's computer the same holds for every other git command in this repository, since 28 December 2026: `git config --local core.fsync all`. A commit made by hand a moment before a sudden stop is then whole as well. `git config --local --unset core.fsync` takes it back.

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

This has been tested on made-up days only. Note it in the change list of the [test rules](../forecasts/README.md).

## First versions of other NYISO files

NYISO takes a daily file offline after about ten days, and its archive then holds only the newest version. The forecast's own files are kept as they were
first fetched. [`scripts/capture_nyiso.py`](../scripts/capture_nyiso.py) does the same for seven files that the forecast does not use: day-ahead prices,
hourly and 5-minute real-time prices, 5-minute load, reserve prices, event messages and NYISO's look-ahead.

**How often it matters.** Days from 2023 to 2026 whose archived file was written again more than 12 hours after the day ended, by the archive's file times. That does not show whether a value changed:

| File | Days | Latest |
|---|---|---|
| Real-time prices, hourly | 72 of 1,434 | 51 days later |
| Real-time prices, 5-minute | 82 of 1,430 | 115 days later |
| Load, 5-minute | 64 of 1,412 | 17 days later |
| Reserve prices | 37 of 1,430 | 6 days later |
| Event messages | 60 of 1,429 | 302 days later |
| Day-ahead prices | none of 1,453 | |

- **It is apart from the forecast.** It has its own task (*Gridcast first NYISO files*), folder (`data/bronze/nyiso_first`), list, lock and log (`run.log` there), and changes
  nothing that the forecast reads. It saves nothing if less than 5 GB is free on the disk.
- **A saved version is never written again.** A revision gets a file of its own next to the first. Each line of `manifest.jsonl` holds NYISO's own time for the file:
  if the first one is long after its day, the file had been revised before it was fetched here.
- **Files that grow are fetched once their day is over,** so what they showed during the day is not kept. A revision made after the file went offline is not seen either.
- **A failed run is made good by the next one.** A message box appears only if a file has no copy after seven days. The evening check does not cover this task.
- **Size:** about 1 MB a day. These files cannot be downloaded again, so keep the second copy on another disk. It holds NYISO's values and stays private.
- **After losing the disk,** copy the second copy back to `data/bronze/nyiso_first` before the next run.

To set up its task, in PowerShell from the project folder, on a computer that keeps New York time:

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\capture_nyiso.py --copy-to "FOLDER"' -WorkingDirectory "$PWD"
$times = '3:00', '11:30', '19:00' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast first NYISO files' -Action $run -Trigger $times -Settings $rules
```

## The evening forecast

The task *Gridcast evening load forecast* makes the [evening forecast](evening_forecast.md) at 21:10, with further tries at 22:10 and 23:10. It keeps its own files under `data/evening`, has its own lock, log and ledger, and only reads from the daily forecast. Of the other forecasts, only the same-day one depends on it.

- **A try that lacks the newer weather bulletin, some of today's load or the load of one of the six days before saves nothing,** and the next one tries again. The 23:10 run saves with what it has and names what was missing in its ledger.
- **No message box and no e-mail.** Trouble is in `data/evening/run.log`. A missed evening cannot be made good, and costs that day of the evening record only.
- **Its ledger goes to the branch `evening-record`,** never to the main branch, so the two uploads cannot collide. A push that fails is tried again by the next run.
- **Its second copy** is a folder of its own, given with `--copy-to`. Today's load as first published cannot be fetched again, so keep it on another disk.
- **After losing the disk,** copy that folder back to `data/evening` before the next evening. No try of this is recorded. The set-up command is on [its page](evening_forecast.md#files).

## The same-day forecast

The task *Gridcast same-day load forecast* makes the [same-day forecast](today_forecast.md) at 06:10, with further tries at 06:40, 07:10, 08:10 and 09:10. It keeps its own files under `data/today` and only reads from the other two forecasts. It needs last evening's forecast and the inputs of the 10:00 forecast for that day: on a morning without them it makes none, and says so in
`data/today/run.log`. Its ledger goes to the branch `today-record`, and its second copy to a folder of its own.

- **A try before 07:00 that lacks a bulletin or some of the load saves nothing.** From 07:00 it saves with what it has, unless it could get nothing new. From 10:00 none is made, and that day is lost to the same-day record.
- **No message box and no e-mail.** Trouble is in `data/today/run.log`.
- **After losing the disk,** copy its second copy back to `data/today`. No try of this is recorded. The set-up command is on [its page](today_forecast.md#files).

## The noon forecast

*Added on 28 December 2026.* The task *Gridcast noon forecast* makes the [noon forecast](noon_2027.md) at 12:10, with further tries at 12:25, 12:40, 13:10, 14:10 and 15:10. It keeps its own files under `data/noon`, has its own lock, log and ledger, and only reads from the other forecasts. It needs a forecast of 06:00 for that day: the [combined](combined_2027.md) one, or the frozen model's if there is none. On a day without either it makes none.

- **A try before 12:40 that lacks an hour of this morning's load, or does not believe one, saves nothing,** and the next one fetches NYISO's file again. From 12:40 it saves with what it has and names what was missing in its ledger. From 16:00 none is made, and that day is lost to the noon record only.
- **A later try costs hours.** Only hours that begin after it was saved count, so a forecast of 14:10 counts from 15:00.
- **No message box and no e-mail.** Trouble is in `data/noon/run.log`.
- **Its ledger goes to the branch `noon-record`,** never to the main branch. A push that fails is tried again by the next run.
- **After losing the disk,** copy its second copy back to `data/noon`. The load as first published cannot be fetched again. The set-up command is on [its page](noon_2027.md#files).

## The mix with two other methods

The task *Gridcast mix of three methods* records the [mix](mix_2027.md) for tomorrow at 9:35, with further tries at 10:35, 13:05, 17:05, 21:05, 22:10, 22:55 and 23:45: five minutes after each try of the daily forecast (until 29 December 2026: 10:15, 11:15, 13:45, 17:45 and 21:45). It keeps its own files under `data/mix`, has its own lock, log and ledger, and only reads from the daily forecast. It runs in an environment of its own, `.venv-mix`, because it needs PyTorch.

- **It waits up to 20 minutes for the forecast of 10:00,** because Windows can start both together when the computer comes on late. A try that does not find it by then saves nothing, and the next one tries again. After midnight none is made, and that day keeps Gridcast's average in the comparison.
- **It refuses to run** with other package versions, another model or changed frozen code, and says so in its log.
- **No message box and no e-mail.** Trouble is in `data/mix/run.log`. `.venv\Scripts\python scripts/compare_mix.py --days` lists the days without a mix that counts.
- **Its ledger goes to the branch `mix-record`,** never to the main branch. A push that fails is tried again by the next run.
- **If the log says that the ledger was changed or cut,** nothing more is uploaded until it is whole. Take `ledger.jsonl` from the branch, or from the second copy if that one is longer.
- **After losing the disk,** copy its second copy back to `data/mix`, which also holds the pretrained model, and make the environment again. If the ledger on the branch is longer, take that one. The commands are on [its page](mix_2027.md#set-up).

## The combined forecast

*Added on 28 December 2026.* `scripts/combined_forecast.py` makes the [combined forecast](combined_2027.md), which is the forecast of record from 1 January 2027, for 10:00, 21:00 and 06:00. It keeps its own files under `data/combined`, has its own lock, log and ledger, and only reads what the frozen model's runs and the mix have saved. It runs in the frozen model's environment and takes a few seconds.

- **It makes whatever is due and not saved yet,** so it can be started at any time and as often as you like. It belongs after every try of the mix, of the evening forecast and of the same-day forecast, with some later tries before midnight.
- **If the mix is missing, so are all three combined forecasts of that day,** because the later ones build on the first. The frozen model's stand in, and the day counts. So the mix is worth mending on the same day.
- **No message box and no e-mail.** Trouble is in `data/combined/run.log`.
- **Its ledger goes to the branch `combined-record`,** never to the main branch. A push that fails is tried again by the next run.
- **It mends what a sudden stop can leave behind:** a save cut off halfway, a damaged file, or a ledger that does not continue the one on GitHub. A damaged forecast is made again only while it is due. A ledger is replaced by GitHub's only with `--upload-ledger`, and the log then says MENDED. What was there before is kept under another name.
- **After losing the disk,** copy its second copy back to `data/combined`. If the ledger on the branch is longer, the next run takes that one.

*On the author's computer since 29 December 2026:* it is the second action of the tasks of the mix, the evening forecast and the same-day forecast, so it runs right after each of them, and a task of its own tries again through the day. `FOLDER` is a folder of its own for the second copy.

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

By hand:

```powershell
.venv\Scripts\python scripts/combined_forecast.py --copy-to FOLDER --upload-ledger   # what is due
.venv\Scripts\python scripts/combined_forecast.py --again                            # makes every saved forecast again and compares
```

## The daily score

From 1 January 2027 the task *Gridcast daily score* writes the [daily score](../forecasts/README.md#the-daily-score) of the forecast of 10:00 at 08:05, with further tries at 14:05 and 20:05: one line for each day that has ended, once its load is out. It keeps its own files under `data/score`, has its own lock, log and ledger,
and only reads from the daily forecast. Before January it writes nothing.

- **A day waits until every hour of its load is out,** for up to five days, and holds later days back, so that the lines stay in order. It also waits while GitHub cannot say whether the day's forecast was uploaded in time.
- **After a pause it catches up day by day,** from NYISO's monthly file once the daily one is gone.
- **No message box and no e-mail.** Trouble is in `data/score/run.log`. A line that was written is never changed. If the ledger is not whole, nothing is added until it has been copied back.
- **Its ledger goes to the branch `score-record`,** never to the main branch. A push that fails is tried again by the next run.
- **After losing the disk,** copy its second copy back to `data/score`, or take `ledger.jsonl` from the branch.

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\daily_score.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '8:05', '14:05', '20:05' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast daily score' -Action $run -Trigger $times -Settings $rules
```

## The public forecasts

The task *Gridcast public forecast* publishes [Gridcast's own levels](../forecasts/README.md#gridcasts-own-forecast-is-public) of each saved forecast. It runs some minutes after every try of the four forecast tasks: at 09:40, 10:40, 13:10 and 17:10 for the forecast of 10:00, at 21:25, 22:25 and 23:25 for the evening forecast, and at
06:20, 06:50, 07:20, 08:20 and 09:20 for the same-day forecast, and since the end of December 2026 at 12:20, 12:35, 12:50, 13:20, 14:20 and 15:20 for the noon forecast. It keeps its files under `data/public`, has its own lock, log and ledger, and uploads to the branch `public-forecast`.

- **Only seven named columns leave a saved file.** NYISO's forecast, the simple rules and the load are never copied.
- **A forecast is published once** and never replaced, here or on the branch. A forecast whose file is not the one its record names is not published, and the log says so.
- **No message box and no e-mail.** Trouble is in `data/public/run.log`. A forecast that is not published counts as before.
- **After losing the disk,** copy its second copy back to `data/public`, or take the files from the branch.
- *Repaired on 27 December 2026:* the second copy kept its first `latest.json` and the log said at each run that the file differed. That file is a view of the newest forecasts and no record, so the copy now takes the newer one. The published files and the forecasts in the copy were right throughout.
- *Added on 28 December 2026:* the task has a second action, [`scripts/public_combined.py`](../scripts/public_combined.py), which runs after the first. It publishes the [combined forecast](combined_2027.md) of each hour in the same shape to the branch `public-forecast-combined`, from `data/combined` into `data/public_combined`. From 1 January 2027 it also adds to `record.jsonl`
  there which forecast was the [one of record](../forecasts/README.md#the-forecast-of-record) for each day and hour, once GitHub's upload times settle it. The frozen model's forecasts stay on `public-forecast`, untouched.
- *Added on 29 December 2026:* two more starts, at 00:25 and 10:05, shortly after the moments that settle which forecast is of record: the start of the day for the forecasts of 10:00 and 21:00, and 10:00 for the one of 06:00.

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\public_forecast.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$also = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\public_combined.py --copy-to "ANOTHER FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '0:25', '6:20', '6:50', '7:20', '8:20', '9:20', '9:40', '10:05', '10:40', '12:20', '12:35', '12:50', '13:10', '13:20', '14:20', '15:20', '17:10', '21:25', '22:25', '23:25' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast public forecast' -Action $run, $also -Trigger $times -Settings $rules
```

## The operator's forecast and the simple rule

*Added on 28 December 2026.* The task *Gridcast operator and rule* publishes the middle of [NYISO's forecast and of the stronger simple rule](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) for each day that is over, at 00:20, with further tries at 03:20, 06:35 and 09:45. It keeps its files under `data/others`, has its own lock, log and ledger, and uploads
to the branch `operator-and-rule`, apart from everything else.

- **Only two named columns leave a saved file,** and only after the day has ended. No range, no other rule, nothing of the filter, no input and no load is copied.
- **A day is published once** and never replaced, here or on the branch. A day whose file is not the one its record names is not published, and the log says so.
- **No message box and no e-mail.** Trouble is in `data/others/run.log`. A day that is not published counts as before.
- **To take it all away,** disable the task and delete the branch `operator-and-rule` on GitHub. Nothing else depends on it. The site reads the branch once an hour and stops drawing the two lines at its next reading. Copies that others made by then stay with them.

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\operator_and_rule.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '0:20', '3:20', '6:35', '9:45' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast operator and rule' -Action $run -Trigger $times -Settings $rules
```

## The time-stamps

The task *Gridcast time-stamps* gives each record a [second clock](../forecasts/README.md#a-second-clock). After the runs of the other tasks it sends the checksum of each record's newest line to two public time-stamp authorities, keeps their signed replies under `data/stamps` and uploads them to the branch `time-stamps`. It runs at
06:30, 08:30, 10:45, 12:30, 12:45, 12:55, 13:15, 14:30, 15:30, 17:15, 21:30, 22:30 and 23:30, has its own lock and log, and only reads the records.

- **Only a checksum leaves this computer.** No account is needed, and a line is stamped once by each authority.
- **An authority that does not answer is asked again by the next run.** No message box and no e-mail. Trouble is in `data/stamps/run.log`. A missing stamp costs no forecast and no day.
- **A kept stamp is never replaced,** here or on the branch.
- **After losing the disk,** copy its second copy back to `data/stamps`, or take the files from the branch.

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\time_stamps.py --copy-to "FOLDER" --upload' -WorkingDirectory "$PWD"
$times = '6:30', '8:30', '10:45', '12:30', '12:45', '12:55', '13:15', '14:30', '15:30', '17:15', '21:30', '22:30', '23:30' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast time-stamps' -Action $run -Trigger $times -Settings $rules
```

`.venv\Scripts\python scripts/time_stamps.py --check` reads every stamp again and lists the days stamped in time. With `--openssl-roots FILE` it also verifies each signature with OpenSSL. After a change to the rules of the test or the code that applies them, `scripts/time_stamps.py --rules` adds the line that `forecasts/rules.jsonl` needs.

## Check an existing backup

Between daily runs, use `.venv\Scripts\python scripts/audit_copy.py FOLDER --ledger forecasts/ledger.jsonl` with an
independent ledger from the same point in time. This reads the backup without changing it. It checks the
entire ledger, including its last line, and the contents of every recorded forecast, input snapshot,
monthly training table and fixed history file. For a retry, the CSV, daily inputs and training table must
match the same ledger entry. This catches changes that leave the file size unchanged.

A nonzero exit means the check failed. Keep both copies and investigate the reported files before
restoring. A newer ledger can also explain a difference. Never shorten either ledger to make them
match. The check cannot spot a forecast absent from both records. It does not check upload times,
decide which forecasts count, or replace a replay.

## After losing the disk

1. Clone the repository and install Python 3.10.11 with `requirements-lock.txt` in `.venv`.
2. Create `data/live` and `data/silver`, and put the files of the copy in their places, **all but the ledger**. The clone brings GitHub's ledger. Use the one
   from the copy only if it is longer and begins with GitHub's.
3. Run `.venv\Scripts\python scripts/remake_days.py --all`. Every saved day should come out *same file byte for byte*. The script ends with 2 until there are seven
   days from two months, which matters only for a move. Days whose files are lost are named, and do not stop the next step.
4. Run `.venv\Scripts\python scripts/forecast_tomorrow.py --copy-to FOLDER --upload-ledger`. The upload needs a sign-in to GitHub that git remembers.
5. Set up the task again. In PowerShell, from the project folder, on a computer that keeps New York time:

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\forecast_tomorrow.py --copy-to "FOLDER" --upload-ledger' -WorkingDirectory "$PWD"
$times = '9:30', '10:30', '13:00', '17:00', '21:00', '22:05', '22:50', '23:40' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast daily load forecast' -Action $run -Trigger $times -Settings $rules
```

The second line sets plain clock times. Without its last part Windows stores them with today's distance from UTC, and every run moves by an hour when the clocks change.

The other nine tasks are set up separately: the commands for the first NYISO files, the daily score, the public forecasts, the operator's forecast and the time-stamps are above, and those
for the evening, same-day and noon forecasts and the mix are on their pages.

On another computer or system the rules for moving the daily run apply first.

**Tried on 26 December 2026** in a new folder with nothing but the code and the second copy: all six saved forecasts came out byte for byte, and a
new run made the forecast for 27 December in 72 seconds from 1.4 MB of new downloads, with inputs equal to the official ones and the same
forecast files. Not tried: a loss later in the year, when NYISO has removed older daily files. Past load and load forecasts then come from its archive. Its
weather and solar files have no such second source, and depend on NYISO still listing them.
