# Next load model: do weekend holidays need a mark?

*26 December 2026. No running forecast and no [2027 test](../forecasts/README.md) was touched. Later ideas are in [four further ideas](four_ideas.md). Shortened and given a figure on 31 December 2026; no result was changed.*

**No. A holiday on a Saturday or Sunday lowers electricity use by about 1%, a holiday on a weekday by 9.5%.** The 1% is not established, so the next model keeps the calendar of the frozen one, which marks holidays only on weekdays.

<img src="images/next_load_model.svg" width="820" alt="Chart. A weekend holiday is almost a usual weekend. How much less electricity the city used than on the same kind of day without a holiday, 2005 to 2019. In brackets: 95% intervals. Holidays on a weekday, 148 marked days: 9.5% (8.7 to 10.4). Holidays on a weekend, 16 days: 1.0% (−0.4 to 2.5).">

A *mark* is an input that tells the [load model](load_model.md) that a day is special. Other words are explained [here](words.md).

## Why it was asked

The frozen calendar marks a holiday only on the weekday on which it is observed. Friday 3 July 2026 was marked. Saturday 4 July was not, and was taken for the day after a holiday. The model forecast 400 MW too much on average that day.

The missing mark explains little of this. With a full mark the forecast is still 369 MW too high. NYISO's own forecast, from which the model starts, was 365 MW too high.

## How strong a mark should be: 2005 to 2019

The recent data hold two weekend holidays, too few to learn from. February 2005 to December 2019 hold 16. From a regression on recorded temperature and humidity, weekday, season, month and the calendar marks:

| | Days | Fall in load (95% interval) |
|---|---|---|
| Days the frozen calendar marks | 148 | 9.5% (8.7 to 10.4) |
| Weekend holidays, on top of the usual Saturday or Sunday | 16 | 1.0% (-0.4 to 2.5) |
| The second as a share of the first | | 0.10 (-0.04 to 0.26) |

- **The rule,** fixed before the numbers were computed: no mark unless the interval for weekend holidays lies wholly above zero. It does not. A full mark, a share of 1, is far outside the data.
- **NYISO's forecast gives no reason for a mark either.** On these 16 days load came in 3.0% (0.8 to 5.0) *higher* against it than on other weekend days, mostly before 2013. A lower forecast would have been worse.

## With and without a full mark: November 2023 and January 2024 to November 2026

The mark changes nothing that matters. Monthly refits on past data only. A minus sign means that the mark makes it worse.

| Average of three models | Days | Mean error, MW | Range loss, MW | Range loss cut by the mark |
|---|---|---|---|---|
| Ordinary weekdays | 711 | 105.7 → 105.7 | 30.51 → 30.52 | -0.02% (-0.03 to 0.00) |
| Ordinary weekends | 304 | 95.4 → 95.4 | 28.21 → 28.22 | -0.03% (-0.06 to 0.00) |
| Holidays on the weekday observed | 34 | 121.2 → 121.0 | 34.73 → 34.67 | 0.17% (-0.06 to 0.43) |
| Days after a holiday | 32 | 99.9 → 99.7 | 29.56 → 29.54 | 0.06% (-0.12 to 0.25) |
| 24 December to 2 January, other days | 12 | 71.8 → 71.8 | 22.08 → 22.08 | too few weeks |
| Weekend holidays | 2 | 211.2 → 210.9 | 57.5 → 56.1 | too few weeks |

The two weekend holidays point in opposite directions:

| Mean error, MW | Average of three | Weather-driven part alone |
|---|---|---|
| Saturday 11 November 2023 | 22 → 53 | 27 → 98 |
| Saturday 4 July 2026 | 400 → 369 | 409 → 344 |

For the weather-driven part alone, the model that may [replace the average](v2_2027_rule.md), ordinary days change by -0.02% (-0.06 to 0.01).

## What this does not settle

- **4 July may be different.** Its three weekend dates in 2005 to 2019 fell by 7.6, 4.3 and 3.9%. This was seen after the fact, on three days, and is no basis for a rule.
- **A fall of about 1% may be real.** It would be a tenth of a full mark, or about 3 MW on 4 July 2026. Without the weeks around Hurricane Sandy, which hold one of the 16 days, it is 1.3% (0.0 to 2.7), on the edge of the rule. That would mean a mark of 0.1.
- **2023 to 2026 has been seen many times** and confirms nothing. The old years have no archived weather forecast here, so they test load and NYISO's forecast, not the model itself.
- **Other weekend holidays in the 2027 test:** 19 June, 4 July and 25 December. The frozen model treats them as before.

## The code

- [`load_next.py`](../src/gridcast/load_next.py) holds the mark with a strength from 0 to 1 and calls the frozen models without changing them. Its strength is 0, which gives the frozen forecast exactly.
- [`holiday_check.py`](../scripts/holiday_check.py) holds the rules and both analyses. The results are in `data/audit/weekend_holidays.json`.

```powershell
.venv\Scripts\python scripts/holiday_check.py download   # 37 MB into data/research
.venv\Scripts\python scripts/holiday_check.py strength
.venv\Scripts\python scripts/holiday_check.py compare    # needs build_load_inputs.py
.venv\Scripts\python -m pytest tests/test_load_next.py -q
```
