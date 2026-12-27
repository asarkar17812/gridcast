# Can the forecast be made better in all cases?

*Plan written on 27 December 2026, before anything below was computed. Exploratory: 2025 and January to November 2026 have been looked at many times. The frozen model, its [2027 test](../forecasts/README.md) and the comparisons fixed for 2027 are not touched.*

**Why this question.** The corrections found so far help on mild days and do nothing for June to August or for days of high load. The aim is a forecast that is better everywhere. Earlier work says why that is hard at 10:00 on the day before: most of
the error is one shift of the whole day, about half of it goes with errors of the weather forecast, and nothing known at 10:00 predicted it. What changes later in the day is the information: more of today's load is known, and newer weather bulletins are out.

## What is measured

**The cases.** Ten of them: 2025 and January to November 2026; the four seasons (December to February, March to May, June to August, September to November); and four levels of NYISO's forecast peak for the day (below 7,000 MW, 7,000 to 8,000,
8,000 to 9,000, and 9,000 or more). The 5% of hours forecast highest are shown too.

**The starting point** is the candidate of 26 December: the frozen average with the mild-day correction and with rain, snow and sun, each with weights from earlier years only.

**Three additions,** each a correction of the same form as those two (the average's miss in quarters of its 90% range on a few terms, ridge penalty 2,400, refitted every month on earlier days, at most one quarter):

| | Made at | New information |
|---|---|---|
| A | 10:00 the day before, as now | The newest weather bulletin that is at least six hours old at 10:00, usually the one started at 06 or 07 UTC |
| B | 17:00 the day before | The bulletin started at 12 or 13 UTC, and today's load up to the hour that starts at 15:00 |
| C | 21:00 the day before | The bulletin started at 18 or 19 UTC, and today's load up to the hour that starts at 19:00 |

- **Weather terms** (all three): the newer bulletin less the one the frozen model used, for Central Park. Day's mean temperature (÷ 0.75 °C) on warm and on cold days, day's mean wet bulb (÷ 0.75 °C) on warm days, hourly cloud (÷ 25 points) on warm days. Warm and cold as before: 0 at 15 °C,
  1 at 21 °C and at 9 °C.
- **Load terms** (B and C): the mean miss of the frozen average today, from the hour that starts at 09:00 to the last hour known, in quarters of its range. Once as it is, once times "warm".
- A bulletin counts as known six hours after its start, the project's rule where the upload time is not on record. Load for an hour counts as known two hours after the hour starts, as in the 2027 test. Like there, load is NYISO's final version.

## What counts as better in all cases

Range loss against the frozen average. A forecast is *better in all cases* here if

- its cut is above zero in each of the ten cases, and
- the 95% interval of the cut (weeks resampled) lies above zero over all hours and in June to August.

The same is reported for the starting point, and for each addition against the starting point. Ten cases with small gains can all come out positive by luck, so this is a screen. A forecast that passes would still need a test on new days, and B and C would be a
second forecast a day, which is a change to what Gridcast publishes and not mine to decide.

No other terms, hours or bulletins are tried on these years.
