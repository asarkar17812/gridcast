# Everything that passed, put together

*Plan of 28 December 2026, committed before any forecast on this page was scored. The author asked that day for everything learned so far to go into the forecasts before 2027. This page tests the parts together. The frozen model and the forecasts that run today are not touched by it.*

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
