# Narrower ranges for the same-day forecast

*Plan written on 27 December 2026, before anything below was computed. Exploratory: 2025 and January to November 2026 have been looked at many times. The three forecasts, their records and tests are not touched.*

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

## Reproduce

```powershell
.venv\Scripts\python scripts/narrow_ranges.py      # needs what scripts/same_day.py needs
.venv\Scripts\python -m pytest tests/test_narrow_ranges.py -q
```
