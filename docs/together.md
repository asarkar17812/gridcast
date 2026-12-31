# Everything that passed, put together

*Plan and results of 28 December 2026, on years that had been looked at many times. Shortened and given a figure on 31 December 2026; no result was changed.*

**The answer:** the parts that had been tested one by one also work together. On past years the new forecasts were better than the [frozen model's](words.md#the-forecasts) at all three hours, at 10:00 by 8.9% (6.7 to 11.1) in 2025 and 2026. These years had helped to choose the parts, so this is a check and no proof.

<img src="images/together.svg" width="820" alt="Chart. All three new forecasts did better on past years. How much lower the range loss of the new forecasts was than the frozen model's at the same hour. All these years had been looked at many times, so this is a check and no proof. In brackets: 95% intervals. January 2025 to November 2026: Made at 10:00, for the next day: 8.9% (6.7 to 11.1). Made at 21:00, for the next day: 7.1% (5.2 to 9.0). Made at 06:00, for the same day: 5.4% (3.2 to 7.5). Made at 06:00, 2025 alone, no gain established: 1.2% (−1.3 to 3.6). 2016 to 2019: Made at 10:00: 11.3% (9.3 to 13.4). Made at 21:00: 9.3% (7.7 to 11.0). Made at 06:00: 8.2% (6.5 to 9.8).">

[Range loss, intervals and the names of the forecasts](words.md) are explained on another page. "Today's" forecasts are here the frozen model's, as they ran on 28 December 2026. The new ones start from [the mix](other_methods.md), the average of three methods, and add corrections for weather and for the electricity used since.

**What followed:** they are the [forecast of record for 2027](combined_2027.md). Only days that nobody has seen can show whether they are better.

**Two reservations:**

- **Part of each cut comes from a [rule for four holidays](#results-days-that-the-pretrained-model-cannot-read)** that was found by looking at these same years. Without it the cuts in 2025 and 2026 were 8.1% (5.7 to 10.4), 6.6% (4.5 to 8.7) and 4.8% (2.4 to 7.1).
- **In one point the page departs from its own rule:** a [narrower range](#a-factor-that-passed-and-is-left-out) passed and is not used.

## Results

All three new forecasts met every point of [the rule](#the-rule), with and without the rule for holidays. Range loss, against today's forecast of the same hour:

| Made at | Years | Range loss, MW | Cut (95% interval) | Mean error, MW | Hours inside the 90% range |
|---|---|---|---|---|---|
| 10:00 | 2016 to 2019 | 35.8 → 31.7 | 11.3% (9.3 to 13.4) | 122 → 107 | 91.7 → 93.4% |
| 10:00 | 2025 and 2026 | 32.4 → 29.5 | 8.9% (6.7 to 11.1) | 111 → 101 | 89.4 → 92.8% |
| 21:00 | 2016 to 2019 | 32.6 → 29.5 | 9.3% (7.7 to 11.0) | 109 → 98 | 94.2 → 94.9% |
| 21:00 | 2025 and 2026 | 28.9 → 26.8 | 7.1% (5.2 to 9.0) | 98 → 90 | 93.2 → 95.3% |
| 06:00 | 2016 to 2019 | 33.5 → 30.8 | 8.2% (6.5 to 9.8) | 111 → 102 | 94.9 → 95.4% |
| 06:00 | 2025 and 2026 | 29.4 → 27.8 | 5.4% (3.2 to 7.5) | 97 → 91 | 94.4 → 95.9% |

This is the form that runs: with the rule for holidays, without the narrower range.

- **Without the rule for holidays** the cuts were 10.9, 9.3 and 7.6% in 2016 to 2019, and [as given above](#everything-that-passed-put-together) in 2025 and 2026.
- **With the narrower range,** as this page's rule would have it, those of 21:00 and 06:00 were 10.3 and 8.9% in 2016 to 2019, and 7.9 and 7.1% in 2025 and 2026.

<details><summary>Case by case, 2025 and 2026: years, seasons and levels of peak load</summary>

| Case | 10:00 | 21:00 | 06:00 |
|---|---|---|---|
| 2025 | 6.5% (3.5 to 8.9) | 4.3% (1.4 to 6.9) | 1.2% (-1.3 to 3.6) |
| 2026 | 11.1% (7.8 to 14.6) | 9.7% (7.1 to 12.3) | 9.2% (6.3 to 12.1) |
| December to February | 15.5% (9.1 to 21.6) | 6.6% (2.5 to 10.2) | 5.4% (1.1 to 9.1) |
| March to May | 9.8% (3.3 to 15.8) | 7.1% (1.6 to 12.5) | 5.8% (-0.4 to 11.5) |
| June to August | 7.2% (4.3 to 9.5) | 8.4% (5.6 to 10.7) | 6.5% (3.4 to 9.7) |
| September to November | 6.0% (2.1 to 9.7) | 4.5% (0.6 to 8.7) | 2.1% (-1.2 to 5.2) |
| Peak below 7,000 MW | 9.0% (5.9 to 12.1) | 6.0% (3.3 to 8.5) | 4.3% (1.8 to 6.9) |
| 7,000 to 8,000 MW | 10.2% (5.7 to 14.9) | 8.7% (6.0 to 11.4) | 4.8% (1.3 to 8.2) |
| 8,000 to 9,000 MW | 5.2% (1.4 to 8.8) | 7.5% (3.1 to 12.1) | 6.6% (2.6 to 10.3) |
| 9,000 MW or more | 10.0% (3.5 to 14.2) | 8.9% (3.1 to 13.9) | 9.7% (1.8 to 16.8) |
| 5% of hours forecast highest | 9.9% (5.3 to 13.3) | 10.0% (5.1 to 14.5) | 11.2% (4.3 to 18.0) |

</details>

**Where no gain is established:**

- 2025 and 2026: at 06:00 in 2025, in spring and in autumn.
- 2016 to 2019: at 06:00 on days of 9,000 MW or more, 3.7% (-0.8 to 7.5). Every other season and load level was above zero.
- 2016 to 2019, the 5% of hours forecast highest: at none of the three hours. At 10:00 it was 5.0% (-0.9 to 10.3).

**Also looked at,** the first two without the rule for holidays:

- **The mix gives most of it.** By itself it cut the loss at 10:00 by 9.9% (7.9 to 12.0) and 6.5% (4.5 to 8.4), older years first. The weather corrections added 1.1% (0.7 to 1.5) and 1.7% (0.7 to 2.8) to that.
- **The first days.** On 1 January most past misses are still those of today's average. With all of them taken from there, the new 21:00 forecast still beat today's, by 8.6% and 5.9%, so it can start at once.
- **With the last known hour of load missing** on both sides the cuts were about the same.
- **Against the simple rules of the same hour** the forecast of 10:00 was better by 14.7% (11.9 to 17.6) in 2025 and 2026. [The other hours](combined_2027.md#what-to-expect) are on its page.

### Results: days that the pretrained model cannot read

The pretrained model cannot tell Christmas from a Sunday, and has nothing to fall back on without the weather bulletin. On such days the mix now averages its two other parts alone. This [idea](#added-later-on-28-december-2026-days-that-the-pretrained-model-cannot-read) came after the results of the plan. Range loss in MW, for all hours of the days:

| Days | Number | Today's average | The mix | Two parts | Two parts better than the mix by |
|---|---|---|---|---|---|
| Great holidays of 2011 to 2014, **not looked at for this question** | 17 | 55.7 | 64.9 | 48.9 | 16.0 (2.9 to 30.2) |
| 2015 to 2019, seen | 23 | 41.7 | 50.2 | 38.2 | 12.0 (-2.9 to 24.6) |
| 2025 and 2026, seen | 7 | 65.9 | 80.3 | 58.9 | 21.4 (10.8 to 32.3) |
| Made as if the bulletin had been missing, **not looked at for this question** | 56 | 29.1 | 34.8 | 30.1 | 4.7 (1.9 to 7.8) |
| The same for the days of the first look, seen | 63 | 44.5 | 50.7 | 42.9 | 7.9 (2.3 to 13.9) |

- **Both kinds of day met the rule,** so both are in.
- **Without the bulletin** the two parts are about as good as today's average, not better. None of the 699 days from January 2025 to November 2026 lacked it, so that half of the idea changes nothing in the results for these years.
- The 63 days were scored in range loss only after the idea had been taken in.

### A factor that passed and is left out

By the rule of this page one factor each, about 0.85 and 0.8, would make the ranges of 21:00 and 06:00 narrower. At 10:00 the factor failed.

| Gain from the narrower range | 21:00 | 06:00 |
|---|---|---|
| 2016 to 2019 | 1.0% (0.6 to 1.5) | 1.4% (0.8 to 2.1) |
| 2025 and 2026 | 1.3% (0.5 to 2.1) | 2.5% (1.5 to 3.4) |

**It is not used.** This was decided after the results were known, against the rule written here, towards the more careful side:

- On days of 9,000 MW or more in 2025 and 2026 it made both forecasts worse, by 0.9% (-1.5 to 2.7) and 0.6% (-0.9 to 1.9). That is not established. But the 90% range would have held only about 85% of hours on those days (worked out beside the saved results).
- Two earlier studies, of [same-day ranges](narrow_ranges.md) and of [all widths](range_width.md), turned narrower ranges down by a stricter rule: every case has to come out better.

So these ranges stay a little too wide on ordinary days: about 95% of hours fall inside the 90% range.

### Without the pretrained model

It learnt from public data up to 15 January 2025, this city's load among them, so 2016 to 2019 may flatter it. With only the weather-driven part and the network, on all days, the cuts were smaller:

| | 10:00 | 21:00 | 06:00 |
|---|---|---|---|
| 2016 to 2019 | 6.1% | 4.2% | 5.6% |
| 2025 and 2026 | 5.7% (3.3 to 8.1) | 1.9% (-0.2 to 3.8) | 3.1% (1.5 to 4.7) |

## How far to trust this

- **Every year here had been looked at many times,** and the parts were picked on them. Such a gain is usually partly luck. On new days an independent reviewer expects about 5% at 10:00, 4 to 5% at 21:00 and 3 to 5% at 06:00, with a wide margin.
- **The mix with equal shares was made after the results of 2015 to 2019 were known.** The mixture judged there had fitted weights and [missed one mark](other_methods.md) on recent days. Equal shares later passed on the [busiest days of 2003 to 2008](extreme_days.md).
- **The later hours were checked on years not used for picking.** On 31 January 2005 to 2008 the mix, moved to 21:00 and 06:00 with load alone, passed [another study](next_ideas.md) by 16.5% (14.8 to 18.3) and 15.1% (13.3 to 17.0). But the mix at 10:00 had been scored on these years before, load and NYISO's forecast were different then, and the pretrained model may have seen those years.
- **That the plan came before the results cannot be checked from outside.** It was committed about fifteen minutes before the program and its first results. Until the results were added, this page said that no forecast on it had been scored before. That was too strong and was taken out: the mix at 21:00 and 06:00 on 2012 to 2014 had been scored in another study.
- **It says nothing about running live.** The load here is NYISO's later version.

**Independent checks.** Two were made on 28 December 2026, before the idea for holidays and missing bulletins was added:

- One wrote the formulas again and got the same forecasts to a hundred-billionth of a MW. It found no later data reaching a forecast.
- The other put some 40 failures into the program that runs daily. No wrong forecast was saved. Eight faults in how trouble is handled were found and repaired, with tests.

Two later checks compared the pages, that idea included, with the code and with the saved results.

## Added on 29 December 2026: the days of the 2026 test

*For the website. It shows what the forecast that will run would have done on the days on which the frozen model was tested. Nothing was decided on it.*

**These figures are a replay, not a test.** The forecasts were made in December 2026 for days already past. Every number in them was learnt from earlier months only, but the parts, some of the terms and the rule for the four holidays were chosen with these days in view. The only test on 2026 that was fixed beforehand is [the frozen model's](load_model.md): 119 MW, 4.4% (2.6 to 6.2) better than the simple rule.

1 January to 30 November 2026, 8,016 hours, middle of the forecast:

| Hours | NYISO's forecast, MW | Simple rule, MW | Frozen model, MW | Combined forecast, MW | Cut against the simple rule |
|---|---|---|---|---|---|
| All | 130 | 125 | 119 | 106 | 14.8% (10.8 to 19.4) |
| June to August | 197 | 199 | 196 | 184 | 7.4% (4.4 to 10.1) |
| Other months | 104 | 97 | 90 | 77 | 20.6% (14.8 to 26.2) |
| Hour of the forecast peak | 152 | 150 | 145 | 128 | 14.9% (8.4 to 21.3) |
| 5% of hours forecast highest | 317 | 315 | 325 | 302 | 4.3% (-5.9 to 9.1) |

- **On the hours forecast highest no lead over the simple rule is established.** On the 14 days for which NYISO expected 9,000 MW or more, the mean error was 340 MW and the 90% range held 77% of the hours.
- **The 90% range** held 92.9% of all hours: more than it should on ordinary days, and less on the hottest.
- **2026 is the kinder year.** The cut in the mean error against the frozen model was 10.9% (7.7 to 14.6) there and 6.9% in 2025 from 16 January.
- **How much of it is choosing?** An independent reviewer computed the figures again and got the same. They put the likely gain on new days at 5 to 7% over the frozen model and 9 to 11% over the simple rule. That is a judgment and not a calculation. The reasons: equal thirds, the mild-day terms and the holiday rule were settled on these years, and 2026 was the better of the two.
- **The intervals** draw whole weeks. They show how much luck is in the weeks, and nothing of the choosing.

The files are `combined_2026.json`, `combined_days_2026.json`, `combined_by_day_2026.json` and `combined_levels_2026.json` in [`data/audit`](../data/audit), made by [`combined_past.py`](../scripts/combined_past.py). It stops if the figures of the finished test do not come out again.

## To make it again

The program is [`together.py`](../scripts/together.py), and its results are in [`data/audit/together.json`](../data/audit/together.json). Its tables hold values from NYISO and are not public. The [top of the program](../scripts/together.py) names the commands that make them. For the years back to 2011 those were not tried from a fresh copy. The forecasts of 10:00 for the 2026 test [were](reproduce.md#the-commands-in-order).

<details><summary>The commands</summary>

```
python scripts/together.py            # the tables above
python scripts/together.py fit        # the numbers of the forecast that runs, src/gridcast/combined.json
python scripts/together.py rules      # against the simple rules, and how likely 2027 is to show it
python scripts/together.py keep FOLDER               # the forecasts of January 2025 to November 2026 as tables
python scripts/combined_past.py --kept FOLDER         # the days of the 2026 test, for the website
```

</details>

*What follows is the text as it was written on 28 December 2026, before the results it speaks of.*

## Why it is needed

Three findings passed tests of their own and are not in use, or not everywhere:

| Finding | Where it passed | Used today |
|---|---|---|
| [The mix](other_methods.md): the weather-driven part of today's model, a neural network and a pretrained time-series model, a third each | 2015 to 2019; [the busiest days of 2003 to 2008](extreme_days.md) | Recorded daily as a candidate |
| [Rain, snow and sun](heavy_weather.md) at 10:00 | Rain and snow: 2015 to 2019 | At 21:00 and 06:00 only |
| [The correction for mild days](mild_day_2027.md) | Exploratory; its own test is 2027 | At 21:00 and 06:00 only |

They were tested one at a time, and all on top of today's average of three models. Whether they add up is not known. The later forecasts, of 21:00 and 06:00, also learnt their numbers on that average and have to learn them again.

## The plan

### The forecasts compared

All levels of an hour move together, by a number of quarters of the width of its 90% range, `w/4`.

| Made at | Today | New |
|---|---|---|
| 10:00 the day before | the average of three models | `mix + (m + r) w/4` |
| 21:00 the day before | `average + (m + r + n + g) w/4` | `new 10:00 + (n + g) w/4` |
| 06:00 on the day | `21:00 + u w/4` | `new 21:00 + u w/4` |

- `m`, for mild days, and `r`, for rain, snow and sun, have the terms, penalty and limits (one quarter each way) that they have today. Their weights are learnt again on the misses of the mix.
- `g`, the load: a gain for every known hour, as in [the evening forecast](evening_hourly.md), learnt again on the misses of the new forecast of 10:00. Limit: three quarters.
- `n`, the weather news since 10:00, and `u`, the eight terms of the [same-day forecast](today_forecast.md): the same terms, learnt again.

No term, penalty or limit is new, and none is chosen here. Every weight is learnt again each month, only from days that ended at least two days before the month.

### The years

- **16 January 2025 to November 2026.** Before that day the pretrained model may have seen the city's load. 2024 is learnt from and not scored.
- **2016 to 2019,** with 2011 to 2015 to learn from as far as the pretrained model was run on them. Here the older weather bulletin (GFS MOS) stands in, which has rain and snow and no sun. The weather news `n` and the bulletin part of `u` are left out on both sides. The weather-driven part has a memory of four years, about what it has today.

**All of these years have been looked at many times,** also for the parts by themselves. So this is a check that the parts work together, and no new proof. The proof can only come from 2027.

### The rule

A new forecast replaces the one of the same hour if all of these hold:

1. Its range loss is lower with the 95% interval above zero, in both spans.
2. It is lower in each year by itself, 2016 to 2019, 2025 and 2026.
3. In none of the four seasons and four levels of peak load does the interval lie wholly below zero, in either span.

Three smaller questions are settled in the same run:

- **Corrections at 10:00.** `m` and `r` are used only if both spans are better with them than with the mix alone, and June to August does not lose more than 0.5% in either. They are taken or left together, as they run today.
- **One factor on the width.** The mix's 90% range held 92 to 93% of hours, a little too many. For each of the three hours, one factor on the distance of every level from the middle, learnt each month on earlier days, is used only if it cuts the range loss in both spans with the interval above zero, and by 0.5% or more in both.
- **The first days.** On 1 January most of the last seven days have no new forecast of 10:00, so their misses are measured against the average. The new 21:00 forecast is run once with all misses measured that way. It must still beat today's. If it doesn't, the new 21:00 and 06:00 forecasts start only once seven new forecasts are there.

If 10:00 fails, nothing changes. If only 21:00 or 06:00 fails, that forecast stays as it is.

### Shown, and deciding nothing

The mean error. The share of hours inside the 90% range. The mix without corrections, and each correction by itself. The 5% of hours forecast highest. The same comparisons with the last known hour of load missing.

### What this cannot show

- **How it does live.** The load here is NYISO's later version, and the network and the pretrained model have run live for only a few days.
- **Anything new about these years.** See above.

## Added later on 28 December 2026: days that the pretrained model cannot read

*Written after the results of the plan above were known, and before the check below was run. The study of [other methods](other_methods.md) reported the two weaknesses.*

The pretrained model sees load, weather and one mark for days off, the same for a Sunday and for Christmas. It has no bulletin to fall back on if the weather forecast is missing. After the results, two kinds of day were found on which the mix did worse than today's average:

- **The four great holidays:** New Year's Day, 4 July, Thanksgiving and Christmas, on the days when federal offices close for them. On 27 such days of 2015 to 2019 and of 2025 and 2026 the mix's range loss was higher by 11 MW (-3 to 24). The pretrained model ran about 370 MW too high there.
- **Days without the National Weather Service bulletin.** On 63 days made as if it had been missing, the mix's mean error was 175 MW, the average's 159.

**One idea:** on such a day the mix is the mean of its two other parts, the weather-driven part and the neural network, half each. Everything else stays: the corrections are added to it, and the later forecasts go on from it. The great holidays are here the date itself and, if it falls on a weekend, the weekday on which it is observed.

**How it is checked.** On days not looked at for this question:

- the great holidays of 2011 to 2014, about 17 days;
- the days of 2025 and 2026 whose date divides by four, in eight months that the first look left out, made as if the bulletin had been missing.

It is used for a kind of day if the range loss on these new days is lower than the mix's, and on the days seen before as well. No interval is asked for, because there are so few days. The intervals are shown.

*Two corrections to the section above, 28 December 2026.* The two weaknesses are not on the page of other methods. They were found that day, after its results, and stand [on the mix's page](mix_2027.md#changed-before-the-first-day). And its 27 holidays are other days than the 23 and 7 here, which count the date itself as well as the day it is observed, and begin on 16 January 2025.
