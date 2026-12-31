# Narrower ranges for the same-day forecast

*Study of 27 December 2026. [The plan](#the-plan) was committed before anything was computed and is unchanged. Exploratory: 2025 and January to November 2026 had been looked at many times. No running forecast, record or test was touched. Shortened and given a figure on 31 December 2026; no result was changed.*

**Narrower ranges did not pass, so the same-day forecast stays as it is.** They lowered the range loss by 1.4% on average. But on the days of highest demand the ranges were already too narrow, and narrowing them did not help.

<img src="images/narrow_ranges.svg" width="820" alt="Chart. Better on average, not when demand is highest. How much lower the range loss was with narrower ranges, 2025 to November 2026. These years had been seen before. In brackets: 95% intervals. All hours: 1.4% (0.7 to 2.2). The next four hours: 7.8% (5.7 to 9.9). September to November, the best season: 4.1% (3.2 to 5.1). June to August, fails: reaches zero: 1.3% (−0.0 to 2.7). March to May: 0.1% (−1.0 to 1.5). Days of 9,000 MW or more, fails: worse: −0.5% (−1.8 to 1.4).">

The [same-day forecast](today_forecast.md) is made at 06:00 for New York City's hourly electricity load from 06:00 on. *Range loss*, the *ten cases* and other words are explained [here](words.md).

## Results

Cut in range loss against the forecast of 06:00 on the hours from 06:00 to 23:00, 2025 and January to November 2026, with 95% intervals. The last two columns give the percentage of hours inside the 50%, 80% and 90% ranges.

| Case | Hours | Cut | Inside, before | Inside, narrowed |
|---|---|---|---|---|
| All hours | 12,577 | 1.4% (0.7 to 2.2) | 58.2 / 86.9 / 93.7 | 49.7 / 79.8 / 89.7 |
| 2025 | 6,565 | 1.7% (0.3 to 3.0) | 58.9 / 87.4 / 94.7 | 49.7 / 80.1 / 90.5 |
| 2026 | 6,012 | 1.2% (0.3 to 2.1) | 57.5 / 86.3 / 92.6 | 49.7 / 79.4 / 88.7 |
| December to February | 2,682 | 0.7% (-1.1 to 2.9) | 55.1 / 84.1 / 92.1 | 46.7 / 75.0 / 86.8 |
| March to May | 3,307 | 0.1% (-1.0 to 1.5) | 52.5 / 83.7 / 91.4 | 44.0 / 75.8 / 86.8 |
| June to August | 3,312 | 1.3% (-0.0 to 2.7) | 58.7 / 85.8 / 92.8 | 49.6 / 80.3 / 89.4 |
| September to November | 3,276 | 4.1% (3.2 to 5.1) | 66.2 / 93.5 / 98.2 | 57.9 / 87.1 / 95.3 |
| Peak below 7,000 MW | 9,265 | 1.5% (0.6 to 2.5) | 57.7 / 87.3 / 94.1 | 49.4 / 79.6 / 89.9 |
| 7,000 to 8,000 MW | 1,836 | 1.9% (0.5 to 3.4) | 60.9 / 87.3 / 93.7 | 51.5 / 82.0 / 90.6 |
| 8,000 to 9,000 MW | 900 | 2.3% (0.1 to 4.7) | 62.2 / 87.1 / 93.4 | 54.6 / 82.9 / 90.6 |
| 9,000 MW or more | 576 | -0.5% (-1.8 to 1.4) | 51.4 / 78.3 / 87.2 | 41.5 / 71.0 / 82.3 |
| 5% of hours forecast highest | 632 | -0.9% (-2.0 to 0.5) | 53.2 / 79.4 / 88.1 | 45.6 / 74.2 / 83.4 |

- **It fails the rule** in two ways: the cut is below zero on days of 9,000 MW or more, and in June to August its interval reaches zero.
- **One factor for all days does not fit all days.** Before narrowing, the ranges were too wide in September to November and already too narrow on days of 9,000 MW or more. There narrowing took the 90% range from 87.2 to 82.3% of hours.
- **Nearly all of the gain is in the first hours:** 7.8% (5.7 to 9.9) for the next 4 hours, 1.0% (-0.1 to 2.2) for 4 to 8 hours ahead, 0.1% (-0.5 to 0.7) later. On the hours from 07:00 it is 1.1% (0.3 to 1.9).
- **The factors** were steady: 0.60 to 0.70 at 06:00 and 0.85 to 0.95 from 14:00 on. From all months they are 0.60 and 0.90.
- **The simple rule gains about as much:** 1.2% (0.8 to 1.7) from its own two numbers. With both narrowed, the forecast is ahead of the rule by 5.0% (2.5 to 7.6) over all hours, against 4.8% (2.6 to 7.2) with neither narrowed. In June to August that lead is 1.0% (-3.3 to 5.6), and on days of 7,000 to 8,000 MW -0.3% (-7.2 to 5.6): still not established.

No other version was tried. A factor that depends on the load level is a different question, and these years have been used too often to answer it.

*Added on 27 December 2026:* the same years were used again later that day, for a [fresher weather bulletin](fresher_bulletin.md).

## Reproduce

```powershell
.venv\Scripts\python scripts/narrow_ranges.py      # needs what scripts/same_day.py needs
.venv\Scripts\python -m pytest tests/test_narrow_ranges.py -q
```

## The plan

**The question.** The [same-day forecast](today_forecast.md) moves only the middle of the evening forecast, so its ranges are as wide as those of a forecast made the day before. On past years 93.7% of hours fell inside its 90% range. Does narrowing the ranges lower its range loss, in every season and at every load level?

**Why these years once more.** The [same-day screen](same_day.md) said it was the last of its kind on these years. That was about the hour a forecast is made at and what moves its middle. This asks something else: how wide the ranges should be. It tries no hour and no term, and it is one version, fixed here.

## What is measured

**The starting point** is the forecast of 06:00 as it was screened, for the hours from 06:00 to 23:00, with weights from earlier months only.

**One change.** The distance of every level from the middle is multiplied by a factor that depends only on how far ahead the hour is:

$$q_{\text{narrow}} = m + s(k)\,(q - m), \qquad s(k) = s_0 + (s_1 - s_0)\min(k/8,\ 1)$$

Here $m$ is the middle and $k$ the number of hours after 06:00. So $s_0$ holds at 06:00 and $s_1$ from 14:00 on. The middle stays where it is.

- **The two numbers** are refitted every month: the pair with the lowest range loss on earlier days (those that ended at least two days before the month), tried in steps of 0.05 from 0.40 to 1.20. A pair of 1 and 1 changes nothing. If two pairs are equal, the one nearer to 1 and 1 is taken.
- **Earlier days** start in March 2024. For 2024 the forecast of 06:00 is made as in the screen, with weights from earlier months, so that every forecast used to fit a factor was made without its own month. The screens made the evening forecast's step only from 2025 on, so in 2024 the starting point is the
  forecast of 10:00. That makes the 2024 forecasts slightly worse than real ones, and the factors fitted from them err on the wide side.
- Nothing else is tried: no factor by season, by load or by level.

## Compared with

1. **The forecast of 06:00 as screened,** which is the question.
2. **The simple rule made at 06:00, narrowed in the same way** with its own two numbers. Narrowing only the forecast would make it look better against the rule than it is.

## What counts as better

Range loss on the hours from 06:00 to 23:00. Narrowing is *better in all cases* if its cut against the forecast of 06:00 is above zero in each of the ten cases of the earlier screens (two years, four seasons, four load levels), and the 95% interval of the cut (weeks resampled) lies above zero over all hours and in June
to August.

Also given:

- the two numbers, month by month and from all months;
- the share of hours inside the 50%, 80% and 90% ranges before and after, in each case;
- the cut for the next 4 hours, for 4 to 8 hours ahead and for later hours;
- the cut on the hours from 07:00, which are the ones the same-day forecast is judged on.

A pass would only say that narrower ranges are worth building. The same-day forecast's model is fixed, so they would be a new forecast with its own name and record, which is the author's decision.
