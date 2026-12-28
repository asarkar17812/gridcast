# Data

Of the folders here only [audit/](audit) is in version control, and only the files that [.gitignore](../.gitignore) names. The
others hold source data or what the daily programs keep, and stay on the computer that made them. The
[commands to reproduce the results](../docs/reproduce.md#the-commands-in-order) make `bronze/` and `silver/` again, except
`bronze/nyiso_first/`. On the computer that keeps the daily record do not rebuild them, because rebuilt tables may differ
slightly: [after a loss](../docs/daily_run.md#after-losing-the-disk) it uses its second copy.

The daily files in [forecasts/](../forecasts/README.md) are not tracked either, because they contain NYISO's published Zone J
load forecast: only the ledger with their checksums is. This project is not affiliated with NYISO.

| Folder | Content |
|---|---|
| `bronze/` | Files as downloaded (of a few large ones only the part used), named by checksum, with one `manifest.jsonl` per source (URL, checksum, size, retrieval time) |
| `bronze/nyiso_first/` | First versions of NYISO files that its archive may later replace, and their revisions, saved by [their own daily task](../docs/daily_run.md#first-versions-of-other-nyiso-files). They cannot be downloaded again |
| `silver/` | Parquet tables: the parsed sources, one row per source row, and tables joined from them |
| `audit/` | Results behind the reports. The files with our own scores are tracked; the data audits, which quote source values, are not |
| `live/` | Exact inputs of each daily forecast, monthly training tables, the times GitHub gives the uploads, and the run log |
| `evening/`, `today/`, `noon/` | Downloads, forecasts, ledger and log of the [evening](../docs/evening_forecast.md), [same-day](../docs/today_forecast.md) and [noon](../docs/noon_2027.md) forecasts |
| `score/` | Downloads, ledger and log of the [daily score](../docs/daily_run.md#the-daily-score) |
| `practice/` | NYISO's load files for the practice days of December 2026, kept by `scripts/practice_score.py` |
| `stamps/` | The signed [time-stamps](../docs/daily_run.md#the-time-stamps) of the records, with their list and log |
| `mix/` | Forecasts, ledger and log of the [mix with two other methods](../docs/mix_2027.md), and its pretrained model |
| `public/` | Gridcast's own levels [as they are published](../forecasts/README.md#gridcasts-own-forecast-is-public), with their ledger and log |
| `others/` | The operator's forecast and the simple rule for days that are over, [as they are published](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site), with their ledger and log |
| `research/` | What single studies keep: extra downloads, built tables and forecasts. [Weekend holidays](../docs/next_load_model.md) and [school days](../docs/school_days.md): load, load forecasts and temperatures of 2005 to 2019. [Data other than weather](../docs/new_data.md): buyers' orders, older weather bulletins, subway riders. [Fresher bulletins](../docs/fresher_bulletin.md), with their upload times. [Another structure](../docs/structure.md): the model's inputs for October 2008 to December 2020. [Extreme days](../docs/extreme_days.md): inputs and forecasts for 2001 to 2008. [Weather on hot days](../docs/hot_days_weather.md): tables from weather archives. Forecasts of [other methods](../docs/other_methods.md) and of [what each part adds](../docs/what_each_part_adds.md) |

## Sources and terms

| Source | Used for | Terms |
|---|---|---|
| NYISO public archive and OASIS portal | Load, prices of energy and reserves, storm alerts, ISO load forecast, NYISO's weather and rooftop-solar forecasts | [Legal notice](https://www.nyiso.com/legal-notice) grants no licence. Do not republish raw files without asking NYISO. It says nothing about keeping data files (read on 26 December 2026), so saved copies stay private. *28 December 2026:* by the author's decision one figure is published without the raw files: the middle of the ISO load forecast for New York City on days that are over, [as the rules of the test say](../forecasts/README.md#the-operators-forecast-and-the-simple-rule-drawn-on-the-site). |
| NYISO's look-ahead, its own price forecast for the next 2.5 hours (`EXT_RTO_CTS_PRICE`, portal only) | Short-range price test. The price is that of the Hudson (HTP) line, not the zone's | As above; archive starts 6 December 2025 |
| NWS National Blend of Models: the archive from Iowa Environmental Mesonet, the daily run's bulletins from NOAA's public bucket | Day-ahead weather forecasts | US government data; the Mesonet limits request rates |
| Open-Meteo | ECMWF forecasts, ERA5 reanalysis | [CC BY 4.0](https://open-meteo.com/en/terms), link required wherever the data is shown; the free API is non-commercial |
| EIA-930 | Cross-check of load; the app's [live page](../app/README.md#the-live-page), [real days](../app/README.md#the-real-days) and [averages of past days](../app/README.md#the-averages-of-past-days) | Public domain, with a dated acknowledgment |
| National Weather Service API, and station readings and daily climate reports via Iowa Environmental Mesonet | The app's live page and year | US government data |
| NWS station bulletins (GFS and NAM MOS), via Iowa Environmental Mesonet | Studies of years before the National Blend of Models | US government data |
| NOAA's GEFS and HRRR archives, from NOAA's public buckets | [Weather on hot days](../docs/hot_days_weather.md) | US government data |
| ENERGY STAR product lists (data.energystar.gov), a U.S. Department of Energy comparison, Con Edison's average bills | The app's [appliance figures](../app/README.md#appliances) | The first two are U.S. government sources. No terms of Con Edison's page are recorded here |
| Metropolitan Transportation Authority, by way of data.ny.gov | Subway riders, [tested for the load forecast](../docs/new_data.md) and not used; line colours of the app's [subway signs](../app/README.md#the-street) | Open NY terms. The coloured circles are the MTA's trademarks |
| NYS Open Data, CDC, HHS archive | Healthcare alternative | Open NY terms; US government data |

## Traps

- `weather_forecast.parquet` holds two sources for the same hours. Filter on `source` before joining.
- ECMWF rows with `hindcast = true` were not issued at the time. Their `available_at` is empty on purpose.
- The hourly real-time price file includes the current, unfinished hour. A live pipeline must drop it.
- NYISO's main archive lacks 19 days of hourly real-time prices in July 2026. The code takes them from the newer portal, because leaving out such costly days [changes results](../docs/feasibility_report.md#data-problems-found-and-handled).
- 5-minute prices are stamped at the *end* of the interval; hourly values at the *start* of the hour.
- Today's 5-minute price file also contains NYISO's look-ahead, up to 2.5 hours into the future. Those rows are later overwritten with actual prices. Never treat a future stamp as an observed price.
- NYISO's look-ahead holds placeholder values near -$999 in 24 hours (25 February and 16 September 2026). The scored test left them in; a live system should discard them.
- NYISO load is stuck in several runs over 11 hours on 5 and 6 May 2025, in the official data.
- NYISO's portal lists older posting times with the offset -04:56. The clock time is already New York time; ignore the offset.
- NYISO's weather file dated D-1 holds the forecast for D. Rows marked `actual` are the three days before the file date.
- NYISO's weather files for May to December 2019 carry posting times of January 2020, when they were posted again.
- NYISO's zonal bid load (what buyers ordered for the next day) is posted at about 09:40, but since late July 2026 often a few minutes after 10:00. Check each file's own time.
