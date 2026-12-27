# The pages in this folder

Find a question below, read its answer in the line, and open the page for the evidence and the limits. A new page gets a line here.

"Better by 5%" means a range loss 5% lower, and brackets are 95% intervals, unless a line says otherwise. [Range loss and the other terms](all_cases.md#words-used-here) are explained once for all pages.

## How the forecasts work

| Page | In short |
|---|---|
| [Load model notes](load_model.md) | The main forecast, made at 10:00 for the next day. Mean error January to November 2026: 119 MW, NYISO's 130. No measurable gain in summer |
| [The load forecast as data assimilation](data_assimilation.md) | The *filter*, another forecast of 10:00: a Kalman filter with sampled parameters. Weaker than the main one in 2024 and 2025, established only for 2025 |
| [Data](../data/README.md) | The folders, the sources with their terms, and the traps in the data |

## How they run

| Page | In short |
|---|---|
| [Reproduce the results](reproduce.md) | Setup, the commands behind every number on the front page, the daily programs, and the rules the code enforces |
| [Alerts, copies and recovery](daily_run.md) | The scheduled tasks and their hours, who notices a failure, what is kept twice, and what to do after losing the disk |
| [Linux container](container.md) | Made the first two saved days again, byte for byte. On 26 December 2026 the rule for moving the daily run was not met |
| [Daily run in shadow on Linux](shadow_run.md) | Gave the same forecasts as Windows on one live day. Inputs were equal only up to rounding, so the official run stays on Windows |
| [The app](../app/README.md) | What it shows, how to run it and put it on Amazon, and what is not done |
| [The first web page](../demo/README.md) | Example forecasts with made-up numbers. How to run it and where it is online |

## Rules fixed before 2027

These pages say how 2027 will be judged. Their rules are not reworded; anything added carries its date. No final score comes before 1 March 2028.

| Page | What it judges |
|---|---|
| [What is under test in 2027](under_test.md) | Nothing by itself: one page that names what is fixed for each of the three forecasts, what is not, and how to find that version by its tag and checksums |
| [Daily load forecasts: the 2027 test](../forecasts/README.md) | Whether the frozen main forecast beats the stronger simple rule. Also what the public record proves and what it does not, and the unfinished daily score shown from January 2027 |
| [One model instead of three](v2_2027_rule.md) | Whether the weather-driven model alone may replace the average of three in the next version |
| [A correction for mild days](mild_day_2027.md) | Whether a small weather correction, outside summer and on days without high load, improves the main forecast |
| [A mix with two other methods](mix_2027.md) | Whether the weather-driven model, a neural network and a pretrained time-series model, a third each, beat the main forecast |
| [Evening forecast](evening_forecast.md) | The forecast of tomorrow made from 21:00, against that of 10:00 and against a simple rule made at 21:00 |
| [Same-day forecast](today_forecast.md) | The forecast made from 06:00 for the rest of the day, against the evening forecast and against a simple rule made at 06:00 |
| [Two candidates with a fresher weather bulletin](fresher_bulletin_2027.md) | Nothing: withdrawn on 27 December 2026, before any was made. The evening and same-day forecasts now use the fresher bulletin themselves |

## Studies on years already seen

In the order they were made. They are exploratory: most use 2025 and 2026, which had been looked at before, so a gain there confirms nothing.

| Page | Outcome |
|---|---|
| [Weather corrections](load_experiments.md) | The one kept, chosen after seeing both years, cut the mean error by 1.8% in 2025 and 1.9% in 2026. It leaves summer alone |
| [Timing of a two-hour discharge](peak_timing.md) | **Stopped.** Choosing a battery's hours by Gridcast instead of NYISO's forecast did not lower the city's peak: -0.1 MW (-0.24 to 0.04) |
| [Do weekend holidays need a mark?](next_load_model.md) | **No.** In 2005 to 2019 they lowered load by 1.0% (-0.4 to 2.5), weekday holidays by 9.5% |
| [Four further ideas](four_ideas.md) | **None clearly better.** Rain, snow and sun passed narrowly, by 0.5% (0.2 to 0.9). A second weather model, moving weights and a smoother learner failed |
| [School and religious days off](school_days.md) | **No mark added.** Religious days off passed the rule, with load about 2% below NYISO's forecast in 2005 to 2019, but not since 2023 |
| [Better in all cases?](all_cases.md) | At 10:00 and 17:00, no. At 21:00 yes, by 5.5% (3.7 to 7.4). Led to the evening forecast |
| [A forecast made on the day itself](same_day.md) | At 06:00, 10.6% (8.1 to 12.8) better than the evening forecast, not established at the highest loads. Led to the same-day forecast |
| [Narrower ranges](narrow_ranges.md) | **Failed.** 1.4% (0.7 to 2.2) better over all hours, but -0.5% (-1.8 to 1.4) on days of 9,000 MW or more, where it had to be better |
| [Fresher bulletin, later forecasts](fresher_bulletin.md) | Passed, with small gains: evening 0.7% (0.3 to 1.1), same-day 1.5% (0.9 to 2.2). Both forecasts use it from their first day that counts |
| [Fresher bulletin at 10:00](fresher_bulletin_ten.md) | **Failed.** Freshness added 0.2% (-0.1 to 0.5), and the summer gain was not established |
| [How wide the range should be](range_width.md) | **No rule passed.** On forecasts made again for 2010 to 2019 the ranges of 10:00 were right, also on the busiest days. Narrower ranges at 06:00 gained 1.7% (1.4 to 2.1), but nothing in spring |
| [Better weather for hot days](hot_days_weather.md) | **None of four ideas helped clearly.** More weather models forecast the weather better, but not the load. The sea breeze gave 0.8% (-0.4 to 1.8) in 2009 to 2019, below the mark of 1% |
| [Data other than weather](new_data.md) | **Nothing added.** What electricity buyers had ordered cut 3.3% (98.75% interval 0.7 to 5.7) in 2016 to 2019, but showed no reliable gain in 2026. Other zones, subway riders and the United Nations week failed |
| [Another structure](structure.md) | **Evening: yes.** A gain for every known hour, with new weights, was 5.4% (4.4 to 6.5) better on 2015 to 2019, years the model had not seen. At 06:00 it passed but is less sure on recent years. New weights passed narrowly, and learning from all years failed |
| [Evening forecast, each hour by itself](evening_hourly.md) | **Passed.** With the bulletin of 19:00 it is 5.2% (3.3 to 7.0) better than the evening forecast as it runs today, in all ten cases. The same-day forecast on top of it is about as good as before, and probably a little worse in autumn. The evening forecast uses it since 27 December 2026 |
| [Other forecasting methods](other_methods.md) | **None of seven is better by itself. Mixed in, they are:** 11.4% (9.4 to 13.5) better at 10:00 on 2015 to 2019 and 5.8% (3.5 to 7.9) since January 2025, in all ten cases. A neural network and a pretrained time-series model do most of it. One mark of the plan was missed, so a mixture is proposed as a candidate and nothing has changed |
| [Extreme demand](extreme_days.md) | **One of three ideas passes.** On 216 busy days of 2003 to 2008, not scored before, the mixture of three methods is 10.7% (7.1 to 14.0) better. A shift for busy days and wider ranges on difficult days failed. Ranges are too narrow when the methods disagree, and errors like those of 2026 would not have been mended |
| [What each part of the forecast adds](what_each_part_adds.md) | At 10:00, 14.8 MW (10.3 to 19.7) less mean error than NYISO on 2025 and 2026. About half is a fixed correction for each hour, then weather 3.4, calendar 1.6 and newest load 1.4. Past misses, NYISO's other forecasts and the boosted trees add nothing established. Seen load does most of the work at 21:00 and 06:00 |

## Feasibility and the battery

| Page | In short |
|---|---|
| [Phase 0 feasibility report](feasibility_report.md) | Why this project, and the battery tests. Price forecasts added 4.5% (1.7 to 8.2) to simulated 2025 earnings, not provably more than a simple rule |

The battery also appears in the [timing study](peak_timing.md) above.
