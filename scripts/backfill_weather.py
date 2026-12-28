"""Download day-ahead weather forecasts and observations for New York City.

    python scripts/backfill_weather.py [--start 2023-01-01] [--end 2026-11-30]

Dates are local days D. Writes data/silver/weather_forecast.parquet and
data/silver/weather_observed.parquet, then prints coverage, missing and late
runs, hours not available at the decision time and forecast error by lead time.

The load model needs only the bulletins of the National Weather Service and their
upload times, so these come first. Open-Meteo answers a limited number of requests
a day. If it refuses, start this again the next day: finished files are kept.
"""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast.ingestion import bronze, weather  # noqa: E402

FIRST_ECMWF_DAY = pd.Timestamp("2024-03-15")  # first archived run is 2024-03-14 00 UTC


def report(forecast: pd.DataFrame, observed: pd.DataFrame, missing: list[pd.Timestamp], late: list[pd.Timestamp]) -> None:
    print(f"missing ecmwf runs: {[f'{r:%Y-%m-%d}' for r in missing]}")
    print(f"nbm bulletins uploaded only after 10:00 Eastern on D-1: {[f'{r:%Y-%m-%d %HZ}' for r in late]}")
    age = forecast["local_day"].dt.tz_localize("UTC") - forecast["run_time"]
    older = forecast[(forecast["source"] == "nbm") & (age > pd.Timedelta(days=1))]
    print(f"nbm hours taken from an older bulletin (usual one late or missing): {len(older)}")
    for day, run in older.groupby("local_day")["run_time"].first().items():
        print(f"  {day:%Y-%m-%d} from {run:%Y-%m-%d %HZ}")
    # a missing available_at (hindcasts) compares as False, so those hours count as not available
    in_time = forecast["available_at"] <= weather.decision_time(pd.DatetimeIndex(forecast["local_day"]))
    truth = observed[["valid_time", "station_temperature_2m", "temperature_2m"]]
    table = forecast.assign(in_time=in_time).merge(truth, on="valid_time", suffixes=("", "_era5"))
    for (source, hindcast), f in table.groupby(["source", "hindcast"]):
        nulls = f[weather.VARIABLES].isna().sum()
        error = {t: float(round((f["temperature_2m"] - f[c]).abs().mean(), 2))
                 for t, c in {"station": "station_temperature_2m", "era5": "temperature_2m_era5"}.items()}
        print(f"{source}{' hindcast' if hindcast else ''}: {len(f):,}/{len(observed):,} hours, "
              f"{int((~f['in_time']).sum()):,} not available at the decision, "
              f"nulls {nulls[nulls > 0].to_dict()}, MAE vs {error}")


def report_lead_growth(leads: pd.DataFrame, observed: pd.DataFrame) -> None:
    """MAE by lead day over valid hours forecast at all three, so clock hour cannot drive it."""
    obs = observed.set_index("valid_time")["station_temperature_2m"]
    leads = leads.assign(error=(leads["temperature_2m"] - leads["valid_time"].map(obs)).abs(),
                         lead_day=leads["lead_hours"] // 24).dropna(subset=["error"])
    leads = leads[leads["lead_day"] < 3]
    shared = leads.groupby(["source", "valid_time"])["lead_day"].transform("nunique") == 3
    print("temperature MAE vs station, by lead (0-23 h, 24-47 h, 48-71 h):")
    print(leads[shared].pivot_table(index="source", columns="lead_day", values="error").round(2).to_string())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", default="2023-01-01")
    p.add_argument("--end", default="2026-11-30")
    a = p.parse_args()
    t = time.time()
    weather.fetch_yearly(a.start, a.end)
    print(f"yearly files fetched {time.time() - t:.0f}s")
    late = weather.fetch_nbm_uploads(a.start, a.end)
    print(f"nbm upload times fetched {time.time() - t:.0f}s")
    missing = weather.fetch_ecmwf(pd.date_range(max(pd.Timestamp(a.start), FIRST_ECMWF_DAY), a.end))
    print(f"ecmwf runs fetched {time.time() - t:.0f}s")
    forecast, observed = weather.load_forecast(a.start, a.end), weather.load_observed(a.start, a.end)
    for name, frame in {"weather_forecast": forecast, "weather_observed": observed}.items():
        path = bronze.SILVER / f"{name}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(path, index=False)
        print(f"silver: {name:17s} {len(frame):>7,} rows  {path.stat().st_size / 1e6:.1f} MB")
    report(forecast, observed, missing, late)
    report_lead_growth(weather.load_all_leads(a.start, a.end), observed)
    print(f"total {time.time() - t:.0f}s")
