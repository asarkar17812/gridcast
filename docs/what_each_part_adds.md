# What each part of the forecast adds

*Plan and results of 27 December 2026. [The plan](#the-plan) was committed before any result, and [added to](#added-on-27-december-2026-after-the-result-for-2025-and-2026) after the first one. The forecasts are measured as they are: nothing here chooses, tunes or changes one. The frozen model and its [2027 test](../forecasts/README.md) are not touched. Shortened and given a figure on 31 December 2026; no result was changed.*

**The answer:** on 2025 and 2026 the forecast of 10:00 missed by 14.8 MW less than NYISO's (10.3 to 19.7). About half of that is a plain correction of a steady error in NYISO's forecast. Weather forecasts add the next largest part, and on 2015 to 2019 they were the largest. In the summers of 2025 and 2026 the whole gain was only 1.4 MW (-3.8 to 6.7).

<img src="images/what_each_part_adds.svg" width="820" alt="Chart. Three steps take 14.8 MW off NYISO's miss. The frozen model's forecast of 10:00, on seen days of 2025 and 2026. Shorter is better. Mean miss in MW after each step. NYISO's forecast as published: 125.4 MW. 1. Take off its past misses, saves 7.5 MW: 117.9 MW. 2. Add a quarter of this morning's unusual miss, saves 2.0 MW: 115.9 MW. 3. Use three models instead of steps 1 and 2, saves 5.3 MW: 110.6 MW.">

"Gridcast" is here the model [frozen](load_model.md) on 24 December 2026, now the backup. [Range loss and the other terms](words.md) are explained on another page. All gains are in the mean error, in MW an hour, unless a table says otherwise. Brackets are 95% intervals.

## Results at 10:00

### Step by step

| | 2025 and 2026: mean error | Gain | 2015 to 2019: mean error | Gain |
|---|---|---|---|---|
| NYISO's forecast as published | 125.4 | | 144.7 | |
| 1. Its past misses, faded out over weeks, taken off | 117.9 | 7.5 (2.9 to 12.5) | 141.2 | 3.5 (1.3 to 5.8) |
| 2. A quarter of this morning's unusual miss added | 115.9 | 2.0 (0.5 to 3.7) | 135.6 | 5.6 (4.0 to 7.5) |
| 3. **Three models in place of the rule** | **110.6** | 5.3 (3.8 to 6.7) | **122.9** | 12.6 (11.0 to 14.3) |
| **All steps** | | **14.8 (10.3 to 19.7), 11.8%** | | **21.7 (19.3 to 24.3), 15.0%** |

16,765 and 43,823 hours. On 2026 alone, which unlike 2025 the model was not built on, the steps gave 2.6 (-2.3 to 7.6), 2.5 (-0.2 to 5.4) and 5.4 (3.3 to 7.6), together 10.5 (5.3 to 16.2).

**The first step is no gain from *recent* misses.** On 2025 and 2026 the average miss of each hour of the day over the 23 months before, never learnt again, would have taken off just as much: 7.7 MW (3.5 to 11.8). So this step mostly finds a steady error. On 2015 to 2019 such a correction, from the three years before, gave only 1.2 MW (-0.0 to 2.4), so there keeping it up to date did matter.

### By what the forecast knows

<img src="images/what_each_part_adds_inputs.svg" width="820" alt="Chart. Half of the gain is a fixed correction. How the 14.8 MW saved in 2025 and 2026 split up by what the forecast knows. Mean miss saved, in MW, on average over every order of adding the inputs. In brackets: 95% intervals. Fixed correction for each hour: 7.5 MW (3.2 to 11.6). Weather forecasts: 3.4 MW (2.4 to 4.4). Calendar: 1.6 MW (1.1 to 2.1). Newest electricity use: 1.4 MW (0.2 to 2.6). Past misses: 0.7 MW (−0.8 to 2.3). NYISO's other forecasts: 0.2 MW (−0.1 to 0.4).">

The three models were fitted again with every combination of inputs hidden. Each figure is the average over every order in which the inputs can be added, so the lines sum to the whole gain.

| | 2025 and 2026, MW | Share of the gain | 2015 to 2019, MW | Share of the gain | Established |
|---|---|---|---|---|---|
| A fixed correction for each hour, all inputs hidden | 7.5 (3.2 to 11.6) | 51% | 3.0 (1.7 to 4.2) | 14% | Yes |
| **Weather forecasts** | **3.4 (2.4 to 4.4)** | 23% | **8.6 (7.6 to 9.7)** | 40% | **Yes** |
| **Calendar** | 1.6 (1.1 to 2.1) | 11% | 2.9 (2.4 to 3.3) | 13% | **Yes**, but [see below](#two-choices-that-move-credit) |
| **Newest load** | 1.4 (0.2 to 2.6) | 9% | 5.0 (3.6 to 6.5) | 23% | **Yes**, narrowly on recent years |
| Past misses | 0.7 (-0.8 to 2.3) | 5% | 1.6 (0.7 to 2.6) | 7% | No, fails on 2025 and 2026 |
| NYISO's other forecasts | 0.2 (-0.1 to 0.4) | 1% | 0.7 (0.5 to 0.9) | 3% | No, fails on 2025 and 2026 |

- **Established** means that the interval lies above zero in both periods. For the five groups it is that of the average. The fixed correction and the steps above have one figure each, whatever the order.
- **Drawing four neighbouring weeks at a time** changes no word for the five groups. The lower end for the newest load is then 0.04 MW on recent years.
- **The weather** is worth about the same on recent years whatever else is known.
- **The newest load and the past misses** are worth more by themselves than after all the rest, so other inputs stand in for them in part. That the forecast needs the newest load on recent years is not established. Without the past misses or NYISO's other forecasts it would hardly be worse there.
- **The calendar** on the old years is the opposite, worth more once the rest is there.

<details><summary>How far each figure depends on the order: every group by itself and added last</summary>

| MW | 2025 and 2026: by itself | Added last | 2015 to 2019: by itself | Added last |
|---|---|---|---|---|
| Weather forecasts | 3.8 (2.5 to 5.1) | 3.6 (2.6 to 4.6) | 7.5 (6.3 to 8.7) | 9.8 (8.7 to 11.0) |
| Calendar | 2.3 (1.0 to 3.8) | 1.5 (1.1 to 2.0) | 1.0 (0.3 to 1.7) | 4.8 (4.1 to 5.4) |
| Newest load | 2.2 (0.7 to 3.8) | 0.9 (-0.2 to 2.1) | 5.8 (4.2 to 7.5) | 4.1 (2.7 to 5.5) |
| Past misses | 1.5 (-0.6 to 3.8) | 0.4 (-0.8 to 1.7) | 2.1 (0.8 to 3.4) | 1.2 (0.5 to 1.9) |
| NYISO's other forecasts | 0.6 (0.1 to 1.1) | 0.0 (-0.1 to 0.1) | 1.2 (0.8 to 1.6) | 0.4 (0.2 to 0.5) |

</details>

### The three models

On top of the simple rule. Averaged over every order, and summing to step 3:

| | 2025 and 2026, MW | Mean error by itself | 2015 to 2019, MW | Mean error by itself | Established |
|---|---|---|---|---|---|
| **Weather-driven** | **3.3 (2.1 to 4.5)** | 110.5 | **10.2 (8.9 to 11.7)** | 119.9 | **Yes** |
| **Linear** | 1.8 (0.5 to 3.1) | 112.4 | 3.7 (2.6 to 4.9) | 127.5 | **Yes** |
| Boosted trees | 0.1 (-0.6 to 1.0) | 114.3 | -1.4 (-2.3 to -0.5) | 134.0 | No |
| All three averaged | 5.3 (3.8 to 6.7) | 110.6 | 12.6 (11.0 to 14.3) | 122.9 | |

- **The trees cost a little.** Added last they make the average worse, by 0.9 MW (0.3 to 1.4) on recent years and 3.2 (2.5 to 3.9) on the old ones.
- **The weather-driven model alone was as good as all three** on recent years and better on the old ones, by 3.0 MW. Whether it may replace them is already asked of 2027, by [a rule fixed before](v2_2027_rule.md).
- **Averaging itself is worth something:** the average misses by 1.7 MW (1.5 to 2.1) less than its three models do on average, and by 4.2 (3.8 to 4.5) on the old years.

### Where it differs

| Mean error, MW | NYISO | Gridcast | Whole gain | Fixed correction | Weather | Calendar | Newest load | Past misses |
|---|---|---|---|---|---|---|---|---|
| 2025 | 121.3 | 102.6 | 18.7 (11.5 to 26.5) | 10.6 | 3.8 | 1.7 | 1.1 | 1.1 |
| 2026, January to November | 129.9 | 119.4 | 10.5 (5.3 to 16.2) | 4.1 | 3.0 | 1.5 | 1.7 | 0.2 |
| June to August, both years | 190.6 | 189.2 | 1.4 (-3.8 to 6.7) | **-8.5** | 2.2 | 2.2 | -0.3 | **5.6** |
| The other months | 102.1 | 82.5 | 19.6 (14.0 to 25.6) | 13.2 | 3.8 | 1.4 | 2.0 | -1.1 |
| 5% of hours forecast highest | 299.4 | 296.6 | 2.8 (-14.7 to 19.7) | -12.5 | 1.0 | 2.3 | 1.4 | 10.2 |
| *2015 to 2019: June to August* | 222 | 197 | 24.5 (19.3 to 29.8) | -1.5 | 11.3 | 3.5 | 7.2 | 2.8 |
| *2015 to 2019: 5% highest* | 303 | 279 | 24.1 (14.0 to 35.4) | -1.0 | 11.4 | 2.8 | 3.9 | 5.1 |

- **The correction that helps in the other months hurts in summer.** The steady error does not hold from June to August. There the past misses give back 5.6 MW (0.8 to 10.9) of what the correction costs. In the other months they cost 1.1 MW (0.1 to 2.1), so little is left over the year.
- **In recent summers the parts add up to almost nothing.** The weather still gave 2.2 MW (0.3 to 4.0), the newest load nothing. In 2015 to 2019 the same model gained 24.5 MW in summer. The data cannot say why it stopped: NYISO's forecast, the city and the weather inputs all differ.
- **At the highest loads of recent years no part but the calendar is above zero with confidence.** Those are 840 hours in few weeks.

## Two choices that move credit

Both came out of an independent check after the first result, and were [written down](#added-on-27-december-2026-after-the-result-for-2025-and-2026) before they were measured in full.

**What stands in for hidden weather.** In the plan it is the usual weather of the date, if the calendar is known. The calendar then also brings the climate: that July is hot. With one value for all dates in its place:

| Average gain, MW | 2025 and 2026: as planned | One value | 2015 to 2019: as planned | One value |
|---|---|---|---|---|
| Weather forecasts | 3.4 (2.4 to 4.4) | 3.9 (2.9 to 4.9) | 8.6 (7.6 to 9.7) | 8.7 (7.7 to 9.7) |
| Calendar | 1.6 (1.1 to 2.1) | 0.9 (0.6 to 1.3) | 2.9 (2.4 to 3.3) | 2.7 (2.3 to 3.1) |

The other three move by 0.1 MW at most, and no word changes. So of the calendar's 1.6 MW on recent years about 1 is weekdays, holidays and season as such, and the rest is climate.

**Ranges that lose their size.** This touches the [range loss](#range-loss) only. The boosted trees make their range from NYISO's forecast for the hour, which is never hidden. The other two models make theirs from inputs that can be, and without them their ranges fit badly.

## Range loss

| Range loss, MW | 2025 and 2026 | 2015 to 2019 |
|---|---|---|
| NYISO's forecast, with ranges from its own past misses | 37.0 | 43.8 |
| Gridcast | 32.3 | 36.2 |
| Whole gain | 4.7 (3.4 to 6.2), 12.8% | 7.6 (6.7 to 8.5), 17.3% |
| 1. Past misses faded out | 2.1 (0.8 to 3.5) | 0.9 (0.3 to 1.5) |
| 2. A quarter of this morning's miss | 0.4 (-0.0 to 0.9) | 1.6 (1.1 to 2.3) |
| 3. Three models in place of the rule | 2.2 (1.6 to 2.9) | 5.0 (4.4 to 5.7) |
| *of step 3, from a better middle* | 1.5 (1.1 to 2.0) | 3.6 (3.1 to 4.1) |
| *of step 3, from a better range* | 0.7 (0.3 to 1.1) | 1.4 (1.1 to 1.7) |

About two thirds of what the models add over the simple rule comes from a better middle forecast and a third from a range that fits the day better.

**By inputs the weather comes first here too:**

| Range loss saved, MW | 2025 and 2026 | 2015 to 2019 |
|---|---|---|
| Weather forecasts | 2.0 (1.6 to 2.5) | 3.4 (3.1 to 3.8) |
| Calendar | 0.9 | 1.3 |
| Past misses | 0.5 (0.1 to 1.1) | 0.9 |
| Newest load | 0.4 (0.0 to 0.7) | 1.6 |
| NYISO's other forecasts | 0.2 (0.0 to 0.4) | 0.4 |

All five would pass the rule by this loss. But part of these gains only repairs ranges that hiding had spoilt. With the trees' range in every combination the five together fall from 4.0 to 2.3 MW on recent years and from 7.6 to 6.1 on the old ones. Then only weather (1.2, 0.9 to 1.5) and calendar (0.5, 0.4 to 0.7) are still established. The mean error, which decides the word on this page, does not have this problem.

## The two later forecasts

On 2025 and 2026 only, so the word *established* is weaker here. The two weather corrections were chosen after both years had been seen, and the other parts had been judged or checked on them before. That flatters the gains.

| Mean error, MW | Average | By itself | Added last | Established |
|---|---|---|---|---|
| **Evening forecast (21:00), against that of 10:00:** 110.6 to 97.5 | **13.1 (9.3 to 17.2), 11.8%** | | | |
| Load of today and the days before | 9.3 (6.4 to 12.4) | 10.2 (7.1 to 13.5) | 8.3 (5.5 to 11.4) | Yes |
| Two weather corrections that need nothing newer than 10:00 | 2.1 (1.0 to 3.4) | 2.4 (1.2 to 3.8) | 1.8 (0.7 to 3.1) | Yes |
| Newer weather bulletin | 1.7 (0.6 to 2.8) | 2.3 (0.9 to 3.7) | 1.1 (0.2 to 1.9) | Yes |
| **Same-day forecast (06:00), against the evening's:** 108.3 to 96.8 | **11.5 (8.2 to 15.0), 10.6%** | | | |
| Load since midnight, with late yesterday | 10.1 (7.0 to 13.3) | 10.3 (7.2 to 13.6) | 9.8 (6.8 to 13.0) | Yes |
| Newer weather bulletin | 1.4 (0.8 to 2.0) | 1.7 (1.0 to 2.4) | 1.1 (0.6 to 1.7) | Yes |

16,765 hours, and 12,577 from 06:00 on. The range loss says the same: 32.3 to 28.7, of which the load is 2.4 (1.6 to 3.2), and 31.8 to 29.2, of which the load is 2.2 (1.4 to 3.1).

- **What is new since the last forecast does most of the work:** seen load is 71% of the evening's gain and 88% of the same day's.
- **From June to August it helps too,** where the forecast of 10:00 does not. The evening forecast gained 24.1 MW (14.2 to 34.0), 20.8 of it from the load, and the same-day forecast 20.9 (11.7 to 30.6).
- **On the 5% of hours forecast highest** the evening forecast gained 36.6 (6.6 to 66.1). The same-day forecast's gain there, 17.0 (-15.8 to 49.2), is not established.

## How it was checked

- **Nothing hidden:** the program gives the published forecast again, for every hour of 2025 and 2026. The losses equal those on the [notes on the model](load_model.md), the [study of the structure](structure.md) and the pages of the later forecasts.
- **An independent check** wrote its own program from the plan, before seeing the results, and went through all 120 orders of the inputs.
  - Every figure it made for 2025 and 2026 agreed. For 2015 to 2019 it checked only what each group adds last, and that agrees.
  - It replaced the hidden columns with noise, blanks or shuffled values: nothing changed in what the models see. No month learns from its own days or later ones.
  - For the later forecasts it read the program and ran it with other gains, which gave the score published for those.
  - It found the two choices above, and one trace too small to matter: the boosted trees fill gaps by calendar month, so a hidden calendar shows on days without NYISO's weather. In May 2025 this moved 73 hours by 2.4 MW at most.
- **On made-up loads** for July 2025 and January 2026, equal to NYISO's forecast plus an effect made from one group of inputs, that group got the most credit in all five tries (4 to 29 MW). Groups that hold some of the same information got a part of it: of a planted effect of the weather the calendar got 3.8 MW and the weather 4.2. This program is not saved here.

<details><summary>The commands</summary>

```
python scripts/what_each_part_adds.py fit recent     # 20 minutes on four cores
python scripts/what_each_part_adds.py ten recent
python scripts/older_years.py download
python scripts/what_each_part_adds.py fit old        # 45 minutes
python scripts/what_each_part_adds.py ten old
python scripts/what_each_part_adds.py later          # needs what scripts/evening_hourly.py needs
python scripts/what_each_part_adds.py side recent    # the two choices about hiding; then: side old
```

</details>

The figures are in [`what_each_part_adds.json`](../data/audit/what_each_part_adds.json), except those from the checks.

## The plan

**The question.** Gridcast's forecast of 10:00 misses by less than the forecast of the grid operator, NYISO, that it starts from. How much of that gain comes from each of its parts, and how sure is that? The same is asked of the [evening](evening_forecast.md) and the [same-day forecast](today_forecast.md).

[Range loss and the other terms](all_cases.md#words-used-here) are explained on another page.

### Three ways to take the forecast of 10:00 apart

**1. Step by step.** From NYISO's forecast as published to Gridcast, in the order in which it is built:

1. NYISO's past misses, faded out over weeks, are taken off.
2. A quarter of this morning's unusual miss is added. Both together are the [stronger simple rule](load_model.md#results).
3. The average of the three models takes the rule's place.

The three models are then taken apart on top of the simple rule: each by itself, each pair averaged, and all three.

**2. By what the forecast knows.** The inputs are cut into five groups, and the three models are fitted again with every combination of groups known and the others hidden, 32 in all:

| Group | What it holds |
|---|---|
| Past misses | How far load was from NYISO's forecast over the last 7 and 28 days, in the mean and by clock hour, and how large the misses were. Load a week earlier |
| Newest load | The miss of this morning until 09:00 and of the day before, and the newest known load for the same clock hour |
| Weather forecasts | NYISO's own weather forecast, the National Blend of Models, what they said for the days before, how far the two are apart, and NYISO's forecast of rooftop solar |
| Calendar | Day of the week, holidays and the days around them, time of year |
| NYISO's other forecasts | Its forecast for the same hours a day earlier, and its forecast for the whole state |

NYISO's forecast for the hour, the clock hour and the date by which older days count less are always known. With all five groups hidden the models can still learn a fixed correction for each hour, and that is counted apart. *Hidden* means that a column holds the same uninformative value in every row, when the models are fitted and when they forecast.
Hidden weather is the usual weather of the date and hour, or one value if the calendar is hidden too.

**3. Middle and range,** for range loss only. The middle forecast and the spread around it are each taken from the simple rule or from Gridcast.

### Parts that overlap

Parts can say the same thing twice. Taken out by itself, such a part seems worthless, because the other one stands in for it. Added by itself, it gets the credit for both. So three figures are given for each part:

- **By itself:** what it adds when none of the others is there.
- **Added last:** what is lost when only this part is taken out.
- **Average:** what it adds on average over every order in which the parts can be put together (its Shapley value). These sum exactly to the whole gain, and two parts that say the same share it equally. This is the figure quoted. Where the first two are far apart, the page says so.

### The two later forecasts

Every combination, with weights and gains fitted again every month as in the [rerun](evening_hourly.md) that led to today's evening forecast:

- **Evening, on top of 10:00:** the two weather corrections that need nothing later than 10:00, the newer weather bulletin, and the load of today and the days before.
- **Same day, on top of the evening forecast,** hours from 06:00: the load since midnight with late yesterday, and the newer bulletin.

### Which days

| | Recent years | Old years |
|---|---|---|
| Days | 2025 and January to November 2026 | 2015 to 2019 |
| Used to build the model | 2025 yes, 2026 no | No |
| Inputs | As in the live forecast | Rebuilt by [`older_years.py`](../scripts/older_years.py): an older weather bulletin (GFS MOS) in place of the National Blend, no solar forecast |
| Learns from | Every day since February 2023 | The three years before each month |

All these days have been looked at in other studies. That does no harm to a description, but what was built on 2025 is flattered there. 2026 is also given by itself, because the front page quotes it. The later forecasts are taken apart on the recent years only.

### What is measured

- **Mean error first:** the mean absolute error of the middle forecast in MW, which is what the front page quotes. Range loss second.
- **Gains in MW an hour, and as a share of NYISO's loss** (for the later forecasts, of the loss of the forecast they start from). With the range loss, NYISO's forecast has the ranges that the project gives it, made from its own misses of the past year.
- **95% intervals** from resampling whole weeks, 4,000 times, the same weeks for everything, as on the other pages. Drawing four neighbouring weeks at a time is given beside it for the average, because weeks hang together.
- **Cases:** all hours, each year, June to August, the other months, and the 5% of hours forecast highest.

A part's gain is called **established** if the interval of its average lies above zero over all hours in both the recent and the old years. It is called **not established** otherwise, and the page says where it failed. For the later forecasts the recent years alone decide the word, and the page says that too.

### What was known when this was written

The scores on the [notes on the model](load_model.md) and the other pages: among them that the average did no better than its weather-driven part in 2026, and that the later forecasts gain most from the newest load. No forecast with an input hidden had been scored. The program had been tried on made-up data, and it gives the published forecast again when nothing is hidden.

### What this cannot show

- **What another model could do without a part.** The models' settings were chosen with every input there. A model built for fewer inputs might miss it less.
- **What the weather is worth in all.** NYISO's forecast already contains a weather forecast. Only what Gridcast gets from the weather on top of that is seen.
- **Causes.** A gain says that the numbers help to forecast, not why load moves.
- **What to change.** A part that adds little here is no proposal to drop it. That needs its own question on days not used for it.

### Added on 27 December 2026, after the result for 2025 and 2026

Of 2015 to 2019 only the mean error saved by each input group added last had been seen, in the report of the independent check. That check, of the program and the first result, found nothing wrong with the numbers, and four things that the plan left open or stated wrongly. The plan above is unchanged.

- **Which loss decides the word "established".** The plan does not say. The mean error decides, because the plan names it first. The word for range loss is given beside it. This matters for the past misses, which on 2025 and 2026 fail on the mean error and pass on range loss.
- **What stands in for hidden weather.** The plan uses the usual weather of the date if the calendar is known. The calendar then also brings knowledge of the seasons' weather. The figures are made again with one value for all dates.
- **Ranges that lose their size.** Two of the three models make their range from inputs that can be hidden, and not from NYISO's forecast, which never is. With those hidden their ranges fit badly, and part of a group's gain in range loss is only the repair of that. The figures are made again with the range of the third model, the boosted trees, whose range does follow NYISO's forecast.
- **The weather corrections of the evening forecast are fitted once a year,** not every month as the plan says.

The first and the last change no number. The other two are side lines: the plan's own figures stay the ones quoted.
