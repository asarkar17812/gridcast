# Does more weather data help on heavy weather days?

*Plan of 28 December 2026, written before any forecast for 2015 to 2019 was made with these ideas. Separate from the frozen model, its [2027 test](../forecasts/README.md) and the comparisons fixed for 2027, which stay as they are. A pass changes no forecast by itself.*

*Range loss* is the score of the whole forecast range, and lower is better. Brackets hold 95% intervals.

## The plan

**Why.** Gridcast misses by more on days of storm, snow, heat and cold. Its daily forecast uses the weather forecast for three stations, Central Park, LaGuardia and Kennedy. The evening and same-day forecasts read one newer bulletin each. Three things could be added for free: fetching the weather more often, more places, and other kinds of record, such as chances of rain and thunder.

**Four questions.**

1. **More often.** Forecasts brought up to date at 09:00, 12:00, 15:00 and 18:00 for the rest of the day: does it help to fetch the weather again each time, instead of keeping what was known at 06:00?
2. **More places.** Do eight stations do better than three? The five others are Newark, Teterboro, White Plains, Farmingdale and Islip.
3. **Rain and thunder during the day.** Do the chances of rain and thunder in the newest bulletin, and the rain measured so far, help at 06:00 to 18:00?
4. **Rain and snow at 10:00 the day before.** Does the forecast of rain and snow help the daily forecast?

**Tested before and not repeated:** [more weather models, stored heat and the sea breeze](hot_days_weather.md) in summer, a [fresher bulletin](fresher_bulletin.md) at 21:00, 06:00 and [10:00](fresher_bulletin_ten.md), and ranges widened by the chance of storms ([extreme demand](extreme_days.md)). Question 4 was [asked of 2025 and 2026 before](four_ideas.md), where
rain, snow and sun together gained 0.5% (0.2 to 0.9), and the evening forecast uses them. For the older years it is new.

### The data

| Record | From | Used for |
|---|---|---|
| LAMP, the National Weather Service's station bulletin: every hour, 25 hours ahead | NOAA's archive | Temperature, humidity and cloud during the day; chances of rain and thunder |
| GFS MOS, its bulletin of 00 UTC for the next days | Iowa Environmental Mesonet | The weather that the 10:00 forecast of old years knew; chance and amount of rain and snow |
| Hourly airport reports at the eight stations | Iowa Environmental Mesonet | The hours of the day already past |
| Watches, warnings and advisories for the five boroughs | Iowa Environmental Mesonet | Which days count as heavy weather |

- **When it counts as known.** A bulletin counts two hours after its start, the load of an hour two hours after that hour starts. Airport reports count up to the start of the bulletin.
- **Heavy weather** is a day on which a watch, warning or advisory for heat, cold, snow and ice, wind, heavy rain, thunderstorms or a tropical storm is in force in one of the five boroughs and was sent before 06:00 of that day. The National Weather Service draws this line, not the load and not the author.
- **Years.** 2011 is only learnt from. 2012 to 2014 served to choose. 2015 to 2019 are judged once. They have judged [other questions](README.md#studies-on-past-years) before, among them the gains for known load at 06:00, but no forecast with any of these weather terms. 2020 to 2022 are left out: a pandemic year and two closed years.

### The forecasts compared

They start from Gridcast's forecast of 10:00 the day before, made again for the old years as in [the study of the structure](structure.md), with the terms of question 4 added.

At each hour the misses known so far (today, the two days before hour by hour, the means of five more) and the weather terms explain the misses of the hours left. Each hour has its own gains for the known misses. All hours share the weights of the weather terms. Both are fitted together, so weather counts only for what the known load does not say already. One factor for the
range by hours ahead follows. Everything is fitted again each month on the days before it.

Weather terms, each for warm, cold and mild days:

- **News,** the newest knowledge less the bulletin that the 10:00 forecast used: temperature and wet bulb over the day, over the last six hours, and over the hours whose load is known; cloud.
- **Rain and thunder** (question 3): chance of each in the hour and over the rest of the day, and the rain so far.
- **Rain and snow** (question 4): chance of rain, amounts of rain and snow in the six hours and over the day, in four parts of the day.

### What was seen on 2011 to 2014

**How much is there to win?** In hindsight, with the measured weather in place of the forecast one, each month predicted from the others. Mean error of the 10:00 forecast in MW, 2011 to 2014:

| Known perfectly, one after the other | All days | Days with any warning | Heat | Snow and ice | Thunderstorms |
|---|---|---|---|---|---|
| Nothing: the forecast as it was | 127 | 191 | 276 | 113 | 278 |
| Temperature, humidity and cloud at the three stations | 109 | 162 | 239 | 99 | 214 |
| The same at five more stations | 109 | 163 | 237 | 99 | 217 |
| Rain, thunder, snow and wind | 108 | 161 | 235 | 93 | 211 |
| Weather balloon: storm energy, water in the air | 108 | 159 | 231 | 94 | 207 |
| The warnings themselves | 108 | 159 | 230 | 94 | 207 |

Even perfect knowledge of five more stations would bring nothing over all days. The balloon and wind brought little here or in the forecasts, and the warnings themselves nothing clear, so they are in no question.

**The four questions on 2012 to 2014,** where their settings were chosen. About 40 variants were tried, so these gains are flattered. Change in range loss, positive is better:

| | All days | Heavy weather, 122 days |
|---|---|---|
| Weather fetched again during the day | 0.3% (-0.1 to 0.7) | 0.4% (-0.6 to 1.3) |
| Eight stations for three | 0.1% (-0.2 to 0.3) | -0.3% (-1.0 to 0.1) |
| Rain and thunder during the day | 0.4% (0.0 to 0.9) | 1.9% (0.7 to 3.6) |
| Rain and snow at 10:00 the day before | 0.5% (0.2 to 0.8) | 2.0% (0.9 to 3.5) |

### The rule

Each question is judged once, on 2015 to 2019. The forecasts made at the different hours of the day are taken together. It passes if all of these hold:

1. **Enough.** Questions 1 and 2: the range loss over all days falls by at least 0.5%. Questions 3 and 4: on heavy weather days it falls by at least 1%.
2. **Clear.** The statistic on the same days is at least 2.5: the mean weekly saving over its standard error, made smaller by the project's factor of 1.3 for weeks that hang together. Four questions share an error of 2.5%.
3. **No harm.** Over all days the range loss falls, and on the days without heavy weather it does not rise by more than 0.2%.

A question that passes is then looked at on 2025 and 2026. These years have been seen many times: they can hold an idea back and cannot confirm it. Only an idea that passes and gains on their heavy weather days as well is proposed for the next version.

**Shown besides, deciding nothing:** three stations against Central Park alone, the newest weather against the known load alone, what perfect temperatures would bring during the day, the forecasts made later in the day against that of 06:00, and every kind of weather by itself.
