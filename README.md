# Gridcast: the record of its combined forecast

This branch holds one file, `ledger.jsonl`: one line for each combined forecast of New York City's load, made at 10:00 and 21:00 for
the next day and at 06:00 for the same day, with the time it was made and checksums of the forecast and of what it was made
from. A program adds the new lines, so the time GitHub gives each upload shows when a line became public.

What the lines mean, and how the forecast is judged, is on the main branch in `docs/combined_2027.md`.
