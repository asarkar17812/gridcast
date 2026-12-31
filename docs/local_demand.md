# Demand in each community district

## The checks, written down before the first one was run (31 December 2026)

What is made: Gridcast's forecast for the city, split over the 59 community districts for each hour. The size of each district comes from measured
use by ZIP code and month (New York's Utility Energy Registry), from the city's reports on large buildings (Local Law 84) and from tax lots (PLUTO).
The hours come from the national laboratories' building models (ResStock, ComStock), fitted to the city's own hourly total.

1. **Size, on months it hasn't seen.** Fit on October 2023 to June 2025. For July 2025 to June 2026, the share of each ZIP code area in the city's
   measured use, each month. Beside it: (a) by floor area, (b) by residents, (c) each area's share of the twelve months before. Miss: the sum of
   all absolute differences as a share of the city's use, and the median area's difference in percent.
2. **Size, on places it hasn't seen.** Each ZIP code area estimated from its buildings alone, with that area left out of the fit. And pairs of
   neighboring areas, measured only together and split by their buildings: how far off is the split? This is what happens inside a ZIP code
   that lies in two districts.
3. **Hours.** No measured use by hour is public for any part of the city. Con Edison publishes in which of four windows (11 to 15, 14 to 18, 16 to 20,
   19 to 23) each of its neighborhood grids peaks in summer (lists of 2022 and 2024), and how high each peak was expected to be (2022). For the
   hottest weekdays: does the hour of the highest estimate fall into the published window? Beside it: every area with the city's own shape.
   And how far is the estimated peak from the published one?
4. **Peak hour by ZIP code.** The registry also gives each area's part in the hour of the state's highest use (the capacity tag). The same comparison
   as in 1, for that hour.

Nothing is changed after seeing 3 and 4 without saying so here.
