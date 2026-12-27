# Gridcast

[![Tests](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml)

Gridcast forecasts how much electricity New York City will use in each hour of the next day, and says how
sure it is of each number. It starts from the forecast that the grid operator (NYISO) publishes, learns
how it tends to miss, and corrects it. A separate part tests whether better price forecasts earn more for
a simulated battery.

**See it at [asarkar17812.github.io/gridcast](https://asarkar17812.github.io/gridcast/):** what a forecast looks
like, with made-up numbers, the real 2026 scores, and the record of daily forecasts.

Built in Python with pandas, SciPy and LightGBM. It runs every day.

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

Percentages in brackets are 95% intervals: they show how uncertain each result is.

## How far to trust it

- **No use of later data.** Forecasts use only what was public before their deadline, and tests check this.
  Past electricity use and prices are NYISO's final figures, and how soon they appeared is assumed.
- **Recorded in advance.** Since 24 December 2026 the main forecast is saved before each day begins, and its
  checksum (a fingerprint of the file) is uploaded here. The forecasts stay private because they hold
  NYISO's data. The rules of a test over 2027 are [already fixed](forecasts/README.md). That test matters
  because nothing outside this repository proves that the model was frozen before it was scored on 2026.
- **One city only.** It has not been tested anywhere else.

## What is inside

Every page in `docs/`, with its answer in a line, is in the [index](docs/README.md).

| Part | What it does | Start here |
|---|---|---|
| Data pipeline | Collects electricity use, prices and weather forecasts, with the time each file was published | [data/README.md](data/README.md) |
| Load model | Forecasts electricity use ("load") by averaging three models: ridge regression, boosted trees and a weather-driven model | [docs/load_model.md](docs/load_model.md) |
| Later forecasts | Two more forecasts a day, not in the results above: one at 21:00 the evening before and one at 06:00 on the day itself. Each has its own public record, which counts from 2027 | [docs/evening_forecast.md](docs/evening_forecast.md), [docs/today_forecast.md](docs/today_forecast.md) |
| Bayesian filter | Another next-day forecast, saved with the main one, not in the results above: a Kalman filter with parameters sampled by MCMC, compared with an ELBO fit, ensemble Kalman and particle filters | [docs/data_assimilation.md](docs/data_assimilation.md) |
| Battery simulator | Plans charging by linear programming, or sets bids by dynamic programming | [Its rules and results](docs/feasibility_report.md#battery-the-untapped-value-is-in-the-next-few-hours), [battery.py](src/gridcast/battery.py), [dispatch.py](src/gridcast/dispatch.py) |
| Daily run | Forecasts, backs up and uploads checksums on a schedule | [Rules of the 2027 test](forecasts/README.md), [running it](docs/daily_run.md) |
| Web page | The public page linked above | [The page](#the-page), [demo/](demo) |
| App | The same, plus a live estimate of what the city uses now, made from public data and not Gridcast's forecast. [Open it](https://gridcastnyc.org) on the web, on Amazon. Its phone versions are in no app store | [app/](app/README.md) |
| Tests | More than 600, all offline. GitHub runs them on every code change | [tests/](tests) |

Battery earnings are *simulated energy-market cash flow*, not achievable profit. This project is not
affiliated with or endorsed by NYISO.

## The page

<img src="docs/images/page.png" width="820" alt="The top of the Gridcast web page. Under the heading How much electricity will New York City use tomorrow, a striped box holds an example with made-up numbers: a chart of a hot day with the hourly forecast, its 50% and 90% ranges and what happened, and beside it the numbers for 5 PM.">

To run the [page](https://asarkar17812.github.io/gridcast/) on your own computer, with
[Node](https://nodejs.org) 24 and nothing else to install:

```powershell
node demo/server.mjs
```

Then open <http://127.0.0.1:4173>. The four days in the striped box are invented. The rest is real:
the scores come from [data/audit](data/audit) and the record from the [public ledger](forecasts/ledger.jsonl), whose
checksums the page can check in your browser.

`node demo/export.mjs FOLDER` writes the page as plain files, for any web host. GitHub [does so](.github/workflows/website.yml)
whenever the page changes or a daily forecast goes on record. `node --test "demo/*.test.mjs"` runs the tests, some of
them in Chrome if it is installed.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
```

`requirements-lock.txt` holds the exact versions behind every tested result (Python 3.10, Windows). It should also install on 3.11 to 3.13, but not on 3.14: there use `pip install -e ".[dev]"`, which may change the numbers slightly. GitHub also runs the tests on Linux, with Python 3.12, and a [Linux container](docs/container.md) made the first two saved days again, byte for byte. Nothing has been run on a Mac. Only `forecast_tomorrow.py`, which writes the official record, needs Windows.

## Reproduce

Run in this order. Downloads are cached in `data/bronze`, so only the first run is slow: about 340 MB in some 6,000 small requests to NYISO, NOAA, Open-Meteo and the Iowa Environmental Mesonet. Some of them limit request rates; see [data/README.md](data/README.md). The commands of each study are on its own [page](docs/README.md).

| Command (prefix with `.venv\Scripts\python`) | What it does |
|---|---|
| `scripts/backfill_nyiso.py` | Hourly load, prices and the ISO load forecast, 2023 to 2026 |
| `scripts/backfill_weather.py` | Archived weather forecasts and observed weather |
| `scripts/run_baselines.py` | Joined Zone J table, simple forecasts, simple battery policies |
| `scripts/skill_check.py` | Does a plain model beat the simple rules? (scored on 2025) |
| `scripts/headroom_check.py` | What is re-planning during the day worth? (scored on 2025) |
| `scripts/build_intraday.py` | 5-minute prices, NYISO's look-ahead and other inputs known when bids close (about 240 MB) |
| `scripts/shortrange_check.py` | Does a 1 to 4 hour price forecast earn more? Our forecasts on 2025, NYISO's on December 2025 to November 2026. `--year 2024` gives the development year |
| `scripts/build_load_inputs.py` | Weather, solar and calendar inputs of the load model, with posting-time checks |
| `scripts/load_check.py --year 2026` | Scores the day-ahead load model and its ranges. Also run it with `--year 2024` and `--year 2025`, the development years |
| `scripts/load_days.py --year 2026` | The same scores by how high the day's load is expected to peak |
| `scripts/fit_assimilation.py` | Samples the filter's parameters again (about 40 minutes; needs `load_check.py` for 2024 and 2025). Replaces the stored ones only if asked to |
| `scripts/filter_alternatives.py` | Compares the filter with the alternatives on 2023 to 2025 (about 16 minutes; needs the same) |
| `scripts/audit_energy.py` | Data-quality audit; downloads a 713 MB EIA file for a cross-check. `audit_healthcare.py` does the same for the healthcare alternative |
| `scripts/readme_chart.py` | Draws the chart above from the saved 2026 scores |
| `scripts/remake_days.py` | Makes saved daily forecasts again and measures the difference. `made_again.py` does so for the evening and same-day forecasts. Both need the private daily files |
| `-m pytest` | Offline tests |

## The daily forecast

| Command | What it does |
|---|---|
| `scripts/forecast_tomorrow.py` | Saves tomorrow's forecasts, the main one and the filter's, if they are not there yet |
| `scripts/evening_forecast.py` | Saves the [evening forecast](docs/evening_forecast.md) of tomorrow, from 21:00 |
| `scripts/today_forecast.py` | Saves the [same-day forecast](docs/today_forecast.md) for the rest of today, from 06:00 and before 10:00 |
| `scripts/capture_nyiso.py` | Keeps the [first versions](docs/daily_run.md#first-versions-of-other-nyiso-files) of NYISO files that the daily forecast does not save |
| `scripts/live_report.py` | Lists saved and missed days, and checks the record. Add `--score` for errors so far. |

To make your own forecasts, first run `backfill_nyiso.py`, `backfill_weather.py`, `run_baselines.py` and `build_load_inputs.py`, and start with an empty ledger: move `ledger.jsonl` out of `forecasts/` and keep `frozen.json`. Otherwise you would add to a copy of this record.

The first four run as Windows tasks on the author's computer, which must be on and signed in. [docs/daily_run.md](docs/daily_run.md) has their hours, and how to set them up, pause them and recover.

## Rules the code enforces

- Every time is UTC. NYISO files are New York wall-clock time, and hours are labelled by their start.
- The main forecast may use only what was published by 10:00 New York time on the day before. The posting times of forecast files are checked. Load for an hour counts as published two hours after the hour starts.
- The evening and same-day forecasts stop at 21:00 and 06:00 in the same way. A weather bulletin counts only if NOAA had uploaded it by then, or if it started at least six hours before.
- A short-range forecast may use only what was published 75 minutes before the hour, when real-time bids close. A test corrupts everything later and checks that nothing changes.
- 2026 was the test year. The load model was frozen and then scored on it once. A changed load model needs new data for a clean test. Our short-range price forecasts were never scored on it.
- Raw files are kept as downloaded, with a checksum and retrieval time.

## Licence

The code is under the [MIT licence](LICENSE). That does not cover the data: NYISO, the weather services and the other sources keep their own terms, listed in [data/README.md](data/README.md).
