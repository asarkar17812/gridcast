# The load forecast as data assimilation

*24 December 2026. Notation, equation and page numbers follow Bach, Baptista, Sanz-Alonso and Stuart, "Machine Learning for Inverse Problems and Data Assimilation", arXiv:2410.10523v4 (10 December 2026). Given figures and an explanation in plain words on 31 December 2026; no result was changed.*

This page describes a second forecast made with what is known at 10:00, the *filter*. It did better than a simple rule in 2024 and 2025 but was [weaker than the frozen model](#how-well-it-does), so it is not the main forecast. The main ones are [described here](how_it_works.md), and [range loss, intervals and other words](words.md) on another page.

## The idea in words

Each day the grid operator, NYISO (also ISO here), publishes a load forecast, and each day it misses by some amount. Part of that miss lasts: the forecast runs low for weeks, or a cold spell catches it out two days in a row. The rest is new every day.

The filter keeps a guess of the lasting part, corrects it every day with the misses just seen, and carries it into tomorrow.

<img src="images/data_assimilation.svg" width="820" alt="Flow chart of a daily cycle. The filter keeps a guess of how far NYISO's forecast is off, and of how sure that guess is. Step 1, predict: carry the guess one day on. Part of it fades, and it becomes less sure. Step 2, compare: set the guess against the misses just published, those of all of yesterday and of the first nine hours of today. Step 3, update: move the guess toward them, far if it was unsure, little if the misses are noisy. From there an arrow leads back to step 1 for the next day. Step 4, forecast tomorrow: NYISO's forecast for tomorrow plus the miss to expect, with a range.">

How far the guess moves depends on how fast the lasting part drifts and how noisy the misses are. Those numbers are learnt from the past. The daily cycle is a *filtering problem*, learning the numbers a *Bayesian inverse problem*.

## Model

**In words:** a hidden list of 26 numbers, the *state*, describes how NYISO's forecast is off. It changes a little from day to day. What is seen is its effect on the 24 hours, plus noise.

Day $j$ gives the data $y_j \in \mathbb{R}^{24}$, the hourly misses (load minus ISO forecast), in units of 100 MW. The state is $v_j \in \mathbb{R}^{26}$. Both equations are linear, a special case of (6.1) and (6.2), p. 101:

$$v_{j+1} = A v_j + \xi_j, \quad \xi_j \sim \mathcal N(0,\Sigma), \qquad y_j = H_j v_j + \eta_j, \quad \eta_j \sim \mathcal N(0,\Gamma_j(\theta)).$$

- $A$ says how much of the state is left after a day, and $\xi_j$ is the random change, with covariance $\Sigma$.
- $H_j$ turns the state into 24 hourly misses. It holds the day's weather and calendar, among other things known beforehand.
- $\eta_j$ is the noise, with covariance $\Gamma_j$. $\theta$ stands for [twelve unknown numbers](#the-inverse-problem) in $A$, $\Sigma$ and $\Gamma_j$.

| Part of the state | Size | Memory in days, posterior median (90% interval) |
|---|---|---|
| Drift: level and daytime shape of the bias | 2 | 39 (19 to 79) |
| Short memory: a profile over the day | 5 | 1.4 (1.3 to 1.6) |
| Fixed coefficients on heat, cold, weather changes, gaps between two weather forecasts, holidays, weekends and ISO revisions | 19 | constant, as in the augmented state (6.80), p. 129 |

$A$ and $\Sigma$ are diagonal. A part with a memory of $\tau$ days keeps the share $e^{-1/\tau}$ of its value from one day to the next, and $\Sigma$ adds what keeps its long-run spread the same. For the fixed coefficients the share is 1 and the added noise 0.

The noise $\eta_j$ has two parts, and both grow with heat:

- **One fades within the day** (hour-to-hour correlation 0.91, but for 3% of its variance that is independent in every hour). It also varies over the day.
- **One moves the whole day together** in four smooth shapes, as a wrong temperature forecast does. It also grows with a change of temperature and after large misses.

## The daily cycle

The two steps of (6.4), p. 104, run once a day, with the Kalman formulas (6.15) and (6.16), p. 108.

1. **Analysis** (compare and update) of the last complete day, with all 24 misses.
2. **Prediction** to today, then a second analysis with only the hours published by 10:00 (the nine that start from midnight to 08:00). This uses the matching rows of $H_j$.
3. **Prediction** to tomorrow, which gives the forecast and its spread.

The simple rules used as benchmarks fit the same picture. Fading out old misses with a 20-day half-life is roughly a filter with $A = 1$ and a fixed gain of 0.034, the steady-state form of (6.22), p. 109. The *gain* is the share of a new miss that the guess takes over. The filter instead works out its gain from $\theta$, hour by hour.

## The inverse problem

**In words:** a value of $\theta$ is good if the filter, run with it, would have foreseen the misses that came. The first sum counts how far they were from the prediction, in units of the spread the filter claimed. The second punishes claiming a wide spread.

The twelve unknowns $\theta$ enter nonlinearly. With the state integrated out, the Kalman filter gives the likelihood exactly (Theorem 8.13, p. 164; its proof carries over to $H_j$ and $\Gamma_j(\theta)$, which are known once the data up to day $j-1$ are):

$$\log \mathbb P(Y\mid\theta) = \text{const} - \tfrac12 \sum_j \lvert y_j - H_j \hat m_j(\theta)\rvert^2_{S_j(\theta)} - \tfrac12 \sum_j \log\det S_j(\theta).$$

Here $\hat m_j$ is the state's mean predicted for day $j$ from the days before, $S_j = H_j \hat C_j H_j^\top + \Gamma_j$ is the covariance of $y_j$ in the same prediction, with $\hat C_j$ that of the state, and $\lvert x\rvert^2_S = x^\top S^{-1} x$.

**How it is solved.** With Gaussian priors (`PRIOR_MEAN` and `PRIOR_SD` in the code), the posterior is sampled by random-walk Metropolis-Hastings (Algorithm 15.2, p. 341). The proposal covariance is fixed before the main run, as in the author's project on the [killed Ornstein-Uhlenbeck process](https://github.com/asarkar17812/BI_for_KOU_with_snapshots_and_lifetimes_public). The forecast averages over 200 posterior draws.

**When it counts as converged:** $\hat R < 1.01$, with bulk and tail effective sample sizes above 400. Three searches for the peak must also end within half a standard deviation of each other, as measured by the curvature at the highest one.

| Data | Worst $\hat R$ | Smallest effective sample size | Converged |
|---|---|---|---|
| 2023 only | 1.030 | 117 | **No** |
| 2023 to 2024 | 1.008 | 727 | Yes |
| 2023 to 2025 (used daily) | 1.007 | 871 | Yes |

The first row was later [repaired](#the-elbo-for-the-parameters) with an ELBO fit.

## What the data can and cannot see

- **Two labels for one thing.** At first the five-shape profile was called slow and the level fast. The data reversed the roles, against a prior five standard deviations away. The search for the mode stopped at the edge of its box, and the chains did not converge. Naming the parts by what the data distinguish, and wider priors, gave one mode from every starting point.
- **One year does not show a drift that lasts weeks.** With 2023 alone, the posterior for its length is as wide as the prior: one peak near 6 days, with a long, nearly flat shoulder towards longer drifts. One of the three searches stopped on that shoulder, which looked like a second peak and is not.
- **Some parameters move together.** Hourly noise and hour-to-hour correlation have a posterior correlation of 0.85. Single values should not be interpreted.

## Model error and inflation

**Left alone, the filter is too sure of itself,** above all on *hot* days, those with a forecast wet-bulb high above 18 °C. With parameters from earlier years only, its squared misses were this many times what its spread implied:

| | 2024 | 2025 |
|---|---|---|
| Hot days | 2.0 | 2.6 |
| Other days | 0.9 | 1.3 |

So the forecast's spread is rescaled, which is called *inflation*. Each level is the filter's mean plus its spread times a quantile of past misses in units of their spread, less the median of those. This is done separately for hot and other days, for a forecast of day D with misses up to day D-2 only, and leaves the middle of the forecast where it was. The idea comes from the spread-error ratio (Theorem 6.24, p. 122), but it is applied to the forecast and never fed back into the filter.

## How well it does

<img src="images/data_assimilation_result.svg" width="820" alt="Chart. The filter helps, but less than the frozen model. Both years were used to develop the filter. Only in 2025 is the gap between the two established. Cut in range loss against NYISO's forecast with its recent bias removed. In brackets: 95% intervals. 2024: Frozen model: 8.7% (6 to 12). Filter, from a fit that did not converge: 5.8% (1 to 11). 2025: Frozen model: 9.6% (6 to 13). Filter: 6.3% (2 to 10).">

Cut in range loss against the ISO forecast with its recent bias removed. Brackets are 95% intervals.

| | 2024 | 2025 | Inside the 90% range, 2024 / 2025 | The same, June to August |
|---|---|---|---|---|
| Frozen model | 8.7% (6 to 12) | 9.6% (6 to 13) | 94% / 90% | 96% / 87% |
| Filter | 5.8% (1 to 11)* | 6.3% (2 to 10) | 91% / 88% | 92% / 85% |

\* From parameters fitted on 2023 alone, which did not converge. Converged ones give almost the same score.

In June to August alone the cuts are 3.8% and 7.1% for the frozen model and 3.1% in both years for the filter, and every one of those intervals includes zero.

**The filter is weaker than the frozen model.** Compared directly, the gap in range loss is 3.2% (-2 to 7) in 2024 and 3.6% (1 to 6) in 2025, so only 2025 establishes it. Both years were used to develop the filter. It has not been scored on 2026.

**Its advantages are different:** one model with stated assumptions, no monthly refit, and every number open to question. The 2027 record will compare the two; the rules are in [forecasts/README.md](../forecasts/README.md).

## Limits

- The noise is Gaussian and the state linear. Storms that end a hot day are neither. Noise of changing size, [tested below](#particles-for-noise-that-changes-size), did not fix this.
- The whole-day error stops growing at a fixed cap, which binds on 117 of 1,065 days, including just over half of July and August 2025.
- Parameters are fitted once, on data to the end of 2025. Only the state is updated in 2027.

## Other filters, and other ways to fit

Three alternatives were tested on 2023 to 2025 with `scripts/filter_alternatives.py`. **None gives an established improvement in the forecast,** so the daily filter is unchanged. One repairs the 2023 fit. Figures marked † come from one-off analyses whose code is not kept here.

### The ELBO, for the parameters

**In words:** first find the bell curve that fits the distribution of $\theta$ best, then sample with its help. The hidden state needs no approximation, because the Kalman filter gives its distribution exactly. The evidence lower bound (ELBO, Section 2.3.2, p. 49) needs only the joint density $\mathbb P(Y,\theta)$ (Remark 2.16, p. 50), which the filter supplies together with its exact gradient.

The Gaussian that maximises the bound is the starting point of an independence Metropolis-Hastings sampler: 14,000 weighted pilot draws re-estimate its mean and covariance, and the main run proposes from a Student-t distribution with those. The draws still come from the exact posterior.

| Data | KL divergence of the Gaussian fit | Worst $\hat R$ | Smallest effective sample size |
|---|---|---|---|
| 2023 only | 0.46 | 1.001 | 4,217 |
| 2023 to 2024 | 0.19 | 1.001 | 4,957 |

- **The 2023 fit now converges.** The random walk had failed because its short pilot run gave a poor proposal covariance†. Its answer was nearly right: no mean moves by more than 0.15 posterior standard deviations.
- **The ELBO helps, but is not the only cure.** Without the pilot draws, its Gaussian still gives a smallest effective sample size of 2,192, while the usual approximation from the curvature at the peak gives 15 and fails. With the pilot draws the curvature passes too, though barely (408).
- **The Gaussian alone is not enough.** It puts the 95% point for the length of the drift at 43 days, against 49.
- **Convergence is not information.** From 2023 the drift lasts 10 days, with a 90% interval of 4 to 49. A wider prior (standard deviation 1.0 instead of 0.7) would give 7 days, 3 to 66†.
- **The forecast hardly changes.** Range loss in 2024 is 27.54 MW, against 27.51 with the unconverged draws.

**The joint of states and parameters** can be fitted too. Written as $q(\theta) \mathbb P(v \mid \theta, Y)$, with the exact smoother as second factor, it is the same fit as above: by (15.23) to (15.25), p. 337, the state then adds nothing to the divergence. Treating the two as independent is much worse. The divergence rises to 6.7, and the drift appears known to within 5 to 8 days†.

### Ensemble and particle filters, for the state

These replace the exact formulas by many simulated guesses. The model is linear and Gaussian given $\theta$, so they can only tie with the Kalman filter. The table gives their distance from its forecast mean (root mean square in MW, median of five runs).

| | 2024 | 2025 |
|---|---|---|
| Ensemble (Section 6.3.6, p. 113), model noise drawn at random: 100 / 1,000 / 3,000 members | 40 / 14 / 7 | 45 / 16 / 7 |
| Ensemble, model noise added exactly: 26 / 27 members | 11 / 0 | 6 / 0 |
| Optimal particle filter (Section 6.3.8, p. 119): 1,000 / 10,000 particles | 79 / 81 | 109 / 86 |
| The same with the 19 fixed coefficients known: 1,000 particles | 3 | 3 |

- **Ensemble.** 27 members can hold the full covariance of 26 dimensions, and the method is then the Kalman filter again. It would pay with a nonlinear model, or a state too large to store a covariance.
- **Particles.** The 19 coefficients never move, so resampling soon leaves copies of a single guess, and ten times more particles hardly help.

### Particles for noise that changes size

A particle filter is the natural tool once the noise is not Gaussian. Here the size of the noise wanders from day to day and has heavy tails. Each particle carries one size and its own Kalman filter for the state. (Particles are not the only way: keeping one Gaussian per day, matched over the possible sizes, gives the same scores†.) The four numbers that govern the size are fitted on data before each year; $\theta$ stays at the current model's posterior mean.

This describes the data better: the log likelihood rises by 297 over 334 days, and by 648 over 700. The rule for adding it to the 2027 test was set before any score was seen: without inflation, it had to beat the current filter's range loss in both years, with both 95% intervals above zero. **It did not.**

| Range loss in MW | 2024 | 2025 |
|---|---|---|
| Current filter, inflated as in daily use | 27.54 | 31.01 |
| Noise of changing size, **as in the rule** | 27.72, a cut of -0.6% (-2.0 to 0.8) | 31.81, a cut of -2.6% (-4.8 to -0.3) |
| Noise of changing size, inflated | 27.41, a cut of 0.5% (-0.4 to 1.4) | 30.73, a cut of 0.9% (-0.02 to 1.9) |
| Current filter without inflation | 27.77 | 31.91 |

Five refits with other random numbers moved the new model's losses by at most 0.03 MW†.

- **It does not replace the inflation.** That is what the rule asked, and without inflation the two models are level.
- **With the same inflation it is slightly ahead in both years.** The gain is under 1% and not established: both intervals include zero, though in 2025 only just. In June to August it is 0.5% worse in 2024 and 1.4% better in 2025, and neither is established.
- **Why so little.** One size for all the noise learns mostly from hour-to-hour wiggles, while hot days go wrong in the level of the whole day†. Letting only the whole-day error change size was tried once†. It narrowed the hot-day gap in 2025 (squared misses 1.8 times what the spread implied, instead of 2.6) but hardly in 2024, and it failed the rule too.

Both are development years on which many variants have been scored, so a gain of a percent there is an idea for new data and not a result.

## Code and checks

- **The filter:** `src/gridcast/assimilation.py` and `scripts/fit_assimilation.py`.
- **The alternatives:** `src/gridcast/filter_alternatives.py` and `scripts/filter_alternatives.py`.
- **The tests** compare the filter's likelihood and forecasts with one large Gaussian computed without a filter, and the alternatives with the filter, with targets whose answer is known, or with an average over 30,000 simulated paths of the noise size.
