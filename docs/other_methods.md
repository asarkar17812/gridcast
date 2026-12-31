# Other forecasting methods, alone and mixed into Gridcast

*Plan and results of 27 December 2026. The [plan was on GitHub](#when-the-plan-was-uploaded) before the first scores. 2025 and 2026 had been looked at many times. Shortened and given a figure on 31 December 2026; no result was changed.*

**The answer:** none of seven other methods is better than Gridcast by itself. Mixed into it, they make the forecast of 10:00 better, by 5.8% (3.5 to 7.9) from January 2025 to November 2026. One mark of the plan was missed: on these recent days it is not shown that one of the two most useful methods, the pretrained one, adds anything to the rest.

<img src="images/other_methods.svg" width="820" alt="Chart. None is better alone. Mixed in, they help. How much lower the range loss was than that of Gridcast, the frozen model of three parts. 2025 and 2026 had been seen many times. The other four methods did worse alone. In brackets: 95% intervals. Alone, 2015 to 2019: best three: Neural network: −2.3% (−5.8 to 1.2). Pretrained on time series: −3.4% (−7.9 to 1.1). Quantile regression: −4.1% (−5.8 to −2.4). All seven mixed into Gridcast: 2015 to 2019, the pretrained model may have seen these years: 11.4% (9.4 to 13.5). January 2025 to November 2026: 5.8% (3.5 to 7.9). The mark that was missed: All seven against six, without the pretrained time series, since January 2025: 2.6% (−0.5 to 6.4).">

"Gridcast" is here the [frozen model](words.md#the-forecasts). The [other words](words.md) are explained there too.

**Why it helps:** the two methods that matter miss on other days than Gridcast does. One is a neural network. The other was trained beforehand on public time series and never sees NYISO's forecast.

**What followed:** [an equal mix of three methods](#how-to-mix-them-into-gridcast), now part of the forecast of record for 2027. It was put together after these results, so they do not test it. The [busiest days of 2003 to 2008](extreme_days.md) did, and 2027 will.

## Results

### Each method by itself

Cut in range loss against Gridcast. A minus means worse.

| Method | 2015 to 2019 | 2025 and 2026 | Misses alike, old and recent years |
|---|---|---|---|
| Similar days | -11.1% (-12.7 to -9.6) | -4.6% (-6.8 to -2.5) | 0.97, 0.99 |
| Random forest | -6.6% (-7.9 to -5.3) | -3.8% (-5.8 to -1.8) | 0.97, 0.97 |
| Quantile regression | -4.1% (-5.8 to -2.4) | -3.1% (-4.9 to -1.3) | 0.94, 0.96 |
| **Neural network** | -2.3% (-5.8 to 1.2) | 0.7% (-3.2 to 4.4) | **0.87, 0.91** |
| Network without NYISO | -40.8% (-48.6 to -33.2) | -65.5% (-85.1 to -49.3) | 0.57, 0.55 |
| Pretrained, tables | -9.6% (-12.7 to -6.6) | -9.7% (-14.6 to -5.2) | 0.82, 0.89 |
| **Pretrained, time series** | -3.4% (-7.9 to 1.1) | -11.4% (-17.5 to -6.0) | **0.64, 0.73** |
| *Gridcast's weather-driven part* | 2.4% (1.2 to 3.6) | -0.3% (-1.7 to 1.1) | 0.97, 0.99 |
| *The stronger simple rule* | -13.8% (-15.4 to -12.2) | -6.8% (-8.7 to -5.0) | 0.97, 0.99 |

*Misses alike* is the correlation between a method's misses and Gridcast's: at 1 they always miss together. 43,823 hours of 2015 to 2019 and 16,765 of 2025 to November 2026. Gridcast's own range loss is 36.2 and 32.3 MW.

### The mixtures

| Cut in range loss | 2015 to 2019 | Statistic | From 16 January 2025 | Statistic |
|---|---|---|---|---|
| **With all seven**, against Gridcast | **11.4% (9.4 to 13.5)** | 7.1 | **5.8% (3.5 to 7.9)** | 3.3 |
| against the three parts with new weights | 8.4% (6.6 to 10.3) | 5.9 | 5.2% (3.0 to 7.2) | 3.1 |
| against the mixture with six | 4.2% (2.8 to 5.6) | 4.2 | 2.6% (-0.5 to 6.4) | **1.0** |
| **With six methods**, against Gridcast | **7.5% (6.1 to 9.0)** | 7.2 | 3.3% (0.0 to 6.0) | 1.6 |
| against the three parts with new weights | 4.4% (3.2 to 5.7) | 5.1 | 2.7% (-0.4 to 5.2) | 1.4 |
| *Half Gridcast, half pretrained* | 8.1% (6.1 to 10.2) | 5.3 | 2.6% (0.1 to 5.0), all of 2025 and 2026 | 1.5 |

"Six" leaves out the pretrained time series. **By [the plan's rule](#the-rule):**

- **2015 to 2019:** both mixtures pass every mark.
- **With all seven, recent days:** better than Gridcast and than new weights alone, in both years and in summer. It misses one mark: against the mixture with six its statistic had to be 2.5. So the credit cannot be given to the pretrained series.
- **With six, recent days:** does not carry over. It was 0.3% worse than Gridcast in 2025 and 7.1% better in 2026.
- **No method by itself** is better than Gridcast.

The mixture with all seven lowered the mean error from 122.9 to 108.5 MW on 2015 to 2019, and from 110.6 to 104.3 on 2025 and 2026.

<details><summary>How much each method counts in the mixtures</summary>

| Weights, fixed on 2011 to 2014 | Weather-driven part | Linear part | Neural network | Network without NYISO | Pretrained, tables | Pretrained, time series |
|---|---|---|---|---|---|---|
| With six methods | 0.51 | 0 | 0.31 | 0.11 | 0.07 | not offered |
| With all seven | 0.30 | 0 | 0.28 | 0 | 0.01 | 0.41 |
| *Three parts, new weights* | 0.76 | 0.24 | | | | |

Boosted trees, similar days, the random forest and quantile regression got no weight.

</details>

### Case by case

In recent years the mixture with all seven beat Gridcast in all [ten cases](words.md), which nothing tried before at 10:00 had done. But two of the ten intervals still hold zero, 2025 and September to November, and two more come close to it.

<details><summary>Years, seasons and levels of peak load</summary>

| Case | 2015 to 2019 | 2025 and January to November 2026 |
|---|---|---|
| First year to last | 16.9, 12.4, 8.7, 12.3 and 5.6% | 3.4% (-0.3 to 6.5) and 8.0% (5.2 to 11.1) |
| December to February | 12.9% (8.8 to 17.1) | 8.5% (4.3 to 12.4) |
| March to May | 12.9% (9.5 to 16.5) | 6.3% (0.3 to 12.1) |
| June to August | 9.6% (6.5 to 12.6) | 6.4% (3.5 to 9.0) |
| September to November | 12.2% (6.3 to 17.6) | 0.7% (-5.9 to 6.4) |
| Peak below 7,000 MW | 12.0% (9.3 to 14.7) | 5.0% (1.9 to 8.1) |
| 7,000 to 8,000 MW | 11.8% (7.9 to 15.8) | 5.9% (2.5 to 9.5) |
| 8,000 to 9,000 MW | 10.9% (6.8 to 15.1) | 4.7% (0.2 to 8.5) |
| 9,000 MW or more | 9.8% (4.7 to 14.6) | 10.0% (3.1 to 15.0) |
| *5% of hours forecast highest* | 8.1% (2.8 to 12.6) | 10.1% (5.6 to 13.9) |

</details>

- With the [correction for mild days](mild_day_2027.md) on both sides the cut is 11.0% (9.0 to 13.1) and 5.0% (2.5 to 7.3).
- Its 90% range holds 93.0 and 92.3% of hours, a little too many. Gridcast's holds 91.4 and 89.4%.

## Why

*Looked at after the results.*

- **Two forecasts help each other when they miss on different days.** If the misses of two equally good ones have a correlation of 0.97, averaging takes less than 1% off the typical miss (root mean square). At 0.64 it takes off 9%.
- **Most other methods miss together with Gridcast.** Like Gridcast they start from NYISO's forecast, so what NYISO could not foresee, they all miss.
- **The two that help are different.** The network has the same inputs but learns the whole day at once. The pretrained series never sees NYISO's forecast: it carries on the load of the last 22 months, given the weather.
- **Being different is not enough.** The network without NYISO is as independent, but 41 to 66% worse, so it is of little use.
- **The gain comes on days when NYISO is far off:** 15.2% and 10.7%, old and recent years, on the third of days with NYISO's largest misses. On the third with the smallest it is 0.9% and -4.5%. Those days are only known afterwards.
- **It is largest from midnight to 06:00,** 15.5 and 8.8%. After that it is 9 to 13% and about 5%.
- **It is the middle that improves.** With Gridcast's own range around it, the mixture's middle already gives 9.9% of the 11.4 and 4.9% of the 5.8.

**What weakens them:**

- **The network wants a long record.** Fitted on 24 months instead of 36, its range loss was 4.5% higher in 15 test months of 2015 to 2019, that of the weather-driven part 0.2%. Today's record starts in February 2023, and the network was worse than Gridcast in 2025 (-5.5%) and better in 2026 (6.5%).
- **Heat beyond its experience.** In the week of 23 to 29 June 2025 the network without NYISO was up to 1,650 MW too low. That one week made 69% of the lead of all seven over six in recent years. Without it the pretrained series adds 0.9% (-1.0 to 2.6) to the six. The mixture's lead over Gridcast hardly depends on it: 5.4% without that week.
- **The pretrained series lost ground.** Against Gridcast it was 3.4% worse on 2015 to 2019 and 11.4% worse on 2025 and 2026, most of all from September to November (-31%).

**Had the pretrained model seen the old years?** It cannot be told. Its lead over the network without NYISO did not clearly change in July 2015, when the public data it learnt from begin. But a head start of a tenth would go unnoticed. That is why the recent days decide.

## How to mix them into Gridcast

Five of the seven can be left out. These smaller mixtures were made *after the results*, so they show the way and prove nothing.

| Mixture | 2015 to 2019 | From 16 January 2025 | 2025 and 2026 apart | June to August, recent |
|---|---|---|---|---|
| Weather-driven part 0.63, neural network 0.37 | 6.6% (5.3 to 8.0) | 4.2% (2.5 to 6.0) | 1.5 and 6.7% | 2.0% (-0.7 to 4.4) |
| The same two and the pretrained series: 0.30, 0.29, 0.41 | 11.4% (9.3 to 13.5) | 5.8% (3.5 to 8.0) | 3.3 and 8.1% | 6.4% (3.5 to 9.0) |
| **The same three, a third each** | 11.5% (9.7 to 13.4) | 6.5% (4.5 to 8.4) | 3.9 and 8.9% | 6.3% (3.7 to 8.4) |

- **Average the seven levels one by one,** with fixed weights. A third each does as well as fitted weights, and [weights that follow recent results](four_ideas.md) gained nothing before.
- **The cost is small:** about 5 seconds a day for the pretrained series, on one processor core, and 25 seconds a month to refit the network. Both need the PyTorch package, which the daily run does not have. The pretrained model is free to use (Apache 2.0) and is kept at one fixed version.
- **What follows:** the average of the three, a third each, is proposed as a candidate for the next version. It has to prove itself on days that nobody has seen. The frozen model stays as it is through 2027. *Added on 27 December 2026:* [the rule and the program](mix_2027.md) for the days of 2027. *Added on 28 December 2026:* it is now part of the [forecast of record for 2027](combined_2027.md).

## What this does not show

- **How it does live.** The load here is NYISO's final version. The pretrained series reads load directly, so later corrections could favour it. Their size could not be measured.
- **That 2025 is settled.** By itself that year gives 3.4% (-0.3 to 6.5), and September to November 2025 was worse than Gridcast.
- **That the gain is 11%.** On 2015 to 2019 the pretrained model may have had help, Gridcast stands in with [older weather bulletins](range_width.md) and three years of training, and its three parts gain 3.3% there from new weights alone. The recent 5.8% is the better guess.
- **That the evening forecast gains as well.** It starts from the forecast of 10:00 and corrects it by the load of the day. A mixture under it was not tried. *Added on 31 December 2026:* it was [tried the next day](next_ideas.md).
- **That larger pretrained models would do better.** Only the version with 46 million parameters was tried in full. The larger ones are too slow here.
- **That these years can be used again.** 2015 to 2019 is now used for this question too.

## How it was checked

Two independent checks were made.

- **The first** read the plan and the code before any later year was forecast. It led to the [amendment](#changed-before-any-score).
- **The second** recomputed every main figure with code of its own and got the same. It also made 20 saved forecasts again, four of them for clock changes, from inputs in which everything after 10:00 had been replaced with nonsense. None moved by more than 0.0002 MW. With blocks of four weeks instead of one, the interval for the recent days is 3.4 to 7.9%. The parts on the hot week, the shorter record and the range come from it. While looking for NYISO's values in tracked files, it printed one monthly average that pools 2022 to 2026, from a public file of the app. Nothing was chosen from it.

The published scores of Gridcast for 2025 and 2026 came out exactly. The figures are in `data/audit/other_methods.json`, except those from the second check.

<details><summary>How to make this again: about three hours on four processor cores</summary>

It needs Python 3.12 with packages that Gridcast does not use:

```
pip install torch==2.16.0 chronos-forecasting==3.0.0 tabicl==2.2.1 scikit-learn==1.10.0 lightgbm==4.7.0 pandas==2.3.3 scipy pyarrow requests
python scripts/older_years.py download      # then inputs and forecasts
python scripts/other_methods.py fit old     # then fit recent, pretrained old and pretrained recent
python scripts/other_methods.py develop     # then judge (once), recent and after
```

</details>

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

### When the plan was uploaded

The main branch holds the plan and the results in one commit. The single steps are in [pull request 25](https://github.com/asarkar17812/gridcast/pull/25/commits). GitHub received them on 27 December 2026, New York time:

- **09:35:** [the plan](https://github.com/asarkar17812/gridcast/commit/b6e035422d817f8b6d8e4ea051e1cdbf532c2d09), with the script and its tests.
- **09:55:** [its amendment](https://github.com/asarkar17812/gridcast/commit/8856fffc5b21ad270f073ed7f9faae7d6200cfed), described below.
- **10:07:** [the weights of the mixtures](https://github.com/asarkar17812/gridcast/commit/6b0674d2e207fe773b9f5269a8d356bedb5e637e), chosen on 2011 to 2014.
- **12:06:** [the first scores](https://github.com/asarkar17812/gridcast/commit/4b62bbbba758295b2b0bc0eb471ea37ba82f5bc7) of 2015 to 2019, and those of 2025 and 2026.

GitHub shows this order, but not that these scores did not exist earlier. That is our own statement.

### Changed before any score

An independent check read the plan and the code while only 2011 to 2014 had been forecast. It found no use of anything known too late: it replaced the load from 09:00 on for 13 days, among them clock changes, and no input moved. It found these faults, which were repaired before anything was made for later years:

- New weights alone already reach a cut of 1% on 2015 to 2019. A mixture now needs that cut against them as well, and must stay above zero against them in today's years.
- The mixture with the pretrained series was only set against Gridcast, so it could have passed on the gain of the other six methods. It is now also set against the mixture without the series.
- On the days from 16 January 2025 the plan asked for a 95% interval above zero. With no gain at all, that happens in 7% of cases. It now asks for the same statistic as on the older years.
- The program now stops if a forecast is missing, and the weights cannot be changed once 2015 to 2019 has been judged.
