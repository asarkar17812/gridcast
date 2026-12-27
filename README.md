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
  earnings, and their lead over a simple bidding rule could be chance. See the
  [feasibility report](docs/feasibility_report.md).

Percentages in brackets are 95% intervals: they show how uncertain each result is.

## How far to trust it

- **No use of later data.** Forecasts use only what was public before their deadline, and tests check this.
  Past electricity use and prices are NYISO's final figures, and how soon they appeared is assumed.
- **Recorded in advance.** Since 24 December 2026 a forecast is saved before each day begins, and its
  checksum (a fingerprint of the file) is uploaded here. The forecasts stay private because they hold
  NYISO's data. The rules of a test over 2027 are [already fixed](forecasts/README.md). That test matters
  because nothing outside this repository proves that the model was frozen before it was scored on 2026.
- **One city only.** It has not been tested anywhere else.

## What is inside

| Part | What it does | Start here |
|---|---|---|
| Data pipeline | Collects electricity use, prices and weather forecasts, with the time each file was published | [data/README.md](data/README.md) |
| Load model | Forecasts electricity use ("load") by averaging three models: ridge regression, boosted trees and a weather-driven model | [docs/load_model.md](docs/load_model.md) |
| Later forecasts | Two more forecasts a day, not in the results above: one at 21:00 the evening before and one at 06:00 on the day itself. Each has its own public record, which counts from 2027 | [docs/evening_forecast.md](docs/evening_forecast.md), [docs/today_forecast.md](docs/today_forecast.md) |
| Bayesian filter | A second daily forecast, not in the results above: a Kalman filter with parameters sampled by MCMC, compared with an ELBO fit, ensemble Kalman and particle filters | [docs/data_assimilation.md](docs/data_assimilation.md) |
| Battery simulator | Plans charging by linear programming, or sets bids by dynamic programming | [battery.py](src/gridcast/battery.py), [dispatch.py](src/gridcast/dispatch.py) |
| Daily run | Forecasts, backs up and uploads checksums on a schedule | [forecasts/README.md](forecasts/README.md) |
| Web page | Example forecasts with made-up numbers, the 2026 scores, and the record of daily forecasts | [The page](#the-page), [demo/](demo) |
| App | The same as an app for the web and phones, on Amazon: [open it](https://gridcastnyc.org) | [app/](app/README.md) |
| Tests | More than 600, all offline. GitHub runs them on every code change | [tests/](tests) |

Battery earnings are *simulated energy-market cash flow*, not achievable profit. This project is not
affiliated with or endorsed by NYISO.

## The page

<img src="docs/images/page.png" width="820" alt="The top of the Gridcast web page. Under the heading How much electricity will New York City use tomorrow, a striped box holds an example with made-up numbers: a chart of a hot day with the hourly forecast, its 50% and 90% ranges and what happened, and beside it the numbers for 5 PM.">

It is at <https://asarkar17812.github.io/gridcast/>. To run it on your own computer, with
[Node](https://nodejs.org) 24 and nothing else to install:

```powershell
node demo/server.mjs
```

Then open <http://127.0.0.1:4173>. In the striped box are four invented days, because the real forecasts start from
NYISO's and may not be republished. The rest is real: the scores come from [data/audit](data/audit) and the record
from the [public ledger](forecasts/ledger.jsonl), whose checksums the page can check in your browser.

The page is plain HTML, CSS and JavaScript, and can be read before any script has run. Only the example and the check
of the record use a library, [Preact](https://preactjs.com) with [htm](https://github.com/developit/htm), both kept in
[demo/public/vendor](demo/public/vendor). It is made for everyone: keyboard, screen reader, large text, high contrast,
small screens and slow connections.

`node demo/export.mjs FOLDER` writes the same page as plain files, for any web host. GitHub does so and renews the
[website](.github/workflows/website.yml) whenever the page changes or a daily forecast goes on record.
`node --test "demo/*.test.mjs"` runs the tests, some of them in Chrome if it is installed.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
```

`requirements-lock.txt` holds the exact versions behind every tested result (Python 3.10, Windows). It should also install on 3.11 to 3.13, but not on 3.14. For newer versions use `pip install -e ".[dev]"` instead; the numbers may then differ slightly. On Linux, a [container](docs/container.md) with the same versions made the first two saved days again, byte for byte, and GitHub runs the tests there with Python 3.12. Nothing has been run on a Mac. Only the daily run needs Windows, and the tests that take its file lock are skipped elsewhere.

## Reproduce

Run in this order. Downloads are cached in `data/bronze`, so only the first run is slow: about 340 MB in some 6,000 small requests to NYISO, NOAA, Open-Meteo and the Iowa Environmental Mesonet. Some of them limit request rates; see [data/README.md](data/README.md).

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
| `scripts/audit_energy.py` | Data-quality audit; downloads a 713 MB EIA file for a cross-check |
| `scripts/audit_healthcare.py` | The same audit for the healthcare alternative |
| `scripts/readme_chart.py` | Draws the chart above from the saved 2026 scores |
| `scripts/remake_days.py` | Makes saved daily forecasts again and measures the difference. Needs the private daily files |
| `-m pytest` | Offline tests |

## The daily forecast

| Command | What it does |
|---|---|
| `scripts/forecast_tomorrow.py` | Saves tomorrow's forecasts if they are not there yet. Windows runs it at 09:30, 10:30, 13:00, 17:00 and 21:00 (task "Gridcast daily load forecast"). With `--copy-to FOLDER` it also keeps a second copy of the daily files, which are not in version control. With `--upload-ledger` it also pushes new ledger lines, and nothing else, to the git remote. |
| `scripts/live_report.py` | Lists saved and missed days, and checks the record. Add `--score` for errors so far. |
| `scripts/fit_assimilation.py` | Samples the filter's parameters again and reports on them (about 40 minutes; needs `load_check.py` for 2024 and 2025). Not part of the daily run: it replaces the filter's stored parameters only if asked to. |
| `scripts/filter_alternatives.py` | Compares that filter with an ELBO fit, an ensemble Kalman filter and particle filters on 2023 to 2025 (about 16 minutes; needs `load_check.py` for 2024 and 2025). It changes nothing in the daily run. |

To make your own forecasts, first run `backfill_nyiso.py`, `backfill_weather.py`, `run_baselines.py` and `build_load_inputs.py`, and start with an empty ledger: move `ledger.jsonl` out of `forecasts/` and keep `frozen.json`. Otherwise you would add to a copy of this record.

The scheduled task exists only on the author's computer, which must be on, with the author signed in, at one of those times. The run itself needs Windows; `live_report.py` does not. To stop it: `Unregister-ScheduledTask -TaskName 'Gridcast daily load forecast'` in PowerShell.

## Rules the code enforces

- Every time is UTC. NYISO files are New York wall-clock time, and hours are labelled by their start.
- A day-ahead forecast may use only what was published by 10:00 New York time on the day before. File posting times are checked, not assumed.
- A short-range forecast may use only what was published 75 minutes before the hour, when real-time bids close. A test corrupts everything later and checks that nothing changes.
- 2026 was the test year. The load model was frozen and then scored on it once. A changed load model needs new data for a clean test. Our short-range price forecasts were never scored on it.
- Raw files are kept as downloaded, with a checksum and retrieval time. They are not in version control; see [data/README.md](data/README.md).

## Licence

The code is under the [MIT licence](LICENSE). That does not cover the data: NYISO, the weather services and the other sources keep their own terms, listed in [data/README.md](data/README.md).
