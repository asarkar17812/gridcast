"""Do school and religious days off need a mark in the load model? The plan is docs/school_days.md.

    python scripts/school_days.py download    NYISO's load and load forecasts, February 2005 to 2019, into data/research (about 37 MB)
    python scripts/school_days.py             the three groups of days

Results go to data/audit/school_days.json: effects in percent, none of NYISO's values.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from dateutil.easter import easter

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import holiday_check as old  # noqa: E402
from gridcast import load_inputs  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402

DAY = pd.Timedelta(days=1)
GROUPS = ("religious days off", "Passover and Easter", "Presidents' week")
LEVEL = 0.05 / 3  # three groups
SMALLEST = 0.5  # percent


# --- which days ---------------------------------------------------------------


def _elapsed(n: int) -> int:
    """Days from a fixed start to the new moon of Jewish year ``n``, moved on if it falls on a Sunday, Wednesday or Friday."""
    months = (235 * n - 234) // 19
    day = 29 * months + (12084 + 13753 * months) // 25920
    return day + 1 if 3 * (day + 1) % 7 < 3 else day


def _begins(n: int) -> int:
    before, this, after = (_elapsed(k) for k in (n - 1, n, n + 1))
    return this + (2 if after - this == 356 else 1 if this - before == 382 else 0)


def rosh_hashanah(year: int) -> pd.Timestamp:
    """First day of the Jewish year that begins in ``year``, by the arithmetic of its calendar. 5785 began on 3 October 2024."""
    return pd.Timestamp("2024-10-03") + (_begins(year + 3761) - _begins(5785)) * DAY


def group_of(days: pd.DatetimeIndex) -> pd.Series:
    """The group of each day, or an empty text. Weekends and days the frozen calendar marks belong to none."""
    kind = {}
    for y in range(days.min().year, days.max().year + 1):
        new, sunday = rosh_hashanah(y), pd.Timestamp(easter(y))
        passover = new - 163 * DAY
        presidents = pd.date_range(f"{y}-02-01", f"{y}-02-28", freq="W-MON")[2]
        for d in (passover, passover + DAY, passover + 6 * DAY, passover + 7 * DAY, sunday + DAY):
            kind[d] = GROUPS[1]
        for d in (sunday - 2 * DAY, new, new + DAY, new + 9 * DAY):  # Good Friday belongs to the first group even in Passover
            kind[d] = GROUPS[0]
        if y != 2013:
            kind |= {presidents + k * DAY: GROUPS[2] for k in range(1, 5)}
    c = load_inputs._calendar(days)
    free = (c["weekday"] < 5) & (c[["holiday", "after_holiday", "bridge"]].max(axis=1) == 0)
    return pd.Series([kind.get(d, "") for d in days], index=days).where(free, "")


# --- effect and interval ------------------------------------------------------


def effects(miss: pd.Series) -> pd.DataFrame:
    """For each day of a group: its miss less the median miss of the same weekday up to three weeks away."""
    days = pd.date_range(miss.index.min(), miss.index.max())
    group, c = group_of(days), load_inputs._calendar(days)
    plain = miss.reindex(days).where((group == "") & (c[["holiday", "after_holiday", "bridge"]].max(axis=1) == 0))
    near = pd.concat([plain.shift(7 * k) for k in (-3, -2, -1, 1, 2, 3)], axis=1)
    out = pd.DataFrame({"group": group, "effect": miss.reindex(days) - near.median(axis=1).where(near.notna().sum(axis=1) >= 3)})
    return out[out["group"] != ""].dropna()


def mean_effect(e: pd.DataFrame, draws: int = 4000) -> dict:
    """Mean over the days, with an interval from drawing whole years."""
    if e.empty:
        return {"days": 0}
    g = e.groupby(e.index.year)["effect"].agg(["sum", "size"]).to_numpy()
    pick = np.random.default_rng(0).integers(0, len(g), (draws, len(g)))
    low, high = np.quantile(g[pick, 0].sum(1) / g[pick, 1].sum(1), [LEVEL / 2, 1 - LEVEL / 2])
    return {"days": len(e), "years": len(g), "effect, %": float(e["effect"].mean()), "interval, %": [float(low), float(high)]}


def judge(e: pd.DataFrame) -> dict:
    whole, early, late = mean_effect(e), mean_effect(e[e.index.year <= 2012]), mean_effect(e[e.index.year >= 2013])
    m, (low, high) = whole["effect, %"], whole["interval, %"]
    same = m * early["effect, %"] > 0 and m * late["effect, %"] > 0
    return {"2005 to 2019": whole, "2005 to 2012": early, "2013 to 2019": late, "earns a mark": bool((low > 0 or high < 0) and same and abs(m) >= SMALLEST)}


# --- data ---------------------------------------------------------------------


def download() -> None:
    with old.apart():
        nyiso.fetch(["load", "load_forecast"], old.START[:7], old.END[:7])


def daily_miss(load: pd.Series, ahead: pd.Series) -> pd.Series:
    """Percent by which a day's mean load is above its forecast, for days with every hour of both but one at most of load."""
    both = pd.DataFrame({"load": load, "ahead": ahead})
    day = pd.to_datetime(both.index.tz_convert(load_inputs.EASTERN).strftime("%Y-%m-%d"))
    g = both.assign(ahead=both["ahead"].where(both["load"].notna())).groupby(day)
    hours = g["load"].count()
    whole = (hours >= 23) & (g["ahead"].count() == hours)
    return (100 * np.log(g["load"].mean() / g["ahead"].mean())).where(whole).dropna()


def old_miss() -> pd.Series:
    months = [p.strftime("%Y%m") for p in pd.period_range(old.START, old.END, freq="M")]
    with old.apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    with ProcessPoolExecutor(12) as pool:
        load, ahead = (pd.concat(pool.map(old._month, [(r, rows[f"{r}/{m}"]) for m in months])) for r in ("load", "load_forecast"))
    load = load.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    same = load.groupby((load != load.shift()).cumsum()).transform("size")  # three or more equal values: a stuck meter
    load = load.where((same < 3) & (load > 0))
    in_time = ahead["file_mtime"] <= ahead["local_time"].dt.normalize() - DAY + pd.Timedelta(hours=10)
    ahead = ahead[in_time].sort_values("file_date").drop_duplicates("valid_time", keep="last").set_index("valid_time")["value"].sort_index()
    return daily_miss(load, ahead.reindex(load.index))


def seen_years() -> dict[str, pd.Series]:
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    load = x["load"].where(ls.usable(x))
    model = pd.concat([pd.read_parquet(bronze.SILVER / f"load_model_{y}.parquet") for y in (2024, 2025, 2026)]).iloc[:, ls.MIDDLE]
    return {"NYISO's forecast, 2023 to November 2026": daily_miss(load, x["iso"]), "frozen model, 2024 to November 2026": daily_miss(load.loc[model.index], model)}


def main() -> None:
    e = effects(old_miss())
    out = {g: judge(e[e["group"] == g]) for g in GROUPS}
    for name, miss in seen_years().items():
        s = effects(miss)
        for g in GROUPS:
            out[g][name] = mean_effect(s[s["group"] == g])
    (bronze.ROOT / "data" / "audit" / "school_days.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    download() if sys.argv[1:] == ["download"] else main()
