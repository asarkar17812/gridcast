# Gridcast's evening forecast

*Fixed on 27 December 2026, before its first day that counts. Anything added later is marked with its date. The [forecast of 10:00](load_model.md), its record and its [2027 test](../forecasts/README.md) stay as they are.*

**What it is.** A second forecast of tomorrow's load, made from 21:00 New York time: the forecast of 10:00, brought up to date with what has become known since.

**Why.** At 10:00 [nothing that was tried](all_cases.md) made the forecast better in every season and at every load level. At 21:00 one fixed set of terms did, on years already seen. Most of that comes from knowing more: the afternoon's load, and a
newer weather bulletin. Of its 5.5% over all hours, 2.2 points come from the two weather corrections, which need nothing later than 10:00, and the rest from the news.

## The model

For each hour and all seven levels $q$ of the forecast of 10:00, with $w$ the width of its 90% range:

$$q_{\text{evening}} = q + \tfrac{w}{4} (m + r + u)$$

Each of $m$, $r$ and $u$ is a sum of terms with fixed weights, held between -1 and 1. Each term is held between -3 and 3. Nothing is fitted when a forecast is made.

**$m$, mild days:** the [mild-day correction](mild_day_2027.md), as published.

**$r$, rain, snow and sun,** from the bulletin that the forecast of 10:00 used:

| Term | Value | Weight |
|---|---|---|
| Rain on cold days | cold × (chance of rain ÷ 100 less 0.15) | 0.153 |
| Rain on warm days | warm × (chance of rain ÷ 100 less 0.15) | -0.043 |
| Snow | inches in six hours, at most 3 | 0.118 |
| Sun on cold days | cold × (solar radiation less the usual) ÷ 20 | -0.157 |
| Sun on warm days | warm × (solar radiation less the usual) ÷ 20 | 0.153 |

**$u$, the news since 10:00:**

| Term | Value | Weight |
|---|---|---|
| Newer bulletin warmer, on warm days | warm × change of the day's mean temperature ÷ 0.75 °C | 0.215 |
| Newer bulletin warmer, on cold days | cold × the same | -0.183 |
| Newer bulletin more humid, on warm days | warm × change of the day's mean wet bulb ÷ 0.75 °C | 0.146 |
| Newer bulletin cloudier, on warm days | warm × change of the hour's cloud ÷ 25 points | -0.067 |
| Today's load above today's forecast | mean miss today, in quarters of the range | 0.225 |
| The same on warm days | warm × the same | 0.002 |

- *Warm* and *cold* depend on the day's mean temperature in the inputs of 10:00: 0 at 15 °C, rising evenly to 1 at 21 °C and at 9 °C.
- **Bulletins** are the National Weather Service's station bulletins (NBS) for Central Park. The *newer* one is the newest that started at least six hours before 21:00, usually at 18 UTC. *Change* is its value less that of the bulletin behind the forecast of 10:00, over the
  hours of tomorrow, with three-hourly values interpolated. Rain and snow count for the six hours that end at their time; an hour is named by its start. The *usual* sun is a table by month and hour in the code. The wet bulb follows from temperature and dew point by Stull's formula of 2011, as in [`load_inputs.py`](../src/gridcast/load_inputs.py). A missing value (a blank or -99) counts as usual weather, or as no change.
- **Today's miss** is NYISO's hourly load less the middle of today's forecast of 10:00, divided by a quarter of that hour's range and held within 3, averaged over the hours that start from 09:00 to 19:00. Load for an hour counts as known two hours after the hour starts.
- **In words:** if today's load ran above the forecast, about a fifth of that carries over to tomorrow. If the newer bulletin is warmer, load goes up on a warm day and down on a cold one.
- **What cannot be had counts as no news** and is named in the record. Before 23:00 a run that lacks the newer bulletin or any of today's eleven hours saves nothing, and the next run tries again. From 23:00 it saves with what it has. Without the forecast of 10:00 for tomorrow there is
  no evening forecast.
- The weights come from one ridge fit each on January 2024 to November 2026. If this text and the files with the checksums below differ, the files decide.

## On years already seen

2025 and January to November 2026, against the forecast of 10:00, with weights from earlier months only. These years chose the corrections, so this **confirms nothing**.

| Case | Hours | Range loss, MW | Cut (95% interval) |
|---|---|---|---|
| All hours | 16,765 | 32.27 → 30.50 | 5.5% (3.7 to 7.4) |
| 2025 | 8,749 | 29.91 → 28.43 | 4.9% (3.1 to 6.8) |
| 2026 | 8,016 | 34.86 → 32.76 | 6.0% (2.8 to 9.1) |
| December to February | 3,576 | 27.99 → 25.20 | 10.0% (5.1 to 14.9) |
| March to May | 4,403 | 23.43 → 21.92 | 6.4% (2.7 to 10.3) |
| June to August | 4,416 | 55.15 → 53.55 | 2.9% (0.2 to 5.1) |
| September to November | 4,370 | 21.57 → 20.20 | 6.4% (2.2 to 10.0) |
| Peak below 7,000 MW | 12,349 | 24.01 → 22.61 | 5.8% (3.8 to 7.9) |
| 7,000 to 8,000 MW | 2,448 | 45.91 → 43.61 | 5.0% (-0.9 to 10.8) |
| 8,000 to 9,000 MW | 1,200 | 56.24 → 54.52 | 3.0% (-1.8 to 7.2) |
| 9,000 MW or more | 768 | 84.13 → 78.01 | 7.3% (1.8 to 11.0) |
| 5% of hours forecast highest | 840 | 85.12 → 80.56 | 5.3% (1.5 to 8.5) |

- **Summer is the weakest part.** June to August 2025 gained 3.7% (1.3 to 6.4), 2026 gained 2.1% (-2.3 to 5.7).
- **Compared like with like:** a simple rule made at 21:00 is itself 3.0% better than the same rule at 10:00. The evening forecast beat that rule by 8.8% (6.3 to 11.3) over all hours. In June to August (3.1%, -0.2 to 6.1) and on days of 9,000 MW or more
  (2.1%, -2.4 to 5.7) its lead over the rule is not established. At 10:00 the frozen average led its rule by 3.9% (0.7 to 6.7) in June to August and by nothing on those days (-1.1%, -5.0 to 2.5).
- **The news by itself,** on the forecast of 10:00 without the two corrections, gave 3.5% (2.0 to 5.0).
- It runs 6.9 MW too high on average, the forecast of 10:00 2.8.

## The record

[`evening_run.py`](../src/gridcast/evening_run.py) makes one forecast a day and keeps it under `data/evening`, apart from the daily forecast, from which it only reads.

- **Saved once.** The file is written once, from 21:00 on the day before and before the day begins, and never changed. Its ledger holds for each day: when it was made, the checksums of the forecast, of the forecast of 10:00 and its inputs, of NYISO's load file and of both bulletins as fetched,
  what was missing, and the checksums of the model files and of the files that read the bulletins and the load. Each line holds the checksum of the line before.
- **A later run gives the same forecast** as one at 21:00 if NYISO has not changed today's hours up to 19:00: later hours and newer bulletins are left out.
- **A day counts** if its file matches its ledger line, was made in that time, and the three model files were the ones named below. A day recorded twice counts by its first line whose file matches. For the comparisons its forecast of 10:00 must count in the 2027 test as well.
- **A second copy** of `data/evening` is kept with `--copy-to`, best on another disk: today's load as first published cannot be fetched again.
- **The files stay private,** like those of 10:00, because they are derived from NYISO's forecast. Days in December 2026 are practice.
- **Its ledger is public from its first line** (added on 27 December 2026, before the first forecast was saved). With `--upload-ledger` each run pushes the new lines to the branch [`evening-record`](https://github.com/asarkar17812/gridcast/tree/evening-record) of this repository, which holds
  nothing else ([`evening_upload.py`](../src/gridcast/evening_upload.py)). GitHub's own time of each push shows when a line became public. Without it, the times in the ledger are this computer's own and prove nothing to a reader. Days whose line was public before they began
  will be reported apart. The upload never touches the main branch, so it cannot get in the way of the daily ledger's.

## How it will be judged

Fixed before the first day that counts.

1. **When:** once, after the final score of the 2027 test has been saved, so not before 1 March 2028. One interim look may be quoted from 1 May 2027: January to April, labelled interim, deciding nothing.
2. **Which days:** the 51 whole weeks from Monday 4 January to Sunday 26 December 2027; days that count here and in the 2027 test, with the hours and load files of its final score. Fewer than 300 such days give "incomplete".
3. **Loss:** range loss, the mean pinball loss over the seven levels, summed by week.
4. **Two questions,** each with weekly losses $a_w$ (evening forecast) and $b_w$ (opponent), $d_w=a_w-b_w$, and "yes" if

$$\frac{-\sum d_w}{1.3\sqrt{\tfrac{n}{n-1}\sum (d_w-\bar d)^2}}\ge 2.242$$

   for 51 weeks (the matching value of Student's t for fewer):

   - **A. Is it better than the forecast of 10:00?** The opponent is the frozen average as saved.
   - **B. Is it better than a simple rule made at the same hour?** The opponent is the stronger simple rule as saved at 10:00 (`strong_rule`), with all levels moved by a quarter of $t - e$. Here $t$ is the mean of load less NYISO's forecast over the hours of today that start from
     00:00 to 19:00, with the load of the file the evening run kept and the forecast in today's saved file (`iso_forecast`), and $e$ is the morning's miss in tomorrow's saved inputs (`miss_morning`). If either is missing, the rule stays as it was at 10:00.

5. **What follows.** If A holds, the evening forecast stays. If its estimated gain is zero or less, it is dropped. Anything else is "not shown": it runs on, and is read once more for 104 weeks to 31 December 2028, on or after 1 March 2029, with the
   [second boundary](v2_2027_rule.md#added-before-the-first-day) of the other comparisons and 300 days of 2028. If A fails there, it is dropped. B decides nothing about keeping it, but its answer is given wherever A's is.
6. **All cases:** the cut against the forecast of 10:00 is reported for the four seasons and the four load levels of the [screen](all_cases.md). "Better in all cases" means all eight are above zero. With eight small samples that can fail or pass by chance, so it is reported and decides nothing.

| If the true gain is | A is shown at the first look | by the second | B at the first look | by the second |
|---|---|---|---|---|
| nothing | 1% | 1 to 2% | 1 to 3% | 2 to 6% |
| half of what was seen (2.7% for A, 4.4% for B) | 15 to 20% | 46 to 53% | 28 to 41% | 70 to 73% |
| all that was seen (5.4% and 8.7%) | 86% | 100% | 95 to 98% | 100% |

*Simulated from the weeks of 2025 and 2026 in blocks of 4 to 13, by two separate programs.*

*Added on 27 December 2026, before the first forecast was saved:* [`compare_evening.py`](../scripts/compare_evening.py) applies this rule, SHA-256 `975098f6893b6485e6128efea5319f306ef7481c04a9fa03d25281089ab02fbb` (line endings normalised). It reads the evening forecasts as they were saved and never makes one again.
It may be repaired until it is used, with a note and the date here. Three points that the text above leaves to it: an evening forecast counts only if the ledger line after it still fits it; the load levels are taken from NYISO's forecast peak in the saved file of 10:00; and a case without a single
hour is not above zero, so "better in all cases" then fails.

*27 December 2026, later the same day, still before the first forecast was saved:* the script was repaired after an independent check, and its SHA-256 is now `64ecb1e326be5760a96b40d5fe54b3c5e74207c8f66f12e70a69b31c31d47e93`. It stops, and writes no result, while GitHub's list of the pushes cannot be read. It reports the days
without any evening forecast and the days on which the simple rule of 21:00 could not be moved. A day's first line whose file matches decides, as the text above says. Each evening's run now also saves GitHub's list of the pushes to the branch on this computer (`data/evening/uploads.jsonl`), in case
GitHub stops listing old ones.

*27 December 2026, later still, before the first forecast was saved:* the script was repaired once more, and its SHA-256 is now `f2c3e2e9da7e9799a8d2d19a373b2b2d1ba02020820ab759ea4442320dce5054`. If a file that the evening run read and the simple rule of 21:00 needs can no longer be read (the load file it kept, tomorrow's saved inputs, or today's
forecast of 10:00), that day is left out of question B and named. Before, the rule stayed unmoved on such a day, which made it easier to beat. Nothing else changed.

*27 December 2026, once more, before the first forecast was saved:* repaired after a second independent check, SHA-256 now `fe9cdca60a5d17be2b00f445e4d360860726a2281f5291aeef7f79b59f926dff`. Two points. A day counts as lost only if the evening run had a load file: without one the rule stays as it was at 10:00 and needs none of
these files. And question B gets an answer only if the rule can be made on at least 300 days of the year. With fewer it is called "incomplete", as question A is.

*27 December 2026, later still:* `evening_run.py` and `evening_upload.py` were opened so that the [same-day forecast](today_forecast.md) can share their code. What they do for the evening forecast is unchanged, and its tests pass as before.

## What this can and cannot show

- **A is nearly a foregone conclusion,** because a later forecast knows more. B is the fair question, and on past years it was open in summer and at high load.
- **It holds the mild-day correction,** whose [own test](mild_day_2027.md) says that corrected forecasts of 2027 are neither made nor scored before 1 March 2028. That still holds for the corrected forecast of 10:00. Here the correction is one of three parts of a sum that is made every evening,
  and an interim figure for that sum may be quoted from 1 May 2027. Nothing in the correction's test can be changed by it.
- **Live, it sees first-published load.** The past years used NYISO's final values. The first values may differ, so it could do slightly worse than above.
- **The six-hour rule is cautious.** Bulletins are usually out within two hours, so a still newer one often exists at 21:00 and is not used.
- **It leans on the forecast of 10:00.** Where that one is wrong for reasons the news does not touch, so is this one.

## Files

| File | SHA-256, line endings normalised |
|---|---|
| [`src/gridcast/evening.py`](../src/gridcast/evening.py) | `f9e05744b2695ed9111f96158e447c58152a662743059dfbcd058afad08591c8` |
| [`src/gridcast/rain_snow_sun.py`](../src/gridcast/rain_snow_sun.py) | `97d6e35b5e87990e5feaf0c010dd0cc8555390be8c62538419376c60021df2e8` |
| [`src/gridcast/mild_day.py`](../src/gridcast/mild_day.py) | `9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778` |

These three are the model and stay as they are. The program around them, and the files that read bulletins and load, may be repaired, with a note and the date here. A changed model gets a new name and starts its own record.

On 27 December 2026 the forecast for that day was made once as a trial, after the day had begun, with the real load file and bulletins: it moved the forecast of 10:00 by -38 to +8 MW. Nothing was saved or scored.

```powershell
.venv\Scripts\python scripts/evening_forecast.py                    # tomorrow's, from 21:00
.venv\Scripts\python scripts/evening_forecast.py --try 2026-12-27   # makes one and shows it, saving no forecast
.venv\Scripts\python scripts/evening_fit.py fit                     # where the weights come from
.venv\Scripts\python scripts/compare_evening.py --interim           # from 1 May 2027; --score from 1 March 2028
.venv\Scripts\python -m pytest tests/test_evening.py tests/test_rain_snow_sun.py tests/test_evening_upload.py tests/test_compare_evening.py -q
```

To run it every evening, in PowerShell from the project folder, on a computer that keeps New York time:

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\evening_forecast.py --copy-to "FOLDER" --upload-ledger' -WorkingDirectory "$PWD"
$times = '21:10', '22:10', '23:10' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast evening load forecast' -Action $run -Trigger $times -Settings $rules
```
