# Phase 0 feasibility report

*24 December 2026, updated the same day with the 1 to 4 hour price test and the finished load model. All battery figures are simulated energy-market cash flow, not achievable profit.*

*"The study" below is an earlier planning document that proposed this project, compared it with a healthcare alternative and set the go/no-go criteria. It is not in the repository. Figures marked † come from one-off analyses whose code is not in the repository either.*

## Decision

**Go with Gridcast, but change its central bet.** It passes all five go/no-go criteria. Healthcare has no hard blocker, but it is weaker on history and stability, and a model adds little at its seven-day target.

The change: do not build the project around a price forecast that makes a battery money. A day ahead, no model we tried clearly beat the published price. One to four hours ahead, our forecast was more accurate, but it did not provably earn more than simply bidding a little higher.

Lead with what the evidence supports: a correction of the grid operator's own load forecast that cuts its error by about 8% (4 to 13%, though not in heat waves), price ranges that cover close to what they claim, and a battery simulator that shows when a forecast is and is not worth having.

## Go/no-go criteria

| Criterion from the study | Result | Evidence |
|---|---|---|
| Two years of price and load | **Pass** | 34,320 of 34,320 hours, January 2023 to November 2026 |
| Weather features without future information | **Pass** | Archived National Weather Service forecasts for every hour; upload times checked for all but 2 bulletins |
| Acceptable Zone J price coverage | **Pass** | Complete after filling 19 missing days from NYISO's second archive |
| Reproducible local backtest | **Pass** | NYISO data in about 15 s, backtest in about 7 s |
| Battery evaluated on realised prices | **Pass** | Four policies scored for 2023 to 2026 against perfect foresight |

## What the tests show

Models were trained on earlier data and scored on 2025, or on 2026 where stated. Brackets are 95% intervals. They cover variation within the scored year only, and run slightly narrow because a few extreme days dominate.

### Load: a real gain on ordinary days, none in heat waves

The load model is now built, frozen, and scored once on January to November 2026. Forecasts are made at 10:00 the day before.

| Mean error, MW | 2025 (development) | 2026 (test) |
|---|---|---|
| ISO forecast as published | 121 | 130 |
| ISO forecast with its recent bias removed | 111 | 129 |
| Stronger simple rule, no model | 108 | 125 |
| **Our model** | **103** | **119** |

- **It cuts the operator's error by about 8%** (4 to 13%), not the 14% first measured on 2025. That year the operator's forecast ran steadily low, so simple bias removal supplied more than half of the gain.
- **Against the stronger simple rule the gain is 4.4%** (3 to 6%).
- **Outside summer it is 13%; in June to August there is no measurable gain** (-5 to +8%), both against the operator's forecast with its recent bias removed. In the 5% of hours with the highest forecasts, its error was about 7% larger than that of the bias-corrected operator forecast (interval from 16% larger to equal).
- **It needs the operator's forecast.** A plain model without it had a 50% larger error than the operator in 2025. Our model also runs about two and a half hours after the operator's file appears.
- **Its 90% range covered 89% of hours**, but 75% on the 14 days with a forecast peak of 9,000 MW or more.

Full results, limits and causes are in the [load model notes](load_model.md).

### Price: the day-ahead price is hard to beat

- Mean error is $16.92/MWh for the day-ahead price and $17.05 with our model's adjustment. Nine other linear specifications† did not clearly beat it either. Richer models are untested.
- **Price ranges are feasible.** Simple 90% ranges that scale with the day-ahead price covered 88% of 2025 hours. Ranges around it in dollars covered 75%, and ranges built on raw prices 71%, because prices nearly doubled after 2024. The choice among the three was made on 2025, so 88% may flatter it.

### Battery: the untapped value is in the next few hours

20 MWh / 10 MW, no wear cost, share of perfect foresight:

| Policy | 2025 | 2026 (Jan to Nov) |
|---|---|---|
| Plan on last known prices | 30% | 24% |
| Fixed daily schedule | 44% | 34% |
| Plan on 28-day average prices | 44% | 41% |
| **Plan on day-ahead price** | **61%** | **57%** |

Re-planning every hour, 2025 only:

| What the planner knows | Share |
|---|---|
| Day-ahead prices plus a simple update from recent prices | 61% |
| The next 2 hours exactly | 84% |
| The next 3 hours exactly | 97% |

- The last two rows use knowledge nobody has. Bids close 75 minutes before the hour, so "the next 3 hours" means prices up to 4.25 hours away.
- Wear cost matters a lot. The tables assume none. At $10/MWh on both charging and discharging, the day-ahead plan drops from 57% to 41% in 2026, and it earned only $21k in all of 2023.

### Can a real 1 to 4 hour price forecast capture that value?

**Only a little, and not provably more than a simple rule.** We built forecasts on 2023 and 2024 using only what was public when bids closed, froze them, and scored them once on 2025. They were more accurate than the day-ahead price at every hour: mean error $14.61 against $16.85/MWh for the hour being bid for, and $16.04 against $16.86 four hours later.

The battery was run in two ways. A **fixed schedule** commits an amount for each hour. **Price bids** commit a selling and a buying price, and the battery then follows actual 5-minute prices.

| 2025, no wear cost | Earnings | Gain over day-ahead prices only |
|---|---|---|
| Fixed schedule, day-ahead prices only | $446k | |
| Fixed schedule, our forecast | $450k | +0.9% (-2.4 to +4.8) |
| Price bids, day-ahead prices only | $532k | |
| Price bids, both bids raised 15%, no forecast | $541k | +1.7% (-2.3 to +6.3) |
| **Price bids, our forecast** | **$556k** | **+4.5% (+1.7 to +8.2)** |
| Price bids, next 5 hours known exactly | $835k | +57% |

- **The forecast holds real information.** Giving each day another day's forecast turned the gain into a loss of about 5%, in all 150 trials†.
- **But it does not clearly beat a tuned simple rule.** Against bids raised by a flat 15% (chosen on 2024), its edge is +2.8% (-0.4 to +5.8). At $5/MWh wear cost it is +0.9% (-3.3 to +5.1).
- **It depends on a few days.** The best five days supply 57% of the gain. One year can only just detect an effect this small.
- **Price bids look better than a fixed schedule, but that is not established.** They earned 19% more in 2025 (-11 to +58%). If the battery responds five minutes late, the difference is about 2%.
- **A fault in the bidding code was corrected on 25 December 2026, after these runs.** At negative prices it could pick a worse move than the best one. Rerunning 2024 and 2025 with the corrected code changed none of the saved figures.

**NYISO publishes its own look-ahead**, about 2.5 hours long, with an archive from December 2025. At bid close it covers only the hour being bid for, and on its own it adds nothing to price bids. Extended to the next four hours with our fade rule, it raised earnings from $462k to $526k (+13.8%, +2.9 to +24.2) from December 2025 to November 2026.

- About half of that gain comes from two days†, and other reasonable fade rules gave between -1% and +9%†.
- Its edge over raised bids is +7.7% (-1.8 to +16.4), so it is promising but unproven.
- In a fixed schedule it lost 22%, because it overshoots and our rule fades it too fast in the first hour.

## Changes to the study's plan

1. **Reframe the research question.** From "does better probabilistic forecasting improve control?" to "when is a forecast worth more than a well-tuned simple rule?" The first answer is "rarely, so far", which is a credible result to present.
2. **Add three benchmarks.** The day-ahead price, the bias-corrected ISO load forecast, and a battery that raises its bids by a fixed share with no forecast. Beating persistence alone proves little.
3. **Model price relative to the day-ahead price**, not in raw dollars.
4. **Use the National Blend of Models for weather.** Open-Meteo's `previous_day1` contains future information for 68% of hours at our decision time. Its ECMWF runs before 12 November 2024 were produced after the fact.
5. **Do not use previous-day persistence for day-ahead forecasts.** At 10:00 it needs hours that have not happened yet for 15 of 24 hours.
6. **Do not simulate day-ahead bidding on known prices.** [NYISO's tariff](https://nyisoviewer.etariff.biz/ViewerDocLibrary/MasterTariffs/9TariffSections/MST%204.2%20FID1645%20clean_26177.htm) (Services Tariff, 4.2) closes bids at 05:00 the day before. File timestamps put the ISO forecast around 07:30 and prices around 09:32.
7. **Pick and justify a wear cost early.** It changes the ranking of policies.
8. **Label what the simulation leaves out.** Real storage settles about every 5 minutes at its own grid connection, not at the zone price. It can also earn reserve income, which is not modelled: a rough estimate† adds $168k to the fixed schedule in 2025 but only $63k to price bids, enough to reverse their order.
9. **Plan for a paid AWS account** if there is a public demo. A new account's free plan ends after six months at most.

## Why not healthcare

| Study criterion | Finding |
|---|---|
| Enough stable daily history | **No.** The state dataset starts 9 September 2025: one full winter. An older state survey adds four winters, but its occupancy runs a median 5 points higher and it cannot simply be joined on. |
| A meaningful 7-day target | **Weak.** For acute beds, a model beats the best simple average by 11 to 12% at 1 to 2 days, but by 1.7% at 7 days. |
| Old and new reporting can be combined | **Partly.** The federal dataset's link is retired. An Internet Archive copy has 166 New York hospitals, with no official ID match found. |
| Greater personal motivation | Not something data can settle. |

State reporting definitions also change on 30 December 2026. Whether that affects the public dataset is unknown.

## Data problems found and handled

- **July 2026 real-time prices:** 19 days are missing from NYISO's main archive. They average $94/MWh, against $52 for the rest of the month, so dropping them would have biased the 2026 results. The official values came from NYISO's newer portal and agree with a rebuild from 5-minute prices.
- **Late files:** the day-ahead prices came after 10:00 on 6 days and the ISO forecast may have on 11. The code falls back to the previous file.
- **Frozen load:** NYISO's official load is stuck in several runs over 11 hours on 5 and 6 May 2025. The load model neither trains on nor is scored on them.

## Risks and unknowns

- **2026 differs from the training years.** A 1,250 MW transmission line into the city [began operating on 13 May 2026](https://www.nyserda.ny.gov/About/Newsroom/2026-Announcements/2026-06-16-Governor-Hochul-Celebrates-Completion-Of-Champlain-Hudson-Power-Express-Project), and new reserve requirements [started in early September](https://www.nysrc.org/wp-content/uploads/2026/11/7.2-2026.11.13.NYISO-Markets-Report-Attachment-7.2.pdf). Neither effect was measured.
- **The archive may move.** NYISO plans to replace the system behind the current archive, with no date found. The newer portal's download API is undocumented. The code can read both.
- **Backtests use final data.** Some prices and loads were corrected later, so a live system will see slightly worse inputs.
- **No licence to republish NYISO data.** Neither raw files nor the daily forecast files, which contain NYISO's Zone J forecast, are in the repository; see [data/README.md](../data/README.md).
- **Neither test year is perfectly untouched.** Earlier checks had already used 2025 for other methods, though the short-range forecasts were built from files ending in 2024. On 2026 we scored simple rules and NYISO's look-ahead, whose fade rates come from 2023 and 2024. The audit also ran two throwaway fits on 2026 and compared weather sources there. The raised-bid benchmark was added after the 2025 score was known, using 2024 to choose its size.
- **Publication delays were logged for one afternoon only.** Look-ahead runs appeared 17 to 18 minutes after they started, inside the 20 minutes assumed. Stressed days may be slower.

## Next: Phase 1

Most of the study's Phase 1 is in place: ingestion, checksummed raw files, Parquet tables, posting-time checks and tests. Still to do:

1. Move from Python 3.10, which is past its end of support, to 3.12. The daily forecasts must stay on 3.10 until the 2027 test ends, because its rules allow no package changes, so this needs a separate environment.
2. Keep the daily load forecast running (started 24 December 2026). New days are the only clean test left for it, and for any improved version.
3. Start a daily capture of first-published files now. NYISO keeps daily files for only about 10 days, and first versions cannot be recovered later. The program is `scripts/capture_nyiso.py` ([notes](daily_run.md#first-versions-of-other-nyiso-files)). It covers the days from when its scheduled task is set up.
