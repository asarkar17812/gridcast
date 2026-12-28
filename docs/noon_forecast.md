# Is a forecast updated at noon better?

*Plan of 28 December 2026, committed before any forecast of 2005 to 2008 was made at noon, at 06:00 or in the evening. Exploratory where it uses 2025 and 2026, which have been looked at many times. The frozen model, its [2027 test](../forecasts/README.md), the record and the forecasts that run every day are not touched.*

*Range loss* is the score of the whole forecast range, and lower is better. Brackets hold 95% intervals from resampled weeks.

## The plan

**Why.** The [study of heavy weather](heavy_weather.md#how-often-to-look-again) found that a forecast made at noon beat the one of 06:00 by 15 to 19% for the hours left. Nearly all of that came from newer load, not from newer weather. No forecast runs at noon today. That study did not ask whether a simple rule made at noon does as well.

**What is judged.** A forecast made at 12:00 New York time for the hours of today from 13:00 to 23:00. An hour counts only if it begins after the forecast is saved, which takes some minutes, so 12:00 is left out.

### The noon forecast

It takes the forecast of 06:00 as saved and moves it by that forecast's own misses of this morning. For each hour from 12:00 and all seven levels $q$, with $w$ the width of the 90% range:

$$q_{\text{noon}} = m + c\,(q - m) + \tfrac{w}{4}\,u, \qquad u = a_0 + a_1 z_1 + a_2 z_2 + a_3 z_3 + a_4 z_4$$

- $m$ is the middle of the forecast of 06:00, and $u$ is held between -3 and 3.
- A miss is NYISO's hourly load less that middle (before 06:00, less the middle of the evening forecast), in quarters of the range and held within 3. Load for an hour counts as known two hours after the hour starts, so at noon the hours up to 10:00.
- $z_1$ is the mean miss of 00:00 to 05:00, $z_2$ that of 06:00 to 08:00, $z_3$ the miss of 09:00 and $z_4$ that of 10:00. A missing hour takes the miss of the hour before.
- $a$ and $c$ have their own value for each hour of the day. $c$ narrows the range.
- No newer weather: the other study found that it adds little, and without it the noon forecast needs nothing that is not at hand already.

The numbers, fitted once on 2012 to 2019 and not changed for the years judged:

| Hour | $a_0$ | 00:00 to 05:00 | 06:00 to 08:00 | 09:00 | 10:00 | $c$ |
|---|---|---|---|---|---|---|
| 13:00 | 0.02 | -0.03 | 0.13 | -0.70 | 1.43 | 0.45 |
| 14:00 | 0.02 | -0.04 | 0.15 | -0.73 | 1.39 | 0.55 |
| 15:00 | 0.02 | -0.08 | 0.21 | -0.72 | 1.30 | 0.60 |
| 16:00 | 0.01 | -0.10 | 0.21 | -0.62 | 1.17 | 0.65 |
| 17:00 | 0.02 | -0.10 | 0.14 | -0.46 | 1.01 | 0.70 |
| 18:00 | 0.03 | -0.09 | 0.06 | -0.40 | 0.95 | 0.70 |
| 19:00 | 0.01 | -0.09 | 0.09 | -0.42 | 0.91 | 0.70 |
| 20:00 | 0.00 | -0.07 | 0.07 | -0.43 | 0.89 | 0.75 |
| 21:00 | 0.00 | -0.03 | -0.01 | -0.35 | 0.83 | 0.80 |
| 22:00 | 0.00 | 0.02 | -0.11 | -0.23 | 0.73 | 0.80 |
| 23:00 | 0.02 | 0.08 | -0.20 | -0.15 | 0.64 | 0.85 |

In words: the last miss counts most, and more if it has grown since the hour before.

### How it was chosen

On 2012 to 2019, refitted every month on the days before it, with 2011 to learn from as well. Range loss and mean error of 13:00 to 23:00 in MW:

| Made at | Forecast | Range loss | Mean error |
|---|---|---|---|
| Noon | Gridcast, a share for every known hour | 29.96 | 101 |
| **Noon** | **Gridcast, the four numbers above** | **29.97** | **101** |
| Noon | Gridcast, the last hour alone | 30.56 | 103 |
| Noon | Gridcast, the four numbers, ranges as they were | 31.99 | 101 |
| Noon | NYISO's forecast, a share for every known hour | 34.77 | 112 |
| **Noon** | **NYISO's forecast, the same four numbers of its own misses** | **34.86** | **112** |
| Noon | NYISO's forecast plus its miss of 10:00, narrowed ranges | 37.05 | 121 |
| **06:00** | **Gridcast, from load alone** | **38.42** | **130** |
| 21:00 the evening before | Gridcast, from load alone | 39.64 | 134 |
| Noon | NYISO's forecast plus its mean miss of today | 40.49 | 134 |

So noon beat 06:00 by 22.0% (20.1 to 23.9), and NYISO's forecast brought up to date in the same way by 14.0% (12.1 to 16.2). These years chose the forecast, so this confirms nothing.

### The two questions

- **A. Is the noon forecast better than the one of 06:00** for the same hours? Both know load alone: no newer weather bulletins are kept for the years judged.
- **B. Is it better than NYISO's forecast brought up to date at noon?** That forecast gets the same treatment: four numbers of its own misses, shares and range factors of its own fitted on the same years, and the ranges of the stronger simple rule. It is far stronger than the simple rule of the [same-day forecast](today_forecast.md), which adds the mean miss of today. That one is shown beside it.

### The years

**8 February 2005 to 31 December 2008,** 1,423 days. The city has a load of its own from 31 January 2005, and the forecast needs a week before it. The forecast of 10:00 was [made and scored](extreme_days.md) for these years. No forecast of a later hour ever was. They are judged once. The evening forecast, the one of 06:00, the noon forecast and NYISO's updated forecast all run with numbers from 2011 to 2019.

2021 and 2022 stay closed.

### The rule

A question passes if

- the cut in range loss over 13:00 to 23:00 is at least 5%,
- its statistic is at least 2.242, which is the mean weekly saving over its standard error, widened by 1.3 because weeks are alike. This shares a 2.5% chance of a false pass between the two questions,
- and none of the four seasons gets worse.

A noon forecast is recommended only if both pass. Whether it runs every day is its author's decision.

Shown beside them and deciding nothing: years, hours ahead, the 5% of days forecast highest, the simple rule, the evening forecast, and the share of hours inside the 90% range. Afterwards the same numbers are tried on 2025 and January to November 2026, on top of the forecast of 06:00 as it runs now with its weather news.

## How to make this again

After `scripts/old_years.py download` and `build`, `scripts/structure.py fit 2011-01 2019-12`, and `scripts/first_years.py download`, `inputs` and `forecasts`: `python scripts/noon.py develop`, then `judge` and `recent`. Results are in [data/audit/noon.json](../data/audit/noon.json).
