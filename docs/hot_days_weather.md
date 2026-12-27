# Better weather for hot days

*Plan of 27 December 2026, committed before anything was computed. Exploratory where it uses 2025 and January to November 2026, which have been looked at many times. The frozen model, its [2027 test](../forecasts/README.md), the record and the forecasts that run every day are not touched.*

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
