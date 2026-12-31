# The pages in this folder

**New here?** Three short pages explain the whole project:

| Page | What you learn |
|---|---|
| [How Gridcast makes its forecasts](how_it_works.md) | The four forecasts of a day, the three methods inside, and what happens when one fails |
| [The 2027 test in short](test_2027.md) | What is tested, which forecast is judged, and what the public record can prove |
| [Words used in these pages](words.md) | What a range loss and an interval are, and which forecast is meant by which name |

Each study opens with its answer and a figure.

**Looking for something else?** [The forecasts](#how-the-forecasts-work) · [How they run](#how-they-run) · [The rules for 2027](#rules-fixed-before-2027) · [Studies](#studies-on-past-years) · [The battery](#feasibility-and-the-battery)

## How the forecasts work

| Page | In short |
|---|---|
| [The forecast of record for 2027](combined_2027.md) | How the forecasts of 10:00, 21:00 and 06:00 are calculated, and when the backup stands in. How it did on past days is [with the study](together.md#results) that put it together |
| [The backup](load_model.md) | The model frozen on 24 December 2026. It missed by 119 MW on average from January to November 2026, the grid operator NYISO by 130. [When to trust it](load_model.md#when-to-trust-it), and [why summer is hard](load_model.md#why-summer-is-hard) |
| [The filter, by data assimilation](data_assimilation.md) | Another forecast of 10:00: a Kalman filter with sampled parameters. Weaker than the backup |
| [Data](../data/README.md) | Folders, sources with their terms, and traps in the data |

The formulas of the [evening](evening_forecast.md), [same-day](today_forecast.md) and [noon](noon_2027.md) forecasts are on the pages with their rules.

## How they run

| Page | In short |
|---|---|
| [All daily jobs on Amazon](amazon.md) | Where the forecasts are made since 30 December 2026: the schedule, copies, alarms, and what to do when an e-mail comes |
| [Alerts, copies and recovery](daily_run.md) | The Windows tasks used until then, kept as the way back |
| [Reproduce the results](reproduce.md) | Setup, and which command gives which number |
| [Linux container](container.md) | Made the first two saved days again, byte for byte |
| [Daily run in shadow on Linux](shadow_run.md) | The trial before the move to Amazon |
| [The app](../app/README.md) | What [gridcastnyc.org](https://gridcastnyc.org) shows, and how to run it |
| [The first web page](../demo/README.md) | An earlier page with four invented days |

## Rules fixed before 2027

These rules are not reworded; anything added carries its date. No final score comes before 1 March 2028. Start with [the short version](test_2027.md).

| Page | What it judges |
|---|---|
| [The 2027 test](../forecasts/README.md) | **The main question:** is the forecast of record for 10:00 better than the stronger simple rule? Also the daily score, and what the record does not prove |
| [The forecast of record](combined_2027.md) | Which forecast is judged on a day, the newer one or its backup |
| [Evening forecast](evening_forecast.md) | 21:00 against 10:00, and against a simple rule made at 21:00 |
| [Same-day forecast](today_forecast.md) | 06:00 against 21:00, and against a simple rule made at 06:00 |
| [Noon forecast](noon_2027.md) | 12:00 against 06:00, and against a simple rule made at noon |
| [A mix with two other methods](mix_2027.md) | The plain average of three methods against the backup |
| [One model instead of three](v2_2027_rule.md) | Whether one of the backup's three models can replace their average |
| [A correction for mild days](mild_day_2027.md) | Whether a small weather correction improves the backup |
| [What is under test in 2027](under_test.md) | Nothing itself. It lists what is fixed for each forecast, and how to find that version |
| [Two candidates with a fresher bulletin](fresher_bulletin_2027.md) | Nothing: withdrawn on 27 December 2026, before any was made |

## Studies on past years

<img src="images/studies.svg" width="820" alt="Flow chart. An idea is a question about one part of the forecast. A plan says which days are used and how large the gain must be. Did the idea pass, on past days and by the plan? If no, it is left out, and its page says why. If yes, it may join the forecast with other parts that passed, and all of 2027 tests the result on new days.">

Three early studies, marked †, have no plan on their page. A pass changes no forecast by itself.

**How to read the answers.** "Better by 5%" means a [range loss](words.md) 5% lower than that of Gridcast's forecast at the time of the study, and brackets are 95% intervals. 2026 means January to November. If the last column names two spans of years, the answer is for the first, unless it says otherwise. *Seen* years had been looked at many times, so a gain there confirms nothing. Older years are better evidence, but electricity use and NYISO's forecast were different then.

### Part of today's forecasts

| Question | Answer | Judged on |
|---|---|---|
| [Do three different methods together do better?](other_methods.md) | **Yes,** by 5.8% (3.5 to 7.9) since 16 January 2025. None of seven new methods did by itself. One mark of the plan was missed | 2015–2019; 2025–2026, seen |
| [And on the busiest days?](extreme_days.md) | **Yes,** by 10.7% (7.1 to 14.0) on 216 busy days. Two other ideas failed, and nothing tested would have mended 2026's errors | 2003–2008, not scored before |
| [Do the parts that passed work together?](together.md) | **Yes.** In 2025 and 2026 at 10:00 by 8.9% (6.7 to 11.1), at 21:00 by 7.1% (5.2 to 9.0), at 06:00 by 5.4% (3.2 to 7.5), but at 06:00 no gain is established in 2025 alone. Without a holiday rule found on some of these days: 8.1, 6.6 and 4.8% | 2016–2019; 2025–2026, all seen |
| [What do four untried ideas add?](next_ideas.md) | **Little beyond the average of three methods,** which also works at 21:00 and 06:00. Two small gains wait for a later version | 31 January 2005–2008; 2025–2026, seen |
| [Do weather corrections help?](load_experiments.md) † | **One kept,** for mild days, chosen after seeing both years. Mean error 1.8% lower in 2025 and 1.9% in 2026, without an interval | 2025–2026, seen |
| [Do four further ideas help?](four_ideas.md) | **None clearly.** Rain, snow and sun passed narrowly, by 0.5% (0.2 to 0.9) | 2025–2026, seen |
| [Does more weather data help in heavy weather?](heavy_weather.md) | **Rain and snow do,** by 3.2% (1.5 to 5.0) on such days, of which about 2.5% comes from rain and snow themselves. Three other ideas did not pass | 2015–2019; 2025–October 2026, seen |
| [Can the forecast be better in all cases?](all_cases.md) | **At 21:00 yes,** by 5.5% (3.7 to 7.4), mostly from knowing more. At 10:00 and 17:00 no | 2025–2026, seen |
| [Is a forecast made on the day better?](same_day.md) | **Yes.** At 06:00 better than the evening one by 10.6% (8.1 to 12.8), but not established from 8,000 MW up. A simple rule gets over half of that | 2025–2026, seen |
| [Does a fresher weather bulletin help later forecasts?](fresher_bulletin.md) | **A little:** evening 0.7% (0.3 to 1.1), same-day 1.5% (0.9 to 2.2) | 2025–2026, seen |
| [Does another structure help?](structure.md) | **In the evening yes,** by 3.5% (2.4 to 4.5), when each known hour's miss is used separately | 2015–2019; 2025–2026, seen |
| [Does that hold with the fresher bulletin?](evening_hourly.md) | **Yes,** by 5.2% (3.3 to 7.0). Not established in spring, in autumn and from 7,000 to 9,000 MW, nor at 06:00 | 2025–2026, seen |
| [Is a forecast updated at noon better?](noon_forecast.md) | **Yes,** by 23.1% (20.3 to 25.9) for the hours from 13:00 on, and by 13.4% (9.8 to 16.8) in 2025–2026. Little of it in summer goes beyond a simple rule | 2005–2008; 2025–2026, seen |

### Tried and left out

| Question | Answer | Judged on |
|---|---|---|
| [Should school and religious days off be marked?](school_days.md) | **Not now.** Religious days off passed, with load 2.5% lower against NYISO's forecast (98.3% interval 1.0 to 4.6), but no such effect is seen since 2023 | 2005–2019 |
| [Should weekend holidays be marked?](next_load_model.md) † | **No.** On all 16, load was 1.0% lower (-0.4 to 2.5) | 2005–2019 |
| [Should the model learn each holiday by itself?](each_holiday.md) | **Failed, narrowly:** better by 2.6% (0.7 to 4.6) on those days, just short of the plan's mark. Also takes apart Christmas 2026's miss | 2015–2019; 2025–2026, seen |
| [Should the days around holidays be marked?](holiday_windows.md) | **No.** Nothing gained there: -0.2% (-0.9 to 0.6) | 2003–2008 and 2010; 2025–2026, seen |
| [Does more weather data help on hot days?](hot_days_weather.md) | **None of four ideas clearly.** The sea breeze came closest | Summers 2009–2019; 2025–2026, seen |
| [Does data other than weather help?](new_data.md) | **Nothing added.** Electricity buyers' orders gained 3.3% (98.75% interval 0.7 to 5.7), but nothing reliable in 2026 | 2016–2019; 2025–2026, seen |
| [Does a fresher weather bulletin help at 10:00?](fresher_bulletin_ten.md) | **No.** It added 0.2% (-0.1 to 0.5) | 2025–2026, seen |
| [How wide should the range be?](range_width.md) | **No rule passed.** Narrower ranges at 06:00 gained 1.7% (98.75% interval 1.26 to 2.16), but nothing in spring | 2010–2019; the gain, 2013–2019 |
| [Should same-day ranges be narrower?](narrow_ranges.md) | **No.** Better by 1.4% (0.7 to 2.2) over all hours, but not on days of 9,000 MW or more | 2025–2026, seen |
| [Should ranges widen when methods disagree?](disagreement.md) | **Not worth a test in 2027.** Better by 2 to 3% on those days, but by 0.0% (-0.7 to 0.7) over all days since January 2025 | 2003–2008, 2011–2019 and 2025–2026, all seen |
| [Does Gridcast time a battery better?](peak_timing.md) † | **No clear gain.** In a simulation, hours chosen by Gridcast's forecast instead of NYISO's left the city's daily peak 0.1 MW higher, which could be chance | 2025–2026, seen |

### Where the gain comes from

| Question | Answer | Judged on |
|---|---|---|
| [What does each part add?](what_each_part_adds.md) | About half of the backup's gain on NYISO's forecast comes from a fixed correction for each hour. No gain is established in the summers of 2025 and 2026 | 2025–2026, seen, and 2015–2019 |
| [Why does a simple correction work?](why_simple_works.md) | Outside summer NYISO's forecast was about 1% too low in 2025 and 2026. The cause is unknown | 2005–2020 and 2023–2026, all seen |

### By district: demand and power outages

| Question | Answer | Judged on |
|---|---|---|
| [How much electricity does each district use?](local_demand.md) | **An estimate for 58 districts.** Over a year it hadn't seen, a typical ZIP code area's part of the city was off by 4.3%. When a district uses it can't be checked hour by hour | July 2025–June 2026 |
| [Can power outages be forecast?](power_outages.md) | **By district yes, for reports to 311; by borough not shown.** The score, *surprise*, was 3.2% (97.5% interval 2.2 to 4.4) lower than with the usual chance of the season. Less than half of that comes from the weather | 2022–2026 |

## Feasibility and the battery

| Page | In short |
|---|---|
| [Phase 0 feasibility report](feasibility_report.md) | Why Gridcast was chosen over a healthcare project, and battery tests. Price forecasts a few hours ahead added 4.5% (1.7 to 8.2) to simulated 2025 earnings, against bids from day-ahead prices alone, without wear. That is not provably more than a simple bidding rule |
