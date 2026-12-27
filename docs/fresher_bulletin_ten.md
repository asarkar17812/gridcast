# A fresher weather bulletin at 10:00

*Plan written on 27 December 2026, before anything below was computed. Exploratory: 2025 and January to November 2026 have been looked at many times. The frozen forecast of 10:00, its [2027 test](../forecasts/README.md) and everything fixed for 2027 are not touched.*

## The plan

**The question.** The forecast of 10:00 is made with a weather bulletin that started at about 20:00 the evening before, 14 hours earlier. An [earlier screen](all_cases.md) added the news of a newer bulletin, six hours old, and found 0.3%: positive in every case, but not enough to make the forecast of 10:00 better in all cases than the frozen one.
NOAA starts a bulletin every hour and uploads it within about an hour. Would the news of the bulletin that starts at 08:00 do it?

**Why these years once more.** This is the third question asked of the [fresher bulletin](fresher_bulletin.md) on these years, and it is asked after the first two passed. That makes a lucky result more likely, and a pass is worth less than the first two. No hour and no term is new: the hour is 10:00 and the terms are those of the earlier screen.

## What is measured

**The starting point** is the forecast of 10:00 with its two weather corrections, as the earlier screen had it, with weights from earlier years only.

**The news** is the earlier screen's: the newer bulletin less the bulletin behind the forecast of 10:00, in four terms (the day's mean temperature on warm and on cold days, its mean wet bulb and its cloud on warm days), fitted to the frozen forecast's miss with a ridge penalty of 2,400 and refitted every month on earlier days.

| | Newer bulletin |
|---|---|
| A, as screened before | The newest six-hourly one that is six hours old at 10:00 |
| F, tried here | The one that starts at 08:00 New York time on the day the forecast is made (13 UTC in winter, 12 UTC in summer) |

The bulletin of 08:00 counts only if NOAA's archive shows it uploaded by 10:00. If it was uploaded later, or is missing, F uses A's bulletin. It is read for Central Park and is the same product (NBS), as before.

## What counts as better

Range loss on all hours of the next day. F is *better in all cases* if its cut against the **frozen forecast of 10:00** is above zero in each of the ten cases of the earlier screens (two years, four seasons, four load levels), and the 95% interval of the cut (weeks resampled) lies above zero over all hours and in June to August.
That is the rule the earlier screen applied at 10:00, and A failed it.

Also given, deciding nothing: the cut of F against the starting point and against A, how often the bulletin of 08:00 counted, and how much newer it was than A's.

A pass would only say that this news is worth a place in the next version of the forecast of 10:00, and worth a test on new days. Nothing else is tried: no other age, no other product, no new term.

## Reproduce

```powershell
.venv\Scripts\python scripts/fresher_bulletin.py fetch-ten   # the bulletins of 08:00 for 2024 to November 2026, from NOAA's public archive
.venv\Scripts\python scripts/fresher_bulletin.py ten         # needs what scripts/all_cases.py needs
.venv\Scripts\python -m pytest tests/test_fresher_bulletin.py -q
```
