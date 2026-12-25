"""Audit the healthcare alternative: HCDA integrity, NYC panel, forecast headroom.

    python scripts/audit_healthcare.py [--refresh]

Writes data/silver/hcda.parquet and data/audit/healthcare.json. Downloads are
cached in data/bronze/healthcare; --refresh fetches the state and CDC tables again.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gridcast.ingestion import bronze, healthcare as hc  # noqa: E402

HORIZONS = range(1, 8)
EVAL_MONTHS = {"hcda": 6, "herds": 12}
MIN_BEDS = {"acute": 50, "icu": 10}  # below this one patient moves the ratio by more than 2 / 10 points
THRESHOLDS = (0.90, 0.95)
SIMPLE = ("persistence", "last_week", "mean_7d", "mean_28d", "weekday_4w")  # every feature, used alone as a forecast
HOSPITAL_TYPES = "description in('Hospital','Primary Care Hospital - Critical Access Hospital','Rural Emergency Hospital')"
GITHUB = "https://api.github.com/repos/nychealth/respiratory-illness-data/commits"


def integrity(silver: pd.DataFrame, days: pd.DataFrame) -> dict:
    calendar = pd.date_range(silver["date"].min(), silver["date"].max())
    per_day = silver.groupby("date").size()
    extra = silver[silver["occurrence"] > 0]
    spans = silver[silver["facility_pfi"] != hc.SENTINEL_PFI].groupby("facility_pfi")["date"].agg(["min", "max"])
    out = {
        "rows": len(silver),
        "facilities": len(spans),
        "sentinel_rows": int((silver["facility_pfi"] == hc.SENTINEL_PFI).sum()),
        "first": str(calendar[0].date()),
        "last": str(calendar[-1].date()),
        "calendar_days": len(calendar),
        "dates_absent": len(calendar.difference(silver["date"])),
        "rows_per_day": {q: int(per_day.quantile(v)) for q, v in [("min", 0), ("median", 0.5), ("max", 1)]},
        "busiest_day": str(per_day.idxmax().date()),
        "duplicate_rows": len(extra),
        "duplicate_dates_with_two_reported_rows": int(
            (silver[silver["acute_total"].notna()].groupby(hc.KEY).size() > 1).sum()
        ),
        "null_acute_rows": int(silver["acute_total"].isna().sum()),
        "null_rows_with_available_filled": int((silver["acute_total"].isna() & silver["acute_available"].notna()).sum()),
        "facility_day_status": days["status"].value_counts().to_dict(),
        "facilities_always_zero_beds": int((days.groupby("facility_pfi")["acute_total"].max() == 0).sum()),
        "facilities_starting_late": {p: str(d.date()) for p, d in spans["min"].items() if d > calendar[0]},
        "facilities_ending_early": {p: str(d.date()) for p, d in spans["max"].items() if d < calendar[-1]},
    }
    for unit in ("acute", "icu"):
        total, used, free = (silver[f"{unit}_{m}"] for m in ("total", "occupied", "available"))
        out[unit] = {
            "identity_breaks": int(((total - used - free).abs() > 0).sum()),
            "rows_over_100pct": int((used > total).sum()),
            "facilities_over_100pct": int(silver.loc[used > total, "facility_pfi"].nunique()),
        }
    return out


def flat_runs(days: pd.DataFrame, pfis: list[str]) -> dict:
    """Identical occupied-bed counts on consecutive reports, a sign of a stale feed."""
    d = days[days["facility_pfi"].isin(pfis) & days["acute_occupied"].notna()].sort_values(hc.KEY).copy()
    d["run"] = d.groupby("facility_pfi")["acute_occupied"].transform(hc.run_lengths)
    longest = d.groupby("facility_pfi")["run"].max().sort_values(ascending=False)
    long_days = d[d["run"] >= 5]
    return {
        "share_of_reports_in_runs_of_5_plus": round(len(long_days) / len(d), 4),
        "facilities_with_run_5_plus": int((longest >= 5).sum()),
        "longest": longest.head(5).to_dict(),
        "share_of_reports_repeating_the_previous": round(float((d.groupby("facility_pfi")["acute_occupied"].diff() == 0).mean()), 4),
    }


def stale(days: pd.DataFrame, unit: str) -> pd.Series:
    """Reports inside a run of 7+ consecutive reports with the same occupied count in this unit.

    Left in, a stuck feed would score as a perfect persistence forecast. Acute
    and ICU counts can stick separately, so each series has its own mask. A
    small ICU that really stays full for a week cannot be told apart from a
    stuck feed and is masked too.
    """
    d = days[(days[f"{unit}_total"] > 0) & days[f"{unit}_occupied"].notna()].sort_values(hc.KEY)
    run = d.groupby("facility_pfi")[f"{unit}_occupied"].transform(hc.run_lengths)
    return (run >= 7).reindex(days.index, fill_value=False)


def occupancy(source: pd.DataFrame, unit: str) -> tuple[pd.DataFrame, dict]:
    """Date x facility occupancy ratio of the large units, and what the stale mask removed."""
    size = source.groupby("facility_pfi")[f"{unit}_total"].median()
    d = source[source["facility_pfi"].isin(size[size >= MIN_BEDS[unit]].index) & (source[f"{unit}_total"] > 0)]
    ratio = (d[f"{unit}_occupied"] / d[f"{unit}_total"]).set_axis(pd.MultiIndex.from_frame(d[["date", "facility_pfi"]]))
    stuck = stale(source, unit).loc[d.index].to_numpy()
    masked = ratio[stuck]
    dropped = {"reports": len(masked), "share": round(float(stuck.mean()), 4), "at_or_above_90pct": int((masked >= 0.9).sum())}
    return ratio[~stuck].unstack("facility_pfi").asfreq("D"), dropped


def steps(days: pd.DataFrame, pfis: list[str], window: int = 28, threshold: float = 0.10) -> list[dict]:
    """Largest lasting shift per facility: median staffed beds 28 days after vs. before."""
    wide = days.pivot(index="date", columns="facility_pfi", values="acute_total")[pfis].replace(0, np.nan)
    before = wide.rolling(window, min_periods=window // 2).median().shift(1)
    after = wide[::-1].rolling(window, min_periods=window // 2).median()[::-1]
    change = after / before - 1
    found = []
    for p in pfis:
        c = change[p].dropna()
        if len(c) and c.abs().max() >= threshold:
            day = c.abs().idxmax()
            found.append({"pfi": p, "date": str(day.date()), "from": before.at[day, p], "to": after.at[day, p]})
    return sorted(found, key=lambda r: -abs(r["to"] / r["from"] - 1))


def features(ratio: pd.DataFrame, h: int) -> dict[str, pd.DataFrame]:
    """Everything known at origin t, stored on the target date t + h."""
    known = ratio.shift(h)
    same_weekday = [ratio.shift(7 * k) for k in range(1, 5)]  # t + h - 7k <= t for every h <= 7
    return {
        "persistence": known,
        "last_week": same_weekday[0],
        "mean_7d": ratio.rolling(7, min_periods=4).mean().shift(h),
        "mean_28d": ratio.rolling(28, min_periods=14).mean().shift(h),
        "weekday_4w": sum(same_weekday) / 4,
    }


def design(x: dict[str, pd.DataFrame], index: pd.DatetimeIndex) -> np.ndarray:
    n = next(iter(x.values())).shape[1]
    columns = [v.loc[index].to_numpy().ravel() for v in x.values()]
    weekday = np.repeat(np.asarray(index.dayofweek), n)
    return np.column_stack([*columns, *[(weekday == d).astype(float) for d in range(7)]])


def forecasts(ratio: pd.DataFrame, start: pd.Timestamp) -> pd.DataFrame:
    """Rolling-origin forecasts for target dates >= start.

    ``pooled`` is one ridge regression per horizon over all facilities, refitted
    at each month start on targets already observed by the origin of the first
    forecast in that month. It is a deliberately plain test of whether anything
    beats the ``SIMPLE`` forecasts, not a proposed model. Every method also gets
    event probabilities from that facility's own earlier residuals.
    """
    parts = []
    for h in HORIZONS:
        x = features(ratio, h)
        targets = ratio.index[ratio.index >= start]
        for _, block in pd.Series(targets, index=targets).groupby(targets.to_period("M")):
            idx = pd.DatetimeIndex(block)
            train = ratio.index[(ratio.index <= idx[0] - pd.Timedelta(days=h)) & (ratio.index >= ratio.index[28 + h])]
            X, y = design(x, train), ratio.loc[train].to_numpy().ravel()
            ok = np.isfinite(X).all(axis=1) & np.isfinite(y)
            beta = np.linalg.solve(X[ok].T @ X[ok] + 1e-3 * np.eye(X.shape[1]), X[ok].T @ y[ok])
            fit = pd.DataFrame((X @ beta).reshape(len(train), -1), train, ratio.columns)
            now = pd.DataFrame((design(x, idx) @ beta).reshape(len(idx), -1), idx, ratio.columns)
            methods = {m: (x[m].loc[idx], x[m].loc[train]) for m in SIMPLE} | {"pooled": (now, fit)}
            past = ratio.loc[train]
            f = {"actual": ratio.loc[idx]} | {name: point for name, (point, _) in methods.items()}
            for thr in THRESHOLDS:
                tag = f"{thr:.2f}"
                f[f"event_{tag}"] = (ratio.loc[idx] >= thr).astype(float)
                f[f"climatology_{tag}"] = pd.DataFrame([(past >= thr).sum() / past.notna().sum()] * len(idx))
                for name, (point, history) in methods.items():
                    f[f"p_{name}_{tag}"] = exceedance(point, past - history, thr)
            rows = pd.MultiIndex.from_product([idx, ratio.columns], names=["date", "facility_pfi"])
            parts.append(pd.DataFrame({k: v.to_numpy().ravel() for k, v in f.items()}, rows).assign(horizon=h).reset_index())
    return pd.concat(parts, ignore_index=True).dropna()


def exceedance(point: pd.DataFrame, residuals: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """P(point + residual >= threshold) with each facility's own past residuals."""
    r = np.sort(residuals[point.columns].to_numpy(), axis=0)  # nulls last
    n = np.isfinite(r).sum(axis=0)
    need = threshold - point.to_numpy()
    below = np.column_stack([np.searchsorted(r[:k, j], need[:, j], side="left") for j, k in enumerate(n)])
    return pd.DataFrame(1 - below / np.where(n > 0, n, np.nan), point.index, point.columns).where(point.notna())


def bootstrap(loss: pd.DataFrame, a: str, b: str, cluster: pd.Series, draws: int = 2000) -> list[float]:
    """95% interval of the skill 1 - sum(a) / sum(b), resampling whole clusters (weeks or facilities)."""
    sums = loss.groupby(cluster)[[a, b]].sum().to_numpy()
    pick = np.random.default_rng(0).integers(0, len(sums), (draws, len(sums)))
    s = sums[pick].sum(axis=1)
    return [round(float(q), 4) for q in np.quantile(1 - s[:, 0] / s[:, 1], [0.025, 0.975])]


def compare(loss: pd.DataFrame, g: pd.DataFrame) -> dict:
    """Pooled model against the simple method with the lowest mean loss on these same targets.

    Weeks share shocks and a few facilities hold most events, so the skill gets
    one interval from resampled weeks and one from resampled facilities.
    """
    best = loss.drop(columns="pooled").mean().idxmin()
    return {
        "best_simple": best,
        "pooled_skill": round(1 - loss["pooled"].sum() / loss[best].sum(), 4),
        "pooled_skill_95ci_weeks": bootstrap(loss, "pooled", best, g["date"].dt.to_period("W")),
        "pooled_skill_95ci_facilities": bootstrap(loss, "pooled", best, g["facility_pfi"]),
        "pooled_skill_vs_persistence": round(1 - loss["pooled"].sum() / loss["persistence"].sum(), 4),
    }


def score(f: pd.DataFrame) -> dict:
    """Error of every method per horizon, for the ratio and for each event, all on the same targets."""
    methods = (*SIMPLE, "pooled")
    table = {}
    for h, g in f.groupby("horizon"):
        loss = pd.DataFrame({m: (g[m] - g["actual"]).abs() for m in methods})
        row = {"n": len(g)} | {f"mae_pp_{m}": round(100 * float(loss[m].mean()), 3) for m in methods} | compare(loss, g)
        for thr in THRESHOLDS:
            tag = f"{thr:.2f}"
            chance = {"climatology": f"climatology_{tag}"} | {m: f"p_{m}_{tag}" for m in methods}
            brier = pd.DataFrame({m: (g[c] - g[f"event_{tag}"]) ** 2 for m, c in chance.items()})
            row[f"event_{tag}"] = (
                {"base_rate": round(float(g[f"event_{tag}"].mean()), 4)}
                | {f"brier_{m}": round(float(brier[m].mean()), 4) for m in chance}
                | compare(brier, g)
            )
        table[int(h)] = row
    return table


def summary(forecast: dict) -> str:
    """Printed table: pooled model against the best simple method, per panel, target and horizon."""
    lines = ["pooled model vs best simple method (skill = share of its error removed; 95% intervals by weeks | facilities)"]
    for panel, result in forecast.items():
        for target in ("ratio", *(f"event_{thr:.2f}" for thr in THRESHOLDS)):
            lines.append(f"{panel} {target}, {'MAE in points' if target == 'ratio' else 'Brier score'}")
            for h, row in result["by_horizon"].items():
                r, prefix = (row, "mae_pp_") if target == "ratio" else (row[target], "brier_")
                weeks, facilities = (f"[{100 * lo:+.1f}, {100 * hi:+.1f}]" for lo, hi in (r["pooled_skill_95ci_weeks"], r["pooled_skill_95ci_facilities"]))
                lines.append(
                    f"  {h}d  pooled {r[prefix + 'pooled']:.4g}  {r['best_simple']} {r[prefix + r['best_simple']]:.4g}"
                    f"  skill {100 * r['pooled_skill']:+.1f}%  {weeks} | {facilities}  (vs persistence {100 * r['pooled_skill_vs_persistence']:+.1f}%)"
                )
    return "\n".join(lines)


def strain(ratio: pd.DataFrame) -> dict:
    out = {}
    winter = ratio.index.month.isin([12, 1, 2])
    for thr in THRESHOLDS:
        hit = (ratio >= thr).astype(float).where(ratio.notna())
        share = hit.mean()
        counts = hit.sum().sort_values(ascending=False)
        onset = (hit == 1) & (hit.ffill(limit=4).shift(1) == 0)  # 4 days spans a long weekend without reports
        out[f"{thr:.2f}"] = {
            "facility_days": int(ratio.notna().sum().sum()),
            "event_days": int(counts.sum()),
            "base_rate": round(float(np.nanmean(hit)), 4),
            "facilities": ratio.shape[1],
            "facilities_ever": int((counts > 0).sum()),
            "facilities_between_5_and_95pct": int(((share >= 0.05) & (share <= 0.95)).sum()),
            "top5_share_of_events": round(float(counts.head(5).sum() / counts.sum()), 3),
            "onsets": int(onset.sum().sum()),
            "winter_rate_dec_feb": round(float(np.nanmean(hit[winter])), 4),
            "other_rate": round(float(np.nanmean(hit[~winter])), 4),
        }
    return out


def predecessor(days: pd.DataFrame, herds: pd.DataFrame) -> dict:
    """Coverage of the archived HERDS survey and how it lines up with HCDA where both report."""
    dates = pd.Series(herds["date"].unique()).sort_values()
    both = days[(days["status"] == "usable") & (days["acute_total"] >= MIN_BEDS["acute"])].merge(herds, on=hc.KEY, suffixes=("", "_herds"))
    gap = 100 * (both["acute_occupied_herds"] / both["acute_total_herds"] - both["acute_ratio"])
    per = gap.groupby(both["facility_pfi"])
    return {
        "rows": len(herds),
        "facilities": int(herds["facility_pfi"].nunique()),
        "first": str(dates.min().date()),
        "last": str(dates.max().date()),
        "report_dates": len(dates),
        "longest_gap_days": int(dates.diff().dt.days.max()),
        "last_weekend_date": str(dates[dates.dt.dayofweek >= 5].max().date()),
        "weekend_dates_since_2023": int((dates[dates >= "2023-01-01"].dt.dayofweek >= 5).sum()),
        "median_facilities_per_date": int(herds.groupby("date").size().median()),
        "overlap": {
            "dates": int(both["date"].nunique()),
            "facilities": int(both["facility_pfi"].nunique()),
            "same_total_beds_share": round(float((both["acute_total_herds"] == both["acute_total"]).mean()), 3),
            "ratio_gap_pp_median": round(float(gap.median()), 2),
            "facility_mean_gap_pp_sd": round(float(per.mean().std()), 2),
            "within_facility_gap_pp_sd_median": round(float(per.std().median()), 2),
        },
    }


def nhsn() -> dict:
    where = "jurisdiction='NY'"
    out = {}
    for name, dataset in [("preliminary", hc.NHSN_PRELIMINARY), ("as_published", hc.NHSN_AS_PUBLISHED)]:
        t = hc.load_table(hc.fetch_table(dataset, "weekendingdate", where))
        t.index = pd.to_datetime(t["weekendingdate"])
        t = t.sort_index()
        reporting = pd.to_numeric(t["numinptbedsperchosprep"])
        meta = hc.read_json(bronze.latest(hc.SOURCE, f"{dataset[1]}/metadata"))
        out[name] = {
            "rows": len(t),
            "first_week": str(t.index[0].date()),
            "last_week": str(t.index[-1].date()),
            "missing_weeks": len(pd.date_range(t.index[0], t.index[-1], freq="7D").difference(t.index)),
            "source_updated": str(pd.Timestamp(meta["rowsUpdatedAt"], unit="s", tz="UTC")),
            "null_beds_occupied": int(t["numinptbedsocc"].isna().sum()),
            "pct_hospitals_reporting_beds": {
                label: {"mean": round(float(p.mean()), 1), "min": round(float(p.min()), 1)}
                for label, p in [
                    ("before 2024-05", reporting[:"2024-04-30"]),
                    ("2024-05 to 2024-10", reporting["2024-05-01":"2024-10-31"]),
                    ("from 2024-11", reporting["2024-11-01":]),
                ]
                if len(p)
            },
        }
    return out


def nyc_vintages() -> dict:
    """Weekly commits of the city's emergency-department file, and how much one week revises."""
    path = "data/emergencyDeptData.csv"
    commits = hc.read_json(hc.fetch_json("nyc-commits", GITHUB, {"path": path, "per_page": 100}))
    stamps = [c["commit"]["committer"]["date"] for c in commits]
    files = []
    for c in commits[:2]:
        key = f"nyc-ed/{c['sha'][:10]}"
        url = f"https://raw.githubusercontent.com/nychealth/respiratory-illness-data/{c['sha']}/{path}"
        row = bronze.latest(hc.SOURCE, key) or bronze.store(hc.SOURCE, key, ".csv", bronze.get(url))
        files.append(pd.read_csv(bronze.ROOT / row["path"]))
    both = files[1].merge(files[0], on=["date", "metric", "submetric"], suffixes=("_old", "_new"))
    moved = (both["value_new"] - both["value_old"]).abs()
    return {
        "commits": len(stamps),
        "first": stamps[-1],
        "last": stamps[0],
        "weeks_in_latest_file": int(files[0]["date"].nunique()),
        "shared_values": len(both),
        "values_revised_in_one_week": int((moved > 1e-9).sum()),
        "largest_revision_pp": round(float(moved.max()), 2),
    }


def winters(index: pd.DatetimeIndex) -> list[str]:
    """December-February seasons lying entirely inside the data."""
    years = range(index.min().year, index.max().year + 1)
    return [f"{y}-{y + 1}" for y in years if index.min() <= pd.Timestamp(y, 12, 1) and index.max() >= pd.Timestamp(y + 1, 3, 1) - pd.Timedelta(days=1)]


def street_key(address: pd.Series, zip_code: pd.Series) -> pd.Series:
    """House number plus ZIP: survives 'St' vs 'Street' and '270 - 05' vs '270-05', but not a different entrance."""
    number = address.str.extract(r"^\s*(\d+(?:\s*-\s*\d+\b)*)")[0]
    return number.str.replace(r"\D", "", regex=True) + "|" + zip_code.str[:5]


def address_bridge(hospitals: pd.DataFrame, reference: pd.DataFrame) -> pd.DataFrame:
    """Pairs of hospital_pk and pfi at one address; ambiguous if either side has more than one partner."""
    left = hospitals.assign(k=street_key(hospitals["address"], hospitals["zip"])).dropna(subset=["k"])
    right = reference.assign(k=street_key(reference["address1"], reference["fac_zip"]))
    pairs = left.merge(right, on="k")[["hospital_pk", "pfi"]].drop_duplicates(ignore_index=True)
    return pairs.assign(ambiguous=pairs.duplicated("hospital_pk", keep=False) | pairs.duplicated("pfi", keep=False))


def hhs_archive(silver: pd.DataFrame) -> dict:
    """Retired HHS weekly file: coverage, and an address bridge from CCN to facility_pfi."""
    row = hc.fetch_hhs_archive_ny()
    t = pd.read_csv(bronze.ROOT / row["path"], dtype=str)
    reference = hc.load_table(hc.fetch_table(hc.FACILITY_REFERENCE, "fac_id", HOSPITAL_TYPES))
    reference["pfi"] = reference["fac_id"].str.zfill(6)
    hospitals = t.drop_duplicates("hospital_pk", keep="last")
    active = set(silver.loc[silver["acute_total"] > 0, "facility_pfi"])
    bridge = address_bridge(hospitals, reference[reference["pfi"].isin(active)])
    unclear = bridge[bridge["ambiguous"]]
    weeks = pd.to_datetime(t["collection_week"])
    nyc = t["fips_code"].isin(["36005", "36047", "36061", "36081", "36085"])
    occupied = pd.to_numeric(t["all_adult_hospital_inpatient_bed_occupied_7_day_avg"], errors="coerce")
    return {
        "url": hc.HHS_ARCHIVE,
        "ny_rows": len(t),
        "first_week": str(weeks.min().date()),
        "last_week": str(weeks.max().date()),
        "ny_hospital_pk": len(hospitals),
        "ny_ccn": int(hospitals["ccn"].nunique()),
        "nyc_hospital_pk": int(t.loc[nyc, "hospital_pk"].nunique()),
        "suppressed_or_null_adult_occupied_share": round(float((occupied.isna() | (occupied < 0)).mean()), 4),
        "hcda_facilities_with_beds": len(active),
        "hcda_facilities_matched_by_address": int(bridge["pfi"].nunique()),
        "hospital_pk_matched_by_address": int(bridge["hospital_pk"].nunique()),
        "one_to_one_matches": int((~bridge["ambiguous"]).sum()),
        "ambiguous_matches": unclear.groupby("pfi")["hospital_pk"].agg(sorted).to_dict(),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--refresh", action="store_true")
    a = p.parse_args()
    raw = hc.load_table(hc.fetch_table(hc.HCDA, "as_of_date,facility_pfi", refresh=a.refresh))
    if a.refresh:
        for d in (hc.NHSN_PRELIMINARY, hc.NHSN_AS_PUBLISHED):
            hc.fetch_table(d, "weekendingdate", "jurisdiction='NY'", refresh=True)
    metadata = hc.read_json(bronze.latest(hc.SOURCE, f"{hc.HCDA[1]}/metadata"))
    silver = hc.clean_hcda(raw)
    bronze.SILVER.mkdir(parents=True, exist_ok=True)
    silver.to_parquet(bronze.SILVER / "hcda.parquet", index=False)
    days = hc.facility_days(silver)

    names = silver.drop_duplicates("facility_pfi", keep="last").set_index("facility_pfi")["facility_name"]
    city = sorted(silver.loc[silver["nyc"], "facility_pfi"].unique())
    nyc = days[days["facility_pfi"].isin(city)]
    usable = nyc.assign(u=nyc["status"] == "usable")
    by_facility = usable.groupby("facility_pfi")["u"].mean()
    in_service = nyc.groupby("facility_pfi")["acute_total"].max() > 0
    select = ",".join(["as_of_date", "facility_pfi", *hc.HERDS_MEASURES])
    herds = hc.clean_herds(hc.load_table(hc.fetch_table(hc.HERDS, "as_of_date,facility_pfi", select=select)))
    herds_nyc = herds[herds["facility_pfi"].isin(city)]
    panels, masked = {}, {}
    for unit in MIN_BEDS:
        for name, source in [("hcda", nyc), ("herds", herds_nyc)]:
            panels[f"{name}_{unit}"], masked[f"{name}_{unit}"] = occupancy(source, unit)
    # HCDA: most recent 6 months. HERDS: its last 12 months, so that one whole winter is scored.
    starts = {k: v.index.max() - pd.DateOffset(months=EVAL_MONTHS[k.split("_")[0]]) + pd.Timedelta(days=1) for k, v in panels.items()}
    level = panels["hcda_acute"]
    large = list(level.columns)
    within = level - level.mean()
    report = {
        "column_roles": hc.column_roles(metadata),
        "source_updated": str(pd.Timestamp(metadata["rowsUpdatedAt"], unit="s", tz="UTC")),
        "integrity": integrity(silver, days),
        "nyc": {
            "facilities": len(city),
            "facilities_with_beds": int(in_service.sum()),
            "facility_day_status": nyc["status"].value_counts().to_dict(),
            "usable_share_all": round(float(usable["u"].mean()), 4),
            "usable_share_with_beds": round(float(usable[usable["facility_pfi"].map(in_service)]["u"].mean()), 4),
            "days_with_every_large_facility": round(float(usable[usable["facility_pfi"].isin(large)].groupby("date")["u"].all().mean()), 4),
            "least_complete": {f"{names[p]}": round(v, 3) for p, v in by_facility[in_service].nsmallest(6).items()},
            "large_facilities": len(large),
            "large_flat_runs": flat_runs(days, large),
            "large_steps": [r | {"name": names[r["pfi"]]} for r in steps(days, large)],
            "occupancy_sd_between_facilities_pp": round(100 * float(level.mean().std()), 2),
            "occupancy_sd_within_facility_pp": round(100 * float(within.stack().std()), 2),
            "weekday_mean_within_pp": {d: round(100 * float(within[within.index.dayofweek == d].stack().mean()), 2) for d in range(7)},
        },
        "min_beds": MIN_BEDS,
        "stale_reports_masked": masked,
        "forecast": {
            k: {"first_target": str(starts[k].date()), "last_target": str(v.index.max().date()), "facilities": v.shape[1], "by_horizon": score(forecasts(v, starts[k]))}
            for k, v in panels.items()
        },
        "strain": {k: strain(v) for k, v in panels.items()},
        "complete_winters_dec_feb": {k: winters(v.index) for k, v in panels.items() if k.endswith("acute")},
        "predecessor_herds": predecessor(days, herds) | {"nyc_large_flat_runs": flat_runs(herds, list(panels["herds_acute"].columns))},
        "nhsn": nhsn(),
        "nyc_respiratory_vintages": nyc_vintages(),
        "hhs_archive": hhs_archive(silver),
    }
    path = bronze.ROOT / "data" / "audit" / "healthcare.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=1, default=float), encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=1, default=float))
    print(summary(report["forecast"]))


if __name__ == "__main__":
    main()
