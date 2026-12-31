# Reproduce the results

*Shortened and given a figure on 31 December 2026; no result was changed.*

A few commands download the data and score the earlier model again. The newer model's numbers on the [front page](../README.md), among them its 106 MW,
cannot be made again from this repository alone: a program they need reads two files that no program here writes. [Words used here](words.md).

<img src="images/reproduce.svg" width="820" alt="Flow chart of which step needs which. Step 1 gets NYISO's files and step 3 joins them into a table. Step 2 gets weather forecasts. Step 4, the model's inputs, needs both, and step 5, which scores the earlier model for 2024, 2025 and 2026, needs step 4. Step 5 gives 130 MW for the grid operator, 125 for the simple rule and 119 for the earlier model. Gridcast's 106 MW, with the 93% and 77% of its range, comes from step 7, which needs step 6, the newer model's past forecasts. Step 6 also needs study tables, and no program in the repository writes two of their files.">

Below: the [setup](#setup), [the commands for the front page's numbers](#the-commands-in-order) and [the daily run](#the-daily-run). Each study's commands are on its [page](README.md),
those behind the front page's [about half](what_each_part_adds.md) and [about 1% too low](why_simple_works.md) included.

## Setup

From the project folder, in PowerShell on Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
```

On Linux, type `python3` in the first line, and `.venv/bin/python` for `.venv\Scripts\python` everywhere.

- **Python 3.10 on Windows** made every tested result, with the exact versions in `requirements-lock.txt`.
- **3.11 to 3.13** should also work. On 3.14 those versions do not install: replace the last two lines with
  `.venv\Scripts\python -m pip install -e ".[dev]"`, which may change the numbers slightly.
- **Linux:** GitHub also runs the tests there, with Python 3.12, and a [container](container.md) made the first two saved days again, byte for byte.
  `forecast_tomorrow.py` refuses to run there without `--official`, which is for the place that keeps the record. To practise, use [`shadow_run.py`](shadow_run.md).
- **Mac:** nothing has been run on one.
- **Last tried from a fresh copy on December 28, 2026,** on Linux with Python 3.12. All tests passed. From data downloaded again,
  the scores in `load_2026.json`, `shortrange_2025.json` (the battery) and `baselines.json` (simple forecasts) came out the same
  to at least twelve digits. The commands up to `load_check.py --year 2026` took about an hour on four cores. `skill_check.py`
  could not run, because of Open-Meteo's daily limit.

## The commands, in order

- **The first run is slow:** about 340 MB in some 6,000 small requests. Downloads are kept in `data/bronze`. Some [sources](../data/README.md#sources-and-terms) limit request rates.
- **Scores overwrite the published ones** in `data/audit`, so `git diff` shows any difference.
- **If `backfill_weather.py` stops with error 429,** Open-Meteo's limit of requests per day, go on: the load model's data is there by then. Only `skill_check.py` and some [studies](README.md#studies-on-past-years) need the rest. Run it again the next day: it keeps what it has.

Put `.venv\Scripts\python` before each command.

| Step | Command | What it does |
|---|---|---|
| 1 | `scripts/backfill_nyiso.py` | Hourly load, prices and the ISO load forecast, 2023 to 2026 |
| 2 | `scripts/backfill_weather.py` | Archived weather forecasts and observed weather |
| 3 | `scripts/run_baselines.py` | Joined Zone J table, simple forecasts, simple battery policies |
| 4 | `scripts/build_load_inputs.py` | Weather, solar and calendar inputs of the load model, with posting-time checks |
| 5 | `scripts/load_check.py --year 2026` | Scores the load model and its ranges. Also run `--year 2024` and `--year 2025`, the development years, which both filter programs and step 6 need. Gives the 130, 125 and 119 MW |
| 6 | `scripts/together.py keep FOLDER` | Writes the newer model's forecasts of 2025 and 2026 to `FOLDER` |
| 7 | `scripts/combined_past.py --kept FOLDER` | Scores them into `data/audit/combined_*2026.json`: the 106 MW, and the 93% and 77% |

**Steps 6 and 7 do not run from a fresh copy.** `together.py` needs tables from earlier studies, listed at the top of the program. Among them are
`forecasts_old.parquet` and `forecasts_recent.parquet` in `data/research/other_methods`, which hold NYISO's values and are written by no program in this
repository. The results are in git, in [`data/audit`](../data/audit). The try of December 28 did not include them.

The other commands:

| Command | What it does |
|---|---|
| `scripts/skill_check.py` | Does a plain model beat the simple rules? (scored on 2025) |
| `scripts/headroom_check.py` | What is re-planning during the day worth? (scored on 2025) |
| `scripts/build_intraday.py` | 5-minute prices, NYISO's look-ahead and other inputs known when bids close (about 240 MB) |
| `scripts/shortrange_check.py` | Does a 1 to 4 hour price forecast earn more? Gridcast's on 2025, NYISO's on December 2025 to November 2026. `--year 2024`: the development year |
| [`scripts/look_ahead_check.py`](../scripts/look_ahead_check.py) | Spoils everything published after 10:00 the day before and checks that [no input of the load model changes](load_model.md#no-use-of-later-data), for January 1 to November 29, 2026 |
| `scripts/load_days.py --year 2026` | The same scores by the day's expected peak |
| `scripts/load_by_day.py --year 2026` | The same test day by day. Stops if its overall means differ from those of `load_check.py` |
| `scripts/load_levels.py --year 2026` | The model's own forecast for each hour of that test |
| `scripts/fit_assimilation.py` | Samples the filter's parameters again (about 40 minutes). Replaces the stored ones only with `--replace-daily-filter` |
| `scripts/filter_alternatives.py` | Compares the filter with alternatives on 2023 to 2025 (about 16 minutes on 12 cores) |
| `scripts/audit_energy.py` | Data-quality audit; downloads a 713 MB EIA file. `audit_healthcare.py` audits the healthcare alternative |
| `scripts/readme_chart.py` | Draws the [front page's chart](../README.md#results) from the saved 2026 scores, and [the app's set-up](../app/README.md#put-it-on-amazon). No download |
| `scripts/remake_days.py` | Makes saved daily forecasts again and measures the difference. `made_again.py`: the evening, same-day, noon and combined ones. Both need the private daily files |
| `-m pytest` | Offline tests |

## The daily run

To make your own forecasts:

1. Run `backfill_nyiso.py`, `backfill_weather.py`, `run_baselines.py` and `build_load_inputs.py`.
2. Start with an empty ledger: move `ledger.jsonl` out of `forecasts/` and keep `frozen.json`. Otherwise you would add to a copy
   of this record.
3. Run `forecast_tomorrow.py`, on Windows. The evening forecast needs it, and the same-day one needs both.

Nothing goes to GitHub unless you add `--upload` or `--upload-ledger`.

| Command (same prefix) | What it does |
|---|---|
| `scripts/forecast_tomorrow.py` | Saves tomorrow's main and filter forecasts, once |
| `scripts/evening_forecast.py` | Saves tomorrow's [evening forecast](evening_forecast.md), from 21:00 |
| `scripts/today_forecast.py` | Saves the [same-day forecast](today_forecast.md) for the rest of today, from 06:00 and before 10:00 |
| `scripts/noon_forecast.py` | Saves the [noon forecast](noon_2027.md) from 13:00 on, from 12:00 and before 16:00. Needs a forecast of 06:00 |
| `scripts/mix_forecast.py` | Records tomorrow's [mix with two other methods](mix_2027.md), after the main forecast. Needs [its own set-up](mix_2027.md#set-up) |
| `scripts/combined_forecast.py` | Saves Gridcast's [forecast of record](combined_2027.md) for 10:00, 21:00 and 06:00, whichever is due. Needs the mix and the three forecasts above it |
| `scripts/daily_score.py` | From January 2027, the [score of each day](../forecasts/README.md#the-daily-score) once the city's use is known |
| `scripts/practice_score.py` | The same for December 25 to 31, 2026, practice days that do not count. Needs the forecasts saved then |
| `scripts/capture_nyiso.py` | Keeps the [first versions](daily_run.md#first-versions-of-other-nyiso-files) of NYISO files that the daily forecast does not save |
| `scripts/public_forecast.py` | Publishes [Gridcast's own levels](../forecasts/README.md#gridcasts-own-forecast-is-public) of each saved forecast, and nothing of NYISO's |
| `scripts/public_combined.py` | Publishes the [combined forecast](combined_2027.md) of each hour in the same shape, and from January 2027 the list of which forecast was the [one of record](../forecasts/README.md#the-forecast-of-record) |
| `scripts/operator_and_rule.py` | Publishes the middle of [NYISO's forecast and of the simple rule](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) for days that are over. `--test-year 2026` writes that test's days |
| `scripts/time_stamps.py` | Has two public authorities [time-stamp](../forecasts/README.md#a-second-clock) each record's newest line |
| `scripts/live_report.py` | Lists saved and missed days, and checks the record. `--score` adds errors so far |

All but `practice_score.py` and `live_report.py` run every day [on Amazon](amazon.md). They ran as Windows tasks until December 30, 2026:
[Alerts, copies and recovery](daily_run.md) has the set-up.

## Rules the code enforces

- Every time is UTC. NYISO files are New York wall-clock time, and hours are labeled by their start.
- The main forecast uses only what was published by 10:00 New York time the day before. Posting times of forecast files are checked. An hour's load is assumed published two hours after it starts.
- The evening and same-day forecasts stop at 21:00 and 06:00 in the same way. A weather bulletin counts only if NOAA had uploaded it by then, or it started at least six hours before.
- A short-range forecast uses only what was published 75 minutes before the hour, when real-time bids close. A test corrupts everything later and checks that nothing changes.
- Raw files are kept as downloaded (of a few large ones, the part used), with a checksum and retrieval time.

One rule is kept by hand. 2026 was the test year: the load model was frozen, then scored on it once. A changed one needs new
data for a clean test. Gridcast's short-range price forecasts were never scored on it.
