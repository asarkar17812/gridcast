# Gridcast: its combined forecasts, and which forecast was the one of record

This branch holds Gridcast's combined forecasts of New York City's hourly electricity use: for each hour seven levels in MW,
from the 5% to the 95% level. The fourth is the forecast, and the first and last are its 90% range.

- `days/YYYY-MM-DD.10.json` is the forecast made at 10:00 on the day before, `.21.json` the one made at 21:00 on the day
  before, and `.06.json` the one made at 06:00 on the day itself, for the hours from 06:00. A file is written once.
- `latest.json` holds the forecasts for yesterday, today and tomorrow that exist so far.
- `ledger.jsonl` lists each published file with its checksum. Each line holds the checksum of the line before.
- `record.jsonl` says, from 1 January 2027, which forecast was the one of record for each day and hour of making: the
  combined one (`combined`), or the model of 24 December 2026 in its place (`frozen`), whose files are on the branch
  `public-forecast`. A line is written once and names the published file and its checksum.

The files hold nothing of the grid operator's. What is tested, and how, is on the main branch in `forecasts/README.md`.
