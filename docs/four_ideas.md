# Four further ideas for the load forecast

*Study of 26 December 2026. [The plan](#the-plan) was committed before anything was computed and is unchanged. Exploratory: 2025 and January to November 2026 had been looked at many times, so a pass here only earns a [forward test](mild_day_2027.md) under a new name. No running forecast and no [2027 test](../forecasts/README.md) was touched. Shortened and given a figure on 31 December 2026; no result was changed.*

**None of the four makes the forecast clearly better.** Rain, snow and sun passed the mark, by a hair, with a cut of 0.5% in range loss. The other three failed. Nothing here changed the forecast.

<img src="images/four_ideas.svg" width="820" alt="Chart. One small gain, and none that is clear in summer. How much lower the range loss was with each idea, 2025 to November 2026. These years had been seen many times. In brackets: 95% intervals. All hours: Second weather model, failed: 0.9% (−0.2 to 2.0). Rain, snow and sun, passed, by a hair: 0.5% (0.2 to 0.9). Weights after recent results, failed: 0.0% (−0.4 to 0.4). Smoother learner, failed: 0.6% (−0.3 to 1.5). June to August: Second weather model: 0.9% (−1.0 to 2.7). Rain, snow and sun: 0.2% (−0.4 to 0.9). Smoother learner: −1.1% (−1.8 to −0.3).">

The forecast is Gridcast's [main one](load_model.md): New York City's electricity load for each hour of the next day, the plain average of three models. *Range loss* and other words are explained [here](words.md).

## Results

| Cut in range loss against the frozen average | 2025 | Jan to Nov 2026 | Both (95% interval) | June to August, both | Passes |
|---|---|---|---|---|---|
| 1. Second weather model | 0.3% | 1.5% | 0.9% (-0.2 to 2.0) | 0.9% (-1.0 to 2.7) | No |
| 2. Rain, snow and sun | 0.5% | 0.6% | **0.5% (0.2 to 0.9)** | 0.2% (-0.4 to 0.9) | **Yes, all hours** |
| 3. Weights that follow recent results | -0.2% | 0.2% | 0.0% (-0.4 to 0.4) | 0.0% (-0.8 to 0.8) | No |
| 4. Smoother learner | 0.3% | 0.9% | 0.6% (-0.3 to 1.5) | **-1.1% (-1.8 to -0.3)** | No |

16,765 hours, of which 4,416 are in June to August. **None passes the stricter reading,** which needs 2.8 standard errors over all hours: the ideas reach 1.2, 2.1, 0.0 and 0.9.

- **Rain, snow and sun** is too small to matter by itself: 0.17 MW of a loss of 32.3. Rain and snow raise load on cold days, and sun lowers it. On warm days sun raises it. The gain comes on top of the mild-day correction (0.5% against it alone, 0.1 to 0.9).
- **A second weather model** gained in both summers (1.1% in 2025 and 0.8% in 2026) and as much in the other months (0.9%), but none of this is established. Without its three best weeks 0.3% is left of 0.9%. The [archive used here](https://open-meteo.com/en/docs/single-runs-api) holds single runs of other models only since 2 April 2026, too short to try more.
- **Weights that follow recent results** gave the weather-driven model 0.4, the simple rule 0.1 and gained nothing. The plain average stands.
- **The smoother learner** helped outside summer (1.9%, 0.5 to 3.3) and hurt in summer. With the mild-day correction it adds nothing (-0.6%, -1.4 to 0.2). It always chose the weakest penalty allowed, so the range offered was too narrow. By the plan it gets no second version.
- **School and religious holidays,** left out here, were [tested afterwards](school_days.md) on 2005 to 2019. No mark is added.

**How it was checked.** For rain, snow and sun a second calculation from the raw files, without shared code, gave the same three cuts.

*Correction to the plan:* it says that ECMWF's forecast was never compared with the load. An earlier check, not published here, had set it against the model's daily misses of 2024 and 2025. It had not been used in a forecast.

*Added on 27 December 2026:* the plan was changed once, two minutes after it was first committed and before the script was: its date, and its reason for leaving out religious and school holidays.

## What follows

**Rain, snow and sun earned a forward test and does not get one of its own now.** This was decided after seeing the result.

- **One year of testing would probably miss the gain.** If all of it is real (0.4% with weights fitted once a year), a test would show it in 36 of 100 cases after one year and in 62 after two. If half of it is real, in 5 and 11.
- **The terms are kept,** as they are, for the next version of the model, which needs a forward record as a whole anyway. That record can start in June or July 2027.

*Added on 27 December 2026:* in seven bulletins NOAA's code for a missing value, -99, had been read as a value. Read as missing, no figure for rain, snow and sun changes by more than 0.002 points. The 2025 figure is corrected from 0.4 to 0.5% (0.455%, wrongly rounded).

*Added on 27 December 2026:* three ends of intervals in the table had been rounded twice and are corrected from the saved results: 2.8 to 2.7 for the second weather model in summer, 0.5 to 0.4 for the weights over all hours, and -1.9 to -1.8 for the smoother learner in summer.
The gain without the three best weeks and the chances of a forward test are not in the saved results.

*Added on 27 December 2026:* the terms are now part of Gridcast's [evening forecast](evening_forecast.md), which keeps its own record from 2027.

## Reproduce

[`four_ideas.py`](../scripts/four_ideas.py) holds the four ideas and the scores. The results are in `data/audit/four_ideas.json`.

```powershell
.venv\Scripts\python scripts/four_ideas.py parts   # needs load_check.py for 2024 to 2026 and backfill_weather.py
.venv\Scripts\python scripts/four_ideas.py
.venv\Scripts\python -m pytest tests/test_four_ideas.py -q
```

## The plan

**Why these four.** Earlier work tried 16 changes for hot days, 25 weather corrections, holiday marks and three sources of better weather. It found that most of the error is one shift of the whole day, and that about half of
it goes with errors of the weather forecast. These four use information or methods that were not tried on the load, and need only data already stored.

| | Idea | One version, fixed |
|---|---|---|
| 1 | **A second weather model.** ECMWF's forecast was compared with the weather record before, never with the load | Four terms: ECMWF less the National Blend, for the day's mean temperature (÷ 1.5 °C) and wet bulb (÷ 1 °C) on warm days, temperature on cold days, and hourly cloud (÷ 40 points) on warm days. Each less its mean of the 21 days before. Only the 00 UTC run, out by 10:00. Runs before 14 November 2024 were made afterwards and serve for fitting only |
| 2 | **Rain, snow and sun** from the bulletin already in use | Five terms: chance of rain in six hours (less 0.15) on warm and on cold days, snow in inches (at most 3), and solar radiation less its usual value for the month and hour in earlier data (÷ 20 units) on warm and on cold days |
| 3 | **Weights that follow recent results** instead of a plain average | The three models and the stronger simple rule, each with weight $e^{-20 (L_k/\bar L-1)}$, where $L_k$ is its range loss over the last 120 days known at 10:00 (to two days before), faded with a half-life of 30 days, and $\bar L$ the mean of the four |
| 4 | **A smoother learner** | Kernel ridge regression of the average's misses on 24 inputs it already has: 1,000 random features of a Gaussian kernel with width √24 on standardised inputs, seed 0. The penalty (300 to 30,000, or no correction) is chosen in each fit by leaving calendar months out |

*Warm* and *cold* are weights from the day's mean temperature: 0 at 15 °C, rising evenly to 1 at 21 °C and at 9 °C.

Ideas 1, 2 and 4 have the form of the mild-day correction: the average's miss in quarters of its 90% range, capped at 3, is regressed on the terms, and all levels move by the result, at most one quarter. Ideas 1 and 2 use its
ridge penalty (2,400) and hold each term within 3. All fits are renewed every month on days that ended at least two days before it, from January 2024.

**Left out:** religious and school holidays. They are about 17 weekdays a year, and one or two years of them are too few to learn how much they matter. That needs load from before 2020. Better or more weather models need new downloads and come after idea 1.

### Pass mark

Range loss against the frozen average, on 2025 and January to November 2026. An idea earns a forward test if

- it cuts the loss in each of the two periods, and
- the 95% interval of the cut over both (weeks resampled) lies above zero, and
- the cut is at least 0.5%.

It also earns one if all this holds for June to August alone with a cut of at least 1%, and the other months lose no more than 0.3%.

Everything is reported: the cut on top of the mild-day correction, mean error, coverage, and a stricter reading that allows for four ideas with two ways to pass each (2.5% ÷ 8, weeks taken as dependent with the factor 1.3). With
eight chances, about one in six such screenings would pass something by luck alone. No idea gets a second version.
