# The pages in this folder

Start with the main forecast: [what makes it from 2027 on](combined_2027.md), [what the frozen model behind it does](load_model.md), [when to trust it](load_model.md#when-to-trust-it) and [why summer is hard](load_model.md#why-summer-is-hard). Then see [what else was tried](#studies-on-past-years).

"Better by 5%" means a [range loss](all_cases.md#words-used-here) 5% lower, and brackets are 95% intervals, unless a line says otherwise.

## How the forecasts work

The [forecast of record for 2027](combined_2027.md) and the [evening](evening_forecast.md), [same-day](today_forecast.md) and [noon](noon_2027.md) forecasts are explained with their rules.

| Page | In short |
|---|---|
| [Load model notes](load_model.md) | The model frozen on 24 December 2026, made at 10:00 for the next day. In 2027 it is the backup of the [forecast of record](combined_2027.md). Average miss January to November 2026: 119 megawatts (MW), against 130 for the grid operator, NYISO. No measurable gain in summer. On very hot days, no better than NYISO's, possibly worse |
| [The filter, by data assimilation](data_assimilation.md) | Another forecast made at 10:00: a Kalman filter with sampled parameters. Weaker than the main one in 2024 and 2025, established only for 2025 |
| [Demand in each district](local_demand.md) | Splits the city's forecast over 58 community districts, as an estimate. How much each uses was tested on measured use, the hours can't be |
| [Data](../data/README.md) | Folders, sources with their terms, and traps in the data |

## How they run

| Page | In short |
|---|---|
| [Reproduce the results](reproduce.md) | Setup, commands behind the front page's numbers, daily programs, and rules the code enforces |
| [Alerts, copies and recovery](daily_run.md) | The Windows tasks, used until 30 December 2026 and kept as the way back: alerts, second copies, and recovery after losing the disk |
| [Linux container](container.md) | Made the first two saved days again, byte for byte |
| [Daily run in shadow on Linux](shadow_run.md) | Same forecasts as Windows on one live day, inputs equal up to rounding. The first step of the move to Amazon |
| [All daily jobs on Amazon](amazon.md) | Where the official forecasts are made since 30 December 2026: the schedule, the sign-in to GitHub, copies, alarms, and what to do when one comes |
| [The app](../app/README.md) | What it shows, how to run it and put it on Amazon, and what is not done |
| [The first web page](../demo/README.md) | Four invented days beside the real 2026 scores and record. How to run it |

## Rules fixed before 2027

These rules are not reworded; anything added carries its date. No final score comes before 1 March 2028.

| Page | What it judges |
|---|---|
| [What is under test in 2027](under_test.md) | Nothing itself. It lists what is fixed for each forecast, and how to find that version |
| [The forecast of record](combined_2027.md) | The improved forecasts of 10:00, 21:00 and 06:00, which take the place of the frozen model's from 1 January 2027, and when the frozen ones stand in |
| [The 2027 test](../forecasts/README.md) | Whether the forecast of record for 10:00 beats the stronger simple rule and, as a second question, whether the filter does. Also the unfinished daily score, and what the record does not prove |
| [One model instead of three](v2_2027_rule.md) | Whether the weather-driven model alone may replace the average of three in the next version |
| [A correction for mild days](mild_day_2027.md) | Whether a small weather correction, outside summer and on days without high load, improves the main forecast |
| [A mix with two other methods](mix_2027.md) | Whether the plain average of the weather-driven model, a neural network and a pretrained time-series model beats the frozen model's forecast |
| [Evening forecast](evening_forecast.md) | The frozen model's forecast of tomorrow made from 21:00, against that of 10:00 and a simple rule made at 21:00. The forecast of record is judged by the same rule |
| [Same-day forecast](today_forecast.md) | The frozen model's forecast of today made from 06:00, against the evening forecast and a simple rule made at 06:00. The forecast of record is judged by the same rule |
| [Noon forecast](noon_2027.md) | The forecast of today made from 12:00, against that of 06:00 and a simple rule brought up to date at noon |
| [Two candidates with a fresher bulletin](fresher_bulletin_2027.md) | Nothing: withdrawn on 27 December 2026, before any was made. The two later forecasts now use that bulletin |

## Studies on past years

A pass changes no forecast by itself. 2026 means January to November.

*Seen* years had been looked at many times, so a gain there confirms nothing. Older years, new to the question if not to other studies, are better evidence. But load and NYISO's forecast were different then.

| Question | Outcome | Judged on |
|---|---|---|
| [Do weather corrections help?](load_experiments.md) | **One kept,** chosen after seeing both years. Mean error 1.8% lower in 2025, 1.9% in 2026 (no interval). It leaves summer alone | 2025–2026, seen |
| [Does Gridcast time a battery better?](peak_timing.md) | **Stopped.** In a simulation, hours chosen by Gridcast, not NYISO's forecast, left the city's daily peak 0.1 MW higher on average (0.24 higher to 0.04 lower) | 2025–2026, seen |
| [Should weekend holidays be marked?](next_load_model.md) | **No.** On all 16, load was 1.0% lower (-0.4 to 2.5) | 2005–2019 |
| [Do four further ideas help?](four_ideas.md) | **None clearly.** Rain, snow and sun passed narrowly, by 0.5% (0.2 to 0.9) | 2025–2026, seen |
| [Should school and religious days off be marked?](school_days.md) | **Not now.** Religious days off passed, with load 2.5% lower (98.3% interval 1.0 to 4.6), but no such effect is seen since 2023 | 2005–2019 |
| [Can the forecast be better in all cases?](all_cases.md) | **At 21:00 yes,** by 5.5% (3.7 to 7.4), mostly from knowing more. At 10:00 and 17:00 no | 2025–2026, seen |
| [Is a forecast made on the day better?](same_day.md) | **Yes.** At 06:00, 10.6% (8.1 to 12.8) better than the evening forecast, not established from 8,000 MW up. A simple rule gets over half of that; no lead over it is established in summer | 2025–2026, seen |
| [Should same-day ranges be narrower?](narrow_ranges.md) | **Failed.** Better by 1.4% (0.7 to 2.2) over all hours, but not on days of 9,000 MW or more (-0.5%, -1.8 to 1.4) | 2025–2026, seen |
| [Does a fresher weather bulletin help later forecasts?](fresher_bulletin.md) | **Passed, with small gains:** evening 0.7% (0.3 to 1.1), same-day 1.5% (0.9 to 2.2), the second not from freshness alone | 2025–2026, seen |
| [Does it help at 10:00?](fresher_bulletin_ten.md) | **Failed.** Freshness added 0.2% (-0.1 to 0.5) | 2025–2026, seen |
| [How wide should the range be?](range_width.md) | **No rule passed.** At 10:00 the widths needed no repair: on 2026's busiest days the middle was too high. Narrower ranges at 06:00 gained 1.7% (1.4 to 2.1), but nothing in spring | 2010–2019; the gain, 2013–2019 |
| [Does more weather data help on hot days?](hot_days_weather.md) | **None of four ideas clearly.** The sea breeze came closest: mean daily miss 0.8% lower (-0.4 to 1.8), where 1% was asked | Summers 2009–2019; 2025–2026, seen |
| [Does data other than weather help?](new_data.md) | **Nothing added.** Electricity buyers' orders gained 3.3% (98.75% interval 0.7 to 5.7), but nothing reliable in 2026 | 2016–2019; 2025–2026, seen |
| [Does another structure help?](structure.md) | **Evening: yes.** Correcting by each known hour's miss separately, now in use, gained 3.5% (2.4 to 4.5) | 2015–2019; 2025–2026, seen |
| [Does that hold with the fresher bulletin?](evening_hourly.md) | **Passed:** 5.2% (3.3 to 7.0) better than the evening forecast before it. Not established in spring and autumn, nor for the same-day forecast | 2025–2026, seen |
| [Are other forecasting methods better?](other_methods.md) | **None of seven by itself; all mixed in are:** 5.8% (3.5 to 7.9) since 16 January 2025. On 2015–2019, which a pretrained model may have seen, it was 11.4% (9.4 to 13.5). One criterion was missed | 2015–2019; 2025–2026, seen |
| [Can extreme demand be forecast better?](extreme_days.md) | **One of three ideas passed.** The [mix recorded in 2027](mix_2027.md) was 10.7% (7.1 to 14.0) better on 216 busy days. Nothing tested would have mended 2026's errors | 2003–2008, not scored before |
| [Do the parts that passed work together?](together.md) | **Yes.** The mix with the weather corrections was better than today's forecasts by 8.9% (6.7 to 11.1) at 10:00, 7.1% (5.2 to 9.0) at 21:00 and 5.4% (3.2 to 7.5) at 06:00 in 2025 and 2026, at 06:00 without an established gain in 2025. Without a rule for holidays found on some of these days: 8.1, 6.6 and 4.8%. It is [the forecast of record for 2027](combined_2027.md) | 2016–2019; 2025–2026, all seen |
| [Should ranges widen when methods disagree?](disagreement.md) | **Not worth a test in 2027.** Range loss fell by 2 to 3% on those days, but by 0.0% (-0.7 to 0.7) over all days since January 2025 | 2003–2008, 2011–2019 and 2025–2026, all seen |
| [What does each part add?](what_each_part_adds.md) | **Measured, not tested.** In 2025 and 2026 the mean error at 10:00 was 14.8 MW (10.3 to 19.7) below NYISO's. About half came from a fixed correction for each hour. No gain is established in those summers | 2025–2026, seen, and 2015–2019 |
| [Why does a simple correction work?](why_simple_works.md) | **Explained, not tested.** Outside summer NYISO's forecast was about 1% too low in 2025 and 2026. Adding 57 MW at every hour cut the mean error by 7.5 MW (3.4 to 11.6). Cause unknown | 2005–2020 and 2023–2026, all seen |
| [Should the model learn each holiday by itself?](each_holiday.md) | **Failed, narrowly.** Range loss on those days fell by 2.6% (0.7 to 4.6), but the statistic was 1.9 where 2.0 was asked. Also takes apart Christmas 2026's miss | 2015–2019; 2025–2026, seen |
| [Should the days around holidays be marked?](holiday_windows.md) | **Failed.** Range loss there was 0.2% higher (-0.6 to 0.9), where 2% lower was asked. Electricity use is the same or up to 3% lower | 2003–2008 and 2010; 2025–2026, seen |
| [Does more weather data help in heavy weather?](heavy_weather.md) | **One of four ideas passed.** Expected rain and snow cut range loss at 10:00 by 3.2% (1.5 to 5.0) on such days, or 2.5% (0.9 to 4.2) beyond a plain correction | 2015–2019; 2025–October 2026, seen |
| [Is a forecast updated at noon better?](noon_forecast.md) | **Yes,** for 13:00 to 23:00, and [one was built](noon_2027.md): 23.1% (20.3 to 25.9) better than at 06:00, and 13.4% (9.8 to 16.8) in 2025–2026. It led the strongest simple rule at noon by 9.1% (7.4 to 11.0), but by little in summer | 2005–2008; 2025–2026, seen |
| [What do four untried ideas add?](next_ideas.md) | **Little beyond the mix.** The mix carried on to 21:00 and 06:00 passed and is part of the forecast of record. Running the pretrained model again passed at 06:00 (1.8% on the recent days) and failed at 21:00. A longer memory passed narrowly (0.3%). A network taught on all zones and a second pretrained model failed | 31 January 2005–2008, then 2025–2026, seen |
| [Can power outages be forecast?](power_outages.md) | **By borough not shown, by district yes, for reports to 311.** About outages and not load. The score, *surprise*, was 3.2% (97.5% interval 2.2 to 4.4) lower than with the usual chance of the season. Less than half of that comes from the weather | 2022–2026 |

## Feasibility and the battery

| Page | In short |
|---|---|
| [Phase 0 feasibility report](feasibility_report.md) | Why Gridcast was chosen over healthcare, and battery tests. Price forecasts a few hours ahead added 4.5% (1.7 to 8.2) to simulated 2025 earnings, against bids from day-ahead prices alone, without wear. That is not provably more than a simple bidding rule |
