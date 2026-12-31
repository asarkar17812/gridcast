# Gridcast

[![Tests](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/asarkar17812/gridcast/actions/workflows/tests.yml)

Gridcast forecasts how much electricity New York City will use tomorrow, hour by hour, and says how sure it is. NYISO,
the grid operator, already publishes an hourly forecast, which helps it plan which power plants run. Gridcast learns how that
forecast tends to miss, and corrects it.

On days from January to November 2026, Gridcast missed by 106 megawatts on average and the operator by 130, but the
operator's forecast was about 2.5 hours older. A fairer opponent is a simple rule run at the same hour as Gridcast: the
operator's forecast, corrected for its recent misses. It missed by 125. All three are about 2% of what the city uses.

Gridcast's forecasts for those days were made afterward, in December 2026. The same days helped to choose how it works, so
expect it to do less well on new days.

I'm Ayush Sarkar, and I made it with Claude Code, an AI coding tool. NYISO has no part in Gridcast and does not use or
endorse it. The forecasts are at [gridcastnyc.org](https://gridcastnyc.org).

<a href="https://gridcastnyc.org"><img src="docs/images/site_live.png" width="820" alt="The Live page of gridcastnyc.org on December 30, 2026, a mostly sunny day. Gridcast's forecast of the city's electricity use at noon, made the day before: 5,950 megawatts, likely 5,760 to 6,170. A yellow band shows the forecast for each hour of the day, over a drawing of Lower Manhattan and the Brooklyn Bridge."></a>

## One day of Gridcast

<img src="docs/images/every_day.svg" width="820" alt="Flow chart of a day of Gridcast. Public data comes in from outside: NYISO's forecast, the weather, electricity used so far. At 9:30, on AWS, three methods are averaged and corrected. Out comes the forecast for tomorrow: 24 hours, each with a likely range. It goes into the public record, on GitHub before the day begins and never changed afterward. gridcastnyc.org shows it within about an hour. When the day is over, it is set beside what the city really used.">

Everything runs by itself [on AWS](docs/amazon.md), Amazon's cloud. If a run fails, it tries again until shortly before
midnight. The forecast is due [on GitHub](forecasts/README.md#gridcasts-own-forecast-is-public) at about 10:30. The daily runs
started on my computer on December 24, 2026, and moved to AWS on December 30.

## How the forecast is made

<img src="docs/images/ten_oclock.svg" width="820" alt="Flow chart. The weather forecast, the calendar and the electricity used so far go to three methods: the weather-driven model, the neural network and Chronos. NYISO's forecast and how far it missed lately go to the first two only. Chronos never sees them. The three results are averaged, a third each. Weather corrections for mild days and for rain, snow and sun follow. The result is Gridcast's forecast for each hour of tomorrow, with its range. On four big holidays, and when the weather bulletin is missing, the average leaves Chronos out.">

The forecast is named after 10:00 because it uses nothing published later. The three methods work differently, so where one is
too high and another too low, their misses partly cancel. [How Gridcast makes its forecasts](docs/how_it_works.md) explains each box, and the three later forecasts
that correct this one.

## Results

<img src="docs/images/misses_2026.svg" width="820" alt="Chart of how far next-day forecasts of electricity use missed on average, in MW, January to November 2026. Gridcast's were made afterward. Each forecast is a house, and a lower one is better. In brackets: 95% intervals. All hours: Gridcast 106, simple rule 125, grid operator 130. Gridcast's misses: −15% (−19 to −11%) against the simple rule, −18% (−24 to −13%) against the grid operator. Outside summer: Gridcast 77, simple rule 97, grid operator 104. Gridcast's misses: −21% (−26 to −15%) against the simple rule, −26% (−34 to −19%) against the grid operator. Summer: Gridcast 184, simple rule 199, grid operator 197. Gridcast's misses: −7% (−10 to −4%) against the simple rule, −7% (−10 to −3%) against the grid operator. Busiest hours: Gridcast 302, simple rule 315, grid operator 317. Gridcast's misses: −4% (−9 to +6%) against the simple rule, −5% (−14 to +5%) against the grid operator.">

The brackets show how uncertain each result is. They do not cover [how much one year differs from
another](docs/load_model.md#results), and are slightly too narrow.

- **Two models:** the [one behind these numbers](docs/combined_2027.md) was finished on December 28, 2026. An
  [earlier model](docs/load_model.md), finished on December 24 before it was scored on 2026, missed by 119 megawatts on the
  same days. It is now the backup and steps in when the newer one fails.
- **No clear gain at the top.** At the busiest hours there was no clear difference from either opponent.
- **Ranges:** Gridcast's ranges should hold the real figure 90% of the time. They managed 93%, but only 77% on the 14 days
  expected to be busiest, when the forecast itself was too high.
- **Where the gain comes from:** About half of the earlier model's gain on the operator in 2025 and 2026 was a
  [fixed correction for each hour](docs/what_each_part_adds.md). Outside summer the operator's forecast was
  [about 1% too low](docs/why_simple_works.md). The cause was not found.
- **Battery:** a separate part simulates one that buys and sells electricity. In 2025, without wear or fees, price forecasts did
  not clearly beat a simple bidding rule.

## How far to trust it

**The test that counts is 2027,** against the simple rule. The model and the rules are set beforehand, and each forecast is
recorded publicly before its day. Daily scores go public from January but decide nothing. The final result comes once, on or
after March 1, 2028. [The test in short](docs/test_2027.md) takes three minutes, and [the rules](forecasts/README.md) decide.

**The numbers for 2026 are weaker evidence:**

- The model's parts were chosen on 2025 and 2026.
- For the earlier model, you have only my word that it was finished first. Simple forecasts, the operator's and two small
  trial fits had already been scored on that year.
- Both models were given the operator's final, corrected figures of electricity use, so the daily forecasts may do slightly
  worse. Apart from those corrections, the earlier model used nothing published after the time a forecast is made:
  [a check](docs/load_model.md#no-use-of-later-data) that replaced later data with nonsense changed none of its forecasts. This
  assumes each hour's electricity use was out two hours after the hour began.
- All of this covers one city only.

## Why I made it

I've been studying math and CS, but I've been increasingly looking for ways to use my education to help others. I had this random idea for a project while taking a class on inverse problems and data assimilation, and given the increasing threats of climate change, I figured I could mess around and have some fun making something directly applicable to people's lives.

I've also wanted more exposure to actual logistics and end-to-end software, rather than only numerical algorithms in Python, so I've been trying to learn how to use AWS, AI, and other tools along the way. Claude Code in particular has been instrumental to Gridcast's development, and while I'd encountered much of the modeling and math on my own before this, it felt like a good way to practice what I've been learning alongside an AWS certificate.

## What is inside

| Part | How |
|---|---|
| [Data collection](data/README.md) | pandas, with each file's publication time |
| [Tomorrow's forecast](docs/combined_2027.md) | Weather-driven model, neural network (PyTorch) and pretrained time-series model (Chronos), averaged and corrected |
| [The backup](docs/load_model.md) | Average of [three models](src/gridcast/load_models): ridge regression, boosted trees (LightGBM) and the weather-driven one |
| [Evening, same-day and noon forecasts](docs/how_it_works.md#four-forecasts-of-the-same-day) | Each corrects the one before |
| [The filter, another forecast by data assimilation](docs/data_assimilation.md) | Kalman filter with MCMC. Weaker in 2025 |
| [Battery simulation](docs/feasibility_report.md#battery-the-untapped-value-is-in-the-next-few-hours) | Linear and dynamic programming |
| By district: [electricity use](docs/local_demand.md) and [outage reports](docs/power_outages.md) | The city's forecast, split by measured use and buildings, as an estimate. The chance that people report a power outage to 311, from the season, the weekday, recent reports and the weather. Both on [one map](https://gridcastnyc.org/map) |
| [Website](app/README.md) | React Native pages, fed by Python on AWS Lambda |
| [Studies on past years](docs/README.md#studies-on-past-years) | What else was tried. About half brought no clear gain |
| [All pages](docs/README.md) | With a list of [the words used](docs/words.md) |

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

The tests need no data, and take about 13 minutes on GitHub's Windows machine. The [website](app/README.md#run-it-here) is
quicker to run. [Reproduce the results](docs/reproduce.md) has the commands that download the data and make the numbers above.

## License

Code: [MIT license](LICENSE). Data: [its sources' terms](data/README.md#sources-and-terms).
