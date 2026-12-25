# Daily load forecasts for New York City

One forecast a day for the next day's hourly electricity load (NYISO Zone J), saved before that day begins and never changed. `scripts/forecast_tomorrow.py` makes them.

## The 2027 test: rules fixed on 24 December 2026

| | |
|---|---|
| Period | 1 January to 31 December 2027. Days in December 2026 are practice. |
| Main question | Is the frozen model (`model`) better than the operator's forecast with its recent bias removed (`benchmark`)? |
| Counted as yes if | both its mean absolute error (of the 50% level) and its range loss (mean pinball loss over the seven levels) are lower, and both 95% intervals from resampling Monday-to-Sunday weeks lie above zero. Otherwise the result is reported as not shown. |
| Second question | The same comparison for the Bayesian filter (`filter`) against the benchmark, and the filter against the frozen model. |
| Also reported | The operator's forecast as published (`iso`), the stronger simple rule (`strong_rule`), the share of hours inside the 90% range, June to August, and the 5% of hours forecast highest. |
| Final score | Made once, on or after 1 March 2028, from NYISO's integrated hourly load as published that day. |
| Interim look | One may be quoted: 1 January to 30 April 2027, labelled interim. It holds no summer. |

- **A day counts** for a question if the sets it needs were saved before the day began, by the frozen code, and their files match the ledger. The main question needs only the `main` file, so trouble with the filter cannot remove days from it.
- **Days that do not count** are reported by number, and separately for June to August. With fewer than 300 counting days, the result is reported as incomplete.
- **Hours left out** for every method: those NYISO publishes no value for, and runs of three or more identical hourly values, which mean a stuck meter. Neither rule looks at the forecasts.
- **Missing inputs do not disqualify a day.** A late or failed source is listed in the ledger, and the forecast stands.
- **The models are not changed during the test**, nor are the packages they use. A changed model gets a new name and starts its own record.
- **Repairs to the download code are allowed** if a source changes or fails. Each ledger line holds a checksum of that code, and every repair is noted below with its date.
- **Inputs stop at 10:00** New York time on the day before, whenever the run takes place. Load for an hour counts as published two hours after the hour starts; NYISO is sometimes slower, which this rule does not see.

## Files

- `YYYY-MM-DD.main.csv`: the frozen model, the benchmark, the stronger rule and the operator's forecast, each at seven levels (5% to 95%), in MW.
- `YYYY-MM-DD.filter.csv`: the Bayesian filter.
- `ledger.jsonl`: when each file was made, what was missing, and checksums. Each line holds the checksum of the line before, so a later edit shows.
- `frozen.json`: checksums of the code that is allowed to make forecasts that count.

These records live on one computer, so they prove little to an outsider. Publishing this folder regularly, or just the newest ledger checksum that `scripts/live_report.py` prints, would add independent dates.

## Repairs and changes

- 24 December 2026, before the test: failure cases in the download code repaired after an independent review.
