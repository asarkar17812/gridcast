# Four untried ideas for the next forecast

*Plan of 28 December 2026, results of 28 and 29 December. [The plan](#the-plan) and the settings were on GitHub before any score on the judged years. The frozen model, the [forecast of record for 2027](combined_2027.md) and the [mix recorded in 2027](mix_2027.md) are not touched. A pass here changes no forecast by itself.*

**In short:** Three searches had left ranked lists of ideas that nobody had tested. Four were tested on years not used to choose them.

| Idea | Verdict | Range loss, 2005 to 2008 | Range loss, 2025 and 2026 |
|---|---|---|---|
| The mix, carried on to 21:00 | **Shown** | 16.5% lower | 6.8% lower |
| The mix, carried on to 06:00 | **Shown** | 15.1% lower | 4.1% lower |
| Chronos run again at 06:00 | **Shown** | 2.9% lower | 1.8% lower |
| Chronos reads 44 months in place of 22 | **Shown**, narrowly | 0.8% lower | 0.3% lower |
| Chronos run again at 21:00 | Dropped | 4.2% lower | 0.2% higher |
| A network taught on all eleven zones | Dropped | 0.9% lower | 0.4% higher |
| A second pretrained model | Dropped before the judgement | | |

The mix is compared with Gridcast's average of three parts, the other ideas with the mix. The recent days had been looked at before, so they confirm little by themselves. **Two small gains are left for the version after 2027:** a new run of Chronos at 06:00, and a longer memory.

[Range loss and the other terms](all_cases.md#words-used-here) are explained on another page. Brackets are 95% intervals from resampled weeks. The *statistic* had to reach 2.5.

## Results

### The mix, carried on to 21:00 and 06:00

The mix is the average of Gridcast's weather-driven part, a neural network and Chronos, a pretrained time-series model. Until now it was only a forecast of 10:00. Here it is moved by the load seen since, in the way of the live forecasts, and compared with Gridcast's average of three parts moved in the same way.

| Made at | 31 January 2005 to 2008 | Statistic | 16 January 2025 to November 2026 | Statistic | 2025 and 2026 apart |
|---|---|---|---|---|---|
| **21:00** | **16.5% (14.8 to 18.3)** | 10.7 | **6.8% (4.7 to 8.8)** | 4.1 | 3.4 and 9.8% |
| **06:00** | **15.1% (13.3 to 17.0)** | 9.9 | **4.1% (1.9 to 6.2)** | 2.6 | -0.3 and 8.0% |

- **Shown at both hours.** June to August gains 13.7 and 12.9% in the old years, 7.5 and 5.7% in the recent ones.
- **At 06:00 all of the recent gain comes from 2026.** In 2025 the two were level. Why is not known.
- **It is the middle that improves.** On recent days the mean error falls from 101.1 to 93.3 MW at 21:00 and from 100.2 to 95.4 MW at 06:00.
- **It does not hang on perfect load.** With an error of 28 MW in every hour read, or the last two hours missing, the lead on 2012 to 2014 stays as it was: between 13.5 and 13.6% at 21:00, and between 11.3 and 11.6% at 06:00.
- **With the weather news** and the corrections of 10:00 on both sides, as in the live forecasts, it is 6.6% (4.5 to 8.7) and 4.3% (2.0 to 6.6) on the recent days.

This is now part of the [forecast of record for 2027](combined_2027.md), which was [tested as a whole](together.md) by another study of the same day.

### Chronos run again with the newer load

The new run takes the place of the run of 10:00. The two other members are moved by the load as before.

| Made at, against | 31 January 2005 to 2008 | Statistic | 16 January 2025 to November 2026 | Statistic | Verdict |
|---|---|---|---|---|---|
| **21:00,** today's way | 20.1% (18.1 to 22.1) | 10.8 | 6.6% (4.3 to 8.8) | 3.9 | |
| the mix of 10:00, moved | 4.2% (3.4 to 5.0) | 7.0 | **-0.2% (-1.4 to 0.9)** | -0.3 | **Dropped** |
| its members, each moved | 3.9% (3.1 to 4.6) | 6.6 | -0.5% (-1.6 to 0.6) | -0.7 | |
| **06:00,** today's way | 17.6% (15.9 to 19.4) | 11.5 | 5.8% (3.9 to 7.7) | 4.0 | |
| the mix of 10:00, moved | 2.9% (2.4 to 3.5) | 7.6 | **1.8% (0.6 to 2.9)** | 2.4 | **Shown** |
| its members, each moved | 2.2% (1.8 to 2.7) | 6.6 | 1.3% (0.2 to 2.3) | 1.9 | |

- **At 21:00 the gain has not carried over.** It was clear in the old years, and nothing of it is left since January 2025.
- **At 06:00 it has,** in both years. But June to August is a tie there (0.5 and 0.0%), and on the 5% of hours forecast highest the new run is behind by 2.5% (-6.3 to 1.6), which is not established.
- **Faulty load is not the reason.** With errors or missing hours, the lead over the moved mix on 2012 to 2014 stays at 2.3 to 2.6% at 21:00 (2.1% without) and 3.0 to 3.2% at 06:00 (3.7% without).
- **Beside the forecast of record for 2027,** which also uses newer weather: moved by the same difference, it gains 1.7% (0.4 to 2.8) at 06:00 and 0.2% (-1.0 to 1.3) at 21:00. Averaging the new run in as a fourth voice adds nothing at 06:00 (0.1% with a weight of 0.1, -1.4% with 0.33). So the run of 10:00 has to be taken out. This was looked at after the verdict.

### Chronos that reads 44 months

Compared with the mix of 10:00, with 22 months read.

| | 31 January 2005 to 2008 | Statistic | 16 January 2025 to November 2026 | Statistic |
|---|---|---|---|---|
| **In the mix** | **0.8% (0.4 to 1.2)** | 2.9 | **0.3% (-0.04 to 0.75)** | 1.3 |
| June to August | 1.0% (0.3 to 1.6) | 2.2 | 0.0% (-0.6 to 0.6) | 0.1 |

- **Shown, but by a hair.** On the recent days it is worth 0.1 MW of 30.3, and the interval includes zero. In June to August it is ahead there by 0.02 MW. Had it been behind by as little, it would only have been taken along.
- **The recent days cannot show all of it.** In January 2025 there were 24 months to read. The full 44 are there only since September 2026.
- **It costs nothing but computing time,** so it can go into the next version with other changes. By itself it would not show in a test of one year.

### A network taught on all zones

The network learns 1,000 steps on the days of all eleven zones and 100 more on the city's own. It takes the place of the network in the mix.

| | 31 January 2005 to 2008 | Statistic | 16 January 2025 to November 2026 | Statistic |
|---|---|---|---|---|
| **In the mix** | **0.9% (0.3 to 1.5)** | 2.3 | **-0.4% (-1.2 to 0.5)** | -0.6 |
| June to August | 0.5% (-0.5 to 1.5) | 0.7 | -0.5% (-2.0 to 1.1) | -0.5 |
| The network by itself | 5.6% (4.2 to 7.1) | 5.4 | 2.2% (-0.5 to 5.1) | 1.1 |

- **Dropped.** It nearly passed on the old years, and is behind on the recent days.
- **The gain fades.** The new network is ahead of the old one in every month from January to June 2025 and behind in 15 of the 17 since. Meanwhile the city's own network caught up: its loss was 1.12 times that of the weather-driven part early in 2025, and 0.92 to 0.95 times in 2026.
- **The number of days is not all of it,** because the network of 2005 to 2008 had three years too. The rest is not explained. The difference between the two spans may also be chance: 1.3 points, with a standard error of 0.7.
- **It still helps the ten other zones,** in 2025 and 2026 by 6.7% on average and in all ten (every third month). So the idea works, but New York City no longer needs it. It may be worth another look for a place with a short record.
- **Longer teaching alone is not the reason for the old gain.** With the same 1,100 steps on the city's days only, the network gets worse, by 4.1% on 11 months of the old years and by 2.9% on 8 months of the recent ones.

The network also needs the weather of each zone and, since 2023, its rooftop solar. [all_zones.py](../scripts/all_zones.py) builds them for 2001 to 2014 and for 2023 to November 2026.

### A second pretrained model

It did not get past the years for choosing, so it was never judged. On 2012 to 2014, t0-gamma in place of half of Chronos makes the mix **worse by 1.7% (0.8 to 2.7)** when it reads 11 months, and by 1.9% (0.8 to 3.0) with 22. By itself it loses to Chronos by 27 and 31%, too much for its different misses (0.8 alike) to make up for.

The last check found that its makers recommend four adjustments that are off by default, and that they were off here. So it ran once more with them, on the same days and with 11 months. The mix is still **worse by 1.3% (0.3 to 2.4)**. Its first place in a public comparison did not carry over to this city.

### Everything that passed, together

Chronos reads 44 months at 10:00, the mix is moved at 21:00, and Chronos runs again at 06:00, there with 22 months. This only describes, because the parts were picked on the same years.

| Made at, against today's way | 31 January 2005 to 2008 | 16 January 2025 to November 2026 |
|---|---|---|
| 10:00 | 17.2% (15.3 to 19.1), 40.6 to 33.6 MW | 6.9% (4.9 to 8.8), 32.4 to 30.2 MW |
| 21:00 | 17.3% (15.6 to 19.1), 37.6 to 31.1 MW | 7.1% (5.1 to 9.0), 29.7 to 27.6 MW |
| 06:00 | 17.6% (15.9 to 19.4), 39.1 to 32.2 MW | 5.8% (3.9 to 7.7), 30.1 to 28.3 MW |

Nearly all of it is the mix itself, which the forecast of record for 2027 already has. The two additions are worth 0.3% at 10:00 and 21:00 and 1.8% at 06:00 on the recent days.

## How it was checked

- **Before the judgement,** two independent checks read the plan and the program. What they found was [mended](#changes-before-the-judgement).
- **After it,** two reviews computed the figures again with programs of their own. All losses agree within 0.001 MW, and the verdicts follow the rule.
- **Nothing known too late was used.** Load, forecasts and weather published after the hour of the forecast were replaced by nonsense. No forecast changed. No load of 2021 or 2022, which stay closed, is in any file.
- **The new tables are right.** The program that builds the ten zones since 2023 makes the city's own table again value by value, but for six hours of a stuck meter that no forecast uses.
- **The new network is the old one.** Taught on the city alone, it repeats the forecasts of the earlier study within 3 MW.
- **The reviews also found** that the gain at 06:00 needs the network (without it, the mix carried on is level with today's way on the recent days), and that about half of the gain on 2005 to 2008 rests on Chronos.

**Not checked:** whether Chronos-3 learnt from the load of 2005 to 2008. Its maker does not list its data by year, so those years may flatter it. The recent days start after the last data it can have seen. Also not checked: load as it was first published, before NYISO's corrections. Only made-up errors were tried.

## What follows

- **For 2027:** nothing changes. The mix carried on is in the forecast of record. The rest came too late to be tested with it.
- **For the version after:** run Chronos again at 06:00, and let it read 44 months. Both belong in one bundle with other changes, tested as a whole.
- **Not worth trying again on these years:** a new run at 21:00, a network taught on all zones for the city, t0-gamma, recent warmth or separate marks for kinds of day as inputs of Chronos, and taking the weather bulletin's error out of past misses.


## The plan

### Where the ideas come from

Three searches on 27 December 2026, through open forecasting projects, papers on electricity load and other fields such as flood warning, ended in ranked lists that nobody had tested. This study takes the ideas that at least two lists name or that need little new data, and tests them against the best forecast there is: the [mix](other_methods.md) of Gridcast's weather-driven part, a neural network and Chronos, a pretrained time-series model, a third each.

| Idea | What changes |
|---|---|
| **1. Later runs** | Today the forecasts of 21:00 and 06:00 move the forecast of 10:00 by the load seen since. Instead, Chronos runs again with that load, and is averaged with the two other members, each moved as today |
| **2. A better-fed Chronos** | It reads 44 months of load, the most it can, in place of 22. Or it is told how warm the last 24 and 72 hours were. Or it gets separate marks for Saturday, Sunday, holidays and bridge days in place of one mark for all days off |
| **3. A network taught on all zones** | The network learns from the days of all eleven zones of New York State, with a mark for the zone, and still forecasts only the city. This gives it eleven times as many examples. Other zones as *inputs* [did not help](new_data.md), which is another question |
| **4. A second pretrained model** | The mean of Chronos and [t0-gamma](https://huggingface.co/theforecastingcompany/t0-gamma), a free model from another maker, takes the place of Chronos. It had the lowest error on electricity load, with weather known ahead, in [a public comparison](https://arxiv.org/abs/2611.07784) |

**Added on 28 December 2026, 10:30 UTC, before any score on the judged years:** *the mix, carried on.* Today the forecasts of 21:00 and 06:00 start from Gridcast's average, not from the mix. The mix of 10:00, moved by the load seen since in the same way, was meant as a rival for idea 1. On 2012 to 2014 it was itself 13.6% better than today's way at 21:00 and 11.3% at 06:00. [No study had tried this](other_methods.md#what-this-does-not-show), so it is judged as a question of its own. It needs no choice.

**Left out:** averaging the ranges by probability, which was [tested the day before](disagreement.md) without gain. Fine-tuning, which Chronos-3 does not offer. One stretch number for the mix's ranges, which can wait for the record of 2027.

**Closed before the plan, from weather records and years already used:** taking the error of the weather bulletin out of the misses that the evening forecast carries forward. It would help if a wrong bulletin said little about the next one. But on 3,519 days of 2010 to 2019 the bulletin's errors in warmth resemble those of the next day (correlation 0.36) as much as the load's misses do (0.38). Splitting the misses into the bulletin's share and the rest foresees 12.6% of the next day's variance in summer, and so do the whole misses.

### The years

| Years | Use |
|---|---|
| 2011 to 2014 | Choosing the settings below. For Chronos every third day of 2012 to 2014, for the network every third month, on the ten *other* zones |
| **31 January 2005 to 2008** | **The judgement, once.** The city's load was measured by itself from that day on. No forecast of 21:00 or 06:00 was ever made for these years. The mix at 10:00 was [scored on them](extreme_days.md), and ideas about its [ranges](disagreement.md) too. Studies of [weekend holidays](next_load_model.md), [days off school](school_days.md) and [each holiday](each_holiday.md) looked at their load, which bears on the marks of idea 2. So for ideas 2 to 4 these years are used, but not for these questions |
| 16 January 2025 to November 2026 | Whether it carries over. Seen many times, so it can only speak against an idea. Chronos learnt from public data up to the day before. Its makers name no load of New York before July 2015, so the judged years should be new to it |

2021 and 2022 stay closed.

- **What a day's forecast may know** is what was known at its hour: load up to two hours before, and the weather bulletin of 10:00 the day before, also for the later runs. The live forecasts of 21:00 and 06:00 use a newer bulletin as well. That is left out on both sides, and so are the corrections for weather that Gridcast adds at 10:00.
- **Load before 31 January 2005** is that of the city and Long Island together. Chronos reads it in the first 22 or 44 months. It gets the city's share, hour by hour, from NYISO's forecast of the day before. For February 2005 to 2006, where the truth is known, that stand-in is 0.2% off on average, against 2.1% for the fixed share of the earlier studies. So Chronos as it is now runs again up to December 2006.
- **The load is NYISO's final version** throughout. That matters most for the later runs, which read hours only two hours old. Live values are first versions. The comparison at 21:00 and 06:00 is therefore made again on 2012 to 2014 with errors of 28 MW in the last hours, as in [the evening study](evening_hourly.md), and shown.
- **44 months cannot be tested on the recent days.** The record begins in January 2023, so there it means "everything since then": 24 months in January 2025, 44 from September 2026 on.
- **Idea 3 has no inputs for the ten other zones after 2014.** They are built for 2023 to 2026 only if the idea reaches a statistic of 1 or more on the judged years.

### What is chosen, and how

1. **Later runs:** a plain third each. Or a weight for the new run that fades with the hours since the last known load, if that cuts the range loss by at least 1% more, each year by numbers from the other two. It must be ahead of the three rivals below.
2. **Better-fed Chronos:** the one setting of the three whose mix has the lowest range loss.
3. **Network:** five ways of teaching are compared by the mean cut over the ten other zones, against a network taught on the zone itself: 300 or 1,000 steps, 128 or 256 neurons, and 100 last steps on the zone's own days. The best one is judged on the city. A network taught longer on the city alone is not among them, so a gain would belong to the way of teaching as a whole. If the idea passes, that control is run and shown.
4. **Second model:** reading 22 or 11 months, whichever makes the better mix.

If no form of an idea is ahead on these years, the idea ends there and the judged years are not spent on it.

### What was chosen

Written down on 28 December 2026, 11:31 UTC, before any score on the judged years. The second model was still being computed. Each question is judged once, as soon as its forecasts are made, and no choice depends on a judgement.

| Idea | Chosen | On 2012 to 2014 |
|---|---|---|
| Later run at 21:00 | Weight that fades from 1.00 to 0.25, by a factor $e$ every 12 hours since the last known load | 1.1% better than a plain third |
| Later run at 06:00 | A plain third | Fading adds only 0.3% |
| Better-fed Chronos | 44 months | The mix gains 0.8% (0.0 to 1.4). Past warmth and the calendar marks cost 0.7% each |
| Network on all zones | 1,000 steps on all zones, then 100 on its own | 4.9% better than a network of its own, on average over the ten other zones and in each of them |

### The rule

Range loss, its cut with a 95% interval, and the statistic are those of [the mix's own test](mix_2027.md): weekly savings over their standard error, which is made 1.3 times as large because weeks are not independent.

- **What an idea must beat.** The mix carried on: *today's way*, described next. Ideas 2 to 4: the mix. Idea 1, at 21:00 and at 06:00 each: *today's way*, which is the average of Gridcast's three parts moved by the load since, *the mix of 10:00 moved the same way*, and *its three members each moved, then averaged*. The last two need no new run of Chronos. They are the ones that count: beating only today's way would show that a mix helps in the evening too, not that the new run does. All gains are fitted every month on the days before: from June 2002 on for the judged years, on 2011 to 2019 and 2025 on for the recent ones.
- **Shown:** a statistic of 2.5 or more on the judged years against every rival, a cut above zero on the recent days, and June to August not worse in either.
- **Taken along:** ahead of every rival in both, with a statistic of 1 or more on the judged years, and June to August not clearly worse. This is no proof. It says the change may go into the next version, which is then tested as a whole.
- **Dropped:** everything else.
- **Idea 4 can at most be taken along.** The maker of t0-gamma does not say what it learnt from, so it may have seen any of these years.

That makes seven questions: the mix at 21:00 and 06:00, the later runs at both, and ideas 2 to 4. By a simulation with weekly savings that have heavy tails and hang together, a change that does nothing is "shown" in less than one of 100 cases. It is "taken along" in 5 to 10 of 100, or in 2 to 4 for idea 1, which has three rivals. **At least one of the seven is taken along by luck in about three cases of ten.**

**What cannot be seen.** One year can show a changed member only if it cuts the mix's range loss by 5 to 7%, so four years about 3%. The lists expect 0 to 2% from ideas 2 to 4. So "dropped" will mostly mean "not seen", not "shown to be useless".

Everything taken along is then put together and described as one forecast at 10:00, 21:00 and 06:00. That is a description, because its parts were picked on the same years.

Shown as description, deciding nothing: the fresh run by itself, the results without the power cut in Queens of July 2006, and intervals from blocks of four weeks.

### Changes before the judgement

Two independent checks read this plan and its program before anything was scored on the judged years. They replaced later load and weather with nonsense and found that no forecast changed. They also found faults, all mended here: idea 1 had no rule for stopping before the judgement, the third rival was missing, new runs for November and December 2008 used another table of weather than their rivals, t0-gamma read missing weather as 0 °C, the four terms at 06:00 learnt from evening forecasts that had not been moved themselves, and the chance of taking something along by luck was not stated.
