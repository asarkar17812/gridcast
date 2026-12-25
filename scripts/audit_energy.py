"""Audit the NYISO energy data: coverage, time convention, plausibility, vintages, publication times.

    python scripts/audit_energy.py

Needs data/silver (scripts/backfill_nyiso.py). Downloads, once, the 5-minute archives, EIA's bulk
file (0.7 GB) and Wayback Machine copies of NYISO pages into data/bronze. Prints a summary and
writes data/audit/energy.json. "ET" is New York wall-clock time; load is MW, prices are $/MWh.
"""
import argparse
import json
import re
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast.ingestion import bronze, nyiso  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

START, END = pd.Timestamp("2023-01-01"), pd.Timestamp("2026-11-30")  # local dates, inclusive
DAYS = pd.date_range(START, END)
HOURS = pd.date_range(START, END + pd.Timedelta(hours=23), freq="h", tz=EASTERN).tz_convert("UTC")
MONTHS = [p.strftime("%Y%m") for p in pd.period_range(START, END, freq="M")]
HOUR = pd.Timedelta(hours=1)
LONGEST_INTERVAL = 0.25  # hours; real intervals of 10-15 minutes reproduce the official price, a longer step is a gap
ZONE = "N.Y.C."
HOURLY = ["load", "dam_lbmp", "rt_lbmp"]
EIA_URL = "https://www.eia.gov/opendata/bulk/EBA.zip"
LISTINGS = {"P-7list": "load_forecast", "P-2Alist": "dam_lbmp", "P-4Alist": "rt_lbmp", "P-58Clist": "load"}


def silver(report: str) -> pd.DataFrame:
    d = pd.read_parquet(bronze.SILVER / f"nyiso_{report}.parquet")
    d["zone"] = d.zone.str.upper()
    return d[(d.file_date >= START) & (d.file_date <= END)]


def series(d: pd.DataFrame, zone: str = ZONE) -> pd.Series:
    return d[d.zone == zone].set_index("valid_time").value.sort_index()


def et(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return index.tz_convert(EASTERN)


def records(d: pd.DataFrame, digits: int = 2) -> list[dict]:
    d = d.round(digits).reset_index()
    for c in d:
        if d[c].dtype.kind == "M" or isinstance(d[c].dtype, pd.DatetimeTZDtype):
            d[c] = d[c].dt.strftime("%Y-%m-%d %H:%M")
    return json.loads(d.to_json(orient="records", date_format="iso"))


# ---------------------------------------------------------------- 1. coverage


def coverage(data: dict[str, pd.DataFrame], five: dict[str, pd.DataFrame]) -> dict:
    out = {"hours_expected": len(HOURS)}
    internal = sorted(data["load"].zone.unique())
    for report, d in {**data, **five}.items():
        files = pd.DatetimeIndex(d.file_date.unique())
        row = {"files": len(files), "missing_files": [str(x.date()) for x in DAYS.difference(files)]}
        row["unparsed_times"] = int(d.valid_time.isna().sum())
        row["null_values"] = int(d.value.isna().sum())
        if report in HOURLY:
            g = d[d.zone.isin(internal)].groupby("zone").valid_time
            row["hours_per_zone"] = {z: int(x[x.isin(HOURS)].nunique()) for z, x in g}
            row["duplicate_hours_per_zone"] = {z: int(x.duplicated().sum()) for z, x in g}
            n = d[d.zone == ZONE].groupby("file_date").size()
            row["days_without_24_rows"] = {str(k.date()): int(v) for k, v in n[n != 24].items()}
        out[report] = row

    f = data["load_forecast"]
    n = f[f.zone == ZONE].groupby("file_date").size()
    twice = f[f.duplicated(["file_date", "zone", "local_time"], keep=False)]
    pair = twice.pivot(index=["zone", "file_date"], columns="occurrence", values="value")
    out["load_forecast"] |= {
        "rows_per_file": {int(k): int(v) for k, v in n.value_counts().items()},
        "short_files_120_rows": [str(k.date()) for k in n[n == 120].index],
        "duplicates": int(f.duplicated(["file_date", "zone", "valid_time"]).sum()),
        "autumn_repeated_hour_pairs": len(pair),
        "autumn_pairs_with_equal_values": int((pair[0] == pair[1]).sum()),
    }
    return out


# ---------------------------------------------------------------- 2. five-minute cross-checks


def parse_five(job: tuple[str, str]) -> pd.DataFrame:
    report, month = job
    return nyiso.parse_month(report, bronze.latest(nyiso.SOURCE, f"{report}/{month}"))


def five_minute(report: str, pool: ProcessPoolExecutor) -> pd.DataFrame:
    with ThreadPoolExecutor(4) as threads:
        list(threads.map(lambda m: nyiso.fetch_month(report, m), MONTHS))
    d = pd.concat(pool.map(parse_five, [(report, m) for m in MONTHS]), ignore_index=True)
    d["zone"] = d.zone.str.upper()
    return d


def load_convention(load: pd.Series, five: pd.DataFrame) -> dict:
    """Mean absolute gap between the hourly value and the 5-minute mean of the hour after / before its stamp."""
    p = five[five.zone == ZONE].dropna(subset=["value"]).set_index("valid_time").value
    mean = p.groupby(p.index.floor("h")).mean()
    c = pd.DataFrame({"official": load, "beginning": mean, "ending": mean.set_axis(mean.index + HOUR)}).dropna()
    gap = c[["beginning", "ending"]].sub(c.official, axis=0).abs()
    month = et(c.index).strftime("%Y-%m")
    pick = gap[month.isin(["2024-01", "2025-01", "2026-01", "2024-07", "2025-07", "2026-07"])]
    return {
        "hours": len(c),
        "mae_if_hour_beginning": round(gap.beginning.mean(), 2),
        "mae_if_hour_ending": round(gap.ending.mean(), 2),
        "winter_summer_months": pick.groupby(et(pick.index).strftime("%Y-%m")).mean().round(1).to_dict("index"),
    }


def hourly_price(p: pd.Series) -> pd.DataFrame:
    """Duration-weighted hourly mean of prices stamped at the END of their interval; gaps are not covered."""
    p = p.sort_index()
    end = p.index.asi8 / 3.6e12  # hours since epoch
    hour = np.ceil(end - 1e-9) - 1
    begin = np.maximum(np.maximum(np.r_[hour[0], end[:-1]], hour), end - LONGEST_INTERVAL)
    d = pd.DataFrame({"hour": hour, "w": end - begin, "x": (end - begin) * p.to_numpy(), "p": p.to_numpy()})
    g = d.groupby("hour")
    out = pd.DataFrame({"rebuilt": g.x.sum() / g.w.sum(), "covered": g.w.sum(), "n": g.size(),
                        "low": g.p.min(), "high": g.p.max()})  # fmt: skip
    out.index = pd.to_datetime((out.index * 3.6e12).astype("int64"), utc=True)
    return out


def rebuild_prices(rt: pd.DataFrame, five: pd.DataFrame, dam: pd.Series) -> tuple[dict, pd.DataFrame]:
    zones, nyc = {}, None
    for zone, p in five.groupby("zone"):
        c = hourly_price(p.set_index("valid_time").value).reindex(HOURS)
        c["official"] = series(rt, zone).reindex(HOURS)
        gap = (c.official - c.rebuilt).abs()
        zones[zone] = {"hours_compared": int(gap.notna().sum()), "median": round(gap.median(), 4),
                       "p99": round(gap.quantile(0.99), 4), "max": round(gap.max(), 2),
                       "over_1_dollar": int((gap > 1).sum())}  # fmt: skip
        if zone == ZONE:
            nyc, worst = c, c.assign(gap=gap)[(gap > 1) | c.rebuilt.isna() | (c.covered < 0.999)]
    nyc["dam"] = dam
    nyc["price"] = nyc.official.fillna(nyc.rebuilt)
    hole = nyc[nyc.official.isna()]
    worst.index = et(worst.index)
    summary = {
        "zones": zones,
        "nyc_hours_not_matching": records(worst.rename_axis("et")),
        "hours_absent_from_official": len(hole),
        "absent_hours_mean": round(hole.price.mean(), 2) if len(hole) else None,
        "absent_hours_max": round(hole.price.max(), 2) if len(hole) else None,
        "absent_hours_over": {k: int((hole.price > k).sum()) for k in (200, 500, 1000)},
        "same_year_present_hours_over": {
            k: int((nyc.official[et(nyc.index).year == 2026] > k).sum()) for k in (200, 500, 1000)
        },
    }
    return summary, nyc


# ---------------------------------------------------------------- 3. plausibility


def plausibility(load: pd.Series, nyc: pd.DataFrame, five_load: pd.DataFrame) -> dict:
    d = pd.DataFrame({"rt": nyc.price, "dam": nyc.dam, "load": load})
    d.index = et(d.index)
    year = d.index.year
    same = d[d.index.month <= 11]  # 2026 ends in November, so compare January-November of every year
    mean = same.groupby(same.index.year)[["rt", "dam"]].mean()
    out: dict = {"by_year_jan_nov": {}, "mean_rt_over_mean_dam_jan_nov": (mean.rt / mean.dam).round(3).to_dict(), "test_shift": {}}
    for c in d:
        rows = {}
        for y, s in same[c].groupby(same.index.year):
            day = s.groupby(s.index.date).agg(["max", "min"])
            rows[y] = {"mean": s.mean(), "std": s.std(), "min": s.min(), "p50": s.median(), "p95": s.quantile(0.95),
                       "p99": s.quantile(0.99), "max": s.max(), "mean_daily_range": (day["max"] - day["min"]).mean()}  # fmt: skip
            if c != "load":
                rows[y] |= {f"over_{k}": int((s > k).sum()) for k in (100, 200, 300, 500, 1000)} | {"negative": int((s < 0).sum())}
        out["by_year_jan_nov"][c] = {y: {k: round(float(v), 2) for k, v in r.items()} for y, r in rows.items()}
        train, test = d.loc[year <= 2025, c], d.loc[year == 2026, c]
        out["test_shift"][c] = {
            f"train_p{q * 100:g}": {"value": round(train.quantile(q), 1), "share_of_2026_above": round((test > train.quantile(q)).mean(), 4)}
            for q in (0.5, 0.95, 0.99, 0.999)
        } | {"train_max": train.max(), "hours_of_2026_above_train_max": int((test > train.max()).sum())}
    out["rt_std_by_month"] = {f"{y}-{m:02d}": round(v, 1) for (y, m), v in d.rt.groupby([year, d.index.month]).std().items()}

    top = nyc.assign(load=load)
    top.index = et(top.index).rename("et")
    keep = ["official", "rebuilt", "n", "low", "high", "dam", "load"]
    out["highest_rt_hours"] = records(top.loc[top.price.nlargest(25).index, keep])
    out["lowest_rt_hours"] = records(top.loc[top.price.nsmallest(8).index, keep])
    out["highest_dam_hours"] = records(top.loc[top.dam.nlargest(8).index, ["dam", "price", "load"]])
    jump = d.load.diff()
    out["largest_load_steps"] = records(pd.DataFrame({"step": jump, "load": d.load}).loc[jump.abs().nlargest(10).index].rename_axis("et"))
    g = five_load.dropna(subset=["value"]).assign(hour=lambda x: x.valid_time.dt.floor("h")).groupby(["zone", "hour"]).value
    g = g.agg(["size", "nunique"])
    frozen = g[(g["size"] >= 10) & (g["nunique"] == 1)].reset_index()
    out["frozen_load_hours"] = {z: list(et(pd.DatetimeIndex(x)).strftime("%Y-%m-%d %H:%M")) for z, x in frozen.groupby("zone").hour}
    return out


# ---------------------------------------------------------------- 4. EIA-930


def eia_series() -> dict[str, pd.Series]:
    """Hourly NYIS demand forecast and Zone J demand from EIA's bulk file (UTC, hour ending)."""
    row = bronze.latest("eia", "EBA_bulk") or bronze.store("eia", "EBA_bulk", ".zip", bronze.get(EIA_URL))
    want = {b'"EBA.NYIS-ZONJ.D.H"': "zone_j", b'"EBA.NYIS-ALL.DF.H"': "forecast"}
    out = {}
    with zipfile.ZipFile(bronze.ROOT / row["path"]) as z, z.open("EBA.txt") as f:
        for line in f:
            name = next((v for k, v in want.items() if k in line[:60]), None)
            if name:
                stamp, value = zip(*json.loads(line)["data"])
                index = pd.to_datetime(pd.Series(stamp), format="%Y%m%dT%H", utc=True)
                out[name] = pd.Series(pd.to_numeric(pd.Series(value)).to_numpy(), index=pd.DatetimeIndex(index)).sort_index()
    return out


def compare_eia(load: pd.Series, forecast: pd.DataFrame, eia: dict[str, pd.Series]) -> dict:
    out: dict = {"offset_test": {}}
    zone_j = eia["zone_j"]
    for k in range(-2, 4):
        gap = (load - zone_j.set_axis(zone_j.index - k * HOUR).reindex(load.index)).abs().dropna()
        out["offset_test"][f"eia_stamp_is_ours_plus_{k}h"] = {"hours": len(gap), "mae": round(gap.mean(), 2), "within_1_mw": round((gap <= 1).mean(), 5)}
    e = zone_j.set_axis(zone_j.index - HOUR).reindex(load.index)
    gap = load - e
    out["hours_missing_at_eia"] = {int(y): int(n) for y, n in e.isna().groupby(et(e.index).year).sum().items()}
    bad = pd.DataFrame({"nyiso": load, "eia": e})[gap.abs() > 1]

    def shift(t: pd.Timestamp, value: float) -> int | None:
        """How many hours later NYISO has the value EIA shows (EIA drops the decimals)."""
        return next((k for k in (1, 2, 3, -1, -2, -3) if np.floor(load.get(t + k * HOUR, np.nan)) == value), None)

    bad["eia_equals_nyiso_hours_later"] = pd.array([shift(t, v) for t, v in bad.eia.items()], dtype="Int64")
    bad.index = et(bad.index).rename("et")
    out["hours_differing_by_over_1_mw"] = records(bad)

    # EIA receives the forecast in a file NYISO posts at 05:00 on the day itself: an independent vintage.
    df = eia["forecast"].set_axis(eia["forecast"].index - HOUR)
    own = forecast[(forecast.zone == "NYISO") & (forecast.lead == 0)].set_index("valid_time").value
    c = pd.DataFrame({"isolf": own, "eia": df}).dropna()
    wrong = c[(c.isolf - c.eia).abs() >= 1]
    out["forecast_vintage"] = {"hours": len(c), "exact": int(len(c) - len(wrong)), "mismatch_where_eia_is_zero": int((wrong.eia == 0).sum()),
                               "mismatch_days": sorted({str(x) for x in et(wrong.index).date})}  # fmt: skip
    return out


# ---------------------------------------------------------------- 5. ISO load forecast


def score(value: pd.Series, actual: pd.Series) -> dict:
    e = value - actual
    return {"mae": round(e.abs().mean(), 1), "wape_pct": round(100 * e.abs().sum() / actual.sum(), 2), "bias": round(e.mean(), 1)}


def iso_forecast(f: pd.DataFrame, load: pd.DataFrame) -> dict:
    f = f.merge(load[["zone", "valid_time", "value"]].rename(columns={"value": "actual"}), on=["zone", "valid_time"], how="left")
    nyc = f[(f.zone == ZONE) & f.actual.notna()].copy()
    last_week = (nyc.local_time - pd.Timedelta(days=7)).dt.tz_localize(EASTERN, ambiguous=np.ones(len(nyc), bool), nonexistent="shift_forward")
    nyc["last_week"] = series(load).reindex(pd.DatetimeIndex(last_week.dt.tz_convert("UTC"))).to_numpy()
    nyc = nyc.dropna(subset=["last_week"])
    d0, d1 = nyc[nyc.lead == 0], nyc[nyc.lead == 1]
    years = {}
    for y in [*range(2023, 2027), "all"]:
        a, b = (x if y == "all" else x[x.local_time.dt.year == y] for x in (d0, d1))
        years[y] = {"hours": len(a), "file_for_D": score(a.value, a.actual), "file_for_D_minus_1": score(b.value, b.actual),
                    "same_hour_last_week": score(a.last_week, a.actual)}  # fmt: skip
    peak = d0[d0.actual >= d0.actual.quantile(0.99)]
    internal = f[(f.lead == 0) & f.actual.notna()]

    # Files first written on day D itself, or at an odd hour: were they new forecasts or yesterday's file again?
    files = f.drop_duplicates("file_date").set_index("file_date").file_mtime
    grid = f.pivot(index=["file_date", "valid_time"], columns="zone", values="value")
    late = []
    for day in files[files > files.index - pd.Timedelta(hours=14)].index:
        both = grid.loc[day].join(grid.loc[day - pd.Timedelta(days=1)], how="inner", rsuffix="_old")
        same = bool((both[ZONE] == both[f"{ZONE}_old"]).all())
        late.append({"day": str(day.date()), "written_et": str(files[day]), "rows": len(grid.loc[day]), "copy_of_previous_file": same})
    return {
        "first_stamp_minus_file_date_h": sorted((f.groupby("file_date").local_time.min() - files.index.sort_values()).dt.total_seconds().div(3600).unique().tolist()),
        "accuracy_nyc": years,
        "accuracy_nyc_top_1pct_load_hours": {"hours": len(peak), "lowest_load_mw": round(peak.actual.min(), 1), "file_for_D": score(peak.value, peak.actual)},
        "accuracy_nyc_by_lead_day": {int(k): score(g.value, g.actual) for k, g in nyc.groupby("lead")},
        "wape_by_zone": {z: score(g.value, g.actual) for z, g in internal.groupby("zone")},
        "late_files": late,
    }


# ---------------------------------------------------------------- 6. publication times and vintages


def publication(data: dict[str, pd.DataFrame]) -> dict:
    out: dict = {}
    for report, d in data.items():
        m = d.drop_duplicates("file_date").set_index("file_date").file_mtime.sort_index()
        if report in ("dam_lbmp", "load_forecast"):  # published on D-1: clock time there
            clock = (m - (m.index - pd.Timedelta(days=1))).dt.total_seconds()
            q = {f"p{100 * k:g}": str(pd.Timedelta(seconds=round(clock.quantile(k, interpolation="higher")))) for k in (0, 0.05, 0.5, 0.95, 0.99, 1)}
            out[report] = {"days": len(m), "clock_on_D_minus_1": q,
                           "by_year_p50_p99_max": {int(y): [str(pd.Timedelta(seconds=round(g.quantile(k, interpolation="higher")))) for k in (0.5, 0.99, 1)] for y, g in clock.groupby(clock.index.year)},
                           "latest": {str(k.date()): str(m[k]) for k in clock.nlargest(12).index}}  # fmt: skip
        else:  # written through day D; a much later mtime means the file was revised
            lag = (m - m.index).dt.total_seconds() / 3600 - 24
            out[report] = {"days": len(m), "hours_after_day_end_p50": round(lag.median(), 2), "rewritten_over_12h_after": int((lag > 12).sum()),
                           "by_year": {int(y): int(n) for y, n in (lag > 12).groupby(lag.index.year).sum().items()},
                           "largest_days_after": {str(k.date()): round(v / 24, 1) for k, v in lag.nlargest(8).items()}}  # fmt: skip

    # Zip members carry no zone. The zip's HTTP Last-Modified is GMT and equals its newest member's mtime.
    gaps = []
    zips = [r for r in bronze.read_manifest(nyiso.SOURCE) if r["path"].endswith(".zip")]
    for row in {r["key"]: r for r in zips}.values():
        with zipfile.ZipFile(bronze.ROOT / row["path"]) as z:
            newest = max(datetime(*i.date_time) for i in z.infolist())
        header = pd.Timestamp(parsedate_to_datetime(row["last_modified"])).tz_convert(EASTERN)
        gaps.append((header.tzname(), abs((header.tz_localize(None) - newest).total_seconds()) <= 2))
    g = pd.DataFrame(gaps, columns=["zone", "equal"]).groupby("zone").equal.agg(["size", "sum"])
    out["zip_header_equals_newest_member_read_as_ET"] = {z: f"{int(r['sum'])} of {int(r['size'])}" for z, r in g.iterrows()}
    return out


def load_revisions(load: pd.DataFrame) -> list[dict]:
    """2026 load files rewritten after 05:00 on D+1, against Zone J as NYISO posted it for EIA at that hour."""
    m = load.drop_duplicates("file_date").set_index("file_date").file_mtime
    late = m[(m > m.index + pd.Timedelta(hours=29)) & (m.index >= pd.Timestamp("2026-01-01"))]
    nyc, out = load[load.zone == ZONE], []
    for day, written in late.sort_index().items():
        post = day + pd.Timedelta(days=1)
        name = f"NYISdaily{post.dayofyear:03d}{post.year}"
        row = bronze.latest("nyiso_eiadaily", name) or bronze.store("nyiso_eiadaily", name, ".csv", bronze.get(f"{nyiso.BASE}/eiadaily/{name}.csv"))
        first = pd.read_csv(bronze.ROOT / row["path"], dtype=str)
        first = first[(first["Data_Type"] == "D") & (first["Data_Code"] == "ZONJ")].filter(like="HR").iloc[0].dropna().astype(float).to_numpy()
        final = nyc[nyc.file_date == day].sort_values("valid_time").value.to_numpy()
        gap = np.abs(np.floor(final) - first) if len(first) == len(final) else None
        out.append({"day": str(day.date()), "rewritten_et": str(written), "hours_changed_over_1_mw": None if gap is None else int((gap > 1).sum()),
                    "max_change_mw": None if gap is None else float(gap.max()), "hours_first_posted": len(first)})  # fmt: skip
    return out


def wayback_copies() -> list[dict]:
    """Cached Wayback Machine captures of NYISO listing pages and forecast csvs, fetched one at a time."""
    jobs = []
    for page in [f"{p}.htm" for p in LISTINGS] + ["csv/isolf/*"]:
        key = "cdx_" + re.sub(r"\W+", "_", page)
        params = {"url": f"mis.nyiso.com/public/{page}", "from": "2023", "output": "json", "filter": "statuscode:200", "limit": "5000"}
        row = bronze.latest("wayback", key) or bronze.store("wayback", key, ".json", bronze.get("https://web.archive.org/cdx/search/cdx", params))
        found = json.loads((bronze.ROOT / row["path"]).read_text())[1:]
        jobs += [(x[1], x[2]) for x in found if page.endswith(".htm") or re.search(r"/\d{8}isolf\.csv$", x[2])]
    have = {r["key"]: r for r in bronze.read_manifest("wayback")}
    out = []
    for stamp, url in jobs:
        key = f"{stamp}_{url.rsplit('/', 1)[1].replace('.', '_')}"
        if key not in have:
            try:
                have[key] = bronze.store("wayback", key, "." + url.rsplit(".", 1)[1], bronze.get(f"https://web.archive.org/web/{stamp}id_/{url}"))
            except requests.RequestException as error:
                print(f"  not available from the Wayback Machine: {key} ({type(error).__name__})")
                continue
            time.sleep(4)
        out.append(have[key])
    return list({r["url"]: r for r in out}.values())  # two requests can resolve to one capture


def vintages() -> dict:
    """Was the archived file ever changed after it was first seen? Compare with older captures and live csvs."""
    members: dict = {}

    def member(report: str, day: str) -> tuple[datetime, bytes] | None:
        """The archived csv of one day, or None if its month was not downloaded or does not hold it."""
        if (report, day[:6]) not in members:
            row = bronze.latest(nyiso.SOURCE, f"{report}/{day[:6]}")
            z = zipfile.ZipFile(bronze.ROOT / row["path"]) if row else None
            members[report, day[:6]] = z, {i.filename[:8]: i for i in z.infolist()} if z else {}
        z, info = members[report, day[:6]]
        return (datetime(*info[day].date_time), z.read(info[day])) if day in info else None

    pages, csvs = [], []
    for row in wayback_copies():
        stamp, name = re.search(r"/web/(\d{14})id_/.*/([^/]+)$", row["url"]).groups()
        seen = pd.Timestamp(stamp, tz="UTC").tz_convert(EASTERN)
        body = (bronze.ROOT / row["path"]).read_bytes()
        if name.endswith(".csv"):
            now = member("load_forecast", name[:8])
            csvs.append({"file": name, "seen_et": str(seen)[:16], "identical_to_archive": now[1] == body if now else None})
            continue
        report = LISTINGS[name.removesuffix(".htm")]
        rows = re.findall(r'HREF="?csv/\w+/(\d{8})\w+\.csv.*?(\d\d/\d\d/\d\d \d\d:\d\d) E[SD]T', body.decode("latin1"), flags=re.S | re.I)
        done = [(d, u) for d, u in rows if report in ("load_forecast", "dam_lbmp") or d < seen.strftime("%Y%m%d")]
        changed = []
        for day, updated in done:
            now, then = member(report, day), datetime.strptime(updated, "%m/%d/%y %H:%M")
            if now is None or abs((now[0] - then).total_seconds()) > 61:
                changed.append({"file_date": day, "listed_as_updated": str(then), "archive_mtime": str(now[0]) if now else "not in downloaded archive"})
        days = sorted(d for d, _ in rows)
        pages.append({"report": report, "seen_et": str(seen)[:16], "csvs_listed": len(rows), "oldest": days[0], "newest": days[-1],
                      "oldest_age_days": (seen.tz_localize(None).normalize() - pd.Timestamp(days[0])).days,
                      "finished_files_checked": len(done), "changed_since": changed})  # fmt: skip
    return {"listing_pages": pages, "forecast_csvs": csvs, "live_daily_csvs": live_csvs(member)}


def live_csvs(member) -> dict:
    """Which daily csvs are still online today, and do their bytes equal the archived copy?"""
    today = pd.Timestamp.now(EASTERN).tz_localize(None).normalize()

    def probe(job):
        report, age = job
        day, (folder, stem) = today - pd.Timedelta(days=age), nyiso.REPORTS[report]
        url = f"{nyiso.BASE}/{folder}/{day:%Y%m%d}{stem}.csv"
        r = requests.head(url, headers={"User-Agent": bronze.USER_AGENT}, timeout=60)
        same = None
        if r.ok and report in ("load_forecast", "dam_lbmp"):
            key = f"{report}_daily/{day:%Y%m%d}"
            row = bronze.latest("nyiso_daily", key) or bronze.store("nyiso_daily", key, ".csv", bronze.get(url))
            now = member(report, f"{day:%Y%m%d}")
            same = now[1] == (bronze.ROOT / row["path"]).read_bytes() if now else None
        return report, age, r.ok, same

    compared = ("load_forecast", "dam_lbmp")
    absent = [r for r in compared if bronze.latest(nyiso.SOURCE, f"{r}/{today:%Y%m}") is None]
    for report in compared:
        member(report, f"{today:%Y%m%d}")  # open the zip once, before the threads
    jobs = [(r, age) for r in nyiso.REPORTS for age in range(-1, 15)]
    with ThreadPoolExecutor(4) as threads:
        d = pd.DataFrame(threads.map(probe, jobs), columns=["report", "age_days", "online", "same"])
    on = d[d.online]
    return {"probed_on": str(today.date()), "oldest_age_days_online": on.groupby("report").age_days.max().to_dict(),
            "compared_with_archive": int(on.same.notna().sum()), "identical": int((on.same == True).sum()),  # noqa: E712
            "note": f"current month not downloaded: {', '.join(absent)}" if absent else None}  # fmt: skip


# ----------------------------------------------------------------


def show(result: dict) -> None:
    """One line per item, cut at 230 characters. The JSON has everything."""
    for section, items in result.items():
        print(f"\n{section}" if isinstance(items, dict) else f"{section}: {items}")
        for k, v in items.items() if isinstance(items, dict) else ():
            text = json.dumps(v, default=str)
            if len(text) <= 230:
                print(f"  {k}: {text}")
                continue
            rows = list(v.items()) if isinstance(v, dict) else [(None, x) for x in v]
            print(f"  {k}:" + (f" (first 12 of {len(rows)})" if len(rows) > 12 else ""))
            for name, x in rows[:12]:
                line = ("" if name is None else f"{name}: ") + json.dumps(x, default=str)
                print("    " + (line if len(line) <= 230 else line[:227] + "..."))


def main() -> None:
    t = time.time()
    with ProcessPoolExecutor(6) as pool:
        eia = pool.submit(eia_series)
        data = {r: silver(r) for r in [*HOURLY, "load_forecast"]}
        f = data["load_forecast"]
        data["load_forecast"] = f.assign(lead=(f.local_time.dt.normalize() - f.file_date).dt.days)
        five = {r: five_minute(r, pool) for r in ("rt_lbmp_5min", "load_5min")}
        load = series(data["load"])
        prices, nyc = rebuild_prices(data["rt_lbmp"], five["rt_lbmp_5min"], series(data["dam_lbmp"]))
        result = {
            "run_at": pd.Timestamp.now(EASTERN).isoformat(timespec="seconds"),
            "window_et": [str(START), str(END + pd.Timedelta(hours=23))],
            "coverage": coverage(data, five),
            "load_time_convention": load_convention(load, five["load_5min"]),
            "rt_price_rebuilt_from_5min": prices,
            "plausibility_nyc": plausibility(load, nyc, five["load_5min"]),
            "eia_930": compare_eia(load, data["load_forecast"], eia.result()),
            "iso_load_forecast": iso_forecast(data["load_forecast"], data["load"]),
            "publication_times": publication(data) | {"load_revisions_2026": load_revisions(data["load"])},
            "vintages": vintages(),
        }
    path = bronze.ROOT / "data" / "audit" / "energy.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8", newline="\n")
    show(result)
    print(f"\nwrote {path.relative_to(bronze.ROOT)} in {time.time() - t:.0f}s")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    main()
