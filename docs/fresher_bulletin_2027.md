# Two candidates with a fresher weather bulletin: withdrawn

*Withdrawn on 27 December 2026, before the first day of 2027.*

This page fixed two candidates on 27 December 2026: the [evening forecast](evening_forecast.md) and the [same-day forecast](today_forecast.md), each with a weather bulletin that is two hours old in place of one that is six. They were to be made again after 2027 from saved files and compared with the forecasts they change.

Later that day the author decided that the two forecasts themselves use the fresher bulletin from their first day that counts. Each forecast's page says what changed. With that, the candidates had nothing left to test. No candidate was ever made or scored.

- **Why the fresher bulletin:** the [screen](fresher_bulletin.md) on past years.
- **What is kept:** the way a forecast is made again from its saved files, which an independent check had compared with the daily programs in 19 situations. [`made_again.py`](../scripts/made_again.py) now uses it to show that each saved evening and same-day forecast is the one its saved files give. It scores nothing.
- **What was removed:** the candidates' file, their rule and the script that would have judged them. They are in this repository's history: commit `8220019`.
- **What is lost:** a test on new days of the fresher bulletin by itself. The two forecasts' own tests on 2027 now include it, and cannot tell its part from the rest.
