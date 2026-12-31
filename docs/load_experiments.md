# Weather corrections for next-day NYC load

*First published on 26 December 2026. Exploratory: both periods had been looked at before. The [frozen forecast](../forecasts/README.md) and its 2027 evaluation are unchanged. Shortened and given a figure on 31 December 2026; no result was changed.*

**A small correction from the weather forecast lowered the errors in both years, but for 2026 that is not established.** On cool days it may be enough to know whether it gets warmer or colder over two days. In 2026 the gain of these corrections came from a few winter weeks.

<img src="images/load_experiments.svg" width="820" alt="Chart. The gain of 2026 came from a few winter weeks. Correction from the two-day change in temperature: how much lower the range loss was. Both years had been seen before. 2025: All hours: 1.200%. Without the best month: 0.718%. Without the three best weeks: 0.761%. January to November 2026: All hours: 0.809%. Without the best month: −0.031%. Without the three best weeks: −0.114%.">

These experiments put a small correction on top of Gridcast's [load model](load_model.md), which forecasts New York City's electricity load for each hour of the next day. The *trend* uses the change in temperature over two days, on days cool enough for heating.

- **Trend against the frozen model:** the mean absolute error (MAE) falls by 1.241% in 2025 and by 0.868% (−0.422% to +2.401%) in January to November 2026.
- **Trend against only its sign,** warmer or colder: no difference could be shown.
- *Range loss* and other words are explained [here](words.md).

## Walk-forward results

All values are MW. Lower is better. Range loss averages pinball loss over the seven published quantiles. The reference is the archived three-model average. Each column uses the same usable hours for all methods, 8,749 in 2025 and 8,016 in January to November 2026.

| Correction | 2025 MAE | 2025 range loss | 2026 MAE | 2026 range loss |
|---|---:|---:|---:|---:|
| Frozen | 102.6 | 29.91 | 119.4 | 34.86 |
| Morning errors | 102.8 | 29.96 | 118.6 | 34.65 |
| Recent error history | 102.8 | 29.97 | 118.4 | 34.63 |
| Regional model including other zones | 104.3 | 30.24 | 118.5 | 34.60 |
| Wider ranges on high-load days (peak) | 102.6 | 30.00 | 119.4 | 34.81 |
| Temperature changes alone | 102.8 | 29.99 | 118.9 | 34.78 |
| Heating | 101.4 | 29.55 | 118.4 | 34.59 |
| Heating change only (one day) | 102.1 | 29.75 | 119.2 | 34.79 |
| Heating trend only (two days) | 101.4 | 29.55 | 118.3 | 34.57 |
| Heating sign only (two days) | 101.7 | 29.62 | 118.6 | 34.65 |
| Temperature changes with opposite signs for heating and cooling | 100.6 | 29.35 | 119.0 | 34.81 |
| Signed weather | 99.5 | 28.97 | 118.0 | 34.59 |
| Guarded weather, chosen after seeing both periods | 100.8 | 29.37 | 117.1 | 34.17 |

### How much does heating depend on a few weeks?

The three continuous heating variants **lose their 2026 range loss advantage without January**. In 2025 the gains stayed positive under both checks. Dropping December in 2025 and January in 2026 gave the lowest gain in each period.

| Period | Heating inputs | All usable hours | Lowest gain after dropping one month | Gain after dropping the three best weeks |
|---|---|---:|---:|---:|
| 2025 | Both | +1.187% | +0.670% | +0.722% |
| 2025 | One day | +0.523% | +0.249% | +0.288% |
| 2025 | Two days | +1.200% | +0.718% | +0.761% |
| Jan–Nov 2026 | Both | +0.755% | −0.080% | −0.190% |
| Jan–Nov 2026 | One day | +0.177% | −0.097% | −0.244% |
| Jan–Nov 2026 | Two days | +0.809% | −0.031% | −0.114% |

- **How it is counted.** The forecasts stay fixed, and the same hours are removed from both scores. The three best weeks, Monday to Sunday, are those with the largest savings for each variant. For the original and two-day models in 2026 they began on 12 January, 19 January and 2 February.
- **What it does not say.** Leaving out the best weeks removes the strongest evidence for heating, so the reduced scores do not estimate future performance.

### Is one temperature change enough?

Perhaps. The original heating model uses the changes over one and two days, and its 2026 MAE gain was 0.8% (95% interval −0.5% to +2.3%). The two-day change alone gave similar results, the one-day change alone helped less. These scores do not establish that the simpler two-day model beats the original one.

### Does the size of the two-day change help?

**All four paired 95% intervals include zero.** The trend had slightly lower losses than its sign alone in both periods, but the data leave open a small advantage and a small disadvantage.

| Period | Metric | Sign loss minus trend loss in MW (95% interval) | Reduction relative to sign (95% interval) |
|---|---|---:|---:|
| 2025 | MAE | +0.336 (−0.102 to +0.786) | +0.330% (−0.098% to +0.821%) |
| 2025 | Range loss | +0.073 (−0.048 to +0.198) | +0.245% (−0.164% to +0.683%) |
| Jan–Nov 2026 | MAE | +0.318 (−0.419 to +1.101) | +0.268% (−0.358% to +0.959%) |
| Jan–Nov 2026 | Range loss | +0.072 (−0.156 to +0.324) | +0.208% (−0.444% to +0.961%) |

<details><summary>How the sign rule was fitted and compared</summary>

- **The rule.** Every trend setting stays fixed. The two-day change divided by 5 °C is replaced with −1, 0 or +1 for cooling, no change or warming, and multiplied by the same heating weight.
- **The fit.** Each slope is fitted separately on the same monthly history, with the same ridge penalty, target scaling, clipping and missing-value handling. Neither model was retuned.
- **The hours.** Both models are scored on the same 8,749 and 8,016 hours, including days when the heating weight is zero.
- **The intervals.** Each of 4,000 bootstrap draws samples the same New York Monday–Sunday weeks for both models, with replacement. The absolute difference divides total savings by the sampled hour count. The relative reduction divides by the sign rule's sampled total loss. The intervals use the 2.5th and 97.5th percentiles of these paired draws.

</details>

### Why keep a fallback?

**Signed weather made summer worse.** I chose it on 2025 after exploring several feature sets. In 2026:

- MAE outside June–August fell from 90.0 to 86.5 MW, and in summer it rose from 196.4 to 201.0 MW.
- In the top 5% of hours by NYISO forecast, MAE rose from 324.7 to 348.9 MW and 90% coverage fell from 82.3% to 78.3%.

**The guard.** I then tried keeping the frozen forecast throughout June–August and on any day with a forecast peak of at least 8,000 MW or a missing peak.

- This left the top 5% unchanged in both samples. It reduced overall MAE by 1.8% in 2025 and 1.9% in 2026.
- In 2026 overall 90% coverage moved from 88.7% to 90.0%, but average overprediction grew from 8.6 to 13.3 MW.
- It leaves the summer problem open.

**It is exploratory.** The project had already studied 2026, and I used 2024–25 residual correlations during development. The script reports paired intervals from 4,000 Monday–Sunday week resamples. They omit model selection uncertainty across 22 initial variants and three follow-ups. A fresh prospective comparison is needed. Its [rule](mild_day_2027.md) was fixed before 2027 began.

## How the correction works

<details><summary>The fit, the inputs and the limits on the shift</summary>

- **Fit:** start with 2024 out-of-sample forecasts. Refit each month on usable hours strictly before the first day minus two days. Earlier months of the scored year join the training set as time advances. Past load uses final NYISO data under the project's [availability assumptions](load_model.md).
- **Regression:** actual minus forecast median, divided by one quarter of the 90% interval width, on the selected features. Clip inputs and target to ±3. Use ridge regression without an intercept, adding 2,400 to the diagonal of the feature cross-product matrix. Cap the predicted shift at one quarter of the interval width and add it to all quantiles.
- **Heating** uses changes in daily mean forecast temperature from one and two days earlier, divided by 4 and 5 °C respectively. Multiply both by a weight that is one at or below 12 °C and falls linearly to zero at 18 °C.
- **Signed weather** adds wind, cloud cover and temperature spread across sites. All five weights reverse sign above 18 °C, reaching −1 at 24 °C. Missing feature values contribute zero.
- **Separate experiments** use recent errors through 08:00 on the prior day, adjust interval widths, or fit per-hour models with and without neighboring zones. The latter use the latest file dated for each zone and hour among files posted by 10:00 New York time the previous calendar day.

</details>

## Reproduce

Use the private silver inputs from [the load backtest](load_model.md#reproduce) and the forecast archives from running load_check.py for 2024, 2025 and 2026.

~~~powershell
.venv\Scripts\python scripts/load_experiments.py --year 2025 --regional
.venv\Scripts\python scripts/load_experiments.py --year 2026 --regional
.venv\Scripts\python -m pytest tests/test_load_experiments.py -q
~~~

The [experiment script](../scripts/load_experiments.py) prints the scores, the paired trend versus sign intervals and the heating sensitivity checks. Omit --regional to skip the three slower per-hour fits. It saves nothing, so apart from the frozen forecast's own scores the figures above are not in `data/audit`.
