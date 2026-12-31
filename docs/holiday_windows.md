# Do the days around a holiday change electricity use, above all in storms and heat?

*Study of 28 December 2026. The plan, from "The plan" on, was committed before electricity use on these days was looked at and is unchanged; what was added to it is dated. No running forecast and no [2027 test](../forecasts/README.md) was touched. Shortened and given two figures on 31 December 2026; no result was changed.*

**Around a holiday New York City uses the same or a little less electricity, not more.** The clearest fall is 3.1%, on the weekend of Memorial Day. Telling the forecast about these days did not make it better, so it stays as it is.

<img src="images/holiday_windows.svg" width="820" alt="Chart. Around holidays the city uses the same or less. Change in electricity use against an ordinary day of the same month, weekday and weather. The holidays themselves are left out. In brackets: 95% intervals. Days around holidays: Memorial Day, weekend: −3.1% (−4.0 to −2.1). Labor Day, weekend: −1.8% (−3.0 to −0.7). Thanksgiving, weekend: −1.7% (−2.6 to −0.7). 20 to 23 December, workdays: −1.6% (−2.2 to −1.0). Independence Day, workdays: −0.2% (−1.2 to 0.8). Weather, on any day: An inch of rain: 1.0% (0.7 to 1.3). An inch of snow: 0.2% (−0.2 to 0.6).">

A *window* is the travel period around one of five holidays, [as the plan defines it](#the-windows). Words such as *range loss* are explained [here](words.md). Brackets hold 95% intervals.

## What follows

- **No marks for the days around holidays,** neither alone nor with weather. A *mark* tells the model that a day is special.
- **Expected rain and snow are a small but likely gain for the next version of the forecast of 10:00.** The [earlier study](four_ideas.md) passed them narrowly on recent years, and these older years agree.
- **Great storms during holidays stay an open question.** With one of them in 21 years no method can learn from them.

## Electricity use on window days

Change in load against an ordinary day of the same month, weekday and weather, in February 2005 to 2019 and 2023 to November 2026. The holidays themselves and other days that the frozen calendar marks already are left out.

| Window | Days | Whole day | 00:00 to 05:00 | 12:00 to 17:00 | 18:00 to 23:00 |
|---|---|---|---|---|---|
| Memorial Day, Thursday and Friday | 38 | -0.2% (-0.9 to 0.6) | 0.1% | -0.4% | -0.8% |
| Memorial Day, weekend | 38 | **-3.1% (-4.0 to -2.1)** | -1.3% | -4.0% | -4.2% |
| Independence Day, Monday to Friday | 63 | -0.2% (-1.2 to 0.8) | -0.5% | 0.4% | -0.8% |
| Independence Day, weekends | 70 | -0.2% (-1.4 to 0.9) | -0.6% | 0.0% | -0.6% |
| Labor Day, Thursday and Friday | 38 | -0.4% (-1.6 to 0.9) | 0.0% | -0.3% | -0.5% |
| Labor Day, weekend | 38 | **-1.8% (-3.0 to -0.7)** | -0.8% | -2.5% | -2.1% |
| Thanksgiving, Tuesday, Wednesday and the Monday after | 57 | **-1.1% (-1.5 to -0.7)** | -0.5% | -1.5% | -1.4% |
| Thanksgiving, weekend | 38 | **-1.7% (-2.6 to -0.7)** | -1.6% | -1.3% | -1.3% |
| 20 to 23 December, Monday to Friday | 49 | **-1.6% (-2.2 to -1.0)** | 0.1% | -2.8% | -1.9% |
| 20 to 23 December, weekend | 23 | -0.5% (-1.2 to 0.3) | 0.0% | -1.0% | -0.7% |

- **In no window is use clearly higher,** in any part of the day. Before Christmas it is lower in the afternoon and unchanged at night, which looks like offices and not like homes.
- **This does not show that hosting adds nothing.** Load is one sum for the whole city. It cannot tell a full home from an empty one.
- **NYISO, the grid operator, misses a part of this.** Load came out below its forecast by 1.1% (0.2 to 2.1) before and 1.4% (0.4 to 2.4) on the weekend of Memorial Day, and by 0.7% (0.2 to 1.3) on the workdays before Christmas. In the other windows the difference is under 0.6% or unsure.

## Rain, snow and heat

| Whole day | Days | Change in load |
|---|---|---|
| An inch of rain | 263 | **+1.0% (0.7 to 1.3)** |
| More on weekends and big holidays | 75 | **+1.1% (0.5 to 1.7)** |
| More inside a window | 28 | -0.2% (-0.9 to 0.5) |
| An inch of snow | 135 | +0.2% (-0.2 to 0.6) |
| More on weekends and big holidays | 44 | +0.5% (-0.3 to 1.3) |
| More inside a window | 9 | -0.5% (-2.3 to 1.3) |
| Each degree (°C) above 18 inside a summer window, beyond its usual effect | 325 | -0.1% (-0.2 to 0.0) |

- **Rain** raises use most in the afternoon: 1.8% on a workday, and another 1.9% (0.8 to 2.9) on a day off. Staying in would explain that, but so would lamps on a dark day.
- **Snow** moves use from the morning to the afternoon and hardly changes the day. Only nine window days had an inch of it.
- **Heat** raises use in a summer window as much as at any other time. The 51 hot days (90 °F or more) rule out a large extra effect: at ten degrees above 18 °C it would lie between -2.0% and +0.4%.

### The extreme days, one by one

Load against an ordinary day of that kind, month and weather. Single days scatter around that by 1.8% (one standard deviation), and days of 95 °F or more by 2.6%.

<details><summary>Two snow days, two wet days and ten hot days</summary>

| Day | | Change in load |
|---|---|---|
| 26 December 2010 | Sunday, 12 inches of snow | -2.5% |
| 27 December 2010 | Monday, 8 inches of snow | -6.7% |
| 30 August 2008 | Saturday, 2.2 inches of rain | -2.5% |
| 26 November 2026 | Thanksgiving, 2.2 inches of rain | +4.6% |
| 4 to 7 July 2010 | 95 °F or more | -5.3, +0.2, -1.7 and -4.0% |
| 5 and 7 July 2012 | 95 °F or more | +3.0 and +2.9% |
| 1 and 2 July 2018 | 95 °F or more | +2.5 and -0.3% |
| 2 and 3 July 2026 | 95 °F or more | +0.8 and +7.7% |

</details>

In the one great snowstorm use fell, most of all on the Monday, probably because many could not get to work. The hot days go both ways. One storm and one wet Thanksgiving are examples and prove nothing.

## Telling the model

<img src="images/holiday_windows_forecast.svg" width="820" alt="Chart. Knowing the holiday periods did not help. Days around holidays: how much lower the range loss of the forecast was when the model knew them. The rule asked for 2%. 273 days are judged, 66 had been seen before. In brackets: 95% intervals. 2003 to 2008 and 2010, judged: Each holiday period, failed: −0.2% (−0.9 to 0.6). Holiday periods and storms, failed: −0.2% (−1.2 to 0.8). 2025 to 2026, seen before: Each holiday period: 1.3% (0.0 to 3.3). Holiday periods and storms, rests on four wet days: 2.5% (0.5 to 5.5).">

Range loss against the frozen model, average of three parts. A positive number is better.

| | 2003 to 2008 and 2010, judged once | Days | 2025 to Nov 2026, seen before | Days |
|---|---|---|---|---|
| **Each window: window days** | **-0.2% (-0.9 to 0.6)** | 273 | 1.3% (0.0 to 3.3) | 66 |
| Each window: other days | 0.0% (-0.1 to 0.0) | 2,280 | 0.0% (-0.1 to 0.1) | 633 |
| **Storms and windows: window days** | **-0.2% (-1.2 to 0.8)** | 273 | 2.5% (0.5 to 5.5) | 66 |
| of these with an inch of rain or snow | -1.5% (-4.1 to 1.6) | 15 | 23.1% | 4 |
| of these with 90 °F or more | 1.3% | 11 | -0.7% | 5 |
| Storms and windows: other days | 0.3% (0.2 to 0.5) | 2,280 | 0.2% (0.0 to 0.4) | 633 |
| Storms alone: window days | 0.3% (0.0 to 0.6) | 273 | 0.5% (-0.3 to 1.8) | 66 |
| Storms alone: other days | 0.4% (0.2 to 0.5) | 2,280 | 0.2% (0.0 to 0.4) | 633 |

| Mark of the rule | Asked | Each window | Storms and windows |
|---|---|---|---|
| Range loss on window days | 2% lower or more | 0.2% higher, **missed** | 0.2% higher, **missed** |
| Statistic there | 2.24 or more | -0.3, **missed** | -0.3, **missed** |
| Range loss on all other days | No more than 0.2% higher | No change, met | 0.3% lower, met |

- **Both fail, and not narrowly.** The gain on the window days of 2025 and 2026 does not rescue them. These years have been seen many times, 66 days are few, and the 23% rest on four wet days.
- **Why marks do not help although use is lower.** The effects are about 1%, differ from year to year, and have only four to seven days a year to be learnt from. What a mark learns is as often wrong as right.
- **Expected rain and snow by themselves help a little,** on all days of the year: 0.3% (0.2 to 0.5) in the judged years and 0.2% (0.1 to 0.3) in 2011 to 2019. On days with an inch of rain or snow outside the windows it is 3.1% (1.9 to 4.3) and 1.6% (0.3 to 2.8). They were shown for comparison and had no rule to pass. The [evening forecast](evening_forecast.md) already uses such terms.

## Limits

- The windows follow a calendar of travel. No data on guests was used, and a window made from the days on which people really have them could look different.
- Seven years of the judged period are old, and before 31 January 2005 load is a scaled sum of the city and Long Island.
- Many effects are shown here, and with this many some look sure by chance. Only the rule for the forecast was fixed as a test.

**How it was checked.** A second calculation, written apart from the study's scoring code, gave the same windows, losses and statistics. The frozen model made again for 2003 to 2008 matched the forecasts saved by an [earlier study](extreme_days.md). Spoiling every later bulletin changed no forecast.

## Reproduce

<details><summary>The commands, in order</summary>

```
python scripts/holiday_check.py download      # load, NYISO's forecasts and temperatures, 2005 to 2019
python scripts/old_years.py download          # the model's inputs, 2008 to 2020
python scripts/old_years.py build
python scripts/first_years.py download        # the same for 2001 to 2008
python scripts/first_years.py inputs
python scripts/each_holiday.py download       # temperatures, 2023 to 2026
python scripts/holiday_windows.py download    # weather in Central Park, and the bulletins of 2023 to 2026
python scripts/holiday_windows.py count
python scripts/holiday_windows.py measure
python scripts/holiday_windows.py fit 2011-01 2019-12
python scripts/holiday_windows.py develop
python scripts/holiday_windows.py fit 2003-01 2008-12
python scripts/holiday_windows.py fit 2010-01 2010-12
python scripts/holiday_windows.py judge       # refuses a second time
python scripts/holiday_windows.py fit 2025-01 2026-11
python scripts/holiday_windows.py recent
```

</details>

From 2023 on it also needs the table made by `scripts/build_load_inputs.py`. All figures are in `data/audit/holiday_windows.json`.

## The plan

**Why.** Around a holiday many households have family or friends staying with them, and people spend more time indoors. A snowstorm, heavy rain or a hot spell in those days may keep even more of them inside. The model knows the holidays themselves, the day after, and 24 December to 2 January. It does not know the days before Thanksgiving
or Christmas, nor the days around Memorial Day, Independence Day and Labor Day.
[An earlier study](each_holiday.md) gave each holiday a mark of its own. This one asks about the whole window, and about weather inside it.

**Three questions.**

1. Is electricity use different on the days of a holiday window that are not holidays themselves?
2. Do rain, snow and heat move it differently inside a window than on other days?
3. Does the forecast get better if the model knows the windows, with and without the weather in them?

### The windows

They are the holiday travel periods of the American Automobile Association (AAA), so that they are not chosen to fit the load:

| Window | Days |
|---|---|
| Memorial Day | [Thursday to Monday](https://newsroom.aaa.com/2025/05/memorial-day-forecast/) |
| Independence Day | [Nine days, Saturday to the Sunday of the week after](https://www.hospitalitynet.org/news/4127844.html), around the weekday on which the holiday is kept |
| Labor Day | Thursday to Monday. AAA gives no period, so this follows Memorial Day |
| Thanksgiving | [Tuesday to the Monday after](https://newsroom.aaa.com/2025/11/aaa-thanksgiving-travel-forecast-2025/) |
| Year end | [20 December to 1 January](https://newsroom.aaa.com/2025/12/aaa-year-end-holiday-travel-forecast/). AAA moves the first day a little from year to year |

These periods say when people travel, not who is at home. New York has guests in these days, and many New Yorkers are away. The load shows only the sum.

### Storms and heat, and how few there are

Weather is what was measured in Central Park. An inch of rain or of snow in a day counts as a storm, 90 °F or more as a hot day. Six inches of snow is what the [National Weather Service](https://www.weather.gov/okx/wwa_definitions) asks for a winter storm warning.

| 2003 to 2019 and 2023 to November 2026 | Days | Not marked in the frozen calendar | An inch of rain | Two inches | An inch of snow | Six inches | 90 °F | 95 °F |
|---|---|---|---|---|---|---|---|---|
| Memorial Day | 105 | 84 | 4 | 0 | 0 | 0 | 3 | 0 |
| Independence Day | 189 | 147 | 7 | 0 | 0 | 0 | 40 | 10 |
| Labor Day | 105 | 84 | 2 | 1 | 0 | 0 | 8 | 0 |
| Thanksgiving | 147 | 105 | 7 | 1 | 1 | 0 | 0 | 0 |
| Year end | 261 | 80 | 11 | 0 | 9 | 2 | 0 | 0 |
| **All windows** | **807** | **500** | **31** | **2** | **10** | **2** | **51** | **10** |
| Other days | 6,832 | 6,589 | 261 | 59 | 146 | 29 | 270 | 50 |

**Only one great snowstorm fell in a window,** on 26 and 27 December 2010, and only two days had two inches of rain. No statistic can come from these. They are shown one by one. A usable answer is possible for hot days, perhaps for an inch of rain, and hardly for an inch of snow.

### Electricity use

A regression on February 2005 to 2019 and 2023 to November 2026, for the whole day and for four blocks of six hours. Held fixed are temperature, humidity, weekday, season, month and every holiday or day off school by its own name. It adds:

- each window's days that the frozen calendar does not mark, apart for Monday to Friday and for weekends,
- a day with an inch of rain and a day with an inch of snow, each with an extra effect on weekends and big holidays, when people are at home anyway, and another inside a window,
- the rise of load with each degree above 18 °C, and its extra inside the three summer windows.

The intervals treat each week as one observation. An effect seen in fewer than five separate windows gets none. The same regression is run on load against NYISO's forecast, from which our model starts: what NYISO already knows cannot help. This part describes and decides nothing.

### The forecast

Four ways of telling the linear and the weather-driven part of the model, next to the frozen calendar. The boosted trees stay as they are. The expected rain and snow come from the National Weather Service's GFS bulletin of the night before the forecast is made, so nothing is used that was not known at 10:00.

| Way | What is added |
|---|---|
| One window | A mark for all window days that the frozen calendar does not mark, one for Monday to Friday and one for weekends |
| Each window | Such a mark for each of the five windows |
| Storms | Expected rain and snow on every day of the year, without windows. It shows what storms are worth by themselves |
| Storms and windows | Each window, and storms, and heat, rain and snow once more inside the windows |

All four are compared on 2011 to 2019. The better of the first two goes on, and so does the last.

### The rule

Both are judged once, on **2003 to 2008 and 2010**. No forecast of these years was ever used for a question about holidays in this project. 2009 is missing because its model would have too little to learn from. Before 31 January 2005 load is that of the city and Long Island together, scaled ([why](extreme_days.md)).

A way passes if all three hold, for the average of three parts:

1. On window days, holidays included, the range loss falls by at least 2%.
2. The statistic there is at least 2.24: the mean weekly saving over its standard error, made smaller by the project's factor of 1.3. 2.24 instead of 2.0 because two ways are judged.
3. On all other days the range loss does not rise by more than 0.2%.

It *carries over* if the range loss on the window days of 2025 to November 2026 falls as well. These years have been seen many times: they can hold an idea back and cannot confirm it. Only a way that passes and carries over is proposed for the next version. If both do, the last way must also beat the first on the window days, or the simpler one
is taken.

Another study made at the same time judges other forecasting methods on 2005 to 2008. Neither uses the other's results.

### Added on 28 December 2026, before anything was judged

Electricity use has been measured by now, and the four ways were compared on 2011 to 2019. Change in range loss on the 351 window days there, average of three parts:

| Way | Window days | Statistic | Other days |
|---|---|---|---|
| One window | 0.6% better (0.1 to 1.1) | 1.6 | no change |
| **Each window** | 0.7% better (0.1 worse to 1.5 better) | 1.3 | no change |
| Storms | no change | 0.4 | 0.2% better |
| Storms and windows | 0.5% better (0.4 worse to 1.5 better) | 0.9 | 0.2% better |

By the plan, "each window" and "storms and windows" are judged. "Storms" is shown beside them. A gain of 2% is not in sight, but the rule stays as it is.

One more way was tried after rain had turned out to raise electricity use about twice as much on days off: storms, with an extra effect on weekends and holidays. On 2011 to 2019 it was no better than storms alone on window days (0.1%) and hardly better on the others (0.3%). It does not go on.
