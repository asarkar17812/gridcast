# Why a simple correction works

*Plan and results of 27 December 2026. [The plan](#the-plan) was committed before any result, and what was [added later](#added-after-the-first-results) is marked. It explains days that have been seen before, so nothing here chooses, tunes or changes a forecast, and nothing here can confirm one. The frozen model and its [2027 test](../forecasts/README.md) are not touched. Shortened and given a figure on 31 December 2026; no result was changed.*

**The answer:** a fixed number repairs a fixed fault, and NYISO's forecast had one in both periods looked at. In 2025 and 2026 it was about 1% too low at every hour outside summer. Adding 57 MW at every hour saves 7.5 MW (3.4 to 11.6). Why the forecast is 1% too low was not found.

![Three charts. 2006 to 2015: the mean miss by hour follows the curve that a forecast running 13 minutes late would leave. 2025 to November 2026: the mean miss is 50 to 80 MW at every hour from September to May, and between 27 and minus 46 MW from June to August. By month: the forecast's curve ran mostly 5 to 20 minutes late from May 2005 to May 2016, and is scattered around 1 or 2 minutes since, except for about 9 minutes in the winter of 2018 to 2019.](images/why_simple_works.png)

- **Up to May 2016 the fault was another:** the forecast's daily curve ran about 12 minutes behind the load. When that ended in June 2016, a correction learnt from it was worth almost nothing.
- **So a simple correction works as long as the fault stays.** When the fault has shrunk to less than half, as in summer, it does harm.
- **It cannot do much more.** About half of NYISO's error is a shift of the whole day, new each day, of which past errors foretell almost nothing by 10:00.

<img src="images/why_simple_works_limit.svg" width="820" alt="Chart. Half of NYISO's miss is a new shift each day. On seen days of 2025 and 2026. NYISO's forecast missed by 125.4 MW on average. Mean miss saved, in MW. The fixed correction, as it was: 7.7 MW. If the error were known beforehand: The best 24 numbers, one for each hour of the day: 8.1 MW. 24 numbers for each season: 10.0 MW. 24 for each month of each year: 11.8 MW. The shift of each day: 61.2 MW. For comparison: Gridcast at 10:00, the frozen model: 14.8 MW.">

[Terms](words.md) are explained on another page. *Miss* means load less NYISO's forecast. All gains are in the mean error, in MW an hour, and brackets are 95% intervals.

## Results

### 1. The arithmetic explains the gain

What a correction saves follows from two numbers for each hour: the median miss $m$, and how closely the days lie around it, the density $f(m)$. A correction $c$ saves about $f(m) c (2m-c)$, [derived below](#the-arithmetic-of-a-correction). Here $c$ is the mean miss of each hour before the period, never learnt again.

| | NYISO's mean error | Saved by 24 fixed numbers | By the formula | Saved by one number |
|---|---|---|---|---|
| **2025 to November 2026** | 125.4 | **7.7 (3.5 to 11.8)** | 7.4 | 7.5 (3.4 to 11.6) |
| June to August | 190.6 | -6.6 (-14.7 to 0.9) | -7.1 | -6.5 (-14.5 to 0.9) |
| Other months | 102.1 | 12.8 (8.2 to 17.5) | 12.3 | 12.5 (8.0 to 17.2) |
| **2015 to 2019** | 144.7 | **1.2 (-0.0 to 2.4)** | 1.2 | 1.8 (0.8 to 2.8) |
| June to August | 221.6 | -3.0 (-5.4 to -0.7) | -2.9 | -1.1 (-2.9 to 0.8) |
| Other months | 118.8 | 2.6 (1.2 to 4.0) | 2.5 | 2.7 (1.6 to 3.8) |

The single number is the mean of the 24: 57 MW for the recent years, 20 MW for the older ones.

**In summer** the correction adds 57 MW, but the steady error is no larger than chance would give (29 MW over the 24 hours, where chance alone gives 21 on average and up to 41). A correction more than twice as large as the error does harm.

### 2. Why more in 2025 and 2026 than in 2015 to 2019

**The steady error was larger** against the scatter of the days, 0.28 of it against 0.16, and what a correction is worth grows with the square of that ratio.

**And the correction was out of date** for most of 2015 to 2019:

| | 24 fixed numbers, learnt on 2012 to 2014 | Their mean alone |
|---|---|---|
| January 2015 to May 2016 | **3.7 (1.3 to 6.0)** | -0.2 (-1.9 to 1.5) |
| June 2016 to 2019 | 0.2 (-1.2 to 1.5) | **2.5 (1.4 to 3.7)** |

Before June 2016 the value lay in the *differences* between the hours, afterwards in the *level*.

2026 is no special year. Its ratio is 0.21, against 0.13 to 0.26 in 2015 to 2019, and the correction gave 4.2 (-1.3 to 9.8) after 10.9 (4.5 to 17.0) in 2025.

### 3. How long it lasts

- **The daily misses forget quickly.** Around their mean, one day's miss and the next have a correlation of 0.44 to 0.54, two days apart 0.11 to 0.17, and from three days to 800 it stays between -0.10 and 0.12.
- **The steady error itself moves.** The yearly mean misses scatter by 26 MW, without 2020. If the error stood still, the ups and downs of the days would give 14. So learning from many more years does not help much.
- **An old correction can do great harm.** In 2020, the year of the pandemic, one learnt on twelve months and used at once saved 3.2 MW. One that was 19 to 24 months old cost 21.4.
- **A correction that forgets is safer.** Misses faded out over 20 days, the first step of the stronger simple rule and an input of Gridcast, saved 7.5 in 2025 and 2026, 3.5 on 2015 to 2019 and 8.9 in 2020.

Whether it ages faster over NYISO's yearly refit could not be told: only eleven recent months have enough past, and those of 2008 to May 2016 show no clear loss over two years.

### 4. When it changes

**The planned measure could not answer this.** June does not stand out: the change around its start is 0.24 of the spread, and swapping blocks of 14 days between years, where nothing can change in June, gives 0.24 as well. No other month is beyond chance either.

**One change is plain without it.** The late curve ended at the start of June 2016. It is best dated to 9 June, with the middle zone 9.7 minutes late before and 1.4 after. That fits NYISO's yearly refit "prior to June", but no announcement of a change was found.

### 5. Where it comes from

**Until May 2016: a curve that ran late.** If a forecast runs $k$ minutes behind, it is too low while load rises and too high while it falls, by $k/60$ times the slope of the load in MW an hour. For 2006 to 2015 this gives the 24 mean misses almost exactly (correlation 0.996, 13 minutes). It holds in each year from 2005 to 2015 (0.96 to 0.99) and for all eleven zones, by 7 to 13 minutes.

- The load did not move. In seven months between 2007 and 2025, five-minute loads show each hourly load covering the same 60 minutes.
- It is not a mistake with the clock change: the curve ran 12 minutes late in winter time and 13 in summer time. Nor with the names of the hours, which would give 30 or 60 minutes.
- From October 2018 to April 2019 the curve ran late again, by 9 minutes.
- Why it ran late is not known.

**Since 2023: a level.** Outside summer the forecast of 2025 and 2026 is too low by 52 to 79 MW at every hour of the day.

| Explanation | What was found | |
|---|---|---|
| The model's age | A stand-in model, refitted every June on four years, has better and worse years together with NYISO's (correlation 0.61, 0.21 to 0.84, 18 years without the pandemic). But its error has the opposite sign in 10 of the 18, and its 24 hourly errors look like NYISO's in 2020 only | **Not shown** |
| Losses | Load is above the forecast in ten of eleven zones since 2023. But losses grow with load, and in the city the error is near zero in summer, when load is highest | Does not explain the city |
| Weather forecasts | On the 545 days when the temperature forecast was right the forecast was too low by 62 MW, on all days by 66. Forecasts made up to six days ahead are too low as well, by 91 to 112 | **No** |
| The clock | Yes until May 2016. Since 2023 about 1 minute | Not now |
| Rooftop solar | Unknown solar would make the load at midday *lower* than forecast. It is 8 to 15 MW higher, compared with morning and evening | **No** |
| Caution | The forecast is too low, not too high. On the 5% of hours forecast highest the miss is -3 MW (-78 to 68), with either sign from year to year | **No** |
| The city | The late curve was in all zones, and a level is in most | **No** |

Part of the present error follows the weather. Since 2023, outside summer, it is 157 MW on days below 0 °C, 131 above 20 °C and 30 to 71 between. More electric heating than the model has learnt would look like that on cold days, which was not tested.

### 6. How much there is to gain

| Mean error saved, MW | 2025 and 2026 | 2015 to 2019 |
|---|---|---|
| The fixed correction, as it was | **7.7** | **1.2** |
| The best 24 numbers in hindsight | 8.1 (4.5 to 11.5) | 3.4 (2.0 to 4.8) |
| 24 numbers for each season, if known beforehand | 10.0 | 3.9 |
| 24 for each month of each year, if known beforehand | 11.8 | 4.8 |
| The shift of each day, if known beforehand | 61.2 | 62.9 |
| *For comparison: Gridcast at 10:00* | *14.8* | *21.7* |

- **Finer corrections have little to give.** Even knowing each month's true error beforehand would add only 4 MW.
- **More past misses hardly help on recent days.** A linear rule for each hour that knows 39 of them left 121.6 MW on days it had not seen, worse than the 117.7 of the fixed correction (over a few more days). Fitted on the very days it is judged on, which flatters it, it left 110.9.
- **On 2015 to 2019 they did help:** the same rule left 134.0 and 128.7, against 135.6 for the present simple rule.
- **The days cannot be foreseen from past days.** The best linear rule that knows every past day could foresee 18% of the variance of the next day's miss (12 to 24). But at 10:00 the last full day is two days back, and then it is about none (-9 to 5%). On 2015 to 2019 it is 34% and 5% (-1 to 11).

Only news about the day itself, weather forecasts and the newest load, can reduce its shift. [The other half of Gridcast's gain](what_each_part_adds.md#by-what-the-forecast-knows) comes from there.

## What was expected, and what came out

| | Expected | Outcome |
|---|---|---|
| 1 | The arithmetic within 1 MW in all four cases | **Yes,** within 0.6 |
| 2 | Steady error over spread larger in 2025 and 2026 | **Partly.** Yes for both years together and for 2025, not for 2026 |
| 3 | Falls slowly within a year, faster over a refit | **Not answered** |
| 4 | Changes most around June | **Not shown.** The measure could not tell |
| 5 | The model's age is the source | **Not shown.** Until 2016 it was a late curve. Today's source is open |
| 6 | The fixed correction gets more than half of its best | **Yes** on 2025 and 2026 (7.7 of 8.1), **no** on 2015 to 2019 (1.2 of 3.4) |
| 6 | Past misses allow little more than the present simple rule | **Yes** on 2025 and 2026, **not quite** on 2015 to 2019 |

## What follows

- **The gain of the fixed correction depends on NYISO.** If NYISO mends the level at a refit, most of it goes, for Gridcast and for any simple rule. The 2027 test compares Gridcast with a simple rule as well as with NYISO, so it does not rest on this.
- **One number is enough for the steady part.** A more elaborate model can pay off only on the shift of each day.
- **Not a proposal.** No correction in summer, or one number in place of 24, would have looked good on these days. They were found there, so they need new days.

## How it was checked

- **The program gives the known figures again:** 125.42 and 117.72 MW for 2025 and 2026, and the same loads as the model's own table in all 34,320 hours.
- **A separate reviewer,** another run of Claude, wrote its own code from the plan before it opened the results. Its figures for the gains and for the late curve agree. Resampling four weeks at a time changes no sign.
- **It also found faults, which are mended here:**
  - the stand-in had been read as the explanation, and five months of 2023 were missing from it
  - the measure for June had no comparison with chance
  - the return of the late curve in 2018 was hidden
  - corrections by month had been made to look worse than they are
- **The plan says that a steady error half the size of the spread is worth about 12%.** For a bell shape it is 10.9%, since the formula is an approximation.

### Added after the first results

The single number beside the 24, 2015 to 2019 split at June 2016, the five-minute loads, the error by temperature, the comparison with chance for summer and for June, and the scatter of the yearly means.

### To repeat it

```
python scripts/why_simple_works.py download
python scripts/why_simple_works.py build
python scripts/why_simple_works.py score
```

The last step takes half a minute and writes [data/audit/why_simple_works.json](../data/audit/why_simple_works.json). The tests are in `tests/test_why_simple_works.py`.

## The plan

**The question.** Gridcast starts from the forecast of the grid operator, NYISO, and corrects it. A plain correction, one fixed number for each hour of the day, already gives [7.5 of the 14.8 MW](what_each_part_adds.md#by-what-the-forecast-knows) that Gridcast gained at 10:00 in 2025 and 2026.
On 2015 to 2019 it gave 3.0 of 21.7, and in the summers of 2025 and 2026 it cost 8.5. Why does so simple a thing work, why not always, and how much could it give at best?

### What NYISO says about its forecast

This was read before the plan was written, and the predictions below rest on it.

- NYISO "reviews and re-estimates its day-ahead forecasting models prior to June of each year" ([description of the day-ahead load forecast](https://www.nyiso.com/documents/20142/1395789/FERC890aDALFDesc.pdf/a87e4c73-2d59-0d83-d3c0-b31e6c3f7e00), no date).
- There is "one load forecast model for each day of the week and each weather-defined season", with up to four seasons, learnt from "up to four years" of load and weather. The forecasts "do not include transmission losses"
  ([Day-Ahead Scheduling Manual, draft of 2022](https://www.nyiso.com/documents/20142/30555355/M-11%20Day-Ahead%20Scheduling%20Manual%20-%20DER%20Draft_clean.pdf/01f4e3e7-b7d5-53ba-fe1a-5e8f7a7b3509), section 6).

So the operator's model stands still for about a year and is learnt from years that are on average about two years old when it begins. Whatever has changed since then stays in its error until the next refit.

### The arithmetic of a correction

Let $X$ be the miss of one clock hour, load less forecast, over many days. $F$ is its distribution, $m$ its median and $f$ its density. Adding a fixed $c$ to the forecast saves, in mean absolute error,

$$G(c)=E|X|-E|X-c|=\int_0^c\bigl(1-2F(u)\bigr)\,du\;\approx\;f(m)\,\bigl(m^2-(m-c)^2\bigr)=f(m)\,c\,(2m-c).$$

The integral is exact. The last form takes the density as flat between 0 and $c$. Three things follow:

1. **The best is $c=m$ and is worth about $f(m)\,m^2$.** For a bell-shaped miss with standard deviation $\sigma$ this is a share of about $\tfrac12(m/\sigma)^2$ of the mean error. A steady error a third the size of the spread is worth 5%, one half the size about 12%, one a tenth the size nothing that can be seen.
2. **The rule of half.** A correction learnt earlier still helps if today's steady error has the same sign and is more than half as large. If it is less than half, the correction does harm.
3. **Learning costs.** If $c$ misses $m$ by a random $\delta$, the cost is $f(m)\,E\delta^2$. With $n$ days whose misses hang together with correlation $\rho$ from day to day, $E\delta^2$ falls only like $\sigma^2(1+\rho)/\bigl((1-\rho)n\bigr)$. That is why a few dozen numbers can be learnt and many cannot.

### Questions, what is measured, and what is expected

Expected results are written down so that they can turn out wrong.

| | Question | Measured by | Expected |
|---|---|---|---|
| 1 | Does the arithmetic explain the gain? | $G(c)$ from each hour's median and density alone, against the measured gain: 2025 and 2026, 2015 to 2019, and June to August of each | Within 1 MW in all four |
| 2 | Why more in 2025 and 2026 than in 2015 to 2019? | The steady error of each hour divided by the spread, in each year since 2005 | Larger in 2025 and 2026 |
| 3 | How long does the error last? | The gain from a correction learnt on 12 months, used from 0 to 24 months later. The correlation of daily misses up to 800 days apart | Falls slowly within a year, and faster over a refit |
| 4 | When does it change? | The change in the 24 hourly errors from the 60 days before to the 60 days after the start of each month, less what is usual for that month. June against the other eleven | Largest around June |
| 5 | Where does it come from? | The seven explanations below | The model's age |
| 6 | How much can any such correction give? | The best 24 numbers in hindsight, 24 for each season and for each month, and the best that a linear rule could make of all past misses | The fixed correction gets more than half of its best in hindsight. Past misses as a whole allow little more than the present simple rule |

**Seven explanations** for the steady error, and what each would leave behind:

| Explanation | What it would leave behind |
|---|---|
| **The model's age.** Demand at the same weather has moved since the years it learnt from | A stand-in built the same way has the same error: for each hour a regression of load on weekday, holiday and measured temperature, learnt from up to four years, frozen every 1 June. Its error by hour and year follows NYISO's |
| **Losses.** The forecast leaves transmission losses out and the measured load may hold them | Load above the forecast at every hour, in every zone and year, growing with load |
| **Weather forecasts** that are steadily off | Little error left on days when the temperature forecast was right, and an error that differs between forecasts made one to five days ahead |
| **The clock.** Forecast and load shifted against each other | An error that follows the slope of the daily load curve |
| **Rooftop solar** that the model does not know of | An error at midday, growing with the years and larger on sunny days |
| **Caution.** The operator prefers to be too high | Forecasts too high, most of all on the highest days |
| **The city.** Something in New York City alone | No such error in the state's ten other zones |

More than one can be true.

**The best linear rule from past misses** (question 6). Take the daily misses as a stationary series with spectral density $s(\lambda)$. By the formula of Kolmogorov and Szegő the error variance that no linear rule can go below, if it knows the whole past up to the day before, is
$2\pi\exp\bigl(\tfrac1{2\pi}\int_{-\pi}^{\pi}\log s(\lambda)\,d\lambda\bigr)$. At 10:00 only the misses up to two days before are complete, plus the early hours of the day before, so the bound for two days ahead is the relevant one, with the morning counted separately.

### Days, data and measure

- **Days:** 2025 to November 2026 and 2015 to 2019, as in [what each part adds](what_each_part_adds.md), and for questions 2 to 5 also February 2005 to 2020 and 2023 to November 2026. **2021 and 2022 stay closed.** All these days have been looked at before.
- **Data:** NYISO's load as finally published, and its forecast as posted by 10:00 on the day before. For the zones, all eleven.
- **Measure:** mean absolute error in MW an hour. 95% intervals from resampling whole weeks, 4,000 times, as on the other pages.
- **First check:** the program must give the known figures again: 125.4 and 117.7 MW for 2025 and 2026, without and with the mean miss of each hour before 2025.

### What this cannot show

- **What NYISO does.** Its model is not public. The two documents describe it and may be out of date. A stand-in with the same error makes an explanation likely and does not prove it.
- **What a new correction would gain.** Whatever looks good here was found on these days. It would need days not used for it.
