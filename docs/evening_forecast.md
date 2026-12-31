# Gridcast's evening forecast

*Fixed on 27 December 2026, before its first day that counts, and changed twice later that day, also before it: [the bulletin](#changed-on-27-december-2026) and [how the load is used](#changed-again-on-27-december-2026). Anything added later is marked with its date. The [forecast of 10:00](load_model.md), its record and its [2027 test](../forecasts/README.md) stay as they are.*

**What it is.** A second forecast of tomorrow's load, made from 21:00 New York time: the forecast of 10:00, brought up to date with what has become known since.

**Why.** At 10:00 [nothing that was tried](all_cases.md) made the forecast better in every season and at every load level. At 21:00 one fixed set of terms did, on years already seen. Most of that comes from knowing more: the afternoon's load, and a
newer weather bulletin. Of its 5.5% over all hours, 2.2 points come from the two weather corrections, which need nothing later than 10:00, and the rest from the news.

## The model

For each hour and all seven levels $q$ of the forecast of 10:00, with $w$ the width of its 90% range:

$$q_{\text{evening}} = q + \tfrac{w}{4} (m + r + n + g)$$

Each of $m$, $r$ and $n$ is a sum of terms with fixed weights, held between -1 and 1, and $g$ is held between -3 and 3. Each term is held between -3 and 3. Nothing is fitted when a forecast is made.

**$m$, mild days:** the [mild-day correction](mild_day_2027.md), as published.

**$r$, rain, snow and sun,** from the bulletin that the forecast of 10:00 used:

| Term | Value | Weight |
|---|---|---|
| Rain on cold days | cold × (chance of rain ÷ 100 less 0.15) | 0.153 |
| Rain on warm days | warm × (chance of rain ÷ 100 less 0.15) | -0.043 |
| Snow | inches in six hours, at most 3 | 0.118 |
| Sun on cold days | cold × (solar radiation less the usual) ÷ 20 | -0.157 |
| Sun on warm days | warm × (solar radiation less the usual) ÷ 20 | 0.153 |

**$n$, the weather news since 10:00:**

| Term | Value | Weight |
|---|---|---|
| Newer bulletin warmer, on warm days | warm × change of the day's mean temperature ÷ 0.75 °C | 0.191 |
| Newer bulletin warmer, on cold days | cold × the same | -0.192 |
| Newer bulletin more humid, on warm days | warm × change of the day's mean wet bulb ÷ 0.75 °C | 0.146 |
| Newer bulletin cloudier, on warm days | warm × change of the hour's cloud ÷ 25 points | -0.057 |

**$g$, the load of the last days:** for each hour of tomorrow, a small constant plus a sum of gains times known misses. The known misses are those of today's hours from 00:00 to 19:00 and of all 24 hours of yesterday, each with a gain of its own, and the mean miss of each of the five days before. That is 49 gains and a constant
for each of the 24 hours, all in [`evening_gains.json`](../src/gridcast/evening_gains.json). The largest gain is 0.68: today's hour of 19:00 for tomorrow's first hour.

- *Warm* and *cold* depend on the day's mean temperature in the inputs of 10:00: 0 at 15 °C, rising evenly to 1 at 21 °C and at 9 °C.
- **Bulletins** are the National Weather Service's station bulletins (NBS) for Central Park. The *newer* one is the bulletin that starts at 19:00 New York time, two hours before the forecast is made (00 UTC in winter, 23 UTC in summer), if NOAA uploaded it by 21:00. If it came later or is not there, the newer one is the newest six-hourly bulletin that started at least six hours
  before 21:00, usually at 18 UTC. *Change* is its value less that of the bulletin behind the forecast of 10:00, over the hours of tomorrow that both cover, with three-hourly values interpolated. Rain and snow count for the six hours that end at their time; an hour is named by its start. The *usual* sun is a table by month and hour in the code. The wet bulb follows from temperature and dew point by Stull's formula of 2011, as in [`load_inputs.py`](../src/gridcast/load_inputs.py). A missing value (a blank or -99) counts as usual weather, or as no change.
- **A miss** is NYISO's hourly load less the middle of that day's forecast of 10:00, divided by a quarter of that hour's range and held within 3. Load for an hour counts as known two hours after the hour starts, so today's hours end with the one that starts at 19:00. Three or more equal values in a row are a frozen meter and count as no load.
- **An hour without a miss takes the miss of the hour before,** in the order of the hours from 00:00 yesterday. With no earlier hour it counts as no miss. A day's mean is taken over the hours it has, and a day without a forecast of 10:00 or without load has none. If more than three of today's hours up to 19:00 have no miss, the load is
  not used at all, because a miss carried over many hours misleads.
- **In words:** if load ran one quarter above the forecast in every known hour, tomorrow's first hours move up by about 0.45 quarters and its evening by about 0.2. The last hours known count most, and a miss that grew during the day is carried on. If the newer bulletin is warmer, load goes up on a warm day and down on a cold one.
- **What cannot be had counts as no news** and is named in the record. Before 23:00 a run that lacks the newer bulletin, any of today's hours up to 19:00 or the load of one of the six days before saves nothing, and the next run tries again. Today's load is asked for first and waited for as long as NYISO's server allows, and so is yesterday's except at 23:00. The five days before get one short try each. From 23:00 it saves with what it has: if NOAA cannot be asked for the bulletin of 19:00 even then, the six-hourly one is used. Without the forecast of 10:00 for tomorrow there is
  no evening forecast.
- The weights come from one ridge fit each on January 2024 to November 2026, those of the weather news with the bulletin of 19:00 where it counted and on top of the forecast moved by gains that had not seen the day. The gains come from one fit on 2011 to 2019 and on January 2024 to November 2026 ([how](evening_hourly.md)). If this text and the files with the checksums below differ, the files decide.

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

- *Added on 27 December 2026:* **this table is of the forecast before its change,** with the bulletin that is six hours old. With the bulletin of 19:00 a [later screen](fresher_bulletin.md) found it a further 0.7% (0.3 to 1.1) better over all hours.
- *Added on 27 December 2026, with the [second change](#changed-again-on-27-december-2026):* with a gain for every known hour the forecast was a further [5.2% (3.3 to 7.0) better](evening_hourly.md) on these years, in all ten cases, and 11.0% (8.3 to 13.6) better than the forecast of 10:00.
- **Summer is the weakest part.** June to August 2025 gained 3.7% (1.3 to 6.4), 2026 gained 2.1% (-2.3 to 5.7).
- **Compared like with like:** a simple rule made at 21:00 is itself 3.0% better than the same rule at 10:00. The evening forecast beat that rule by 8.8% (6.3 to 11.3) over all hours. In June to August (3.1%, -0.2 to 6.1) and on days of 9,000 MW or more
  (2.1%, -2.4 to 5.7) its lead over the rule is not established. At 10:00 the frozen average led its rule by 3.9% (0.7 to 6.7) in June to August and by nothing on those days (-1.1%, -5.0 to 2.5).
- **The news by itself,** on the forecast of 10:00 without the two corrections, gave 3.5% (2.0 to 5.0).
- It runs 6.9 MW too high on average, the forecast of 10:00 2.8.

## The record

[`evening_run.py`](../src/gridcast/evening_run.py) makes one forecast a day and keeps it under `data/evening`, apart from the daily forecast, from which it only reads.

- **Saved once.** The file is written once, from 21:00 on the day before and before the day begins, and never changed. Its ledger holds for each day: when it was made, the checksums of the forecast, of the forecast of 10:00 and its inputs, of NYISO's load files for the last seven days and the forecasts of 10:00 they were set against, and of both bulletins as fetched,
  what was missing, and the checksums of the model files and of the files that read the bulletins and the load. Each line holds the checksum of the line before.
- **A later run gives the same forecast** as one at 21:00 if NYISO has not changed the load of the last seven days up to 19:00 today and NOAA has not uploaded the bulletin again: later hours and newer bulletins are left out.
- **A day counts** if its file matches its ledger line, was made in that time, and the model files were the ones named below. A day recorded twice counts by its first line whose file matches. For the comparisons its forecast of 10:00 must count in the 2027 test as well.
- **A second copy** of `data/evening` is kept with `--copy-to`, best on another disk: the load as first published cannot be fetched again.
- **The files stay private,** like those of 10:00, because they are derived from NYISO's forecast. Days in December 2026 are practice. *Changed on 27 December 2026:* that was the rule until then. The levels in these files are now published, as the next point says, so nothing in them is kept back any more. The saved files themselves are
  still not uploaded: they are the record, with two decimals, and the published copy is rounded to 0.1 MW.
- **Its seven levels are published** (changed on 27 December 2026, by the author's decision, before any evening forecast was saved): once a forecast is saved, its levels for each hour go to the branch `public-forecast`, as [for the forecast of 10:00](../forecasts/README.md#gridcasts-own-forecast-is-public). The
  saved file stays where it is, and its checksum in the ledger decides. Whether a forecast was published changes nothing about whether its day counts.
- **Its ledger is public from its first line** (added on 27 December 2026, before the first forecast was saved). With `--upload-ledger` each run pushes the new lines to the branch [`evening-record`](https://github.com/asarkar17812/gridcast/tree/evening-record) of this repository, which holds
  nothing else ([`evening_upload.py`](../src/gridcast/evening_upload.py)). GitHub's own time of each push shows when a line became public. Without it, the times in the ledger are this computer's own and prove nothing to a reader. Days whose line was public before they began
  will be reported apart. The upload never touches the main branch, so it cannot get in the way of the daily ledger's.
- **A second clock** (added on 27 December 2026, before the first forecast was saved): the checksum of the newest line is also [time-stamped](../forecasts/README.md#a-second-clock) by two public authorities. It decides nothing.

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

*Simulated from the weeks of 2025 and 2026 in blocks of 4 to 13, by two separate programs.* *Added on 27 December 2026:* the 5.4% and 8.7% in the last row are the gains on the whole weeks from 6 January 2025, which the simulation draws from. Over all hours from 1 January 2025 they are 5.5% and 8.8%, as
elsewhere on this page.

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

*27 December 2026, with [the change](#changed-on-27-december-2026):* `compare_evening.py` names the changed model file, and its SHA-256 is now `f890b9580747c1755098b8f66451336827a8038641ffa5378c494fff9c69d829`. Nothing else in it changed.

*27 December 2026, with the [second change](#changed-again-on-27-december-2026):* `compare_evening.py` names the model files as they are now, and its SHA-256 was then `f3b55f3b3dd9995abe18e6bc02fa62faa0d03b2ee6bc5cc683e44698d24b4688`. Nothing else in it changed.

*27 December 2026, later still, before any evening forecast was saved:* every program that reads a kept load file now reads it through one function of `evening_run.py`, in which a value that is no number is no load. Before, the run read such a value as no load, and `compare_evening.py` and `made_again.py` stopped on it. The SHA-256 of
`compare_evening.py` is now `7e6b943a91f8006f3a94b7a89f872ff4d6a79c88f25aeeaac7d59e318d30f4b7`.

## The forecast of record

*Added on 28 December 2026, before the first day that counts, by the author's decision.* From 1 January 2027 this forecast is the backup of a new one, the [combined forecast](combined_2027.md) of 21:00. The model on this page, its record and the way it is saved stay as they are, and it is still made every day.

- **The two questions above are now asked of the [forecast of record](combined_2027.md#the-forecast-of-record):** the combined forecast of 21:00 if it was on GitHub in time, otherwise the one on this page. In question A its opponent is the forecast of record of 10:00. The rule in question B, the days, the loss, the formula and the dates are as written. What follows from the answers then holds for the forecast of record, and
  [`compare_combined.py`](../scripts/compare_combined.py) gives them.
- **The forecast on this page still gets its own answers,** on all its days and against the frozen model's forecast of 10:00, by [`compare_evening.py`](../scripts/compare_evening.py) as before. They are reported and decide nothing any more.
- **The figures and the table of chances on this page** belong to the forecast on this page. Those of the forecast of record are [on its page](combined_2027.md#what-to-expect).
- **A correction to that table:** its chances for question B "by the second" look are too high. A second look is made only if question A is still open after the first, and then B is read again too. If A is settled at once, B keeps its first answer.

## What this can and cannot show

- **A is nearly a foregone conclusion,** because a later forecast knows more. B is the fair question, and on past years it was open in summer and at high load.
- **It holds the mild-day correction,** whose [own test](mild_day_2027.md) says that corrected forecasts of 2027 are neither made nor scored before 1 March 2028. That still holds for the corrected forecast of 10:00. Here the correction is one of three parts of a sum that is made every evening,
  and an interim figure for that sum may be quoted from 1 May 2027. Nothing in the correction's test can be changed by it.
- **Live, it sees first-published load.** The past years used NYISO's final values. The first values may differ, so it could do slightly worse than above. Since the second change this matters more, because the gains lean on the last known hours.
- **The bulletin of 19:00 has to be there in time.** On past years NOAA had uploaded it by 21:00 on 99 evenings in 100. On the others the forecast uses the six-hourly bulletin, as it did before the change.
- **It leans on the forecast of 10:00.** Where that one is wrong for reasons the news does not touch, so is this one.

## Changed on 27 December 2026

The model was changed once, on the day it was fixed and before any day counted.

- **What changed:** the newer bulletin. It was the newest six-hourly bulletin that is six hours old. It is now the bulletin of 19:00 if NOAA uploaded it by 21:00, and the six-hourly one only without it. The six weights of the news were fitted again with it:
  0.215, -0.183, 0.146, -0.067, 0.225 and 0.002 became 0.241, -0.229, 0.178, -0.072, 0.217 and -0.001.
- **Why:** this page had named the six-hour rule as cautious. NOAA's upload times showed that bulletins are public within about an hour, and a [screen](fresher_bulletin.md) with its plan fixed first found the forecast 0.7% (0.3 to 1.1) better with the fresher bulletin, ahead in all ten cases. An independent check found no use of
  later data. The author then decided to use it from the first day that counts.
- **What did not change:** the terms, the two weather corrections, today's load, the record, and the rule the forecast is judged by. The chances in the table above were simulated with the forecast before the change.
- **Before the change** `evening.py` had the SHA-256 `f9e05744b2695ed9111f96158e447c58152a662743059dfbcd058afad08591c8`. No day that counts was made with it.
- Two [candidates](fresher_bulletin_2027.md) that were to test the fresher bulletin on 2027 were withdrawn, since the forecast itself now uses it.

## Changed again on 27 December 2026

The model was changed a second time on the day it was fixed, again before any day counted and before any evening forecast had been saved.

- **What changed:** how today's load is used. It was one weight (0.217, and -0.001 more on warm days) on the mean of today's misses from 09:00 to 19:00, inside a move of at most 1 quarter for all the news. It is now a gain for every known hour of today and of yesterday and for the mean of each of the five days before, held within
  3 quarters, beside the weather news, which is held within 1 by itself. The four weights of the weather news were fitted again on top: 0.241, -0.229, 0.178 and -0.072 became 0.191, -0.192, 0.146 and -0.057.
- **Why:** a [study](structure.md) with its plan fixed first judged the gains together with other weights at 10:00, on 2015 to 2019, years the model had never seen: 5.4% (4.4 to 6.5) better. Beside that it showed the gains alone on the forecast of 10:00 as it is, which is what is used here: 3.5% (2.4 to 4.5). A [rerun](evening_hourly.md) with the bulletin of 19:00, its rule also fixed first, found it 5.2% (3.3 to 7.0) better than the forecast before the change on 2025 and
  January to November 2026, in all ten cases. Independent checks of both found no use of later data. The author then decided to use it from the first day that counts.
- **With the fixed numbers,** when both sides are fitted on the same years, the cut is 6.0% (4.1 to 7.9). This flatters both and is given only so that the forecast as it runs has a figure.
- **What it costs:** the forecast leans on the last known hours, so a wrong or missing hour of load matters more than before. The whole move can reach 4 quarters of the range, where it was 1. The ranges keep their width and hold more hours than they claim. The [same-day forecast](today_forecast.md#changed-again-on-27-december-2026) on top of it
  is about as good as before, not better.
- **What did not change:** the two weather corrections, which bulletin counts as newer, the record, and the rule the forecast is judged by. The chances in the table above were simulated with the first forecast.
- **Before the change** the model files were `evening.py`, `rain_snow_sun.py` and `mild_day.py`, and `evening.py` had the SHA-256 `97a863d7f30f69678d10af0dbb124eeb347e5c6602428b64b4246deeb3f8957a`. Its code is as it was: only its opening text changed, and it now serves the weather news. No evening forecast was saved the
  earlier way. [`made_again.py`](../scripts/made_again.py) can still make a line of that kind again, if it was made with `evening.py` as it was then.
- **New in each ledger line:** the checksums of the load files of the six days before today and of the forecasts of 10:00 they were set against.
- **After an independent check of the program,** and before it ran, four things were changed. Today's load is asked for first and the five days before yesterday get one short try, so that a NYISO that does not answer cannot hold the last try up until midnight. With more than three of today's hours missing the load is not used:
  the check found that a miss carried over many hours made the forecast worse than no load at all. On the night the clocks go forward no hour is waited for that does not exist. A value that is no number counts as no load. The check had found no file content that cost the forecast at the last try. A NYISO that did not answer could, which the first of these four changes repairs.

## Files

| File | SHA-256, line endings normalised |
|---|---|
| [`src/gridcast/evening_gains.py`](../src/gridcast/evening_gains.py) | `dcd8f16ec541c71998783f5d0207a9880f386ff58cc6373be2880eea01047ac3` |
| [`src/gridcast/evening_gains.json`](../src/gridcast/evening_gains.json) | `d888a406e7e8fd9ee846bcd1e0c74a5b66ee4a7b84c0eb7e51a58481ba1c71e5` |
| [`src/gridcast/evening.py`](../src/gridcast/evening.py) | `15093b45e77ab117ce9314e040a3f712aa412c0694e486017e770c4699affc32` |
| [`src/gridcast/rain_snow_sun.py`](../src/gridcast/rain_snow_sun.py) | `97d6e35b5e87990e5feaf0c010dd0cc8555390be8c62538419376c60021df2e8` |
| [`src/gridcast/mild_day.py`](../src/gridcast/mild_day.py) | `9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778` |

These five are the model and stay as they are from the first day that counts. The program around them, and the files that read bulletins and load, may be repaired, with a note and the date here. From then on a changed model gets a new name and starts its own record.

On 31 December 2026 the program around them was repaired: if NYISO's archive lacks a day's load file, or stopped writing it before the day was over, the same file is taken from NYISO's newer site. NYISO has begun to move its files there. The files of both sites were the same, byte for byte, on the days compared (12, 30 and 31 December 2026). Nothing changes while the archive has the file.

On 27 December 2026 the forecast for that day was made once as a trial, after the day had begun, with the real load file and bulletins: it moved the forecast of 10:00 by -38 to +8 MW. Nothing was saved or scored. *27 December 2026, later:* after the second change it was tried again for the same day, in a copy outside the project's folder, with the real load files of 25 and 26 December: it moved the forecast of 10:00 by -54 to +6 MW. Nothing was saved or scored.

```powershell
.venv\Scripts\python scripts/evening_forecast.py                    # tomorrow's, from 21:00
.venv\Scripts\python scripts/evening_forecast.py --try 2026-12-27   # makes one and shows it, saving no forecast
.venv\Scripts\python scripts/evening_fit.py fit                     # where the weights of rain, snow and sun come from
.venv\Scripts\python scripts/evening_hourly.py fit                  # where the gains and the weights of the weather news come from; needs what that page lists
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
