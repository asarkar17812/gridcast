# Daily load forecasts for New York City

One forecast a day for the next day's hourly electricity load (NYISO Zone J), saved before that day begins and not changed afterwards. `scripts/forecast_tomorrow.py` makes them.

**Only the ledger is public, not the forecasts themselves.** The daily files contain NYISO's own forecast for Zone J, because the models start from it and are compared with it, and NYISO grants no licence to republish it. They stay on the author's computer. The ledger lists the SHA-256 checksum of each one, so a file shown later can be compared with the line written when it was made. NYISO is not affiliated with this project and has not endorsed it.
*Changed on 27 and 28 December 2026, by the author's decisions:* that was so at first. Gridcast's own levels are now [published](#gridcasts-own-forecast-is-public) once a forecast is saved, and for days that are over the middle of NYISO's forecast and of the simple rule is [published](#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) too, on a branch of its own. The daily files stay on the author's computer.

*Changed on 27 December 2026, before the test, by the author's decision:* Gridcast's own forecast is now [published](#gridcasts-own-forecast-is-public) each day. The daily files stay on the author's computer as before, because of what else they hold.

## The 2027 test: rules fixed on 24 December 2026, benchmark raised and rules completed on 25 December 2026

| | |
|---|---|
| Period | 1 January to 31 December 2027. Days in December 2026 are practice. |
| Main question | Is the frozen model (`model`) better than the stronger simple rule (`strong_rule`)? That rule is the operator's forecast corrected by its recent errors, faded out with a 20-day half-life, and by a quarter of this morning's unusual miss. |
| Counted as yes if | both its mean absolute error (of the 50% level) and its range loss (mean pinball loss over the seven levels) are lower, and both 95% intervals from resampling Monday-to-Sunday weeks lie above zero. Otherwise the result is reported as not shown. [How it is tested](#how-the-main-question-is-tested) has the details. |
| Second question | The same comparison for the Bayesian filter (`filter`) against the stronger simple rule, and the filter against the frozen model. |
| Also reported | The operator's forecast as published (`iso`), the same with its mean error of the last 28 days removed (`benchmark`, the opponent until 25 December), the share of hours inside the 90% range, June to August, the 5% of hours forecast highest, and which kinds of day do not count. None of these decides the answer. |
| Final score | Made once, on or after 1 March 2028, from NYISO's integrated hourly load as published that day. |
| Interim look | One may be quoted: 1 January to 30 April 2027, labelled interim. It holds no summer. |
| Daily score | *Added on 27 December 2026, before the test.* From 1 January 2027 a score is shown for each day once its load is out, and the same over the days so far. It is labelled as unfinished and decides nothing. [What it is](#the-daily-score). |
| Proof of time and of the rules | *Added on 27 December 2026, before the test.* Each ledger line is also [time-stamped](#a-second-clock) by two public authorities, and the [checksums of these rules](#the-rules-as-they-stood) and of the code that applies them are recorded and stamped. Neither decides anything. |
| Gridcast's own forecast | *Added on 27 December 2026, before the test.* The seven levels of the frozen model are [published](#gridcasts-own-forecast-is-public) once each forecast is saved. Nothing of NYISO's is published, and nothing in the test changes. *Changed on 28 December 2026:* see the next row. |
| The operator's forecast and the simple rule | *Added on 28 December 2026, before the test.* By the author's decision their middle forecasts are [published for days that are over](#the-operators-forecast-and-the-simple-rule-drawn-on-the-site), on a branch of their own. Nothing in the test changes. |
| Equal information | *Added on 27 December 2026, before the test.* [What each forecast could know](#what-each-forecast-could-know), and which comparisons are fair in that sense. No comparison changed. |

- **A day counts** for a question if the sets it needs were saved before the day began, by the frozen code with the frozen package versions, and their files match the ledger and hold every hour and level. The main question needs only the `main` file, so trouble with the filter cannot remove days from it.
- **Its ledger line must also have reached the main branch of this public repository before the day began,** at midnight in New York, by the time GitHub gives the upload and not by the author's clock. A line that was saved in time but uploaded late does not count, whatever the reason. If GitHub stops listing old uploads, the list saved on the author's computer after each run stands in. The number of days that rest on it is reported, because readers cannot check those.
- **Days that do not count** are reported by number, by month and season, and by quarters of the days ordered by their highest load and by the high NYISO forecast the day before, with the top 5% shown separately. With fewer than 300 counting days, the result is reported as incomplete.
- **Days are New York calendar days** and have 24 hours, except 14 March (23) and 7 November 2027 (25). A file must hold exactly those hours, and every hour weighs the same.
- **Hours left out** for every method: those NYISO publishes no value for, and runs of three or more identical hourly values, which mean a stuck meter. Neither rule looks at the forecasts.
- **Missing inputs do not disqualify a day.** A late, failed or unreadable source is listed in the ledger, and the forecast stands. Only two things stop a forecast, and the day then does not count: no NYISO load forecast, or no readable load or load forecast files at all.
- **The models are not changed during the test**, nor are the packages they use or the files that decide which hour is which and when a value counts as published (`panel.py`, `timeutil.py`). A changed model gets a new name and starts its own record.
- **Everything around the models may change:** where and when the daily run happens, storage, uploads, reports, and any app or service built on the forecasts. Work of that kind uses its own package list. The daily run may move to another computer or system only if the frozen files and versions stay the same and two checks pass: the seven newest saved days, and more if they lie in one month, are made again there from their saved inputs with a mean absolute difference of at most 1 MW for each day, level and method; and the inputs built there for one shared day equal the old ones. The move and the largest difference are noted below. Otherwise it stays where it is.
- **Repairs to the download code are allowed** if a source changes or fails. Each ledger line holds a checksum of that code, and every repair is noted below with its date. That code also names the function behind each column and the days each monthly fit uses (`live.py`), and holds the 10:00 cut-off for the National Weather Service blend (`ingestion/weather.py`). A repair must leave those as they are. Changes to the report that applies these rules (`scripts/live_report.py`, `arrival.py`) are noted below too.
- **Inputs stop at 10:00** New York time on the day before, whenever the run takes place. Load for an hour counts as published two hours after the hour starts; NYISO is sometimes slower, which this rule does not see. Load is read as NYISO shows it when the run takes place, so a correction made after 10:00 to an earlier hour is seen by a later run.

## How the main question is tested

- **Ranges of the simple rules.** NYISO publishes one number an hour and no ranges. The ranges of the stronger rule, the older rule and the operator's forecast come from each one's own misses over the past year by clock hour, scaled with the square of the day's forecast peak.
- **Loss.** For every hour, the absolute error of the 50% level, and the pinball loss averaged over the seven levels (5, 10, 25, 50, 75, 90 and 95%), both in MW. The averaged pinball loss is a proper score: it punishes ranges that are too wide as well as ranges that miss. For the 5% and 95% levels it is the interval score of the 90% range up to a constant factor. The share of hours inside a range is reported, but it decides nothing.
- **Improvement.** Let D be the opponent's loss minus the model's, summed over all usable hours of the counting days. The hypothesis to reject is that D is zero or less on average. The figure quoted is D as a share of the opponent's summed loss.
- **Interval.** Weeks from Monday to Sunday are drawn with replacement, as many as there are, 4,000 times with a fixed random seed (0), always the same weeks for both methods, so that errors that go together within a week stay together. The 95% interval runs from the 2.5% to the 97.5% point of the improvements found. Its lower end above zero is roughly a one-sided test at 2.5%; on 2024 to 2026 data the real rate for one loss was nearer 4%. Dependence longer than a week is not covered: there, blocks of two or four weeks made the interval 0.8 to 1.3 times as wide.
- **Decision.** Both losses must pass, so no correction for testing two is needed. The second question has two comparisons, answered one by one without a correction. They cannot change the answer to the main question.
- **Gaps.** Days that do not count and hours left out are missing for every method alike and are not filled in. A week with gaps enters with the hours it has.
- **Smaller points.** A day recorded twice counts once, by its first line that meets every rule. A line also fails if the line after it does not fit it, so damage to one line can cost the day before. The hours left out are those missing from NYISO's monthly load files. A day without any usable load still counts towards the 300. The first and last days of the year form short weeks, 53 in all. The author can see running scores during the year; they are marked as not to be quoted. *Added on 27 December 2026:* the [daily score](#the-daily-score) is the one exception. The interim figures use the load as published on the day they are made.
- **Once.** The final score is written to `data/audit/load_2027.json` before anything is shown, with checksums of the scoring code. It is refused if `load_score.py` or the packages are not the frozen ones. If uploads cannot be read on 1 March 2028, it waits for up to 30 days, and then the list saved on the author's computer decides.

The code for this is `gain`, `pinball` and `compare` in `src/gridcast/load_score.py`, which is frozen.

## The daily score

*Added on 27 December 2026, before the test, by the author's decision. Until then these rules allowed no figure of 2027 before 1 May.*

- **What is shown.** One line for each day of the test, once NYISO has published the day's load: whether the day counts so far, how many of its hours are usable, and the mean absolute error of the 50% level, in MW, of the frozen model (`model`), of the operator's forecast as published (`iso`) and of the stronger simple rule
  (`strong_rule`), which is the opponent in the main question. Then the same three means over the usable hours of the counting days so far. A day with fewer than 12 usable hours gets no means, because a mean over few hours would come close to an hourly figure, and its hours are not in the means so far. No forecast, no load, no hourly figure, no range loss
  and no interval is shown. Beside these a line holds only what dates and checks it: the time it was made, checksums of the forecast, of NYISO's load file, of the script and of the line before, and the reason if a day does not count or has no means.
- **What it is made from.** The day's saved forecast and NYISO's load files as published when the line is made, usually the next morning. A line waits until every hour of the day is out, for up to five days; after that, hours without a value are left out. If NYISO's load for a day cannot be read at all, or it stays unknown whether the day's forecast was on GitHub in time, the line waits for 30 days and then says so, without means. Which hours are left out and whether the day counts is decided
  as above, as far as it can be on that day.
- **Written once.** A line is not changed afterwards, also if NYISO corrects its load or the day later turns out not to count. So the running means can differ from the final score, which uses the load as published when it is made.
- **It decides nothing.** Being ahead in the daily score is not a "yes": the main question asks for a lower mean absolute error and a lower range loss, each with its interval above zero, over the whole year. The questions, the opponent, the interim look, the final score and what may be said at the end are as they were. The models are not changed during the test, whatever the daily score shows. A few weeks say little about a year, and winter says nothing about summer.
- **Why.** The author wants the results to be public as they happen, on good days and on bad ones.
- **Where.** `scripts/daily_score.py` makes the lines and uploads them to the branch `score-record` of this repository. Each line holds the checksum of the one before.
- *Added on 27 December 2026, later:* "is shown" above speaks of the score's lines, and they are as described. Apart from them, Gridcast's own forecast is [published](#gridcasts-own-forecast-is-public) since that day, and the site may [draw what the city used](#what-the-city-used-drawn-on-the-site) over it. The daily score stays the only figure of 2027
  that is shown early.
- *Added on 27 December 2026, later:* **Sorted and in groups.** The site may sort the days by one of the three mean misses. It may also show the three means for a calendar month, or for a kind of day (hot, stormy and so on) that the site fixes from public weather and EIA's figures, with a date, before 1 January 2027. Such a mean is made from the lines as they are:
  only days that count, weighted by their usable hours, and not before ten of them are scored. The number of days stands beside it, and a month that is not over is marked as such. The three means stand together, Gridcast never without the simple rule. Between them the site shows no difference, no percentage and no mark for the lower one, and it does not
  sort by a difference. Days of 2027 are never put into one mean with the test on 2026. These groups are not questions of the test and decide nothing. Its questions are as they were.
  *Added on 27 December 2026, later still:* the kinds of day are fixed in [`app/api/kinds.py`](../app/api/kinds.py): hot, freezing, stormy, snowy, a sudden surge and a sudden drop. They come from the National Weather Service's daily report for Central Park and from EIA's hourly figures, and no forecast and no miss comes into them. The file is on the main branch
  since that evening, and the tag `test-2027` holds it as it stands on 30 December. A later change to a kind is dated in the file.
- *Added on 28 December 2026, before the test, because the author asked for a score on each report of the record page:* **The practice days are scored too, for the page only.** From 25 to 31 December 2026 the forecast of 10:00 was saved each day as practice. `scripts/practice_score.py` works out the same three mean misses for each of these days, with the daily
  score's own code, and writes them to `data/audit/practice_days_2026.json`. They are not lines of the daily score. They enter no mean, no question and no test, and the page shows them as practice, the simple rule beside Gridcast, with no mark for the lower one. A day in that file is not changed afterwards. Seven days say nothing about a year. These scores were first
  made on 28 December 2026, and this line and the program were uploaded before that. The questions, the opponent and the models were fixed earlier and stay as they are.

## Gridcast's own forecast is public

*Added on 27 December 2026, before the test, by the author's decision. Until then these rules kept every forecast private.*

- **What is published.** For each hour of the day, the seven levels of the frozen model (`model`) in MW, rounded to 0.1 MW, with the time the forecast was made. `scripts/public_forecast.py` copies them out of the saved file by a fixed list of column names, once the forecast is saved, usually at about 09:40 on the day before.
  They go to the branch [`public-forecast`](https://github.com/asarkar17812/gridcast/tree/public-forecast) of this repository: one file for each forecast, written once, and `latest.json` with the newest ones.
- **What is not published.** NYISO's forecast, the two simple rules and the ranges built from it (`iso`, `strong_rule`, `benchmark`), the filter, the inputs and all load. So the opponent of the main question cannot be scored from the public files. *Added on 27 December 2026, later:* this speaks of the project's files. The load that the site may [draw](#what-the-city-used-drawn-on-the-site) is another publisher's figure and comes from none of them.
  *Changed on 28 December 2026:* this list held until then. For days that are over, the middle of NYISO's forecast and of the stronger simple rule is now [published](#the-operators-forecast-and-the-simple-rule-drawn-on-the-site), so the opponent's mean miss can be worked out from public files. The rest of the list stays private.
- **Why it was private, and why it is public now.** Gridcast starts from NYISO's forecast, and NYISO's legal notice grants no licence to republish its data. The published numbers are Gridcast's own and hold none of NYISO's, but they are derived from them. The author decided to publish them, so that the forecast
  can be seen as it is made and not only its checksum.
- **Each published file is recorded.** A ledger on the same branch lists its checksum and the checksum that the daily ledger has for the saved file. Each line holds the checksum of the line before and is [time-stamped](#a-second-clock) like the other records. So a reader can see what Gridcast forecast for a day, and that it was
  public before the day began.
- **It changes nothing in the test.** The saved file and its line in the daily ledger decide, as before. A day counts or not by the rules above, whether or not its forecast was published. The questions, the opponent and the final score are as they were.
- **The two later forecasts** are published in the same way, as their pages say: the [evening forecast](../docs/evening_forecast.md#the-record) and the [same-day forecast](../docs/today_forecast.md#the-record).

## What the city used, drawn on the site

*Added on 27 December 2026, before the test, by the author's decision. Until then these rules showed nothing of a day of 2027 but its forecast and its daily score.*

- **What is drawn.** Once a day is over, the site may draw the city's hourly electricity use as a line over Gridcast's published forecast of 10:00 for that day. The line is the public hourly figure of the U.S. Energy Information Administration (EIA). The site takes it from EIA. It is not in this repository and in none of the records.
- **It is not the load of the score.** The final score and the daily score use NYISO's load files. EIA's hours come out sooner and can be corrected later, so the line and the daily score need not agree. The site says so beside the line.
  *Checked on 27 December 2026, later:* the two are closer than this suggests. EIA's hours, read as the site reads them, were set beside NYISO's load for July to November 2026 and for 25 and 26 December. The hours line up, and in each of the 3,721 hours the two were within 1 MW. On such days the line shows the load of the score to the megawatt.
  A newer hour can still be missing at EIA, or be corrected.
- **No number is made from it.** For a day of 2027 the site works out nothing from the line: no miss, no count of hours inside a range, no average. The [daily score](#the-daily-score) stays the only figure of 2027 shown before the dates above. Anyone can work out such numbers from the two public sources. They are not the test's, which uses NYISO's load
  and the rules above.
- **Only over the forecast of 10:00.** The line is not drawn over the evening forecast or the same-day forecast before the dates on their pages.
- **It changes nothing in the test.** The models are not changed during the test, whatever a day looks like. The questions, the opponent, the interim look, the final score and what may be said at the end are as they were. One day says little about a year, and one striking hour says less.
- **Why.** The author wants a visitor to see for each day where the forecast was right and where it was wrong, on good days and on bad ones.

## The operator's forecast and the simple rule, drawn on the site

*Added on 28 December 2026, before the test, by the author's decision. Until then these rules published nothing of NYISO's.*

- **What is published.** For each day that is over and has a saved forecast of 10:00, two numbers for each hour, in whole MW: NYISO's own forecast for New York City as the saved file holds it (the middle of `iso`), and the middle of the stronger simple rule (`strong_rule`), which is the opponent in the main question. `scripts/operator_and_rule.py` copies these two
  columns out of the saved file and no other. For the days of the test on 2026 the same two are published as that test made them, afterwards. They go to the branch [`operator-and-rule`](https://github.com/asarkar17812/gridcast/tree/operator-and-rule) of this repository: one file for each day, written once, a list of these files, and one file for the test on 2026.
- **Only when the day is over.** A day's two forecasts are published after the midnight that ends it, not with the forecast. The files hold past days only.
- **What stays private.** The saved daily files themselves, the ranges around NYISO's forecast and around the simple rules, the older simple rule (`benchmark`), the filter, the inputs and NYISO's load files.
- **Whose numbers they are.** The first is NYISO's forecast and not Gridcast's, and the files say so. The second is that forecast with a correction from its own past misses. NYISO's legal notice grants no licence to republish its data. The author decided to publish these two for past days, on a branch apart from everything else, so that it can be removed by itself.
  NYISO is not affiliated with this project and has not endorsed it.
- **What it changes for a reader.** Until now the opponent could not be scored from public files. Now anyone can work out the mean miss of the simple rule and of NYISO's forecast on a past day, from these files and EIA's hourly figures. The range loss of the simple rule still cannot be worked out, because its ranges stay private.
- **No number is made from the lines.** For a day of 2027 the site draws them and works out nothing from them. The [daily score](#the-daily-score) stays the only figure of 2027 shown before the dates above.
- **It changes nothing in the test.** The saved files and their lines in the ledger decide, as before, and the scores are made from them and from NYISO's load files. The models are not changed during the test, whatever a day looks like. The questions, the opponent, the interim look, the final score and what may be said at the end are as they were.
- **Why.** The author wants a visitor to see all three forecasts beside what the city used.

## A second clock

*Added on 27 December 2026, before the test.*

- **What it is.** After each run the SHA-256 checksum of the record's newest line is sent to two public time-stamp authorities, DigiCert and Sectigo. Each answers with a signed stamp (RFC 3161) that says: this checksum existed at this time. Each line holds the checksum of the line before, so a stamp on a line dates every line up to it.
- **Why.** Until now the time of a line rested on GitHub alone. A stamp can be checked without GitHub and without trusting this computer's clock.
- **How to check one.** Take the line from the ledger, without its line break, and its stamp from the branch [`time-stamps`](https://github.com/asarkar17812/gridcast/tree/time-stamps): `openssl dgst -sha256 line.txt`, then `openssl ts -verify -digest CHECKSUM -in FILE.tsr -CAfile ROOTS.pem`, where `ROOTS.pem` is a list of root certificates such as the one that comes with curl.
- **What leaves this computer.** The checksum, 32 bytes, and nothing else. It needs no account and costs nothing.
- **It decides nothing.** Whether a day counts follows from the time GitHub gives the upload, as above, and a day without a stamp counts as before. `scripts/time_stamps.py --check` lists the days whose line was stamped before the day began, and their number is given with the final score.
- **What it does not prove.** What a forecast was: like the ledger, a stamp fixes a checksum without showing the file. And each authority is one more party to trust, as GitHub is.
- **Where.** `scripts/time_stamps.py` asks for the stamps and uploads them to that branch. It also stamps the records of the [evening](../docs/evening_forecast.md) and [same-day](../docs/today_forecast.md) forecasts, of the daily score, of the [mix with two other methods](../docs/mix_2027.md) and of the [published forecasts](#gridcasts-own-forecast-is-public) (both added on 27 December 2026), and of the rules below. It only reads the records, and nothing that makes a forecast uses it.

## The rules as they stood

*Added on 27 December 2026, before the test.*

- **What it is.** `rules.jsonl` in this folder lists the SHA-256 checksums of this page and of the code that applies it, as they stood when a line was written: the frozen list, the scoring code, the report and the daily score, the pages, scoring scripts and model files of the two later forecasts, the pages and the scoring script of the two extra questions ([one model instead of three](../docs/v2_2027_rule.md) and [a correction for mild days](../docs/mild_day_2027.md)), and the page, model
  files, programs and package list of the [mix with two other methods](../docs/mix_2027.md). Which files is written in `scripts/time_stamps.py`.
  Each line holds the checksum of the line before and is time-stamped like the other records.
- **When.** A line is written whenever one of these files has changed, and the project's tests fail until it is. The line in force for the test is the newest one written before 31 December 2026 at 09:30, when the first forecast that counts is made.
- **What it is for.** A reader can see from outside which text and code were in force when the test began. Every later difference must be one of the dated repairs listed below. The final score names the line in force on 1 January 2027 and every file that changed since.
- **The version as a whole.** The commit that holds the line in force is marked with the tag `test-2027`, set once on 30 December 2026 and never moved. [What is under test in 2027](../docs/under_test.md) says what that fixes for each of the three forecasts. If the tag and the list ever differ, the list decides.
- **What it does not do.** It does not freeze these files. Repairs stay allowed as written above, and each is dated.

## What each forecast could know

*Added on 27 December 2026, before the test. It states what was already so. No comparison changed.*

| Forecast | Fixed at | Newest load it can use | Weather it can use |
|---|---|---|---|
| The operator's forecast (`iso`) | NYISO's own, as in the newest file NYISO had written by 10:00 the day before. By past file times that is usually at about 07:30; on the two days recorded so far it was at 08:25 and 07:35 | not known here | NYISO's own |
| The stronger simple rule (`strong_rule`) | 10:00 the day before | the hour that starts at 08:00 | none of its own: it corrects the operator's forecast |
| The older simple rule (`benchmark`) | 10:00 the day before | the last hour of the day two days before | none of its own |
| The frozen model (`model`) and the filter | 10:00 the day before | the hour that starts at 08:00 | NYISO's weather and rooftop-solar forecasts written by 10:00, and the weather bulletin that starts at 00 UTC that day, which is 19:00 New York time the evening before, or 20:00 in summer. If that one is late, an older one |
| The [evening forecast](../docs/evening_forecast.md) | 21:00 the day before | the hour that starts at 19:00 | the bulletin that starts at 19:00 or, if NOAA uploaded it after 21:00, the newest six-hourly one that is six hours old |
| Its simple rule of 21:00 | 21:00 the day before | the same | none of its own |
| The [same-day forecast](../docs/today_forecast.md) | 06:00 on the day | the hour that starts at 04:00 | the bulletin that starts at 04:00 or, if NOAA uploaded it after 06:00, the newest six-hourly one that is six hours old |
| Its simple rule of 06:00 | 06:00 on the day | the same | none of its own |

- **Compared at equal information:** the frozen model with the stronger simple rule, which is the main question; the evening forecast with the simple rule of 21:00; the same-day forecast with the simple rule of 06:00. In each pair both sides stop at the same time and see the same load. The rule is the operator's forecast brought up to that time.
- **Not at equal information:** any of the three against the operator's forecast as published, which was fixed about two and a half hours before the forecast of 10:00, about 13 and a half before the evening forecast and about 22 and a half before the same-day forecast. A lead over it is partly due to knowing more. The same holds for a later forecast
  against an earlier one. These comparisons are reported and decide nothing.
- **What cannot be compared.** NYISO's operators see more than NYISO publishes. Whatever newer forecast they work with at 21:00 or at 06:00 is not public at those hours, so nothing here says how Gridcast compares with it.
- **The daily score** shows the operator's forecast and the stronger simple rule side by side for this reason: the first is the public yardstick, and the second is the fair one.

## Files

The two daily files are not published; a public copy has the ledger and `frozen.json`. *27 December 2026:* Gridcast's own levels of the `main` file are [published](#gridcasts-own-forecast-is-public) apart from it.

- `YYYY-MM-DD.main.csv`: the frozen model (`model`), the stronger simple rule (`strong_rule`), the older rule (`benchmark`) and the operator's forecast (`iso`), each at seven levels (5% to 95%), in MW. The columns keep the names they had when the code was frozen.
- `YYYY-MM-DD.filter.csv`: the Bayesian filter.
- `ledger.jsonl`: when each file was made, what was missing, and checksums. Each line holds the checksum of the line before, so accidental damage or a partial edit shows. Lines made after 25 December 2026 also hold:
  - `sources`: when the newest file of each source was written by its publisher and when it was first fetched here. Together with `made_at` and the time GitHub gives the upload, that is the whole path of a forecast. NYISO rewrites the load file every hour; only its hours published by 10:00 are read. A source without a file shows `null`.
  - `lock_sha256`, `unlike_lock` and `system`: the checksum of `requirements-lock.txt`, any package installed in another version than it names, and the operating system. Only the versions of Python, numpy, pandas, scipy and lightgbm decide whether a day counts. A change in the others is reported.
- `rules.jsonl`: *added on 27 December 2026.* The checksums of these rules and of the code that applies them, [as they stood](#the-rules-as-they-stood).
- `frozen.json`: checksums of the code, and the package versions, that are allowed to make forecasts that count. It also holds the checksum of the package list, which is only reported. There is no file of fitted weights to list: the main model is fitted again each month, and `training_sha256` in the ledger, the code and the versions determine the result. The filter's fitted parameters are the file `assimilation_posterior.json`, listed with its code.

## What the record does not prove

- **What the forecasts were, from the ledger alone.** A checksum fixes a file without showing it. Until the author shows a file, a reader can only see that one was recorded. `scripts/live_report.py` says so when the files are absent, and it cannot score them. *Added on 27 December 2026:* Gridcast's own levels are now
  [published](#gridcasts-own-forecast-is-public) before the day begins. The rest of a file, and with it the simple rule that Gridcast is compared with, still cannot be seen.
- **When a forecast was made.** `made_at` is this computer's own clock, and the author sets the dates of git commits too. Someone holding all the files could rewrite a forecast, its time and every later checksum. Only a copy, or the newest ledger checksum, held by someone else before the day begins rules that out. GitHub is meant to be that someone: the daily run uploads the ledger, and the repository's activity page lists each upload, forced ones included, with GitHub's own time. That proves nothing for days before the repository became public. For the days of the test, `scripts/live_report.py` asks GitHub and rejects a line that arrived late; for the practice days before, it would accept a rewritten record. *Added on 27 December 2026:* from that day a [second clock](#a-second-clock) dates each line as well.
- **That these inputs and this code gave these numbers.** The inputs hold source data and are not published; the ledger has only their checksums.
- **That nothing is missing at the end.** Removing the newest lines does not show.

## Repairs and changes

- 24 December 2026, before the test: failure cases in the download code repaired after a review.
- 24 December 2026, before the test: `live.py` loads its Windows-only file lock when it runs instead of at import, so that `scripts/live_report.py` can check the record on any system. `scripts/live_report.py` now also compares each line's code checksum with `frozen.json`.
- 24 December 2026, before the test: when NYISO's servers are down, the run now uses the monthly files already on disk, and past days it still lacks are listed under `missing_inputs`. Before, they were left out without a note. Error pages are no longer stored as monthly files.
- 25 December 2026, before the test: the main and second questions now compare with the stronger simple rule instead of the operator's forecast with its recent bias removed. The first version only reported the stronger rule. On January to November 2026 the frozen model's mean error was 4.4% (3 to 6%) below the stronger rule's and 7.8% (4 to 12%) below the older one's, so the opponent is now harder to beat. No day of 2027 had been forecast or observed. Everything else in the rules is unchanged, and `scripts/live_report.py --score` follows them.
- 25 December 2026, before the test: the daily files were taken out of version control, from earlier commits too, because they hold NYISO's values. Nothing had been published by then. The files and the ledger did not change.
- 25 December 2026, before the test: each run now also uploads the ledger's new lines to GitHub. How forecasts are made did not change.
- 25 December 2026, before the test: checks tightened after an outside review. The two files with the timing rules are now frozen as well, and each new ledger line holds their checksum. Days made with other package versions, or whose file lacks an hour or a level, do not count. Each run now keeps every input since 29 November 2026, because the filter reads that far back. `scripts/live_report.py` now applies the 300-day minimum and the final scoring date itself, and gives the answer the rules allow. The changed code made both 26 December forecasts again from their saved inputs, byte for byte.
- 25 December 2026, before the test: rules completed after a second outside review. New: a line must reach GitHub before its day begins, which until now was only recommended; days that do not count are also described by month, season, load and temperature; the daily run may move to another system under a condition. Written out, but not changed: how the main question is tested, and days with 23 or 25 hours. Ledger lines now also hold the times of the sources, the package list and the operating system. On the last try of a day, a weather or solar file that cannot be read is now treated as missing instead of stopping the run. How forecasts are made from their inputs did not change.
- 26 December 2026, before the test: repairs to how a run is stored. Downloads, inputs and the month's training table are now forced to disk before anything refers to them, a damaged download is replaced when it is fetched again, and a draft left by a crash is removed before a new one is written. The lock and the save step also work on Linux, for [practice runs](../docs/shadow_run.md); `scripts/forecast_tomorrow.py` refuses to write this record there. The second copy now also holds the inputs, training tables and fixed history, and [GitHub checks every evening](../docs/daily_run.md) whether the next day's line has arrived. The changed code made the forecasts for 26 and 27 December again on Windows, byte for byte, with equal inputs. How forecasts are made did not change.
- 27 December 2026, before the test: by the author's decision a [daily score](#the-daily-score) is shown from 1 January 2027. Until now no figure of 2027 could be shown before 1 May. No day of 2027 had been forecast or observed. Nothing else in the rules changed: the questions, the opponent, the interim look and the final score are as before, and no frozen file was touched.
- 27 December 2026, before the test: a [second clock](#a-second-clock), a [list of the rules' checksums](#the-rules-as-they-stood) and a table of [what each forecast could know](#what-each-forecast-could-know) were added. They change no question, no opponent, no frozen file and nothing about which days count.
- 27 December 2026, before the test: the version under test gets a tag, `test-2027`, and [one page](../docs/under_test.md) that names what is fixed for each forecast. Nothing in the rules changed.
- 27 December 2026, before the test: a [mix with two other methods](../docs/mix_2027.md) is recorded every morning from 1 January 2027 by a program of its own, as a candidate. Its rule, model files and programs are in the list of checksums, and its record is time-stamped. It reads the saved forecast of 10:00 and its two tables and
  writes nothing here, so this test, its record and its answer are untouched.
- 27 December 2026, before the test: by the author's decision [Gridcast's own forecast is published](#gridcasts-own-forecast-is-public) each day, and so are the evening and same-day forecasts. Until now every forecast was private. Nothing of NYISO's is published. The saved files, their checksums, the questions, the days that
  count and the final score are as before, and no frozen file was touched.
- 27 December 2026, before the test, after a check of the new text against the code: the table of [what each forecast could know](#what-each-forecast-could-know) was corrected. The forecast of 10:00 uses the weather bulletin of 00 UTC, not the newest one by 10:00, and NYISO's rooftop-solar forecast was missing from its row. Only the
  stronger simple rule sees the morning's load; the older rule's newest load is two days old. The two later forecasts fall back to an older bulletin if theirs is late. The operator's forecast is fixed about two and a half hours before 10:00 by past file times, not about two. The list of what `rules.jsonl` holds now names the two
  extra questions as well. No forecast, rule or frozen file changed.
- 27 December 2026, before the test: by the author's decision the site may [draw what the city used](#what-the-city-used-drawn-on-the-site) over Gridcast's published forecast of 10:00 once a day is over, from the public figures of the U.S. Energy Information Administration. Until now nothing of a day of 2027 was shown but its forecast and its
  daily score. No number is made from the line. Nothing else in the rules changed: the questions, the opponent, the interim look and the final score are as before, and no frozen file was touched.
- 27 December 2026, before the test: the site may [sort the days of the daily score and show its means by calendar month and by kind of day](#the-daily-score), from ten scored days on, always with the simple rule beside Gridcast and without a difference, a percentage or a mark for the lower one. The lines of the daily score are as they were. On the same day a check
  found EIA's hours [within 1 MW of NYISO's load](#what-the-city-used-drawn-on-the-site) in 3,721 hours, and the section says so.
- 27 December 2026, before the test: the rule on sorting and groups names the file that fixes the kinds of day, [`app/api/kinds.py`](../app/api/kinds.py). The kinds are no questions of the test.
- 28 December 2026, before the test: the practice days of 25 to 31 December 2026 are [scored for the record page](#the-daily-score), with the daily score's own code. They count for nothing. Nothing else in the rules changed, and no frozen file was touched.
- 28 December 2026, before the test: by the author's decision the middle of [NYISO's forecast and of the stronger simple rule is published](#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) for days that are over, on the branch `operator-and-rule`, so that the site can draw them beside Gridcast's forecast. Until now nothing of NYISO's was published, and the opponent could not be scored from public files. The saved
  files, their checksums, the questions, the opponent, the days that count and the final score are as before, and no frozen file was touched.
- 28 December 2026, before the test: the daily run tries three more times before midnight, at 22:05, 22:50 and 23:40, may take two hours instead of one, and its uploads get over a lock or an empty file that a sudden stop of the computer left behind ([what happens when something goes wrong](../docs/daily_run.md#who-notices-what)). No rule changed: a day
  counts only if its forecast was saved and its line had reached GitHub before the day began, as before. No frozen file was touched.
- The first ledger line (25 December 2026, `main`) was written before code checksums were added to the ledger. It is a practice day and does not enter the test.
