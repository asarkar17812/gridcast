# Reproduce the results

The commands behind the numbers on the [front page](../README.md), the programs of the daily run, and the rules the code
enforces. The commands of each study are on its own [page](README.md).

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
```

- **Python 3.10 on Windows** made every tested result, with the exact package versions in `requirements-lock.txt`.
- **3.11 to 3.13** should also work. 3.14 does not: there use `pip install -e ".[dev]"`, which may change the numbers slightly.
- **Linux:** GitHub also runs the tests there, with Python 3.12, and a [container](container.md) made the first two saved days
  again, byte for byte. Only `forecast_tomorrow.py`, which writes the official record, needs Windows.
- **Mac:** nothing has been run on one.
- **Last tried from a fresh copy on 28 December 2026,** on Linux with Python 3.12. All tests passed, and the data was downloaded again. The scores of 2026 (`load_2026.json`),
  the battery's of 2025 (`shortrange_2025.json`) and those of the simple forecasts (`baselines.json`) came out the same to at least twelve digits. The commands up to
  `load_check.py --year 2026` took about an hour on four cores. `skill_check.py` could not be run that day, because Open-Meteo's daily limit was reached.
- **The mix** with two other methods needs a second environment, on Python 3.12 with its own list of packages,
  `requirements-mix.txt`: see [its set-up](mix_2027.md#set-up).

## The commands, in order

Start every command on this page from the project folder. Downloads are cached in `data/bronze`, so only the first run is
slow: about 340 MB in some 6,000 small requests to NYISO, NOAA, Open-Meteo and the Iowa Environmental Mesonet. Some of them
limit request rates; see [data/README.md](../data/README.md).

Open-Meteo also limits the requests of a day. If `backfill_weather.py` stops with error 429, go on with the other commands:
what the load model needs is there by then. Of the commands below only `skill_check.py` needs the rest, and so do some of the
[studies](README.md#studies-on-past-years). Run it again the next day: it keeps what it has.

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
| `scripts/look_ahead_check.py` | Spoils everything published after 10:00 on the day before and checks that [no input of the load model changes](load_model.md#no-use-of-later-data), for each day of the 2026 test |
| `scripts/load_days.py --year 2026` | The same scores by how high the day's load is expected to peak |
| `scripts/load_by_day.py --year 2026` | The same test day by day: each day's mean miss of the model, of NYISO's forecast and of the stronger simple rule. It stops if its means over all hours are not those of `load_check.py` |
| `scripts/load_levels.py --year 2026` | The model's own forecast for each hour of that test: its 5%, 50% and 95% levels, rounded to 1 MW, for the pages that show a past day. Nothing of NYISO's is in it |
| `scripts/fit_assimilation.py` | Samples the filter's parameters again (about 40 minutes; needs `load_check.py` for 2024 and 2025). Replaces the stored ones only if asked to |
| `scripts/filter_alternatives.py` | Compares the filter with the alternatives on 2023 to 2025 (about 16 minutes; needs the same) |
| `scripts/audit_energy.py` | Data-quality audit; downloads a 713 MB EIA file for a cross-check. `audit_healthcare.py` does the same for the healthcare alternative |
| `scripts/readme_chart.py` | Draws the chart of the [front page](../README.md#results) from the saved 2026 scores, and the figure of [the set-up on Amazon](../app/README.md#put-it-on-amazon) |
| `scripts/remake_days.py` | Makes saved daily forecasts again and measures the difference. `made_again.py` does so for the evening and same-day forecasts. Both need the private daily files |
| `-m pytest` | Offline tests |

## The daily run

| Command | What it does |
|---|---|
| `scripts/forecast_tomorrow.py` | Saves tomorrow's forecasts, the main one and the filter's, if they are not there yet |
| `scripts/evening_forecast.py` | Saves the [evening forecast](evening_forecast.md) of tomorrow, from 21:00 |
| `scripts/today_forecast.py` | Saves the [same-day forecast](today_forecast.md) for the rest of today, from 06:00 and before 10:00 |
| `scripts/mix_forecast.py` | Records tomorrow's [mix with two other methods](mix_2027.md), after the main forecast is saved. Needs an environment of its own |
| `scripts/daily_score.py` | From January 2027, writes the [score of each day](../forecasts/README.md#the-daily-score) once the city's use is known |
| `scripts/practice_score.py` | The same three mean misses for the practice days of 25 to 31 December 2026, which count for nothing. It needs the forecasts that the daily run saved on those days, so it can only be run where they are |
| `scripts/capture_nyiso.py` | Keeps the [first versions](daily_run.md#first-versions-of-other-nyiso-files) of NYISO files that the daily forecast does not save |
| `scripts/public_forecast.py` | Publishes [Gridcast's own levels](../forecasts/README.md#gridcasts-own-forecast-is-public) of each saved forecast, and nothing of NYISO's |
| `scripts/operator_and_rule.py` | Publishes the middle of [NYISO's forecast and of the simple rule](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) for days that are over, on a branch of its own. With `--test-year 2026` it writes the same for the days of that test |
| `scripts/time_stamps.py` | Has two public authorities [time-stamp](../forecasts/README.md#a-second-clock) the newest line of each record. Decides nothing |
| `scripts/live_report.py` | Lists saved and missed days, and checks the record. Add `--score` for errors so far |

All but `practice_score.py` and `live_report.py` run as Windows tasks on the author's computer, which must be on and signed in. [Alerts, copies and
recovery](daily_run.md) has their hours, and how to set them up, pause them and recover.

To make your own forecasts, first run `backfill_nyiso.py`, `backfill_weather.py`, `run_baselines.py` and
`build_load_inputs.py`, and start with an empty ledger: move `ledger.jsonl` out of `forecasts/` and keep `frozen.json`.
Otherwise you would add to a copy of this record.

## Rules the code enforces

- Every time is UTC. NYISO files are New York wall-clock time, and hours are labelled by their start.
- The main forecast may use only what was published by 10:00 New York time on the day before. The posting times of forecast files are checked. Load for an hour counts as published two hours after the hour starts.
- The evening and same-day forecasts stop at 21:00 and 06:00 in the same way. A weather bulletin counts only if NOAA had uploaded it by then, or if it started at least six hours before.
- A short-range forecast may use only what was published 75 minutes before the hour, when real-time bids close. A test corrupts everything later and checks that nothing changes.
- 2026 was the test year. The load model was frozen and then scored on it once. A changed load model needs new data for a clean test. Our short-range price forecasts were never scored on it.
- Raw files are kept as downloaded, with a checksum and retrieval time.
