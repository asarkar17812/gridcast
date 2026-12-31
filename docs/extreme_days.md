# Extreme demand: a better middle, and ranges that hold on hard days

*Study of 27 December 2026. [The plan](#the-plan) was committed before any score on 2003 to 2008 was computed. A check of the code led to [some changes](#changes-before-the-judgement), also before any score. No running forecast, record or [2027 test](../forecasts/README.md) was touched. Shortened and given two figures on 31 December 2026; no result was changed, apart from one [rounded digit](#1-the-mixture).*

**On busy days of the past, an average of three different methods beat Gridcast's own forecast, made again for those years.** Its range loss was 10.7% lower on 216 busy days of 2003 to 2008, which this project had never scored before. Two other ideas failed: shifting the forecast on busy days, and widening the range on difficult ones.

<img src="images/extreme_days.svg" width="820" alt="Chart. An average of three methods did better on busy days. How much lower the range loss was on 216 busy days of 2003 to 2008, never scored before, and on 77 of 2025 and 2026, which had been seen. In brackets: 95% intervals. 2003 to 2008, judged once: Average of three methods, against Gridcast: passed: 10.7% (7.1 to 14.0). Shift of the forecast, against Gridcast: failed: 0.7% (−2.5 to 3.7). Wider ranges on difficult days, against the average: failed: −0.6% (−1.5 to 0.3). 2025 to November 2026: Average of three methods, against Gridcast: 7.7% (4.3 to 10.6).">

- **The average of three,** called the [mixture](other_methods.md), joins Gridcast's weather-driven part, a neural network and a pretrained time-series model.
- **Busy** is measured by $B$, the demand expected against the year before. In 2024 to 2026 a $B$ of 1.25 is about 8,000 MW and 1.40 about 9,000 MW.
- **The forecast** is Gridcast's [main one](load_model.md), made at 10:00 for the next day in New York City. *Range loss* and other words are explained [here](words.md).

## What this means

- **For the next version** the mixture is the best candidate for extreme demand. It is [recorded every morning of 2027](mix_2027.md) for a test of its own, for which this result is no substitute. *Added on 28 December 2026:* it is now part of the [forecast of record for 2027](combined_2027.md).
- **For the ranges:** leave the widths of the frozen forecast alone. They fail on days when the methods disagree, not on busy days in general. This can be seen in advance, but the rule tried here does not mend it well enough. A new rule needs new days, such as those of 2027. *Added later on 27 December 2026:* ranges of the mixture that widen on those days were [tried on the same years](disagreement.md), and are not worth a test of their own in 2027.
- **The errors of 2026,** when the forecast was too high on the busiest days, would not have been mended by anything tested.
- **2027 can settle the mixture as a whole, but not extreme demand.** If the gains stay as they were since January 2025, an 80% chance of a statistic of 2.5 needs:

| Question | Needs | Chance in 2027 alone |
|---|---|---|
| Is the mixture better over all days? | About one year | [84% by that test's own rule](mix_2027.md#what-this-can-and-cannot-show), 23% if the gain is half as large |
| Is it better at $B$ of 1.25 or more? | About three years | Roughly one in four |
| Is it better at $B$ of 1.40 or more? | Five to ten years | Less than one in ten |

If the true gains are half as large, each takes about four times as long.

## Results

### The four questions

Cut in range loss on 2003 to 2008, with 95% intervals and the [statistic](#what-counts-as-a-pass), which had to reach 2.5:

| Question | All days (2,188) | $B$ of 1.25 or more (216) | $B$ of 1.40 or more (55) | Passes |
|---|---|---|---|---|
| 1. Mixture, against Gridcast | 15.1% (13.4 to 16.7), 11.6 | **10.7% (7.1 to 14.0), 3.5** | 12.5% (8.2 to 15.9), 2.8 | **Yes** |
| 2. Correction, against Gridcast | 0.0% (-0.7 to 0.7), 0.0 | 0.7% (-2.5 to 3.7), 0.3 | 4.4% (0.1 to 8.5), 1.4 | No: 1% and 2.5 were asked on busy days |
| 3. Width, against the unchanged mixture | **0.9% (0.5 to 1.2), 3.7** | -0.6% (-1.5 to 0.3), -1.0 | 0.2% (-1.3 to 2.0), 0.2 | No: a loss on busy days |
| 4. Can the miss be foreseen? | | Slope -0.14 (-0.39 to 0.11) | | Not from the last busy days |

### 1. The mixture

| $B$ of 1.25 or more | Days | Cut against Gridcast | Statistic |
|---|---|---|---|
| **2003 to 2008, not scored before** | 216 | **10.7% (7.1 to 14.0)** | 3.5 |
| Of these, the city alone (from 31 January 2005) | 162 | 12.6% (8.7 to 16.3) | 3.5 |
| Of these, before 31 January 2005 | 54 | 3.2% (-2.4 to 8.0) | 0.9 |
| 2011 to 2019, helped choose it | 249 | 9.6% (6.1 to 13.0) | 3.6 |
| 2025 to November 2026, against the frozen forecast, helped choose it | 77 | 7.7% (4.3 to 10.6) | 2.7 |

*Corrected on 31 December 2026:* the last interval had been rounded twice and ended at 10.7. The saved result is 10.647.

- **The proof comes from 2005 to 2008.** In 2003 and 2004 the gain is small and unsure: the models had little to learn from, and city and Long Island were one number.
- **On the busiest days alone it is likely, not proven.** With $B$ of 1.40 or more the statistic is 2.8, but 1.95 without 2005, which holds 22 of the 55 days.
- **Part of the gain is a weak rival.** Gridcast's plain average did poorly in these years. Against its best part alone, the weather-driven one, the mixture gains 8.1% (5.1 to 11.0) on busy days. The 15% over all days is flattered most: since January 2025 it is 6.5% (4.5 to 8.4).
- **Most of it comes from the pretrained model.** On busy days the mixture is not shown to beat half Gridcast and half pretrained model in any of the three periods. Over all days it is better, by 4.0% (2.4 to 5.6) since January 2025. The neural network alone is 7.0% worse than Gridcast on busy days.
- **It is not one hot spell.** 50 of the 67 weeks with busy days show a saving, and the five best hold 45% of it. Without the days of the power cut in Queens the cut is 10.1% (6.6 to 13.5).

### 2. The correction for busy days

It gained 2.3% on the years that chose it and nothing that can be shown since. In 2024 to 2026 it lost 0.7% (-2.8 to 1.3) and in 2002 it lost 3.7%. How a forecast errs with warming and cloud is not stable enough to correct.

### 3. Ranges on hard days

<img src="images/extreme_days_ranges.svg" width="820" alt="Chart. Ranges fail when the methods disagree. Share of hours inside Gridcast's 90% range, 2003 to 2008. It should be 90%. In brackets: 95% intervals. All days: 91.8%. Busy days: 92.2% (88.9 to 95.1). The busiest days: 93.8% (87.9 to 98.5). Busy days, from 18:00: 87.8% (82.3 to 92.7). Days when the methods disagree, one day in 16: 77.9% (73.4 to 82.5).">

Share of hours inside the 90% range, which should be 90%, with 95% intervals:

| Days | 2003 to 2008, Gridcast | Mixture | With the width rule | Since January 2025, Gridcast | Mixture |
|---|---|---|---|---|---|
| All | 91.8% | 93.4% | 90.9% | 89.4% | 92.0% |
| $B$ of 1.25 or more | 92.2% (88.9 to 95.1) | 93.0% | 90.4% | 88.5% (83.7 to 93.2) | 89.8% |
| $B$ of 1.40 or more | 93.8% (87.9 to 98.5) | 94.9% | 94.8% | 84.0% (75.0 to 93.1) | 87.1% |
| $B$ of 1.25 or more, from 18:00 | 87.8% (82.3 to 92.7) | 89.3% | 85.9% | 82.7% (73.9 to 90.9) | 86.6% |
| Chance of a thunderstorm 17% or more | 92.5% (88.8 to 95.6) | 92.5% | 93.5% | 86.7% (82.9 to 90.3) | 88.4% |
| **Methods twice as far apart as usual, or more** | **77.9% (73.4 to 82.5)** | 82.7% | 86.3% | **80.7% (73.6 to 87.3)** | 84.4% |

- **Busy is not the same as hard.** On busy days of 2003 to 2008 the ranges were, if anything, a little too wide, except in the evening.
- **Disagreement marks the hard days, in every period.** On 6 to 8% of days the mixture's members lie at least twice as far apart as usual, which is known at 10:00. There Gridcast's 90% range held 78% of hours in 2003 to 2008, 86% in 2011 to 2019 and 81% since January 2025. Only 7 of the 138 such days in 2003 to 2008 were busy.
- **The width rule moves in the right direction and still fails.** It lifts those days to 86% and makes the ranges even across all days. But among busy days it widens the wrong ones: there it loses 0.9% (0.4 to 1.4) against one factor for all days. In 2025 and 2026 its gain over all days is not shown either, 0.3% (-0.2 to 0.9).

### 4. Can errors like those of 2026 be foreseen?

**Not from the misses of earlier busy days.** In 2003 to 2008 the correlation of a miss with those 6 to 60 days later is 0.00. One day later it is 0.34, but at 10:00 that day has only begun. The plan calls this *too little to matter*, which rules out misses that repeat, not misses that turn around. For 2024 to 2026 alone the slope is 0.10 (-0.23 to 0.42): open for the forecast of today.

- **2026 is the worst of these 19 years.** The 90% range held 74.4% of hours on its busiest days, and load was 2.7% below the middle. 2014 (77.8%) and 2012 (82.6%) come next, each followed by an ordinary year.
- **Nothing tested would have mended it.** On those 13 days the mixture's range held 77%.
- **This is no proof that it could not be foreseen.** Holidays in a heat wave, the day's place in a hot spell, changes between bulletins and calls to save power were not tested.

<details><summary>The busiest days of each year, 2003 to 2026, in one table</summary>

Days with $B$ of 1.40 or more, Gridcast's 90% range:

| Year | Days | Inside | Below it | Above it | Load against the middle |
|---|---|---|---|---|---|
| 2003 | 7 | 98.8% | 0.0% | 1.2% | +1.5% |
| 2004 | 1 | 100.0% | 0.0% | 0.0% | -1.3% |
| 2005 | 22 | 89.4% | 8.7% | 1.9% | -1.0% |
| 2006 | 9 | 92.1% | 0.5% | 7.4% | -0.5% |
| 2007 | 11 | 97.3% | 0.4% | 2.3% | -0.2% |
| 2008 | 5 | 100.0% | 0.0% | 0.0% | 0.0% |
| 2010 to 2019 | 124 | 91.3% | 5.1% | 3.6% | from -1.8% (2014) to +2.0% (2011) |
| 2024 | 16 | 90.4% | 3.6% | 6.0% | +0.6% |
| 2025 | 18 | 91.0% | 3.7% | 5.3% | +0.5% |
| 2026 | 13 | 74.4% | 23.4% | 2.2% | -2.7% |

</details>

## What was not shown

- **That the mixture beats today's forecast on days to come.** On 2003 to 2008 its rival was Gridcast made again with older data.
- **That the pretrained model knew nothing of these years.** This rests on its maker's list of training data.
- **What the first published loads would have changed.** The files hold final values.
- **That the numbers of the two failed ideas could not be better.** They were fixed in advance, and trying others on these years would prove nothing.

Counted for the record: three ideas and one estimate judged, after about 45 variants on 2010 to 2019. Added after the judgement, as description only: June to December 2002, stronger rivals and smaller mixtures, the tables of hard days and single years.

## How it was checked

One reviewer checked the code before the judgement. With everything published after 10:00 replaced by nonsense on 16 days, every input stayed the same. A second computed the results again with a program of their own, without being told a conclusion. All figures agreed. The limits on the mixture's gain above come from that check.

To make it again (the pretrained model and the network need the packages of [the study of methods](other_methods.md)):

```
.venv\Scripts\python scripts/first_years.py download     # then inputs, forecasts, others (about an hour on four cores)
.venv\Scripts\python scripts/extreme_days.py learn       # also download, recent and after; judge runs once
.venv\Scripts\python -m pytest tests/test_extreme_days.py -q
```

The numbers behind this page are in `data/audit/extreme_days.json`.

## The plan

### What is asked

The forecast is Gridcast's [main one](load_model.md), made at 10:00 for each hour of the next day in New York City. [Range loss and the other terms](all_cases.md#words-used-here) are explained on another page. Two earlier studies looked at hot days and found nothing that helps: [better weather](hot_days_weather.md) and [other widths](range_width.md). They left one question open: the forecast was too high on the busiest days of 2026, and nobody could say whether such an error can be foreseen.

$B$ says how busy a day is expected to be: NYISO's highest forecast of the day over the mean of its highest forecasts in the 365 days before. In 2024 to 2026 a $B$ of 1.25 is about 8,000 MW and 1.40 about 9,000 MW. It is known at 10:00.

Four questions:

1. **Mixture.** The [mixture](other_methods.md) of Gridcast's weather-driven part, a neural network and a pretrained time-series model, a third each, was picked after its results on 2015 to 2019 and 2025 to 2026 were known. Is it also better on busy days it has never been scored on?
2. **Correction for busy days.** Does a small shift of Gridcast's middle on busy days help, when the day is forecast much warmer than the day before, or cloudy? It needs no new packages.
3. **Width.** Does the mixture's range hold more evenly when it is wider on days with a chance of thunderstorms and on days when its three members disagree, and narrower on the others?
4. **Foreseen.** Does the miss on the last busy days say anything about the next one?

### The years

| Years | Use |
|---|---|
| 2010 to 2019 | Looked at freely to find ideas and to set the numbers below. Results on them are flattered and prove nothing |
| **2003 to 2008** | **Judged once.** No forecast of this project had been made or scored for these years. Two studies, of [weekend holidays](next_load_model.md) and [school days](school_days.md), had used load and NYISO's forecast from February 2005 on |
| June to December 2002 | Shown beside, not judged: the models then had at most a year and a half to learn from |
| 2024 to November 2026 | Shown beside, not judged: seen many times. The mixture exists from January 2025 |

The numbers are learned on later years and applied to earlier ones. That is sound for a rule that does not know the years it is tried on, but it says nothing about drift to today, so 2024 to 2026 are shown as well.

About 45 variants were tried on 2010 to 2019: 14 corrections of Gridcast's middle, 7 of the mixture's and 24 rules for the width. Three are judged here, and question 4 is an estimate rather than an idea.

### Gridcast in 2002 to 2008

`scripts/first_years.py` makes the forecast of 10:00 again, refitted every month on at most the three years before. The files used are those that were public by 10:00 the day before. It differs from today's in these ways:

- **Final load.** The files hold NYISO's final hourly loads. In 2002 to 2004 more than half were last written more than two days later, so the first published values may have been a little different. All forecasts here learn from the same loads.
- **City and Long Island.** Until 30 January 2005 NYISO gave the load of the city and Long Island as one number. Load and forecast of the two together, times 0.69, stand in for the city there. So results for the city alone are shown separately, from 31 January 2005. Until January 2008 its models still learn partly from days before that date.
- **Weather.** The station bulletins of LaGuardia and Kennedy are used, because those for Central Park begin in December 2003. NYISO's own weather files begin in October 2008. A second bulletin (NAM, first called ETA) stands in for their forecast, and measured highs and lows for their record.
- **Memory.** At most three years, and in January 2003 only a year and a half.
- **The blackout** of 14 to 17 August 2003 is left out, both to learn from and to judge.
- **The power cut in Queens** of [17 to 25 July 2006](https://en.wikipedia.org/wiki/2006_Queens_blackout) was in one part of the city. Its days are judged, and the results without them are shown beside.
- **The pretrained model.** Its maker's list of training data holds no load of New York before July 2015.

### The numbers

All are set on 2010 to 2019 and stand in `data/audit/extreme_days.json` under `numbers`.

- **Correction.** The middle and the range move together by $0.213\,w\,\Delta - 0.109\,w\,c$ quarters of the 90% range, at most one quarter. $\Delta$ is how much warmer the day is forecast than the day before, in units of 3 °C. $c$ is the forecast cloud cover less 40%, in units of 20 points. Both are held within 3. The weight $w$ rises from 0 at $B = 1.10$ to 1 at $B = 1.25$. (Ridge penalty 2,400, as in the earlier corrections.)
- **Width.** Every distance from the middle is multiplied by $\exp(-0.112 + 0.116\,d + 0.090\,s)$. $d$ is how far the three members' means of the day lie apart, in widths of the 90% range, over its mean of the 365 days before (0 until there are 60 such days), less 1, held between -1 and 3. $s$ is the forecast chance of a thunderstorm from 14:00 to 02:00 in percent, less 5, over 12, held between -0.5 and 3, from the bulletins of LaGuardia and Kennedy made at 00 UTC on the day before.
- **One factor.** The fair rival of the width rule is a single factor for all days, $\exp(-0.087)$, because a mixture's range is known to be too wide on average.
- **Side line.** The same width rule on Gridcast's own range, with the three parts of its average as members: $\exp(-0.048 + 0.109\,d + 0.087\,s)$.

### What counts as a pass

The *statistic* is the mean weekly saving over its standard error, which is made 1.3 times as large because neighbouring weeks hang together, as in the [study of other methods](other_methods.md). The mark of 2.5 allows for three ideas judged together. An idea passes when all its marks hold on 2003 to 2008.

| Question | Marks |
|---|---|
| 1. Mixture, against Gridcast | On days with $B$ of 1.25 or more: range loss cut by 1% or more, statistic 2.5 or more. Cut above zero at $B$ of 1.40 or more, and on busy days of the city alone |
| 2. Correction, against Gridcast | On days with $B$ of 1.25 or more: slope of the miss on the shift with a statistic of 2.5 or more, range loss cut by 1% or more. Cut above zero at $B$ of 1.40 or more, and on busy days of the city alone |
| 3. Width, against the unchanged mixture | On all days: statistic 2.5 or more, and better than one factor for all days. With days sorted into fifths by the rule's factor, the worst share inside the 90% range is nearer to 90% than with one factor. No loss at $B$ of 1.25 or more. Cut above zero on all days of the city alone |

Question 4 has no pass. Gridcast's miss on a busy day is regressed on the mean miss of the last three busy days that were known at 10:00 and at most 60 days old. A statistic of 2.5 or more either way means it can be foreseen. If instead the whole 95% interval of the slope lies below 0.35, a correction built on it would lower the squared error by about 4% at most, and the answer is that it can be foreseen too little to matter. Anything else is undecided. The same is shown for NYISO's forecast, the simple rule and the mixture, which decide nothing.

A pass changes nothing by itself. It makes an idea a candidate for a later version or for a test of its own, on days that have not happened yet.

### What this can and cannot show

- 2003 to 2008 hold 2,188 days, 216 busy ones ($B$ of 1.25 or more) and 55 with $B$ of 1.40 or more. For the city alone 162 are busy. On 2011 to 2019, 249 busy days gave the mixture a statistic of 3.6 and the busiest 85 only 1.4. So a gain on the busiest days alone will most likely stay unproven here too.
- The load of 2003 to 2008 is not that of today: less efficient cooling and lighting, no solar panels.
- The width rule was chosen among 24, so its gain on 2010 to 2019 is too good. Even with that gain in full it would miss the mark of 2.5 in about one of three tries on six years. So a miss is not evidence that the rule is wrong.
- Question 4 may well stay undecided. On 2010 to 2019 the interval reached 0.26 to each side of the slope, with 380 days.

### Changes before the judgement

After the first version of this plan another agent checked the code and the inputs, without comparing any forecast with load in these years. It found no use of later data. These points were changed before any score:

- **All days.** The pretrained model was to run on busy days, on every day from June to September and on every third other day. Now it runs on every day from June 2002. On 2015 to 2019 the thinner choice lowered the statistic of the width rule from 2.7 to 1.8.
- **Earlier history.** The usual disagreement of the members now starts in June 2002 rather than January 2003.
- **A guard.** Judging stops if a forecast is missing. Before, it would have judged the days it had.
- **Question 4** names the forecast that decides and has a third answer.
- **Stated since then:** the final loads, the power cut in Queens, the two studies that had used some of these years, and the corrected numbers of busy days (218 and 57 had counted two days of the blackout).

The numbers of the rules and the marks for a pass are unchanged.
