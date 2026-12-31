# Evening forecast: each hour of today's load by itself?

*Plan and results of 27 December 2026. [The plan](#the-plan) was committed before any result and is unchanged. Exploratory: 2025 and January to November 2026 had been looked at many times. Shortened and given a figure on 31 December 2026; no result was changed.*

**The answer:** yes. When each known hour of today's electricity use gets a weight of its own, the evening forecast has a range loss 5.2% (3.3 to 7.0) lower than before. For the same-day forecast, which starts from it, no gain is established.

<img src="images/evening_hourly.svg" width="820" alt="Chart. Better at 21:00, not established at 06:00. How much lower the range loss was than with one weight for the whole day. 2025 and January to November 2026, seen many times. In brackets: 95% intervals. Evening forecast, 21:00: All hours: 5.2% (3.3 to 7.0). June to August: 7.9% (5.3 to 10.4). March to May: 2.0% (−1.7 to 5.7). September to November: 0.5% (−2.6 to 3.8). Same-day forecast, 06:00: All hours: 1.1% (−0.04 to 2.1). September to November: −1.9% (−4.2 to 0.1).">

[Range loss and the other terms](words.md) are explained on another page.

**The question.** At 21:00 the evening forecast corrects the forecast of 10:00 by today's misses. Until this study it used one weight, on their mean. [Another study](structure.md) had given each known hour its own weight. That cut the range loss by 3.5% (2.4 to 4.5) on 2015 to 2019, years the model had never seen, and by 5.4% (3.6 to 7.2) on 2025 and 2026. But neither side of that comparison had the [bulletin of 19:00](fresher_bulletin.md), which the evening forecast uses now. This page runs the proposal once more, unchanged, with that bulletin. "Today's" forecasts are here those that ran before the change.

**What followed:** the change was made [the same day](#what-followed).

## Results

2025 and January to November 2026.

<details><summary>Case by case: years, seasons and levels of load, for both forecasts</summary>

Cut in range loss, with 95% intervals:

| Case | Hours | New evening forecast, against today's | Hours from 06:00 | Same-day forecast on top of it, against today's |
|---|---|---|---|---|
| **All hours** | 16,765 | **5.2% (3.3 to 7.0)** | 12,577 | 1.1% (-0.04 to 2.1) |
| 2025 | 8,749 | 5.9% (3.2 to 8.6) | 6,565 | 0.8% (-0.8 to 2.2) |
| 2026 | 8,016 | 4.5% (2.0 to 6.8) | 6,012 | 1.3% (-0.1 to 2.7) |
| December to February | 3,576 | 6.3% (2.6 to 10.1) | 2,682 | 2.0% (-0.2 to 4.3) |
| March to May | 4,403 | 2.0% (-1.7 to 5.7) | 3,307 | 0.1% (-2.6 to 2.6) |
| June to August | 4,416 | 7.9% (5.3 to 10.4) | 3,312 | 2.2% (0.8 to 3.7) |
| September to November | 4,370 | 0.5% (-2.6 to 3.8) | 3,276 | -1.9% (-4.2 to 0.1) |
| NYISO's forecast peak below 7,000 MW | 12,349 | 5.4% (3.0 to 8.0) | 9,265 | 0.5% (-0.9 to 1.8) |
| 7,000 to 8,000 MW | 2,448 | 2.8% (-1.9 to 6.7) | 1,836 | 1.9% (-0.9 to 3.9) |
| 8,000 to 9,000 MW | 1,200 | 5.2% (-2.8 to 11.4) | 900 | 0.4% (-2.0 to 2.8) |
| 9,000 MW or more | 768 | 8.5% (1.5 to 14.9) | 576 | 3.0% (-1.8 to 7.2) |

</details>

- **The evening forecast passes all three points of [the rule](#the-rule):** better in all ten cases, with the interval above zero over all hours and in June to August, and by more than 2%. Its range loss falls from 30.3 to 28.7 MW.
- **In four of the ten cases the gain is not established** by itself: spring, autumn and the two middle levels of load.
- **The same-day forecast does not suffer by the rule, but autumn is close.** Its cut there is -1.9% (-4.2 to 0.1). Over all hours its gain of 1.1% (-0.04 to 2.1) is not established.

### Shown, and deciding nothing

- **Against the evening forecast with its published weights,** which were fitted on these same years: 4.8% (2.9 to 6.6), and better in all ten cases.
- **Against the forecast of 10:00:** 11.0% (8.3 to 13.6), where today's evening forecast gains 6.1% (4.3 to 8.1). Against the simple rule made at 21:00: 14.1% (11.2 to 17.0).
- **It helps most soon after it is made:** 10.2% (6.2 to 14.0) from midnight to 06:00, 5.7% (3.1 to 8.1) in the morning, 3.3% (1.2 to 5.4) from 12:00 to 18:00, when load is highest, and 3.8% (1.9 to 5.8) after that.
- **The old years matter.** With gains that learn from 2024 on alone the cut is 4.1% (2.4 to 5.8), and spring is a little worse (-0.4%). So that version would not have passed.
- **With the hour of 19:00 missing** and its miss taken from 18:00, the new forecast still gains 4.2% (2.3 to 5.9) on today's forecast with every hour. Autumn is then a little worse (-0.8%).
- **The ranges become wider than needed.** The 90% range holds 91.4% of hours today and 93.2% with the new forecast.

### After an independent check

*Added on 27 December 2026, after the results. It decides nothing.*

A check with code of its own, which reused the project's code only to read the inputs and to build the opponents, got the same figures: 5.21% (3.36 to 6.98) for the evening forecast and 1.05% (-0.01 to 2.10) for the same-day forecast. It found no use of load from after 21:00: with all later load deleted, the forecast stayed the same.
With the misses of a week earlier in place of the known ones, or with days paired at random, no gain was left (-0.2 to -1.0%). The plan's text is as it was committed. It changed what is said about the same-day forecast:

- **The same-day comparison leaned towards the new side.** In 2024, which is only learnt from, today's evening forecast as screened is still the forecast of 10:00, while the new one is already moved by the gains. With the same start in 2024 on both sides the same-day forecast gains 0.6% (-0.6 to 1.7), in June to August
  1.5% (-0.0 to 3.2), and loses 1.5% in September to November (-3.7 to 0.5). Its rule still holds.
- **Against the same-day forecast with its published weights,** which were fitted on these same years, the new chain gains nothing: -0.3% (-1.6 to 0.9), and -2.2% (-4.6 to 0.0) in September to November.
- **So the same-day forecast is about as good as before, not better,** and probably a little worse in autumn. The gain is the evening forecast's.
- **All ten cases together are a close call.** Autumn's gain is 0.1 MW an hour, and in resampled weeks all ten cases came out better only 44 times in 100.
- **What could cost more when it runs.** One gain on the hour of 19:00 is as large as 0.68. By the check's figures, with the last two hours missing the cut is 2.6% and autumn is 1.5% worse; with three it is 1.5% (-0.5 to 3.5). With independent errors of 28 MW in every known hour it is 4.3%. The whole move can reach 4 quarters
  of the range, where it is at most 1 today.

### What followed

By the plan, the new evening forecast was proposed to the author, to run from 1 January 2027.

*Added on 27 December 2026, later:* the author said yes, and the evening forecast was [changed](evening_forecast.md#changed-again-on-27-december-2026) the same day, before any day counted. Its gains and weights were fitted once from all days to November 2026 (`scripts/evening_hourly.py fit`), and the same-day forecast's weights were
[fitted again](today_forecast.md#changed-again-on-27-december-2026) on top of it. With these fixed numbers, when both sides are fitted on the same years, the evening forecast's cut is 6.0% (4.1 to 7.9) and the same-day forecast's 1.6% (0.5 to 2.7), with -1.4% (-3.6 to 0.6) in September to November. These
flatter both sides and decide nothing. The model file moves every day from January 2024 to November 2026 as this page's script does, to 0.00 MW (`scripts/evening_hourly.py live`). The program that runs it differs in one rule, added after an independent check of it: with more than three of today's hours without a miss it uses no load, where this page carries the last miss on.
In these years that is one day, 7 May 2025.

## What this cannot show

- **How it does live.** The load here is NYISO's later version. At 21:00 the forecast sees the load as first published, and the gains lean on the last hours.
- **Anything new about 2025 and 2026.** These years have been looked at many times. The evidence from years not seen before is that of the [other study](structure.md), on 2015 to 2019.
- **That the old years are like today.** They are forecast by a stand-in for the model, with older weather bulletins.

## How to make this again

Before anything new was run, this computer gave the other study's published figure for 2025 and 2026 again: 5.4% (3.6 to 7.2), with the same losses to four decimals. The figures are in `data/audit/evening_hourly.json`: cuts and losses in MW, none of NYISO's values.

<details><summary>The commands</summary>

```
.venv\Scripts\python scripts/old_years.py download        # 200 MB into data/research
.venv\Scripts\python scripts/old_years.py build
.venv\Scripts\python scripts/structure.py fit 2011-01 2019-12
.venv\Scripts\python scripts/fresher_bulletin.py fetch     # the bulletins of 19:00 and 04:00
.venv\Scripts\python scripts/evening_hourly.py             # then: after
.venv\Scripts\python -m pytest tests/test_evening_hourly.py -q
```

</details>

## The plan

### One version

The settings are those of the other study, chosen there on 2011 to 2014. Nothing is tuned here.

- **What is known at 21:00** for day D: the misses of the forecast of 10:00 (the frozen average) in the hours 00:00 to 19:00 of the day before, in all 24 hours of the day before that, and the mean miss of each of the five days before. A miss is measured in quarters of the forecast's 90% range and held within 3.
- **A gain for each.** For every hour of day D a ridge regression, weighted by the range, gives an intercept and one gain for each known miss. The penalty is 100 times the mean weight, with the intercept free. It learns from 2011 to 2019, forecast by the other study's stand-in for the model, and from January 2024 on. It is
  fitted again every month, on days that ended at least two days before the month. The seven levels move together, by at most 3 quarters.
- **A missing hour takes the miss of the hour before,** in the order of the hours from 00:00 two days before to 19:00 the day before. With no earlier hour it counts as no miss. A day's mean is taken over the hours it has. This is the other study's repair, used here both when the gains learn and when they forecast.
- **The weather news stays as it is today:** the four terms that compare the bulletin of 19:00 with the one used at 10:00, on top of the forecast moved by the gains, with ridge weights fitted again every month and a move of at most 1 quarter.
- **The two load terms of today's evening forecast are left out,** since the gains take their place. The two weather corrections of 10:00 are added unchanged.

### Against

The evening forecast as it runs today: forecast E of the [fresher-bulletin study](fresher_bulletin.md), with its weights fitted again every month. Both sides see the same bulletins and the same load.

### The rule

The new evening forecast passes if all three hold on 2025 and January to November 2026:

1. Its range loss is lower in all ten cases: both years, the four seasons and the four levels of NYISO's forecast peak.
2. The 95% interval of the cut is above zero over all hours and in June to August.
3. The cut over all hours is at least 2%.

### The same-day forecast must not suffer

The same-day forecast starts from the evening forecast, so a change there reaches it. It is run as it is today, with its own terms and the bulletin of 04:00 and with weights fitted again every month, once on top of the new evening forecast and once on top of today's. On the hours from 06:00:

- the cut over all hours and the cut in June to August must be above zero, and
- in none of the ten cases may the interval lie wholly below zero.

### What follows

- **Both hold:** the new evening forecast is proposed to the author, to run from the evening forecast's first day that counts, 1 January 2027. Before that its gains and weights are fitted once from all days to November 2026, the same-day forecast's weights are fitted again on top of it, the work is checked independently, and both pages
  get a dated section that says what changed.
- **The first fails:** nothing changes, and no second version is tried on these years.
- **The first holds and the second fails:** nothing changes now.

### Shown, and deciding nothing

Against the evening forecast with its published weights, which were fitted on these same years. Against the forecast of 10:00 and the simple rule made at 21:00. By block of six hours. With gains that learn from 2024 on alone. With the hour of 19:00 missing. The share of hours inside the 90% range.

### Not tried here

A gain for every hour in the same-day forecast, new weights for the three parts at 10:00, and any other penalty, cap or input.
