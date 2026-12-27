# Why a simple correction works

*Plan of 27 December 2026, committed before any result. It explains days that have been seen before, so nothing here chooses, tunes or changes a forecast, and nothing here can confirm one. The frozen model and its [2027 test](../forecasts/README.md) are not touched.*

## The plan

**The question.** Gridcast starts from the forecast of the grid operator, NYISO, and corrects it. A plain correction, one fixed number for each hour of the day, already gives [7.5 of the 14.8 MW](what_each_part_adds.md#by-what-the-forecast-knows) that Gridcast gained at 10:00 in 2025 and 2026.
On 2015 to 2019 it gave 3.0 of 21.7, and in the summers of 2025 and 2026 it cost 8.5. Why does so simple a thing work, why not always, and how much could it give at best?

### What NYISO says about its forecast

This was read before the plan was written, and the predictions below rest on it.

- NYISO "reviews and re-estimates its day-ahead forecasting models prior to June of each year" ([description of the day-ahead load forecast](https://www.nyiso.com/documents/20142/1395789/FERC890aDALFDesc.pdf/a87e4c73-2d59-0d83-d3c0-b31e6c3f7e00), no date).
- There is "one load forecast model for each day of the week and each weather-defined season", with up to four seasons, learnt from "up to four years" of load and weather. The forecasts "do not include transmission losses"
  ([Day-Ahead Scheduling Manual, draft of 2022](https://www.nyiso.com/documents/20142/30555355/M-11%20Day-Ahead%20Scheduling%20Manual%20-%20DER%20Draft_clean.pdf/01f4e3e7-b7d5-53ba-fe1a-5e8f7a7b3509), section 6).

So the operator's model stands still for about a year and is learnt from years that are on average about two years old when it begins. Whatever has changed since then stays in its error until the next refit.

### The arithmetic of a correction

Let $X$ be the miss of one clock hour, load less forecast, over many days. $F$ is its distribution, $m$ its median and $f$ its density. Adding a fixed $c$ to the forecast saves, in mean absolute error,

$$G(c)=E|X|-E|X-c|=\int_0^c\bigl(1-2F(u)\bigr)\,du\;\approx\;f(m)\,\bigl(m^2-(m-c)^2\bigr)=f(m)\,c\,(2m-c).$$

The integral is exact. The last form takes the density as flat between 0 and $c$. Three things follow:

1. **The best is $c=m$ and is worth about $f(m)\,m^2$.** For a bell-shaped miss with standard deviation $\sigma$ this is a share of about $\tfrac12(m/\sigma)^2$ of the mean error. A steady error a third the size of the spread is worth 5%, one half the size about 12%, one a tenth the size nothing that can be seen.
2. **The rule of half.** A correction learnt earlier still helps if today's steady error has the same sign and is more than half as large. If it is less than half, the correction does harm.
3. **Learning costs.** If $c$ misses $m$ by a random $\delta$, the cost is $f(m)\,E\delta^2$. With $n$ days whose misses hang together with correlation $\rho$ from day to day, $E\delta^2$ falls only like $\sigma^2(1+\rho)/\bigl((1-\rho)n\bigr)$. That is why a few dozen numbers can be learnt and many cannot.

### Questions, what is measured, and what is expected

Expected results are written down so that they can turn out wrong.

| | Question | Measured by | Expected |
|---|---|---|---|
| 1 | Does the arithmetic explain the gain? | $G(c)$ from each hour's median and density alone, against the measured gain: 2025 and 2026, 2015 to 2019, and June to August of each | Within 1 MW in all four |
| 2 | Why more in 2025 and 2026 than in 2015 to 2019? | The steady error of each hour divided by the spread, in each year since 2005 | Larger in 2025 and 2026 |
| 3 | How long does the error last? | The gain from a correction learnt on 12 months, used from 0 to 24 months later. The correlation of daily misses up to 800 days apart | Falls slowly within a year, and faster over a refit |
| 4 | When does it change? | The change in the 24 hourly errors from the 60 days before to the 60 days after the start of each month, less what is usual for that month. June against the other eleven | Largest around June |
| 5 | Where does it come from? | The seven explanations below | The model's age |
| 6 | How much can any such correction give? | The best 24 numbers in hindsight, 24 for each season and for each month, and the best that a linear rule could make of all past misses | The fixed correction gets more than half of its best in hindsight. Past misses as a whole allow little more than the present simple rule |

**Seven explanations** for the steady error, and what each would leave behind:

| Explanation | What it would leave behind |
|---|---|
| **The model's age.** Demand at the same weather has moved since the years it learnt from | A stand-in built the same way has the same error: for each hour a regression of load on weekday, holiday and measured temperature, learnt from up to four years, frozen every 1 June. Its error by hour and year follows NYISO's |
| **Losses.** The forecast leaves transmission losses out and the measured load may hold them | Load above the forecast at every hour, in every zone and year, growing with load |
| **Weather forecasts** that are steadily off | Little error left on days when the temperature forecast was right, and an error that differs between forecasts made one to five days ahead |
| **The clock.** Forecast and load shifted against each other | An error that follows the slope of the daily load curve |
| **Rooftop solar** that the model does not know of | An error at midday, growing with the years and larger on sunny days |
| **Caution.** The operator prefers to be too high | Forecasts too high, most of all on the highest days |
| **The city.** Something in New York City alone | No such error in the state's ten other zones |

More than one can be true.

**The best linear rule from past misses** (question 6). Take the daily misses as a stationary series with spectral density $s(\lambda)$. By the formula of Kolmogorov and Szegő the error variance that no linear rule can go below, if it knows the whole past up to the day before, is
$2\pi\exp\bigl(\tfrac1{2\pi}\int_{-\pi}^{\pi}\log s(\lambda)\,d\lambda\bigr)$. At 10:00 only the misses up to two days before are complete, plus the early hours of the day before, so the bound for two days ahead is the relevant one, with the morning counted separately.

### Days, data and measure

- **Days:** 2025 to November 2026 and 2015 to 2019, as in [what each part adds](what_each_part_adds.md), and for questions 2 to 5 also February 2005 to 2020 and 2023 to November 2026. **2021 and 2022 stay closed.** All these days have been looked at before.
- **Data:** NYISO's load as finally published, and its forecast as posted by 10:00 on the day before. For the zones, all eleven.
- **Measure:** mean absolute error in MW an hour. 95% intervals from resampling whole weeks, 4,000 times, as on the other pages.
- **First check:** the program must give the known figures again: 125.4 and 117.7 MW for 2025 and 2026, without and with the mean miss of each hour before 2025.

### What this cannot show

- **What NYISO does.** Its model is not public. The two documents describe it and may be out of date. A stand-in with the same error makes an explanation likely and does not prove it.
- **What a new correction would gain.** Whatever looks good here was found on these days. It would need days not used for it.
