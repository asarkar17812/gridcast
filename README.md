# Gridcast: the record of the evening forecast

This branch holds one file, `ledger.jsonl`: one line for each evening forecast of New York City's load, with the time it was
made and checksums of the forecast and of what it was made from. A program adds the new lines every evening, so the time
GitHub gives each upload shows when a line became public. The forecasts themselves are not published.

What the lines mean, and how the forecast will be judged, is on the main branch in `docs/evening_forecast.md`.
