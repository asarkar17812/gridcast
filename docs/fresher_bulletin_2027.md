# Two candidates with a fresher weather bulletin, to be judged on 2027

*Fixed on 27 December 2026, before the first day of 2027. Anything added later is marked with its date. No daily run uses the candidates. The forecast of 10:00, the evening forecast and the same-day forecast, their records and tests stay as they are.*

**What they are.** The [evening forecast](evening_forecast.md) and the [same-day forecast](today_forecast.md), each with a weather bulletin that is two hours old in place of one that is six. They are not made day by day. After 2027 each is made again for every day, from what the daily runs saved and from NOAA's archive, and compared with the
forecast it changes.

**Why.** NOAA uploads a bulletin every hour, nearly always within an hour and a half of its start. On years already seen the fresher bulletin made [both forecasts slightly better](fresher_bulletin.md), by 0.7% and 1.5%, in every season and at every load level. Those years have been used many times. This is the test on new days.

**Why the forecasts themselves are not changed.** Their models were fixed before their records began, and a changed model needs a test of its own. This is that test, without a fourth and a fifth forecast a day.

## The candidates

Each is the forecast it changes, made from the same saved files, with two differences.

1. **The newer bulletin** is the one that starts two hours before the forecast is made: at 19:00 New York time for the evening candidate (00 UTC in winter, 23 UTC in summer) and at 04:00 for the same-day candidate (09 or 08 UTC). It counts only if NOAA's archive shows it uploaded no later than two hours after its start. If it was
   uploaded later or cannot be read, the candidate uses the newer bulletin that the daily run kept for that day. If the run kept none, there is no weather news.
2. **The weights** are fitted in the same way as the forecast's own, with that bulletin, on January 2024 to November 2026:

| Term | Evening forecast | Evening candidate | Same-day forecast | Same-day candidate |
|---|---|---|---|---|
| Newer bulletin warmer, on warm days | 0.215 | 0.241 | 0.051 | 0.193 |
| Newer bulletin warmer, on cold days | -0.183 | -0.229 | -0.109 | -0.238 |
| Newer bulletin more humid, on warm days | 0.146 | 0.178 | 0.050 | 0.143 |
| Newer bulletin cloudier, on warm days | -0.067 | -0.072 | -0.023 | -0.011 |
| Today's load so far | 0.225 | 0.217 | 0.330 | 0.319 |
| The same on warm days | 0.002 | -0.001 | 0.118 | 0.116 |
| The same for the next hours |  |  | 0.203 | 0.201 |
| Late yesterday |  |  | 0.041 | 0.026 |

- **Everything else is the forecast's own:** the forecast it starts from, the older bulletin, the load and the hours of it that count as known, the terms and their limits.
- **One more thing changes for the same-day candidate, and it matters.** The bulletin of 04:00 has no value before 08:00 in summer or 10:00 in winter. The change of the day's mean temperature and wet bulb is taken over the hours that both bulletins cover, so here it is a mean over the later hours of the day. On years already
  seen, 1.0 of the 1.5 points came with the day's mean as before, and the rest with this.
- If this text and the files with the checksums below differ, the files decide.

## How they will be judged

Fixed before the first day of 2027.

1. **When:** once, after the final score of the 2027 test has been saved, so not before 1 March 2028. One interim look may be quoted from 1 May 2027: January to April, labelled interim, deciding nothing.
2. **Which days and hours:** for each candidate, the days and hours of the 51 whole weeks from Monday 4 January to Sunday 26 December 2027 that count for the forecast it changes, scored with the same load. Fewer than 300 such days give "incomplete".
3. **Made again:** for each such day the candidate is made from the files whose checksums the forecast's ledger line names, and from the bulletin in NOAA's archive. A day on which one of those files can no longer be read is left out and named.
4. **Loss:** range loss, the mean pinball loss over the seven levels, summed by week.
5. **One question for each candidate:** is it better than the forecast it changes? With weekly losses $a_w$ (candidate) and $b_w$ (forecast), $d_w=a_w-b_w$, the answer is "yes" if

$$\frac{-\sum d_w}{1.3\sqrt{\tfrac{n}{n-1}\sum (d_w-\bar d)^2}}\ge 2.242$$

   for 51 weeks (the matching value of Student's t for fewer).

6. **What follows.** A yes says that the fresher bulletin belongs in the next version of that forecast. If the estimated gain is zero or less, the candidate is dropped. Anything else is "not shown": it is read once more for 104 weeks to 31 December 2028, on or after 1 March 2029, with the
   [second boundary](v2_2027_rule.md#added-before-the-first-day) of the other comparisons and 300 days of 2028, and dropped if it fails there. Nothing here decides about the two forecasts' own records.
7. **Cases:** the cut is reported for the four seasons and the four load levels. It decides nothing.

| If the true gain is | Evening candidate, first look | by the second | Same-day candidate, first look | by the second |
|---|---|---|---|---|
| nothing | under 1% | under 1% | 1% | 1 to 2% |
| half of what was seen (0.35% and 0.8%) | under 1% | 1% | 11% | 31 to 32% |
| all that was seen (0.7%, and 1.6% on the hours from 07:00) | 8 to 9% | 64 to 66% | 58 to 62% | 96% |

*Simulated from the weeks of 2025 and 2026 in blocks of 4 and 13.* One year will most likely not show the evening candidate's gain, even if it is real. The script that makes the candidates again and applies this rule is added here with its checksum before any figure is quoted.

## What this can and cannot show

- **Two things at once.** Each candidate differs from its forecast by the bulletin and by the weights fitted with it. The test cannot tell them apart.
- **Made afterwards.** That a bulletin was public in time is shown by NOAA's upload time, not by a file this project saved that day. NOAA's archive has kept these bulletins since 2020.
- **A daily run can do worse.** It has to fetch the bulletin in time. Made afterwards, the candidate never meets a failed fetch.
- **The same-day candidate's gain was uneven** on past years: 0.9% up to May 2026 and 2.7% after it, when the bulletins got a new version.

## Files

| File | SHA-256, line endings normalised |
|---|---|
| [`src/gridcast/fresher.py`](../src/gridcast/fresher.py) | `db0c3bf3e010a5aa8a7cdf3083b32375ca54a11059cc28ff0a7e94d342ddfe1a` |
| [`src/gridcast/evening.py`](../src/gridcast/evening.py) | `f9e05744b2695ed9111f96158e447c58152a662743059dfbcd058afad08591c8` |
| [`src/gridcast/today.py`](../src/gridcast/today.py) | `47f0c29cdd107e79722d6376a599fb845d69b18d1406cd5f53969bb76e709654` |
| [`src/gridcast/mild_day.py`](../src/gridcast/mild_day.py) | `9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778` |
| [`src/gridcast/rain_snow_sun.py`](../src/gridcast/rain_snow_sun.py) | `97d6e35b5e87990e5feaf0c010dd0cc8555390be8c62538419376c60021df2e8` |

`fresher.py` holds the two candidates. The other four are the models it builds on, fixed on their own pages. A changed candidate gets a new name.

```powershell
.venv\Scripts\python scripts/fresher_bulletin.py fit      # where the weights come from; needs what scripts/same_day.py needs
.venv\Scripts\python -m pytest tests/test_fresher.py -q
```
