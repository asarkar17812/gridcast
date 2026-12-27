# A correction for mild days: a forward test fixed before 2027 begins

*Fixed on 26 December 2026, before the first day it covers. Anything added later is marked with its date. This page changes nothing in the [2027 test](../forecasts/README.md) of the frozen model: not its
models, its rules, its record or its answer. The daily run does not use the correction.*

**The question.** Does a small weather correction make the frozen forecast better in 2027? It acts only outside June to August and on days for which NYISO forecasts a peak below 8,000 MW. In 2025 and
2026 that was about 73% of all days.

**Why a test, and why now.** The correction helped in 2025 and in January to November 2026, but it was [chosen after seeing both](load_experiments.md), as the best of 25 variants. Such a gain is usually partly luck. Only days that nobody
has seen can tell, and it works mostly in cold weather, so a start after the winter would lose most of a year.

## The correction

The code is [`mild_day.py`](../src/gridcast/mild_day.py). It moves all seven levels of the saved forecast for an hour by the same amount: a quarter of the width of the 90% range, times a sum of five terms, held
between -1 and 1.

| Term | Unit | Weight |
|---|---|---|
| Change of the day's mean temperature in two days | 5 °C | -0.244 |
| Wind | 2 m/s above 4 | 0.188 |
| Cloud | 40 points above 50% | 0.063 |
| Temperature difference between the three stations | 1 °C above 1 | -0.061 |
| Change of the day's mean temperature in one day | 4 °C | 0.007 |

- The weights hold in full at 12 °C or less, fade to zero at 18 °C and have the opposite sign at 24 °C or more. The weather is the National Weather Service forecast known at 10:00 the day before.
- In words: when it has turned warmer, the frozen model tends to expect too much load on a cold day. When it is windy, it expects too little.
- The weights come from one ridge fit on January 2024 to November 2026 and are **not refitted** during the test. The experiments refitted them every month. Fitting once scored about the same and leaves less to go wrong.
- A missing input counts as "no change". Without NYISO's forecast peak the frozen forecast stays as it is.

## What the seen years say

Weights from earlier years only, so 2025 uses 2024, and 2026 uses 2024 and 2025. These figures **confirm nothing**, because the correction was picked for them.

| Against the frozen average | Hours | Range loss, MW | Cut (95% interval) | Mean error, MW | Hours inside the 90% range |
|---|---|---|---|---|---|
| 2025 | 8,749 | 29.91 → 29.43 | 1.6% (0.6 to 2.7) | 102.6 → 101.0 | 90.0 → 90.7% |
| January to November 2026 | 8,016 | 34.86 → 34.16 | 2.0% (0.2 to 4.0) | 119.4 → 117.1 | 88.7 → 90.0% |
| Both, only days it may change | 12,181 | 23.71 → 22.91 | 3.4% (1.5 to 5.3) | 81.3 → 78.6 | 90.1 → 91.4% |

**It does nothing for summer,** where the frozen model has no clear lead over the operator's forecast. Without the guard the same terms made summer 2026 worse. Over all hours the average forecast ran 2.8 MW too high before and 7.5 MW after,
because the summer's excess is no longer offset by the rest of the year.

## The test

1. **When:** once, after the final score of the 2027 test has been saved, so not before 1 March 2028. Until then the corrected forecasts of 2027 are neither made nor scored.
2. **Which days:** the 51 whole weeks from Monday 4 January to Sunday 26 December 2027, all year, although June to August cannot differ. Only days whose `main` forecast counts in the 2027 test, with the same hours left out and the same load
   files as its final score. The forecast and the inputs must match their checksums in the public [ledger](../forecasts/ledger.jsonl), which were uploaded before the day began.
3. **Enough data:** at least 300 days, and at least 200 on which the correction applies. Otherwise the result is "incomplete" and the comparison ends.
4. **Loss:** range loss, the mean pinball loss over the seven levels, summed by week. The opponent is the frozen average as saved.
5. **Claim:** the correction is better. With weekly losses $a_w$ (corrected) and $b_w$ (average) over $n$ weeks and $d_w=a_w-b_w$, it holds if

$$\frac{-\sum d_w}{1.07\sqrt{\tfrac{n}{n-1}\sum (d_w-\bar d)^2}}\ge 2.242$$

This is the formula and the first boundary of the [comparison of one model with three](v2_2027_rule.md), for 51 weeks. With fewer weeks it is the matching value of Student's t.

**What follows**

- **It holds:** the correction may be used in the next version, on top of the average it was made for.
- **The estimated gain is zero or less:** it is dropped.
- **Anything else** is "not shown", and the comparison runs on to Sunday 31 December 2028 (104 weeks), if the daily run goes on unchanged. That second look is the last. It is read once, on or after 1 March 2029, with at least 300 days and
  200 changed days in 2028 as well, and with the second boundary of the other comparison: 2.27, 2.21 or 2.16 if the first year holds 0.29, 0.5 or 0.64 of $\sum(d_w-\bar d)^2$, and [as worked out there](v2_2027_rule.md#added-before-the-first-day)
  in between. If the claim fails there, the correction is dropped.

**The result is reported whatever it is,** with its mean error, its coverage and its excess. None of these decides.

## What this can and cannot show

- **How likely is an answer?** In a simulation from the weeks of 2025 and 2026:

| If the true gain is | it is shown at the first look | by the second |
|---|---|---|
| nothing | 1% | 3% |
| 0.9%, half of what was seen | 12% | 28% |
| 1.3% | 26% | 56% |
| 1.7%, about all that was seen | 48% | 84% |

  "Nothing" passes in up to 5% if weeks hang together for two months instead of one.
- **It is weaker than a saved forecast,** because no file of the corrected forecast exists before each day. It is stronger than a model fitted again: five published numbers and files with public checksums leave nothing to choose.
- **It says nothing about the weather-driven model alone.** If that model replaces the average, the correction would need a new test on it.
- **It is a second extra question to the same year.** The two comparisons are answered one by one, without a correction for asking twice. Neither can change the answer of the 2027 test.
- **It counts only if this page, the correction and the script were on the public main branch before 1 January 2027,** by the time GitHub gives the upload.

## The script

[`compare_2027.py`](../scripts/compare_2027.py) makes both comparisons, once, and writes the result to a file before showing anything. It refuses to run early, with other code, or if it cannot reproduce the loss of the average and of the simple
rule in the final score. On 25 to 27 December 2026, all practice days, it made the saved average again exactly and the correction moved the forecast by -34 to +72 MW. Nothing was scored.

| File | SHA-256, line endings normalised |
|---|---|
| `src/gridcast/mild_day.py` | `c2bf1e97a1ca5d3a902d00d684ea32c3ef3165b1584436a96fd55cf2f5465a0f` |
| `scripts/compare_2027.py` | `2b7e65c1e7b0c64644f291e9587adaeb9109a7a23b6246d006bc538e18396c5d` |

The script may be repaired until it is used, with a note and the date here. The correction, the days, the loss, the formula and the boundaries stay as they are.

```powershell
.venv\Scripts\python scripts/compare_2027.py --rehearse
.venv\Scripts\python -m pytest tests/test_mild_day.py tests/test_compare_2027.py -q
```
