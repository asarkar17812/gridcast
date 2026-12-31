# Should the load model learn each holiday by itself?

*Study of 28 December 2026. The plan, from "The plan" on, was committed before any forecast for 2015 to 2019 was made with it and is unchanged. No running forecast and no [2027 test](../forecasts/README.md) was touched. Shortened and given two figures on 31 December 2026; no result was changed.*

**Not yet: it lowered the range loss by 2.6% on special days, but failed the test fixed beforehand, narrowly.** The question came up because the forecast for Christmas Day 2026 was too high in every hour. Half of that miss was already in the grid operator's forecast, from which the model starts.

<img src="images/each_holiday.svg" width="820" alt="Chart. A gain on special days, but it failed the test. How much lower the range loss was when the model learnt each kind of day by itself. In brackets: 95% intervals. 2015 to 2019, judged once: All special days, 210 days: narrowly failed: 2.6% (0.7 to 4.6). Six big holidays, 30 days: 0.3% (−3.7 to 5.3). Other federal holidays, 20 days: 4.0% (−5.5 to 10.6). Days off school, 87 days: 3.8% (0.6 to 7.2). 2025 to November 2026, seen before: All special days, 78 days: 2.1% (0.1 to 4.4). Six big holidays, 11 days: −0.7% (−8.7 to 2.8).">

A *mark* is an input that tells the [load model](load_model.md) that a day is special. The model of today has one mark for all federal holidays. *Range loss* scores the whole forecast range, and lower is better. More words are explained [here](words.md). Brackets hold 95% intervals.

## What follows

- **The model stays as it is.** For the next version, marks for days off school in the weather-driven part are the best lead. Judging it needs days that no one has looked at yet.
- **The largest part of this Christmas miss cannot be reached by marks,** because it lies in the forecast of NYISO, the grid operator.
- **Whether NYISO's recent misses should be added back on a big holiday is open.** On 70 such days they said nothing about the holiday's miss, but the interval is too wide to conclude anything: -0.12 MW for each MW (-1.05 to 0.82), against 0.30 (0.20 to 0.40) on ordinary days. This was looked at afterwards.
- **In 2027 Christmas falls on a Saturday,** so federal offices close on Friday 24 December. The largest misses below came on days that stood in for a Christmas on a weekend.

## Learning them one by one

Range loss with a mark for each kind of day, against the frozen model. A positive number is better.

| | 2015 to 2019, judged once | Days | 2025 to Nov 2026, seen before | Days |
|---|---|---|---|---|
| **All named days** | **2.6% (0.7 to 4.6)** | 210 | 2.1% (0.1 to 4.4) | 78 |
| Six big holidays | 0.3% (-3.7 to 5.3) | 30 | -0.7% (-8.7 to 2.8) | 11 |
| Other federal holidays | 4.0% (-5.5 to 10.6) | 20 | 3.6% (-2.6 to 11.3) | 10 |
| 24 December to 2 January and the day after Thanksgiving | 1.4% (-5.6 to 5.4) | 45 | 1.1% | 11 |
| Days off school | 3.8% (0.6 to 7.2) | 87 | 5.7% (1.3 to 11.4) | 32 |
| Days after a holiday | 2.6% (1.0 to 4.6) | 28 | -0.7% (-1.6 to 0.0) | 14 |
| All other days | 0.2% (0.1 to 0.3) | 1,616 | 0.1% (0.0 to 0.2) | 621 |

| Mark of the rule | Asked | Found | |
|---|---|---|---|
| Range loss on the named days of 2015 to 2019 | 2% lower or more | 2.6% lower | Met |
| Statistic there | 2.0 or more | 1.9 | **Missed** |
| Range loss on all other days | No more than 0.2% higher | 0.2% lower | Met |

- **It fails, narrowly.** It does carry over to 2025 and 2026, but the plan asks for both. In the years on which the way was chosen the gain had been 4.7%.
- **Christmas gained nothing certain.** On the five Christmas holidays of 2015 to 2019 the range loss was 2.1% higher, while the mean error fell from 171 to 169 MW. Five days say little either way.
- **Days off school gained in all three periods:** by 7.8% in the years on which the way was chosen, 3.8% in 2015 to 2019 and 5.7% since 2025. The gain is clearest in the weather-driven part alone: on all named days 6.7% (2.7 to 11.2) in 2015 to 2019 and 7.0% (3.1 to 11.6) since 2025. On all other days of 2015 to 2019 that part is 0.4% worse (0.2 to 0.7). These figures were picked out afterwards and prove nothing.

## How far each kind of day lowers load

<img src="images/each_holiday_load.svg" width="820" alt="Chart. Only the big holidays are like a Sunday. Change in electricity use on workdays that are holidays, 2005 to 2019, against an ordinary day. A Sunday has 12.9% less than a weekday. In brackets: 95% intervals. Christmas Day: −15.4% (−17.0 to −13.8). Thanksgiving: −14.4% (−15.0 to −13.7). Memorial Day: −13.1% (−14.5 to −11.7). New Year's Day: −12.3% (−13.6 to −10.9). Independence Day: −11.9% (−13.3 to −10.5). Labor Day: −11.8% (−13.3 to −10.4). Presidents' Day: −8.5% (−9.3 to −7.7). Martin Luther King Day: −6.3% (−7.2 to −5.3). Columbus Day: −3.5% (−4.4 to −2.6). Veterans Day: −1.7% (−2.3 to −1.0). School midwinter recess: −1.0% (−1.6 to −0.4).">

**Do employers follow the federal holidays?** Only some of them.

- **On six big holidays** load falls about as far as on a Sunday, and further at Christmas.
- **On Martin Luther King Day, Presidents' Day and Juneteenth** it falls half to two thirds as far, on Columbus Day and Veterans Day only a little.
- **When only the public schools are closed** it falls by about 1%.

Load shows how much of the city stops, not who stops. Schools close on nearly every federal holiday, so the federal rows hold both.

<details><summary>All kinds of day, in 2005 to 2019 and since 2023</summary>

Change in load against an ordinary day of the same month, weekday and weather. The share compares it with the usual step from a weekday to a Sunday, which was -12.9% in 2005 to 2019 and is -9.5% since 2023. The second period has two to four of most days.

| | 2005 to 2019 | Share of a Sunday | 2023 to Nov 2026 | Share of a Sunday |
|---|---|---|---|---|
| Christmas Day | -15.4% (-17.0 to -13.8) | 1.2 | -13.5% (-15.5 to -11.5) | 1.4 |
| Thanksgiving | -14.4% (-15.0 to -13.7) | 1.1 | -9.9% (-12.4 to -7.4) | 1.0 |
| Memorial Day | -13.1% (-14.5 to -11.7) | 1.0 | -10.6% (-13.0 to -8.2) | 1.1 |
| New Year's Day | -12.3% (-13.6 to -10.9) | 1.0 | -10.2% (-14.4 to -6.0) | 1.1 |
| Independence Day | -11.9% (-13.3 to -10.5) | 0.9 | -10.4% (-16.0 to -4.9) | 1.1 |
| Labor Day | -11.8% (-13.3 to -10.4) | 0.9 | -9.1% (-13.4 to -4.8) | 1.0 |
| Presidents' Day | -8.5% (-9.3 to -7.7) | 0.7 | -5.9% (-7.3 to -4.6) | 0.6 |
| Martin Luther King Day | -6.3% (-7.2 to -5.3) | 0.5 | -5.5% (-7.3 to -3.7) | 0.6 |
| Juneteenth | | | -4.6% (-7.8 to -1.3) | 0.5 |
| Columbus Day | -3.5% (-4.4 to -2.6) | 0.3 | -1.8% (-3.7 to 0.1) | 0.2 |
| Veterans Day | -1.7% (-2.3 to -1.0) | 0.1 | -0.8% (-3.5 to 1.9) | 0.1 |
| Day after Thanksgiving | -7.6% (-7.9 to -7.2) | 0.6 | -5.0% (-6.5 to -3.5) | 0.5 |
| Christmas Eve | -6.5% (-7.9 to -5.2) | 0.5 | -4.9% (-18.5 to 8.6) | 0.5 |
| New Year's Eve | -6.2% (-6.7 to -5.6) | 0.5 | -5.4% (-14.2 to 3.5) | 0.6 |
| 26 to 30 December | -4.3% (-4.9 to -3.7) | 0.3 | -4.2% (-6.4 to -2.1) | 0.4 |
| Good Friday | -3.2% (-3.9 to -2.4) | 0.2 | -2.2% (-4.7 to 0.3) | 0.2 |
| Jewish high holy days | -1.2% (-2.3 to 0.0) | 0.1 | -0.9% (-2.7 to 0.8) | 0.1 |
| Midwinter recess | -1.0% (-1.6 to -0.4) | 0.1 | -0.6% (-1.2 to -0.1) | 0.1 |
| Spring recess | -1.0% (-1.6 to -0.4) | 0.1 | -2.5% (-5.3 to 0.2) | 0.3 |
| Students off, staff at work | -0.2% (-1.2 to 0.8) | 0.0 | -0.7% (-4.4 to 3.1) | 0.1 |

The audit file holds the remaining kinds.

</details>

## The Christmas miss

Mean amount by which each forecast was too high on 25 December 2026, in MW:

| | Whole day | 00:00 to 05:00 | 06:00 to 11:00 | 12:00 to 17:00 | 18:00 to 23:00 |
|---|---|---|---|---|---|
| NYISO's forecast | 57 | -27 | 93 | 130 | 32 |
| Stronger simple rule | 100 | 12 | 149 | 177 | 63 |
| **Frozen Gridcast** | **113** | 23 | 148 | 191 | 89 |
| Gridcast with a mark for each kind of day | 91 | 1 | 117 | 174 | 73 |

- **Where the 113 MW come from.** NYISO's forecast was 57 MW too high. It had been too low over the four weeks before, and adding that average miss back, as Gridcast does, brings it to 89 MW. The rest of the model adds the last 23 MW. All three parts of the model were too high, by 94 to 135 MW.
- **What it was not.** The temperatures came close to those forecast. The city was not unusually quiet: load fell by 12% in 2026 and 2024 and by 15% in 2023 and 2025. Nor was the miss unusual: on 27% of the days from January 2025 to November 2026 the day's mean was as far off or further.

**Is the model always too high at Christmas?** Perhaps a little. Over the nine earlier Christmases on a weekday it was too high by 39 MW on average (0 to 79), NYISO by -2 (-74 to 70). With a mark for each kind of day it was 17 MW (-16 to 49), and the mean error fell from 76 to 65 MW. Three of the nine belong to the years on which this way was chosen.

<details><summary>Miss in MW on every Christmas Day from 2012 to 2026</summary>

| Christmas Day | 2012 | 2013 | 2014 | 2015 | 2017 | 2018 | 2019 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| NYISO's forecast | 176 | -86 | -26 | 88 | -110 | 28 | 1 | -100 | 10 | 57 |
| Frozen Gridcast | 142 | -4 | 15 | 34 | -6 | 85 | 27 | -12 | 72 | 113 |
| With a mark for each kind of day | 70 | -51 | -10 | 13 | -10 | 69 | 7 | -3 | 66 | 91 |

</details>

**The far larger misses came on the two Mondays that stood in for a Christmas on a Sunday.** On 26 December 2011 Gridcast was 495 MW too high, on 26 December 2016 495 MW too low. Load fell by 14 and 11% on these days, so the city behaved alike. NYISO's forecast did not: it was 544 MW too high and then 538 MW too low. No mark in our model can mend both.

## Limits

- Five years hold five days of most holidays. That is why the groups and not the single holidays carry the result.
- The school calendars are those published before each school year, with the one change made in advance: the shorter midwinter recess of 2013, after Hurricane Sandy. Private schools and universities are not covered. September 2020 to August 2022 is left out.
- The figures for 25 December 2026 come from inputs saved on the author's computer. The day is given in blocks of hours, because NYISO's values are not published here.

**How it was checked.** A second calculation, written apart from the study's scoring code, gave the same figures. Training on data altered from two days before the forecast month on changed no forecast.

## Reproduce

<details><summary>The commands, in order</summary>

```
python scripts/holiday_check.py download      # load, NYISO's forecasts and temperatures, 2005 to 2019
python scripts/old_years.py download          # the model's inputs, 2008 to 2020
python scripts/old_years.py build
python scripts/each_holiday.py download       # temperatures, 2023 to 2026
python scripts/each_holiday.py fit 2011-01 2014-12
python scripts/each_holiday.py fit 2015-01 2019-12 "frozen,own marks"
python scripts/each_holiday.py fit 2024-01 2026-11 "frozen,own marks"
python scripts/each_holiday.py measure
python scripts/each_holiday.py develop
python scripts/each_holiday.py judge          # refuses a second time
python scripts/each_holiday.py recent
python scripts/each_holiday.py christmas
```

</details>

From 2023 on it also needs the table made by `scripts/build_load_inputs.py`. All figures are in `data/audit/each_holiday.json`.

## The plan

**Why.** On 25 December 2026, a practice day, the forecast was too high in every hour, by 113 MW on average (NYISO's by 57, the stronger simple rule's by 100). The frozen calendar has one mark for all federal holidays, one for the day after, and one for
24 December to 2 January. Christmas, when nearly everything closes, and Veterans Day, when most offices are open, count as the same kind of day. The public schools' other days off are not marked at all.

**Two questions.**

1. How far does each holiday and each kind of day off school lower load by itself? Do employers follow the federal holidays and the school calendar?
2. Does the forecast get better if the model learns each of them by itself?

**One Christmas decides nothing.** It is why the question was asked, so it is shown at the end and enters no choice.

### The days

Every named day belongs to one kind, in [`holiday_kinds.py`](../src/gridcast/holiday_kinds.py):

- **Six big holidays:** New Year's Day, Memorial Day, Independence Day, Labor Day, Thanksgiving, Christmas Day, on the weekday observed.
- **Other federal holidays:** Martin Luther King Day, Presidents' Day, Juneteenth, Columbus Day, Veterans Day.
- **Days between:** the day after Thanksgiving, Christmas Eve, 26 to 30 December, New Year's Eve, 2 January, and weekends from 24 December to 2 January.
- **Days off school:** midwinter recess, spring recess, Good Friday, the Jewish high holy days, other religious or cultural days, and days when only students are off. The dates come from the calendars that the city's Department of Education published for each school year ([`school_calendar.py`](../src/gridcast/school_calendar.py)).
- **The day after a holiday.**

An earlier study already asked whether [religious days off, Passover and Easter, and Presidents' week](school_days.md) need a mark, on 2005 to 2019. This one asks about all kinds together inside the model, but these days are not new to it.

### How far each kind lowers load

A regression for each hour on February 2005 to 2019 and 2023 to November 2026, with temperature, humidity, weekday, season and month held fixed. It describes and decides nothing. An effect is also given as a share of the usual step from a weekday to a Sunday: 0 is a
working day, 1 a Sunday. School days off count from September 2008, when the calendars at hand begin.

### What was tried on 2011 to 2014

The frozen model was fitted again each month on the four years before it, about what the model of 2027 has to learn from, with six ways of telling it the kind of day. Range loss of the average of its three parts on the 161 named days, against the frozen calendar:

| Way | Named days | Other days |
|---|---|---|
| **A mark for each kind** in the linear and the weather-driven part, next to the frozen marks | **4.7% (2.1 to 7.5)** | 0.3% |
| The same, with a mark of its own for a weekday that stands in for a holiday on a weekend | 4.6% (2.0 to 7.3) | 0.3% |
| Three marks: big holidays, other federal holidays, days off school | 1.6% (0.3 to 3.0) | 0.2% |
| The frozen marks filled with each kind's usual fall in load, learnt from all years since 2005, days off school as well | 0.5% (-2.2 to 3.2) | 0.3% |
| The same without days off school | -0.8% (-2.7 to 1.0) | 0.3% |

The boosted trees keep the frozen marks in the first three, because each of their leaves holds 20 days or more. The first way is taken. It is the best of five on the years it was chosen on, so its gain there is flattered.

### The rule

A mark for each kind is judged once, on 2015 to 2019, with the average of three parts. It passes if all three hold:

1. On the named days of these years the range loss falls by at least 2%.
2. The statistic there is at least 2.0: the mean weekly saving over its standard error, made smaller by the project's factor of 1.3 for weeks that hang together.
3. On all other days the range loss does not rise by more than 0.2%.

It *carries over* if the range loss on the named days of 2025 to November 2026 falls as well. These years have been seen many times: they can hold the idea back and cannot confirm it. Only an idea that passes and carries over is proposed for the next version.

2015 to 2019 has served other questions before ([structure](structure.md), [other methods](other_methods.md) and more), but no forecast with these marks. Every kind is shown, and none decides: five years hold five days of most.
