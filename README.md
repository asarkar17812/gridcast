# Gridcast: its own forecasts, as they were made

This branch holds Gridcast's forecasts of New York City's hourly electricity use: for each hour seven levels in MW, from the
5% to the 95% level. The fourth is the forecast, and the first and last are its 90% range.

- `days/YYYY-MM-DD.10.json` is the forecast made at 10:00 on the day before, `.21.json` the one made at 21:00 on the day
  before, and `.06.json` the one made at 06:00 on the day itself, for the hours from 06:00. A file is written once.
- `latest.json` holds the forecasts for yesterday, today and tomorrow that exist so far.
- `ledger.jsonl` lists each published file with its checksum. Each line holds the checksum of the line before.

The files hold nothing of the grid operator's: not its forecast, not the simple rules built from it, and no measured use.
Gridcast starts from the operator's public forecast, so these numbers are derived from it. What is tested, and how, is on
the main branch in `forecasts/README.md`.
