# Gridcast

Forecasting New York City (NYISO Zone J) electricity load and real-time price, and
testing whether better forecasts lead to better battery decisions.

**Status: data and models, no product yet.** What the tests show, with 95% intervals:

- **Load, day ahead.** Correcting the grid operator's own forecast cut its error by 8% (4 to 13%)
  on January to November 2026, from 130 to 119 MW. There was no measurable gain in June to August,
  and in the hours with the highest forecasts its error was about 7% larger. The 90% range held 89%
  of hours. See the [load model notes](docs/load_model.md).
- **Price, 1 to 4 hours ahead.** A forecast raised a simulated battery's 2025 cash flow by 4.5%
  (2 to 8%), but its edge over simply bidding 15% higher, 2.8% (-0.4 to 5.8%), is not established.
- **Price, a day ahead.** Nothing tried clearly beat the published day-ahead price. See the
  [feasibility report](docs/feasibility_report.md).

The load model was frozen before it was scored on 2026, but nothing outside this repository proves
that order. So since 24 December 2026 a real forecast is saved every day, for a test over 2027 whose
rules are already fixed. The forecasts hold NYISO's data and stay private; their checksums are in
[forecasts/](forecasts/README.md). Beside the frozen model runs a Bayesian filter, described in
[data assimilation](docs/data_assimilation.md).

All battery figures are *simulated energy-market cash flow*, not achievable profit. This project is
not affiliated with or endorsed by NYISO.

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
