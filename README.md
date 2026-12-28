# Gridcast

[![Tests](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml)

Gridcast forecasts how much electricity New York City will use in each hour of the next day, and how sure it is.
It starts from the forecast that the grid operator (NYISO) publishes, learns how it tends to miss, and corrects
it. A separate part tests whether better price forecasts earn more for a simulated battery.

<a href="https://gridcastnyc.org"><img src="app/client/public/preview.png" width="820" alt="Drawing of a New York street at night, with a made-up hourly forecast of electricity use above the roofs."></a>

**See it at [gridcastnyc.org](https://gridcastnyc.org):** what the city uses right now (a simpler estimate from
public data), how Gridcast did in 2026, and the record of its daily forecasts. The forecasts stay private, because
they contain NYISO's data.

The models are in Python, with pandas, SciPy and LightGBM, the app in React Native on AWS.

## Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/load_error_2026_dark.svg">
  <img src="docs/images/load_error_2026.svg" width="600" alt="Bar chart of how far next-day forecasts of electricity use missed on average, in MW, January to November 2026, with the change and its 95% interval. All hours: grid operator 130, Gridcast 119 (−8%, −13 to −4%). Outside summer: grid operator 104, Gridcast 90 (−14%, −19 to −8%). Summer: grid operator 197, Gridcast 196 (0%, −5 to +3%). Busiest hours: grid operator 317, Gridcast 325 (+2%, −5 to +9%).">
</picture>

- **Its misses were 8% smaller than the grid operator's** (4 to 13%), and the operator was already within
  about 2% of actual use on average. Gridcast runs about two and a half hours later, with slightly newer
  data. Against a simple fix of the operator's forecast, its misses were 4% smaller (3 to 6%). In 2025 and
  2026, about half of the gain on the operator was a
  [fixed correction for each hour of the day](docs/what_each_part_adds.md).
- **It helps outside summer (14% smaller). In summer no gain could be shown.** When the city uses the most
  electricity it did no better, and possibly worse.
- **It says how sure it is.** Ranges meant to hold the real figure 90% of the time did so 89% of the time,
  but only 75% on the 14 days expected to be busiest, when [the forecast itself was too high](docs/range_width.md).
- **For a battery, better price forecasts [barely paid](docs/feasibility_report.md).** Looking only a few hours
  ahead, they added 4.5% (2 to 8%) to its simulated 2025 earnings compared with bids from day-ahead prices alone,
  and their lead over a simple bidding rule could be chance. With fixed hourly amounts instead of price bids, the
  gain was 0.9% (−2.4 to 4.8%).

Brackets are 95% intervals: how uncertain each result is. Battery earnings are *simulated energy-market cash
flow*, not achievable profit: wear, fees, outages, the battery's cost and more are left out.

## How far to trust it

- **No use of later data.** Forecasts use only what was public before their deadline, and tests check this.
  Past electricity use and prices are NYISO's final figures, and how soon they appeared is assumed.
- **Recorded in advance.** The main forecast is saved before each day begins (since 24 December 2026). Its
  checksum, a fingerprint of the file, is uploaded here (since 25 December) and
  [time-stamped by two public authorities](forecasts/README.md#a-second-clock) (since 27 December). Gridcast's own numbers are
  [public](forecasts/README.md#gridcasts-own-forecast-is-public) too, once each forecast is saved (since 27 December).
- **The test that counts is 2027.** Nothing outside this repository proves that the model was frozen before it
  was scored on 2026. So it [stays frozen](docs/under_test.md) through 2027, under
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
| Load model | Averages three models of electricity use ("load"): ridge regression, boosted trees and a weather-driven one | [docs/load_model.md](docs/load_model.md) |
| Later forecasts | Two more, not in the results above: from 21:00 the evening before and 06:00 on the day. Each corrects the one before by the latest misses and newer weather. Their public records count from 2027 | [Evening](docs/evening_forecast.md), [same day](docs/today_forecast.md) |
| Bayesian filter | Another next-day forecast, not in the results above: a Kalman filter with parameters sampled by MCMC. Weaker than the main one in 2025 | [docs/data_assimilation.md](docs/data_assimilation.md) |
| Battery simulator | Plans charging by linear programming, or sets bids by dynamic programming | [Rules and results](docs/feasibility_report.md#battery-the-untapped-value-is-in-the-next-few-hours), [battery.py](src/gridcast/battery.py), [dispatch.py](src/gridcast/dispatch.py) |
| Daily run | Forecasts, backs up and uploads checksums on a schedule | [docs/daily_run.md](docs/daily_run.md) |
| App | The website, and phone versions (in no app store). Its service is Python on AWS Lambda, set up with Terraform | [app/README.md](app/README.md), [first web page](demo/README.md) |
| Tests | Almost 900, all offline, run by GitHub on every pull request | [tests/](tests) |

## Run it yourself

With Python 3.10 to 3.13, on Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python -m pytest
```

The tests need no data. [Reproduce the results](docs/reproduce.md) lists the commands that download it and make
the numbers above.

## Licence

The code is under the [MIT licence](LICENSE). The data is not: its sources keep
[their own terms](data/README.md#sources-and-terms).

This project is not affiliated with or endorsed by NYISO.
