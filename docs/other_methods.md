# Other forecasting methods, alone and mixed into Gridcast

*Plan of 27 December 2026, committed before any forecast by these methods for 2015 to 2019 or for 2025 and 2026 was made. The frozen model and its [2027 test](../forecasts/README.md) are not touched. A pass here changes no forecast by itself.*

## The plan

**Why.** Gridcast's [main forecast](load_model.md) is the plain average of three models: a linear one, boosted trees and one driven by the weather. All three start from the forecast of the grid operator, NYISO, and correct it. Two questions:

1. Is another kind of forecasting method better than Gridcast, and why?
2. Does the forecast get better if such methods are mixed into it?

[Range loss and the other terms](all_cases.md#words-used-here) are explained on another page.

### What is already known

- [EnergyBench](https://arxiv.org/abs/2611.07784) forecasts six European areas live. In its first 32 days, pretrained models did as well as boosted trees or better, and weather forecasts cut their error by 37 to 51%. On load, the gap to the grid operators' own forecasts was within the uncertainty.
- A [comparison on three sets of load data](https://arxiv.org/abs/2610.07232) also found a pretrained model best when it is given good weather forecasts.
- A [competition on load after the pandemic](https://arxiv.org/abs/2110.00334) was won by known statistical and machine-learning models whose coefficients adapt over time.
- Here, a [smoother learner](four_ideas.md), weights that follow recent results, and [drifting coefficients](structure.md) were tried before. They are not tried again.

### The methods

Every method makes the same forecast from the same facts: seven levels for each hour of the next day, from what was known at 10:00 the day before. Those fitted here are refitted every month on earlier days, as Gridcast is.

| Method | What it does | Uses NYISO's forecast |
|---|---|---|
| **Similar days** | Takes the misses of the earlier days most like tomorrow in weather, recent misses, load and calendar | Yes |
| **Random forest** | 300 decision trees grown apart from each other. The levels come from the earlier hours that end in the same leaves | Yes |
| **Quantile regression** | One linear model for each of the seven levels | Yes |
| **Neural network** | 20 small networks that forecast the whole day at once, averaged | Yes |
| **Network without NYISO** | The same networks, but from past load, weather and calendar alone | No |
| **Pretrained, tables** | [TabICL](https://arxiv.org/abs/2602.11139): trained beforehand on made-up tables, it reads our past hours as examples | Yes |
| **Pretrained, time series** | [Chronos-3](https://huggingface.co/amazon/chronos-3-mini), the version with 46 million parameters: trained beforehand on many public time series and used as it comes. It reads 22 months of load, weather forecast and days off, and carries them on | No |

### The years

- **2011 to 2014** chose every setting and the weights of the mixtures. Scores on these years are flattered.
- **2015 to 2019** are judged once, all days. Other studies have used these years, among them [one](structure.md) that judged new weights for Gridcast's three parts. None has tried these methods on them. The forecasts of Gridcast for these years are the ones of [another study](range_width.md), by `scripts/older_years.py`.
- **2025 and January to November 2026** are today's conditions. The project has looked at them many times, but not with these methods, and nothing here is chosen on them. Gridcast's own parts were built on 2024 and 2025, so these years favour Gridcast if anything.
- **2020** is not used. **2021 and 2022** stay closed.

**The pretrained time-series model may have seen 2015 to 2019.** Its makers name public data of the US Energy Information Administration among [what it learnt from](https://huggingface.co/amazon/chronos-3-mini/blob/main/TRAINING_DATA.md), and those include hourly load in New York from July 2015. They state that it has seen nothing after 15 January 2025.
So for this model only the days **from 16 January 2025** are proof. The other pretrained model learnt from made-up tables alone.

### The mixtures

The seven levels are averaged one by one, with weights of zero or more that add up to one and give the least range loss on every third day of 2011 to 2014. They are then fixed for all later years.

| Mixture | What may enter |
|---|---|
| **With six methods** | Gridcast's three parts, and all methods of the table except the pretrained time series |
| **With all seven** | The same and the pretrained time series |
| *Its three parts, new weights* | Gridcast's three parts alone. This is the yardstick: a gain that new weights would give by themselves is not credited to a new method. Nearly the same weights cut 1.6% on 2015 to 2019 and 0.6% on 2025 and 2026 in the [earlier study](structure.md) |
| *Half Gridcast, half pretrained* | No fitted weights. A side line that shows how much the weights matter |

### What was tried on 2011 to 2014

About 35 variants, counting settings. All on the same years that chose them, so the figures are flattered:

- **Similar days, random forest, quantile regression:** a few settings each, all within 1% of each other.
- **Neural network:** size, length of training, noise, dropout and memory. A wider net with less dropout is worse alone and better in a mixture. Leaving months out to size the ranges cost little.
- **Pretrained, time series:** how much of the past it reads matters most. On the same 95 days its range loss was 40.8, 39.5, 35.8 and 32.7 MW with 3, 6, 11 and 22 months, against 36.4 for Gridcast. Longer was not tried, because today's record starts in 2023.
  Without weather its loss was 77 MW instead of 44 (with 6 months, on 293 days). Cloud and wind did not help. Given NYISO's forecast as well it was worse alone (33.8) and added nothing to a mixture, so that version was dropped. A test that replaced everything after 10:00 on the day before with nonsense did not move its forecast by a thousandth of a megawatt.
- **Pretrained, tables:** one version.

### The rule

A mixture must beat everything it could have been without the new method. So the mixture with six methods is set against Gridcast and against the three parts with new weights. The mixture with all seven is set against those two and against the mixture with six.

It passes on 2015 to 2019 if both hold:

1. Against each of them the cut in range loss is at least 1% and the statistic at least 2.5. The statistic is the mean weekly saving over its standard error, made smaller by the project's factor of 1.3 for weeks that hang together.
2. June to August as a whole is not worse than Gridcast.

Then today's years. A mixture *carries over* if its cut is above zero in 2025 and in 2026, against each of them. The mixture with all seven must do more, because 2015 to 2019 cannot prove it: it has to pass both points once more on the days from 16 January 2025 to November 2026.

**One method alone** is called better than Gridcast if its statistic on 2015 to 2019 is at least 2.75, and its cut is above zero against the three parts with new weights and, in both of today's years, against Gridcast. The pretrained time series also needs a statistic of 2.5 from 16 January 2025 on.

With nine questions, the chance that at least one useless answer passes on 2015 to 2019 is about 3.5%. A method that fails is *not shown* to help. A gain of 2% would be missed quite often.

Everything is reported, whatever comes out. Years, seasons, levels of load, the share of hours inside the 90% range and the mean error are shown and decide nothing. So is each mixture with the [correction for mild days](mild_day_2027.md) on both sides. No method gets a second version on these years.

**Why a method does better or worse** is looked at after the results, and is marked as such: how alike its misses are to Gridcast's, how much it leans on NYISO's forecast, and how much of the past it needs.

### Changed before any score

An independent check read the plan and the code while only 2011 to 2014 had been forecast. It found no use of anything known too late: it replaced the load from 09:00 on for 13 days, among them clock changes, and no input moved. It found these faults, which were repaired before anything was made for later years:

- New weights alone already reach a cut of 1% on 2015 to 2019. A mixture now needs that cut against them as well, and must stay above zero against them in today's years.
- The mixture with the pretrained series was only set against Gridcast, so it could have passed on the gain of the other six methods. It is now also set against the mixture without the series.
- On the days from 16 January 2025 the plan asked for a 95% interval above zero. With no gain at all, that happens in 7% of cases. It now asks for the same statistic as on the older years.
- The program now stops if a forecast is missing, and the weights cannot be changed once 2015 to 2019 has been judged.
