# Gridcast

[![Tests](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml)

Gridcast forecasts how much electricity New York City will use in each hour of the next day, and says how
sure it is of each number. It starts from the forecast that the grid operator (NYISO) publishes, learns
how it tends to miss, and corrects it. A separate part tests whether better price forecasts earn more for
a simulated battery.

<a href="https://gridcastnyc.org"><img src="app/client/public/preview.png" width="820" alt="A drawing of a New York street at night. Above the roofs runs a yellow band: a forecast of the city's electricity use, hour by hour, for a made-up day."></a>

**See it at [gridcastnyc.org](https://gridcastnyc.org):** what the city uses right now, how Gridcast did in 2026,
and the record of its daily forecasts. The number for right now is a simpler estimate from public data. Gridcast's
own forecasts stay private, because they contain NYISO's data.

The forecast runs every day. The models are written in Python with pandas, SciPy and LightGBM. The app is made with React Native
and runs on Amazon.

## Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/load_error_2026_dark.svg">
  <img src="docs/images/load_error_2026.svg" width="600" alt="Bar chart of how far next-day forecasts of electricity use missed on average, in MW, January to November 2026, with the change and its 95% interval. All hours: grid operator 130, Gridcast 119 (−8%, −13 to −4%). Outside summer: grid operator 104, Gridcast 90 (−14%, −19 to −8%). Summer: grid operator 197, Gridcast 196 (0%, −5 to +3%). Busiest hours: grid operator 317, Gridcast 325 (+2%, −5 to +9%).">
</picture>

- **Its misses were 8% smaller than the grid operator's** (4 to 13%), and the operator was already within
  about 2% of actual use on average. Gridcast runs about two and a half hours later, with slightly newer
  data. Against a simple fix of the operator's forecast, its misses were 4% smaller (3 to 6%).
- **It helps outside summer (14% smaller), not in summer.** When the city uses the most electricity it did
  no better, and possibly worse. See the [notes on the model](docs/load_model.md).
- **It says how sure it is.** Ranges meant to hold the real figure 90% of the time did so 89% of the time,
  but only 75% on the 14 days expected to be busiest.
- **For a battery, better price forecasts barely paid.** They added 4.5% (2 to 8%) to its simulated 2025
  earnings compared with bids from day-ahead prices alone, and their lead over a simple bidding rule
  could be chance. In a fixed schedule they added 0.9% (−2.4 to 4.8%). Wear is not counted. See the
  [feasibility report](docs/feasibility_report.md).

Percentages in brackets are 95% intervals: they show how uncertain each result is. Battery earnings are *simulated
energy-market cash flow*, not achievable profit.

## How far to trust it

- **No use of later data.** Forecasts use only what was public before their deadline, and tests check this.
  Past electricity use and prices are NYISO's final figures, and how soon they appeared is assumed.
- **Recorded in advance.** Since 24 December 2026 the main forecast is saved before each day begins, and its
  checksum (a fingerprint of the file) is uploaded here.
- **The test that counts is 2027.** Nothing outside this repository proves that the model was frozen before it was scored on
  2026. So it stays frozen through 2027, under [rules fixed beforehand](forecasts/README.md). [Exactly what is fixed](docs/under_test.md), and how to find that version, is on one page. From January, a
  [score for each day](forecasts/README.md#the-daily-score) goes public, good or bad. It is unfinished and decides
  nothing: the result comes once, on or after 1 March 2028.
- **One city only.** It has not been tested anywhere else.

## What is inside

Every page in `docs/`, with its answer in a line, is in the [index](docs/README.md).

| Part | What it does | Start here |
|---|---|---|
| Data pipeline | Collects electricity use, prices and weather forecasts, with the time each file was published | [data/README.md](data/README.md) |
| Load model | Forecasts electricity use ("load") by averaging three models: ridge regression, boosted trees and a weather-driven model | [docs/load_model.md](docs/load_model.md) |
| Later forecasts | Two more a day, not in the results above: at 21:00 the evening before and at 06:00 on the day itself. Each has its own public record, which counts from 2027 | [Evening](docs/evening_forecast.md), [same day](docs/today_forecast.md) |
| Bayesian filter | Another next-day forecast, saved with the main one, not in the results above: a Kalman filter with parameters sampled by MCMC, compared with an ELBO fit, ensemble Kalman and particle filters | [docs/data_assimilation.md](docs/data_assimilation.md) |
| Battery simulator | Plans charging by linear programming, or sets bids by dynamic programming | [Rules and results](docs/feasibility_report.md#battery-the-untapped-value-is-in-the-next-few-hours), [battery.py](src/gridcast/battery.py), [dispatch.py](src/gridcast/dispatch.py) |
| Daily run | Forecasts, backs up and uploads checksums on a schedule | [docs/daily_run.md](docs/daily_run.md) |
| App | The website above. The same code makes phone versions, which are in no app store. Its service is Python on AWS Lambda, set up with Terraform | [app/README.md](app/README.md) |
| First web page | Example forecasts with made-up numbers, and a check of the record in your browser. [Still online](https://asarkar17812.github.io/gridcast/), on GitHub Pages | [demo/README.md](demo/README.md) |
| Tests | About 700, all offline. GitHub runs them on every pull request and every code change on `main` | [tests/](tests) |

## Run it yourself

With Python 3.10 to 3.13, on Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python -m pytest
```

The tests need no data. [Reproduce the results](docs/reproduce.md) lists the commands that download the data and make every
number above, the programs of the daily run, and the rules the code enforces.

## Licence

The code is under the [MIT licence](LICENSE). That does not cover the data: NYISO, the weather services and the other sources keep their own terms, listed in [data/README.md](data/README.md).

This project is not affiliated with or endorsed by NYISO.
