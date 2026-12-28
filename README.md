# Gridcast

[![Tests](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml)

Gridcast forecasts how much electricity New York City will use tomorrow, hour by hour, and says how sure it is. NYISO,
the grid operator, already publishes an hourly forecast, which helps it plan which power plants run. Gridcast learns how that
forecast tends to miss, and corrects it.

On past data from January to November 2026, Gridcast missed by 119 megawatts on average and the operator by 130, but the
operator's forecast was about 2.5 hours older. A fairer opponent is a simple rule run at the same hour as Gridcast: the
operator's forecast, corrected for its recent misses. It missed by 125. All three are about 2% of what the city uses. In
summer Gridcast did not clearly help.

I'm Ayush Sarkar, and I made it with Claude Code, an AI coding tool. NYISO has no part in Gridcast and does not use or
endorse it. The forecasts are at [gridcastnyc.org](https://gridcastnyc.org).

<a href="https://gridcastnyc.org"><img src="docs/images/site_live.png" width="820" alt="The Live page of gridcastnyc.org on December 28, 2026, a rainy day. Gridcast's forecast of the city's electricity use at noon, made the day before: 5,880 megawatts, likely 5,700 to 6,080. A yellow band shows the forecast for each hour of the day, over a drawing of Lower Manhattan and the Brooklyn Bridge."></a>

## One day of Gridcast

Every morning at 9:30, Gridcast [starts on my computer](docs/daily_run.md), which has to be on. It takes the operator's
forecast, the weather forecast and recent electricity use, and makes its own forecast for the next day. If that fails, it
tries again until shortly before midnight. The daily runs started on December 24, 2026.

The new forecast is due [on GitHub](forecasts/README.md#gridcasts-own-forecast-is-public) at about 9:40, and every hour a
program on AWS fetches the newest one for the site. Once the day is over, the site's Record page sets it beside the
operator's and what the city really used.

## Results

<img src="docs/images/misses_2026.svg" width="820" alt="Chart of how far next-day forecasts of electricity use missed on average, in MW, January to November 2026. Each forecast is a house, and a lower one is better. In brackets: 95% intervals. All hours: Gridcast 119, simple rule 125, grid operator 130. Gridcast's misses: −4% (−6 to −3%) against the simple rule, −8% (−13 to −4%) against the grid operator. Outside summer: Gridcast 90, simple rule 97, grid operator 104. Gridcast's misses: −7% (−9 to −5%) against the simple rule, −14% (−19 to −8%) against the grid operator. Summer: Gridcast 196, simple rule 199, grid operator 197. Gridcast's misses: −1% (−4 to +1%) against the simple rule, 0% (−5 to +3%) against the grid operator. Busiest hours: Gridcast 325, simple rule 315, grid operator 317. Gridcast's misses: +3% (−2 to +10%) against the simple rule, +2% (−5 to +9%) against the grid operator.">

These numbers are for the model finished on December 24, 2026. From January 1, 2027, [a newer one](docs/combined_2027.md)
makes the forecasts, and the older one steps in when it fails. In 2025 and 2026 the newer one missed by 101 megawatts, the older
one by 111. But its parts were picked on those years, so less is likely on new days.

The brackets show how uncertain each result is. They leave out [how years differ](docs/load_model.md#results), and are
slightly too narrow.

At the busiest hours Gridcast did no better than either opponent, and possibly worse. Its ranges should hold the real figure
90% of the time. They managed 89%, but only [75% on the 14 days](docs/load_model.md#when-to-trust-it) expected to be
busiest, when [the forecast itself was too high](docs/range_width.md).

About half of the gain on the operator in 2025 and 2026 was a [fixed correction for each hour](docs/what_each_part_adds.md).
Outside summer the operator's forecast was [about 1% too low](docs/why_simple_works.md). The cause was not found.

A separate part simulates a battery that buys and sells electricity. In 2025, without wear or fees, price forecasts did not
clearly beat a simple bidding rule.

## How far to trust it

The test that counts is 2027, against the simple rule. The model and the [rules](forecasts/README.md) are set beforehand, and
each forecast is recorded publicly before its day. Daily scores go public from January but decide nothing. The final result
comes once, on or after March 1, 2028.

The 2026 test is weaker evidence. You have only my word that the model was finished first. Simple forecasts, the operator's
and two small trial fits had already been scored on that year. The test also used the operator's final, corrected figures of
electricity use, so the daily forecasts may do slightly worse. Both tests cover one city only.

Apart from those corrections, no input was published after the time a forecast is made:
[a check](docs/load_model.md#no-use-of-later-data) that replaced later data with nonsense changed none. This assumes each
hour's electricity use was out two hours after the hour began.

## Why I made it

I've been studying math and CS, but I've been increasingly looking for ways to use my education to help others. I had this random idea for a project while taking a class on inverse problems and data assimilation, and given the increasing threats of climate change, I figured I could mess around and have some fun making something directly applicable to people's lives.

I've also wanted more exposure to actual logistics and end-to-end software, rather than only numerical algorithms in Python, so I've been trying to learn how to use AWS, AI, and other tools along the way. Claude Code in particular has been instrumental to Gridcast's development, and while I'd encountered much of the modeling and math on my own before this, it felt like a good way to practice what I've been learning alongside an AWS certificate.

## What is inside

| Part | How |
|---|---|
| [Data collection](data/README.md) | pandas, with each file's publication time |
| [Tomorrow's forecast from 2027 on](docs/combined_2027.md) | Average of a weather-driven model, a neural network and a pretrained time-series model, with corrections for weather and recent use |
| [The older forecast](docs/load_model.md), scored above | Average of [three models](src/gridcast/load_models): ridge regression, boosted trees (LightGBM) and a weather-driven one |
| [Evening, same-day and noon forecasts](docs/README.md#how-the-forecasts-work) | Each corrects the one before |
| [Another forecast, by data assimilation](docs/data_assimilation.md) | Kalman filter with MCMC. Weaker in 2025 |
| [Battery simulation](docs/feasibility_report.md#battery-the-untapped-value-is-in-the-next-few-hours) | Linear and dynamic programming |
| [Website](app/README.md) | React Native pages, fed by Python on AWS Lambda |
| [Studies on past years](docs/README.md#studies-on-past-years) | What else was tried. About half brought no clear gain |

Code to read first: [inputs](src/gridcast/load_inputs.py), [strongest model](src/gridcast/load_models/weather.py),
[scores](src/gridcast/load_score.py), [tests against later data](tests/test_load.py).

## Run it yourself

With Python 3.10 to 3.13, on Windows:

```powershell
git clone https://github.com/asarkar17812/gridcast.git
cd gridcast
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pip install --no-deps -e .
.venv\Scripts\python -m pytest
```

On Linux, use `python3` in the third line and `.venv/bin/python` in the others.

The tests need no data, and take about 13 minutes on GitHub's Windows machine. [Reproduce the results](docs/reproduce.md)
has the commands that download the data and make the numbers above. The [website](app/README.md#run-it-here) is quicker to
run.

## License

Code: [MIT license](LICENSE). Data: [its sources' terms](data/README.md#sources-and-terms).
