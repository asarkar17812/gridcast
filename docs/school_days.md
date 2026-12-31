# Do New York's school and religious days off need a mark?

*Study of 26 December 2026. The plan, from "The question" on, was committed before the data were downloaded and is unchanged. No running forecast and no [2027 test](../forecasts/README.md) was touched. Shortened and given a figure on 31 December 2026; no result was changed.*

**Not today.** On religious days off in 2005 to 2019, electricity use came in about 2% lower against the grid operator's forecast than on ordinary days, which passes the rule fixed beforehand. Since 2023 no such effect is seen, on 11 days. The other two groups of days do not pass.

<img src="images/school_days.svg" width="820" alt="Chart. Religious days off: seen until 2019, not since. Electricity use against the grid operator's forecast, compared with the same weekday in the weeks around. In brackets: 98.3% intervals. 2005 to 2019, which decide: Religious days off, 50 days: passed: −2.5% (−4.6 to −1.0). Passover and Easter, 46 days: failed: −0.5% (−1.1 to 0.1). Presidents' week, 42 days: failed: −0.3% (−0.9 to 0.2). 2023 to November 2026, seen before: Religious days off, 11 days: −0.3% (−1.4 to 0.8). Passover and Easter, 15 days: −0.6% (−1.0 to 0.3). Presidents' week, 12 days: 0.1% (−0.5 to 0.8).">

A *mark* is an input that tells the [load model](load_model.md) that a day is special, as it has for federal holidays. The model starts from the forecast of NYISO, the grid operator, so only what that forecast misses matters here. Other words are explained [here](words.md).

## What follows

**No mark is added now,** although the first group earned one by the rule. This was decided after seeing the recent years, which the plan had set aside as deciding nothing. The next version may hold a term for religious days off only if its size is learned from recent data. With about three such weekdays a year the gain would be too small to notice.

## Results

Load against NYISO's forecast, compared with the same weekday in the weeks around it, in percent. Intervals at 98.3%.

| | Days | 2005 to 2019 | 2005 to 2012 | 2013 to 2019 | Passes | NYISO's forecast, 2023 to Nov 2026 | Frozen model, 2024 to Nov 2026 |
|---|---|---|---|---|---|---|---|
| Religious days off | 50 | **-2.5 (-4.6 to -1.0)** | -1.9 | -3.1 | **Yes** | -0.3 (-1.4 to 0.8), 11 days | -0.2 (-0.6 to 1.3), 9 days |
| Passover and Easter | 46 | -0.5 (-1.1 to 0.1) | -0.2 | -0.9 | No | -0.6 (-1.0 to 0.3), 15 days | -1.0 (-1.3 to -0.3), 11 days |
| Presidents' week | 42 | -0.3 (-0.9 to 0.2) | 0.0 | -0.8 | No | 0.1 (-0.5 to 0.8), 12 days | -0.1 (-0.5 to 0.4), 9 days |

- **Two days exaggerate the first result.** On 10 and 11 September 2018, Rosh Hashanah, a heat wave had just ended and load came in 16 and 23% below the forecast. This was looked at after the result. Without 2018 the effect is -1.8% (-3.1 to -0.8) and still passes.
- **It does not carry over to today.** In the nine days that the frozen model has forecast, its misses are -2.8 to +2.2% with a mean near zero. A mark of 1.8% would have made them slightly larger on average (2.2 instead of 1.9%). NYISO may have learned these days by now. The data cannot say why.
- **Passover and Easter** stands out in the frozen model, but on 11 days in three years, after a failed test on 46. It is noted and not used.

The figures are in `data/audit/school_days.json`, except those without 2018, for single days and with a mark, which were not saved there.

## Reproduce

```powershell
.venv\Scripts\python scripts/school_days.py download   # 35 MB into data/research
.venv\Scripts\python scripts/school_days.py            # needs build_load_inputs.py and load_check.py for 2024 to 2026
.venv\Scripts\python -m pytest tests/test_school_days.py -q
```

## The plan

**The question.** The frozen calendar knows federal holidays, the day after and the days around New Year. On some other weekdays New York's public schools and many offices are closed. Does load then come in differently from what NYISO
forecast, from which the model starts?

**The data.** Load and NYISO's day-ahead forecast for February 2005 to December 2019. These years were used once, for [holidays on a weekend](next_load_model.md), and not for this question. That work left two lessons: NYISO's
forecast already holds most of what a holiday does, and its misses before 2013 differ from later ones.

### Three groups, fixed

Weekdays only, without the days that the frozen calendar already marks.

| Group | Days | Number, 2005 to 2019 |
|---|---|---|
| 1. Religious days off | Good Friday, both days of Rosh Hashanah, Yom Kippur | 50 |
| 2. Passover and Easter | The first two and last two days of Passover, Easter Monday | 46 |
| 3. Presidents' week | Wednesday to Friday after Presidents' Day, in the winter break of the public schools. The frozen calendar marks the Tuesday already. Not 2013, when the break was cut short after Hurricane Sandy | 42 |

The dates of groups 1 and 2 follow from the calendar rules and are calculated. Spring breaks are left out because their dates change by decision, and so are Eid and Lunar New Year, which became days off only in 2015 and 2016.

### Measure and rule

- **Miss of a day:** the logarithm of mean load over mean forecast, in percent. The forecast is the newest one posted by 10:00 the day before.
- **Effect:** the miss less the median miss of the same weekday one, two and three weeks before and after, without marked days or days of the three groups.
- **Interval:** whole years drawn with replacement, 4,000 times, at 98.3% because there are three groups.
- **A group earns a mark** in the next version if its interval leaves out zero, its effect has the same sign in 2005 to 2012 and in 2013 to 2019, and it is at least 0.5% of load, about 30 MW.
- **2023 to November 2026** is shown for NYISO's forecast and for the frozen model. It decides nothing, since it has been seen and holds only 11 to 15 days of each group.

No other group or measure is tried on these data.
