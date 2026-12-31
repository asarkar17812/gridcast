# Can data other than weather make the load forecast better?

*Study of 27 December 2026. [The plan](#the-plan) was committed before any score was computed and is unchanged. No running forecast and no [2027 test](../forecasts/README.md) was touched. Shortened and given a figure on 31 December 2026; no result was changed, apart from one rounded digit, noted under the table.*

**No idea passes, so nothing is added to the model.** The best new information is what electricity buyers have ordered for the next day. It cut the range loss by 3.3% in 2016 to 2019, but in 2026 no gain was left on top of the weather corrections.

<img src="images/new_data.svg" width="820" alt="Chart. Buyers' orders helped, but no longer in 2026. How much lower the range loss of the forecast was with each kind of information. None passed. In brackets: 98.75% (2016 to 2019) and 95% (2025 and 2026) intervals. 2016 to 2019: Buyers' orders for tomorrow: 3.3% (0.7 to 5.7). Misses in the other zones: 0.5% (−0.2 to 1.2). Subway riders, 2018 and 2019: −0.1% (−0.4 to 0.0). 2025 and 2026, seen before: Buyers' orders, 2025: 3.9% (2.2 to 5.4). Buyers' orders, 2026: 0.8% (−1.6 to 3.3). Buyers' orders, 2026, on top of the weather corrections: here it fails: −0.15% (−2.5 to 2.3).">

Subway riders, misses in other zones and the week of world leaders at the United Nations add nothing that can be shown. *Range loss* and other words are explained [here](words.md).

## What follows

- **Buyers' orders may be tested once more, on new days only:** the same four terms, unchanged, on 2027. NYISO's archive so far keeps each day's file with its time, so this can be computed later. The gain for the forecasts of 21:00 and 06:00 has not been measured. By 21:00 all but two files of the years used here were out.
- **Closed:** other zones, subway riders, and a mark for the United Nations week. Riders did not help even when the day's own number was given, so no version known in time was run.
- **Sun and cloud** belong to the work on weather forecasts. The [rain, snow and sun](four_ideas.md) terms already use part of this.

**Count of ideas:** four with a chance, none passed. One limit, and one variant of it tried afterwards.

## Results

| Cut in range loss | 2016 to 2019 (98.75% interval) | Old years better | June to August, old years | 2025 | Jan to Nov 2026 | On top of the weather corrections, 2025 and 2026 | Passes |
|---|---|---|---|---|---|---|---|
| 1. Buyers' orders | **3.3% (0.7 to 5.7)** | 4 of 4 | 3.0% (-0.5 to 6.1) | 3.9% (2.2 to 5.4) | 0.8% (-1.6 to 3.3) | 3.6% and **-0.1%** | **No** |
| 2. Misses in the other zones | 0.5% (-0.2 to 1.2) | 3 of 4 | 0.4% (-0.9 to 1.7) | -0.3% (-1.1 to 0.4) | 0.1% (-1.0 to 1.2) | -0.5% and -0.3% | No |
| 3. Subway riders of the day itself | -0.1% (-0.4 to 0.0), 2018 and 2019 | 0 of 2 | -0.2% (-0.3 to 0.0) | -0.1% (-0.3 to 0.1) | 0.2% (-0.2 to 0.5) | -0.1% and 0.2% | No |

35,063 hours in 2016 to 2019 (17,520 for riders) and 16,765 in 2025 and 2026. Intervals for 2025 and 2026 are 95%, from whole weeks.

*Corrected on 31 December 2026:* the loss of buyers' orders in 2026 on top of the weather corrections had been rounded twice and stood in the table as -0.2%. The saved result is -0.145%.

**4. United Nations week:** load is 0.3% below what is usual against NYISO's forecast (-1.1 to 0.5, 70 days in 15 years). No mark. The test could not have seen an effect of half a percent, so it does not show that there is none.

### Buyers' orders

- **Strictly, it fails one of four points:** on top of the two weather corrections the cut in 2026 is -0.15% (-2.5 to 2.3), a loss.
- **The gain in the old years holds up, but not by much.** With blocks of eight weeks the interval is 0.1 to 6.0. The mean error falls by 3.7%. With the orders of the week before the gain vanishes (0.3%, -0.3 to 0.8), as it should.
- **It does not help where help is needed most.** On days of 9,000 MW or more it loses 4.2% in 2025 and 2026 (-10.2 to 2.9, 768 hours). In the old years it gained 2.5% there (-3.1 to 7.2).
- **Late files do not explain 2026.** Of the 153 files for July to November 2026, 44 came after 10:00. But from 20 July on, there is no gain on days with a file in time either (-2.5%, -5.5 to 0.7).

Looked at afterwards, the four terms do not tell one story. In the old years most of the gain came from the orders. In 2025 nearly all of it came from the traders, and in 2026 that was gone.

| Terms used alone | 2016 to 2019 (98.75%) | 2025 | Jan to Nov 2026 |
|---|---|---|---|
| Orders of the day and the hour | 1.7% (-0.7 to 4.0) | 0.2% (-0.5 to 0.8) | 0.7% (-0.05 to 1.5) |
| Traders' net position | 1.0% (0.2 to 1.7) | 3.1% (1.4 to 4.8) | -0.3% (-2.4 to 1.8) |
| Rest of the state | 0.0% (-0.3 to 0.2) | 0.1% (-0.1 to 0.4) | 0.0% (-0.2 to 0.1) |

### Rooftop solar

**The matter is not closed, and the test was not the limit the plan took it for.**

- **A perfect solar forecast,** used one for one, cuts the range loss by 0.7% (-0.5 to 1.9). That is more than the 0.5% set for closing it.
- **It gains in winter** (3.9%, 1.4 to 6.2) **and loses in summer** (-2.7%, -3.9 to -1.5). The likely reason is that more sun also means more air conditioning. In 2024 each MW of solar beyond the forecast went with 1.6 MW less load in winter, but with 1.2 MW *more* in summer.
- **Weighted by season** with these numbers from 2024, the same perfect forecast would cut 2.2% (1.1 to 3.3) in 2025 and 2026. This was tried after seeing the result, and nobody has a perfect forecast.

## Limits

- **The older years use a stand-in** for the frozen model: the same three models, fitted again, with an older weather bulletin and no solar. It behaves alike: its 90% range held 91% to 92% of hours in each year, and its mean error was 12% to 18% below NYISO's as published.
- **Correction to the plan:** NYISO posted its weather files for May to December 2019 again in January 2020. By the rule on posting times they count as late, so on 244 days of 2019 the stand-in had no such forecast. Without 2019 the cut from buyers' orders is 3.8% (1.2 to 6.0).
- **Two changes to the script:** one line before the first score, because it stopped on a table it could not match, and later the section on what was looked at afterwards. That changed none of the planned numbers.

**How it was checked.** An independent check wrote its own loss, regression and intervals, and got the same cuts. It found nothing in the terms that was not out by 10:00, and showed that the solar test is not a limit.

## The plan

Everything from here to *Reproduce* is as committed before the first score.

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

## Reproduce

[`new_data.py`](../scripts/new_data.py) holds the ideas and the scores. The results are in `data/audit/new_data.json`.

```powershell
.venv\Scripts\python scripts/new_data.py download   # NYISO's files, weather bulletins and subway riders into data/research, about 25 minutes
.venv\Scripts\python scripts/new_data.py old        # the three models on 2015 to 2019
.venv\Scripts\python scripts/new_data.py            # needs what evening_fit.py needs, about a minute
.venv\Scripts\python -m pytest tests/test_new_data.py -q
```
