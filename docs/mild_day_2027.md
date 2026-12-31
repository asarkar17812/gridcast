# A correction for mild days: a forward test fixed before 2027 begins

*Fixed on 26 December 2026, before the first day it covers. Anything added later is marked with its date. This page changes nothing in the [2027 test](../forecasts/README.md) of the frozen model: not its
models, its rules, its record or its answer. The daily run does not use the correction.*

**The question.** Does a small weather correction make the frozen forecast better in 2027? It acts only outside June to August and on days for which NYISO forecasts a peak below 8,000 MW for New York City. In 2025 and
2026 that was about 73% of all days.

**Why a test, and why now.** The correction helped in 2025 and in January to November 2026, but it was [chosen after seeing both](load_experiments.md), from 25 variants. Such a gain is usually partly luck. Only days that nobody
has seen can tell, and it works mostly in cold weather, so a start after the winter would lose most of a year.

*Added on 28 December 2026, before the first day it covers:* Gridcast's [forecast of record](combined_2027.md) for 2027 uses a correction with these five terms, with weights learnt on its own misses. This test is not touched by that. It still asks whether the correction as fixed below, with the weights below, makes the frozen forecast better, and its answer changes nothing during 2027.

## The correction

It moves all seven levels of the saved forecast for an hour by the same amount: a quarter of the width of that hour's 90% range, times a sum of five terms. The sum is held between -1 and 1.

| Term | Divided by | Weight |
|---|---|---|
| Mean temperature of the day less that of two days before | 5 °C | -0.244 |
| Wind in the hour less 4 m/s | 2 m/s | 0.188 |
| Cloud in the hour less 50 points | 40 points | 0.063 |
| Largest temperature difference between the three stations in the hour, less 1 °C | 1 °C | -0.061 |
| Mean temperature of the day less that of the day before | 4 °C | 0.007 |

- Each term is first multiplied by a sign that depends on the day's mean temperature: 1 at 12 °C or less, falling evenly through 0 at 18 °C to -1 at 24 °C or more. It is then held between -3 and 3.
- The weather is the National Weather Service forecast known at 10:00 the day before, averaged over Central Park, LaGuardia and JFK. The means of the two earlier days are the forecasts made for those days, not measurements.
- If this text and [`mild_day.py`](../src/gridcast/mild_day.py) differ, the file with the checksum below decides.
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
   files as its final score. The forecast and the inputs must match their checksums in the public [ledger](../forecasts/ledger.jsonl), which were uploaded before the day began. Days whose files are lost or do not match are left out and reported.
3. **Enough data:** at least 300 days with a usable hour, and at least 200 of them outside June to August with a forecast peak below 8,000 MW. Otherwise the result is "incomplete" and the comparison ends.
4. **Loss:** range loss, the mean pinball loss over the seven levels, summed by week, Monday to Sunday. A week without a usable hour is left out. The opponent is the frozen average as saved.
5. **Claim:** the correction is better. With weekly losses $a_w$ (corrected) and $b_w$ (average) over $n$ weeks and $d_w=a_w-b_w$, it holds if

$$\frac{-\sum d_w}{1.3\sqrt{\tfrac{n}{n-1}\sum (d_w-\bar d)^2}}\ge 2.242$$

The boundary is for 51 weeks. With fewer it is the matching value of Student's t. Formula and boundary are those of the [comparison of one model with three](v2_2027_rule.md), except for the factor, which is 1.07 there. The gains of this
correction hang together over several weeks, as the weather does (correlation 0.25 to the next week and 0.37 to the one after). With 1.3 a correction without any gain passes in at most 2.3% of simulated cases, even if whole quarters of a year are
drawn together. With 1.07 it would be 6.7%.

**What follows**

- **It holds:** the correction may be used in the next version, on top of the average it was made for.
- **The estimated gain is zero or less:** it is dropped.
- **Anything else** is "not shown", and the comparison runs on to Sunday 31 December 2028 (104 weeks). That second look is the last. If the claim fails there, the correction is dropped.

**The second look** is made once, on or after 1 March 2029. Until then no corrected forecast of 2028 is made or scored. The days, load files and second boundary are those [laid down for the other comparison](v2_2027_rule.md#added-before-the-first-day),
with the factor 1.3. The minimum of 300 and 200 days then applies to 2028. If the daily run ends before December 2028, or its frozen files change before the end of that year, there is no second look and the correction is dropped.

**The result is reported whatever it is,** with the mean error, the coverage and the average excess of both forecasts. None of these decides.

## What this can and cannot show

- **How likely is an answer?** In a simulation from the weeks of 2025 and 2026, drawn in blocks of eight:

| If the true gain is | it is shown at the first look | by the second |
|---|---|---|
| nothing | 1% | 2% |
| 0.9%, half of what was seen | 6% | 16% |
| 1.3% | 13% | 37% |
| 1.7%, about all that was seen | 28% | 68% |

So "not shown" is the likely answer, and it does not mean "no gain".

- **It is weaker than a saved forecast,** because no file of the corrected forecast exists before each day. It is stronger than a model fitted again: five published numbers and files with public checksums leave nothing to choose.
- **It says nothing about the weather-driven model alone.** If that model replaces the average, the correction would need a new test on it.
- **It is a second extra question to the same year.** The two comparisons are answered one by one, without a correction for asking twice. Neither can change the answer of the 2027 test.
- **It counts only if this page, the correction and the script were on the public main branch before 1 January 2027,** by the time GitHub gives the upload.

## The script

[`compare_2027.py`](../scripts/compare_2027.py) makes both comparisons, once, and writes the result to a file before showing anything. It refuses to run early, with other code, or if it cannot reproduce the loss of the average and of the simple
rule in the final score. On 25 to 27 December 2026, all practice days, it made the saved average again exactly and the correction moved the forecast by -34 to +72 MW. Nothing was scored.

| File | SHA-256, line endings normalised |
|---|---|
| `src/gridcast/mild_day.py` | `9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778` |
| `scripts/compare_2027.py` | `47cabe18e3e03f50134f929a7131745bbe32f54b8a2a9dd36bf28ee939998d9b` |

The script may be repaired until it is used, with a note and the date here. The correction, the days, the loss, the formula and the boundaries stay as they are.

- *Noted on 27 December 2026, about 26 December:* this page was written in two steps on 26 December, and both were uploaded together that evening, so the text above is the only one that was ever public as the rule. The first step is commit `902aee0`. The second, `ec17c16`, followed an independent check: the terms of the correction were written out in full, the factor in the
  formula went from 1.07 to 1.3, the table of chances was simulated again with weeks drawn in blocks of eight, the days needed and the second look were written out, and the two checksums changed with their files.
- *27 December 2026, before the first day:* the script now refuses the second look if the frozen files changed before the end of 2028, as the rule says. It takes them as changed if the newest day recorded in 2028 does not count for that reason. Before, it only noticed a run that had ended. Its SHA-256 was `43231343eac34fb2555c100141c2cc8bcaa424a1099ffd4e1e9bd307e31bbde6`.
- *27 December 2026, before the first day:* the correction is also one of three parts of Gridcast's [evening forecast](evening_forecast.md), which is made and saved every evening and may quote an interim figure from 1 May 2027. The corrected forecast of 10:00 by itself is still
  neither made nor scored before 1 March 2028, and nothing on this page can be changed by what the evening forecast shows.

```powershell
.venv\Scripts\python scripts/compare_2027.py --rehearse
.venv\Scripts\python -m pytest tests/test_mild_day.py tests/test_compare_2027.py -q
```
