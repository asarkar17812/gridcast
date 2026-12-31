# Is a forecast updated at noon better?

*Plan and results of 28 December 2026. [The plan](#the-plan) was committed before any forecast of 2005 to 2008 was made at noon, at 06:00 or in the evening, and is unchanged but for one rounded number, marked there. Exploratory where it uses 2025 and 2026, which had been looked at many times. Shortened and given a figure on 31 December 2026; no result was changed.*

*Added on 28 December 2026, after the results: a noon forecast was built from this to run every day from the end of December 2026, with numbers learnt again, a stricter check on readings, and [a rule and a record of its own](noon_2027.md). The text below is as it was.* *31 December 2026: shortened since, as the first line says.*

**The answer:** yes, for the hours from 13:00 to 23:00. On 2005 to 2008, years held back for this test, a forecast made at noon had a range loss 23.1% (20.3 to 25.9) lower than the one made at 06:00.

<img src="images/noon_forecast.svg" width="820" alt="Chart. At noon the rest of the day can be forecast better. How much lower the range loss of a forecast made at noon was, over the hours from 13:00 to 23:00. In brackets: 95% intervals. 2005 to 2008, held back for this test: Against the forecast of 06:00, first question: passed: 23.1% (20.3 to 25.9). Against NYISO's, updated at noon, second question: passed: 16.5% (14.5 to 18.6). Against the strongest simple rule, built afterwards by a checker: 9.1% (7.4 to 11.0). The same, June to August: 3.8% (0.8 to 6.8). 2025 and 2026, seen many times: Against the forecast of 06:00: 13.4% (9.8 to 16.8). The same, 5% of days forecast highest: 11.0% (−0.9 to 20.6).">

[Range loss and the other words](words.md) are explained on another page.

- **It knows more:** the electricity used this morning. A simple rule that knows the same does worse. Against the strongest one that an independent check could build, 9.1% (7.4 to 11.0) of the lead is left, and in summer little.
- **On the forecasts of 2025 and 2026 the gain is smaller,** 13.4% (9.8 to 16.8).
- **It leans on one meter reading,** that of 10:00. A single bad value would do more harm than the update does good, so a daily run needs [a check on it](#bad-meter-readings).

## Results

### The two questions, 8 February 2005 to 2008

1,423 days. Cut in range loss over 13:00 to 23:00, all numbers learnt from 2011 to 2019:

| | A. Against 06:00 | B. Against NYISO's forecast updated at noon |
|---|---|---|
| **All days** | **23.1% (20.3 to 25.9)** | **16.5% (14.5 to 18.6)** |
| Statistic (2.242 asked) | 9.3 | 10.2 |
| December to February | 26.2% (18.8 to 32.5) | 21.1% (16.6 to 25.8) |
| March to May | 21.6% (16.6 to 26.2) | 15.1% (11.4 to 18.7) |
| June to August | 24.2% (20.1 to 28.5) | 13.9% (11.2 to 16.8) |
| September to November | 20.0% (14.6 to 25.3) | 19.1% (14.2 to 24.4) |
| 5% of days forecast highest | 22.7% (13.0 to 31.3) | 8.2% (2.4 to 14.5) |
| 13:00 to 15:00 | 41.2% (38.3 to 44.1) | 19.5% (16.1 to 22.7) |
| 16:00 to 19:00 | 21.4% (18.3 to 24.6) | 16.4% (13.9 to 19.0) |
| 20:00 to 23:00 | 10.9% (8.3 to 13.5) | 15.1% (13.0 to 17.3) |
| Mean error, MW | 141 → 110 | 127 → 110 |
| **Passes** | **Yes** | **Yes** |

- **Each year gains,** by 21.5 to 26.0% against 06:00 and by 16.0 to 17.1% against NYISO's updated forecast.
- **It is no gain every day.** On 19% of days the noon forecast did worse than that of 06:00.
- **The narrower ranges fit:** 90.0% of hours lie inside the 90% range. They bring 7.4% of range loss by themselves.
- **The simple rule of the same-day forecast,** NYISO's forecast plus its mean miss of today, stays 33.1% (30.8 to 35.4) behind.

### 2025 and January to November 2026

The same numbers, on top of the forecast of 06:00 as it runs now, with its weather news. 699 days that had been looked at many times, so this confirms nothing.

| | Against 06:00 | Against NYISO's forecast updated at noon |
|---|---|---|
| All days | 13.4% (9.8 to 16.8) | 9.7% (7.3 to 12.2) |
| June to August | 16.2% (11.0 to 21.6) | 5.9% (2.1 to 9.5) |
| 99 days with a weather warning sent before 06:00 | 14.5% (6.0 to 22.4) | 7.4% (0.8 to 13.1) |
| 5% of days forecast highest | 11.0% (-0.9 to 20.6) | 7.8% (1.6 to 13.3) |
| Mean error, MW | 107 → 93 | 102 → 93 |

- **On days with a warning** the mean error falls from 184 to 154 MW.
- **Its ranges are too narrow here:** 86.6% of hours lie inside the 90% range. A daily run should learn its numbers from recent years as well.

### What an independent check found

A second program, written from the plan and, where the plan is silent, with the settings of the scripts, gave the same cuts and statistics. No forecast changed when load from 11:00 on was replaced by random numbers. Three points came out of it, all after the judging.

#### Stronger rivals

NYISO's forecast in question B gets the same noon step, but not all the steps that Gridcast's forecast has behind it. Gridcast's lead in range loss over rules that get more of them, 2005 to 2008:

| Updated at noon | All days | June to August |
|---|---|---|
| NYISO's forecast, as planned | 16.5% (14.5 to 18.6) | 13.9% |
| The stronger simple rule | 13.4% (11.2 to 15.9) | 8.1% |
| The stronger simple rule, with an evening and a morning step too | 10.0% (8.2 to 12.0) | 5.0% |
| The same on NYISO's newest forecast by noon (the reviewer's own program) | 9.1% (7.4 to 11.0) | 3.8% (0.8 to 6.8) |

Question B would pass against each of them. The last is the fairest measure of what Gridcast adds at noon, and in summer it is thin.

#### Bad meter readings

The share of 10:00 is large, so its errors are too. Each fault below is put into every day of 2005 to 2008. Range loss in MW, with 42.3 for the forecast of 06:00:

| Fault | As judged | With a check |
|---|---|---|
| None | 32.5 | 32.5 |
| 09:00 missing | 32.5 | 33.0 |
| 10:00 missing | 36.4 | 36.4 |
| 09:00 and 10:00 missing | 39.5 | 39.5 |
| 09:00 reads 5% too high | 56.4 | 38.7 |
| 10:00 reads 5% too high | 124.1 | 45.5 |
| 10:00 repeats 09:00 | 79.3 | 52.4 |
| 09:00 reads zero | 94.5 | 35.4 |
| 10:00 reads zero | 189.4 | 39.0 |

- **The check takes most of the harm away, not all.** With a reading of 10:00 that is 5% too high, or repeats 09:00, the noon forecast is still worse than that of 06:00 on average.
- **It costs nothing on good days,** and acts on 0.4% of them.
- **Its form was worked out on these same years,** so the table shows how it behaves and proves nothing.

<details><summary>How the check works</summary>

If the miss jumps by more than 1.2 quarters of the range between 09:00 and 10:00, the one of the two that is further from the median of 06:00 to 08:00 counts as missing. If 09:00 is missing already, 10:00 may differ from 08:00 by 1.9. On 2012 to 2019, 999 days in 1,000 had smaller jumps.

</details>

#### Weeks are alike

For question A a factor of 1.2 to 1.5 fits better than the plan's 1.3. Even with 1.5 its statistic is 8.

### If it were to run every day

*Added on 28 December 2026:* all four points are part of [the forecast that was built](noon_2027.md).

- It needs no new data and seconds of computing: the forecast of 06:00 and this morning's load.
- It needs the check above. A 10:00 value equal to that of 09:00 should count as missing too, and with no load after 05:00 it should save nothing.
- Its numbers should be learnt again with 2024 to 2026 included.
- It would be a fourth forecast with a record and a rule of its own. The other three and their tests would stay as they are.

### Limits

- Load for an hour is taken as known two hours after the hour starts. NYISO's first values can differ from the archived ones used here. That was not measured.
- Stuck readings were removed with hindsight. In the years judged this touched no value of 09:00 or 10:00.
- For 2005 to 2008 both forecasts know load alone. Newer weather would help the forecast of 06:00 a little, as in 2025 and 2026.
- The stronger rivals and the check on readings were tried on years already judged.

## How to make this again

After `scripts/old_years.py download` and `build`, `scripts/structure.py fit 2011-01 2019-12`, and `scripts/first_years.py download`, `inputs` and `forecasts`: `python scripts/noon.py develop`, then `judge`, `checked` and `recent`. Results are in [data/audit/noon.json](../data/audit/noon.json). The last row of the [stronger rivals](#stronger-rivals) is not in it: it comes from the reviewer's own program.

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
| 16:00 | 0.02 | -0.10 | 0.21 | -0.62 | 1.17 | 0.65 |
| 17:00 | 0.02 | -0.10 | 0.14 | -0.46 | 1.01 | 0.70 |
| 18:00 | 0.03 | -0.09 | 0.06 | -0.40 | 0.95 | 0.70 |
| 19:00 | 0.01 | -0.09 | 0.09 | -0.42 | 0.91 | 0.70 |
| 20:00 | 0.00 | -0.07 | 0.07 | -0.43 | 0.89 | 0.75 |
| 21:00 | 0.00 | -0.03 | -0.01 | -0.35 | 0.83 | 0.80 |
| 22:00 | 0.00 | 0.02 | -0.11 | -0.23 | 0.73 | 0.80 |
| 23:00 | 0.02 | 0.08 | -0.20 | -0.15 | 0.64 | 0.85 |

*Corrected on 28 December 2026 after the check: the first number of 16:00 is 0.015, which the plan had rounded to 0.01.*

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
