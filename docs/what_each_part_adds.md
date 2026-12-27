# What each part of the forecast adds

*Plan of 27 December 2026, committed before any result. The forecasts are measured as they are: nothing here chooses, tunes or changes one. The frozen model and its [2027 test](../forecasts/README.md) are not touched.*

**The question.** Gridcast's forecast of 10:00 misses by less than the forecast of the grid operator, NYISO, that it starts from. How much of that gain comes from each of its parts, and how sure is that? The same is asked of the [evening](evening_forecast.md) and the [same-day forecast](today_forecast.md).

[Range loss and the other terms](all_cases.md#words-used-here) are explained on another page.

## The plan

### Three ways to take the forecast of 10:00 apart

**1. Step by step.** From NYISO's forecast as published to Gridcast, in the order in which it is built:

1. NYISO's past misses, faded out over weeks, are taken off.
2. A quarter of this morning's unusual miss is added. Both together are the [stronger simple rule](load_model.md#results).
3. The average of the three models takes the rule's place.

The three models are then taken apart on top of the simple rule: each by itself, each pair averaged, and all three.

**2. By what the forecast knows.** The inputs are cut into five groups, and the three models are fitted again with every combination of groups known and the others hidden, 32 in all:

| Group | What it holds |
|---|---|
| Past misses | How far load was from NYISO's forecast over the last 7 and 28 days, in the mean and by clock hour, and how large the misses were. Load a week earlier |
| Newest load | The miss of this morning until 09:00 and of the day before, and the newest known load for the same clock hour |
| Weather forecasts | NYISO's own weather forecast, the National Blend of Models, what they said for the days before, how far the two are apart, and NYISO's forecast of rooftop solar |
| Calendar | Day of the week, holidays and the days around them, time of year |
| NYISO's other forecasts | Its forecast for the same hours a day earlier, and its forecast for the whole state |

NYISO's forecast for the hour, the clock hour and the date by which older days count less are always known. With all five groups hidden the models can still learn a fixed correction for each hour, and that is counted apart. *Hidden* means that a column holds the same uninformative value in every row, when the models are fitted and when they forecast.
Hidden weather is the usual weather of the date and hour, or one value if the calendar is hidden too.

**3. Middle and range,** for range loss only. The middle forecast and the spread around it are each taken from the simple rule or from Gridcast.

### Parts that overlap

Parts can say the same thing twice. Taken out by itself, such a part seems worthless, because the other one stands in for it. Added by itself, it gets the credit for both. So three figures are given for each part:

- **By itself:** what it adds when none of the others is there.
- **Added last:** what is lost when only this part is taken out.
- **Average:** what it adds on average over every order in which the parts can be put together (its Shapley value). These sum exactly to the whole gain, and two parts that say the same share it equally. This is the figure quoted. Where the first two are far apart, the page says so.

### The two later forecasts

Every combination, with weights and gains fitted again every month as in the [rerun](evening_hourly.md) that led to today's evening forecast:

- **Evening, on top of 10:00:** the two weather corrections that need nothing later than 10:00, the newer weather bulletin, and the load of today and the days before.
- **Same day, on top of the evening forecast,** hours from 06:00: the load since midnight with late yesterday, and the newer bulletin.

### Which days

| | Recent years | Old years |
|---|---|---|
| Days | 2025 and January to November 2026 | 2015 to 2019 |
| Used to build the model | 2025 yes, 2026 no | No |
| Inputs | As in the live forecast | Rebuilt by [`older_years.py`](../scripts/older_years.py): an older weather bulletin (GFS MOS) in place of the National Blend, no solar forecast |
| Learns from | Every day since February 2023 | The three years before each month |

All these days have been looked at in other studies. That does no harm to a description, but what was built on 2025 is flattered there. 2026 is also given by itself, because the front page quotes it. The later forecasts are taken apart on the recent years only.

### What is measured

- **Mean error first:** the mean absolute error of the middle forecast in MW, which is what the front page quotes. Range loss second.
- **Gains in MW an hour, and as a share of NYISO's loss** (for the later forecasts, of the loss of the forecast they start from). With the range loss, NYISO's forecast has the ranges that the project gives it, made from its own misses of the past year.
- **95% intervals** from resampling whole weeks, 4,000 times, the same weeks for everything, as on the other pages. Drawing four neighbouring weeks at a time is given beside it for the average, because weeks hang together.
- **Cases:** all hours, each year, June to August, the other months, and the 5% of hours forecast highest.

A part's gain is called **established** if the interval of its average lies above zero over all hours in both the recent and the old years. It is called **not established** otherwise, and the page says where it failed. For the later forecasts the recent years alone decide the word, and the page says that too.

### What was known when this was written

The scores on the [notes on the model](load_model.md) and the other pages: among them that the average did no better than its weather-driven part in 2026, and that the later forecasts gain most from the newest load. No forecast with an input hidden had been scored. The program had been tried on made-up data, and it gives the published forecast again when nothing is hidden.

### What this cannot show

- **What another model could do without a part.** The models' settings were chosen with every input there. A model built for fewer inputs might miss it less.
- **What the weather is worth in all.** NYISO's forecast already contains a weather forecast. Only what Gridcast gets from the weather on top of that is seen.
- **Causes.** A gain says that the numbers help to forecast, not why load moves.
- **What to change.** A part that adds little here is no proposal to drop it. That needs its own question on days not used for it.

### Added on 27 December 2026, after the result for 2025 and 2026

Of 2015 to 2019 only the mean error saved by each input group added last had been seen, in the report of the independent check. That check, of the program and the first result, found nothing wrong with the numbers, and four things that the plan left open or stated wrongly. The plan above is unchanged.

- **Which loss decides the word "established".** The plan does not say. The mean error decides, because the plan names it first. The word for range loss is given beside it. This matters for the past misses, which on 2025 and 2026 fail on the mean error and pass on range loss.
- **What stands in for hidden weather.** The plan uses the usual weather of the date if the calendar is known. The calendar then also brings knowledge of the seasons' weather. The figures are made again with one value for all dates.
- **Ranges that lose their size.** Two of the three models make their range from inputs that can be hidden, and not from NYISO's forecast, which never is. With those hidden their ranges fit badly, and part of a group's gain in range loss is only the repair of that. The figures are made again with the range of the third model, the boosted trees, whose range does follow NYISO's forecast.
- **The weather corrections of the evening forecast are fitted once a year,** not every month as the plan says.

The first and the last change no number. The other two are side lines: the plan's own figures stay the ones quoted.
