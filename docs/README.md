# The pages in this folder

Find a question below, read its answer in the line, and open the page for the evidence and the limits. A new page gets a line here.

"Better by 5%" means a range loss 5% lower, and brackets are 95% intervals, unless a line says otherwise. [Range loss and the other terms](all_cases.md#words-used-here) are explained once for all pages.

## How the forecasts work

The forecasts of 21:00 and 06:00 are described on their pages [below](#rules-fixed-before-2027), with their rules.

| Page | In short |
|---|---|
| [Load model notes](load_model.md) | The main forecast, made at 10:00 for the next day. Mean error January to November 2026: 119 MW, NYISO's 130. No measurable gain in summer |
| [The load forecast as data assimilation](data_assimilation.md) | The *filter*, another forecast of 10:00: a Kalman filter with sampled parameters. Weaker than the main one in 2024 and 2025, established only for 2025 |
| [Data](../data/README.md) | The folders, the sources with their terms, and the traps in the data |

## How they run

| Page | In short |
|---|---|
| [Reproduce the results](reproduce.md) | Setup, the commands behind the numbers on the front page, the daily programs, and the rules the code enforces |
| [Alerts, copies and recovery](daily_run.md) | The scheduled tasks and their hours, who notices a failure, what is kept twice, and what to do after losing the disk |
| [Linux container](container.md) | Made the first two saved days again, byte for byte. On 26 December 2026 the rule for moving the daily run was not met |
| [Daily run in shadow on Linux](shadow_run.md) | Gave the same forecasts as Windows on one live day. Inputs were equal only up to rounding. The rule for a move allows that since 28 December 2026 and asks for the seven newest shared days, every one of them, so the official run stays on Windows for now. A trial runs on Amazon beside it |
| [The app](../app/README.md) | What it shows, how to run it and put it on Amazon, and what is not done |
| [The first web page](../demo/README.md) | Example forecasts with made-up numbers. How to run it and where it is online |

## Rules fixed before 2027

These pages say how 2027 will be judged. Their rules are not reworded; anything added carries its date. No final score comes before 1 March 2028.

| Page | What it judges |
|---|---|
| [What is under test in 2027](under_test.md) | Nothing by itself. It names what is fixed for the three forecasts and the mix beside them, what is not, and how to find that version by its tag and checksums |
| [Daily load forecasts: the 2027 test](../forecasts/README.md) | Whether the frozen main forecast beats the stronger simple rule and, as a second question, whether the filter does. Also what the public record proves and what it does not, and the unfinished daily score shown from January 2027 |
| [One model instead of three](v2_2027_rule.md) | Whether the weather-driven model alone may replace the average of three in the next version |
| [A correction for mild days](mild_day_2027.md) | Whether a small weather correction, outside summer and on days without high load, improves the main forecast |
| [A mix with two other methods](mix_2027.md) | Whether the plain average of the weather-driven model, a neural network and a pretrained time-series model beats the main forecast |
| [Evening forecast](evening_forecast.md) | The forecast of tomorrow made from 21:00, against that of 10:00 and against a simple rule made at 21:00 |
| [Same-day forecast](today_forecast.md) | The forecast made from 06:00 for the rest of the day, against the evening forecast and against a simple rule made at 06:00 |
| [Two candidates with a fresher weather bulletin](fresher_bulletin_2027.md) | Nothing: withdrawn on 27 December 2026, before any was made. The evening and same-day forecasts now use the fresher bulletin themselves |

## Studies on past years

Roughly in the order they were made. A pass changes no forecast by itself. 2026 means January to November.

*Seen* years had been looked at many times, so a gain there confirms nothing. The older years had not been used for that study's question, though some had served another. A gain there is better evidence, but load and NYISO's forecast were different then.

| Page | Outcome | Judged on |
|---|---|---|
| [Weather corrections](load_experiments.md) | **One kept,** chosen after seeing both years. Mean error 1.8% lower in 2025, 1.9% in 2026 (no interval given). Summer is left alone | 2025 and 2026, seen |
| [Timing of a two-hour discharge](peak_timing.md) | **Stopped.** Choosing a battery's hours by Gridcast instead of NYISO's forecast did not lower the city's daily peak. It was 0.1 MW higher on average (0.24 higher to 0.04 lower) | 2025 and 2026, seen |
| [Do weekend holidays need a mark?](next_load_model.md) | **No.** They lowered load by 1.0% (-0.4 to 2.5), weekday holidays by 9.5%. There were only 16 | 2005 to 2019 |
| [Four further ideas](four_ideas.md) | **None clearly better.** Rain, snow and sun passed narrowly, by 0.5% (0.2 to 0.9). A second weather model, moving weights and a smoother learner failed | 2025 and 2026, seen |
| [School and religious days off](school_days.md) | **No mark added.** Religious days off passed, with load 2.5% lower (98.3% interval 1.0 to 4.6), but no such effect is seen since 2023. Two other groups failed | 2005 to 2019 |
| [Better in all cases?](all_cases.md) | **At 21:00 yes,** by 5.5% (3.7 to 7.4), mostly from knowing more. At 10:00 and 17:00 no | 2025 and 2026, seen |
| [A forecast made on the day itself](same_day.md) | **Better.** At 06:00, 10.6% (8.1 to 12.8) better than the evening forecast. Not established from 8,000 MW up | 2025 and 2026, seen |
| [Narrower ranges](narrow_ranges.md) | **Failed.** 1.4% (0.7 to 2.2) better over all hours, but -0.5% (-1.8 to 1.4) on days of 9,000 MW or more, where it had to be better | 2025 and 2026, seen |
| [Fresher bulletin, later forecasts](fresher_bulletin.md) | **Passed, with small gains:** evening 0.7% (0.3 to 1.1), same-day 1.5% (0.9 to 2.2), the second not from freshness alone. Both use it | 2025 and 2026, seen |
| [Fresher bulletin at 10:00](fresher_bulletin_ten.md) | **Failed.** Freshness added 0.2% (-0.1 to 0.5), and no summer gain was established | 2025 and 2026, seen |
| [How wide the range should be](range_width.md) | **No rule passed.** At 10:00 nothing needed repair, even on the busiest days. Narrower ranges at 06:00 gained 1.7% (1.4 to 2.1), but nothing in spring | 2010 to 2019, the gain on 2013 to 2019 |
| [Better weather for hot days](hot_days_weather.md) | **None of four ideas helped clearly.** The sea breeze came closest: mean daily miss 0.8% lower (-0.4 to 1.8), where 1% was asked | Summers of 2009 to 2019, then 2025 and 2026, seen |
| [Data other than weather](new_data.md) | **Nothing added.** Electricity buyers' orders gained 3.3% (98.75% interval 0.7 to 5.7), but no reliable gain in 2026. Other zones, subway riders and the United Nations week failed | 2016 to 2019, then 2025 and 2026, seen |
| [Another structure](structure.md) | **Evening: yes.** Correcting by each known hour's miss separately, now in use, was 3.5% (2.4 to 4.5) better. With new weights for the three models as well, which are not in use, it was 5.4% (4.4 to 6.5). Both together passed at 06:00 too, but are less sure on recent years. New weights alone passed narrowly; learning from all years failed | 2015 to 2019, then 2025 and 2026, seen |
| [Evening forecast, each hour by itself](evening_hourly.md) | **Passed,** and in use: 5.2% (3.3 to 7.0) better than the evening forecast before it. Not established in spring and autumn. The same-day forecast gains nothing certain, and is probably a little worse in autumn | 2025 and 2026, seen |
| [Other forecasting methods](other_methods.md) | **None of seven is better by itself; all mixed in are:** 11.4% (9.4 to 13.5), and 5.8% (3.5 to 7.9) on recent days. One mark was missed: the pretrained model's own share is not shown there. A simpler mix is [recorded in 2027](mix_2027.md) | 2015 to 2019, then 2025 and 2026, seen |
| [Extreme demand](extreme_days.md) | **One of three ideas passed.** That simpler mix was 10.7% (7.1 to 14.0) better on 216 busy days. A shift for busy days and wider ranges on difficult days failed, though the 90% range held only 78% of hours when the methods disagreed. Nothing tested would have mended the errors of 2026 | 2003 to 2008, no forecast scored before |
| [Everything that passed, put together](together.md) | Plan of 28 December 2026: the mix with the corrections for mild days, rain, snow and sun, at 10:00, 21:00 and 06:00. No result yet | 2016 to 2019, 2025 and 2026, all seen |
| [Ranges that widen on disagreement](disagreement.md) | **Not worth a test in 2027.** On days when the three methods of the mix disagree, the range loss falls by 2 to 3%. Over all days the best candidate gained 1.0% and 0.6% in old years and nothing since January 2025 (-0.7 to 0.7), and a test would most likely not have answered | 2003 to 2019 and January 2025 to November 2026, all seen before |
| [What each part of the forecast adds](what_each_part_adds.md) | **A measurement, not a test.** In 2025 and 2026 the mean error at 10:00 was 14.8 MW (10.3 to 19.7) below NYISO's, about half of it by a fixed correction for each hour. Past misses, NYISO's other forecasts, the boosted trees and any gain in those two summers are not established. On 2015 to 2019 weather was the largest part | 2025 and 2026, seen, and 2015 to 2019 |
| [Why a simple correction works](why_simple_works.md) | **An explanation, not a test.** One number added at every hour, 57 MW, does almost as well as 24 (7.5 and 7.7 MW), because NYISO's forecast has been about 1% too low outside summer. Why it is too low was not found. Until May 2016 the fault was another, a daily curve about 12 minutes late | 2005 to 2020 and 2023 to November 2026, all seen before |
| [Each holiday by itself](each_holiday.md) | **Failed, narrowly.** A mark for each holiday and each kind of day off school lowered the range loss by 2.6% (0.7 to 4.6) on those days, but the statistic was 1.9 where 2.0 was asked. The page also takes apart the miss of Christmas 2026, half of which was already in NYISO's forecast | 2015 to 2019, then 2025 and 2026, seen |
| [The days around a holiday](holiday_windows.md) | **Failed.** Around five holidays the city uses the same or up to 3% less electricity, not more. Heavy rain raises use, by about 1% and on days off by 2%, but no more than that around a holiday. Marks for these days, with or without storms and heat, made the forecast 0.2% worse there, where 2% better was asked | 2003 to 2008 and 2010, then 2025 and 2026, seen |
| [More weather data on heavy weather days](heavy_weather.md) | **One of four passes:** the forecast of rain and snow cuts the range loss at 10:00 by 3.2% (1.5 to 5.0) on heavy weather days, part of it a plain correction. Weather fetched more often, more stations, and rain and thunder during the day are not established | 2015 to 2019 |
| [A forecast updated at noon](noon_forecast.md) | **Passes:** for 13:00 to 23:00 it cuts the range loss of the 06:00 forecast by 23.1% (20.3 to 25.9), and leads NYISO's forecast updated at noon by 16.5% (14.5 to 18.6), or by 9.1% at its strongest. It does not run | 2005 to 2008 |

## Feasibility and the battery

| Page | In short |
|---|---|
| [Phase 0 feasibility report](feasibility_report.md) | Why this project, and the battery tests. Price forecasts for the next few hours added 4.5% (1.7 to 8.2) to simulated 2025 earnings, against bids from day-ahead prices alone and without wear. That is not provably more than a simple bidding rule adds |
