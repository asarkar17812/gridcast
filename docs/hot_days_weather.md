# Better weather for hot days

*Plan and results of 27 December 2026. [The plan](#the-plan) was committed before anything was computed and is unchanged. Exploratory where it uses 2025 and January to November 2026, which have been looked at many times. The frozen model, its [2027 test](../forecasts/README.md), the record and the forecasts that run every day are not touched.*

**In short:** none of the four ideas makes the summer forecast clearly better, and nothing changes. More weather models cut the error of the weather forecast by an eighth to a sixth, but not that of the load forecast. The sea breeze came closest: 0.8% in eleven old summers, where 1% was asked. Wider ranges when the weather forecasts disagree
passed there with a small gain, and gained 0.3% (-0.4 to 1.0) in the summers of 2025 and 2026, which is not established.

The forecast is Gridcast's [main one](load_model.md), made at 10:00 for each hour of the next day in New York City. [Range loss and the other terms](all_cases.md#words-used-here) are explained on another page. Brackets are 95% intervals from resampled weeks.

## Results

### Eleven old summers

June to August 2009 to 2019, 1,012 days in 154 weeks. Each summer is forecast from the other ten. The simple base forecast that the ideas are added to misses by 13.0% (9.0 to 16.6) less than NYISO's own forecast.

| | Cut in the mean daily miss | 2009 to 2014 | 2015 to 2019 | Slope (1 is the right size) | Passes |
|---|---|---|---|---|---|
| 1. More weather models | -0.2% (-1.1 to 0.9) | 0.2% | -0.6% | 0.65 (0.04 to 1.28) | No |
| 2. Heat of the past week | -0.1% (-0.3 to 0.0) | -0.1% | -0.1% | -3.2 (-7.4 to 1.2) | No |
| 3. More stations, sea breeze | 0.8% (-0.4 to 1.8) | 0.7% | 0.8% | 0.82 (0.30 to 1.34) | No, 1% was asked |
| 4. Disagreement as a warning | range loss: 0.3% (-0.2 to 0.7) | 0.3% | 0.2% | $g$: 0.19 (0.10 to 0.27) | **Yes** |

- **Without 2019,** whose weather files carry a wrong date, the cuts are -0.1%, -0.2% and 0.8%, and $g$ is 0.20.
- **Forecast in time only,** 2012 to 2019 from earlier summers, the cuts are -0.7% (-2.2 to 0.8), -0.2% (-0.5 to 0.0) and 0.9% (-0.6 to 2.5).
- **With the terms of another summer,** ten times over, ideas 1 to 3 never passed and idea 4 passed once.
- **Idea 3 is the sea breeze.** Kennedy less LaGuardia alone gives 0.7%, and Newark adds nothing.
- **Idea 4 owes a little to the calendar,** since forecasts disagree more at some times of the summer. With the season and a level for every summer in the width, $g$ is 0.16.

### 2025 and 2026

Only idea 4 went on, with $g$ learned every month from past days (0.19 to 0.31). Cut in range loss against the frozen forecast:

| Case | Cut | Case | Cut |
|---|---|---|---|
| **June to August** | **0.3% (-0.4 to 1.0)** | All hours | 0.1% (-0.3 to 0.5) |
| Summer 2025 | 0.3% (-1.0 to 1.5) | 8,000 to 9,000 MW | -0.9% (-2.2 to 0.5) |
| Summer 2026 | 0.3% (-0.4 to 0.9) | 9,000 MW or more | 1.3% (-0.5 to 3.0) |
| Other months | -0.1% (-0.5 to 0.3) | September to November | -0.5% (-1.2 to 0.1) |

It does not pass. By the wording of the plan it is "supported, not shown", because $g$ over both summers is 0.23 (0.02 to 0.46), much as in the old summers. That label is weak. These are 28 weeks, and an interval from leaving out one week at a time runs from -0.05 to 0.50. The share of summer hours inside the 90% range goes from 87.4 to 87.5%.

## Why better weather gave no better load

*Computed after the results. It decides nothing, and apart from the first point it was not planned.*

- **The weather matters.** The errors of NYISO's weather forecast at LaGuardia and Kennedy go with 32% of the squared daily miss of the old summers. Adding Central Park and Newark gives 34%, so more stations explain little more.
- **The extra models do forecast the weather better.** Squared error of the mean of dry and wet bulb on warm days:

| | Against the plan's blend of the known sources | Against a better blend of the same sources |
|---|---|---|
| NAM, 2009 to 2019 | 17% (11 to 23) | 12% (7 to 16) |
| GFS, GEFS and HRRR, April to October 2024 to 2026 | 20% (11 to 28) | 16% (8 to 23) |
| The same and ECMWF, 2025 and 2026 | 22% (11 to 32) | 16% (6 to 25), of which 3% before 15 July 2025 |

- **But the load follows that part less.** Split the error of the first blend in the old summers into the part NAM foresaw and the rest. Per degree the load moves 1.9% (1.4 to 2.5) with the first and 3.2% (2.9 to 3.5) with the second, a difference of 1.3 (0.7 to 1.8). The part foreseen is also small, 0.31 °C against 0.73 °C. Used perfectly, it would have cut the mean miss by about 1%,
  before the cost of learning it. This is a rough calculation.
- **Why the load follows it less is not known.** One reading is that part of the news is about the three stations and not the whole city. The figures do not show that NYISO's operators already knew it: their forecast moves about as much with one part as with the other.

This agrees with the 0.9% from [ECMWF](four_ideas.md) and the 0.2% from a [fresher bulletin](fresher_bulletin_ten.md) in recent summers.

## Checks and corrections

An independent check, with its own code from the raw files, gave the same cuts, slopes and $g$ and found no use of information from after 10:00. It changed two readings: a first draft said that the operators already knew part of the news, and it measured the gain of the extra models only against the plan's blend.

*Corrections to the plan:*

- The base range of idea 4 widens with warm × degrees above 20 °C, not with the degrees alone.
- The scalings of the terms (0.5, 3 and 1 °C) do nothing in the old summers, because the regression brings all terms to unit size.
- The spread among the 31 GEFS runs was downloaded and is in no idea. Idea 4 uses the disagreement between models.

*Limits:*

- The old summers had other weather models and another NYISO forecast than today. They do not say how much an idea would bring now.
- Whether NYISO's weather files of 2019 were out by 10:00 cannot be proved. No verdict depends on them.
- Ideas 1 to 3 were not tried on the load of 2025 and 2026, as the plan asks.
- The shares for the sea breeze alone come from the independent check and are not in the saved results.

## What follows

Four ideas, one version each: four tried on the old summers, one on 2025 and 2026. None earns a forward test, and by the plan none gets a second version.

- **More free weather models look unlikely to help much** in summer. The data can be had every day, but going by the old summers about 1% is the most to expect.
- **The sea breeze** is the only lead with a steady sign. It is too small for a test on two summers. If a later version of the model learns from many summers, Kennedy less LaGuardia in the afternoon belongs in the list of its inputs.
- **Not tested:** the spread inside one ensemble, and measurements from inside the city.
- **A better forecast of cloud and sun** was considered and left out, since all four ideas use temperature and humidity only. By a calculation made after the results of [another study](new_data.md#rooftop-solar), a perfect forecast of rooftop solar would cut the range loss of 2025 and 2026 by about 2% over all hours. More models took 12 to 16% off the error of temperature and humidity.
  If they did the same for the sun, about 0.3% would remain, below the 0.5% asked in earlier screens. Forecasts of cloud may gain more from a blend than that, so this is a judgement and not a result.

## The plan

**The question.** In June to August the frozen forecast of 10:00 has no clear lead over simple rules, and about half of its squared error there goes with errors of the day-ahead weather forecast. Can weather information that is free, can be had every day in 2027 and was never tried here cut the summer loss?

**Not repeated.** ECMWF as a [second weather model](four_ideas.md) (0.9% of the summer range loss, -1.0 to 2.8), a [fresher bulletin](fresher_bulletin_ten.md) (0.2%), stored heat with a half-life of about a day, saturation of air conditioning, more weight on hot days, and ranges widened by past weather errors.

**What can be hoped for.** If weather errors hold a third to a half of the squared error and better weather cuts their variance by 10%, the squared error falls by 3 to 5% and the range loss by 1.7 to 2.5%. Two summers show a gain of that size in fewer than half of all cases. So the question is asked first of eleven older summers.

### Data

| | Old summers | Recent years |
|---|---|---|
| Days | June to August 2009 to 2019, about 1,000 | April 2023 to November 2026; the frozen forecast starts in 2024, and 2025 and 2026 are scored |
| Looked at before | Only for holidays, never for weather | Many times |
| Weather already in the forecast | NYISO's own weather forecast (LaGuardia, Kennedy) | The same, and the National Blend of Models (NBM) |
| New weather | GFS MOS (06 UTC) and NAM MOS (00 UTC), the station forecasts NOAA derives from two of its models, for Central Park, LaGuardia, Kennedy and Newark | GFS MOS, the mean and spread of the GEFS ensemble (06 UTC, 31 runs), HRRR (06 UTC, 3 km), ECMWF (00 UTC), and the NBM for Newark |

- 2020 is left out because of the pandemic. No data of 2021 and 2022 is used, not even weather.
- Everything must be out by 10:00 New York time on the day before. GEFS and HRRR count by the upload time on record, MOS and NBM from six hours after their start, ECMWF from twelve. A file that came later counts as missing.
- NYISO's weather files of May to August 2019 carry a date of January 2020 in the archive. Their forecasts miss the recorded weather by as much as those of the other years, so they are taken as issued on their own date. The old result is also given without 2019.
- ECMWF's runs before 14 November 2024 were made afterwards. They serve for fitting only.
- NAM MOS ended in November 2026, so it serves only as the third forecast of the old summers.

*Warm* is the weight of the earlier screens: 0 at a forecast mean of 15 °C, rising evenly to 1 at 21 °C. A day's mean is over the 24 hours of the New York day and over Central Park, LaGuardia and Kennedy (NYISO's weather: half the sum of high and low, over the stations it has). Every 21-day mean covers the days D-22 to D-2, with at least seven of them.
Nothing observed on D-1 or later enters any term. If a source is missing, it brings no news, and the day is scored all the same.

### Four ideas, one version each

| | Idea | Version |
|---|---|---|
| 1 | **More weather models** | Two blends of forecasts are learned from weather records alone, never from load: one of the sources the forecast already holds, one of all sources. Terms: warm × (second blend less first), for the day's mean dry bulb (÷ 0.5 °C) and wet bulb (÷ 0.5 °C) |
| 2 | **Heat of the past week** | warm × mean over D-9 to D-3 of the observed degrees above 20 °C of the day's mean (÷ 3 °C). Memory beyond two days could not be tested before |
| 3 | **More stations, sea breeze** | warm × (Newark less the three stations) and warm × (Kennedy less LaGuardia from 12:00 to 18:00), both forecast and less their 21-day mean (÷ 1 °C). From GFS MOS in the old summers, from the NBM in recent years |
| 4 | **Disagreement as a warning** | $s$ is the log of the standard deviation (at least 0.2 °C) among the sources' daily means, each less its 21-day mean error. The range is scaled by $e^{g(s-\bar s)}$, with $g$ learned from the past. The middle stays |

**The blends of idea 1.** For dry and wet bulb apart, ridge regression of (observed less the anchor) on (source less the anchor), each less its 21-day mean, on days with warm above 0. The anchor is GFS MOS in the old summers and the NBM in recent years. Penalty 10 on standardised terms, no intercept, renewed every month on days that ended at least two
days before it. The first blend holds NYISO's weather besides the anchor, the second all other sources too.

### Stage 1: the old summers

- **What is forecast:** the day's miss of NYISO's forecast, $r=100\log(\text{load}/\text{forecast})$, from daily sums. The forecast must have been posted by 10:00 the day before.
- **Base,** in place of what the frozen model holds: the mean miss of D-29 to D-2, this morning's miss (hours 0 to 8 of D-1) less that mean, NYISO's forecast mean and wet bulb and their change from the day before, GFS MOS less NYISO's weather (dry and wet), Saturday, Sunday, holiday, day after a holiday, the day of the summer and its square.
  For idea 2 the base also holds warm and warm × (forecast mean above 20 °C) ÷ 3 °C.
- **Fit:** ridge regression, penalty 10 on standardised terms, each summer forecast from the other ten. This is not a forecast in time, but forward fits would start from one summer. A forward fit for 2012 to 2019 is reported.
- **Passes** (ideas 1 to 3) if adding the terms cuts the mean absolute daily miss in MW by at least 1%, the cut is positive in 2009 to 2014 and in 2015 to 2019, and the 95% interval (weeks resampled) of the slope of the base's miss on the added shift, out of sample and without intercept, lies above zero. The slope is asked instead of the cut because simulations
  gave it about twice the power at the same rate of false passes. The interval of the cut is reported.
- **Idea 4:** the base range is normal around the base forecast, with a log standard deviation linear in the forecast mean above 20 °C. It passes if the interval of $g$ lies above zero and the range loss does not rise.

### Stage 2: recent years, once

Only ideas that passed stage 1. The correction has the form of the earlier screens: the frozen average's miss in quarters of its 90% range on the terms, ridge penalty 2,400, terms held within 3, at most one quarter, refitted every month from January 2024 on. For idea 4, $g$ is chosen every month by the range loss of past days, and acts times warm.

- **Gate for idea 1, on weather alone:** on days of April to October 2024 to 2026, weighted by warm, the second blend must cut the squared error of the first (mean of dry and wet bulb) by at least 5%, with an interval above zero and a positive cut in both halves (to 15 July 2025 and after). An earlier, unpublished mark for new weather sources was 7%. It is lowered here before any result, because a cut
  of 4 to 6% is already worth 1% of the range loss.
- **Passes,** by the summer mark of the earlier screens: range loss of June to August 2025 and 2026 cut by at least 1%, interval above zero, positive in both years, and the other months lose no more than 0.3%. For idea 4 no 1% is asked.
- **"Supported, not shown"** if only the interval of the cut fails, but that of the slope lies above zero. Everything else is "not supported".
- **Also given:** idea 1 without ECMWF (if that cuts nothing, the result is the ECMWF screen again); idea 2 against the frozen average moved by its two extra base terms, which it must beat too; all ten cases of the [earlier screens](all_cases.md); mean error and coverage.

A pass earns a forward test and nothing more. No idea gets a second version. With four ideas, up to one in ten such studies would pass something at stage 1 by luck alone if none were any good. As a check, stage 1 is run again with each summer given the terms of another summer, for all ten rotations, and the number of passes is reported.

**In hindsight, deciding nothing,** computed after the verdicts of stage 1: how much of the squared daily miss of the old summers goes with the errors of NYISO's weather forecast, and how much more with those at Central Park and Newark.

## Reproduce

```powershell
.venv\Scripts\python scripts/school_days.py download          # NYISO's load and forecasts of 2005 to 2019
.venv\Scripts\python scripts/hot_weather_data.py              # the weather, into data/research/hot
.venv\Scripts\python scripts/hot_days_weather.py old          # then recent, then after
.venv\Scripts\python -m pytest tests/test_hot_weather_data.py tests/test_hot_days_weather.py -q
```

The results are in [hot_days_weather.json](../data/audit/hot_days_weather.json). The part on 2025 and 2026 also needs what `scripts/four_ideas.py` needs.
