# Can the forecast be made better in all cases?

*Plan and results of 27 December 2026. [The plan](#the-plan) was committed before anything was computed and is unchanged. Exploratory: 2025 and January to November 2026 had been looked at many times. Shortened and given a figure on 31 December 2026; no result was changed.*

**The answer:** not at 10:00 on the day before. A forecast made at 21:00 on the day before was better in all ten cases, by 5.5% over all hours and 2.9% in June to August. Most of that comes from knowing more.

<img src="images/all_cases.svg" width="820" alt="Chart. Only the forecast of 21:00 was better in every case. How much lower the range loss was than that of the frozen forecast of 10:00. 2025 and January to November 2026, seen many times. In brackets: 95% intervals. June to August, where the others fail: 10:00, two weather corrections: 0.2% (−0.5 to 0.9). 10:00, newer weather as well: 0.4% (−0.4 to 1.4). 17:00: 0.5% (−1.2 to 2.0). 21:00: 2.9% (0.2 to 5.1). The forecast of 21:00: All hours: 5.5% (3.7 to 7.4). Days of 8,000 to 9,000 MW, one of two cases that could be chance: 3.0% (−1.8 to 7.2).">

## Words used here

[Words used in these pages](words.md) explains range loss, cuts, intervals, bulletins, the starting point and the simple rule. The forecast of 10:00 is meant here as it was on 27 December 2026: the [frozen model](load_model.md), the plain average of three models. The ten cases are two years, four seasons and four levels of load, [listed below](#what-is-measured).

## What follows

The author decided on 27 December 2026 to add a forecast at 21:00 as a second forecast each day: the [evening forecast](evening_forecast.md), with its own record. The 10:00 forecast and its 2027 test stay as they are. By the plan, no other hours or terms are tried on these years.

*Added on 27 December 2026:* four more questions were asked of the same years later that day: a [forecast made on the day itself](same_day.md), [narrower ranges](narrow_ranges.md) for it, and a fresher bulletin [for the later forecasts](fresher_bulletin.md) and [at 10:00](fresher_bulletin_ten.md). Each page gives its reason.
The more often the same years are used, the more likely a gain by luck.

## Results

Cut in range loss against the frozen average of 10:00, 2025 and January to November 2026, 16,765 hours.

| Forecast | All hours (95% interval) | June to August | Days of 9,000 MW or more | Highest 5% of hours | Weakest of the ten cases | Better in all cases |
|---|---|---|---|---|---|---|
| Starting point, 10:00 | 2.2% (1.2 to 3.5) | 0.2% (−0.5 to 0.9) | −0.6% | −0.4% | −0.6%, days of 9,000 MW or more | No |
| A. 10:00 with a newer bulletin | 2.5% (1.4 to 3.9) | 0.4% (−0.4 to 1.4) | −0.2% | −0.1% | −0.2%, days of 9,000 MW or more | No |
| B. 17:00 | 3.5% (2.0 to 5.1) | 0.5% (−1.2 to 2.0) | 3.0% | 1.4% | −0.5%, days of 8,000 to 9,000 MW | No |
| **C. 21:00** | 5.5% (3.7 to 7.4) | 2.9% (0.2 to 5.1) | 7.3% | 5.3% | 2.9%, June to August | **Yes** |

- **At 10:00 nothing reaches every case.** The starting point, two weather corrections, is slightly worse than the frozen average on the 32 days of 9,000 MW or more. A newer bulletin (A) adds 0.3% (0.1 to 0.6) and is positive in all ten cases against the starting point, but its summer interval holds zero.
  *Added on 27 December 2026:* a [fresher bulletin](fresher_bulletin_ten.md), two hours old, was tried later that day and did not change this.
- **17:00 is not enough.** The afternoon peak has not happened yet.
- **At 21:00 summer and days of 7,000 to 9,000 MW are the weakest proof.** On those days the interval includes zero. June to August 2025 gained 3.7% (1.3 to 6.4), 2026 gained 2.1% (-2.3 to 5.7).

<details><summary>The 21:00 forecast, case by case</summary>

| Case | Hours | Range loss, MW | Cut (95% interval) |
|---|---|---|---|
| all hours | 16,765 | 32.27 → 30.50 | 5.5% (3.7 to 7.4) |
| 2025 | 8,749 | 29.91 → 28.43 | 4.9% (3.1 to 6.8) |
| 2026 | 8,016 | 34.86 → 32.76 | 6.0% (2.8 to 9.1) |
| December to February | 3,576 | 27.99 → 25.20 | 10.0% (5.1 to 14.9) |
| March to May | 4,403 | 23.43 → 21.92 | 6.4% (2.7 to 10.3) |
| June to August | 4,416 | 55.15 → 53.55 | 2.9% (0.2 to 5.1) |
| September to November | 4,370 | 21.57 → 20.20 | 6.4% (2.2 to 10.0) |
| peak below 7,000 MW | 12,349 | 24.01 → 22.61 | 5.8% (3.8 to 7.9) |
| 7,000 to 8,000 MW | 2,448 | 45.91 → 43.61 | 5.0% (−0.9 to 10.8) |
| 8,000 to 9,000 MW | 1,200 | 56.24 → 54.52 | 3.0% (−1.8 to 7.2) |
| 9,000 MW or more | 768 | 84.13 → 78.01 | 7.3% (1.8 to 11.0) |
| 5% of hours forecast highest | 840 | 85.12 → 80.56 | 5.3% (1.5 to 8.5) |

</details>

### Looked at after the result

**Both kinds of news help at 21:00.** Cut against the starting point:

| Newer bulletin alone | Today's load alone | Both |
|---|---|---|
| 1.7% (0.8 to 2.5) | 2.4% (1.0 to 3.6) | 3.3% (1.8 to 4.7) |

On days of 9,000 MW or more, today's load gives 6.8%. A fifth of today's miss carries over to tomorrow.

**A simple rule made at 21:00 gains too.** It is the stronger simple rule with today's whole miss in place of the morning's, and is 3.0% better than the same rule at 10:00. Gridcast's lead over the rule of the same hour:

| | All hours | June to August | Days of 9,000 MW or more |
|---|---|---|---|
| 21:00 | 8.8% (6.3 to 11.3) | 3.1% (-0.2 to 6.1), not established | 2.1% (-2.4 to 5.7), not established |
| 10:00, frozen average | 6.4% (4.7 to 8.0) | 3.9% (0.7 to 6.7) | none: -1.1% (-5.0 to 2.5) |

**Side effects:** the mean error falls from 110.6 to 104.2 MW, and 91.2% of hours lie inside the 90% range instead of 89.4%. The forecast runs 6.9 MW too high on average, the frozen average 2.8.

## Reproduce

```powershell
.venv\Scripts\python scripts/all_cases.py      # needs what scripts/evening_fit.py needs
.venv\Scripts\python -m pytest tests/test_all_cases.py -q
```

The figures are in `data/audit/all_cases.json`, except the mean errors, the hours inside the 90% range and the average excess, which were not saved there.

## The plan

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
