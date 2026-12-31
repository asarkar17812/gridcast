# Does Gridcast improve the timing of a two-hour discharge?

*Tested on 26 December 2026, on days seen before. The rule, the script and the result entered the repository together, so that the rule came first
rests on the author's word. No result file is saved: the figures are what the script printed. Shortened and given a figure on
31 December 2026; no result was changed.*

**The answer:** no clear gain. A battery can lower the city's highest hourly electricity use of the day, its peak, by discharging
in the right two hours. In a simulation Gridcast's forecast did not pick those hours better than the forecast of the grid
operator (NYISO). The peak came out 0.096 MW higher on average, which could be chance.

<img src="images/peak_timing.svg" width="820" alt="Chart. No clear gain from Gridcast's choice of hours. How much lower the city's daily peak was in a simulation when Gridcast, not NYISO's forecast, chose the two hours. Both years had been seen before. In brackets: 95% intervals. 2025, 363 days: −0.148 MW (−0.358 to +0.054). January to November 2026, 334 days: −0.040 MW (−0.221 to +0.144). Both together, 697 days: −0.096 MW (−0.238 to +0.040).">

The peak meant here is the measured load, the electricity the city used, plus what the battery takes and less what it gives. The
[page of words](words.md) explains intervals and names.

## Result

**Stop.** To go on, the rule fixed before scoring asked for a positive mean in both periods and a pooled interval above zero.
The mean was negative in both periods, and the pooled interval includes zero. The test found no clear benefit or harm.

| Period | Days used / excluded | Common hours | Mean peak reduction in MW (paired 95% interval) |
|---|---:|---:|---:|
| 2025 | 363 / 2 | 8,712 | −0.148 (−0.358 to +0.054) |
| Jan–Nov 2026 | 334 / 0 | 8,016 | −0.040 (−0.221 to +0.144) |
| Pooled | 697 / 2 | 16,728 | −0.096 (−0.238 to +0.040) |

The two forecasts mostly chose the same hours. Gridcast changed the start on 60 of 697 days (8.6%), and only 33 days (4.7%) had
a different realized peak:

| Period | Start changed | Peak changed | Lower with Gridcast | Higher | Start changed, peak unchanged |
|---|---:|---:|---:|---:|---:|
| 2025 | 33 | 20 | 7 | 13 | 13 |
| Jan–Nov 2026 | 27 | 13 | 6 | 7 | 14 |
| Pooled | 60 | 33 | 13 | 20 | 27 |

This is an idealized change in the city's peak. It says nothing about earnings or the real effect on the grid.

## Decision and score

At 10:00 New York time the previous calendar day, choose the earliest start
from 05:00 through 20:00 minimizing the maximum hourly forecast load plus
charge minus discharge. Commit once using either the archived Gridcast
median or NYISO's published NYC forecast, with no revisions. Use the same
[20 MWh, 10 MW battery](../src/gridcast/battery.py) for both. Charge at
5/0.95 MW in the hours beginning 03:00, 04:00, 22:00 and 23:00. Discharge at
9.5 MW for two consecutive hours. With 95% efficiency each way, the battery
starts at 10 MWh, fills to 20, empties and closes at 10. The script checks
power and stored energy for every allowed start.

For each day subtract the realized net peak under Gridcast from the one under
NYISO. Average over all usable days, including ties. Resample the paired
daily differences in New York Monday–Sunday weeks 4,000 times (seed 0).
Keep partial weeks and divide each draw's sum by its number of days. Report
the 2.5th and 97.5th percentiles. The pooled calculation groups weeks across
the year boundary.

Both forecasts and valid measured load must cover every hour of a day.
The known invalid readings span 5 and 6 May 2025 in New York, excluding
both days. Each period includes one 23-hour day and one 25-hour day.
This exploratory replay assumes the archived forecast timing and final
NYC load. It measures an idealized change in zonal peak, with no inference
about revenue, network constraints or actual grid impact. What battery timing
earns is in the [feasibility report](feasibility_report.md#battery-the-untapped-value-is-in-the-next-few-hours).

## Reproduce

Run from the checkout with the existing private load inputs and median
forecast archives. The script reads only the relevant columns and dates
and prints aggregate results and excluded dates.

~~~powershell
python -m pytest -q tests/test_peak_timing.py
python scripts/peak_timing.py --silver path/to/data/silver
~~~
