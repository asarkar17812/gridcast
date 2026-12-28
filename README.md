# Gridcast

[![Tests](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml)

Gridcast forecasts how much electricity New York City will use in each hour of the next day, and how sure it is.
It starts from the forecast that the grid operator (NYISO) publishes, learns how it tends to miss, and corrects
it. A separate part tests whether better price forecasts earn more for a simulated battery.

<a href="https://gridcastnyc.org"><img src="docs/images/site_live.png" width="820" alt="The Live page of gridcastnyc.org on December 28, 2026, a rainy day. Gridcast's forecast of the city's electricity use at noon, made the day before: 5,880 megawatts, likely 5,700 to 6,080. A yellow band shows the forecast for each hour of the day, over a drawing of Lower Manhattan and the Brooklyn Bridge."></a>

**See it at [gridcastnyc.org](https://gridcastnyc.org):** its forecast for this hour, for today and for tomorrow, how
it did in 2026, and the record of its daily forecasts. For days that are over, the record also draws NYISO's forecast.

The models are in Python, with pandas, SciPy and LightGBM, the app in React Native on AWS.

## Results

<img src="docs/images/misses_2026.svg" width="820" alt="Chart of how far next-day forecasts of electricity use missed on average, in MW, January to November 2026. Each forecast is a house, and a lower one is better. In brackets: 95% intervals. All hours: Gridcast 119, simple rule 125, grid operator 130. Gridcast's misses: −4% (−6 to −3%) against the simple rule, −8% (−13 to −4%) against the grid operator. Outside summer: Gridcast 90, simple rule 97, grid operator 104. Gridcast's misses: −7% (−9 to −5%) against the simple rule, −14% (−19 to −8%) against the grid operator. Summer: Gridcast 196, simple rule 199, grid operator 197. Gridcast's misses: −1% (−4 to +1%) against the simple rule, 0% (−5 to +3%) against the grid operator. Busiest hours: Gridcast 325, simple rule 315, grid operator 317. Gridcast's misses: +3% (−2 to +10%) against the simple rule, +2% (−5 to +9%) against the grid operator.">

- **Its misses were 8% smaller than the grid operator's** (4 to 13%), and the operator was already within
  about 2% of actual use on average. Gridcast runs about two and a half hours later, with slightly newer
  data. The fairer opponent is a simple rule, made at the same time: the operator's forecast, corrected for its
  recent misses. Against it, Gridcast's were 4% smaller (3 to 6%).
- **About half of the gain on the operator is simple too.** In 2025 and 2026 it came from a
  [fixed correction for each hour of the day](docs/what_each_part_adds.md), because the operator's forecast was
  [about 1% too low](docs/why_simple_works.md) outside summer. Why it was too low was not found.
- **It helps outside summer (14% smaller). In summer no gain could be shown.** When the city uses the most
  electricity it did no better, and possibly worse.
- **It says how sure it is.** Ranges meant to hold the real figure 90% of the time did so 89% of the time,
  but only 75% on the 14 days expected to be busiest, when [the forecast itself was too high](docs/range_width.md).
- **For a battery, better price forecasts [barely paid](docs/feasibility_report.md).** Looking only a few hours
  ahead, they added 4.5% (2 to 8%) to its simulated 2025 earnings compared with bids from day-ahead prices alone,
  and their lead over a simple bidding rule could be chance. Over half of the gain came from five days. With fixed
  hourly amounts instead of price bids, it was 0.9% (−2.4 to 4.8%).

Brackets are 95% intervals: how uncertain each result is. They cover chance within one year and run slightly narrow.
Battery earnings are *simulated energy-market cash flow*, not achievable profit: wear, fees, outages, the battery's
cost and more are left out.

## How far to trust it

- **No use of later data.** Forecasts use only what was public before their deadline.
  [A check](docs/load_model.md#no-use-of-later-data) that spoils everything published later changes no input.
  Past electricity use and prices are NYISO's final figures, and how soon they appeared is assumed.
- **Recorded in advance.** The main forecast is saved before each day begins (since 24 December 2026). Its
  checksum, a fingerprint of the file, is uploaded here (since 25 December) and
  [time-stamped by two public authorities](forecasts/README.md#a-second-clock) (since 27 December). Gridcast's own numbers are
  [public](forecasts/README.md#gridcasts-own-forecast-is-public) too, once each forecast is saved (since 27 December).
  For days that are over, the grid operator's forecast and the simple rule's are
  [public](forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) as well (since 28 December).
- **The test that counts is 2027.** Nothing outside this repository proves that the model was frozen before it
  was scored on 2026, and the operator's forecast, simple forecasts and two small trial fits had been scored on
  that year before. So it [stays frozen](docs/under_test.md) through 2027, under
  [rules fixed beforehand](forecasts/README.md). From January, a
  [score for each day](forecasts/README.md#the-daily-score) goes public, good or bad. It is unfinished and
  decides nothing: the result comes once, on or after 1 March 2028.
- **Many ideas failed.** About half of the [studies of past years](docs/README.md#studies-on-past-years) found no
  clear gain. A [mix with two other methods](docs/mix_2027.md) did better there, but was picked after its results
  were seen. In 2027 it is recorded beside the frozen model as a candidate, not as one of Gridcast's forecasts.
- **One city only.** Nothing was tested elsewhere.

## What is inside

Every page in `docs/`, with its answer: [index](docs/README.md).

| Part | What it does | Start here |
|---|---|---|
| Data pipeline | Collects electricity use, prices and weather forecasts, with each file's publication time | [data/README.md](data/README.md) |
| Load model | Averages three models of electricity use ("load"): ridge regression, boosted trees and a weather-driven one | [docs/load_model.md](docs/load_model.md), [load_models/](src/gridcast/load_models) |
| Later forecasts | Three more, not in the results above: from 21:00 the evening before, and 06:00 and 12:00 on the day. Each corrects the one before by the latest misses, the first two also by newer weather. Their public records count from 2027 | [Evening](docs/evening_forecast.md), [same day](docs/today_forecast.md), [noon](docs/noon_2027.md) |
| Bayesian filter | Another next-day forecast, not in the results above: a Kalman filter with parameters sampled by MCMC. Weaker than the main one in 2025 | [docs/data_assimilation.md](docs/data_assimilation.md) |
| Battery simulator | Plans charging by linear programming, or sets bids by dynamic programming | [Rules and results](docs/feasibility_report.md#battery-the-untapped-value-is-in-the-next-few-hours), [battery.py](src/gridcast/battery.py), [dispatch.py](src/gridcast/dispatch.py) |
| Daily run | Forecasts, backs up, and publishes the forecasts and their checksums, on a schedule | [docs/daily_run.md](docs/daily_run.md) |
| App | The website, and phone versions (in no app store). Its service is Python on AWS Lambda, set up with Terraform | [app/README.md](app/README.md), [first web page](demo/README.md) |
| Tests | About 1,000, all offline, run by GitHub on every pull request | [tests/](tests) |

**The code in four files:** [what was known by 10:00](src/gridcast/load_inputs.py), [the strongest of the three
models](src/gridcast/load_models/weather.py), [the scores and the simple rules](src/gridcast/load_score.py), and [the tests
against later data](tests/test_load.py). Most of `scripts/` is single studies.

## Run it yourself

With Python 3.10 to 3.13, on Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python -m pytest
```

On Linux, use `python3` in the first line and `.venv/bin/python` in the others.

The tests need no data. [Reproduce the results](docs/reproduce.md) lists the commands that download it and make the
numbers above. On 28 December 2026 a fresh copy on Linux gave the same scores for the load model in 2026 and the battery
in 2025.

## Licence

The code is under the [MIT licence](LICENSE). The data is not: its sources keep
[their own terms](data/README.md#sources-and-terms).

This project is not affiliated with or endorsed by NYISO.
