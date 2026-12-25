# Gridcast

Forecasting New York City (NYISO Zone J) electricity load and real-time price, and
testing whether better forecasts lead to better battery decisions.

**Status: data and models, no product yet.** Findings are in the
[feasibility report](docs/feasibility_report.md). The day-ahead load model and when to
trust it are in the [load model notes](docs/load_model.md).

A real forecast for the next day is saved every day in [forecasts/](forecasts/README.md),
for a test over 2027 whose rules are already fixed. Beside the frozen model runs a
Bayesian filter, described in [data assimilation](docs/data_assimilation.md).

All battery figures are *simulated energy-market cash flow*, not achievable profit.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
```

`requirements-lock.txt` holds the exact versions behind every tested result (Python 3.10, Windows). With newer versions the numbers may differ slightly; for those, use `pip install -e ".[dev]"` instead.

## Reproduce

Run in this order. Downloads are cached in `data/bronze`, so only the first run is slow.

| Command (prefix with `.venv\Scripts\python`) | What it does |
|---|---|
| `scripts/backfill_nyiso.py` | Hourly load, prices and the ISO load forecast, 2023 to 2026 |
| `scripts/backfill_weather.py` | Archived weather forecasts and observed weather |
| `scripts/run_baselines.py` | Joined Zone J table, simple forecasts, simple battery policies |
| `scripts/skill_check.py` | Does a plain model beat the simple rules? (scored on 2025) |
| `scripts/headroom_check.py` | What is re-planning during the day worth? (scored on 2025) |
| `scripts/build_intraday.py` | 5-minute prices, NYISO's look-ahead and other inputs known when bids close (about 240 MB) |
| `scripts/shortrange_check.py` | Does a 1 to 4 hour price forecast earn more? Our forecasts on 2025, NYISO's on December 2025 to November 2026 |
| `scripts/build_load_inputs.py` | Weather, solar and calendar inputs of the load model, with posting-time checks |
| `scripts/load_check.py --year 2026` | Scores the day-ahead load model and its ranges |
| `scripts/audit_energy.py` | Data-quality audit; downloads a 713 MB EIA file for a cross-check |
| `scripts/audit_healthcare.py` | The same audit for the healthcare alternative |
| `-m pytest` | Offline tests |

## The daily forecast

| Command | What it does |
|---|---|
| `scripts/forecast_tomorrow.py` | Saves tomorrow's forecasts if they are not there yet. Windows runs it at 09:30, 10:30, 13:00, 17:00 and 21:00 (task "Gridcast daily load forecast"). |
| `scripts/live_report.py` | Lists saved and missed days, and checks the record. Add `--score` for errors so far. |
| `scripts/fit_assimilation.py` | Samples the filter's parameters again (about 40 minutes). Not part of the daily run: new draws would make a new filter. |

The computer must be on, with you signed in, at one of those times. To stop: `Unregister-ScheduledTask -TaskName 'Gridcast daily load forecast'` in PowerShell.

## Rules the code enforces

- Every time is UTC. NYISO files are New York wall-clock time, and hours are labelled by their start.
- A day-ahead forecast may use only what was published by 10:00 New York time on the day before. File posting times are checked, not assumed.
- A short-range forecast may use only what was published 75 minutes before the hour, when real-time bids close. A test corrupts everything later and checks that nothing changes.
- 2026 was the test year. The load model was frozen and then scored on it once. A changed load model needs new data for a clean test. Our short-range price forecasts were never scored on it.
- Raw files are kept as downloaded, with a checksum and retrieval time. They are not in version control; see [data/README.md](data/README.md).
