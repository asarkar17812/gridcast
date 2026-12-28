# Do the days around a holiday change electricity use, above all in storms and heat?

*Plan of 28 December 2026, committed before electricity use on these days was looked at. Separate from the frozen model, its [2027 test](../forecasts/README.md) and the comparisons fixed for 2027, which stay as they are. A pass changes no forecast by itself.*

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
