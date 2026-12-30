# Gridcast: the record of the noon forecast

This branch holds one file, `ledger.jsonl`: one line for each noon forecast of New York City's load, with the time it was
made and checksums of the forecast and of what it was made from. A program adds the new lines every day, so the time
GitHub gives each upload shows when a line became public. The levels of each forecast are on the branch `public-forecast`.

What the lines mean, and how the forecast will be judged, is on the main branch in `docs/noon_2027.md`.
