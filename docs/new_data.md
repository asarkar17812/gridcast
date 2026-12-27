# Can data other than weather make the load forecast better?

*Plan of 27 December 2026, committed before any score was computed. The frozen model, its [2027 test](../forecasts/README.md) and the live forecasts are not touched.*

## The question

The model knows the grid operator's (NYISO's) forecast, its recent misses, the weather forecast and the calendar. Is there free information about demand itself, known at 10:00 the day before, that makes it better?

## What was looked at

About 30 sources were checked on 27 December 2026 for four things: free without an account, use allowed, history long enough, and out by 10:00 on the day before (D-1).

| Information | Source | Known at 10:00 on D-1 | From | Verdict |
|---|---|---|---|---|
| **What electricity buyers have ordered for tomorrow**, by zone | NYISO, zonal bid load (P-59) | Yes: posted at about 09:40 since the end of October 2014. Since late July 2026 often a little after 10:00 | 24 October 2014 with every part | Test 1 |
| **Misses in the other zones of the state** | NYISO, load and load forecast by zone | Yes, up to the hour that starts at 08:00 | 2005 | Test 2 |
| **People in the city:** subway riders | MTA by way of data.ny.gov | The day three or four days earlier | Daily since March 2020. 2017 to 2019 exist, published years later | Test 3 |
| **Big events:** the week of world leaders at the United Nations | Dates are public long before | Yes | All years | Test 4 |
| **Rooftop solar** | NYISO, estimated output and forecast by zone | The forecast is in the model already | November 2020 | Limit only |
| Growth of rooftop solar | State list of solar projects | Yes, a month or two old | 2000 | Slow: about 60 to 75 MW a year in the city, 621 MW by October 2026 |
| Electric cars and heat pumps | State registrations, rebates, city filings | A month or more old | 2011 to 2017 | Slow, see below |
| Office attendance (Kastle) | Company page | No, a week or two late | | Terms forbid it |
| Taxi and Citi Bike trips, hourly subway and bridge traffic | City, MTA, Citi Bike | No, one to twelve weeks late | | Too late |
| City event permits | NYC Open Data | Partly, and without attendance | 2013 | No size given |
| Neighboring regions (PJM, New England) | EIA-930 | Their forecast for D need not be out before 07:00 on D | 2015 | Not known in time |
| The same from PJM or New England directly | | PJM needs an account. New England's site refused the request | | Not used |
| Ontario's forecast | IESO | Yes | Early versions kept for 45 days only | No history |
| Demand response calls | NYISO messages | No, mostly after 10:40 on D-1 | 2000 | Too late |

**Electric cars and heat pumps get no test.** About 53,000 electric cars were registered in the city in December 2026. At 10 kWh a day (an assumption) they draw some 20 to 25 MW on average, and grow by a few MW a year. No source gives a figure in MW for heat pumps. Both change over months, and the model is refitted every month
and follows NYISO's misses of the last 28 days. Growth of 20 MW a year is less than 2 MW in 28 days.

## The tests

Each idea gets one version, fixed here. Ideas 1 to 3 have the form of the earlier corrections ([four further ideas](four_ideas.md)): the forecast's miss, in quarters of its 90% range and held within 3, is regressed on the terms with a ridge penalty of 2,400. Each term is held within 3, a missing one counts as 0,
and all levels move by the result, at most one quarter. Fits are renewed every month on days that ended at least two days before it. *MW in quarters* means divided by a quarter of that hour's 90% range.

**1. Buyers' orders.** By 05:00 on D-1 the companies that supply customers order most of tomorrow's electricity, from their own forecasts. The city's *orders* are fixed, bilateral and price-capped load together. Four terms, all in quarters:

- the day's orders against NYISO's forecast, $\log(\text{mean orders}/\text{mean forecast})$, less the usual, times the forecast of the hour
- the same for the hour, less the day's value and less the usual for that clock hour
- the traders' net position, virtual load less virtual supply, as a share of the day's forecast, less the usual
- the day's value for the rest of the state, less the usual

*The usual* is the median over the same kind of day (weekday, or weekend and holiday) in the 28 days before, if there are at least four. A file counts only if its own time is 10:00 on D-1 or earlier.

**2. Misses in the other zones.** For three groups of zones (Westchester and the Hudson Valley: G, H and I; Long Island: K; the rest: A to F) the miss of NYISO's forecast in percent of the forecast, less the city's own, times the city's forecast. Twice each: over the hours from 00:00 to 08:59 of D-1, and over all of D-2. Six terms.

**3. Subway riders.** First with riders of day D itself, which nobody has in time, as the most that this idea could give. The riders' number against the median of the same weekday in the four weeks before, in steps of 5%, as one term for the hours from 07:00 to 18:59 and one for the others. Marked days (holiday, day after, 24 December to 2 January)
count as 0 and are left out of the medians. Only if this passes in the old and in the seen years is the version known in time measured: the mean of the same number over the seven days up to D-4.

**4. The United Nations week.** Monday to Friday of the week in which the general debate opens (in 2005 the week of the summit), 2005 to 2019. Measure as for [school days](school_days.md): the day's miss against NYISO's forecast less the median miss of the same weekday up to three weeks before and after, without marked days and
without the days of that study.

**Limit for rooftop solar.** The frozen forecast is moved by NYISO's forecast of rooftop solar in the city less its later estimate, hour by hour. That is what a perfect solar forecast would bring. If it cuts the range loss by less than 0.5%, the matter is closed.

### Which years

- **Old years decide: 2016 to 2019.** The three models of the frozen average, unchanged, are fitted again on days from February 2013 on and forecast each month of 2015 to 2019. They get NYISO's load forecast and its own weather forecast of the time, and the National Weather Service's GFS bulletin in place of the National Blend, which did not
  exist yet. Rooftop solar has no forecast before 2020 and is left out. The corrections are fitted from 2015 on and scored from January 2016. For test 3 the riders begin in January 2017, so 2018 and 2019 are scored. These years were used before for holidays and school days only.
- **Seen years check: 2025 and January to November 2026,** on the frozen average itself, fitted from January 2024. Their load has been looked at many times, but never against these data.
- 2020 is left out because of the pandemic, and 2021 and 2022 stay closed.

### Pass mark

Range loss, the mean pinball loss over the seven levels. An idea is passed on to the next version of the model if

1. in the old years it cuts the loss by at least 0.5%, and the 98.75% interval of the cut (four chances, blocks of four whole weeks drawn with replacement, 4,000 times) lies above zero, and
2. it cuts the loss in at least three of the four old years (test 3: in both), and
3. June to August of the old years lose no more than 0.3%, and
4. it cuts the loss in 2025 and in January to November 2026, both against the frozen average and on top of its two weather corrections (the starting point in [all cases](all_cases.md)).

Test 4 passes as a mark did there: interval (98.75%, years drawn) without zero, the same sign in 2005 to 2012 and 2013 to 2019, and at least 0.5% of load.

### Checks that decide nothing

- Test 1 with the orders of the week before in place of the right ones. The gain should vanish.
- Test 2 with the city's own two misses instead of the other zones'.
- Mean error, coverage, the seasons, days of high load, and all ideas that passed together.

**Count of ideas:** four with a chance to pass, one limit. No idea gets a second version on these years. Repairs of errors in the code are allowed and noted. Everything is reported.
