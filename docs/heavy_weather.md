# Does more weather data help on heavy weather days?

*Plan and results of 28 December 2026. [The plan](#the-plan) was committed before any forecast for 2015 to 2019 was made with these ideas, and is unchanged. Exploratory where it uses 2025 and 2026, which have been looked at many times. The frozen model, its [2027 test](../forecasts/README.md), the record and the forecasts that run every day are not touched.*

**In short:**

- **Rain and snow help the daily forecast.** With the forecast of rain and snow for the next day, the range loss on heavy weather days fell by 3.2% (1.5 to 5.0) in 2015 to 2019. That is the only one of four ideas that passes. Part of it is a plain correction: rain and snow alone bring 2.5% (0.9 to 4.2). Snow and ice days gain most.
- **Fetching the weather more often during the day brings little by itself,** 0.7% (0.3 to 1.1). What helps during the day is the newest load.
- **More stations bring next to nothing.** Even perfect knowledge of the weather at five more places would not have helped.
- **The most that better weather forecasts could bring lies in temperature.** With perfect temperature, humidity and cloud at the three stations the mean error would have been 11% lower in 2015 to 2019 and 19% lower in 2025 and 2026.

*Range loss* is the score of the whole forecast range, and lower is better. Brackets hold 95% intervals from resampled weeks.

## Results

### Heavy weather days are harder

Mean error of the daily forecast in MW, beside that of days without a warning in the same months. *Mean miss* is above zero when the city used more than forecast.

| Warned of | 2015 to 2019: days | Mean error (usual) | Mean miss | 2025 to October 2026: days | Mean error (usual) | Mean miss |
|---|---|---|---|---|---|---|
| Heat | 60 | 255 (187) | +70 | 26 | 306 (167) | -47 |
| Cold | 12 | 194 (79) | +187 | 10 | 133 (85) | +108 |
| Snow and ice | 62 | 109 (77) | +52 | 18 | 133 (87) | +71 |
| Wind | 54 | 104 (83) | +23 | 28 | 81 (79) | +42 |
| Heavy rain | 140 | 210 (150) | -50 | 42 | 209 (155) | -50 |
| Thunderstorms | 51 | 212 (160) | -12 | 31 | 221 (147) | -62 |
| Any of these, or a tropical storm | 310 | 180 (132) | +9 | 121 | 174 (123) | +5 |

On cold and snowy days the city uses more than forecast, on days of heavy rain less.

### The four questions, 2015 to 2019

1,826 days, 221 of them with a warning sent before 06:00. Cut in range loss:

| | All days | Heavy weather | Other days | Asked | Statistic (2.5 asked) | Passes |
|---|---|---|---|---|---|---|
| 1. Weather fetched again during the day | 0.7% (0.3 to 1.1) | 0.1% (-1.0 to 1.4) | 0.8% | 0.5% over all days | 2.4 | No, narrowly |
| 2. Eight stations for three | 0.2% (0.0 to 0.4) | 0.3% (-0.4 to 1.0) | 0.2% | 0.5% over all days | 1.7 | No |
| 3. Rain and thunder during the day | 0.9% (0.5 to 1.3) | 2.5% (0.9 to 4.1) | 0.5% | 1% in heavy weather | 2.3 | No, narrowly |
| 4. Rain and snow at 10:00 the day before | 1.2% (0.8 to 1.7) | 3.2% (1.5 to 5.0) | 0.9% | 1% in heavy weather | 2.8 | **Yes** |

- **Question 4 in MW:** the mean error falls from 177 to 172 on heavy weather days, and from 109 to 99 on days of snow and ice, whose range loss falls by 9.3% (4.1 to 14.9). Days of heat gain nothing (-0.3%).
- **Part of question 4 is not rain or snow.** Its terms can also correct a steady miss by season and part of the day. That correction alone brings 0.9% on heavy weather days. Rain and snow on top of it bring 2.5% (0.9 to 4.2), with a statistic of 2.3. This was asked by the review after the judging, so the verdict stays, but 2.5% is the fairer size.
- **It is uneven.** On top of the plain correction, heavy weather days gain 0.3, -0.5, 3.5, 3.1 and 7.3% in the five years. Without the days of snow and ice 1.4% is left (-0.2 to 3.1), which is not established.
- **Question 3 is not shown, and not refuted.** With warnings sent by midnight or by 10:00 counted instead of by 06:00, its statistic would have been just above 2.5.

### 2025 to October 2026

669 days, 97 of them with a warning sent before 06:00. NOAA's archive of hourly bulletins ends in October.

| | All days | Heavy weather |
|---|---|---|
| 1. Weather fetched again during the day | 0.1% (-0.6 to 0.7) | 0.3% (-1.1 to 1.8) |
| 2. Eight stations for three | 0.3% (-0.2 to 0.7) | 0.6% (-0.4 to 1.6) |
| 3. Rain and thunder during the day | 0.5% (-0.2 to 1.1) | 1.0% (-1.1 to 3.0) |
| 4. Rain and snow at 10:00 the day before | 1.0% (0.3 to 1.9) | 2.3% (0.1 to 4.6) |
| 4. The same beyond a plain correction | 0.9% (0.1 to 1.8) | 1.3% (-1.0 to 3.8) |

Question 4 gains here too, as the rule asks. On the 18 days of snow and ice it cuts 9.5% (1.8 to 16.3).

### How often to look again

A forecast for the rest of the day, made later in the day, against the one of 06:00 for the same hours:

| Made at | 2015 to 2019 | 2025 to October 2026 | Heavy weather, 2025 to October 2026 |
|---|---|---|---|
| 09:00 | 10.7% (9.3 to 12.0) | 9.2% (6.9 to 11.4) | 11.5% (5.7 to 18.1) |
| 12:00 | 19.3% (16.9 to 21.6) | 15.0% (11.4 to 18.7) | 19.1% (10.2 to 28.6) |
| 15:00 | 28.0% (25.3 to 30.6) | 19.3% (14.7 to 24.0) | 16.5% (5.8 to 28.1) |
| 18:00 | 33.6% (31.2 to 35.9) | 32.1% (26.2 to 37.4) | 25.3% (9.1 to 40.0) |

Nearly all of this comes from the load of the hours just past. [A forecast updated at noon](noon_forecast.md) has since been tested by itself. Question 1 is the part that fetching the weather again adds. It is small because the newer bulletins are only a little better: at noon their temperature for the hours left is off by 0.78 °C, that of 06:00 by 0.85 °C (2025 and 2026). A perfect one would cut the range loss of these forecasts by 14.0% (11.5 to 16.4).

### What perfect weather would bring

In hindsight, each month predicted from the others. Mean error of the daily forecast in MW:

| Known perfectly, one after the other | 2015 to 2019: all days | Any warning | 2025 to October 2026: all days | Any warning |
|---|---|---|---|---|
| Nothing: the forecast as it was | 124 | 180 | 113 | 174 |
| Temperature, humidity and cloud at the three stations | 110 | 158 | 92 | 142 |
| The same at five more stations | 109 | 156 | 92 | 141 |
| Rain, thunder, snow and wind | 105 | 143 | 90 | 138 |
| Weather balloon | 104 | 142 | 90 | 136 |
| The warnings themselves | 104 | 141 | 90 | 136 |

About four fifths of the error would remain with perfect weather at the airports, in part because these terms are simple.

**Street sensors.** The city measured the temperature with about 475 sensors in streets in the summers of 2018 and 2019. On 243 days they take 3.0 MW (-0.7 to 7.0) more off the miss than the three stations. The same readings moved by one or two weeks, which say nothing about the day, take off 0.5 to 4.6 MW. So no gain is shown.

## The sources and what they cost

| Source | What it adds | Past values as issued? | Cost |
|---|---|---|---|
| Rain and snow in the day-ahead station bulletin | Passes at 10:00 | Yes | Free. The daily forecast's bulletin has such columns already |
| LAMP, the hourly station bulletin | 0.7% during the day, not established | Yes, since late 2008 | Free, a few kB a station and run. Useful only with forecasts during the day |
| Five more airports | 0.2%, not established | Yes | Free, a few kB a day |
| Watches, warnings and advisories | Mark hard days. Nothing clear in the forecast | Yes, with the time sent, since 2005 | Free, a few kB a day |
| Weather balloon at Upton, twice a day | Nothing clear | Measured, not forecast | Free, a few kB a day |
| Street sensors (NYC Open Data) | No gain shown | Measured, two summers, not live | Free |
| [New York State Mesonet](https://www.nysmesonet.org/documents/NYS_Mesonet_Data_Access_Policy.pdf) | Not tested. Perfect knowledge of five more airports would have added nothing | Measured, not forecast | From $1,250 a year for one station by the hour, and $200 to set up live data |
| HRRR, NOAA's hourly forecast on a 3 km grid | Not tested | Yes | Free, but 1 to 4 MB for each field and hour forecast, so far more to download and store |

## What follows

- **Rain and snow are proposed for the daily forecast of the next version,** with the plain correction kept apart from them. The frozen forecast of 2027 stays as it is, and 2027 is the first year that can confirm the gain. *Added on 28 December 2026:* with sun, and with weights learnt again, they are in the [forecast of record](combined_2027.md) for 2027.
- **A forecast updated at noon** would help more than any new weather source, for the hours that are left. It needs no new data, only one more run a day.
- **No paid source is worth its price** on this evidence.

## Limits

- The bulletin for 10:00 in old years is GFS MOS, not the National Blend that is used today. In 2025 and 2026 the temperatures are the Blend's, and rain and snow still come from GFS MOS, whose weights were learnt on old years.
- Rain is known at eight stations, not as a map. A storm that misses the airports is not seen.
- From October 2019 the hourly bulletins start at half past, so they count as known one and a half hours after their start, not two. Their chance of thunder covers one hour from early 2018 and two before.
- The reading of the bulletins drops the rare values of 99, and the weather weights during the day are fitted after the gains for load, not exactly together with them. The review found that each moves a cut by at most 0.05 points.
- A warning counts by its last known times, which may have been changed after 06:00.

**Checked by a second program.** A separate review wrote its own reading of the bulletins, fit and scores from the plan. It got the same cuts to within 0.05 points and the same four verdicts, and found no use of later load or weather.

## Reproduce

```bash
python scripts/old_years.py download && python scripts/old_years.py build
python scripts/structure.py fit 2011-01 2019-12
python scripts/heavy_weather_data.py          # reads about 20 GB from NOAA, keeps half a gigabyte
python scripts/heavy_weather.py tables        # then ceiling, develop, judge, street, after
```

The figures are in [heavy_weather.json](../data/audit/heavy_weather.json). `after` needs the project's own files for 2025 and 2026, which are not public.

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
