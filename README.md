# Gridcast: the daily score

This branch holds one file, `ledger.jsonl`: one line for each day of the 2027 test, written once the day's electricity use
is known. A line gives the average miss, in MW, of Gridcast's forecast of 10:00 (`gridcast`), of the grid operator's own
forecast (`operator`) and of the simple rule the test compares Gridcast with (`simple_rule`), and the same over the days so far.

The score is unfinished and decides nothing. The test's answer is given once, after the year has ended. The rules are on the
main branch in `forecasts/README.md`.
