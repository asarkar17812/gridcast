# Evening forecast: each hour of today's load by itself?

*Plan of 27 December 2026, committed before any result of it. Exploratory: 2025 and January to November 2026 have been looked at many times. The frozen model, its [2027 test](../forecasts/README.md), the [evening](evening_forecast.md) and the [same-day forecast](today_forecast.md) are not touched by this page.*

**The question.** The evening forecast corrects the forecast of 10:00 with one weight on the mean of today's misses. [Another study](structure.md) gave each known hour its own weight instead. On 2015 to 2019, years the model had never seen, that cut the range loss by 3.5% (2.4 to 4.5), and on 2025 and 2026 by 5.4% (3.6 to 7.2).
Neither side of that comparison had the [bulletin of 19:00](fresher_bulletin.md), which the evening forecast uses now. This page runs the proposal once more, unchanged, with that bulletin and against the evening forecast as it runs today.

[Range loss and the other terms](all_cases.md#words-used-here) are explained on another page. Brackets are 95% intervals from resampled weeks.

## The plan

### One version

The settings are those of the other study, chosen there on 2011 to 2014. Nothing is tuned here.

- **What is known at 21:00** for day D: the misses of the forecast of 10:00 (the frozen average) in the hours 00:00 to 19:00 of the day before, in all 24 hours of the day before that, and the mean miss of each of the five days before. A miss is measured in quarters of the forecast's 90% range and held within 3.
- **A gain for each.** For every hour of day D a ridge regression, weighted by the range, gives an intercept and one gain for each known miss. The penalty is 100 times the mean weight, with the intercept free. It learns from 2011 to 2019, forecast by the other study's stand-in for the model, and from January 2024 on. It is
  fitted again every month, on days that ended at least two days before the month. The seven levels move together, by at most 3 quarters.
- **A missing hour takes the miss of the hour before,** in the order of the hours from 00:00 two days before to 19:00 the day before. With no earlier hour it counts as no miss. A day's mean is taken over the hours it has. This is the other study's repair, used here both when the gains learn and when they forecast.
- **The weather news stays as it is today:** the four terms that compare the bulletin of 19:00 with the one used at 10:00, on top of the forecast moved by the gains, with ridge weights fitted again every month and a move of at most 1 quarter.
- **The two load terms of today's evening forecast are left out,** since the gains take their place. The two weather corrections of 10:00 are added unchanged.

### Against

The evening forecast as it runs today: forecast E of the [fresher-bulletin study](fresher_bulletin.md), with its weights fitted again every month. Both sides see the same bulletins and the same load.

### The rule

The new evening forecast passes if all three hold on 2025 and January to November 2026:

1. Its range loss is lower in all ten cases: both years, the four seasons and the four levels of NYISO's forecast peak.
2. The 95% interval of the cut is above zero over all hours and in June to August.
3. The cut over all hours is at least 2%.

### The same-day forecast must not suffer

The same-day forecast starts from the evening forecast, so a change there reaches it. It is run as it is today, with its own terms and the bulletin of 04:00 and with weights fitted again every month, once on top of the new evening forecast and once on top of today's. On the hours from 06:00:

- the cut over all hours and the cut in June to August must be above zero, and
- in none of the ten cases may the interval lie wholly below zero.

### What follows

- **Both hold:** the new evening forecast is proposed to the author, to run from the evening forecast's first day that counts, 1 January 2027. Before that its gains and weights are fitted once from all days to November 2026, the same-day forecast's weights are fitted again on top of it, the work is checked independently, and both pages
  get a dated section that says what changed.
- **The first fails:** nothing changes, and no second version is tried on these years.
- **The first holds and the second fails:** nothing changes now.

### Shown, and deciding nothing

Against the evening forecast with its published weights, which were fitted on these same years. Against the forecast of 10:00 and the simple rule made at 21:00. By block of six hours. With gains that learn from 2024 on alone. With the hour of 19:00 missing. The share of hours inside the 90% range.

### Not tried here

A gain for every hour in the same-day forecast, new weights for the three parts at 10:00, and any other penalty, cap or input.

## What this cannot show

- **How it does live.** The load here is NYISO's later version. At 21:00 the forecast sees the load as first published, and the gains lean on the last hours.
- **Anything new about 2025 and 2026.** These years have been looked at many times. The evidence from years not seen before is that of the [other study](structure.md), on 2015 to 2019.
- **That the old years are like today.** They are forecast by a stand-in for the model, with older weather bulletins.
