# Data

`bronze/`, `silver/`, `live/`, `evening/`, `today/` and `research/` are not in version control, because they hold source data. Recreate the first two, except `bronze/nyiso_first/`, with the scripts in the main README. (The computer that keeps the daily record restores them [from its second copy](../docs/daily_run.md#after-losing-the-disk) instead, because rebuilt tables may differ slightly.) The daily files in [forecasts/](../forecasts/README.md) are not tracked either, because they contain NYISO's published Zone J load forecast: only the ledger with their checksums is. This project is not affiliated with NYISO.

| Folder | Content |
|---|---|
| `bronze/` | Files as downloaded (of a few large ones only the part used), named by checksum, with one `manifest.jsonl` per source (URL, checksum, size, retrieval time) |
| `bronze/nyiso_first/` | First versions of NYISO files that its archive may later replace, and their revisions, saved by [their own daily task](../docs/daily_run.md#first-versions-of-other-nyiso-files). They cannot be downloaded again |
| `silver/` | Parquet tables: the parsed sources, one row per source row, and tables joined from them |
| `audit/` | Results behind the reports. The files with our own scores are tracked; the data audits, which quote source values, are not |
| `live/` | Exact inputs of each daily forecast, monthly training tables, the times GitHub gives the uploads, and the run log |
| `evening/`, `today/` | Downloads, forecasts, ledger and log of the [evening](../docs/evening_forecast.md) and [same-day](../docs/today_forecast.md) forecasts |
| `research/` | Downloads of single studies: load, load forecasts and temperatures of 2005 to 2019 ([weekend holidays](../docs/next_load_model.md), [school days](../docs/school_days.md)), buyers' orders, older weather bulletins and subway riders ([data other than weather](../docs/new_data.md)), the [fresher weather bulletins](../docs/fresher_bulletin.md) with their upload times, the model's inputs for October 2008 to December 2020 ([another structure](../docs/structure.md)), and the forecasts of [other methods](../docs/other_methods.md) for 2011 to 2019, 2025 and 2026 |

## Sources and terms

| Source | Used for | Terms |
|---|---|---|
| NYISO public archive and OASIS portal | Load, prices, ISO load forecast, NYISO's weather and rooftop-solar forecasts | [Legal notice](https://www.nyiso.com/legal-notice) grants no licence. Do not republish raw files without asking NYISO. It says nothing about keeping data files (read on 26 December 2026), so saved copies stay private. |
| NYISO look-ahead (`EXT_RTO_CTS_PRICE`, portal only) | Short-range price test | As above; archive starts 6 December 2025 |
| NWS National Blend of Models: the archive from Iowa Environmental Mesonet, the daily run's bulletins from NOAA's public bucket | Day-ahead weather forecasts | US government data; the Mesonet limits request rates |
| Open-Meteo | ECMWF forecasts, ERA5 reanalysis | [CC BY 4.0](https://open-meteo.com/en/terms), link required wherever the data is shown; the free API is non-commercial |
| EIA-930 | Cross-check of load; the [app's live page](../app/README.md#the-live-page) | Public domain, with a dated acknowledgment |
| National Weather Service API, and station readings via Iowa Environmental Mesonet | The app's live page | US government data |
| Metropolitan Transportation Authority, by way of data.ny.gov | Subway riders, [tested for the load forecast](../docs/new_data.md) and not used | Open NY terms |
| NYS Open Data, CDC, HHS archive | Healthcare alternative | Open NY terms; US government data |

## Traps

- `weather_forecast.parquet` holds two sources for the same hours. Filter on `source` before joining.
- ECMWF rows with `hindcast = true` were not issued at the time. Their `available_at` is empty on purpose.
- The hourly real-time price file includes the current, unfinished hour. A live pipeline must drop it.
- 5-minute prices are stamped at the *end* of the interval; hourly values at the *start* of the hour.
- Today's 5-minute price file also contains NYISO's look-ahead, up to 2.5 hours into the future. Those rows are later overwritten with actual prices. Never treat a future stamp as an observed price.
- NYISO's look-ahead holds placeholder values near -$999 in 24 hours (25 February and 16 September 2026). The scored test left them in; a live system should discard them.
- NYISO load is stuck in several runs over 11 hours on 5 and 6 May 2025, in the official data.
- NYISO's portal lists older posting times with the offset -04:56. The clock time is already New York time; ignore the offset.
- NYISO's weather file dated D-1 holds the forecast for D. Rows marked `actual` are the three days before the file date.
- NYISO's weather files for May to December 2019 carry posting times of January 2020, when they were posted again.
- NYISO's zonal bid load (what buyers ordered for the next day) is posted at about 09:40, but since late July 2026 often a few minutes after 10:00. Check each file's own time.
