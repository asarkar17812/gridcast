# Ranges that widen when the methods disagree

*Plan of 27 December 2026. It was uploaded before any forecast described here had been scored. The frozen forecast, its [2027 test](../forecasts/README.md) and the [recorded mix](mix_2027.md) are not touched.*

## The plan

### The question

In 2027 a program records a [mix of three forecasts](mix_2027.md) every morning: the weather-driven part of Gridcast, a neural network and a pretrained time-series model. Each of its seven levels is the plain mean of that level in the three. So its range is as wide as theirs on average, however far they lie apart.
But [on days when they lie twice as far apart as usual](extreme_days.md#3-ranges-on-hard-days), 6 to 8% of all, the mix's 90% range held only 83 to 85% of hours. Can another way of mixing the same three repair that, and is it worth a test on the days of 2027?

This matters now because a rule for 2027 has to be public before the year begins. These past days have all been looked at before. They can choose a rule and show that it is not worth testing. They cannot prove it.

### The method

[`pooled_mix.py`](../scripts/pooled_mix.py) mixes **by probability**: for any load, the chance of staying below it is the mean of the three chances, and the levels are read off that. Where the three agree, little changes. Where one lies apart, the range reaches further towards it. This is the usual way in epidemic forecasting (a *linear pool*). On power prices a method between the two ways [did best](https://arxiv.org/abs/2305.16735).

A mix by probability is always wider than one level by level, and the recorded mix is already a little too wide over all days: 92 to 93% of hours in its 90% range. So each part is first narrowed around its middle by a factor $s$. The result then lies a share $w$ of the way from "level by level" to "by probability":

| Variant | Factor $s$ | Share $w$ | Role |
|---|---|---|---|
| Recorded mix | 1 | 0 | What has to be beaten |
| Narrowing only | fitted | 0 | Shows what comes from the width alone, without looking at disagreement |
| **By probability** | fitted | 1 | Candidate |
| **In between** | fitted | fitted | Candidate |
| **One factor a day** (added) | fitted | 0 | Candidate, see below |

- $s$ is searched from 0.70 to 1.10 in steps of 0.01 and $w$ from 0 to 1 in steps of 0.05. The best pair has the least range loss. If it lies at an end of the search for $s$, the search is widened.
- **Between its seven levels** each part is a straight line in normal scores, and the outer pieces go on beyond the 5% and 95% levels. Other tails are tried beside, and decide nothing.
- The mix by probability has a middle of its own, which leans to the two parts that agree. It is not moved back.
- **Added on 27 December 2026, 18:05 New York time, before any score:** *one factor a day*. In a search of other fields, done for this project the same day, mixing by probability never beat a width rule based on disagreement on made-up days. So that rule has to stand beside it here. All distances of the recorded mix from its middle are multiplied by $s\,e^{c\,d}$, where $d$ is the day's disagreement as in the [earlier width rule](extreme_days.md#the-numbers), without that rule's term for storms. $c$ is searched from 0 to 0.40 in steps of 0.01.
- Nothing else is tried.

### The years

| Years | Days | Used before |
|---|---|---|
| 2003 to 2008 | 2,188 | [Judged once](extreme_days.md), for this mix and for a width rule |
| 2011 to 2019 | 2,301 | Chose and judged [the methods](other_methods.md). Of 2011 to 2014 every third day |
| 16 January 2025 to November 2026 | 684 | Seen many times. The nearest to 2027 |

**Every group of years is scored with numbers it did not choose.** For each group, $s$ and $w$ are fitted on the other two, which count the same however many days they have (the loss of each is divided by that of the recorded mix). The forecasts are those made for the earlier studies. A rule for 2027 would get its numbers from all three.

**What was known when this was written:** the shares above, and that a rule with one factor a day, from disagreement and the chance of storms, cut the range loss of the mix by 0.9, 0.8 and 0.4% in the three groups (the second group chose it) but lost 0.6 and 0.7% on busy days of the first and the last. No forecast mixed by probability had been made.

### When a rule is worth a test in 2027

First the candidate: "by probability", which has one number less, unless another one cuts the range loss by at least 0.1 points more on average over the three groups. Then the best of them is taken. Then five marks, all with the numbers from the other groups:

1. **Better than the recorded mix:** a cut above zero in each group, and a [statistic](extreme_days.md#what-counts-as-a-pass) of 2.5 or more over all weeks together.
2. **Because of the disagreement:** better than narrowing only, in each group.
3. **It repairs the hard days:** on days when the three lie at least twice as far apart as usual, the share of hours in the 90% range is nearer to 90% than the recorded mix's and range loss is not higher, in each group.
4. **No harm elsewhere:** averaged over the three groups, range loss is not higher in June to August, nor on [busy days](extreme_days.md#the-plan) ($B$ of 1.25 or more).
5. **A test can answer:** if the true gain is the average of the three groups, the claim of the recorded mix's own test, made for this rule against that mix, holds in at least half of all cases after 2027 and 2028 together. This is simulated from the weeks since 16 January 2025, drawn in blocks of eight as [for that test](mix_2027.md#what-this-can-and-cannot-show).

**If all five hold,** a rule and its program are published before 1 January 2027. The rule can be scored later from the three recorded parts, so nothing new has to run in the mornings. **If one fails,** no rule is published for 2027, and this page says why. The idea can then still go into a later version together with others.

Reported beside, deciding nothing: the shares inside the 50, 80 and 90% ranges, the mean error of the middle, other tails, and each group's own best numbers.
