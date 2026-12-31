# Gridcast's same-day forecast

*Fixed on 27 December 2026, before its first day that counts, and changed twice later that day, also before it: [the bulletins](#changed-on-27-december-2026) and [the weights](#changed-again-on-27-december-2026). Anything added later is marked with its date. The [forecast of 10:00](load_model.md), the [evening forecast](evening_forecast.md), their records and tests stay as they are.*

**What it is.** A third forecast, made from 06:00 New York time for the hours of today from 06:00 on: last evening's forecast, brought up to date with the night's load and a newer weather bulletin.

**Why.** On years already seen, a forecast made at 06:00 was [better](same_day.md) than the evening forecast in every season and at every load level, by 9.9% (7.4 to 12.1) on the hours from 07:00, which are the ones it is judged on. From 8,000 MW the gain is of that size but not established. Nearly all of it comes from knowing how
today's load has run so far. A simple rule that carries today's miss forward gets more than half of it.

## The model

For each hour from 06:00 and all seven levels $q$ of the evening forecast, with $w$ the width of its 90% range:

$$q_{\text{today}} = q + \tfrac{w}{4} u$$

$u$ is a sum of eight terms with fixed weights, held between -2 and 2. Each term is held between -3 and 3. Nothing is fitted when a forecast is made.

| Term | Value | Weight |
|---|---|---|
| Today so far | mean miss of the evening forecast over the hours of today that start by 04:00, in quarters of the range | 0.286 |
| The same for the next hours | today so far × the larger of 0 and (1 − hours after 06:00 ÷ 8) | 0.208 |
| The same on warm days | today so far × warm | 0.122 |
| Late yesterday | mean miss of yesterday's evening forecast over the hours that start from 20:00 to 23:00 | -0.026 |
| Newer bulletin warmer, on warm days | warm × change of the day's mean temperature ÷ 0.75 °C | 0.166 |
| Newer bulletin warmer, on cold days | cold × the same | -0.194 |
| Newer bulletin more humid, on warm days | warm × change of the day's mean wet bulb ÷ 0.75 °C | 0.125 |
| Newer bulletin cloudier, on warm days | warm × change of the hour's cloud ÷ 25 points | 0.013 |

- **A miss** is NYISO's hourly load less the middle of the evening forecast, divided by a quarter of that hour's range and held within 3. Load for an hour counts as known two hours after the hour starts, so at 06:00 the hours up to 04:00.
- **The newer bulletin** is the one that starts at 04:00 New York time (09 UTC in winter, 08 UTC in summer), if NOAA uploaded it by 06:00. If it came later or is not there, it is the newest six-hourly one that started at least six hours before 06:00, usually at 00 UTC. *Change* is its value less that of the
  newer bulletin of the evening forecast it starts from, over the hours of today that both cover. The bulletin of 04:00 has no value before 08:00 in summer or 10:00 in winter, so its day's mean is a mean over the later hours. If the evening forecast had no newer bulletin, the older one is the six-hourly bulletin that was six hours old at 21:00 the evening before. If no bulletin is newer than the older one, there is no weather news.
  Everything else about bulletins, *warm* and *cold* is as in the [evening forecast](evening_forecast.md#the-model).
- **In words:** if the night's load ran above the evening forecast, a bit under a third of that is added to every later hour, and more to the next few.
- **What cannot be had changes nothing** and is named in the record. Before 07:00 a run that lacks a bulletin or some of the load saves nothing, and the next run tries again. From 07:00 it saves with what it has: if NOAA cannot be asked for the bulletin of 04:00 even then, the six-hourly one is used. A bulletin of 04:00 that came too late is not waited for. If it has nothing new at all, it saves nothing at any hour. Without last evening's forecast for
  today there is no same-day forecast. The night has four known hours when the clocks go forward and six when they go back.
- The weights come from one ridge fit on January 2024 to November 2026, on top of the evening forecast as it is now and with the bulletins of 19:00 and 04:00 where they counted. If this text and the files with the checksums below differ, the files decide.

## On years already seen

2025 and January to November 2026, the hours from 06:00, against the evening forecast, with weights from earlier months only. These years chose the terms, so this **confirms nothing**.

| Case | Hours | Range loss, MW | Cut (95% interval) |
|---|---|---|---|
| All hours | 12,577 | 33.44 → 29.91 | 10.6% (8.1 to 12.8) |
| 2025 | 6,565 | 30.88 → 27.63 | 10.5% (7.1 to 13.6) |
| 2026 | 6,012 | 36.23 → 32.40 | 10.6% (7.1 to 13.8) |
| December to February | 2,682 | 27.48 → 25.07 | 8.8% (4.2 to 13.1) |
| March to May | 3,307 | 24.63 → 22.87 | 7.1% (3.1 to 10.6) |
| June to August | 3,312 | 58.61 → 51.07 | 12.9% (8.4 to 16.6) |
| September to November | 3,276 | 21.75 → 19.58 | 10.0% (5.5 to 14.3) |
| Peak below 7,000 MW | 9,265 | 24.50 → 21.96 | 10.4% (7.6 to 13.3) |
| 7,000 to 8,000 MW | 1,836 | 48.82 → 42.36 | 13.2% (7.6 to 18.1) |
| 8,000 to 9,000 MW | 900 | 59.71 → 54.49 | 8.7% (-1.6 to 16.4) |
| 9,000 MW or more | 576 | 87.07 → 79.67 | 8.5% (-3.3 to 20.3) |
| 5% of hours forecast highest | 632 | 85.48 → 79.98 | 6.4% (-4.5 to 16.8) |

- **Against a simple rule made at 06:00** (NYISO's forecast plus its mean miss so far today) the cut is 4.8% (2.6 to 7.2). In June to August it is 0.6% (-3.3 to 4.8): not established. On days of 7,000 to 8,000 MW the forecast was behind the rule, -1.3% (-7.6 to 4.2), and from 8,000 MW its lead is
  not established either: 1.7% (-4.5 to 8.1) and 1.7% (-5.6 to 7.9).
- **On days of 8,000 MW or more** the intervals include zero: there are few such days.
- **Its ranges are too wide.** Only the middle moves, so 93.7% of hours fell inside the 90% range. Narrower ranges were not tried.
  *Added on 27 December 2026:* [narrower ranges](narrow_ranges.md) were then tried once, on the same years, and did not pass: 1.4% (0.7 to 2.2) over all hours, but -0.5% (-1.8 to 1.4) on days of 9,000 MW or more. That case had to come out better and did not. Whether it is really worse there is not established. (*Corrected on 27 December 2026, later:* this sentence had said "worse" without the interval.)

## The record

[`today_run.py`](../src/gridcast/today_run.py) makes one forecast a day and keeps it under `data/today`, apart from the other two forecasts, from which it only reads.

- **Saved once,** from 06:00 and before 10:00, and never changed. Its ledger holds for each day when it was made, the checksums of the forecast, of the evening forecasts and the inputs of 10:00 it read, of NYISO's load files and of both bulletins as fetched, what was used and what was missing, and the checksums of the code.
  Each line holds the checksum of the line before.
- **A later run gives the same forecast** if NYISO has not changed the hours used and NOAA has not uploaded the bulletin again: later hours and newer bulletins are left out.
- **A day counts** if its file matches its ledger line, was made in that time, and the two model files were the ones named below. A day recorded twice counts by its first line whose file matches.
- **An hour counts only if it began after the forecast was saved.** A forecast saved at 06:10 therefore counts from 07:00.
- **Its ledger is public from its first line.** With `--upload-ledger` each run pushes the new lines to the branch `today-record` of this repository, which holds nothing else, and saves GitHub's list of those pushes on this computer. It never touches the main branch or the evening forecast's branch.
- **A second clock** (added on 27 December 2026, before the first forecast was saved): the checksum of the newest line is also [time-stamped](../forecasts/README.md#a-second-clock) by two public authorities. It decides nothing.
- **The files stay private,** like those of the other two forecasts. A second copy of `data/today` is kept with `--copy-to`. Days in December 2026 are practice. *Changed on 27 December 2026:* that was the rule until then. The levels in these files are now published, as the next point says, so nothing in them is kept back any more.
  The saved files themselves are still not uploaded: they are the record, with two decimals, and the published copy is rounded to 0.1 MW.
- **Its seven levels are published** (changed on 27 December 2026, by the author's decision, before any same-day forecast was saved): once a forecast is saved, its levels for each hour from 06:00 go to the branch `public-forecast`, as [for the forecast of 10:00](../forecasts/README.md#gridcasts-own-forecast-is-public). The
  saved file stays where it is, and its checksum in the ledger decides. Whether a forecast was published changes nothing about whether its day counts.

## How it will be judged

Fixed before the first day that counts.

1. **When:** once, after the final score of the 2027 test has been saved, so not before 1 March 2028. One interim look may be quoted from 1 May 2027: January to April, labelled interim, deciding nothing.
2. **Which days and hours:** the 51 whole weeks from Monday 4 January to Sunday 26 December 2027; days on which this forecast, the evening forecast and the forecast of 10:00 all count; the hours that count here, with the load files of the 2027 test's final score and without the hours that test leaves out. Fewer than 300 such days give "incomplete".
   The cut is also given for the hours that began after the forecast's ledger line was public, by GitHub's time.
3. **Loss:** range loss, the mean pinball loss over the seven levels, summed by week.
4. **Two questions,** each with weekly losses $a_w$ (same-day forecast) and $b_w$ (opponent), $d_w=a_w-b_w$, and "yes" if

$$\frac{-\sum d_w}{1.3\sqrt{\tfrac{n}{n-1}\sum (d_w-\bar d)^2}}\ge 2.242$$

   for 51 weeks (the matching value of Student's t for fewer):

   - **A. Is it better than the evening forecast?** The opponent is the evening forecast as saved.
   - **B. Is it better than a simple rule made at the same hour?** The opponent has the ranges of the stronger simple rule as saved at 10:00 the day before (`strong_rule`), moved so that its middle is NYISO's forecast (`iso_forecast` in that file) plus the mean of load less that forecast over
     the hours of today that start by 04:00, with the load of the file this run kept. If no such hour is known, the middle is NYISO's forecast.

5. **What follows.** If A holds, the same-day forecast stays. If its estimated gain is zero or less, it is dropped. Anything else is "not shown": it runs on, and is read once more for 104 weeks to 31 December 2028, on or after 1 March 2029, with the
   [second boundary](v2_2027_rule.md#added-before-the-first-day) of the other comparisons and 300 days of 2028. If A fails there, it is dropped. B decides nothing about keeping it, but its answer is given wherever A's is.
6. **All cases:** the cut against the evening forecast is reported for the four seasons and the four load levels. "Better in all cases" means all eight are above zero, and a case without a single hour is not. It is reported and decides nothing.

| If the true gain is | A is shown at the first look | by the second | B at the first look | by the second |
|---|---|---|---|---|
| nothing | under 1% | under 1% | 1 to 5% | 2 to 7% |
| half of what was seen (5.0% for A, 2.5% for B) | 24 to 36% | 66 to 88% | 13 to 20% | 31 to 37% |
| all that was seen (9.9% and 5.0%, on the hours from 07:00) | 100% | 100% | 56 to 59% | 91 to 95% |

*Simulated from the weeks of 2025 and 2026 in blocks of 4 and 13, by two separate programs.*

*Added on 27 December 2026, before the first forecast was saved:* [`compare_today.py`](../scripts/compare_today.py) applies this rule, SHA-256 `712932f5f7c97b04fadc7eb0b21c2beda660becd52c9ca9d353bbeb1149f1057` (line endings normalised). It reads the three forecasts as they were saved and never makes one again.
It may be repaired until it is used, with a note and the date here. What the text above leaves to it:

- **Saved** is the time in the ledger line, read just before the file is written. An hour that began in that second does not count.
- **A same-day forecast counts** only if the ledger line after it still fits it. Which evening forecasts count is decided as on [their page](evening_forecast.md#how-it-will-be-judged).
- **The 300 days** are days with at least one scored hour. "Incomplete" ends the comparison.
- **A lost load file:** if the file a run kept can no longer be read, that day is left out of question B and named. Left in, the rule would stay at NYISO's forecast and be easier to beat.
- **GitHub's lists:** while the lists of uploads cannot be read, no result is written. After 30 days the lists saved on this computer decide, as for the 2027 test.
- **The second look** is not made if the daily run ended before December 2028 or its frozen files changed, as for the other comparisons.
- **Cases:** the load levels are taken from NYISO's forecast peak in the saved file of 10:00. A case without a single hour is not above zero, so "better in all cases" then fails.

*27 December 2026, later the same day, still before the first forecast was saved:* the script was repaired after a second independent check, and its SHA-256 is now `bdac34b4074cd2a83b68938e86a5a041e1332bec8cdf11df0bc4d3400f4f0dc0`. Question B gets an answer only if the rule can be made on at least 300 days of the year. With fewer it is called
"incomplete", as question A is. Before, B was answered from whatever days were left.

*27 December 2026, with [the change](#changed-on-27-december-2026):* `compare_today.py` names the two changed model files, and its SHA-256 is now `64f98344092eb3784aee3cf3eef694c493a54308d97915f9445040a9c6d1b9de`. Nothing else in it changed.

*27 December 2026, with the [second change](#changed-again-on-27-december-2026):* `compare_today.py` names the two model files as they are now, and its SHA-256 was then `42997c9e41770b709395b2a8436a916091478445c5e4b7bc1c03d264226575e2`. Nothing else in it changed.

*27 December 2026, later still, before any same-day forecast was saved:* `today_run.py` and `compare_today.py` now read a kept load file through one function of `evening_run.py`, in which a value that is no number is no load. Before, such a value cost the run the night's load and stopped the script. The SHA-256 of `compare_today.py`
is now `6e2069a56ce08e45e76edfaef834a1cd7ebb468002bbde7e6bfdcfbe4ffdbca8`.

*Noted on 27 December 2026:* this page was written in two steps that morning, and both were uploaded together, so no other text was ever public as the rule. The second step, commit `3905a70`, followed an independent check of the first, `f2b479b`. It changed the gain named at the top to the one on the hours from 07:00, said
where the forecast was behind the simple rule, wrote out the hours that count and the cut on the hours after a line was public, widened two entries in the table of chances, added the tries at 08:10 and 09:10, and changed the checksum of `today.py` with its comment.

## The forecast of record

*Added on 28 December 2026, before the first day that counts, by the author's decision.* From 1 January 2027 this forecast is the backup of a new one, the [combined forecast](combined_2027.md) of 06:00. The model on this page, its record and the way it is saved stay as they are, and it is still made every day.

- **The two questions above are now asked of the [forecast of record](combined_2027.md#the-forecast-of-record):** the combined forecast of 06:00 if it was on GitHub in time, otherwise the one on this page. In question A its opponent is the forecast of record of 21:00 the evening before. The rule in question B, the days, the loss, the formula and the dates are as written. What follows from the answers then holds for the forecast of record, and
  [`compare_combined.py`](../scripts/compare_combined.py) gives them.
- **The forecast on this page still gets its own answers,** on all its days and against the frozen model's forecast of 21:00 the evening before, by [`compare_today.py`](../scripts/compare_today.py) as before. They are reported and decide nothing any more.
- **The figures and the table of chances on this page** belong to the forecast on this page. Those of the forecast of record are [on its page](combined_2027.md#what-to-expect).
- **A correction to that table:** its chances for question B "by the second" look are too high. A second look is made only if question A is still open after the first, and then B is read again too. If A is settled at once, B keeps its first answer.

## What this can and cannot show

- **A is the easy question,** because a forecast made later knows more. B is the fair one, and on past years it was open in summer.
- **Live, it sees first-published load.** The past years used NYISO's final values, so it could do slightly worse than above.
- **It leans on the evening forecast.** On a morning without one there is no same-day forecast.
- **It says nothing about the hours before 07:00.**

## Changed on 27 December 2026

The model was changed once, on the day it was fixed and before any day counted.

- **What changed:** the two bulletins. The newer one was the newest six-hourly bulletin that is six hours old. It is now the bulletin of 04:00 if NOAA uploaded it by 06:00, and the six-hourly one only without it. The older one was the bulletin that was six hours old at 21:00 the evening before. It is now the newer bulletin
  of the evening forecast, which [changed in the same way](evening_forecast.md#changed-on-27-december-2026). The eight weights were fitted again with both:
  0.330, 0.203, 0.118, 0.041, 0.051, -0.109, 0.050 and -0.023 became 0.319, 0.202, 0.114, 0.033, 0.181, -0.203, 0.131 and 0.013.
- **Why:** NOAA's upload times showed that bulletins are public within about an hour. A [screen](fresher_bulletin.md) with its plan fixed first found the forecast 1.4% (0.8 to 1.9) better on the hours from 06:00 when both forecasts use the fresher bulletin, ahead in all ten cases. An independent check found no use of later
  data. The author then decided to use it from the first day that counts.
- **Not freshness alone:** the bulletin of 04:00 speaks only for the later hours of the day, so the term "the day's mean" became a mean over those hours. In the screen of the same-day forecast by itself, about a third of its 1.5% came with that.
- **What did not change:** the terms, the night's load and late yesterday, the record, and the rule the forecast is judged by. The table of past years and the chances above are of the forecast before the change.
- **Before the change** `today.py` had the SHA-256 `47f0c29cdd107e79722d6376a599fb845d69b18d1406cd5f53969bb76e709654` and `evening.py` `f9e05744b2695ed9111f96158e447c58152a662743059dfbcd058afad08591c8`. No day that counts was made with them.
- Two [candidates](fresher_bulletin_2027.md) that were to test the fresher bulletin on 2027 were withdrawn, since the forecast itself now uses it.

## Changed again on 27 December 2026

The weights were changed a second time on the day they were fixed, again before any day counted and before any same-day forecast had been saved, because the evening forecast it starts from [changed](evening_forecast.md#changed-again-on-27-december-2026).

- **What changed:** the eight weights, fitted again on top of the new evening forecast: 0.319, 0.202, 0.114, 0.033, 0.181, -0.203, 0.131 and 0.013 became 0.286, 0.208, 0.122, -0.026, 0.166, -0.194, 0.125 and 0.013. The terms, the bulletins and the hours are as they were.
- **Why:** the evening forecast now gives each known hour of load a gain of its own. It already uses yesterday's load up to 19:00 hour by hour, so less is left for this forecast to add. The weight on late yesterday fell to about nothing.
- **What it does to this forecast:** about nothing, by a [rerun](evening_hourly.md) with its rule fixed first. On 2025 and January to November 2026 the same-day forecast on top of the new evening forecast was between 0.3% worse and 1.1% better than before, depending on the comparison, and none of these is established. In September to
  November it was 1.5 to 2.2% worse, with intervals that end at about zero. With the fixed numbers, when both sides are fitted on the same years, the cut is 1.6% (0.5 to 2.7), and -1.4% (-3.6 to 0.6) in September to November.
- **What did not change:** the rule the forecast is judged by, and its record. The table of past years and the chances above are of the first forecast.
- **Before the change** `today.py` had the SHA-256 `a4df7e250020a4064155107be47f8fbb76c4001d523dfb8a41b4a48aaecace8e` and `evening.py` `97a863d7f30f69678d10af0dbb124eeb347e5c6602428b64b4246deeb3f8957a`. In `evening.py` only the opening text changed. No day that counts was made with them.

## Files

| File | SHA-256, line endings normalised |
|---|---|
| [`src/gridcast/today.py`](../src/gridcast/today.py) | `af514af94a516ab37ec13f83f95cfba6c43b31746f1429af58531fef081f7091` |
| [`src/gridcast/evening.py`](../src/gridcast/evening.py) | `15093b45e77ab117ce9314e040a3f712aa412c0694e486017e770c4699affc32` |

These two are the model and stay as they are from the first day that counts. The program around them may be repaired, with a note and the date here. From then on a changed model gets a new name and starts its own record.

On 31 December 2026 the program around them was repaired: if NYISO's archive lacks a day's load file, or stopped writing it before the day was over, the same file is taken from NYISO's newer site. NYISO has begun to move its files there. The files of both sites were the same, byte for byte, on the days compared (12, 30 and 31 December 2026). Nothing changes while the archive has the file.

On 27 December 2026 the forecast for that day was made once as a trial at 03:00, in a working copy, with the real load files and bulletins. Two of the five night hours were out, and it moved the evening forecast by -7 to -4 MW. Nothing was saved or scored.

```powershell
.venv\Scripts\python scripts/today_forecast.py                    # today's, from 06:00
.venv\Scripts\python scripts/today_forecast.py --try 2026-12-28   # makes one and shows it, saving no forecast
.venv\Scripts\python scripts/evening_hourly.py fit                # where the weights come from; needs what that page lists
.venv\Scripts\python scripts/compare_today.py --interim            # from 1 May 2027; --score from 1 March 2028
.venv\Scripts\python -m pytest tests/test_today.py tests/test_compare_today.py -q
```

To run it every morning, in PowerShell from the project folder, on a computer that keeps New York time:

```powershell
$run = New-ScheduledTaskAction -Execute "$PWD\.venv\Scripts\pythonw.exe" -Argument 'scripts\today_forecast.py --copy-to "FOLDER" --upload-ledger' -WorkingDirectory "$PWD"
$times = '6:10', '6:40', '7:10', '8:10', '9:10' | ForEach-Object { $t = New-ScheduledTaskTrigger -Daily -At $_; $t.StartBoundary = (Get-Date $_).ToString('s'); $t }
$rules = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Gridcast same-day load forecast' -Action $run -Trigger $times -Settings $rules
```
