# Two candidates with a fresher weather bulletin, to be judged on 2027

*Fixed on 27 December 2026, before the first day of 2027. Anything added later is marked with its date. No daily run uses the candidates. The forecast of 10:00, the evening forecast and the same-day forecast, their records and tests stay as they are.*

**What they are.** The [evening forecast](evening_forecast.md) and the [same-day forecast](today_forecast.md), each with a weather bulletin that is two hours old in place of one that is six. They are not made day by day. After 2027 each is made again for every day, from what the daily runs saved and from NOAA's archive, and compared with the
forecast it changes.

**Why.** NOAA uploads a bulletin every hour, nearly always within an hour and a half of its start. On years already seen the fresher bulletin made [both forecasts slightly better](fresher_bulletin.md), by 0.7% and 1.5%. Each was ahead in every season and at every load level, though in six of those ten cases for the evening forecast and
in three for the same-day forecast the interval includes zero. Those years have been used many times. This is the test on new days.

**Why the forecasts themselves are not changed.** Their models were fixed before their records began, and a changed model needs a test of its own. This is that test, without a fourth and a fifth forecast a day.

## The candidates

Each is the forecast it changes, made from the same saved files, with two differences.

1. **The newer bulletin** is the one that starts two hours before the forecast is made: at 19:00 New York time for the evening candidate (00 UTC in winter, 23 UTC in summer) and at 04:00 for the same-day candidate (09 or 08 UTC). It counts only if it was uploaded no later than two hours after its start.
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

Everything else is the forecast's own: the forecast it starts from, the load and the hours of it that count as known, the terms and their limits. If this text and the files with the checksums below differ, the files decide.

## How a candidate is made again

For a day D, from the files whose checksums the ledgers name. A copy counts only if its checksum is the one named.

| | Evening candidate, as at 21:00 on the day before D | Same-day candidate, as at 06:00 on D |
|---|---|---|
| Starts from | The forecast of 10:00 for D and its inputs, named in the evening forecast's line | The evening forecast for D and the inputs of 10:00, named in the same-day forecast's line |
| Load | The load file named in the evening forecast's line, and the forecast of 10:00 for the day before D, named in the daily forecast's ledger | The two load files and yesterday's evening forecast, named in the same-day forecast's line |
| Older bulletin | The bulletin behind the forecast of 10:00, named in the evening forecast's line | The bulletin that starts at the newest of 00, 06, 12 and 18 UTC that is six hours old at 21:00 on the day before D: the copy the same-day forecast's line names, or else the copy the evening forecast's line for D names as its newer bulletin, if that is this bulletin |
| Newer bulletin | The bulletin of 19:00 if it counts. Else the newer bulletin named in the evening forecast's line | The bulletin of 04:00 if it counts. Else the newer bulletin named in the same-day forecast's line |

- **What the daily run lacked stays missing.** A line that names no load file means no news from the load. Without an older bulletin there is no weather news, and for the evening candidate no rain, snow and sun either, as in the forecast. If neither newer bulletin is there, there is no weather news.
- **When a bulletin counts.** Its text and its upload time are taken together: both as [`fresher_bulletin.py keep`](../scripts/fresher_bulletin.py) first saved them, or else both as NOAA's archive gives them when the candidates are made. `keep` is run from time to time during 2027. It saves bulletins and upload times, and makes and
  scores nothing. A bulletin that neither holds, or that was uploaded too late, does not count. If the archive cannot be asked for a bulletin that was not saved, nothing is made.
- **For the same-day candidate one more thing changes, and it matters.** The bulletin of 04:00 has no value before 08:00 in summer or 10:00 in winter. The change of the day's mean temperature and wet bulb is taken over the hours that both bulletins cover, so here it is a mean over the later hours of the day. On years already
  seen, 1.0 of the 1.5 points came with the day's mean as before, and the rest with this.

## How they will be judged

Fixed before the first day of 2027.

1. **When:** once, after the final score of the 2027 test has been saved, so not before 1 March 2028. One interim look may be quoted from 1 May 2027: January to April, labelled interim, deciding nothing. Until then no candidate is made or scored for any day from December 2026 on, except for January to April 2027 at the interim look. Days of 2028 are not made or scored before 1 March 2029.
2. **Which days and hours:** for each candidate, the days and hours of the 51 whole weeks from Monday 4 January to Sunday 26 December 2027 that count for the forecast it changes, scored with the same load.
3. **Left out, and named:** a day on which a file that the candidate needs can no longer be read. A lost newer bulletin of the daily run does not matter on a day on which the fresher one counts.
4. **Enough days:** at least 300 days after those are left out, and at least 270 on which the fresher bulletin counts. Otherwise the answer is "incomplete".
5. **Loss:** range loss, the mean pinball loss over the seven levels, summed by week.
6. **One question for each candidate:** is it better than the forecast it changes? With weekly losses $a_w$ (candidate) and $b_w$ (forecast), $d_w=a_w-b_w$, the answer is "yes" if

$$\frac{-\sum d_w}{1.3\sqrt{\tfrac{n}{n-1}\sum (d_w-\bar d)^2}}\ge 2.242$$

   for 51 weeks (the matching value of Student's t for fewer).

7. **What follows.** A yes says that the fresher bulletin belongs in the next version of that forecast. If the estimated gain is zero or less, the candidate is dropped. Anything else is "not shown": it is read once more for 104 weeks to 31 December 2028, on or after 1 March 2029, with the
   [second boundary](v2_2027_rule.md#added-before-the-first-day) of the other comparisons, 300 days of 2028 and 270 with the fresher bulletin, and dropped if it fails there. If the forecast it changes is dropped or stops before December 2028, there is no second look and the answer stays "not shown". Nothing here decides
   about the two forecasts' own records.
8. **Reported, deciding nothing:** the cut for the four seasons and the four load levels, and the cut without the days on which the daily run had no newer bulletin of its own.

| If the true gain is | Evening candidate, first look | by the second | Same-day candidate, first look | by the second |
|---|---|---|---|---|
| nothing | under 1% | under 1% | 1 to 2% | 1 to 4% |
| half of what was seen (0.35% and 0.8%) | under 1% | 1 to 3% | 9 to 12% | 27 to 32% |
| all that was seen (0.7%, and 1.6% on the hours from 07:00) | 8 to 10% | 64 to 71% | 58 to 62% | 96% |

*Simulated from the weeks of 2025 and 2026 in blocks of 4 and 13, by two separate programs.* One year will most likely not show the evening candidate's gain, even if it is real.

*Added on 27 December 2026, before the first day of 2027:* [`compare_fresher.py`](../scripts/compare_fresher.py) makes the candidates again and applies this rule, SHA-256 `bc641373ead45578be78a3de58d98545cba17445370304a1ce0fd07a85be6368` (line endings normalised). It may be repaired until it is used, with a note and the date here.
Its `--check` can be run at any time: it makes the evening and the same-day forecast again from the saved files, with their own bulletins and weights, and says how far they are from the saved forecasts. It makes no candidate and scores nothing. What the text above leaves to the script:

- **Which days and hours count** is decided as for the forecast the candidate changes, by [`compare_evening.py`](../scripts/compare_evening.py) and [`compare_today.py`](../scripts/compare_today.py). For the same-day candidate these are the hours that began after the same-day forecast was saved.
- **The 300 and the 270 days** are days with at least one scored hour.
- **A ledger line that does not name what the forecast started from** cannot be made again. Its day is left out and named, like a day with a lost file. So is a day on which the forecast, made again with its own bulletin and weights, is not the saved one.
- **NOAA's archive is asked** only for a bulletin that was not saved. Only a plain "not found" means that it does not hold one. Any other answer, or none, stops the script, and nothing is written. A bulletin whose text cannot be read does not count.
- **The files below are checked.** If one of them is not the file named, nothing is made.
- **GitHub's lists:** while the lists of uploads cannot be read, no result is written. After 30 days the lists saved on this computer decide, as for the 2027 test.
- **The second look** reads only a candidate that the first look left open. Its forecast counts as dropped if that forecast's own result says so, and as stopped if it has no day in December 2028. Without that result the script stops.
- **Cases:** the load levels are taken from NYISO's forecast peak in the saved file of 10:00.

## What this can and cannot show

- **Two things at once.** Each candidate differs from its forecast by the bulletin and by the weights fitted with it. The test cannot tell them apart.
- **Made afterwards.** That a bulletin was public in time is shown by an upload time on record, not by a forecast made that day. NOAA's archive held every one of the 2,130 bulletins asked for from 2024 to 2026.
- **A daily run can do worse.** It has to fetch the bulletin in time. Made afterwards, the candidate never meets a failed fetch.
- **The same-day candidate's gain was uneven** on past years: 0.9% up to May 2026 and 2.7% after it, when the bulletins got a new version.

## Files

| File | SHA-256, line endings normalised |
|---|---|
| [`src/gridcast/fresher.py`](../src/gridcast/fresher.py) | `b0e4faf3fc389d50321106c233c9bb37d9d6333f5b695e0012ea0942e50e3b03` |
| [`src/gridcast/evening.py`](../src/gridcast/evening.py) | `f9e05744b2695ed9111f96158e447c58152a662743059dfbcd058afad08591c8` |
| [`src/gridcast/today.py`](../src/gridcast/today.py) | `47f0c29cdd107e79722d6376a599fb845d69b18d1406cd5f53969bb76e709654` |
| [`src/gridcast/mild_day.py`](../src/gridcast/mild_day.py) | `9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778` |
| [`src/gridcast/rain_snow_sun.py`](../src/gridcast/rain_snow_sun.py) | `97d6e35b5e87990e5feaf0c010dd0cc8555390be8c62538419376c60021df2e8` |
| [`src/gridcast/load_inputs.py`](../src/gridcast/load_inputs.py) | `21e8f911c5c1136418f05075b869506cb6092c753c039d23fad8f4fe6cd3b05d` |
| [`src/gridcast/timeutil.py`](../src/gridcast/timeutil.py) | `28dddc6752e6e4bb25814ed8b6f627772b90b8a9f3af8f9c76e1052bb558087e` |
| [`src/gridcast/ingestion/bulletin.py`](../src/gridcast/ingestion/bulletin.py) | `5c5dc0cfc04d64fb8fcaa1f9ee0899b7f123adf818a7ba5032835c9a89fbccee` |
| [`src/gridcast/ingestion/weather.py`](../src/gridcast/ingestion/weather.py) | `e09920a8814be0222245e1b6d256faea74ff3f4408aeff920f0d0097387b0aec` |

`fresher.py` holds the two candidates. The others are the code they are made with: the models they build on, fixed on their own pages, and the readers of bulletins, weather and time. Anything not named here is taken from the commit of this repository in which this page first appears. A changed candidate gets a new name.

```powershell
.venv\Scripts\python scripts/fresher_bulletin.py fit      # where the weights come from; needs what scripts/same_day.py needs
.venv\Scripts\python scripts/fresher_bulletin.py keep     # saves the bulletins since December 2026 with their upload times
.venv\Scripts\python scripts/compare_fresher.py --check     # are the forecasts made again the saved ones? --interim from 1 May 2027, --score from 1 March 2028
.venv\Scripts\python -m pytest tests/test_fresher.py tests/test_compare_fresher.py -q
```
