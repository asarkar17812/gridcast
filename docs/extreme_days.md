# Extreme demand: a better middle, and ranges that hold on hard days

*Plan of 27 December 2026. [The plan](#the-plan) is committed before any score on 2003 to 2008 is computed. An independent check of the code came next and led to [some changes](#changes-before-the-judgement), also before any score. The frozen forecast, its [2027 test](../forecasts/README.md), the two later forecasts and their records are not touched.*

Results follow.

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
