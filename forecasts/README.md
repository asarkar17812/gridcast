# Daily load forecasts for New York City

One forecast a day for the next day's hourly electricity load (NYISO Zone J), saved before that day begins and not changed afterwards. `scripts/forecast_tomorrow.py` makes them.

**Only the ledger is public, not the forecasts themselves.** The daily files contain NYISO's own forecast for Zone J, because the models start from it and are compared with it, and NYISO grants no licence to republish it. They stay on the author's computer. The ledger lists the SHA-256 checksum of each one, so a file shown later can be compared with the line written when it was made. NYISO is not affiliated with this project and has not endorsed it.

## The 2027 test: rules fixed on 24 December 2026, benchmark raised and checks tightened on 25 December 2026

| | |
|---|---|
| Period | 1 January to 31 December 2027. Days in December 2026 are practice. |
| Main question | Is the frozen model (`model`) better than the stronger simple rule (`strong_rule`)? That rule is the operator's forecast corrected by its recent errors, faded out with a 20-day half-life, and by a quarter of this morning's unusual miss. |
| Counted as yes if | both its mean absolute error (of the 50% level) and its range loss (mean pinball loss over the seven levels) are lower, and both 95% intervals from resampling Monday-to-Sunday weeks lie above zero. Otherwise the result is reported as not shown. |
| Second question | The same comparison for the Bayesian filter (`filter`) against the stronger simple rule, and the filter against the frozen model. |
| Also reported | The operator's forecast as published (`iso`), the same with its mean error of the last 28 days removed (`benchmark`, the opponent until 25 December), the share of hours inside the 90% range, June to August, and the 5% of hours forecast highest. |
| Final score | Made once, on or after 1 March 2028, from NYISO's integrated hourly load as published that day. |
| Interim look | One may be quoted: 1 January to 30 April 2027, labelled interim. It holds no summer. |

- **A day counts** for a question if the sets it needs were saved before the day began, by the frozen code with the frozen package versions, and their files match the ledger and hold every hour and level. The main question needs only the `main` file, so trouble with the filter cannot remove days from it.
- **Days that do not count** are reported by number, and separately for June to August. With fewer than 300 counting days, the result is reported as incomplete.
- **Hours left out** for every method: those NYISO publishes no value for, and runs of three or more identical hourly values, which mean a stuck meter. Neither rule looks at the forecasts.
- **Missing inputs do not disqualify a day.** A late or failed source is listed in the ledger, and the forecast stands.
- **The models are not changed during the test**, nor are the packages they use or the files that decide which hour is which and when a value counts as published (`panel.py`, `timeutil.py`). A changed model gets a new name and starts its own record.
- **Repairs to the download code are allowed** if a source changes or fails. Each ledger line holds a checksum of that code, and every repair is noted below with its date.
- **Inputs stop at 10:00** New York time on the day before, whenever the run takes place. Load for an hour counts as published two hours after the hour starts; NYISO is sometimes slower, which this rule does not see.

## Files

The two daily files are not published; a public copy has the ledger and `frozen.json`.

- `YYYY-MM-DD.main.csv`: the frozen model (`model`), the stronger simple rule (`strong_rule`), the older rule (`benchmark`) and the operator's forecast (`iso`), each at seven levels (5% to 95%), in MW. The columns keep the names they had when the code was frozen.
- `YYYY-MM-DD.filter.csv`: the Bayesian filter.
- `ledger.jsonl`: when each file was made, what was missing, and checksums. Each line holds the checksum of the line before, so accidental damage or a partial edit shows.
- `frozen.json`: checksums of the code, and the package versions, that are allowed to make forecasts that count.

## What the record does not prove

- **What the forecasts were, from the ledger alone.** A checksum fixes a file without showing it. Until the author shows a file, a reader can only see that one was recorded. `scripts/live_report.py` says so when the files are absent, and it cannot score them.
- **When a forecast was made.** `made_at` is this computer's own clock, and the author sets the dates of git commits too. Someone holding all the files could rewrite a forecast, its time and every later checksum, and `scripts/live_report.py` would accept the result. Only a copy, or the newest ledger checksum, held by someone else before the day begins rules that out. GitHub is meant to be that someone: the daily run uploads the ledger, and the repository's activity page lists each upload, forced ones included, with GitHub's own time. That proves nothing for days before the repository became public, or for a line that arrived after its day had begun.
- **That these inputs and this code gave these numbers.** The inputs hold source data and are not published; the ledger has only their checksums.
- **That nothing is missing at the end.** Removing the newest lines does not show.

## Repairs and changes

- 24 December 2026, before the test: failure cases in the download code repaired after a review.
- 24 December 2026, before the test: `live.py` loads its Windows-only file lock when it runs instead of at import, so that `scripts/live_report.py` can check the record on any system. `scripts/live_report.py` now also compares each line's code checksum with `frozen.json`.
- 24 December 2026, before the test: when NYISO's servers are down, the run now uses the monthly files already on disk, and past days it still lacks are listed under `missing_inputs`. Before, they were left out without a note. Error pages are no longer stored as monthly files.
- 25 December 2026, before the test: the main and second questions now compare with the stronger simple rule instead of the operator's forecast with its recent bias removed. The first version only reported the stronger rule. On January to November 2026 the frozen model's mean error was 4.4% (3 to 6%) below the stronger rule's and 7.8% (4 to 12%) below the older one's, so the opponent is now harder to beat. No day of 2027 had been forecast or observed. Everything else in the rules is unchanged, and `scripts/live_report.py --score` follows them.
- 25 December 2026, before the test: the daily files were taken out of version control, from earlier commits too, because they hold NYISO's values. Nothing had been published by then. The files and the ledger did not change.
- 25 December 2026, before the test: each run now also uploads the ledger's new lines to GitHub. How forecasts are made did not change.
- 25 December 2026, before the test: checks tightened after an outside review. The two files with the timing rules are now frozen as well, and each new ledger line holds their checksum. Days made with other package versions, or whose file lacks an hour or a level, do not count. Each run now keeps every input since 29 November 2026, because the filter reads that far back. `scripts/live_report.py` now applies the 300-day minimum and the final scoring date itself, and gives the answer the rules allow. The changed code made both 26 December forecasts again from their saved inputs, byte for byte.
- The first ledger line (25 December 2026, `main`) was written before code checksums were added to the ledger. It is a practice day and does not enter the test.
