# What is under test in 2027

*Written on 27 December 2026, before the test. It gathers in one place what other pages fix, and changes none of them. If this page and a page it points to differ, that page decides.*

*Changed on 28 December 2026, before the test, by the author's decision:* a [new forecast](#the-forecast-of-record) takes the place of the frozen model's at all three hours. What this page says of the three forecasts below stays true. They are the frozen model's, are still recorded every day, and stand in when the new one is not there in time.

**In short:** 2027 records [the forecast of record](#the-forecast-of-record) and the frozen model's, each at 10:00, 21:00 and 06:00, a [forecast made at noon](#the-noon-forecast), and a [candidate](#a-candidate-recorded-beside-them) beside them. For each, the model is fixed and named by checksum, every saved forecast names the files it was made with, and the rules it is judged by are public and dated. All of it, code, numbers, package versions and rules, is one commit of this repository, marked with the tag `test-2027`.

## The forecast of record

*Added on 28 December 2026.* The [combined forecast](combined_2027.md) is made at 10:00, 21:00 and 06:00, after the frozen model's of the same hour.

- **Fixed:** the files listed with their checksums in [`combined_files.json`](../forecasts/combined_files.json), and for good from 31 December 2026 at 09:30, when the first forecast that counts is made. What a repair may touch is [on its page](combined_2027.md#files). All its own numbers are in `combined.json`. The weather-driven part and the network are fitted again during the year, as in the frozen model and in the mix.
- **Packages:** those of the frozen model for the forecast itself, and those of the [mix](mix_2027.md#files) for the mix it starts from. Each line records the versions, and they do not decide whether it counts.
- **What it may know:** what the frozen model's forecast of the same hour may know.
- **Record:** the branch `combined-record`. Each line names the checksums of the model files and of every file it was made from. Its own levels are on the branch `public-forecast-combined`.
- **Judged by** [the rule on its page](combined_2027.md#how-it-is-judged). For 10:00 that is the main question of the [2027 test](../forecasts/README.md#the-forecast-of-record). When a frozen forecast stands in is [fixed there too](combined_2027.md#the-forecast-of-record).

## The three forecasts

| | Forecast of 10:00 | Evening forecast | Same-day forecast |
|---|---|---|---|
| **What it is** | Tomorrow's load, made at 10:00. The subject of the [2027 test](../forecasts/README.md) | Tomorrow's load, made at 21:00 | Today's load from 06:00 on, made at 06:00 |
| **Fixed since** | 24 December 2026 | 27 December 2026, and for good from 1 January 2027 | 27 December 2026, and for good from 1 January 2027 |
| **Model files** | Seven for the model, five for the filter and two that decide which hour is which, with their checksums in [`frozen.json`](../forecasts/frozen.json) | Five, with their checksums [on its page](evening_forecast.md#files) | Two, with their checksums [on its page](today_forecast.md#files) |
| **Fitted numbers** | None are kept. The three parts are fitted again each month on earlier days only, from a table whose checksum is in the ledger line. The filter's parameters are a frozen file | All in the files: 24 rows of gains and three sets of weights. Nothing is fitted when a forecast is made | All in the file: eight weights |
| **Packages** | Python 3.10.11, numpy 2.2.6, pandas 2.3.3, scipy 1.15.3 and lightgbm 4.7.0. A day made with others does not count | The same environment. Each line records the versions, and they do not decide whether a day counts | As for the evening forecast |
| **What it may know** | Nothing after 10:00 the day before | Load up to the hour that starts at 19:00, and the weather bulletin of 19:00 | Load up to the hour that starts at 04:00, and the weather bulletin of 04:00 |
| **Each saved forecast names** | The checksums of the model code, the timing code, the package list, the download code, its inputs and its training table | The checksums of the five model files, the run program, the forecasts of 10:00, the load files and the bulletins it used | The checksums of the two model files, the run program, the evening forecasts, the load files and the bulletins it used |
| **Judged by** | [The 2027 test](../forecasts/README.md) | [Its own rule](evening_forecast.md#how-it-will-be-judged) | [Its own rule](today_forecast.md#how-it-will-be-judged) |
| **Its own levels, public** | On the branch [`public-forecast`](https://github.com/asarkar17812/gridcast/tree/public-forecast), `.10.json` | The same branch, `.21.json` | The same branch, `.06.json` |
| **Record** | `forecasts/ledger.jsonl` on the main branch | The branch [`evening-record`](https://github.com/asarkar17812/gridcast/tree/evening-record) | The branch [`today-record`](https://github.com/asarkar17812/gridcast/tree/today-record) |

- **A changed model does not count.** A forecast whose ledger line names other model files is left out. A changed model gets a new name and starts its own record.
- **What each could know, side by side,** and which comparisons are at equal information, is [in the test's rules](../forecasts/README.md#what-each-forecast-could-know).
- **Three more questions are asked of the forecast of 10:00,** each with its own fixed rule. Two are answered after the year from the same saved files: [one model instead of three](v2_2027_rule.md) and [a correction for mild days](mild_day_2027.md). The third is a [mix with two other methods](mix_2027.md), which a program of its own
  records every morning. None of them can change the answer of the main test.

## The noon forecast

*Added on 28 December 2026.* A fourth forecast, of today from 13:00 on, made at 12:00.

- **Fixed:** two files, `noon.py` and `noon.json`, with their checksums [on its page](noon_2027.md#files), and for good from 1 January 2027. All its numbers are in the second one, and nothing is fitted when a forecast is made.
- **What it may know:** the forecasts of 06:00 and of the evening before (the [combined](combined_2027.md) ones, or the frozen model's on a day without them), and load up to the hour that starts at 10:00. No newer weather.
- **Record:** the branch [`noon-record`](https://github.com/asarkar17812/gridcast/tree/noon-record). Each saved forecast names the checksums of its model files, the run program, the two forecasts and the load file it used. Its own levels are on the branch `public-forecast`, `.12.json`.
- **Judged by** [its own rule](noon_2027.md#how-it-will-be-judged), once, after the year.

## A candidate recorded beside them

The [mix with two other methods](mix_2027.md) is not one of Gridcast's forecasts. It is a candidate, recorded from 1 January 2027 to see whether it would have done better than the forecast of 10:00. *28 December 2026:* the [forecast of record](#the-forecast-of-record) now starts from it. The mix by itself is still recorded and judged as below.

- **Fixed:** two model files, the two files of a pretrained model, and its package versions, all with their checksums [on its page](mix_2027.md#files). It runs in an environment of its own, with Python 3.12, apart from the one the three forecasts use.
- **What it may know:** the two tables that the forecast of 10:00 for the same day was made from, and nothing else.
- **Record:** the branch [`mix-record`](https://github.com/asarkar17812/gridcast/tree/mix-record). Each saved mix names the checksums of its model files, the pretrained model, its packages and the two tables.
- **Judged by** [its own rule](mix_2027.md#the-test), once, after the year.

## What is not fixed

- **The programs around the models:** downloads, the runs, storage, uploads, reports, the time-stamps and the app. They may be repaired, each repair with its date on the page concerned. Every saved forecast holds the checksum of the run program that made it.
- **The scripts that will score the forecast of record** (added on 28 December 2026), **the two later forecasts and the three extra questions.** Each may be repaired until it is first used, with a note and the date on its page. The code that scores the main test, `load_score.py`, is frozen.
- **The [daily score](../forecasts/README.md#the-daily-score) and the [time-stamps](../forecasts/README.md#a-second-clock).** They decide nothing. *Added on 27 December 2026, later:* the same holds for the [line of what the city used](../forecasts/README.md#what-the-city-used-drawn-on-the-site), which the site may draw over a past day's
  forecast of 10:00. It comes from the U.S. Energy Information Administration and not from NYISO's files, which the score uses.

## How to find this version

- **The list.** [`forecasts/rules.jsonl`](../forecasts/rules.jsonl) holds the checksums of the rules and of the code that applies them, with `frozen.json` and the model files of the two later forecasts among them. The line in force is the newest one written before 31 December 2026 at 09:30 New York time, when the first forecast that counts is made.
  A test fails if one of these files changes without a new line.
- **The tag.** `test-2027` marks the commit that holds that line: `git checkout test-2027` gives every file as it stood. It was set once, on 31 December 2026 at 06:03 New York time, after the last change before the first forecast that counts, and is never moved. If the tag and the list ever differ, the list decides.
- **The clock.** That line is [time-stamped](../forecasts/README.md#a-second-clock) by two public authorities, and GitHub lists when the commit and the tag arrived.
- **Every forecast of 2027 points back to it.** Its ledger line holds the checksums of the model files, which must equal those at the tag.

To check it from a copy of the repository at the tag:

```
python scripts/time_stamps.py --rules-changed     # the rule files are those of the newest line
python scripts/live_report.py                     # the record, and whether each line was made by the frozen code
python -m pytest tests/test_time_stamps.py tests/test_compare_evening.py tests/test_compare_today.py -q
```

## What this does not fix

- **What the simple rules forecast.** The daily files stay private, because they hold NYISO's values. A checksum fixes a file without showing it. Gridcast's own levels of all three forecasts are [public](../forecasts/README.md#gridcasts-own-forecast-is-public) since 27 December 2026, each with a time-stamped checksum.
  *Added on 28 December 2026:* for days that are over, the middle forecast of NYISO and of the stronger simple rule is [public](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) too. Their ranges and the daily files stay private.
- **That nothing around the models changes.** It may, as written above, and each change is dated.
