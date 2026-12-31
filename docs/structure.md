# Another structure for the load forecast

*Plan and results of 27 December 2026. [The plan](#the-plan) was committed before any forecast for 2015 to 2019 was made, and [amended](#changed-before-any-score) once before any was scored. The frozen model, its [2027 test](../forecasts/README.md), the [evening](evening_forecast.md) and the [same-day forecast](today_forecast.md) are not touched. A pass changes no forecast by itself. Shortened and given a figure on 31 December 2026; no result was changed.*

**The answer:** the evening forecast gets better if it uses each hour of today's load by itself, and not only their mean. That cut its [range loss](words.md) by 3.5% (2.4 to 4.5) on 2015 to 2019, years the model had never seen, and by 5.4% (3.6 to 7.2) on 2025 and 2026.

<img src="images/structure.svg" width="820" alt="Chart. Using each hour of today helps the evening forecast. Judged once, on 2015 to 2019, years that the model had never seen. Cut in range loss against the same forecast without the change. In brackets: 95% intervals. Evening: each hour by itself: 3.5% (2.4 to 4.5). Evening: the same, with new weights for the three models: 5.4% (4.4 to 6.5). Same day: each hour by itself, with new weights, not established on 2025 and 2026 against the weights in use: 4.1% (3.1 to 5.2). 10:00: new weights alone, a narrow pass that rests on few weeks: 1.6% (0.8 to 2.5). 10:00: learn from all earlier years, failed: −1.8% (−2.4 to −1.2).">

What was judged is the second row, with new weights for the model's three parts as well. The first is on their plain average, as the frozen model gives it at 10:00, and needs no new weights.

## Results

| Cut in range loss | 2015 to 2019, judged once | Statistic | Passes | 2025 and 2026, seen before | Carries over |
|---|---|---|---|---|---|
| **Weights** 0.25, 0, 0.75 at 10:00 | 1.6% (0.8 to 2.5) | 2.9 | Yes | 0.6% (-0.2 to 1.4) | Yes, barely |
| **Evening**, 21:00: weights and hourly gains | **5.4% (4.4 to 6.5)** | 6.6 | **Yes** | **6.6% (4.6 to 8.6)** | **Yes** |
| **Same day**, 06:00: the same | 4.1% (3.1 to 5.2) | 6.0 | Yes | 2.8% (1.3 to 4.2) | Yes, but see below |
| **Memory**: all years instead of four | **-1.8% (-2.4 to -1.2)** | -4.6 | **No** | -5.0% (-7.0 to -3.2) | No |
| *Hourly gains alone, evening* | 4.5% (3.4 to 5.7) | 5.5 | credited | 5.4% (3.6 to 7.2), on the average | |
| *Hourly gains alone, same day* | 3.0% (2.2 to 3.9) | 5.3 | credited | 2.1% (0.7 to 3.4), on the average | |

43,823 hours of 2015 to 2019 (32,867 from 06:00 on) and 16,765 of 2025 to November 2026 (12,577). In MW, the evening's range loss fell from 34.6 to 32.7 and from 30.5 to 28.5, its mean error from 117 to 110 and from 104 to 97. [How an idea passes, and what the statistic is](#the-rule), was fixed before.

### The evening forecast

- **It holds everywhere it was looked at.** On 2015 to 2019 it was better in every year (2.9 to 7.0%), every season (3.5 to 6.8%) and on the 5% of days forecast highest (8.0%, 4.1 to 11.5). Without the 13 best of 262 weeks 4.2% is left.
- **The structure does it, not more data.** On 2025 and 2026 the present load terms gained nothing by learning from 2011 to 2019 as well (-0.5%, -1.1 to 0.1). Hourly gains that learn from 2024 on alone gained 4.2% (2.5 to 5.9), and 5.4% with the old years. A looser cap does not explain it either.
- **Against the published weights in use** it gained 6.2% (4.1 to 8.1) on 2025 and 2026. Those weights were fitted on these same years.
- **Autumn is open.** On 2025 and 2026 the gain in September to November was 1.0% (-2.5 to 5.0).
- **It helps most soon after it is made:** 9.3% (7.5 to 11.1) until 06:00 and 6.8% for the morning. From 12:00 to 18:00, when load is highest, it is 2.8% (1.6 to 3.9), and 4.6% after that.

**What the gains look like,** from 2011 to 2014: the last known hour weighs most, earlier ones less and less. The same hour of the day before adds some, and a miss that grows from hour to hour is carried on. The present forecast has about the right total weight but spreads it evenly over eleven hours.

### The same-day forecast

- **On 2015 to 2019** it passed, mostly in its first hours: 8.8% (7.5 to 10.1) until noon, 1.6% (0.4 to 3.0) from 12:00 to 18:00 and 3.3% after that.
- **On 2025 and 2026** it is less sure than the table says. Against the published weights in use the cut is 1.6% (0.0 to 3.3), and with gains learnt from 2024 on 1.8% (0.2 to 3.4).
- The live forecast also has a [fresher bulletin](fresher_bulletin.md) that neither side had here.

### The weights

- **The pass is narrow.** Without the 5 best of 262 weeks the statistic is 2.3, below the mark, and without 13 it is 1.4. In 2019 the new weights were worse (-1.2%, -2.7 to 0.3).
- **The failed idea explains part of it.** Both sides of this question learnt from all years, which hurts the weather-driven part, and the new weights lean on that part. With a memory of four years on both sides the cut is 2.7% (1.8 to 3.5), above zero in every year. That was a side line and not judged.
- **The weather-driven part alone** was no better than the average on 2015 to 2019 (-0.7%, -2.0 to 0.7).

### The memory

Learning from all years did more harm the longer the memory became: 0.8% better in 2015, then -0.1, -2.3, -2.8 and -5.0% in 2019, when it held up to eleven years. The development years could not show this, because they started in 2008. The large loss on 2025 and 2026 says less, because the old inputs differ from today's.

Once the model has more than about four years to learn from, it should be tested whether to leave older ones out. The hourly gains did not suffer from old years.

### A missing hour

The hourly gains lean on the last known hour, and the plan counted a missing hour as no miss. An independent check found that to be a real weakness, with a simple repair: **a missing hour takes the miss of the hour before.** The past has no such gap at the hours that matter, so the table makes them.

| 2015 to 2019, against the present method with the same gap | Counted as no miss (plan) | Miss of the hour before | Gains learnt without the hour |
|---|---|---|---|
| Evening, 19:00 missing | 0.7% (-0.9 to 2.4) | **5.3% (4.1 to 6.4)** | 5.3% (4.2 to 6.3) |
| Evening, 18:00 and 19:00 missing | -1.7% (-3.7 to 0.2) | **4.8% (3.6 to 6.0)** | 4.9% (3.8 to 6.0) |
| Same day, 04:00 missing | -22.7% (-25.9 to -19.6) | **3.1% (2.1 to 4.1)** | 2.9% (1.9 to 3.9) |
| Same day, 03:00 and 04:00 missing | -7.6% (-9.6 to -5.6) | **2.8% (1.8 to 3.7)** | 2.7% (1.7 to 3.7) |

**A *wrong* last hour would hurt too.** With independent errors of 1% of the load in every known hour, the evening's cut fell from 5.4 to 4.0% and the same-day forecast became worse than the present one (-5%). There is no sign of such errors so far: in eight files saved on 24 to 26 December 2026 every hour equalled the value NYISO showed later. Three days are few.

### The ranges

Only the middle moves, so the ranges stay too wide in the later forecasts. The share of hours inside the 90% range, present forecast first: 92.8 and 92.4% in the evening and 94.4 and 94.5% at 06:00 on 2015 to 2019, 91.2 and 92.9% and 93.7 and 94.2% on 2025 and 2026.

## What follows

1. **Evening: proposed for the next version,** on the plain average and with the repair for a missing hour. It needs a rerun with the bulletin of 19:00, which the live forecast now uses, and then its own forward record.
2. **Same day: not yet.** First a rerun with the bulletins of 19:00 and 04:00, against the weights in use.
3. **Weights: not on this evidence.** A new question, with a memory of four years, would have to be judged on new data, since 2015 to 2019 is now used.
4. **Memory: do not add old years** to the model at 10:00.

*Added on 27 December 2026, later:* the [evening forecast](evening_forecast.md#changed-again-on-27-december-2026) now uses the gains, after a [rerun](evening_hourly.md) with the bulletin of 19:00. The same-day forecast's weights in `today.py` changed with it, so `scripts/structure.py` now holds the weights of 27 December itself. The figures of this page are unchanged.

## What this does not show

- **How it does live.** The load here is NYISO's final version.
- **That 2015 to 2019 is like today.** Load, rooftop solar and NYISO's own forecast have changed since. The weather bulletins of old years are of another kind.
- **That these years are untouched from now on.** On the same day three other studies used years between 2009 and 2019 for [ranges](range_width.md), [hot days](hot_days_weather.md) and [other data](new_data.md). Nothing here was chosen from them.
- **That the settings are the best ones.** They are the best of about 75 variants on 2011 to 2014. The repair for a missing hour, the four-year memory and the comparisons with the weights in use were added after the results.
- **A free choice of statistic.** Weekly savings hang together a little more than the factor of 1.3 allows for. A stricter calculation by the independent check gives statistics of 5.7, 6.0 and 2.8 for evening, same day and weights, so no answer changes.

## How it was checked

- **A first independent check** read plan and code before any score, rebuilt the gains from the text and led to the [amendment](#changed-before-any-score).
- **A second** recomputed every figure of the table with code of its own and got the same. It found no use of later data, and led to the parts on missing hours, best weeks and the weights in use.

The figures are in `data/audit/structure.json`, except four that are not saved there: the ones with errors in the load, with a looser cap and with stricter statistics come from the second check, and the look of the gains from the study's first search.

<details><summary>The commands</summary>

```
.venv\Scripts\python scripts/old_years.py download    # 200 MB into data/research
.venv\Scripts\python scripts/old_years.py build
.venv\Scripts\python scripts/structure.py fit 2011-01 2019-12
.venv\Scripts\python scripts/structure.py develop     # then judge (once), recent and after; the last two need what scripts/same_day.py needs
.venv\Scripts\python -m pytest tests/test_structure.py -q
```

</details>

## The plan

**Why.** The main forecast is a plain average of three parts, and most of its error is one shift of the whole day. The evening and same-day forecasts correct that shift with a few weights on the mean of the misses seen so far. The question is whether
another structure does better: unequal weights, a gain for every known hour as in a Kalman filter, or one that learns from more years.

**Years not used for this before.** The model was built on 2023 to 2026, and 2025 and 2026 have been looked at many times. `scripts/old_years.py` therefore builds the same inputs for October 2008 to December 2020 from NYISO's files and archived weather forecasts:

- **2011 to 2014** were used to look for ideas and to choose every setting.
- **2015 to 2019** are held back. The model has never been fitted to them or scored on them. Two earlier studies, of [holidays](next_load_model.md) and [days off](school_days.md), used their load and NYISO's forecast for other questions.
- **2020** is only learnt from, in the last check. **2021 and 2022** stay closed.

Three inputs differ from today's. NOAA's GFS MOS bulletins stand in for the National Blend, which starts later. NYISO's solar forecast does not go back this far and is 0. NYISO's weather file counts from the time when it was posted, but for May to December 2019 only a later upload is on record, so there it counts from 08:00, the usual time.

### What was tried on 2011 to 2014

About 75 variants, many of them close relatives. These did best or answer a question that was asked:

| Idea | Cut in range loss, 2011 to 2014 | Kept |
|---|---|---|
| **Weights 0.25 linear, 0 trees, 0.75 weather-driven** instead of a third each | 3.0% (2.0 to 4.1) | Yes |
| **A gain for every known hour**, at 21:00, against the present load terms | 4.6% (3.4 to 5.8), each year left out in turn | Yes |
| **A gain for every known hour**, at 06:00 | 5.4% (3.9 to 6.9), the same way | Yes |
| **All earlier years** instead of the last four, for the weather-driven part | 0.3% (0.1 to 0.5), 2012 to 2014 | Yes |
| The last two or three years instead of all, the same part | -1.1% (-1.9 to -0.3) and -0.5% (-0.9 to -0.1) | No |
| A gain for every known hour, at 10:00 | 2.2% (1.1 to 3.3), but 0.8% without the 12 best of 210 weeks | No |
| One set of six gains for all three forecast times | 1.4, 3.0 and 2.5% at 10:00, 21:00 and 06:00 | No, weaker than a set for each time |
| State-space model at 10:00 with fixed coefficients | 0.6% (-1.0 to 2.3) on top of the weights | No |
| The same with coefficients that drift | -0.2% (-0.9 to 0.5) against fixed ones | No |
| Weights of the three parts that drift | -0.1% (-0.5 to 0.3) against fixed ones | No |
| Weights by season and time of day | 0.0% (-0.3 to 0.3) against one set | No |
| Weather-driven part with neighbouring hours tied together | -0.1% and -0.4%, weakly and strongly tied | No |
| Boosted trees on top of the weather-driven part | 0.3% (-0.6 to 1.1) | No |
| Boosted trees on the known misses instead of gains | 2.3% and 1.4% at 21:00 and 06:00 | No, weaker than gains |
| Gains that forget older years, by half in one, two or three years | -0.3 to 0.0% against no forgetting | No |

The best of many on the same years is flattered, which is why the next years are held back.

### The four questions

Each has one version, fixed here and in `scripts/structure.py`. All parts are refitted every month on earlier days only, as the frozen model is. Forecasts for 21:00 and 06:00 use only load known by then, two hours after each hour starts.

| | New | Against | Least cut |
|---|---|---|---|
| **Weights**, 10:00 | 0.25 linear + 0.75 weather-driven | The plain average | 1% |
| **Evening**, 21:00 | The new weights, moved by the hourly gains | The evening forecast's load terms on the plain average | 2% |
| **Same day**, 06:00 | The same, on the hours from 06:00 | The same-day forecast's load terms on that evening forecast | 2% |
| **Memory**, 10:00 | The new weights, learning from all years since November 2008 | The new weights, the weather-driven part learning from the last four years | 0.5% |

**The hourly gains.** A miss is measured in quarters of the 90% range and held within 3, as in the present forecasts. For every hour forecast, a ridge regression, weighted by the range, gives an intercept and one gain for each known miss: every known hour of
the day itself (at 06:00) and of the day before, all 24 hours of the day before that, and the means of the five days before, one by one. The penalty is 100 at 21:00 and 30 at 06:00, times the mean weight, with the intercept free. A missing miss counts as zero. The
regressions learn from January 2011 on. The seven levels move together by at most 3 quarters.

**The opponents.** For old years the newer weather bulletins would be of another kind (GFS MOS), so they are left out and the present evening and same-day forecasts are rebuilt with their load terms alone. New and old lack them alike. They come with weights refitted every month (from January 2011 on, penalty 2,400) and with the published weights, which later years chose, and at 06:00 on
top of either evening forecast. Their largest moves are 1 and 2 quarters, as published. The version with the lowest loss on 2015 to 2019 is the opponent.

### The rule

An idea passes on 2015 to 2019 if all three hold:

1. The statistic is at least 2.5. It is the mean weekly saving over its standard error, made smaller by the project's factor of 1.3 for weeks that hang together. Four questions share a 2.5% chance of a false pass.
2. The cut in range loss over all hours is at least the figure in the table.
3. June to August as a whole is not worse.

The years are judged once, and every result is reported. All other cases (years, seasons, the 5% of days forecast highest) are shown and decide nothing.

**Weights and gains apart.** A pass at 21:00 or 06:00 is for both together, and on 2012 to 2014 the weights alone would have earned it. So the gains are also set against the present corrections with both on the new weights. They are credited only if that
statistic is at least 2.5 and June to August is not worse.

**Then today's years.** The load has changed since 2019, and one sign speaks against the gains: a day's mean miss went along with the day before by 0.39 in 2011 to 2014, but by 0.24 in 2024. So each idea is then run on 2025 and January to November 2026, with the present
forecasts complete: their weather corrections, and newer bulletins that count six hours after their start, as in the [first screens](same_day.md), not yet the [fresher ones](fresher_bulletin.md). All weights are refitted every month. The gains learn from 2011 to 2019 and from
2024 on, the present corrections from 2024 on. For the memory, the weather-driven part learns from 2008 to 2020 as well as from 2023 on, against 2023 on alone. An idea *carries over* if its cut is above zero over both years together and in each. These years have been seen before: they can hold an idea back and cannot confirm one.

An idea that passes and carries over is proposed for the next version of the model. Whether it enters, and how it is tested from then on, is decided there.

### Changed before any score

An independent check of the plan and the code, on 2011 to 2014 only, found no use of anything known too late, except one input. These points were changed before anything was scored on 2015 to 2019:

- Eight of NYISO's weather files, six of them in 2015 to 2017, were posted after 10:00. They had counted as known at 08:00 and are now missing for the day after. All forecasts were made again.
- The same-day opponent is now the hardest of four versions, not of two.
- The weights and the gains are told apart, as written above. Before, they were only shown apart on the plain average.
- The plan now names the penalties, the learning years and the bulletins used in the last check.
