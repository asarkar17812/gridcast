# The load forecast as data assimilation

*24 December 2026. Notation, equation and page numbers follow Bach, Baptista, Sanz-Alonso and Stuart, "Machine Learning for Inverse Problems and Data Assimilation", arXiv:2410.10523v4 (10 December 2026).*

Each day the grid operator (ISO) publishes a load forecast, and each day it misses by some amount. Part of that miss persists: the operator runs low for weeks, or a cold spell catches it out two days in a row. Estimating that hidden, drifting error from the misses seen so far, and carrying it into tomorrow, is a filtering problem. How fast it drifts and how noisy the misses are is a Bayesian inverse problem. This note describes the resulting second daily forecast, the *filter*. The main one remains the frozen model in [load_model.md](load_model.md).

## Model

Day $j$ gives the data $y_j \in \mathbb{R}^{24}$, the hourly misses (load minus ISO forecast). The state $v_j \in \mathbb{R}^{26}$ is hidden. Both equations are linear, a special case of (6.1) and (6.2), p. 101:

$$v_{j+1} = A v_j + \xi_j, \quad \xi_j \sim \mathcal N(0,\Sigma), \qquad y_j = H_j v_j + \eta_j, \quad \eta_j \sim \mathcal N(0,\Gamma_j(\theta)).$$

| Part of the state | Size | Memory in days, posterior median (90% interval) |
|---|---|---|
| Drift: level and daytime shape of the bias | 2 | 39 (19 to 79) |
| Short memory: a profile over the day | 5 | 1.4 (1.3 to 1.6) |
| Fixed coefficients on heat, cold, weather changes, holidays, weekends and ISO revisions | 19 | constant, as in the augmented state (6.80), p. 129 |

The noise has two parts: one that fades within the day (hour-to-hour correlation 0.91), and one that moves the whole day together, as a wrong temperature forecast does. Both grow with heat.

## The daily cycle

The two steps of (6.4), p. 104, run once a day, with the Kalman formulas (6.15) and (6.16), p. 108.

1. **Analysis** of the last complete day, with all 24 misses.
2. **Prediction** to today, then a second analysis with only the hours published by 10:00 (midnight to 08:00). This uses the matching rows of $H_j$.
3. **Prediction** to tomorrow, which gives the forecast and its spread.

The simple rules used as benchmarks fit the same picture. Fading out old misses with a 20-day half-life is roughly a filter with $A = 1$ and a fixed gain of 0.034, the steady-state form of (6.22), p. 109. The filter instead works out its gain from $\theta$, hour by hour.

## The inverse problem

The twelve unknowns $\theta$ enter nonlinearly. With the state integrated out, the Kalman filter gives the likelihood exactly (Theorem 8.13, p. 164; its proof carries over to $H_j$ and $\Gamma_j(\theta)$, which are known once the data up to day $j-1$ are):

$$\log \mathbb P(Y\mid\theta) = \text{const} - \tfrac12 \sum_j \lvert y_j - H_j \hat m_j(\theta)\rvert^2_{S_j(\theta)} - \tfrac12 \sum_j \log\det S_j(\theta).$$

With Gaussian priors, the posterior is sampled by random-walk Metropolis-Hastings (Algorithm 15.2). As in the author's project on the [killed Ornstein-Uhlenbeck process](https://github.com/asarkar17812/BI_for_KOU_with_snapshots_and_lifetimes_public), the proposal covariance is fixed before the main run, and convergence means $\hat R < 1.01$ with bulk and tail effective sample sizes above 400. The forecast averages over 200 posterior draws.

| Data | Worst $\hat R$ | Smallest effective sample size | Converged |
|---|---|---|---|
| 2023 only | 1.030 | 117 | **No** |
| 2023 to 2024 | 1.008 | 727 | Yes |
| 2023 to 2025 (used daily) | 1.007 | 871 | Yes |

## What the data can and cannot see

- **Two labels for one thing.** At first the five-shape profile was called slow and the level fast. The data reversed the roles, against a prior five standard deviations away. The search for the mode stopped at the edge of its box, and the chains did not converge. Renaming the parts by what the data distinguish, and widening the priors, gave one mode from every starting point. Knowledge of the structure belonged in the parameterisation, as it did in the proposal for the killed process.
- **One year does not show a drift that lasts weeks.** With 2023 alone, the posterior for its length is as wide as the prior, and separate searches end in different places.
- **Some parameters move together.** Hourly noise and hour-to-hour correlation have a posterior correlation of 0.85. Single values should not be interpreted.

## Model error and inflation

Left alone, the filter is overconfident. On hot days its squared misses were 1.9 to 2.5 times what its spread implied in 2023, 2024 and 2025; on other days, 1.0 to 1.3 times. The forecast spread is therefore rescaled by past standardised misses, separately for hot and other days, using days up to D-2 only. The idea comes from the spread-error ratio (Theorem 6.24, p. 122), but it is applied to the forecast and never fed back into the filter.

## How well it does

Cut in range loss against the ISO forecast with its recent bias removed. Brackets are 95% intervals.

| | 2024 | 2025 | Inside the 90% range, 2024 / 2025 | June to August |
|---|---|---|---|---|
| Frozen model | 8.7% (6 to 12) | 9.6% (6 to 13) | 94% / 90% | 96% / 87% |
| Filter | 5.8% (1 to 11)* | 6.3% (2 to 11) | 91% / 88% | 92% / 85% |

\* From parameters fitted on 2023 alone, which did not converge.

**The filter is weaker than the frozen model**, and both years were used to develop it. Its advantages are different: it is one model with stated assumptions, it needs no monthly refit, and every number in it can be questioned. It has not been scored on 2026. The 2027 record will compare the two fairly; the rules are in [forecasts/README.md](../forecasts/README.md).

## Limits

- The noise is Gaussian and the state linear. Storms that end a hot day are neither.
- The whole-day error stops growing at a fixed cap, which binds on 116 of 1,065 days, including just over half of July and August 2025.
- Parameters are fitted once, on data to the end of 2025. Only the state is updated in 2027.

Code: `src/gridcast/assimilation.py` and `scripts/fit_assimilation.py`. The tests compare the filter's likelihood and forecasts with one large Gaussian computed without a filter.
