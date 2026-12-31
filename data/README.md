# Data

*What is kept where, and whose it is. Given a figure on 31 December 2026.*

Gridcast's main source is the New York Independent System Operator (NYISO), which runs the state's grid. This project is not affiliated with it.
The source files stay private; in git are Gridcast's own results and checksums. [Words used here](../docs/words.md).

<img src="../docs/images/data.svg" width="820" alt="Flow chart of the data. Files from NYISO and the National Weather Service are kept as downloaded in data/bronze, named by checksum. Parsed tables, with the history up to November 2026, are in data/silver. Both go into data/live, the exact inputs of each forecast. From these come the daily files in forecasts, which are private while their checksums are public. From a forecast come the daily score in data/score, from 2027, once a day is over, and Gridcast's own levels as published, in data/public.">

- **In git:** of this folder only this page and the files in [audit/](audit) that [.gitignore](../.gitignore) names. Of [forecasts/](../forecasts/README.md), the daily files stay
  out, because they contain NYISO's load forecast for New York City (Zone J). The ledger with their checksums is in.
- **Kept privately, on Amazon:** the other folders, with source data and what the daily programs keep, their logs and ledgers.
- **To make `bronze/` and `silver/` again:** the [commands to reproduce the results](../docs/reproduce.md#the-commands-in-order) do, except for `bronze/nyiso_first/`.
  Do not rebuild them in the folder that keeps the daily record: rebuilt tables may differ slightly. After a loss it uses one of its [copies](../docs/amazon.md#what-is-kept-twice).

| Folder | Content |
|---|---|
| `bronze/` | Files as downloaded (of a few large ones only the part used), named by checksum. Each source's `manifest.jsonl` has URL, checksum, size and retrieval time |
| `bronze/nyiso_first/` | First versions of NYISO files that its archive may later replace, and their revisions, saved by [a daily task](../docs/daily_run.md#first-versions-of-other-nyiso-files). They cannot be downloaded again |
| `silver/` | Parquet tables: the parsed sources, one row per source row, and tables joined from them |
| `audit/` | Results behind the reports: Gridcast's own scores, in git, and data audits, which quote source values and are not |
| `live/` | Exact inputs of each daily forecast, monthly training tables, upload times from GitHub |
| `evening/`, `today/`, `noon/` | The [evening](../docs/evening_forecast.md), [same-day](../docs/today_forecast.md) and [noon](../docs/noon_2027.md) forecasts, with their downloads |
| `score/`, `practice/` | NYISO's load files for the [daily score](../docs/daily_run.md#the-daily-score) and the practice days of December 2026 |
| `stamps/` | Signed [time-stamps](../docs/daily_run.md#the-time-stamps) of the records |
| `combined/` | Gridcast's [forecast of record](../docs/combined_2027.md) for 2027 |
| `mix/` | Forecasts and pretrained model of the [mix with two other methods](../docs/mix_2027.md) |
| `public/` | Gridcast's own levels [as published](../forecasts/README.md#gridcasts-own-forecast-is-public) |
| `public_combined/` | The combined forecast's levels as published, and the list of the [forecast of record](../forecasts/README.md#the-forecast-of-record) |
| `others/` | NYISO's forecast and the simple rule for days that are over, [as published](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) |
| `research/` | Downloads, tables and forecasts of single [studies](../docs/README.md#studies-on-past-years), whose pages name the data. Most hold NYISO's load and load forecasts, from 2000 to 2020 |

## Sources and terms

The linked terms were read on December 28, 2026. When a source's values count as known to a forecast is fixed in the
[test rules](../forecasts/README.md#what-each-forecast-could-know).

| Source | Used for | Terms |
|---|---|---|
| NYISO's public archive and OASIS portal | Load, prices of energy and reserves, storm alerts, NYISO's forecasts of load, weather and rooftop solar | The [legal notice](https://www.nyiso.com/legal-notice) grants no license. Do not republish raw files without asking NYISO. It says nothing about keeping data files, so saved copies stay private. Exception, by my decision of December 28, 2026: the middle of NYISO's load forecast for New York City is public for [days that are over](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site) |
| NYISO's look-ahead, its price forecast for the next 2.5 hours (`EXT_RTO_CTS_PRICE`, portal only) | Short-range price test. The price is that of the Hudson (HTP) line, not the zone's | As above. Archive starts December 6, 2025 |
| National Weather Service, National Blend of Models: archive from the Iowa Environmental Mesonet, daily bulletins from NOAA's public bucket | Day-ahead weather forecasts | U.S. government data. The Mesonet's pages are [public domain](https://mesonet.agron.iastate.edu/disclaimer.php), credit appreciated. It limits request rates |
| National Weather Service API. From the Mesonet: station readings, climate reports, older bulletins (GFS and NAM MOS). From NOAA's buckets: GEFS and HRRR archives | The app's weather, studies of older years and of [hot days](../docs/hot_days_weather.md) | As above |
| Open-Meteo | ECMWF forecasts, ERA5 reanalysis | [CC BY 4.0](https://open-meteo.com/en/licence), with a link wherever the data is shown. The [free API](https://open-meteo.com/en/terms) is non-commercial |
| U.S. Energy Information Administration, EIA-930 | Cross-check of load, and what the city used in the [app](../app/README.md) | [Public domain](https://www.eia.gov/about/copyrights_reuse.php), with a dated acknowledgment |
| ENERGY STAR product lists, a Department of Energy comparison | The app's [appliances](../app/README.md#appliances) | U.S. government sources |
| Con Edison's average bills | The app's price of electricity | [Its terms](https://www.coned.com/en/terms-and-conditions) allow personal, non-commercial use. Copying needs consent |
| Metropolitan Transportation Authority (MTA), through data.ny.gov | Subway riders ([tested](../docs/new_data.md), not used). The app's [subway signs](../app/README.md#the-street) | [Open NY terms](https://data.ny.gov/download/77gx-ii52/application/pdf): free use, but not of trademarks. The colored circles are the MTA's |
| New York State's Utility Energy Registry (NYSERDA), through data.ny.gov | What homes and businesses use by ZIP code and month, for [each district's demand](../docs/local_demand.md) | [Open NY terms](https://data.ny.gov/download/77gx-ii52/application/pdf) |
| New York City's open data: tax lots, large buildings' energy reports, public housing's electricity, district and ZIP code outlines | The same | ["No restrictions on the use"](https://www.nyc.gov/opendata/get-started/FAQs) |
| ComStock and ResStock, National Laboratory of the Rockies | Hours of each kind of building, for the same | Free use with [credit](../docs/local_demand.md#run-it) |
| New York State, CDC, New York City's health department, archived federal hospital file | Healthcare, [the topic not chosen](../docs/feasibility_report.md#why-not-healthcare) | Open NY terms, U.S. government data. None recorded for the city's files |

## Traps

- `weather_forecast.parquet` holds two sources for the same hours. Filter on `source` before joining.
- ECMWF rows with `hindcast = true` were not issued at the time. Their `available_at` is empty on purpose.
- The hourly real-time price file includes the current, unfinished hour. Drop it in a live pipeline.
- NYISO's main archive lacks 19 days of hourly real-time prices in July 2026. The code takes these costly days from the portal: leaving them out [changes results](../docs/feasibility_report.md#data-problems-found-and-handled).
- 5-minute prices are stamped at the *end* of the interval, hourly values at the *start* of the hour.
- Today's 5-minute price file also holds NYISO's look-ahead, up to 2.5 hours, later overwritten with actual prices. Never treat a future stamp as an observed price.
- The look-ahead holds placeholders near -$999 in 24 hours (February 25 and September 16, 2026). The scored test left them in; a live system should discard them.
- NYISO's official load is stuck in several runs over 11 hours on May 5 and 6, 2025.
- NYISO's portal lists older posting times with the offset -04:56. Ignore it: the clock time is already New York time.
- NYISO's weather file of one day holds the forecast for the next. Rows marked `actual` are the three days before the file date.
- NYISO's weather files for May to December 2019 were reposted in January 2020 and carry that time.
- NYISO's zonal bid load (buyers' orders for the next day) comes at about 09:40, since late July 2026 often minutes after 10:00. Check each file's time.
