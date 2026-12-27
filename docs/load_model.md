# Load model notes

*Frozen and first scored on 2026 on 24 December 2026.*

## What it does

At 10:00 New York time it forecasts New York City (NYISO Zone J) electricity load for every hour of the next day, with ranges at seven levels (5% to 95%). It starts from the grid operator's own forecast (ISO), corrects it, and sizes the range to the conditions.

## Results

Mean error in MW. "Cut" compares with the ISO forecast after its recent bias is removed. Brackets are 95% intervals from resampling weeks; they cover variation within one year and run slightly narrow.

| | 2024 (development) | 2025 (development) | **2026, Jan to Nov (test)** |
|---|---|---|---|
| ISO forecast as published | 111.9 | 121.3 | 129.9 |
| ISO, recent bias removed (benchmark) | 100.8 | 111.1 | 129.4 |
| ISO, stronger simple rule | 96.0 | 107.7 | 124.8 |
| **This model** | **92.5** | **102.6** | **119.4** |
| Cut against the benchmark | 8.2% (5 to 12) | 7.6% (4 to 11) | **7.8% (4 to 12)** |
| Cut against the stronger rule | 3.7% (2 to 6) | 4.7% (3 to 7) | **4.4% (3 to 6)** |
| Cut against ISO as published | 17.3% | 15.4% | **8.1% (4 to 13)** |
| Cut in June to August, against the benchmark | 3.6% | 3.7% | **0.8% (-5 to 8)** |
| Hours inside the 90% range | 94% | 90% | **89%** |

The loss that scores the whole range fell 7.9% (4 to 12) in 2026.

## When to trust it

| ISO forecast peak for the day | Days in 2026 | Model error | Benchmark error | Inside 90% range |
|---|---|---|---|---|
| Below 8,000 MW | 291 | 101 MW | 113 MW | 89% |
| 8,000 to 9,000 MW | 29 | 182 MW | 186 MW | 93% |
| 9,000 MW or more | 14 | 366 MW | 347 MW | 75% |

- **Ordinary days:** use it. This is where the gain is.
- **Very hot days:** do not expect it to beat the ISO forecast. In the 5% of hours with the highest forecasts in 2026 its error was about 7% *larger* than the benchmark's (interval from 16% larger to equal), and its 90% range covered 82%. Both ran too high there, by about 180 MW (ISO) and 210 MW (model). Allow for load several hundred MW lower if storms, a holiday or demand response are possible.
- **Cold, changeable weeks:** the ranges can be too narrow. February 2026 covered 79%; the simple rules managed 82 to 83%.

## Why summer is hard

These shares come from one-off analyses whose code is not in the repository. Shares of the summer 2026 error overlap and must not be added.

- About a third follows from errors in the day-ahead temperature forecast.
- Evening thunderstorms ending the heat held 11% of it, and 3 to 4 July another 5%. Both made load fall short of the forecast.
- Demand-response calls explain 1 to 2%. Rooftop solar and the May 2026 weather-model upgrade explain almost none.
- More than half remains unexplained.

## How it works

It is a correction of the operator's forecast, not a replacement for it. In 2025 a plain model without the operator's forecast had a 50% larger error than the operator (182 against 122 MW). It also runs at 10:00, about two and a half hours after the operator's file appears, and so sees more recent load.

The forecast is the plain average of three models, refitted every month on past data only:

1. **Linear:** a regularised correction of the ISO forecast, plus a second model for how large the miss tends to be.
2. **Boosted trees:** small trees doing the same two jobs.
3. **Weather-driven:** load as a function of heat, humidity, hour and calendar, blended with the ISO forecast.

Inputs, each used only if it was posted by 10:00 the day before: the ISO load forecast and its recent errors, NYISO's own weather forecast, the National Weather Service blend at Central Park, LaGuardia and JFK, NYISO's rooftop-solar forecast, and the calendar.

## Known limits

- **The average earned nothing over its weather-driven part alone** (117.8 MW in 2026). It was chosen on 2024 and 2025 and kept, because switching after seeing 2026 would spoil the test. A simpler version is worth considering for the next one.
- **Holidays on a weekend are marked only on the weekday they are observed.** Saturday 4 July 2026 was taken for the day after a holiday. A mark on the day itself was [tested for the next version](next_load_model.md) and is not supported: weekend holidays differ little from other weekend days.
- **Load history is NYISO's final version.** A live system sees first-published values and could do slightly worse.
- **2026 has now been used.** Any changed model needs data from December 2026 onward for a clean test. 2026 was not fully untouched before either: the audit ran two small fits on it, and the ISO forecast had already been scored there.

## Live since 24 December 2026

The frozen model forecasts the next day, every day, before it begins. The record and the rules of the 2027 test are in [forecasts/README.md](../forecasts/README.md). That test compares the model with the stronger simple rule, not with the benchmark used here.

## Reproduce

First run `backfill_nyiso.py`, `backfill_weather.py` and `run_baselines.py`, as listed in the [README](../README.md). The development years use `--year 2024` and `--year 2025`.

```powershell
.venv\Scripts\python scripts/build_load_inputs.py
.venv\Scripts\python scripts/load_check.py --year 2026
.venv\Scripts\python scripts/load_days.py --year 2026   # the table under "When to trust it"
```

Checksums from the moment of freezing are in `data/audit/load_frozen.txt`. Some were taken with Windows line endings, which git does not keep, so in a fresh copy they differ although the content is the same. `forecasts/frozen.json` holds checksums that ignore line endings, and the daily run and `scripts/live_report.py` use those. After the first score `load_score.py` and `load_check.py` changed, only in how intervals are calculated (weeks now run Monday to Sunday) and in a comment; every forecast and error stayed the same. Their earlier versions were not kept, so that rests on the author's word, as does the order of freezing and scoring on 24 December 2026. The 2027 record exists because of this.

A second implementation, written separately from the raw files, reproduced the result and found no use of later information. It is not in the repository.
