# Gridcast: the grid operator's forecast and the simple rule, for days that are over

This branch holds the two forecasts that Gridcast is compared with, for past days, so that the record page can draw them
beside Gridcast's own. Both are middle forecasts of New York City's hourly electricity use in whole MW.

- `operator` is the day-ahead forecast of the New York Independent System Operator (NYISO) for New York City, as it stood
  at 10:00 on the day before. It is NYISO's forecast, not Gridcast's. Source: NYISO, www.nyiso.com.
- `simple_rule` is that forecast with a correction from its own recent misses. It is the opponent in Gridcast's test.

`days/YYYY-MM-DD.json` holds one day and is written once, after the day has ended. `others_by_hour_2026.json` holds the days
of the test on 2026, made afterwards. `ledger.jsonl` lists each day's file with its checksum.

The branch stands apart from the rest of the repository, so that it can be removed by itself. What is tested, and how, is on
the main branch in `forecasts/README.md`.
