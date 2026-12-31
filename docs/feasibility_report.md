# Phase 0 feasibility report

*24 December 2026, updated the same day with the 1 to 4 hour price test and the finished load model. All battery figures are simulated energy-market cash flow, not achievable profit. Shortened, reordered and given two figures on 31 December 2026; no result was changed.*

**The answer:** Gridcast was chosen over a healthcare project, because it has the longer and steadier data and passed all five criteria. But a simulated battery did not earn clearly more with our price forecast than with a simple rule that needs no forecast. So the project leads with its forecast of the city's electricity use, not with prices.

<img src="images/feasibility_report.svg" width="820" alt="Chart. Our price forecast did not clearly beat a simple rule. How much more a simulated battery earned, before fees, and without wear unless stated. Day-ahead bids know only the prices set the day before. The simple rule raises them all. In brackets: 95% intervals. 2025, against day-ahead bids: Our forecast: 4.5% (+1.7 to +8.2). Simple rule, 15% higher: 1.7% (−2.3 to +6.3). 2025, against the simple rule: Our forecast: 2.8% (−0.4 to +5.8). Our forecast, wear counted: 0.9% (−3.3 to +5.1). 2024, against day-ahead bids: Our forecast, it was developed on this year: 4.4% (−4.4 to +13.4). Simple rule, 10% higher: 4.9% (+0.4 to +11.1).">

**Day-ahead prices** are set in an auction the day before. Knowing the next five hours' prices exactly would have added 57% in 2025, so there is much to gain, but our forecast captured little of it. The [page of words](words.md) explains intervals and names.

## Decision

**Go with Gridcast, but change its central bet.** Do not build the project around a price forecast that makes a battery money. Lead with what the evidence supports:

- a correction of the grid operator's own load forecast that cuts its error by about 8% (4 to 13%, though not in heat waves),
- price ranges that cover close to what they claim,
- a battery simulator that shows when a forecast is and is not worth having.

## How to read this report

*"The study" below is an earlier planning document that proposed this project, compared it with a healthcare alternative and set the go/no-go criteria. It is not in the repository. Figures marked † come from one-off analyses whose code is not in the repository either.*

*Text marked "27 December 2026" was added later: terms, one corrected sentence, and which steps are done. Four more figures were marked † that day. No result was changed. The figures on healthcare, file times, weather bulletins and the July 2026 prices come from [`audit_healthcare.py`](../scripts/audit_healthcare.py), [`audit_energy.py`](../scripts/audit_energy.py) and [`backfill_weather.py`](../scripts/backfill_weather.py), whose output is not in the repository.*

Models were trained on earlier data and scored on 2025, or on 2026 where stated. Brackets are 95% intervals. They cover variation within the scored year only, and run slightly narrow because a few extreme days dominate.

## Go/no-go criteria

| Criterion from the study | Result | Evidence |
|---|---|---|
| Two years of price and load | **Pass** | 34,320 of 34,320 hours, January 2023 to November 2026 |
| Weather features without future information | **Pass** | Archived National Weather Service forecasts for every hour; upload times checked for all but 2 bulletins |
| Acceptable Zone J price coverage | **Pass** | Complete after filling 19 missing days from NYISO's second archive |
| Reproducible local backtest | **Pass** | NYISO data in about 15 s†, backtest in about 7 s† |
| Battery evaluated on realised prices | **Pass** | Four policies scored for 2023 to 2026 against perfect foresight |

## What the tests show

### Battery: the untapped value is in the next few hours

*Terms and rules, added 27 December 2026 from [`battery.py`](../src/gridcast/battery.py), [`dispatch.py`](../src/gridcast/dispatch.py) and [`run_baselines.py`](../scripts/run_baselines.py):*

- **The battery** holds 20 MWh and charges or sells at up to 10 MW. It loses 5% on the way in and 5% on the way out. Every day starts and ends half full. The number of cycles a day is not limited. A **wear cost** is a charge in dollars for every MWh bought and every MWh sold.
- **Prices** are NYISO's for Zone J, which is New York City. The **day-ahead price** is set for each hour in an auction the day before. The **real-time price** is set about every five minutes on the day itself. Every policy here is paid the real-time price, as an hourly average unless 5-minute prices are named.
- **Perfect foresight** is the most this battery could have earned on hourly real-time prices, had it known them all in advance.
- **What each policy in the first table knows,** at 10:00 the day before: *last known prices* are the newest one published for each hour of the day. The *28-day average* is taken hour by hour and ends two days before the day planned. The *day-ahead price* is the one published that morning, or the previous day's on the 6 days when it came late. The *fixed schedule* uses no prices: it charges from 03:00 to 05:00, sells from 17:00 to 19:00 and charges again from 22:00 to midnight. These hours were set by hand and turned out to be about the best for 2023 to 2025†.
- **Bids close** 75 minutes before each hour in the real-time market ([NYISO's tariffs](https://nyisoviewer.etariff.biz/ViewerDocLibrary/MasterTariffs/9FullTariff.pdf), "Real-Time Scheduling Window", read on 27 December 2026).

20 MWh / 10 MW, no wear cost, share of perfect foresight:

| Policy | 2025 | 2026 (Jan to Nov) |
|---|---|---|
| Plan on last known prices | 30% | 24% |
| Fixed daily schedule | 44% | 34% |
| Plan on 28-day average prices | 44% | 41% |
| **Plan on day-ahead price** | **61%** | **57%** |

Re-planning every hour, 2025 only. Nobody has the knowledge of the last two rows:

| What the planner knows | Share |
|---|---|
| Day-ahead prices plus a simple update from recent prices | 61% |
| The next 2 hours exactly | 84% |
| The next 3 hours exactly | 97% |

- Bids close 75 minutes before the hour, so "the next 3 hours" means prices up to 4.25 hours away.
- **Wear cost matters a lot.** The tables assume none. At $10/MWh on both charging and discharging, the day-ahead plan drops from 57% to 41% in 2026, and it earned only $21k in all of 2023.

### Can a real 1 to 4 hour price forecast capture that value?

**Only a little, and not provably more than a simple rule.** The battery was run in two ways. A **fixed schedule** commits an amount for each hour. **Price bids** commit a selling and a buying price, and the battery then follows actual 5-minute prices:

<img src="images/feasibility_report_hour.svg" width="820" alt="Flow chart of one hour of the simulated battery, which works with price bids and has to end every day half full. The day-ahead prices, known since the day before, and the newest public figures on real-time prices, electricity used and storm warnings go into a price forecast for the hours that follow. 75 minutes before the hour the battery sets two prices, one to sell at and one to buy at, from what stored energy should be worth later that day. In the hour it looks every five minutes at the real-time price, which nobody knew when the two prices were set. At the selling price or above it sells and is paid the real-time price. In between it waits. At the buying price or below it charges and pays the real-time price.">

We built forecasts on 2023 and 2024 using only what was public when bids closed, froze them, and scored them once on 2025. (27 December 2026: what was frozen is the method. Its coefficients were fitted again before each month of 2025, on earlier days only.) They were more accurate than the day-ahead price at every hour: mean error $14.61 against $16.85/MWh for the hour being bid for, and $16.04 against $16.86 four hours later.

| 2025, no wear cost | Earnings | Gain over day-ahead prices only |
|---|---|---|
| Fixed schedule, day-ahead prices only | $446k | |
| Fixed schedule, our forecast | $450k | +0.9% (-2.4 to +4.8) |
| Price bids, day-ahead prices only | $532k | |
| Price bids, both bids raised 15%, no forecast | $541k | +1.7% (-2.3 to +6.3) |
| **Price bids, our forecast** | **$556k** | **+4.5% (+1.7 to +8.2)** |
| Price bids, next 5 hours known exactly | $835k | +57% (+34 to +91) |

- **It does not clearly beat a tuned simple rule.** Against bids raised by a flat 15% (chosen on 2024), its edge is +2.8% (-0.4 to +5.8). At $5/MWh wear cost it is +0.9% (-3.3 to +5.1).
- **It depends on a few days.** The best five days supply 57% of the gain. One year can only just detect an effect this small.
- **It does hold real information.** Each day given another day's forecast lost about 5%, in all 150 trials†.
- *Added on 28 December 2026:* **the gain comes with heavier use.** With the forecast the battery ran 2.6 full cycles a day in 2025†, with day-ahead prices alone 2.2†, and with bids raised 15% 1.9†. The table counts no wear.
- *Added on 28 December 2026:* **in 2024, the development year, the forecast did no better than raised bids.** It gained 4.4% (-4.4 to +13.4) over day-ahead prices alone, and bids raised a flat 10% gained 4.9% (+0.4 to +11.1) ([saved scores](../data/audit/shortrange_2024.json)).
- **Price bids look better than a fixed schedule, but that is not established.** They earned 19% more in 2025 (-11 to +58%). If the battery responds five minutes late, the difference is about 2%.
- **A fault in the bidding code was corrected on 25 December 2026, after these runs.** At negative prices it could pick a worse move than the best one. Rerunning 2024 and 2025 with the corrected code changed none of the saved figures.

**NYISO publishes its own look-ahead,** about 2.5 hours long, with an archive from December 2025. At bid close it covers only the hour being bid for, and on its own it adds nothing to price bids. Extended to the next four hours with our fade rule, which lets its gap to the day-ahead price shrink, it raised earnings from $462k to $526k (+13.8%, +2.9 to +24.2) from December 2025 to November 2026.

- Its edge over raised bids is +7.7% (-1.8 to +16.4): promising but unproven.
- About half of the gain comes from two days†. Other reasonable fade rules gave between -1% and +9%†.
- In a fixed schedule it lost 22%, because it overshoots and our rule fades it too fast in the first hour.
- *Added 27 December 2026:* the look-ahead comes from the program with which NYISO schedules the next hours. The prices used are those at the Hudson (HTP) line, which connects inside Zone J, and stand in for the zone price. In 24 hours they are placeholders near -$999, which the test left in ([data notes](../data/README.md#traps)).

**Can the load forecast help a battery instead?** *Added 27 December 2026.* A test on 26 December asked whether it picks better hours than NYISO's own forecast for lowering the city's daily peak. It found [no clear gain](peak_timing.md).

### Load: a real gain on ordinary days, none in heat waves

The load model, finished and frozen, was scored once on January to November 2026, with forecasts made at 10:00 the day before. Its mean error was 119 MW, the operator's 130.

- **That is about 8% less** (4 to 13%), not the 14% first measured on 2025. That year the operator's forecast ran steadily low, so simple bias removal supplied more than half of the gain.
- **Outside summer the gain is 13%; in June to August there is no measurable one** (-5 to +8%). Both are against the operator's forecast with its recent bias removed.
- **The busiest days are the weak spot.** In the 5% of hours with the highest forecasts the error was about 7% larger than that bias-corrected forecast's (interval from 16% larger to equal). The 90% range covered 89% of all hours, but 75% on the 14 days with a forecast peak of 9,000 MW or more.

The gain over a stronger simple rule, the table by year and the causes are in the [load model notes](load_model.md#results).

### Price: the day-ahead price is hard to beat

- **No clear improvement.** Mean error is $16.92/MWh for the day-ahead price and $17.05 with our model's adjustment. Nine other linear specifications† did not clearly beat it either. Richer models are untested.
- **Price ranges are feasible.** Simple 90% ranges that scale with the day-ahead price covered 88% of 2025 hours. Fixed dollar ranges around it covered 75% and ranges built on raw prices 71%, because prices nearly doubled after 2024. The choice was made on 2025, so 88% may flatter it.

## Changes to the study's plan

1. **Reframe the research question** from "does better probabilistic forecasting improve control?" to "when is a forecast worth more than a well-tuned simple rule?" The first answer is "rarely, so far".
2. **Add three benchmarks:** the day-ahead price, the bias-corrected ISO load forecast, and the simple rule for the battery. Beating yesterday's values alone proves little.
3. **Model price relative to the day-ahead price**, not in raw dollars.
4. **Use the National Blend of Models for weather.** Open-Meteo's `previous_day1` contains future information for 68% of hours, and its ECMWF runs before 12 November 2024 were produced after the fact.
5. **Do not use previous-day persistence for day-ahead forecasts.** At 10:00 it needs hours that are not known yet for 15 of 24 hours. (Corrected 27 December 2026: this read "have not happened yet". 14 have not, and the hour from 09:00 is over but counts as published only at 11:00.)
6. **Do not simulate day-ahead bidding on known prices.** [NYISO's tariff](https://nyisoviewer.etariff.biz/ViewerDocLibrary/MasterTariffs/9TariffSections/MST%204.2%20FID1645%20clean_26177.htm) (Services Tariff, 4.2) closes bids at 05:00 the day before. The ISO forecast appears around 07:30 and prices around 09:32, by file timestamps.
7. **Pick and justify a wear cost early.** It changes the ranking of policies.
8. **Label what the simulation leaves out.** Real storage settles about every 5 minutes at its own grid connection, not at the zone price. It can also earn reserve income, which is not modelled: a rough estimate† adds $168k to the fixed schedule in 2025 but only $63k to price bids, enough to reverse their order. (27 December 2026: reserve income is pay for standing ready to deliver. Also left out are NYISO's fees, any effect of the battery's own trades on the price, outages, limits of the grid connection, taxes, the cost of buying and running the battery, and other markets such as capacity and frequency regulation.)
9. **Plan for a paid AWS account** if there is a public demo. A new account's free plan ends after six months at most.

*Where these stand on 27 December 2026:*

- **Points 1 to 6 are followed.** For point 2, the 2027 test has since replaced the bias-corrected forecast by a [stronger simple rule](../forecasts/README.md).
- **Point 7 is open.** No single wear cost has been chosen. Results are given at $0, $5 and, for the day-ahead policies, $10/MWh.
- **Point 8** is met on this page and in the [README](../README.md#results).
- **Point 9:** the public app is [on Amazon](../app/README.md#put-it-on-amazon), and that page gives its expected cost.

## Why not healthcare

Healthcare has no hard blocker, but it is weaker on history and stability, and a model adds little at its seven-day target.

| Study criterion | Finding |
|---|---|
| Enough stable daily history | **No.** The state dataset starts 9 September 2025: one full winter. An older state survey adds four, but its occupancy runs a median 5 points higher, so the two cannot simply be joined. |
| A meaningful 7-day target | **Weak.** For acute beds, a model beats the best simple average by 11 to 12% at 1 to 2 days, but by 1.7% at 7 days. |
| Old and new reporting can be combined | **Partly.** The federal dataset's link is retired. An Internet Archive copy has 166 New York hospitals, with no official ID match found. |

The fourth criterion, greater personal motivation, is not something data can settle. State reporting definitions also change on 30 December 2026. Whether that affects the public dataset is unknown.

## Data problems found and handled

- **July 2026 real-time prices:** 19 days are missing from NYISO's main archive. They average $94/MWh, against $52† for the rest of the month, so dropping them would have biased the 2026 results. The official values came from NYISO's newer portal and agree with a rebuild from 5-minute prices.
- **Late files:** the day-ahead prices came after 10:00 on 6 days and the ISO forecast may have on 11. The code falls back to the previous file.
- **Frozen load:** NYISO's official load is stuck in several runs over 11 hours on 5 and 6 May 2025. The load model neither trains on nor is scored on them.

## Risks and unknowns

- **2026 differs from the training years.** A 1,250 MW transmission line into the city [began operating on 13 May 2026](https://www.nyserda.ny.gov/About/Newsroom/2026-Announcements/2026-06-16-Governor-Hochul-Celebrates-Completion-Of-Champlain-Hudson-Power-Express-Project), and new reserve requirements [started in early September](https://www.nysrc.org/wp-content/uploads/2026/11/7.2-2026.11.13.NYISO-Markets-Report-Attachment-7.2.pdf). Neither effect was measured.
- **The archive may move.** NYISO plans to replace the system behind it, with no date found. The newer portal's download API is undocumented. The code can read both.
- **Backtests use final data.** Some prices and loads were corrected later, so a live system will see slightly worse inputs.
- **No licence to republish NYISO data.** Neither raw files nor the daily forecast files, which contain NYISO's Zone J forecast, are in the repository; see [data/README.md](../data/README.md).
  *Added on 28 December 2026:* by the author's decision the middle of that forecast is published for days that are over, on a branch of its own; see [the rules of the test](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site). The raw files and the daily files are still not in the repository.
- **Neither test year is perfectly untouched.**
  - *2025:* earlier checks had used it for other methods, though the short-range forecasts were built from files ending in 2024. The raised bids were added after the 2025 score was known, their size chosen on 2024.
  - *2026:* simple rules and NYISO's look-ahead were scored on it, with fade rates from 2023 and 2024. The audit also ran two throwaway fits and compared weather sources there.
- **Publication delays were logged for one afternoon only.** Look-ahead runs appeared 17 to 18 minutes† after they started, inside the 20 minutes assumed. Stressed days may be slower.

## Next: Phase 1

Most of the study's Phase 1 is in place.

<details><summary>The three steps still to do, and where they stood on 27 December: Python 3.12 open, daily forecast running, the program for first-published files written, but not confirmed as running</summary>

1. Move from Python 3.10, which is past its end of support, to 3.12, in a separate environment: the rules of the 2027 test allow the daily forecasts no package changes until it ends.
2. Keep the daily load forecast running (started 24 December 2026). New days are the only clean test left for it, and for any improved version.
3. Start a daily capture of first-published files now ([notes](daily_run.md#first-versions-of-other-nyiso-files)). NYISO keeps daily files for only about 10 days, and first versions cannot be recovered later.

*Where these stand on 27 December 2026, step 2 on 30 December:*

| Step | Status |
|---|---|
| 1. Python 3.12 | Open: the forecasts and results still use 3.10. GitHub also runs the tests [on Linux with 3.12](../.github/workflows/tests.yml) |
| 2. Daily load forecast | Running since 24 December, [on Amazon](amazon.md) since 30 December, with a [public record](../forecasts/README.md). An [evening](evening_forecast.md) and a [same-day](today_forecast.md) forecast were added on 27 December, each with its own record |
| 3. First-published files | The program and its [set-up](daily_run.md#first-versions-of-other-nyiso-files) are in the repository. Whether its task is running cannot be seen in the repository |

</details>

Built since, beyond this list: a [Linux container](container.md), a [daily run in shadow](shadow_run.md) that writes no official record, the [web page](../demo/README.md) and the [app on Amazon](../app/README.md). None of them forecasts prices or runs the battery. That part has not changed since this report, apart from the code fix of 25 December.
