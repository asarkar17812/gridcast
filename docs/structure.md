# Another structure for the load forecast

*Plan of 27 December 2026, committed before any forecast for 2015 to 2019 was made, and [amended](#changed-before-any-score) once before any was scored. The frozen model, its [2027 test](../forecasts/README.md), the [evening](evening_forecast.md) and the [same-day forecast](today_forecast.md) are not touched. A pass here
changes no forecast by itself.*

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
