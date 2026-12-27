# Gridcast: the record of the same-day forecast

This branch holds one file, `ledger.jsonl`: one line for each same-day forecast of New York City's load, with the time it was
made and checksums of the forecast and of what it was made from. A program adds the new lines every morning, so the time
GitHub gives each upload shows when a line became public. The forecasts themselves are not published.

What the lines mean, and how the forecast will be judged, is on the main branch in `docs/today_forecast.md`.
