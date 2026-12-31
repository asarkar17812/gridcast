# Load model notes

*Frozen and first scored on 2026 on 24 December 2026. Shortened and given a figure on 31 December 2026; no result was changed.*

This is Gridcast's backup. It forecasts New York City's electricity use, its *load*, for each hour of the next day. Since the [forecast of record](combined_2027.md) changed for 2027, it runs every day beside the newer model and stands in when that one fails.

**How it did:** from January to November 2026 it missed by 119 MW on average, the stronger simple rule by 125 MW and NYISO's own forecast by 130 MW. The gain came from outside summer. On the busiest days it was no better, and possibly worse.

<img src="images/load_model_days.svg" width="820" alt="Chart. Better on ordinary days, not on the hottest. January to November 2026, by the peak that NYISO forecast for the day. Shorter is better. Mean miss in MW. Below 8,000 MW: 291 days: Backup model: 101 MW. Benchmark: 113 MW. 8,000 to 9,000 MW: 29 days: Backup model: 182 MW. Benchmark: 186 MW. 9,000 MW or more: only 14 days: Backup model: 366 MW. Benchmark: 347 MW.">

[Range loss, intervals and other words](words.md) are explained on another page. NYISO is the grid operator, and "ISO forecast" below is its forecast.

## When to trust it

| ISO forecast peak for the day | Days in 2026 | Model error | Benchmark error | Inside 90% range |
|---|---|---|---|---|
| Below 8,000 MW | 291 | 101 MW | 113 MW | 89% |
| 8,000 to 9,000 MW | 29 | 182 MW | 186 MW | 93% |
| 9,000 MW or more | 14 | 366 MW | 347 MW | 75% |

- **Ordinary days:** use it. This is where the gain is.
- **Very hot days:** do not expect it to beat the ISO forecast.
  - In the 5% of hours with the highest forecasts in 2026 its error was about 7% *larger* than the benchmark's (interval from 16% larger to equal). Its 90% range covered 82%.
  - Both ran too high there, by about 180 MW (ISO) and 210 MW (model). Allow for load several hundred MW lower if storms, a holiday or demand response are possible.
- **Cold, changeable weeks:** the ranges can be too narrow. February 2026 covered 79%; the simple rules managed 82 to 83%.

## How it works

<img src="images/load_model.svg" width="820" alt="Flow chart. Three kinds of input known at 10:00 the day before: NYISO's forecast with how far it missed lately, the weather forecasts of NYISO and the National Weather Service, and the calendar with the latest electricity use up to this morning. All of them go to each of three models. The linear model makes a steady correction of NYISO's forecast. Boosted trees do the same job with many small decision trees. The weather-driven model works out the use from the weather and then blends it with NYISO's forecast. The plain average of the three is the forecast for each hour of tomorrow, with its range.">

It corrects the operator's forecast and does not replace it. In 2025 a plain model without that forecast had a 50% larger error than the operator (182 against 122 MW). It also runs at 10:00, about two and a half hours after the operator's file appears, and so sees more recent load.

The three models are fitted again every month, on past data only:

1. **[Linear](../src/gridcast/load_models/linear.py):** a regularised correction of the ISO forecast, plus a second model for how large the miss tends to be.
2. **[Boosted trees](../src/gridcast/load_models/trees.py):** small trees doing the same two jobs.
3. **[Weather-driven](../src/gridcast/load_models/weather.py):** load as a function of the weather, the calendar and the latest published load, fitted for each hour of the day by itself and then blended with the ISO forecast.

Each limits how far it may move the ISO forecast, and sizes its range from its misses in periods left out of the fit. So the range is wider when the day is harder to forecast. In full there are seven levels from 5% to 95%, averaged one by one. The middle one is the forecast.

**Inputs,** each used only if it was posted by 10:00 the day before:

- the ISO load forecast, recent load, and how far the two were apart
- NYISO's own weather forecast, and the National Weather Service blend at Central Park, LaGuardia and JFK
- NYISO's rooftop-solar forecast
- the calendar

## Results

Mean error in MW. The model was built and chosen on 2024 and 2025, so only 2026 is a test. Three opponents:

- **ISO forecast as published.**
- **Benchmark:** the ISO forecast with its mean miss of the last 28 days, by hour of the day, removed.
- **Stronger simple rule:** lets old misses fade out gradually instead, and adds a quarter of this morning's unusual miss.

| | 2024 (development) | 2025 (development) | **2026, Jan to Nov (test)** |
|---|---|---|---|
| ISO forecast as published | 111.9 | 121.3 | 129.9 |
| ISO, recent bias removed (benchmark) | 100.8 | 111.1 | 129.4 |
| ISO, stronger simple rule | 96.0 | 107.7 | 124.8 |
| **This model** | **92.5** | **102.6** | **119.4** |
| Cut against the benchmark | 8.2% (5 to 12) | 7.6% (4 to 11) | **7.8% (4 to 12)** |
| Cut against the stronger rule | 3.7% (2 to 6) | 4.7% (3 to 7) | **4.4% (3 to 6)** |
| Cut against ISO as published | 17.3% (13 to 22) | 15.4% (9 to 22) | **8.1% (4 to 13)** |
| Cut in June to August, against the benchmark | 3.6% (0 to 8) | 3.7% (-3 to 9) | **0.8% (-5 to 8)** |
| Hours inside the 90% range | 94% | 90% | **89%** |

Brackets are 95% intervals from resampling weeks. They cover variation within one year and run slightly narrow. The range loss fell 7.9% (4 to 12) against the benchmark in 2026.

By root mean square error, where large misses weigh more, the gains of 2026 are smaller: 176.6 MW for this model, 182.0 for the stronger rule (3.0% less) and 185.9 for the ISO forecast (5.0% less). In June to August it was 264.4 against the ISO's 260.6. *Added on 28 December 2026 from the saved scores.*

How much comes from each input and each of the three models: [what each part of the forecast adds](what_each_part_adds.md).

## Why summer is hard

These shares come from one-off analyses whose code is not in the repository. Shares of the summer 2026 error overlap and must not be added.

- About a third follows from errors in the day-ahead temperature forecast.
- Evening thunderstorms ending the heat held 11% of it, and 3 to 4 July another 5%. Both made load fall short of the forecast.
- Demand-response calls explain 1 to 2%. Rooftop solar and the May 2026 weather-model upgrade explain almost none.
- More than half remains unexplained.

## Known limits

- **The average earned nothing over its weather-driven part alone** (117.8 MW in 2026). It was chosen on 2024 and 2025 and kept, because switching after seeing 2026 would spoil the test. A simpler version is worth considering for the next one.
- **Holidays on a weekend are marked only on the weekday they are observed.** Saturday 4 July 2026 was taken for the day after a holiday. A mark on the day itself was [tested for the next version](next_load_model.md) and is not supported: weekend holidays differ little from other weekend days.
- **Load history is NYISO's final version.** A live system sees first-published values and could do slightly worse.
- **2026 has now been used.** Any changed model needs data from December 2026 onward for a clean test. 2026 was not fully untouched before either: the audit ran two small fits on it, and the ISO forecast had already been scored there.

## Live since 24 December 2026

The frozen model forecasts the next day, every day, before it begins. The record and the rules of the 2027 test are in [forecasts/README.md](../forecasts/README.md). That test compares with the stronger simple rule, not with the benchmark used here. *Added on 28 December 2026:* from 1 January 2027 a [new forecast](combined_2027.md) is the one of record, and the test's main question is asked of it. This model goes on every day as its backup and gets its own answer.

## Reproduce

<details><summary>The commands, and where the checksums are</summary>

First run `backfill_nyiso.py`, `backfill_weather.py` and `run_baselines.py`, as listed in [Reproduce the results](reproduce.md#the-commands-in-order). The development years use `--year 2024` and `--year 2025`.

```powershell
.venv\Scripts\python scripts/build_load_inputs.py
.venv\Scripts\python scripts/load_check.py --year 2026
.venv\Scripts\python scripts/load_days.py --year 2026   # the table under "When to trust it"
.venv\Scripts\python scripts/load_by_day.py --year 2026 # the same test day by day, in data/audit/load_by_day_2026.json
.venv\Scripts\python scripts/load_levels.py --year 2026 # the model's own 5%, 50% and 95% levels of each hour, in data/audit/load_levels_2026.json
```

**Checksums** from the moment of freezing are in `data/audit/load_frozen.txt`. Some were taken with Windows line endings, which git does not keep, so in a fresh copy they differ although the content is the same. `forecasts/frozen.json` holds checksums that ignore line endings, and the daily run and `scripts/live_report.py` use those.

</details>

**What rests on the author's word.** After the first score `load_score.py` and `load_check.py` changed, only in how intervals are calculated (weeks now run Monday to Sunday) and in a comment; every forecast and error stayed the same. Their earlier versions were not kept, so that rests on it, as does the order of freezing and scoring on 24 December 2026. The 2027 record exists because of this.

**A second implementation,** written separately from the raw files, reproduced the result and found no use of later information. It is not in the repository.

## No use of later data

*Added on 28 December 2026.* `scripts/look_ahead_check.py` looks for later data in the real tables. For a day of the test it replaces everything published after 10:00 on the day before with nonsense, builds the 60 inputs again and compares them, for that day and all days before it. On each of the 333 days from 1 January to 29 November 2026 not one input changed, while at least 44 of the 60 changed on the days after.
A single hour of load too many, put in on purpose, is found. [A test](../tests/test_load.py) does the same on made-up tables with every change of the code.

It cannot show two things. Load counts as published two hours after the hour began, which is an assumption, and its history is NYISO's final version. And that each month's fit uses only days that ended at least two days before the month follows from the code, `rolling_forecast` in [`load_score.py`](../src/gridcast/load_score.py), not from this check.
