# Demand in each community district

*Method and results of 31 December 2026. [The checks](#the-checks-written-down-before-the-first-one-was-run-31-december-2026) were committed before the first was run and are unchanged. What was changed after seeing results is [listed](#changed-after-seeing-results).*

**In short:** Gridcast's forecast for the city can be split over 58 of its 59 community districts, as an estimate. How much each district uses rests on measured use by ZIP code and month: a year ahead, a typical ZIP code area's part of the city was off by 4.3%. When it uses it comes from models of typical buildings. No hourly use of any part of the city is public, so the hours can't be checked one by one, and in winter not at all.

## How a number is made

<img src="images/local_demand.svg" width="820" alt="Flow chart. Measured use by ZIP code and month, and what is known of the buildings, give how much each district uses, which was tested on measured use. Models of typical buildings, hour by hour, give when it uses it, fitted to the city's hours only. Both split Gridcast's daily forecast for the city into each district's hours, an estimate for 58 districts.">

1. **How much.** Con Edison reports to the state what homes and what businesses use in each ZIP code and month. For each of 175 ZIP code areas, a fit splits this into use on a mild day and use for each degree of heat or cold.
2. **Which district.** Where an area lies in several districts, its use is divided by what its buildings hold: flats, floor area by use, and the electricity that large buildings report to the city.
3. **What the registry leaves out.** Public housing's use is published by development. Schools, hospitals and other public buildings count with their own reports, or else their floor area.
4. **When.** Each kind of building has a day's course from the U.S. laboratories' models ([ResStock and ComStock](https://www.nrel.gov/buildings/end-use-load-profiles.html)). The models' ups and downs are larger than the city's. Three numbers damp them until they fit the city's own hourly total.
5. **Each day.** The parts of all districts, for the day's hours, kind of day and temperature, are multiplied by Gridcast's forecast for the city.

What is left, about 10% of the city, belongs to no district here: trains, airports, street lights and other public use that no source places. It is the difference between the city's total, less 4.5% lost on the way, and everything above. So if a building's use is missing from the sources, it hides there. Queens 14, the Rockaways, has another utility and is not in Gridcast's forecast.

## Results

**1. A year it hadn't seen** (172 areas, July 2025 to June 2026, mean of 12 months)

<img src="images/local_demand_year.svg" width="820" alt="Chart. Measured use is what matters. How far off the typical ZIP code area's part of the city's use was, July 2025 to June 2026, a year it hadn't seen. This method: 4.3%. Its part in the year before: 5.5%. Split by floor area: 24.5%. Split by residents: 62.4%.">

| Each area's part of the city's use, by | All differences added | Typical (median) area |
|---|---|---|
| **This method** | **5.1%** | **4.3%** |
| Its part in the year before | 6.1% | 5.5% |
| Floor area | 27.4% | 24.5% |
| Residents | 60.7% | 62.4% |

The lead over the year before is small. Measured use by area is what matters, more than the method.

**2. Places it hadn't seen.** From its buildings alone, a typical area is off by 11.4% (all differences: 12.4%). Two neighboring areas known only together are split with a typical miss of 5.0% (by floor area 5.8%, in halves 20.9%). That is what happens inside an area that lies in two districts.

**3. Busiest hours.** Con Edison publishes four hours in which each of its local grids is busiest in summer.

| The busiest hour falls into these four hours | List of 2022 | List of 2024 |
|---|---|---|
| **This method** | **60 of 66** | **55 of 66** |
| Before the change below | 54 | 50 |
| Every grid at the city's busiest hour, 4 PM | 47 | 50 |

4 PM lies in two of the four windows, so many are hit for free. The method puts business grids earlier than residential ones, as the lists do, but too close together: it has none after 6 PM, where the list of 2024 has three. The estimated peaks differ from those published for 2022 by 12% in the middle case, partly because I placed the grids' maps by hand.

**4. The state's busiest hour.** Con Edison gives each area's part in that hour (its capacity tag).

| Typical area's difference | 6 Sep 2023, 5 PM | 8 Jul 2024, 5 PM | 24 Jun 2025, 6 PM |
|---|---|---|---|
| **This method** | **4.8%** | **4.0%** | **4.3%** |
| Its part in yearly use | 8.6% | 6.9% | 8.1% |
| Floor area | 17.8% | 18.0% | 17.6% |

This says less than it seems to. The tags of homes follow their summer bills closely, so they are partly calculated and not metered, and the method now takes one number from them. In the independent check, summer bills with one factor each for homes and businesses came within 5.5% of the tags, all differences added. The method has 4.6 and 5.5% in 2024 and 2025.

## How far to trust this

- **How much:** good to roughly 5 to 10% for most districts, my judgment from checks 1 and 2.
- **When:** a model. Real differences between districts within a day are probably larger than shown, because all businesses are damped alike.
- **Winter:** no source tells anything about the hours.
- **Weak spots:** some areas have few usable readings for businesses. Theirs are calculated from their tags: 10309 and 10312 (Staten Island 3), 11355 (Queens 7), 10040 (Manhattan 12), 10029 (Manhattan 11) and 10475 (Bronx 10). The towers of Brookfield Place (Manhattan 1) count with their owners' reports.
- **No range is given.** Nothing public shows how far off single hours are.
- **The course of the trains' use** is my guess. It moves a district by 2% at most.

## Changed after seeing results

An independent check on 31 December found two faults and one weakness. All were repaired the same day, after all four checks had been seen.

- **Counted twice:** some public buildings had reported twice, and some city-owned buildings are let to tenants who are in the registry already. Repairing this moved single districts by up to about a tenth. Check 2 improved from 12.1 to 11.4% for the typical area.
- **Left out:** the towers of Brookfield Place, which the registry withholds.
- **Homes' cooling:** the models had homes at half of all metered use in the state's busiest hours. By the tags it is 39%. Homes' cooling is now nearly steady through the day, so that they agree. Businesses' cooling follows the day more. This raised the hits in check 3, which had no part in it.
- **Electric heating** is spread evenly over the day, because the models' course did not show in the city's total.

Later that day all sources were downloaded again from zero. This showed that the use of the housing authority's own offices had been counted to Manhattan 7, and that one of its buildings in Manhattan 4 was not recognized as its own. The repair lowered Manhattan 7 by about 0.5% and moved no other district by more than 0.1%. The checks came out the same, up to 0.1 points.

## Run it

```
python scripts/local_demand.py get       downloads what is public (about 200 MB, 5 minutes)
python scripts/local_demand.py fit       makes app/api/areas.json and app/api/local_usual.json
python scripts/local_demand_check.py     the four checks, to data/audit/local_demand.json
```

`get` was put together after the downloads. Its parts were tried and gave the same data, but it has not been run as a whole. Check 3 also needs two documents by Con Edison, saved by hand: its Demand Response Annual Report for 2022, from the state's Department of Public Service, and its call windows for 2024. The [app](../app/README.md#the-hourly-gathering) splits each new forecast with [`areas.py`](../app/api/areas.py). The registry adds half a year of data twice a year, and `fit` can then be run again.

Data includes information from the ComStock™ dataset developed by the National Laboratory of the Rockies (NLR) with funding from the U.S. Department of Energy. [All sources and their terms](../data/README.md#sources-and-terms).

## The checks, written down before the first one was run (31 December 2026)

What is made: Gridcast's forecast for the city, split over the 59 community districts for each hour. The size of each district comes from measured
use by ZIP code and month (New York's Utility Energy Registry), from the city's reports on large buildings (Local Law 84) and from tax lots (PLUTO).
The hours come from the national laboratories' building models (ResStock, ComStock), fitted to the city's own hourly total.

1. **Size, on months it hasn't seen.** Fit on October 2023 to June 2025. For July 2025 to June 2026, the share of each ZIP code area in the city's
   measured use, each month. Beside it: (a) by floor area, (b) by residents, (c) each area's share of the twelve months before. Miss: the sum of
   all absolute differences as a share of the city's use, and the median area's difference in percent.
2. **Size, on places it hasn't seen.** Each ZIP code area estimated from its buildings alone, with that area left out of the fit. And pairs of
   neighboring areas, measured only together and split by their buildings: how far off is the split? This is what happens inside a ZIP code
   that lies in two districts.
3. **Hours.** No measured use by hour is public for any part of the city. Con Edison publishes in which of four windows (11 to 15, 14 to 18, 16 to 20,
   19 to 23) each of its neighborhood grids peaks in summer (lists of 2022 and 2024), and how high each peak was expected to be (2022). For the
   hottest weekdays: does the hour of the highest estimate fall into the published window? Beside it: every area with the city's own shape.
   And how far is the estimated peak from the published one?
4. **Peak hour by ZIP code.** The registry also gives each area's part in the hour of the state's highest use (the capacity tag). The same comparison
   as in 1, for that hour.

Nothing is changed after seeing 3 and 4 without saying so here.
