# A forecast made on the day itself

*Plan written on 27 December 2026, before anything below was computed. Exploratory: 2025 and January to November 2026 have been looked at many times. The forecast of 10:00, the [evening forecast](evening_forecast.md), their records and tests are not touched.*

**The question.** How much better is a forecast for the rest of today, made at 06:00 or at 10:00, than the evening forecast of the day before?

**Why these years once more.** The [screen of later forecasts](all_cases.md) said that no other hours would be tried on these years. That held for forecasts made on the day before. This is a new question, asked by the author: forecasts made on the day itself. Its two hours and its terms are fixed here, and it is the
last screen of this kind on these years.

## What is measured

**The hours.** For a forecast made at 06:00, the hours of the day that start from 06:00 to 23:00. For one made at 10:00, those from 10:00 to 23:00. Earlier hours are over by then.

**The starting point** is the evening forecast as it was screened, with weights from earlier months only.

**One addition for each of the two hours,** of the same form as before: the starting point's miss, in quarters of its 90% range and held within 3, on the terms below; ridge penalty 2,400; refitted every month on earlier days, on the hours it forecasts. The result is held
within **two** quarters, because a miss on the day itself is often larger than one.

| Term | Value |
|---|---|
| Today so far | Mean miss of the starting point over the hours of today that are known |
| The same for the next hours | Today so far × (1 − hours ahead ÷ 8), at least 0 |
| The same on warm days | Today so far × warm |
| Late yesterday | Mean miss of yesterday's starting point over the hours that start from 20:00 to 23:00 |
| Newer weather bulletin, four terms | As in the evening forecast: the newest bulletin that is six hours old, less the one the evening forecast used |

- **Known when:** load for an hour counts as known two hours after the hour starts, so at 06:00 today's hours up to 04:00 and at 10:00 those up to 08:00. A bulletin counts as known six hours after its start. Load is NYISO's final version, as in all earlier screens.
- **Hours ahead** are counted from the hour at which the forecast is made. *Warm* is as before: 0 at a day's mean of 15 °C, 1 at 21 °C.
- NYISO publishes no new forecast for today on the day itself, so there is no such term.

## Compared with

1. **The evening forecast,** which is the question.
2. **The forecast of 10:00 on the day before.**
3. **A simple rule made at the same hour:** NYISO's forecast plus its mean miss over the hours of today that are known, with the ranges of the stronger simple rule. It needs no fitting, and on the day itself it is hard to beat.

## What counts as better

Range loss on the hours forecast. A forecast is *better in all cases* if its cut against the evening forecast is above zero in each of the ten cases of the earlier screen (two years, four seasons, four load levels), and the 95% interval of the cut (weeks resampled) lies above
zero over all hours and in June to August. The cut is also given for the next 4 hours, for 4 to 8 hours ahead and for later hours, and against the simple rule.

A pass would only say that such a forecast is worth building. It would be a third forecast a day, which is the author's decision. No other hours or terms are tried.
