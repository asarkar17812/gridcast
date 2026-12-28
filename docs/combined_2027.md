# Gridcast's forecast of record for 2027

*Fixed on 28 December 2026, before the first day that counts. Anything added later is marked with its date. The model frozen on 24 December, its three forecasts, their records and the pages that describe them stay as they are.*

**What it is.** From 1 January 2027 a new forecast takes the place of the frozen model's at 10:00, 21:00 and 06:00. This goes by the day that is forecast: the forecasts of 10:00 and 21:00 for 1 January are made on 31 December and are the first that count. In files and rules the new one is called **combined**, and the model of 24 December 2026 is called **frozen**. The frozen model is still run and recorded every day. If a combined forecast is not there in time, the frozen one of the same hour stands in.

**Why.** On 28 December 2026 the author asked for everything learned so far to go into the forecasts before the test begins, and chose that the improved model takes the official place if it passes its checks. It [passed them](together.md) on years that have been looked at many times. Whether it is better on new days is not known. That is what 2027 is for, and why the frozen model goes on beside it.

## The model

For each hour, all seven levels $q$ move together. $w$ is the width of the hour's 90% range, so $\tfrac{w}{4}$ is a quarter of it.

| Made at | For | Forecast |
|---|---|---|
| 10:00 | tomorrow | $q_{10} = s + \tfrac{w}{4}\,(m + r)$ |
| 21:00 | tomorrow | $q_{21} = q_{10} + \tfrac{w}{4}\,(n + g)$ |
| 06:00 | today, from 06:00 on | $q_{06} = q_{21} + \tfrac{w}{4}\,u$ |

**$s$, the start,** is the [mix](mix_2027.md#the-mix): the plain mean, level by level, of three forecasts that are made in different ways.

| Method | In a sentence | Sees NYISO's forecast? |
|---|---|---|
| Weather-driven | One of the frozen model's three parts: it forecasts the load from weather, calendar and the latest load, and moves NYISO's forecast, corrected for its recent misses, part of the way there | Yes |
| Neural network | 20 small networks, averaged, learn for all 24 hours at once what NYISO's forecast still misses after a correction for its recent misses | Yes |
| Pretrained time series | Chronos-3 mini, a free model by Amazon, continues the load of the last 22 months, given the weather and days off | No |

On two kinds of day $s$ is the mean of the first two only, because the third [cannot read them](together.md#results-days-that-the-pretrained-model-cannot-read):

- New Year's Day, 4 July, Thanksgiving and Christmas, and the Friday or Monday on which one that falls on a weekend is observed.
- Days on which the National Weather Service bulletin is missing for an hour or more.

**The other letters** are sums of terms, each held within 3 either way. A term that cannot be worked out counts as nothing unusual.

| | What it is | Terms and their definitions | Limit | Weights here |
|---|---|---|---|---|
| $m$ | Mild days: 0 from June to August, and on days for which NYISO forecasts a peak of 8,000 MW or more, or none | [five](mild_day_2027.md#the-correction) | 1 | change since two days before -0.148, since the day before -0.004, wind 0.193, cloud 0.096, difference between stations -0.081 |
| $r$ | Rain, snow and sun | [five](evening_forecast.md#the-model) | 1 | rain on cold days 0.135, on warm days -0.047, snow 0.089, sun on cold days -0.208, on warm days 0.149 |
| $n$ | Weather news since 10:00 | [four](evening_forecast.md#the-model) | 1 | warmer on warm days 0.205, on cold days -0.195, more humid 0.189, cloudier -0.046 |
| $g$ | Load up to the hour of 19:00 | [one gain for each known hour](evening_forecast.md#the-model), and for the means of the five days before | 3 | in the file |
| $u$ | The night's load and newer weather | [eight](today_forecast.md#the-model) | 2 | today so far 0.242, for the next hours 0.192, on warm days 0.122, late yesterday -0.014, warmer on warm days 0.182, on cold days -0.189, more humid 0.139, cloudier 0.006 |

- **The definitions behind the links hold here with three differences.** A miss is measured against the combined forecast. The weights and the figures in words there are the frozen model's. And the bulletins and the load are the ones that the frozen model's run of the same hour used, so what that run lacked is lacking here.
- **No term is new.** They are the ones of the frozen model's evening and same-day forecasts. Their weights were learnt again, once, on the misses of this forecast from January 2024 to November 2026 and, for $g$, also on 2011 to 2019. They stay as they are during the test.
- **What is fitted during the year:** the weather-driven part once a month, as in the frozen model, and the network every morning on the same table, with fixed seeds. The pretrained model is never fitted.
- **What it can know** is what the frozen model's forecast of the same hour knows, whenever the run takes place: information stops at 10:00, 21:00 and 06:00. It reads the files that the other runs have kept and downloads nothing. [The table in the rules](../forecasts/README.md#what-each-forecast-could-know) holds for it too.
- **The range** is the mean of the methods' ranges, moved with the middle. It is not made narrower, although a narrower one [passed the rule for 21:00 and 06:00](together.md#a-factor-that-passed-and-is-left-out).
- **The misses of the last days** are those of the combined forecasts, whether or not they were the ones of record. For a day without a saved one, in the first week or later, the frozen model's forecast of the same hour is taken, and the ledger line names it.
- If this text and the files listed below differ, the files decide.

## The record

[`combined_run.py`](../src/gridcast/combined_run.py) makes the three forecasts and keeps them under `data/combined`. From everything else it only reads, so trouble here cannot reach the frozen model's forecasts, which are saved before.

- **Saved once,** and never changed. A file found damaged while its forecast is still due is made again, with a line of its own, and the damaged one is kept. The ledger has one line for each forecast: when it was made, its checksum, the checksums of every file it was made from, what was missing, and the checksums of the code. Each line holds the checksum of the line before.
- **Any forecast can be made again** from its ledger line and the files that line names, by `combined_forecast.py --again`.
- **The ledger is public** on the branch [`combined-record`](https://github.com/asarkar17812/gridcast/tree/combined-record), and GitHub's time of each upload shows when a line became public. The checksum of the newest line is also [time-stamped](../forecasts/README.md#a-second-clock). The stamps decide nothing. Their own count asks for more than this rule at 06:00: a stamp before 07:00, the first hour that is scored if the forecast is saved soon after 06:00, where the rule asks for GitHub before 10:00.
- **Its seven levels are published** once a forecast is saved, rounded to 0.1 MW, on the branch `public-forecast-combined`. The frozen model's stay on `public-forecast`.
- Forecasts for days in December 2026 are practice.

## The forecast of record

The same rule holds for 10:00, 21:00 and 06:00, each by itself. [`of_record.py`](../src/gridcast/of_record.py) applies it, for the daily score as for the final one.

1. **Which days count does not change.** That follows from the frozen model's files, as [the rules](../forecasts/README.md#the-2027-test-rules-fixed-on-24-december-2026-benchmark-raised-and-rules-completed-on-25-december-2026) and the pages of the two later forecasts say. The choice between the two forecasts can neither add a day nor drop one. If the frozen model's line of 10:00 came too late, the day does not count, even if the combined one was in time.
2. **The combined forecast is the one of record** if its ledger line was on GitHub in time, by GitHub's clock, and its file is the one that line names, with every hour and level, made by the files fixed below. In time means before the day begins for 10:00 and 21:00, and before 10:00 on the day for 06:00. The ledger line after it must still fit it. The mix's files are checked when the forecast is made. The package versions are recorded and decide nothing.
3. **Otherwise the frozen model's forecast of the same hour is,** and the reason is kept. Such days stay in every comparison. A file that is lost or damaged later may be put back from the second copy, because its checksum decides. Before the final score is made, every file whose line was in time is looked for.
4. **Nothing is guessed.** If the answer hangs on GitHub's list and that cannot be read in full, or if the list shows a line that is missing here, the answer is "not known yet". For the final score this holds for 30 days ([below](#how-it-is-judged)).

**At 06:00 an hour counts only if it began after the forecast of record was saved,** as before. So a combined forecast saved at 09:30 counts from 10:00, although the frozen one of 06:10 would have counted from 07:00.

## How it is judged

Fixed before the first day that counts. The loss, the periods, the hours left out, the load files, the arithmetic, the 300 days and the dates are those of the rules named here. What is new is only which forecast is judged.

| Made at | Question | Opponent | Rules |
|---|---|---|---|
| 10:00 | The main question of the 2027 test | The stronger simple rule | [The 2027 test](../forecasts/README.md#how-the-main-question-is-tested), 1 January to 31 December |
| 21:00 | A. Is the later forecast better? | The forecast of record of 10:00 | [Evening forecast](evening_forecast.md#how-it-will-be-judged), 51 weeks |
| 21:00 | B. Is it better than a rule made at the same hour? | The simple rule of 21:00 | the same |
| 06:00 | A. Is the later forecast better? | The forecast of record of 21:00 | [Same-day forecast](today_forecast.md#how-it-will-be-judged), 51 weeks |
| 06:00 | B. Is it better than a rule made at the same hour? | The simple rule of 06:00 | the same |

- **What follows from the answers** is what those rules say. If A holds, the later forecast stays. If its estimated gain is zero or less, it is dropped. B is reported.
- **When:** once, on or after 1 March 2028, after the final score of the frozen model has been saved. One interim look at January to April may be quoted from 1 May 2027. It decides nothing. If A is left open at 21:00 or 06:00, it is read once more on or after 1 March 2029, as those pages say. Until then the combined forecast and the mix it starts from are made and recorded unchanged, whatever the mix's own test says.
- **Reported beside it, deciding nothing:**
  - the same questions for the frozen model's three forecasts, on all days, by the scripts and rules written for them;
  - the combined forecast against the frozen one of the same hour, on the days on which the combined one is of record, with the four seasons and the four levels of peak load;
  - how often the frozen forecast stood in, by month and with the reasons;
  - at 06:00, the cut on the hours that began after the line of the forecast of record was public;
  - days on which the [daily score](../forecasts/README.md#the-daily-score) had taken the other forecast.
- **The other tests go on as written:** the filter, [the mix by itself](mix_2027.md#the-test), [one model instead of three](v2_2027_rule.md) and [the correction for mild days](mild_day_2027.md). All compare with the frozen model, and none of them changes this forecast during 2027.

[`compare_combined.py`](../scripts/compare_combined.py) applies this rule. It reads the forecasts as they were saved and never makes one again. It may be repaired until it is used, with a note and the date here. For 30 days no result is written while GitHub's lists cannot be read or show a line that is missing here. After that the lists saved with the record decide, and a day they cannot settle has the frozen model's forecast. If files of combined forecasts are lost, the script lists them and stops before it computes a loss. It goes on without them only when told to.

## What to expect

On 16 January 2025 to November 2026, with every weight learnt from earlier months only. These years chose the parts, so this **confirms nothing**.

| Question | Range loss, MW | Cut | Mean error, MW | The frozen model's cut |
|---|---|---|---|---|
| 10:00, against the simple rule | 34.6 → 29.5 | 14.7% (11.9 to 17.6) | 116 → 101 | 6.4% (4.7 to 8.1) |
| 21:00, A, against 10:00 | 29.5 → 26.8 | 9.2% (6.9 to 11.4) | 101 → 90 | |
| 21:00, B, against the simple rule of 21:00 | 33.6 → 26.8 | 20.2% (17.0 to 23.2) | 113 → 90 | 14.1% (11.2 to 17.0) |
| 06:00, A, against 21:00 | 30.4 → 28.5 | 6.2% (4.4 to 8.0) | 103 → 94 | |
| 06:00, B, against the simple rule of 06:00 | 32.5 → 28.5 | 12.5% (9.4 to 15.5) | 106 → 94 | 7.4% (4.9 to 9.9) |

*The rows of 06:00 are for the hours from 07:00, which are the ones scored. On days of 8,000 MW or more no gain is established there for question A: 3.5% (-1.6 to 7.9) up to 9,000 MW and 4.9% (-2.5 to 12.7) above.*

**Against the frozen model's forecast of the same hour** the cuts were 8.9% (6.7 to 11.1) at 10:00, 7.1% (5.2 to 9.0) at 21:00 and 5.4% (3.2 to 7.5) at 06:00. At 06:00 no gain is established in 2025 by itself: 1.2% (-1.3 to 3.6). The rule for the four holidays was found on some of these days. Without it the cuts were 8.1, 6.6 and 4.8% ([all of it](together.md#results)).

**Less is likely in 2027,** because the parts were picked on these years. An independent reviewer put the likely gain over the frozen model at about 5% at 10:00, 4 to 5% at 21:00 and 3 to 5% at 06:00, and thought no gain at all at 06:00 possible. That is a judgment and not a calculation.

| Chance of a "yes" if the true gain is | 10:00 | 21:00, A | 21:00, B | 06:00, A | 06:00, B |
|---|---|---|---|---|---|
| nothing | 3 to 7% | under 1% | under 1% | under 1% | under 1% |
| half of what was seen | 93 to 97% | 33% | 89 to 91% | 23 to 24% | 44 to 46% |
| all that was seen | 100% | 98% | 100% | 96 to 97% | 100% |

*First look only. Simulated from whole weeks of 2025 and 2026, drawn in blocks of 4 and 13. The main question asks for two intervals above zero. If the gains of neighboring weeks go together, that lets through more than the 2.5% its interval promises, because it draws single weeks.*

## What this can and cannot show

- **It is a new model four days before the test.** The frozen one was fixed earlier and has more days of practice. Running both shows at the end whether the change helped.
- **A "yes" to the main question is about the forecast of record,** stand-ins included, and not about any one method in it.
- **It leans on more parts.** On a morning when the network or the pretrained model cannot run there is no mix, and the frozen model stands in for all three hours. Without a combined forecast of 21:00 there is none of 06:00.
- **It has seen few live days.** The past years used NYISO's later load values. First-published ones can differ.
- **On the hours forecast highest** the one of 10:00 was better than the frozen model on past years, by 9.9% (5.3 to 13.3) on the highest 5% of hours in 2025 and 2026, but 5.0% (-0.9 to 10.3) in 2016 to 2019, where no gain is established.

## Files

The files that make a combined forecast are listed with their checksums in [`forecasts/combined_files.json`](../forecasts/combined_files.json): [`combined.py`](../src/gridcast/combined.py), which has the formulas, [`combined.json`](../src/gridcast/combined.json), which has every number, the six files of the frozen model's later forecasts whose terms they use, and the mix's two programs and pretrained model. A forecast made by others does not count as combined.

- **They stay as they are** from 31 December 2026 at 09:30, when the first forecast that counts is made. Only `combined.py` and `combined.json` may be repaired, and only if they fail. The new list then keeps their old checksums under "earlier", so that days already made go on counting, and the repair is noted here with its date. The other files belong to the frozen model's later forecasts and to the mix, whose pages allow no change. Weights, terms, limits and methods do not change.
- **The programs around them may be repaired** (`combined_run.py`, `of_record.py`, `combined_forecast.py`, `compare_combined.py`), if every saved forecast can still be made again. Their checksums are in the [list of rules](../forecasts/README.md#the-rules-as-they-stood).

```
python scripts/combined_forecast.py --copy-to FOLDER --upload-ledger   # whatever is due, safe to run at any time
python scripts/combined_forecast.py --try 2026-12-29                   # shows a day's forecasts and saves nothing
python scripts/combined_forecast.py --again                            # makes every saved forecast again
python scripts/compare_combined.py --interim                           # from 1 May 2027; --score from 1 March 2028
python -m pytest tests/test_combined.py tests/test_compare_combined.py -q
```

It runs in the frozen model's environment, needs no other package, and takes a few seconds. It belongs after each run of the mix, of the evening forecast and of the same-day forecast, with some later tries before midnight.
