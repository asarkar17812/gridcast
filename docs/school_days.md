# Do New York's school and religious days off need a mark?

*Plan written on 26 December 2026, before the data were downloaded. Separate from the frozen model, its [2027 test](../forecasts/README.md) and the comparisons fixed for 2027.*

**The question.** The frozen calendar knows federal holidays, the day after and the days around New Year. On some other weekdays New York's public schools and many offices are closed. Does load then come in differently from what NYISO
forecast, from which the model starts?

**The data.** Load and NYISO's day-ahead forecast for February 2005 to December 2019. These years were used once, for [holidays on a weekend](next_load_model.md), and not for this question. That work left two lessons: NYISO's
forecast already holds most of what a holiday does, and its misses before 2013 differ from later ones.

## Three groups, fixed

Weekdays only, without the days that the frozen calendar already marks.

| Group | Days | Number, 2005 to 2019 |
|---|---|---|
| 1. Religious days off | Good Friday, both days of Rosh Hashanah, Yom Kippur | 50 |
| 2. Passover and Easter | The first two and last two days of Passover, Easter Monday | 46 |
| 3. Presidents' week | Wednesday to Friday after Presidents' Day, in the winter break of the public schools. The frozen calendar marks the Tuesday already. Not 2013, when the break was cut short after Hurricane Sandy | 42 |

The dates of groups 1 and 2 follow from the calendar rules and are calculated. Spring breaks are left out because their dates change by decision, and so are Eid and Lunar New Year, which became days off only in 2015 and 2016.

## Measure and rule

- **Miss of a day:** the logarithm of mean load over mean forecast, in percent. The forecast is the newest one posted by 10:00 the day before.
- **Effect:** the miss less the median miss of the same weekday one, two and three weeks before and after, without marked days or days of the three groups.
- **Interval:** whole years drawn with replacement, 4,000 times, at 98.3% because there are three groups.
- **A group earns a mark** in the next version if its interval leaves out zero, its effect has the same sign in 2005 to 2012 and in 2013 to 2019, and it is at least 0.5% of load, about 30 MW.
- **2023 to November 2026** is shown for NYISO's forecast and for the frozen model. It decides nothing, since it has been seen and holds only 11 to 15 days of each group.

No other group or measure is tried on these data.
