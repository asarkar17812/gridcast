"""Can data other than weather make the load forecast better? The plan is docs/new_data.md.

    python scripts/new_data.py download    NYISO's files, weather bulletins and subway riders, into data/research (about 25 minutes)
    python scripts/new_data.py old         the three models on 2015 to 2019, with what was public then
    python scripts/new_data.py             the tests

Needs what scripts/evening_fit.py needs for 2025 and 2026. Nothing here is part of a daily run. Results go to
data/audit/new_data.json: cuts in percent and our own scores, none of NYISO's values.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor  # noqa: E402
from functools import partial  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
import holiday_check as old_years  # noqa: E402
import load_experiments  # noqa: E402
import school_days  # noqa: E402
from gridcast import load_inputs, load_models, panel  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso, weather  # noqa: E402
from gridcast.load_models import trees  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY, CITY = pd.Timedelta(days=1), "N.Y.C."
OLD, OLD_SCORED, SEEN = ("2013-01-01", "2019-12-31"), (2016, 2017, 2018, 2019), (2025, 2026)
FIRST_ORDERS, LAST = "2014-10-24", "2026-11-30"  # the first file with bilateral, price-capped and virtual load
LEVEL = 0.05 / 4  # four ideas with a chance to pass
PENALTY = four_ideas.PENALTY
GROUPS = {"near": ("HUD VL", "MILLWD", "DUNWOD"), "Long Island": ("LONGIL",), "upstate": ("WEST", "GENESE", "CENTRL", "NORTH", "MHK VL", "CAPITL")}
SKY = {"CL": 0.0, "FW": 20.0, "SC": 45.0, "BK": 75.0, "OV": 100.0}  # the older bulletin names five classes of cloud
# Monday of the week in which the General Assembly's general debate opened; in 2005 the week of the summit
UN_WEEKS = ("2005-09-12", "2006-09-18", "2007-09-24", "2008-09-22", "2009-09-21", "2010-09-20", "2011-09-19", "2012-09-24",
            "2013-09-23", "2014-09-22", "2015-09-28", "2016-09-19", "2017-09-18", "2018-09-24", "2019-09-23")
HOME = old_years.HOME
OUT = bronze.ROOT / "data" / "audit" / "new_data.json"
RIDERS = "https://data.ny.gov/resource"
PARTS = load_models.PARTS | {"boosted trees": partial(trees.fit_predict, cfg={"threads": 1})}  # same forecasts, and four fits fit side by side


# --- download -----------------------------------------------------------------


def months_of(report: str) -> list[str]:
    if report == "orders":
        spans = ((FIRST_ORDERS, OLD[1]), ("2023-01-01", LAST))
    else:
        spans = (("2024-01-01", LAST),)
    return [m.strftime("%Y%m") for a, b in spans for m in pd.period_range(a, b, freq="M")]


FILES = {"orders": ("zonalBidLoad", "zonalBidLoad"), "solar_estimate": ("btmactualforecast", "BTMEstimatedActual")}


def download() -> None:
    school_days.download()
    with old_years.apart():

        def month(job: tuple[str, str]) -> None:
            report, m = job
            if not bronze.latest(nyiso.SOURCE, f"{report}/{m}"):
                folder, stem = FILES[report]
                reply = bronze.get(f"{nyiso.BASE}/{folder}/{m}01{stem}_csv.zip")
                if not reply.content.startswith(b"PK"):
                    raise requests.RequestException(f"not a zip: {report} {m}")
                bronze.store(nyiso.SOURCE, f"{report}/{m}", ".zip", reply)

        def bulletin(job: tuple[str, int]) -> None:
            station, year = job
            if not bronze.latest(weather.SOURCE, f"gfsmos/{station}/{year}"):
                query = {"station": station, "model": "GFS", "sts": f"{year - 1}-12-30T00:00Z", "ets": f"{year}-12-31T12:00Z", "format": "csv"}
                bronze.store(weather.SOURCE, f"gfsmos/{station}/{year}", ".csv", bronze.get(f"{weather.IEM}/mos.py", query))

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(month, [(r, m) for r in FILES for m in months_of(r)]))
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(bulletin, [("K" + s, y) for s in load_inputs.SITES for y in range(int(OLD[0][:4]), int(OLD[1][:4]) + 1)]))
        for year in range(int(OLD[0][:4]), int(OLD[1][:4]) + 1):
            nyiso.fetch_portal_range("iso_weather", f"{year}-01-01", f"{year}-12-31")
            nyiso.portal_posted("iso_weather", f"{year}-01-01", f"{year}-12-31")
        total = "sum(ridership) as riders"
        for m in pd.period_range("2017-01", "2019-12", freq="M"):  # the hourly table is large, so one month at a time
            query = {"$select": f"date_trunc_ymd(transit_timestamp) as day,{total}", "$group": "day",
                     "$where": f"transit_timestamp >= '{m.start_time:%Y-%m-%d}' and transit_timestamp < '{(m + 1).start_time:%Y-%m-%d}'"}
            if not bronze.latest("mta", f"hourly/{m}"):
                bronze.store("mta", f"hourly/{m}", ".json", bronze.get(f"{RIDERS}/t69i-h2me.json", query))
        if not bronze.latest("mta", "daily"):
            bronze.store("mta", "daily", ".json", bronze.get(f"{RIDERS}/sayj-mze2.json", {"$where": "mode='Subway'", "$limit": 5000, "$order": "date"}))


# --- tables -------------------------------------------------------------------


def _rows(source: str, start: str) -> list[dict]:
    with old_years.apart():
        return list({r["key"]: r for r in bronze.read_manifest(source) if r["key"].startswith(start)}.values())


def _stamps(raw: pd.DataFrame) -> pd.Series:
    offset = pd.to_timedelta(raw["Time Zone"].map({"EST": 5, "EDT": 4}), unit="h")
    return (pd.to_datetime(raw["Time Stamp"]) + offset).dt.tz_localize("UTC")


def _orders_month(row: dict) -> pd.DataFrame | None:
    parts = []
    for day, written, raw in nyiso._members(row):
        if "Bilateral Load" in raw:
            parts.append(pd.DataFrame({"local_day": day, "posted": written, "valid_time": _stamps(raw), "zone": raw["Name"],
                                       "orders": raw[["Energy Bid Load", "Bilateral Load", "Price Cap Load"]].sum(axis=1, min_count=3),
                                       "net": raw["Virtual Load"] + raw["Virtual Supply"]}))  # virtual supply is written as a negative number
    return pd.concat(parts) if parts else None


def order_files() -> pd.DataFrame:
    """What buyers ordered for every hour and zone, with the time of the file."""
    with ProcessPoolExecutor(4) as pool:
        return pd.concat([f for f in pool.map(_orders_month, _rows(nyiso.SOURCE, "orders/")) if f is not None], ignore_index=True)


def solar_estimate() -> pd.Series:
    """NYISO's later estimate of rooftop solar in the city, in MW."""
    parts = [pd.Series(c["MW Value"].to_numpy(float), index=pd.DatetimeIndex(_stamps(c)))
             for r in _rows(nyiso.SOURCE, "solar_estimate/") for _, _, raw in nyiso._members(r) for c in [raw[raw["Zone Name"] == CITY]]]
    out = pd.concat(parts)
    return out[~out.index.duplicated(keep="last")].sort_index()


def riders() -> pd.Series:
    """Subway riders a day: the hourly table for 2017 to 2019, the daily one from March 2020."""
    hourly = pd.concat([pd.read_json(bronze.ROOT / r["path"]) for r in _rows("mta", "hourly/")]).set_index("day")["riders"]
    daily = pd.read_json(bronze.ROOT / _rows("mta", "daily")[0]["path"]).set_index("date")["count"]
    out = pd.concat([s.set_axis(pd.DatetimeIndex(pd.to_datetime(s.index))) for s in (hourly, daily)]).astype(float).sort_index()
    return out[out > 0].asfreq("D")


def old_zone_files() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load, and every posted load forecast, by zone, 2013 to 2019. A meter that shows three equal values or more in a row is stuck."""
    months = [m.strftime("%Y%m") for m in pd.period_range(*OLD, freq="M")]
    rows = {r["key"]: r for r in _rows(nyiso.SOURCE, "load")}
    with ProcessPoolExecutor(4) as pool:
        load, ahead = (pd.concat(pool.map(nyiso.parse_month, [r] * len(months), [rows[f"{r}/{m}"] for m in months]), ignore_index=True) for r in ("load", "load_forecast"))
    return load, ahead


def by_zone(load: pd.DataFrame, ahead: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hours by zones: load, and the newest forecast that was out by 10:00 the day before."""
    wide = load.drop_duplicates(["valid_time", "zone"]).pivot(index="valid_time", columns="zone", values="value").sort_index()
    for z in wide:
        same = wide[z].groupby((wide[z] != wide[z].shift()).cumsum()).transform("size")
        wide[z] = wide[z].where((same < 3) & (wide[z] > 0))
    known = load_experiments.neighbors(ahead).sort_index()
    known.columns = [CITY if c == CITY else c.upper() for c in known.columns]
    wide.loc[load_inputs.frozen(wide.index)] = np.nan
    return wide, known


# --- the model on older years -------------------------------------------------


def old_blend(days: pd.DatetimeIndex) -> pd.DataFrame:
    """The GFS bulletin in the form of the National Blend's, picked by the same rule: the run of 00 UTC, six hours after its start."""
    parts = []
    for site in load_inputs.SITES:
        raw = pd.concat([pd.read_csv(bronze.ROOT / r["path"], usecols=["runtime", "ftime", "tmp", "dpt", "wsp", "cld"]) for r in _rows(weather.SOURCE, f"gfsmos/K{site}/")])
        value = lambda c: pd.to_numeric(raw[c], errors="coerce").where(lambda v: v.between(-60, 130))  # noqa: E731
        native = pd.DataFrame({
            "run": pd.to_datetime(raw["runtime"]).dt.tz_localize("UTC"), "valid_time": pd.to_datetime(raw["ftime"]).dt.tz_localize("UTC"),
            "temperature_2m": (value("tmp") - 32) * 5 / 9, "dew_point_2m": (value("dpt") - 32) * 5 / 9,
            "wind_speed_10m": value("wsp") * weather.KNOT, "cloud_cover": raw["cld"].str.strip().map(SKY), "sha": "",
        }).drop_duplicates(["run", "valid_time"])
        parts.append(weather.nbm_day_ahead(native, days).assign(site=site))
    return pd.concat(parts, ignore_index=True)


def old_weather() -> pd.DataFrame:
    """The weather forecast that NYISO worked from, with its posting time, as in ``load_inputs.build_silver``."""
    posted = {}
    for r in _rows(nyiso.SOURCE, "portal_listing/iso_weather/"):
        a, b = r["key"].rsplit("/", 1)[1].split("_")
        with old_years.apart():
            posted |= nyiso.portal_posted("iso_weather", *(f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in (a, b))).to_dict()
    parts = []
    for r in _rows(nyiso.SOURCE, "portal/iso_weather/"):
        date, _, raw = next(nyiso._members(r))
        raw = raw[raw["Station ID"].isin(load_inputs.SITES)]
        f = pd.DataFrame({"site": raw["Station ID"], "date": pd.to_datetime(raw["Vintage Date"]), "kind": raw["Vintage"].str.lower()})
        for name, column in zip(load_inputs.WX, ["Max Temp", "Min Temp", "Max Wet Bulb", "Min Wet Bulb"]):
            f[name] = (pd.to_numeric(raw[column], errors="coerce") - 32) * 5 / 9
        parts.append(f.assign(file_date=date, posted=posted.get(date, pd.NaT)))
    return pd.concat(parts, ignore_index=True)


def old_inputs(load: pd.DataFrame, ahead: pd.DataFrame) -> pd.DataFrame:
    """The inputs of the frozen model for 2013 to 2019, without rooftop solar."""
    index = pd.date_range(pd.Timestamp(OLD[0], tz=EASTERN), pd.Timestamp(OLD[1], tz=EASTERN) + pd.DateOffset(days=1), freq="h", inclusive="left").tz_convert("UTC")
    local, p = index.tz_convert(EASTERN), pd.DataFrame(index=index.rename("valid_time"))
    p["load"] = by_zone(load, ahead)[0][CITY].reindex(index)
    p["local_day"], p["local_hour"] = pd.to_datetime(local.strftime("%Y-%m-%d")), local.hour
    p["decision_time"] = panel.decision_time(p["local_day"]).to_numpy()
    p["decision_time"] = p["decision_time"].dt.tz_localize("UTC")
    none = pd.DataFrame({"posted": pd.DatetimeIndex([]), "file_date": pd.DatetimeIndex([]), "valid_time": pd.DatetimeIndex([], tz="UTC"), "solar": pd.Series(dtype=float)})
    files = ahead.assign(zone=ahead["zone"])[["zone", "file_date", "file_mtime", "local_time", "valid_time", "value"]]
    x = load_inputs.build(p, {"iso_files": files, "iso_weather": old_weather(), "blend": old_blend(pd.DatetimeIndex(p["local_day"].unique())), "solar": none})
    return x.assign(solar=0.0)


def _old_part(job: tuple[str, int]) -> pd.DataFrame:
    x = pd.read_parquet(HOME / "old_inputs.parquet")
    return ls.rolling_forecast(PARTS[job[0]], x[x["local_day"] >= "2013-02-01"], job[1])


def old() -> None:
    load, ahead = old_zone_files()
    x = old_inputs(load, ahead)
    x.to_parquet(HOME / "old_inputs.parquet")
    for name, t in zip(("load", "forecast"), by_zone(load, ahead)):
        t.to_parquet(HOME / f"old_zones_{name}.parquet")
    lacking = x.groupby("local_day")[["iso", "nyiso_tmax", "blend_tmax"]].first().isna()
    print("days without an input that was out by 10:00 on D-1:\n", lacking.groupby(lacking.index.year).sum().to_string())
    years = range(OLD_SCORED[0] - 1, OLD_SCORED[-1] + 1)
    jobs = [(p, y) for y in reversed(years) for p in reversed(PARTS)]
    with ProcessPoolExecutor(4) as pool:
        made = dict(zip(jobs, pool.map(_old_part, jobs)))
    base = sum(pd.concat([made[p, y] for y in years]) for p in PARTS) / len(PARTS)
    base.set_axis([str(q) for q in ls.LEVELS], axis=1).to_parquet(HOME / "old_model.parquet")


# --- what the ideas use -------------------------------------------------------


def day_kind(days: pd.DatetimeIndex) -> pd.Series:
    """True on a working day, false on weekends and federal holidays."""
    c = load_inputs._calendar(days)
    return (c["weekday"] < 5) & (c["holiday"] == 0)


def less_usual(v: pd.DataFrame) -> pd.DataFrame:
    """Rows are days. Each value less the median of the same kind of day in the 28 days before, if there are four."""
    v = v.asfreq("D")
    kind, usual = day_kind(v.index), pd.DataFrame(np.nan, index=v.index, columns=v.columns)
    for k in (True, False):
        median = v[kind == k].reindex(v.index).rolling("28D", min_periods=4, closed="left").median()
        usual = usual.where(kind != k, median)
    return v - usual


def in_quarters(share: pd.Series, x: pd.DataFrame, quarter: pd.Series) -> pd.Series:
    """A share of the city's load forecast, in quarters of the 90% range."""
    return share.reindex(quarter.index) * x["iso"].reindex(quarter.index) / quarter


def order_shares(x: pd.DataFrame, orders: pd.DataFrame, known: pd.DataFrame) -> pd.DataFrame:
    """The four numbers of idea 1 for every hour of ``x``, as shares of the forecast. ``known``: NYISO's forecasts by zone, in time."""
    f = orders[orders["posted"] <= orders["local_day"] - DAY + pd.Timedelta(hours=panel.DECISION_HOUR)]
    wide = {c: f.pivot(index="valid_time", columns="zone", values=c).reindex(x.index) for c in ("orders", "net")}
    rest, day, hour = [z for g in GROUPS.values() for z in g], x["local_day"], x["local_hour"]
    t = pd.DataFrame({"city": wide["orders"][CITY], "net": wide["net"][CITY], "rest": wide["orders"][rest].sum(axis=1, min_count=len(rest)),
                      "iso": x["iso"], "iso rest": known[rest].reindex(x.index).sum(axis=1, min_count=len(rest))})
    total = t.groupby(day).agg(lambda s: s.sum(min_count=1) if s.notna().all() else np.nan)  # whole days only
    daily = pd.DataFrame({"day": np.log(total["city"] / total["iso"]), "net": total["net"] / total["iso"], "rest": np.log(total["rest"] / total["iso rest"])})
    apart = np.log(t["city"] / t["iso"]) - day.map(daily["day"])
    by_hour = less_usual(apart.groupby([day, hour]).mean().unstack())
    out = less_usual(daily).reindex(day.to_numpy()).set_axis(x.index)
    out["hour"] = by_hour.stack(future_stack=True).reindex(pd.MultiIndex.from_arrays([day, hour])).to_numpy()
    return out[["day", "hour", "net", "rest"]]


def zone_misses(x: pd.DataFrame, load: pd.DataFrame, known: pd.DataFrame) -> pd.DataFrame:
    """The numbers of idea 2 for every hour of ``x``: each group's relative miss less the city's, this morning and on the day before.
    The last two are the city's own."""
    load, known, day = load.reindex(x.index), known.reindex(x.index), x["local_day"]
    out = pd.DataFrame(index=x.index)
    shares = {}
    for name, zones in {**GROUPS, "city": (CITY,)}.items():
        zones = list(zones)
        ahead = known[zones].sum(axis=1, min_count=len(zones))
        miss = load[zones].sum(axis=1, min_count=len(zones)) - ahead
        for when, back, hours in (("morning", 1, x["local_hour"] <= 8), ("day before", 2, pd.Series(True, index=x.index))):
            ok = hours & miss.notna()
            g = pd.DataFrame({"miss": miss[ok], "ahead": ahead[ok]}).groupby(day[ok])
            some = g.size() >= hours.groupby(day).sum().reindex(g.size().index) / 2
            shares[name, when] = (g["miss"].sum() / g["ahead"].sum()).where(some).shift(back, freq="D")
    for name in GROUPS:
        for when in ("morning", "day before"):
            out[f"{name}, {when}"] = day.map(shares[name, when] - shares["city", when])
    for when in ("morning", "day before"):
        out[f"city, {when}"] = day.map(shares["city", when])
    return out


def rider_change(count: pd.Series) -> pd.Series:
    """Riders against the median of the same weekday in the four weeks before, as a logarithm. Marked days count as no change."""
    c = load_inputs._calendar(count.index)
    marked = c[["holiday", "after_holiday", "bridge"]].max(axis=1) > 0
    plain = np.log(count).mask(marked)
    before = pd.concat([plain.shift(7 * k) for k in (1, 2, 3, 4)], axis=1)
    return (plain - before.median(axis=1).where(before.notna().sum(axis=1) >= 2)).mask(marked, 0.0)


def rider_terms(x: pd.DataFrame, daily: pd.Series) -> pd.DataFrame:
    """Two terms: the day's number in steps of 5%, for the hours from 07:00 to 18:59 and for the others."""
    v, busy = x["local_day"].map(daily) / 0.05, x["local_hour"].between(7, 18)
    return pd.DataFrame({"07:00 to 18:59": v.where(busy, 0.0), "other hours": v.where(~busy, 0.0)})


def known_riders(change: pd.Series) -> pd.Series:
    """What is out by 10:00 on D-1: the mean over the seven days up to D-4."""
    return change.rolling(7, min_periods=4).mean().shift(4)


# --- correction and scores ----------------------------------------------------


def moved(base: pd.DataFrame, x: pd.DataFrame, terms: pd.DataFrame, first: str) -> pd.DataFrame:
    """``four_ideas.moved`` with a free first month: a ridge correction on ``terms``, renewed every month on earlier days."""
    quarter, miss = four_ideas.shares(base, x)
    z, r, good = terms.reindex(x.index).fillna(0).clip(-3, 3).to_numpy(), miss.to_numpy(), ls.usable(x)
    month, size = x["local_day"].dt.to_period("M"), np.zeros(len(x))
    for m in pd.period_range(first, month.max(), freq="M"):
        past, now = (good & (x["local_day"] < m.start_time - 2 * DAY)).to_numpy(), (month == m).to_numpy()
        a = z[past]
        size[now] = np.clip(z[now] @ np.linalg.solve(a.T @ a + PENALTY * np.eye(a.shape[1]), a.T @ r[past]), -1, 1)
    return base.add(pd.Series(size, index=x.index) * quarter, axis=0)


def cut(new: np.ndarray, old: np.ndarray, day: pd.Series, weeks: int, level: float, draws: int = 4000) -> list[float]:
    """Share by which ``new`` lowers the summed loss ``old``, with an interval from drawing blocks of whole weeks."""
    block = np.unique((day - pd.Timestamp("2012-12-31")).dt.days // (7 * weeks), return_inverse=True)[1]
    n, o = np.bincount(block, new), np.bincount(block, old)
    pick = np.random.default_rng(0).integers(0, len(n), (draws, len(n)))
    low, high = np.quantile(1 - n[pick].sum(1) / o[pick].sum(1), [level / 2, 1 - level / 2])
    return [float(1 - n.sum() / o.sum()), float(low), float(high)]


def score(new: pd.DataFrame, base: pd.DataFrame, x: pd.DataFrame, years: tuple[int, ...], weeks: int, level: float) -> dict:
    rows = x.index[ls.usable(x) & x["local_day"].dt.year.isin(years)]
    y, day = x.loc[rows, "load"].to_numpy(), x.loc[rows, "local_day"]
    a, b = new.loc[rows].to_numpy(), base.loc[rows].to_numpy()
    la, lb = ls.pinball(y, a), ls.pinball(y, b)
    ea, eb = (np.abs(q[:, ls.MIDDLE] - y) for q in (a, b))
    month, peak = day.dt.month, x.loc[rows, "iso_day_max"]
    parts = {"all": pd.Series(True, index=rows)} | {str(v): day.dt.year == v for v in years}
    parts |= {"June to August": month.isin([6, 7, 8]), "December to February": month.isin([12, 1, 2]), "other months": month.isin([3, 4, 5, 9, 10, 11]),
              "peak of 9,000 MW or more": peak >= 9000}
    out = {}
    for name, m in parts.items():
        m = m.to_numpy()
        inside = [float(np.mean((y[m] >= q[m, 0]) & (y[m] <= q[m, -1]))) for q in (b, a)]
        out[name] = {"hours": int(m.sum()), "range loss": [float(lb[m].mean()), float(la[m].mean())], "cut": cut(la[m], lb[m], day[m], weeks, level),
                     "cut in mean error": cut(ea[m], eb[m], day[m], weeks, level), "inside 90%": inside}
    return out


def verdict(old_score: dict, seen: dict, on_top: dict, years: tuple[int, ...]) -> dict:
    """The pass mark of the plan, point by point."""
    first = lambda s, k: s[k]["cut"][0]  # noqa: E731
    better = sum(first(old_score, str(y)) > 0 for y in years)
    points = {"old years: at least 0.5%, interval above zero": first(old_score, "all") >= 0.005 and old_score["all"]["cut"][1] > 0,
              "better in enough of the old years": better >= (3 if len(years) == 4 else len(years)),
              "June to August loses no more than 0.3%": first(old_score, "June to August") >= -0.003,
              "better in 2025 and 2026, alone and on top": all(first(s, str(y)) > 0 for s in (seen, on_top) for y in SEEN)}
    points = {k: bool(v) for k, v in points.items()}
    return points | {"passes": all(points.values())}


# --- the two sets of years ----------------------------------------------------


class Years:
    """A base forecast with everything the terms need."""

    def __init__(self, history: pd.DataFrame, base: pd.DataFrame, load: pd.DataFrame, known: pd.DataFrame, orders: pd.DataFrame, change: pd.Series, first: str, scored: tuple[int, ...], start: pd.DataFrame | None = None):
        self.x, self.base, self.start, self.first, self.scored = history.loc[base.index], base, start, first, scored
        self.quarter = four_ideas.shares(base, self.x)[0]
        shares = order_shares(history, orders, known).join(zone_misses(history, load, known))
        self.terms = shares.apply(lambda c: in_quarters(c, self.x, self.quarter))
        self.late = order_shares(history, orders, known).groupby(history["local_hour"]).shift(7).apply(lambda c: in_quarters(c, self.x, self.quarter))
        self.change = change

    def shift(self, terms: pd.DataFrame, first: str | None = None) -> pd.DataFrame:
        return moved(self.base, self.x, terms, first or self.first) - self.base

    def score(self, shift: pd.DataFrame, weeks: int, level: float, scored: tuple[int, ...] | None = None) -> dict:
        return score(self.base + shift, self.base, self.x, scored or self.scored, weeks, level)

    def on_top(self, shift: pd.DataFrame) -> dict:
        return score(self.start + shift, self.start, self.x, self.scored, 1, 0.05)


ORDERS, ZONES, OWN = ["day", "hour", "net", "rest"], [f"{g}, {w}" for g in GROUPS for w in ("morning", "day before")], ["city, morning", "city, day before"]


def both_sets() -> tuple[Years, Years]:
    orders, change = order_files(), rider_change(riders())
    named = lambda f: f.set_axis(ls.LEVELS, axis=1)  # noqa: E731
    old_set = Years(pd.read_parquet(HOME / "old_inputs.parquet"), named(pd.read_parquet(HOME / "old_model.parquet")), pd.read_parquet(HOME / "old_zones_load.parquet"),
                    pd.read_parquet(HOME / "old_zones_forecast.parquet"), orders, change, "2016-01", OLD_SCORED)
    base, _, history = four_ideas.load()
    zones = by_zone(*(pd.read_parquet(four_ideas.SILVER / f"nyiso_{n}.parquet") for n in ("load", "load_forecast")))
    return old_set, Years(history, base, *zones, orders, change, "2025-01", SEEN, evening_fit.candidate())


def idea(old_set: Years, seen_set: Years, pick, years: tuple[int, ...] = OLD_SCORED, first: str | None = None) -> tuple[dict, dict]:
    """Scores of one idea, and by how much it moves the forecast in each set of years. ``pick`` gives its terms."""
    a, b = old_set.shift(pick(old_set), first), seen_set.shift(pick(seen_set))
    out = {"old years": old_set.score(a, 4, LEVEL, years), "seen years": seen_set.score(b, 1, 0.05), "seen years, on top of the weather corrections": seen_set.on_top(b)}
    return out | {"verdict": verdict(*out.values(), years)}, {"old": a, "seen": b}


# --- the United Nations week --------------------------------------------------


def un_week(miss: pd.Series) -> dict:
    """The week's misses against the same weekdays up to three weeks away. Marked days and those of the school-day study are left out."""
    days = pd.date_range(miss.index.min(), miss.index.max())
    own = days.isin([pd.Timestamp(d) + k * DAY for d in UN_WEEKS for k in range(5)])
    c = load_inputs._calendar(days)
    free = (c[["holiday", "after_holiday", "bridge"]].max(axis=1) == 0) & (school_days.group_of(days) == "")
    plain = miss.reindex(days).where(free & ~own)
    near = pd.concat([plain.shift(7 * k) for k in (-3, -2, -1, 1, 2, 3)], axis=1)
    effect = (miss.reindex(days) - near.median(axis=1).where(near.notna().sum(axis=1) >= 3))[own & free].dropna()
    school_days.LEVEL = LEVEL
    return school_days.judge(pd.DataFrame({"effect": effect}))


# --- looked at after the results, decides nothing -----------------------------


def afterwards(a: Years, b: Years) -> dict:
    """What the gain of idea 1 is made of and how firm it is, and what rooftop solar does in each season."""
    out = {}
    for name, terms in (("orders alone", ["day", "hour"]), ("traders' net position alone", ["net"]), ("rest of the state alone", ["rest"])):
        old_score, seen = a.score(a.shift(a.terms[terms]), 4, LEVEL), b.score(b.shift(b.terms[terms]), 1, 0.05)
        out[name] = {"2016 to 2019": old_score["all"]["cut"]} | {str(y): seen[str(y)]["cut"] for y in SEEN}

    def losses(s: Years, shift: pd.DataFrame, keep: pd.Series) -> tuple[np.ndarray, np.ndarray, pd.Series]:
        rows = s.x.index[ls.usable(s.x) & keep]
        y = s.x.loc[rows, "load"].to_numpy()
        return ls.pinball(y, (s.base + shift).loc[rows].to_numpy()), ls.pinball(y, s.base.loc[rows].to_numpy()), s.x.loc[rows, "local_day"]

    shift, year = a.shift(a.terms[ORDERS]), a.x["local_day"].dt.year
    out["all four terms, blocks of eight weeks"] = {"2016 to 2019": cut(*losses(a, shift, year.isin(OLD_SCORED)), 8, LEVEL)}
    out["all four terms, without 2019"] = {"2016 to 2018": cut(*losses(a, shift, year.isin(OLD_SCORED[:3])), 4, LEVEL)}
    shift, day = b.shift(b.terms[ORDERS]), b.x["local_day"]
    out["all four terms, days with a file in time"] = {"from 20 July 2026": cut(*losses(b, shift, (day >= "2026-07-20") & b.terms["day"].notna()), 1, 0.05)}

    sun = (b.x["solar"] - solar_estimate().reindex(b.x.index)).fillna(0)
    miss, season = b.x["load"] - b.base.iloc[:, ls.MIDDLE], day.dt.month.map(lambda m: "June to August" if m in (6, 7, 8) else "December to February" if m in (12, 1, 2) else "other months")
    fit = ls.usable(b.x) & (day.dt.year == 2024)
    slope = (sun * miss)[fit].groupby(season[fit]).sum() / (sun**2)[fit].groupby(season[fit]).sum()
    out["MW of load for each MW of solar less than forecast, 2024"] = {k: float(v) for k, v in slope.items()}
    move = b.base.add(sun * season.map(slope), axis=0) - b.base
    out["perfect solar forecast, weighted by season as in 2024"] = {"2025 and 2026": b.score(move, 1, 0.05)["all"]["cut"]}
    return out


# --- all of it ----------------------------------------------------------------


def show(name: str, r: dict) -> None:
    print(f"\n{name}   {r.get('verdict', {}).get('passes', '')}")
    for part in ("old years", "seen years", "seen years, on top of the weather corrections"):
        for k, v in r.get(part, {}).items():
            c, e = v["cut"], v["cut in mean error"]
            print(f"  {part[:32]:32s} {k:26s} {v['range loss'][0]:6.2f} -> {v['range loss'][1]:6.2f}  cut {c[0]:+.2%} [{c[1]:+.2%}, {c[2]:+.2%}]  mean error {e[0]:+.2%}  inside 90% {v['inside 90%'][0]:.1%} -> {v['inside 90%'][1]:.1%}")


def main() -> None:
    a, b = both_sets()
    out, shifts = {}, {}
    out["1 buyers' orders"], shifts[1] = idea(a, b, lambda s: s.terms[ORDERS])
    out["2 misses in the other zones"], shifts[2] = idea(a, b, lambda s: s.terms[ZONES])
    out["3 subway riders of the day itself"], _ = idea(a, b, lambda s: rider_terms(s.x, s.change), (2018, 2019), "2018-01")
    if out["3 subway riders of the day itself"]["verdict"]["passes"]:
        out["3 subway riders known in time"], shifts[3] = idea(a, b, lambda s: rider_terms(s.x, known_riders(s.change)), (2018, 2019), "2018-01")
    sun = (b.x["solar"] - solar_estimate().reindex(b.x.index)).fillna(0)
    out["limit: a perfect forecast of rooftop solar"] = {"seen years": b.score(b.base.add(sun, axis=0) - b.base, 1, 0.05)}
    out["check: orders of the week before"], _ = idea(a, b, lambda s: s.late)
    out["check: the city's own misses"], _ = idea(a, b, lambda s: s.terms[OWN])
    for name, r in out.items():
        show(name, r)
    passed = [k for k, name in ((1, "1 buyers' orders"), (2, "2 misses in the other zones"), (3, "3 subway riders known in time")) if out.get(name, {}).get("verdict", {}).get("passes")]
    if len(passed) > 1:
        total = {w: sum(shifts[k][w] for k in passed) for w in ("old", "seen")}
        out["ideas that passed, together"] = {"old years": a.score(total["old"], 4, LEVEL), "seen years": b.score(total["seen"], 1, 0.05), "seen years, on top of the weather corrections": b.on_top(total["seen"])}
        show("ideas that passed, together", out["ideas that passed, together"])
    out["4 United Nations week"] = un_week(school_days.old_miss())
    print("\n4 United Nations week", json.dumps(out["4 United Nations week"], indent=1))
    out["looked at afterwards"] = afterwards(a, b)
    print("\nlooked at afterwards")
    for name, r in out["looked at afterwards"].items():
        print(f"  {name:60s}", ", ".join(f"{k} {v:+.2f}" if isinstance(v, float) else f"{k} {v[0]:+.2%} [{v[1]:+.2%}, {v[2]:+.2%}]" for k, v in r.items()))
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    {"download": download, "old": old}.get(sys.argv[1] if len(sys.argv) > 1 else "", main)()
