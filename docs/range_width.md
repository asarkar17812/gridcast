# How wide should the range be on each day?

*Plan of 27 December 2026, committed before any score was computed. The frozen forecast, its [2027 test](../forecasts/README.md), the two later forecasts and their records are not touched. The [usual words](all_cases.md#words-used-here) are explained on another page.*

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

## Reproduce

```powershell
.venv\Scripts\python scripts/older_years.py download    # 190 MB into data/research
.venv\Scripts\python scripts/older_years.py inputs
.venv\Scripts\python scripts/older_years.py forecasts   # about six minutes
```
