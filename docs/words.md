# Words used in these pages

The first two sections are enough for most pages. The rest is there to look things up.

## A forecast with its range

For each hour Gridcast gives seven numbers in megawatts (MW). The middle one is the forecast. The lowest and the highest are the ends of its *90% range*, which should hold the real figure in nine hours out of ten.

Two scores say how good that is. Lower is better for both.

- **Mean error,** also *mean absolute error* or *average miss*: how far the middle was from the real figure on average, in either direction. The rules of the test also say *mean miss*. In the studies a mean miss mostly keeps its direction, so misses up and down cancel.
- **Range loss:** a score of all seven numbers together. It punishes a range that misses, and one that is wider than it needs to be.

<img src="images/range_loss.svg" width="820" alt="Three invented forecasts of one hour, each with a middle of 6000 MW. Narrow and right: range 5800 to 6200, really used 6050, range loss 17 MW. Wide and right: range 5450 to 6550, really used 6050, range loss 40 MW. Narrow and wrong: range 5800 to 6200, really used 6450, range loss 176 MW. A lower loss is better.">

In statistics range loss is the mean *pinball loss* over the seven levels 5, 10, 25, 50, 75, 90 and 95%. [How it enters the 2027 test](../forecasts/README.md#how-the-main-question-is-tested) is fixed there.

## A result with its interval

"5.5% (3.7 to 7.4)" means a loss 5.5% lower, called a *cut* or a *gain*. The brackets are the 95% interval, unless the page names another: with other weeks of the same kind, the result would probably lie in there. It comes from drawing whole weeks again and again from the days that were scored.

- **Both ends above zero:** the gain is *established* on these days.
- **Zero inside the brackets:** it could be chance. That is not proof that there is no gain.
- **Below zero:** worse.

**Seen days.** 2025 and 2026 were looked at many times while Gridcast was built. With enough tries something looks good there by luck, so a gain on seen days confirms nothing. Older years, and above all 2027, are better evidence.

**The plan** of a study is its question, days and pass mark, written down before any result. *Passed* and *failed* refer to that mark. A pass changes no forecast by itself.

## The forecasts

| Name | What it is |
|---|---|
| Forecast of 10:00, *main forecast* | Tomorrow, hour by hour, from what is public by 10:00 New York time |
| Evening forecast, 21:00 | Tomorrow again, corrected with today's electricity use and newer weather |
| Same-day forecast, 06:00 | The rest of today, corrected with the night's use and newer weather |
| Noon forecast, 12:00 | Today from 13:00 on, corrected with this morning's use |
| *Frozen* model | The model finished on 24 December 2026: the average of [three models](load_model.md#how-it-works). The *backup* in 2027. In most studies "Gridcast" is this one |
| *Combined* forecast | The [newer model](combined_2027.md), finished on 28 December 2026 |
| *Forecast of record* | The one that is judged in 2027: the combined forecast or, if that was not on time, the frozen one of the same hour |
| *Mix* | The average of a weather-driven model, a neural network and a pretrained time-series model. The combined forecast starts from it |
| *Filter* | [Another forecast](data_assimilation.md) of 10:00, by data assimilation |

## What they are compared with

| Name | What it is |
|---|---|
| NYISO's forecast, *ISO forecast*, *operator's forecast* | What New York's grid operator publishes, usually about two and a half hours before 10:00 |
| *Stronger simple rule* | NYISO's forecast corrected for its own recent misses. The fair opponent, because it knows what Gridcast knows at 10:00 about electricity use. The later forecasts are compared with a simple rule of their own hour |
| *Benchmark* | An older simple rule: NYISO's forecast with its mean miss of the last 28 days, by hour, removed |

## Other words

- **Load:** the electricity the city uses, in MW. NYISO calls New York City *Zone J*.
- **Ledger:** a public list with a line for each saved forecast. The line holds the time and the file's *checksum*, a fingerprint that changes if the file does.
- **Bulletin:** the National Weather Service's forecast for a station. A new one starts every hour.
- **Starting point,** in the studies of 27 December 2026: the forecast of 10:00 with two weather corrections, one for [mild days](mild_day_2027.md) and one for [rain, snow and sun](four_ideas.md).
- **The ten cases:** two years, four seasons and four levels of load, [listed here](all_cases.md#what-is-measured).
- **Statistic:** in some studies, the gain divided by its uncertainty. The plan says how large it had to be. It is made smaller by a factor of 1.3, because neighboring weeks resemble each other, so an idea can miss its mark although its interval leaves out zero.
