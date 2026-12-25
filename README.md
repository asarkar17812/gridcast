# Gridcast

Gridcast forecasts how much electricity New York City will use (its load) in each hour of the next day,
with a range around every number. It starts from the forecast that the grid operator (NYISO) publishes,
learns how it tends to miss, and corrects it. A separate part forecasts electricity prices and tests,
with a simulated battery, whether a better forecast earns more.

Built in Python with pandas, SciPy and LightGBM. It runs every day; there is no app or website yet.

## Results

**From January to November 2026, the test period, Gridcast's average error was 8% smaller than the grid
operator's.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/load_error_2026_dark.svg">
  <img src="docs/images/load_error_2026.svg" width="600" alt="Bar chart of average load forecast error in MW, January to November 2026, with the change in error and its 95% interval. All hours: grid operator 130, Gridcast 119 (−8%, −13 to −4%). Outside summer: grid operator 104, Gridcast 90 (−14%, −19 to −8%). Summer: grid operator 197, Gridcast 196 (0%, −5 to +3%). Highest-load hours: grid operator 317, Gridcast 325 (+2%, −5 to +9%).">
</picture>

Percentages in brackets are 95% intervals; if one includes zero, the difference could be chance.

- **The operator was already good,** within about 2% of actual use on average. Gridcast cut that error by
  8% (4 to 13%), from 130 to 119 MW, though it runs about two and a half hours later and so sees slightly
  newer data. Against a simple rule that corrects the same forecast from its recent errors, that morning's
  included, the cut was 4% (3 to 6%).
- **The gain comes outside summer, where the error was 14% smaller.** When load is highest, Gridcast does
  not help. There was no measurable gain from June to August. In the highest-load hours its error was about
  7.5% larger (0 to 16%) than that of the operator's forecast with its recent bias simply removed.
  [The load model notes](docs/load_model.md) say why, as far as is known.
- **The ranges are about right, except on peak days.** A 90% range should hold the actual figure in 90% of
  hours. These did in 89%, but in only 75% on the 14 days expected to have the highest load.
- **For the battery, a better price forecast barely paid.** Forecasting prices 1 to 4 hours ahead raised
  simulated 2025 cash flow by 4.5% (2 to 8%) over using day-ahead prices alone. Raising every bid by 15%,
  with no forecast, added 1.7% (-2 to 6%). The forecast's 2.8% lead over that rule (-0.4 to 5.8%) could be
  chance. For prices a day ahead, no forecast tried was clearly more accurate than the price the market had
  already published. See the [feasibility report](docs/feasibility_report.md).

## How far to trust it

- **Only what was known at the time.** Forecasts use only data that was public before their deadline. File
  posting times are checked, and tests overwrite all later data with wrong values to confirm that the
  models' inputs do not change. Two limits: past load and prices are NYISO's final figures, which can differ
  slightly from those first published, and how soon they appeared is assumed, not checked.
- **A record made in advance.** Since 24 December 2026 a real forecast is saved before each day begins, and
  its checksum (a fingerprint that would no longer match if the file were changed) is uploaded here. The
  forecasts themselves stay private because they hold NYISO's data, so for now you can see that one was
  recorded, not what it said. The rules of a test over all of 2027 are
  [already fixed](forecasts/README.md). The load model was frozen before it was scored on 2026, but nothing
  outside this repository proves that order, which is why the 2027 record exists.
- **One city only.** It has not been tested anywhere else.

## What is inside

| Part | What it does | Start here |
|---|---|---|
| Data pipeline | Collects load, prices and weather forecasts, with the time each file was published | [data/README.md](data/README.md) |
| Load model | Averages three models (ridge regression, boosted trees, a weather-driven model), each with ranges | [docs/load_model.md](docs/load_model.md) |
| Bayesian filter | A second daily forecast, not part of the results above. Tracks the operator's drifting error with a Kalman filter, its parameters sampled by MCMC. Of the alternatives tried (an ELBO fit, ensemble Kalman and particle filters), none clearly improved the forecast | [docs/data_assimilation.md](docs/data_assimilation.md) |
| Battery simulator | Plans charging by linear programming, or sets buying and selling prices by dynamic programming, then settles at the prices that followed | [battery.py](src/gridcast/battery.py), [dispatch.py](src/gridcast/dispatch.py) |
| Daily run | Forecasts, backs up and uploads checksums on a schedule | [forecasts/README.md](forecasts/README.md) |
| Tests | More than 200, all offline | [tests/](tests) |

Battery figures are *simulated energy-market cash flow*, not achievable profit. This project is not
affiliated with or endorsed by NYISO.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
```

`requirements-lock.txt` holds the exact versions behind every tested result (Python 3.10, Windows). It should also install on 3.11 to 3.13, but not on 3.14. For newer versions use `pip install -e ".[dev]"` instead; the numbers may then differ slightly. Nothing has been run on Mac or Linux. Only the daily run needs Windows, and the tests that take its file lock are skipped elsewhere.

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
