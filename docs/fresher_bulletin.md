# A fresher weather bulletin for the evening and the same-day forecast

*Plan and results of 27 December 2026. [The plan](#the-plan) was committed before anything was computed and is unchanged. Exploratory: 2025 and January to November 2026 have been looked at many times. The three forecasts, their records and tests are not touched.*

**In short:** both passed the rule fixed below. With the bulletin of 19:00 the evening forecast's range loss was 0.7% (0.3 to 1.1) lower. With the bulletin of 04:00 the same-day forecast's was 1.5% (0.9 to 2.2) lower. Each was ahead in all ten cases, though case by case the interval includes zero in 6 of the ten for the evening forecast and in 3 for the same-day forecast. The gains are small and these years have been used many times,
so this is a reason to test the change on new days, not a result. For the same-day forecast, part of the gain is not freshness alone: see below.

The [evening forecast](evening_forecast.md) is made at 21:00 for New York City's electricity load in each hour of the next day, the [same-day forecast](today_forecast.md) at 06:00 for the rest of the day. [Range loss, the ten cases and the other terms](all_cases.md#words-used-here) are explained on the page of the first screen.

## Results

Cut in range loss against the forecast as screened, 2025 and January to November 2026, with 95% intervals. E is scored on all hours of the day, S on the hours from 06:00 to 23:00.

| Case | Hours, E | E: evening forecast with the bulletin of 19:00 | Hours, S | S: same-day forecast with the bulletin of 04:00 |
|---|---|---|---|---|
| All hours | 16,765 | 0.7% (0.3 to 1.1) | 12,577 | 1.5% (0.9 to 2.2) |
| 2025 | 8,749 | 0.4% (0.0 to 0.7) | 6,565 | 0.8% (0.2 to 1.4) |
| 2026 | 8,016 | 1.0% (0.3 to 1.7) | 6,012 | 2.3% (1.3 to 3.2) |
| December to February | 3,576 | 0.5% (-0.1 to 1.0) | 2,682 | 0.9% (-0.2 to 2.0) |
| March to May | 4,403 | 0.6% (-0.1 to 1.3) | 3,307 | 1.2% (0.0 to 2.4) |
| June to August | 4,416 | 0.9% (0.3 to 1.7) | 3,312 | 2.4% (1.4 to 3.6) |
| September to November | 4,370 | 0.5% (-0.4 to 1.5) | 3,276 | 0.3% (-0.5 to 0.9) |
| Peak below 7,000 MW | 12,349 | 0.3% (-0.0 to 0.6) | 9,265 | 0.8% (0.2 to 1.3) |
| 7,000 to 8,000 MW | 2,448 | 1.8% (0.4 to 3.2) | 1,836 | 3.2% (1.4 to 5.1) |
| 8,000 to 9,000 MW | 1,200 | 1.0% (-0.0 to 1.9) | 900 | 0.5% (-1.8 to 2.5) |
| 9,000 MW or more | 768 | 0.3% (-0.5 to 1.2) | 576 | 3.1% (0.7 to 5.5) |
| 5% of hours forecast highest | 840 | 0.3% (-0.3 to 1.1) | 632 | 2.8% (0.6 to 4.7) |

- **How fresh.** Of the 2,130 bulletins fetched, half were uploaded within 0.7 hours of their start and 99% within 1.4. 17 came later than two hours and were left out. On the scored days the fresher bulletin counted on 697 of 699 evenings and
  693 of 699 mornings, and was 4.6 and 7.6 hours newer than the one used now.
- **The same-day forecast gains most in summer:** 2.4% (1.4 to 3.6) in June to August. By load level the picture is uneven: 3.2% (1.4 to 5.1) on days of 7,000 to 8,000 MW, 0.5% (-1.8 to 2.5) from 8,000 to 9,000 MW and 3.1% (0.7 to 5.5) from 9,000 MW. There are few days of high load, so these figures are a description, not a test.
- **For the evening forecast the highest loads stay open:** 0.3% (-0.5 to 1.2) on days of 9,000 MW or more.
- **Both together add nothing to S.** Starting the same-day forecast from evening forecast E gives 1.4% (0.8 to 1.9) on the hours from 06:00. The morning's bulletin replaces the evening's news.
- **Against the simple rule made at 06:00,** S is ahead by 6.3% (4.1 to 8.5), up from 4.8% (2.6 to 7.2). On days of 7,000 to 8,000 MW it is 2.0% (-4.8 to 7.8) and in June to August 3.0% (-1.0 to 7.2): not established in either.

*Added on 27 December 2026:* the two changed forecasts are now [candidates to be judged on 2027](fresher_bulletin_2027.md), with fixed weights. The forecasts that run every day are not changed.

*Later on 27 December 2026:* the author decided that the [evening](evening_forecast.md#changed-on-27-december-2026) and the [same-day](today_forecast.md#changed-on-27-december-2026) forecast themselves use the fresher bulletin from their first day that counts. The candidates were withdrawn before any was made or scored.

*Added on 27 December 2026:* the same was then asked of the [forecast of 10:00](fresher_bulletin_ten.md), with the bulletin of 08:00. It did not pass: 0.2% (-0.1 to 0.5) over the bulletin that is six hours old.

## Looked at after the result

An independent check found no use of anything from later, reproduced the figures, and saw the gain vanish when each day was given the bulletin of a week earlier. It raised three points, which `fresher_bulletin.py after` now computes. Run it after the screen, which writes the results file anew.

- **For S, the bulletin is not the only thing that changes.** The bulletin of 04:00 has no value before 08:00 in summer or 10:00 in winter. Its "mean of the day" is therefore a mean over the later hours, which are also the hours being forecast. The plan did not say so. If the earlier hours are taken from the bulletin used now, so
  that the term is the day's mean again, the cut is 1.0% (0.6 to 1.4). If instead the bulletin used now is cut to the later hours, with nothing fresher, it is 0.1% (0.0 to 0.2). So about 1.0 of the
  1.5 points come from freshness with the term as it was, and the rest from using the fresher bulletin only where it speaks. A daily version has to average in exactly this way.
- **The gain is uneven over time.** For S it is 0.9% (0.3 to 1.5) up to 5 May 2026 and 2.7% (1.5 to 3.8) after it. For E it is 0.4% (0.1 to 0.7) and 1.2% (0.3 to 2.2). In that month the bulletins got a new version and new start hours. The later months are also mostly warm ones, so the cause is open.
- **A correction to the plan's first paragraph:** of the one bulletin a day recorded since 2023, 99% were uploaded within 2.0 hours, not 1.9, and 1.0% came later than two hours.

## What this does not show

- **The same years again.** Every screen so far used them, and two questions were asked here. A pass makes a forward test worth its cost and no more.
- **Weights refitted every month.** A forecast that runs every day has fixed weights. That version was not screened.
- **Upload time is not fetch time.** The screen counts a bulletin by the time NOAA's archive gives for its upload. A daily run must also fetch it in time. When the bulletin is late, as 17 of the 2,130 were, or the fetch fails, it falls back to the older one.
- **Nothing about the forecast of 10:00.** Its cut-off and inputs are frozen for the 2027 test.

## The plan

**The question.** The evening and the same-day forecast treat a weather bulletin as known six hours after its start, and look only at the bulletins that start every six hours. That was a guess on the safe side. NOAA starts a bulletin every hour, and its public archive records when each file was uploaded. For the one bulletin a day that this
project has recorded since 2023, half were there within 1.3 hours and 99% within 1.9 hours; under 1% came many hours late. Would the newest bulletin that is two hours old make either forecast better than the one it uses now?

**Why these years once more.** [Earlier screens](same_day.md) said that no other hours or terms would be tried on these years. This tries neither: the hours, the terms and the way they are fitted stay. One input changes, and the reason for it comes from upload times, not from forecast results.

## What is measured

**The fresher bulletin** is the one that starts two hours before the forecast is made: at 19:00 New York time for the evening forecast (00 UTC in winter, 23 UTC in summer) and at 04:00 for the same-day forecast (09 or 08 UTC). It counts only if NOAA's archive shows it uploaded no later than two hours after its start. If it was
uploaded later, or is missing, the forecast uses the bulletin it used before.

- The archive shows the time of a file's last upload. A file that was replaced later looks late and is left out, so the rule errs on the safe side.
- Bulletins are read for Central Park, as before, and are the same product (NBS).

**Two questions, one version each.** Everything but the bulletin is as it was screened: the terms, the ridge penalty, the monthly refit on earlier days.

| | Forecast | Bulletin now | Bulletin tried |
|---|---|---|---|
| E | Evening forecast, made at 21:00 for all hours of the next day | The newest six-hourly one that is six hours old | The one of 19:00 |
| S | Same-day forecast, made at 06:00 for the hours from 06:00 | The newest six-hourly one that is six hours old | The one of 04:00 |

In S the starting point is the evening forecast as screened, and the fresher bulletin is compared with the same older one as now: the bulletin that was six hours old at 21:00 the evening before.

## What counts as better

Range loss, on all hours of the day for E and on the hours from 06:00 to 23:00 for S. Each question gets its own answer. The fresher bulletin is *better in all cases* if its cut against the forecast as screened is above zero in each of the ten cases of the earlier screens (two years, four seasons, four load levels), and the 95% interval
of the cut (weeks resampled) lies above zero over all hours and in June to August.

Also given, deciding nothing:

- how often the fresher bulletin counted, and how much newer it was than the one used now;
- both changes together: the same-day forecast started from evening forecast E, with the bulletin of 04:00 compared with the one E used;
- for S, the cut against the simple rule made at 06:00.

A pass would only say that the change is worth building. Both models are fixed, so a changed one is a new forecast or a candidate for a later version, which is the author's decision. Nothing else is tried: no other age than two hours, no other bulletin product, no new term.

## Reproduce

```powershell
.venv\Scripts\python scripts/fresher_bulletin.py fetch   # the bulletins of 19:00 and 04:00 for 2024 to November 2026, from NOAA's public archive
.venv\Scripts\python scripts/fresher_bulletin.py         # needs what scripts/same_day.py needs
.venv\Scripts\python -m pytest tests/test_fresher_bulletin.py -q
```
