# How wide should the range be on each day?

*Study of 27 December 2026. [The plan](#the-plan) was committed before any score was computed and is unchanged. No running forecast, record or [2027 test](../forecasts/README.md) was touched. Shortened and given two figures on 31 December 2026; no result was changed.*

**No rule for a wider or narrower range passed, and nothing changes.** The ranges of the forecast made at 10:00 did not need repair. Narrower ranges for the next hours of the 06:00 forecast gain 1.7%, but not in spring, so they fail the rule fixed beforehand.

<img src="images/range_width.svg" width="820" alt="Chart. Only one rule gained, and not in spring. How much lower the range loss was on days of 2013 to 2019 with each rule for the width of the range. None passed. In brackets: 98.75% intervals. Forecast of 10:00 for tomorrow: Wider on busy days, a very small loss: −0.02% (−0.03 to −0.00). Wider when weather forecasts disagree: 0.05% (−0.03 to 0.13). Width after recent misses: 0.02% (−0.04 to 0.08). Forecast of 06:00, narrower: All hours: 1.70% (1.26 to 2.16). June to August: 2.57% (1.91 to 3.32). March to May, here it fails: −0.14% (−0.98 to 0.81).">

- **The forecast** is Gridcast's [main one](load_model.md), made at 10:00 for each hour of the next day in New York City. *Range loss* and other words are explained [here](words.md).
- **Busy days** are measured by $B$, the demand expected against the year before. A $B$ of 1.40 or more corresponds to 9,000 MW or more in 2024 to 2026.

## What follows

- **Leave the widths of 10:00 alone.** Three rules and two variants found nothing to gain on seven years of forecasts.
- **For very hot days the lead is the middle.** In 2026 the forecast took over NYISO's error of those days. One year with 13 such days cannot say whether that error can be seen coming.
- **Narrower ranges at 06:00** failed twice, on two separate sets of years: 1.4 to 1.7% over all hours, nothing in spring. "Narrow except in spring" would be a rule chosen after seeing both results, so only new days could test it.

## Results

### Were the ranges too narrow on busy days?

<img src="images/range_width_busy.svg" width="820" alt="Chart. In 2026 the forecast was too high, not too narrow. Share of hours outside the 90% range on the busiest days. About 5% should lie on each side. 2010 to 2019: 124 days: Less used than the range: 5.1%. More used than the range: 3.6%. 2025: 18 days: Less used than the range: 3.7%. More used than the range: 5.3%. 2026: 13 days: Less used than the range: 23.4%. More used than the range: 2.2%.">

Not in general. On the 124 busiest days of 2010 to 2019 the 90% range of forecasts made again held 91.3% of hours.

- **Over ten years** the share outside is 8.7% (95% interval 5.9 to 11.5), against the 10% it should be.
- **2026 is a wrong middle, not a narrow range.** The range held 74.4% of hours, and load left it almost only downwards. NYISO's forecast, which Gridcast starts from, was 2.0% too high on those days, after two years in which it was too low. The simple rule that corrects NYISO's forecast held 76.0%.
- **It is the worst of these 13 years,** but 2014 came close. A year has 6 to 18 such days in a few hot spells, so one bad spell moves its share a lot. In the other years when NYISO's forecast was too high on these days, load also left the range mostly downwards.

<details><summary>The busiest days of each year, 2010 to 2026</summary>

Days with $B$ of 1.40 or more, forecast of 10:00:

| Year | Days | Inside the 90% range | Below it | Above it | NYISO's forecast against load |
|---|---|---|---|---|---|
| 2010 | 15 | 93.1% | 0.0% | 6.9% | -1.7% |
| 2011 | 8 | 94.8% | 1.0% | 4.2% | -2.0% |
| 2012 | 12 | 82.6% | 10.8% | 6.6% | -0.9% |
| 2013 | 13 | 97.4% | 1.6% | 1.0% | -1.3% |
| 2014 | 6 | 77.8% | 17.4% | 4.9% | +1.3% |
| 2015 | 16 | 91.9% | 7.0% | 1.0% | +0.9% |
| 2016 | 18 | 91.4% | 5.8% | 2.8% | -0.1% |
| 2017 | 7 | 92.9% | 1.2% | 6.0% | -1.6% |
| 2018 | 16 | 96.6% | 0.0% | 3.4% | -2.2% |
| 2019 | 13 | 87.2% | 10.9% | 1.9% | +0.8% |
| **2010 to 2019, made again** | **124** | **91.3%** | **5.1%** | **3.6%** | |
| 2024, frozen forecast | 16 | 90.4% | 3.6% | 6.0% | -1.4% |
| 2025, frozen forecast | 18 | 91.0% | 3.7% | 5.3% | -1.5% |
| 2026, frozen forecast | 13 | 74.4% | 23.4% | 2.2% | +2.0% |

</details>

### The four rules, 2013 to 2019

Cut in range loss, with 98.75% intervals:

| Rule | All hours | June to August | $B$ of 1.40 or more | Passes |
|---|---|---|---|---|
| 1. Wider on busy days | -0.02% (-0.03 to -0.00) | -0.03% (-0.07 to 0.00) | -0.16% (-0.34 to -0.01) | No: no fault to repair, and no gain |
| 2. Wider when bulletins disagree | 0.05% (-0.03 to 0.13) | 0.08% (-0.08 to 0.25) | -0.14% (-0.42 to 0.20) | No |
| 3. Recent misses | 0.02% (-0.04 to 0.08) | 0.06% (-0.04 to 0.15) | 0.04% (-0.18 to 0.32) | No |
| 4. 06:00, by hours ahead | **1.70% (1.26 to 2.16)** | 2.57% (1.91 to 3.32) | 2.71% (0.51 to 5.31) | No: -0.14% in March to May |

- **Rules 1 to 3** have next to nothing to work with. Before any change the ranges of 10:00 held 52, 82 and 92% of hours where 50, 80 and 90% were claimed.
- **Rule 2 agrees with [another study](hot_days_weather.md)** of the same day, on a simpler base forecast and with another measure of disagreement: 0.3% (-0.2 to 0.7) in the summers of 2009 to 2019.
- **No rule passed,** so none was tried on 2024 to 2026.

### Narrower ranges at 06:00

- **Spring fails.** In March to May the cut is -0.14% (-0.98 to 0.81), and above zero in two of seven years.
- **Over all hours the gain is there in each of the seven years,** from 1.0% to 2.0%.
- **The factors** were 0.72 at 06:00 and 0.93 from 14:00 on at first, and 0.65 and 0.91 at the end. The [earlier study](narrow_ranges.md) found 0.60 and 0.90 on recent years.
- **The term for busy days does nothing.** Without it the cut is 1.72% over all hours and 2.75% on the busiest days.
- **On the busiest days the two studies differ.** The earlier one found -0.5% (-1.8 to 1.4) in 2025 and 2026. A likely reason is that 14 of its 32 days are from 2026, when the middle was too high: then a narrower range costs more.

<details><summary>Rule 4 by season, period and demand</summary>

The last two columns give the percentage of hours inside the 50%, 80% and 90% ranges.

| Case | Days | Cut | Inside, before | Inside, with rule 4 |
|---|---|---|---|---|
| All hours | 2,556 | 1.70% (1.26 to 2.16) | 57.7 / 86.8 / 94.4 | 50.4 / 81.0 / 90.9 |
| 2013 to 2016 | 1,461 | 1.52% (0.93 to 2.12) | 56.2 / 86.3 / 94.2 | 49.4 / 80.5 / 90.8 |
| 2017 to 2019 | 1,095 | 1.94% (1.26 to 2.64) | 59.6 / 87.5 / 94.6 | 51.8 / 81.6 / 91.1 |
| December to February | 631 | 1.31% (0.53 to 2.13) | 56.9 / 86.7 / 94.7 | 49.9 / 80.7 / 91.1 |
| **March to May** | 644 | **-0.14% (-0.98 to 0.81)** | 51.7 / 83.0 / 91.6 | 44.9 / 76.3 / 87.4 |
| June to August | 644 | 2.57% (1.91 to 3.32) | 61.5 / 88.4 / 95.4 | 53.9 / 83.4 / 92.4 |
| September to November | 637 | 2.09% (1.23 to 2.90) | 60.5 / 89.2 / 95.7 | 53.0 / 83.5 / 92.7 |
| $B$ below 1.10 | 2,007 | 1.27% (0.80 to 1.75) | 56.8 / 86.5 / 94.2 | 49.7 / 80.5 / 90.6 |
| 1.10 to 1.25 | 282 | 2.85% (1.87 to 3.89) | 63.0 / 89.5 / 95.3 | 56.1 / 84.8 / 92.9 |
| 1.25 to 1.40 | 178 | 1.74% (0.49 to 3.16) | 57.2 / 85.9 / 94.5 | 49.4 / 80.6 / 90.8 |
| 1.40 or more | 89 | 2.71% (0.51 to 5.31) | 60.9 / 88.1 / 95.9 | 51.6 / 80.4 / 91.6 |

</details>

### The range of the day's peak

The peak's range can be read off the hour with the highest middle. A separate one is not worth building. What is judged is the day's highest hourly load, 2,555 days, with 95% intervals:

| Way | Range loss | Cut against the first | Inside 50 / 80 / 90% | Inside 90%, $B$ of 1.40 or more |
|---|---|---|---|---|
| The range of the hour with the highest middle | 41.0 MW | | 52.7 / 82.5 / 91.6 | 94.4% |
| The highest value of each level, moved | 40.9 MW | 0.3% (-0.4 to 1.0) | 51.8 / 82.9 / 92.1 | 95.5% |
| Past misses of the peak itself | 40.8 MW | 0.5% (-0.2 to 1.1) | 49.9 / 80.0 / 90.1 | 94.4% |

### Also reported

- Rule 1 with its own factor for each side: -0.12% (-0.22 to -0.02) over all hours and -1.16% (-2.53 to 0.04) on the busiest days.
- One factor for all days at 10:00: 0.03% (-0.02 to 0.08).

## Limits

- **Few very hot days:** 89 in the test years, in 39 spells.
- **The intervals are a little too narrow,** because neighbouring weeks resemble each other. Drawing whole months, rule 4 over all hours gets 1.15 to 2.22% instead of 1.26 to 2.16%. Drawing whole years, the share outside the 90% range on very hot days gets 4.3 to 13.6% instead of 4.4 to 11.9%. No verdict changes.
- **The forecasts made again are a stand-in.** Their ranges behave like the live ones: 91.4% of all hours inside the 90% range, against 91.0% in 2024 to 2026. But they beat the simple rule by more: 12.1% against 5.9% over all hours, and 5.4% (2.9 to 7.9) against -1.1% (-4.3 to 1.9) on the busiest days. So they say little about how good the middle is today.
- **The forecast of 06:00** was made without its newer weather bulletins, with weights learned from 2024 to 2026.
- **NYISO's files of May to December 2019** carry a later date, and are taken as published in time. A few load forecasts with a late stamp were replaced by those of the day before.
- **The plan's first paragraph** speaks of ranges that are too narrow on busy days. That was the reading of two years, and it did not hold.
- **The share in point 4 of rule 1** was met only because the rule narrowed ranges that were slightly too wide. It says nothing in the rule's favour.
- **These years are used up for ranges:** four rules, two variants and three ways to give the peak's range.

## How it was checked

An independent check with its own code gave the same numbers and confirmed that the fault of 2026 lies in the middle. It rebuilt six days by hand from the raw files, refitted three months, and found no use of information from after the hour of the forecast. A figure for how unlikely 2026 was has been removed on its advice: five hot spells are too few for one.

The table by year for 2024 to 2026, the simple rule's shares, rule 4 without its term and the comparison with whole months were computed after the results (`after` below). They describe and decide nothing. The figures for whole years and for all hours in 2024 to 2026 come from the independent check and are not in the saved results.

## Reproduce

```powershell
.venv\Scripts\python scripts/older_years.py download    # 190 MB into data/research
.venv\Scripts\python scripts/older_years.py inputs
.venv\Scripts\python scripts/older_years.py forecasts   # about six minutes
.venv\Scripts\python scripts/range_width.py test       # about ten minutes, writes data/audit/range_width.json
.venv\Scripts\python scripts/range_width.py after      # needs load_check.py for 2024 to 2026 as well
.venv\Scripts\python -m pytest tests/test_range_width.py -q
```

## The plan

**The question.** On days of 9,000 MW or more, load leaves Gridcast's 90% range more often than the 10% it should: 25% of hours at 10:00 in 2026 ([14 days](load_model.md#when-to-trust-it)), and 13% at 06:00 in 2025 and 2026. On other days the ranges of 06:00 are too wide. [Narrowing them all](narrow_ranges.md) therefore failed.
Can a width that depends on what is known in advance hold what it claims on busy days, without harm elsewhere?

**Why older years.** 2025 and 2026 have been used often, and hold 32 such days. So [`older_years.py`](../scripts/older_years.py) makes the forecast of 10:00 again for 2010 to 2019 from what was public then. The three frozen models are used unchanged and refitted every month on the three years before it. Three things differ from the live forecast:

- The weather bulletin is the National Weather Service's GFS one of 00 UTC, because the blend of models used today did not exist.
- There is no rooftop-solar forecast.
- 28 October to 30 November 2012 is left out, because Hurricane Sandy cut the power.

These years were used here before only for [holidays](next_load_model.md) and [school days](school_days.md), never for a range or for these models. The forecasts were being made while this plan was written. No miss had been looked at.

- **2010 to 2012** are for a first fit and for finding mistakes in the code. If they change this plan, the change is dated here before the next step.
- **2013 to 2019** are the test. They are scored once.

**Busy days.** Load has moved since then, so a day is measured against its own time. $B$ is NYISO's highest forecast for the day divided by the mean of the highest forecasts of the 365 days before. In 2024 to 2026, $B$ of 1.10, 1.25 and 1.40 cuts off as many days as 7,000, 8,000 and 9,000 MW. The test years hold 178 days with $B$ from 1.25 to 1.40 and
89 above, in 77 and 39 separate spells.

### Four rules

Each multiplies the distance of all seven levels from the middle by a factor $s$. The middle stays.

| | Forecast | Factor $s$ | What it asks |
|---|---|---|---|
| 1 | 10:00 | $1 + c\,b$ with $b=(B-1.25)/0.15$ held in 0 to 2 | Wider on busy days, nothing else changed |
| 2 | 10:00 | $1 + c\,w\,(d/\bar d-1)$ | Wider when two weather forecasts disagree on a warm day |
| 3 | 10:00 | $1 + c\,\log(r_{28}/r_{365})$ | Wider after a month in which the ranges were too narrow, and narrower after the opposite |
| 4 | 06:00 | $s_0+(s_1-s_0)\min(k/8,1)+c\,b$ | The earlier narrowing by hours ahead $k$, with a term for busy days |

- **Rule 2:** $d$ is how far the GFS and NAM bulletins of 00 UTC differ in the day's mean of temperature and wet bulb, less their mean difference over the 21 days before, in absolute value. $\bar d$ is its mean over the 365 days before, $w$ is 0 at 15 °C and 1 from 21 °C, and $d/\bar d-1$ is held at 2 or less. Without a bulletin $s=1$.
- **Rule 3:** $r_n$ is the mean absolute miss in quarters of the 90% range, over the last $n$ days known at 10:00 (to two days before), with at least half of the 28 days and 60 of the 365. The logarithm is held within 1.
- **Rule 4** needs a forecast of 06:00 for the old years. It is the forecast of 10:00 moved by the terms for today's load of the [evening](evening_forecast.md) and [same-day](today_forecast.md) forecasts, with their published weights and without their newer bulletins. It covers the hours from 06:00.
- **The fit.** Every month, the numbers with the lowest summed range loss in MW on the days from January 2010 to two days before the month. $c$ lies in -0.5 to 1, $s_0$ and $s_1$ in 0.4 to 1.2, and $s$ always in 0.3 to 3. In rules 1 to 3 the fitted $c$ is multiplied by $N/(N+N_0)$, where $N$ is the sum over those days of the squared term and $N_0$ its value at the end of 2012. So it
  counts half at first. In rule 4 all three numbers are taken as fitted, because holding $c$ back would narrow the busy days, which is the known fault.

### What counts as better

Range loss against the same forecast with $s=1$, on 2013 to 2019. The ten cases are 2013 to 2016, 2017 to 2019, the four seasons and four levels of $B$ (cut at 1.10, 1.25 and 1.40). Intervals come from whole weeks drawn 4,000 times. There are four rules, so each interval is at 98.75%.

**Rules 2, 3 and 4** pass by the rule of the [earlier screens](all_cases.md#what-counts-as-better-in-all-cases): the cut is above zero in each of the ten cases, and its interval lies above zero over all hours and in June to August.

**Rule 1** changes nothing on nine days in ten, so that rule cannot be applied to it: a case without a busy day would have a cut of exactly zero. It passes if all four hold:

1. *There is a fault to repair:* with $s=1$ the interval of the share of hours outside the 90% range, on days with $B$ of 1.40 or more, lies above 10%.
2. The cut is above zero on those days, over all hours and in June to August.
3. It is above -0.2% in each of the ten cases. That is what a width wrong by about 7% costs.
4. With the rule, the share outside is nearer to 10% on days with $B$ of 1.25 or more, and on those of 1.40 or more.

**Then the years of today.** A rule that passes is applied with its numbers from 2010 to 2019, unchanged, to 2024 to November 2026. If it is worse there over all hours or on days of 9,000 MW or more, it is not recommended. This can only speak against a rule: those years suggested the question, and the weights in rule 4's forecast come from them.

**How much can be seen.** Little on the busiest days. The loss is flat near the right width: for normal misses a range at 0.9 of its right width costs 0.5%, at 0.8 it costs 2.0% and at 0.7 it costs 4.8%. If the 90% range really holds 86% of hours on those 89 days, condition 1 is met in about one case in four. At 82% it is seven in ten, and at 75% nearly always.
Those are rough figures, simulated from the misses of 2024 to 2026.

### Also reported, deciding nothing

- The share of hours below the 5% level and above the 95% level by level of $B$ and by year. If load leaves the range on one side only, the middle is wrong and not the width.
- Rule 1 with its own factor for each side, and one factor for all days.
- **The range of the day's peak.** What is judged is the day's highest hourly load. Three ways to give its range: (a) the seven levels of the hour with the highest middle; (b) the highest value of each level over the day, moved by the median past miss of the highest middle, in widths of the 90% range; (c) the highest middle plus the seven quantiles of such past misses. All are scored by range loss, one value a day, and by the share of days inside.

No other rule is tried on these years.
