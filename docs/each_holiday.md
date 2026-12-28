# Should the load model learn each holiday by itself?

*Plan of 28 December 2026, committed before any forecast for 2015 to 2019 was made with it. Separate from the frozen model, its [2027 test](../forecasts/README.md) and the comparisons fixed for 2027, which stay as they are. A pass changes no forecast by itself.*

## The plan

**Why.** On 25 December 2026, a practice day, the forecast was too high in every hour, by 113 MW on average (NYISO's by 57, the stronger simple rule's by 100). The frozen calendar has one mark for all federal holidays, one for the day after, and one for
24 December to 2 January. Christmas, when nearly everything closes, and Veterans Day, when most offices are open, count as the same kind of day. The public schools' other days off are not marked at all.

**Two questions.**

1. How far does each holiday and each kind of day off school lower load by itself? Do employers follow the federal holidays and the school calendar?
2. Does the forecast get better if the model learns each of them by itself?

**One Christmas decides nothing.** It is why the question was asked, so it is shown at the end and enters no choice.

### The days

Every named day belongs to one kind, in [`holiday_kinds.py`](../src/gridcast/holiday_kinds.py):

- **Six big holidays:** New Year's Day, Memorial Day, Independence Day, Labor Day, Thanksgiving, Christmas Day, on the weekday observed.
- **Other federal holidays:** Martin Luther King Day, Presidents' Day, Juneteenth, Columbus Day, Veterans Day.
- **Days between:** the day after Thanksgiving, Christmas Eve, 26 to 30 December, New Year's Eve, 2 January, and weekends from 24 December to 2 January.
- **Days off school:** midwinter recess, spring recess, Good Friday, the Jewish high holy days, other religious or cultural days, and days when only students are off. The dates come from the calendars that the city's Department of Education published for each school year ([`school_calendar.py`](../src/gridcast/school_calendar.py)).
- **The day after a holiday.**

An earlier study already asked whether [religious days off, Passover and Easter, and Presidents' week](school_days.md) need a mark, on 2005 to 2019. This one asks about all kinds together inside the model, but these days are not new to it.

### How far each kind lowers load

A regression for each hour on February 2005 to 2019 and 2023 to November 2026, with temperature, humidity, weekday, season and month held fixed. It describes and decides nothing. An effect is also given as a share of the usual step from a weekday to a Sunday: 0 is a
working day, 1 a Sunday. School days off count from September 2008, when the calendars at hand begin.

### What was tried on 2011 to 2014

The frozen model was fitted again each month on the four years before it, about what the model of 2027 has to learn from, with six ways of telling it the kind of day. Range loss of the average of its three parts on the 161 named days, against the frozen calendar:

| Way | Named days | Other days |
|---|---|---|
| **A mark for each kind** in the linear and the weather-driven part, next to the frozen marks | **4.7% (2.1 to 7.5)** | 0.3% |
| The same, with a mark of its own for a weekday that stands in for a holiday on a weekend | 4.6% (2.0 to 7.3) | 0.3% |
| Three marks: big holidays, other federal holidays, days off school | 1.6% (0.3 to 3.0) | 0.2% |
| The frozen marks filled with each kind's usual fall in load, learnt from all years since 2005, days off school as well | 0.5% (-2.2 to 3.2) | 0.3% |
| The same without days off school | -0.8% (-2.7 to 1.0) | 0.3% |

The boosted trees keep the frozen marks in the first three, because each of their leaves holds 20 days or more. The first way is taken. It is the best of five on the years it was chosen on, so its gain there is flattered.

### The rule

A mark for each kind is judged once, on 2015 to 2019, with the average of three parts. It passes if all three hold:

1. On the named days of these years the range loss falls by at least 2%.
2. The statistic there is at least 2.0: the mean weekly saving over its standard error, made smaller by the project's factor of 1.3 for weeks that hang together.
3. On all other days the range loss does not rise by more than 0.2%.

It *carries over* if the range loss on the named days of 2025 to November 2026 falls as well. These years have been seen many times: they can hold the idea back and cannot confirm it. Only an idea that passes and carries over is proposed for the next version.

2015 to 2019 has served other questions before ([structure](structure.md), [other methods](other_methods.md) and more), but no forecast with these marks. Every kind is shown, and none decides: five years hold five days of most.
