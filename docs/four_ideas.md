# Four further ideas for the load forecast

*Plan written on 26 December 2026, before anything below was computed. Exploratory: 2025 and January to November 2026 have been looked at many times, so a pass here only earns a
[forward test](mild_day_2027.md) under a new name. The frozen model, its [2027 test](../forecasts/README.md) and the two comparisons fixed for 2027 are not touched.*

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

## Pass mark

Range loss against the frozen average, on 2025 and January to November 2026. An idea earns a forward test if

- it cuts the loss in each of the two periods, and
- the 95% interval of the cut over both (weeks resampled) lies above zero, and
- the cut is at least 0.5%.

It also earns one if all this holds for June to August alone with a cut of at least 1%, and the other months lose no more than 0.3%.

Everything is reported: the cut on top of the mild-day correction, mean error, coverage, and a stricter reading that allows for four ideas with two ways to pass each (2.5% ÷ 8, weeks taken as dependent with the factor 1.3). With
eight chances, about one in six such screenings would pass something by luck alone. No idea gets a second version.
