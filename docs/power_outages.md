# Can power outages be forecast by borough and by district?

*Plan of 31 December 2026. The plan was committed before any forecast for 2022 to 2026 was made with this method.*

## The plan

### What is asked

For each day, on the morning of that day and of the two days before it: how likely is a power outage in a part of New York City, and is that chance worth more than the usual chance of the place at that time of year?

No public record holds both the place and the size of outages, so two events are tried. Both are for a whole calendar day in New York time.

| | The event | Areas | Source |
|---|---|---|---|
| **Homes without power** | At some reading at least 1,000 customers are without power at the same time | 5 boroughs | The utilities' outage maps, read every 15 minutes since November 2014 (EAGLE-I, Oak Ridge National Laboratory, CC BY 4.0) |
| **Reports** | People in at least two different buildings report to 311 that they have no electricity | 59 community districts | 311 Service Requests, type *Electric*, *Power outage* (NYC Open Data) |

- A **customer** is an account with its own meter: a home, or a whole building. In Manhattan it is often a building, so few outages there reach 1,000.
- **Reports are not outages.** They go to the city's housing department. A fault inside one building counts, and a call to Con Edison alone does not. Two buildings are asked for because one is most often a fault of its own.
- **Gaps:** EAGLE-I has no numbers for Manhattan and Staten Island from 15 November 2017 to 25 September 2019, so these days are left out there. On other days without a row for a borough no outage was shown, and the day counts as one without.

### The forecast

Regressions with few terms and fixed penalties (`src/gridcast/outages.py`): the area, the season, and nine terms of the weather forecast. These are gusts above 18 and above 32 knots, warm and humid air above two levels (over three days, because heat builds up), rain, thunder, cold below 25 °F, snow, and ice. The reports also get the weekday and how many reports came lately, up to two days before the day of making.

The weather forecast is the station bulletin that is out before 5:00 in New York on the day of making, for LaGuardia, Kennedy, Central Park and Newark: GFS MOS up to 2018, the National Blend of Models from 2019. Each year is forecast with weights learnt from earlier years only.

The method was chosen on the years up to 2021. Weights from measured weather did worse, and so did boosted trees. Weather warnings as further terms added 0.2%, so they are left out.

### What it is compared with

1. **The usual chance:** the area's own rate at that time of year, from all earlier years. For the reports it follows the district's mean of the last 365 days.
2. **A rule from warnings:** the usual chance, raised by a fixed factor for each kind of warning, watch or advisory (wind, heat, rain, snow, thunderstorms) that the National Weather Service had sent for the borough and day before 10:00 on the day of making.

### The test

- **Days:** 1 January 2022 to 31 December 2025 for the boroughs, where the source ends, and 1 January 2022 to 28 December 2026 for the districts.
- **Score:** the *surprise*, minus the logarithm of the chance given to what then happened. Lower is better. It punishes a small chance given to a day with an outage hard. Beside it stands the mean squared error of the chance.
- **Intervals** come from 4,000 resamplings of whole weeks, all areas together. There are two questions, so each interval is a 97.5% one.
- **The question is asked of tomorrow's forecast,** for each event by itself. It passes if all of this holds:
  1. The surprise is at least 2% below that of the usual chance, and the interval lies above zero.
  2. The squared error is below that of the usual chance, and the interval lies above zero.
  3. The surprise is below that of the rule from warnings, and the interval lies above zero.
- **The chances must also be true.** The events expected must be 0.8 to 1.25 times those that happened over all days, and 0.67 to 1.5 times over the days with a chance of 10% or more. If only this fails, the site may say "higher than usual", but no percentage.
- **Today and the day after** are shown only if each passes points 1 and 2 by itself.
- An event that fails is not forecast on the site. The past record of the area is shown in its place.

### What was seen before

The two records were looked at for all years to find out what they are: the number of large outages by year and by month, the worst days, the number of reports by year, and whether the two records move together (weakly: rank correlation 0.17 to 0.32 by borough). No weather was set beside a day after 2021, and no forecast was made for one.

The threshold of 1,000 customers and that of two buildings were set by how often they are reached, 5.7% of borough days (2017 to 2021) and 3.1% of district days (2018 to 2021), and not by how well they can be forecast.

On those years, forecast in the same way, the surprise of tomorrow's forecast was 6.8% (95% interval 4.1 to 9.6) below the usual chance for the boroughs and about 4.9% for the districts, whose chances above 10% were about a fifth too high.
