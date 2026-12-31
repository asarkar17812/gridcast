# A fresher weather bulletin at 10:00

*Study of 27 December 2026. [The plan](#the-plan) was committed before anything was computed and is unchanged. Exploratory: 2025 and January to November 2026 had been looked at many times. No running forecast and no [2027 test](../forecasts/README.md) was touched. Shortened and given a figure on 31 December 2026; no result was changed.*

**It did not pass, and nothing is built.** A bulletin from 08:00 made the forecast of 10:00 only 0.2% better than one that is six hours old, which could be chance. In June to August the lead over the frozen forecast is not established either.

<img src="images/fresher_bulletin_ten.svg" width="820" alt="Chart. At 10:00 a fresher bulletin adds little. How much lower the range loss of the forecast of 10:00 was, 2025 to November 2026. These years had been seen many times. In brackets: 95% intervals. Against the frozen forecast: Bulletin of 08:00, all hours: 2.7% (1.4 to 4.1). Bulletin of 08:00, June to August, here it fails: 0.6% (−0.5 to 2.0). No newer bulletin, all hours, other corrections alone: 2.2% (1.2 to 3.5). What freshness adds: Bulletin of 08:00, all hours, against one six hours old: 0.2% (−0.1 to 0.5).">

The forecast of 10:00 is Gridcast's [main forecast](load_model.md) of New York City's electricity load for each hour of the next day. *Range loss*, the *ten cases* and other words are explained [here](words.md).

## Results

Cut in range loss on all hours of the next day, 2025 and January to November 2026, with 95% intervals. F and A are measured against the frozen forecast of 10:00, as the rule says. The last column is F against A: what the fresher bulletin adds.

| Case | Hours | F: with the bulletin of 08:00 | A: with the bulletin six hours old | F against A |
|---|---|---|---|---|
| All hours | 16,765 | 2.7% (1.4 to 4.1) | 2.5% (1.4 to 3.9) | 0.2% (-0.1 to 0.5) |
| 2025 | 8,749 | 2.2% (1.1 to 3.4) | 2.0% (1.0 to 3.2) | 0.2% (-0.1 to 0.5) |
| 2026 | 8,016 | 3.2% (0.7 to 5.7) | 3.0% (0.9 to 5.3) | 0.2% (-0.4 to 0.7) |
| December to February | 3,576 | 8.9% (5.0 to 12.9) | 8.8% (5.0 to 12.7) | 0.1% (-0.2 to 0.4) |
| March to May | 4,403 | 2.2% (-1.3 to 5.2) | 1.8% (-1.1 to 4.6) | 0.4% (-0.3 to 1.2) |
| June to August | 4,416 | 0.6% (-0.5 to 2.0) | 0.4% (-0.4 to 1.4) | 0.2% (-0.3 to 0.7) |
| September to November | 4,370 | 2.1% (-0.6 to 4.4) | 2.2% (0.1 to 3.9) | -0.1% (-0.9 to 0.8) |
| Peak below 7,000 MW | 12,349 | 2.8% (1.0 to 4.7) | 2.7% (1.0 to 4.5) | 0.1% (-0.2 to 0.4) |
| 7,000 to 8,000 MW | 2,448 | 5.1% (1.4 to 8.6) | 4.7% (1.8 to 7.6) | 0.5% (-0.7 to 1.6) |
| 8,000 to 9,000 MW | 1,200 | 0.3% (-0.5 to 1.1) | 0.8% (0.3 to 1.5) | -0.5% (-1.3 to 0.2) |
| 9,000 MW or more | 768 | 0.4% (-0.9 to 1.6) | -0.2% (-0.9 to 0.6) | 0.6% (-0.5 to 1.9) |
| 5% of hours forecast highest | 840 | 0.1% (-1.0 to 1.1) | -0.1% (-0.8 to 0.6) | 0.3% (-0.6 to 1.1) |

- **Where it fails.** F is ahead in each of the ten cases, but the rule also asks for an interval above zero in June to August.
- **Most of F's lead is not the bulletin's.** The starting point, without any news, is 2.2% (1.2 to 3.5) better than the frozen forecast. F is 0.5% (0.0 to 1.0) better than the starting point, and A was 0.3% better.
- **How fresh.** The bulletin of 08:00 counted on 693 of 699 days and was 5.7 hours newer than A's. The bulletin behind the forecast of 10:00 is 13.7 hours old when that forecast is made. Of the 1,065 bulletins fetched, half were uploaded within 1.1 hours and 99% within 1.8; 9 came later than two hours and were left out.
- **Compared with the later forecasts.** A bulletin 7.6 hours newer gave the [same-day forecast](fresher_bulletin.md) 1.5%. That forecast looks at most 18 hours ahead, this one 14 to 38, where a few hours of freshness matter less. That is a reading of the two results, not something measured.

No other version was tried.

## Reproduce

```powershell
.venv\Scripts\python scripts/fresher_bulletin.py fetch-ten   # the bulletins of 08:00 for 2024 to November 2026, from NOAA's public archive
.venv\Scripts\python scripts/fresher_bulletin.py ten         # needs what scripts/all_cases.py needs
.venv\Scripts\python -m pytest tests/test_fresher_bulletin.py -q
```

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
