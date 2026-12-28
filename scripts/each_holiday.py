"""What each holiday and each day off school does to the city's load, and whether the load model should learn them one by one.

    python scripts/each_holiday.py download             daily temperatures of 2023 to 2026, into data/research (the rest: holiday_check.py and old_years.py)
    python scripts/each_holiday.py measure              how far each kind of day lowers load, and how far NYISO's forecast knows it
    python scripts/each_holiday.py fit FIRST LAST       the model's parts with each way of marking days, month by month, 2011-01 to 2019-12
    python scripts/each_holiday.py develop              the ways of marking on 2011 to 2014, where one was chosen
    python scripts/each_holiday.py judge                once: the chosen one on 2015 to 2019, by the rule in docs/each_holiday.md
    python scripts/each_holiday.py recent               the same on 2025 to November 2026, years already seen
    python scripts/each_holiday.py christmas            25 December 2026 taken apart, and every Christmas forecast since 2011 (needs the fits of 2024
                                                        too, and the saved inputs of the practice days in data/live, on the author's computer only)

Results go to data/audit/each_holiday.json: shares and errors, none of NYISO's values. The plan and the results are in docs/each_holiday.md.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from functools import lru_cache, partial  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import holiday_check as old  # noqa: E402
import old_years  # noqa: E402
import structure  # noqa: E402
from compare_2027 import TOGETHER_MILD, statistic  # noqa: E402
from gridcast import holiday_kinds as hk  # noqa: E402
from gridcast import load_models  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.load_models import trees  # noqa: E402
from gridcast.load_models import weather as weather_part  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
AUDIT = bronze.ROOT / "data" / "audit" / "each_holiday.json"
HOME = bronze.ROOT / "data" / "research" / "each_holiday"
RECORD = HOME / "record.parquet"
DEVELOPED, HELD_BACK, SEEN = ("2011-01", "2014-12"), ("2015-01", "2019-12"), ("2025-01", "2026-11")
CHRISTMAS, BLOCKS = pd.Timestamp("2026-12-25"), {"00:00 to 05:00": range(6), "06:00 to 11:00": range(6, 12), "12:00 to 17:00": range(12, 18), "18:00 to 23:00": range(18, 24)}
CHOSEN, CHOSEN_JUDGED = "own marks", "2015 to 2019, judged once"
LEAST, BOUNDARY, HARM = 0.02, 2.0, 0.002  # the rule of docs/each_holiday.md
STORM = ("2012-10-28", "2012-11-15")  # Hurricane Sandy


def record(name: str, result: dict) -> None:
    before = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    AUDIT.write_text(json.dumps(before | {name: result}, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


# --- the long record: load by day and hour, NYISO's forecast and the day's temperatures, 2005 to 2019 and from 2023 on ----------


def download() -> None:
    with old.apart():
        for year in range(2023, 2027):
            if not bronze.latest("iem", f"daily/{year}"):
                query = {"network": "NY_ASOS", "stations": old.STATIONS, "year1": year, "month1": 1, "day1": 1, "year2": year, "month2": 12, "day2": 31,
                         "var": ["max_temp_f", "min_temp_f", "max_dewpoint_f", "min_dewpoint_f"], "format": "csv", "na": "blank"}
                bronze.store("iem", f"daily/{year}", ".csv", bronze.get(old.WEATHER, query))


def by_hour(values: pd.Series, name: str) -> pd.DataFrame:
    """One row a day, one column an hour. The hour that comes twice in autumn is averaged."""
    local = values.index.tz_convert(EASTERN)
    day = pd.to_datetime(local.strftime("%Y-%m-%d"))
    return values.groupby([day, local.hour]).mean().unstack().rename(columns=lambda h: f"{name} {h}").rename_axis(index=None, columns=None)


def warmth(days: pd.DataFrame, wx: pd.DataFrame) -> pd.DataFrame:
    """The mean of the day's highest and lowest temperature and dew point over the city's stations, and the temperature of the day before."""
    w = wx.assign(day=pd.to_datetime(wx["day"])).groupby("day")[["max_temp_f", "min_temp_f", "max_dewpoint_f", "min_dewpoint_f"]].mean()
    w = (w - 32) * 5 / 9
    temp, dew = (w["max_temp_f"] + w["min_temp_f"]) / 2, (w["max_dewpoint_f"] + w["min_dewpoint_f"]) / 2
    return days.assign(**{"temp": temp, "dew": dew, "temp before": temp.shift(1, freq="D")})


def long_record() -> pd.DataFrame:
    """Built once. Load and forecasts of February 2005 to 2019 as in holiday_check.py, then those of the load model's own table."""
    if RECORD.exists():
        return pd.read_parquet(RECORD)
    months = [p.strftime("%Y%m") for p in pd.period_range(old.START, old.END, freq="M")]
    with old.apart():
        rows = {r["key"]: r for r in bronze.read_manifest("nyiso")}
        wx = pd.concat([pd.read_csv(bronze.ROOT / r["path"]) for r in bronze.read_manifest("iem")])
    with ProcessPoolExecutor(old.CORES) as pool:
        load, ahead = (pd.concat(pool.map(old._month, [(r, rows[f"{r}/{m}"]) for m in months])) for r in ("load", "load_forecast"))
    load = load.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    same = load.groupby((load != load.shift()).cumsum()).transform("size")  # three or more equal values: a stuck meter
    load = load.where((same < 3) & (load > 0))
    ahead = ahead[ahead["file_mtime"] <= ahead["local_time"].dt.normalize() - DAY + pd.Timedelta(hours=10)]
    ahead = ahead.sort_values("file_date").drop_duplicates("valid_time", keep="last").set_index("valid_time")["value"]
    x = pd.read_parquet(bronze.SILVER / "load_inputs.parquet")
    parts = [by_hour(load, "load").join(by_hour(ahead.reindex(load.index), "iso")), by_hour(x["load"].where(ls.usable(x)), "load").join(by_hour(x["iso"], "iso"))]
    out = warmth(pd.concat(parts), wx)
    HOME.mkdir(parents=True, exist_ok=True)
    out.to_parquet(RECORD)
    return out


def known_before(moment: pd.Timestamp) -> pd.DataFrame:
    """The long record as it stood two days before ``moment``, without the weeks of Hurricane Sandy."""
    r = long_record()
    return r[(r.index < moment - 2 * DAY) & ~((r.index >= STORM[0]) & (r.index <= STORM[1]))]


# --- the model's parts, month by month ------------------------------------------------------------------------------------------

FITS = HOME / "fits"
YEARS = 4  # what the model of 2027 has to learn from
PARTS = load_models.PARTS | {"boosted trees": partial(trees.fit_predict, cfg={"threads": 1})}


@lru_cache
def inputs(years: str) -> pd.DataFrame:
    x = pd.read_parquet(old_years.INPUTS if years == "old" else bronze.SILVER / "load_inputs.parquet")
    return x[x["local_day"] >= ("2008-11-01" if years == "old" else "2023-02-01")]  # the first month has no 28-day history


def file_of(job: tuple[str, str, str]) -> Path:
    return FITS / ("_".join(job).replace(" ", "-") + ".parquet")


def one_month(job: tuple[str, str, str]) -> None:
    """A month's forecast by one part and one way of marking days, fitted as in ``load_score.rolling_forecast`` on the last ``YEARS`` years."""
    part, way, name = job
    if file_of(job).exists():
        return
    weather_part.fit_scale = structure.quick_scale
    month = pd.Period(name, "M")
    x = inputs("old" if month.year < 2021 else "recent")
    day, z = x["local_day"], x.drop(columns="load")
    train = ls.usable(x) & (day < month.start_time - 2 * DAY) & (day >= month.start_time - pd.DateOffset(years=YEARS))
    now = (day >= month.start_time) & (day <= month.end_time)
    table = hk.strengths(known_before(month.start_time)) if way.startswith("strength") else None
    q = hk.with_kinds(part, way, table, PARTS)(z[train].copy(), x.loc[train, "load"].copy(), z[now].copy())
    pd.DataFrame(q, index=x.index[now], columns=[str(v) for v in ls.LEVELS]).to_parquet(file_of(job))


def fit(first: str, last: str, ways: tuple[str, ...] = hk.WAYS) -> None:
    FITS.mkdir(parents=True, exist_ok=True)
    long_record()
    jobs = [(p, w, str(m)) for m in pd.period_range(first, last, freq="M") for w in ways for p in PARTS if p != "boosted trees" or w == "frozen" or w.startswith("strength")]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(one_month, sorted(jobs, key=lambda j: j[0] != "boosted trees")))


def forecast(way: str, first: str, last: str) -> dict[str, pd.DataFrame]:
    """The plain average of the three parts, as frozen, and the weather-driven part by itself."""
    def read(part: str) -> pd.DataFrame:
        own = way if part != "boosted trees" or way.startswith("strength") else "frozen"
        return pd.concat([pd.read_parquet(file_of((part, own, str(m)))) for m in pd.period_range(first, last, freq="M")]).set_axis(ls.LEVELS, axis=1)
    parts = {p: read(p) for p in PARTS}
    return {"average": sum(parts.values()) / len(parts), "weather-driven part": parts["weather-driven"]}


# --- scores ---------------------------------------------------------------------------------------------------------------------


def cases(x: pd.DataFrame) -> dict[str, np.ndarray]:
    name = x["local_day"].map(hk.kinds(pd.DatetimeIndex(x["local_day"].unique())))
    year = x["local_day"].dt.year
    groups = {"six big holidays": hk.BIG, "other federal holidays": hk.OFFICE, "24 December to 2 January and the day after Thanksgiving": hk.BRIDGE,
              "days off school": hk.SCHOOL, "days after a holiday": (hk.AFTER,)}
    out = {"named days": name != "", "ordinary days": name == "", "all days": name == name} | {g: name.isin(k) for g, k in groups.items()}
    out |= {f"named days, {y}": (name != "") & (year == y) for y in sorted(year.unique())}
    return {k: v.to_numpy() for k, v in out.items()} | {k: name.eq(k).to_numpy() for k in hk.KINDS}


def compare(x: pd.DataFrame, new: pd.DataFrame, old_: pd.DataFrame, split=cases) -> dict:
    """Mean error and range loss of both in every case, with the statistic of the 2027 comparisons: weekly savings over their standard error."""
    x = x.loc[new.index]
    x = x[ls.usable(x) & x["iso"].notna()]
    y = x["load"].to_numpy()
    a, b = new.loc[x.index].to_numpy(), old_.loc[x.index].to_numpy()
    la, lb = ls.pinball(y, a), ls.pinball(y, b)
    ea, eb = a[:, ls.MIDDLE] - y, b[:, ls.MIDDLE] - y
    week = ((x["local_day"] - pd.Timestamp("2001-01-01")).dt.days // 7).to_numpy()
    out = {}
    for k, m in split(x).items():
        if not m.any():
            continue
        w = np.unique(week[m], return_inverse=True)[1]
        many = w.max() >= 9
        out[k] = {"days": int(x["local_day"][m].nunique()), "range loss, MW": [float(lb[m].mean()), float(la[m].mean())],
                  "cut in range loss": ls.gain(la[m], lb[m], x.index[m])[: 3 if many else 1],
                  "mean error, MW": [float(np.abs(eb[m]).mean()), float(np.abs(ea[m]).mean())], "cut in mean error": ls.gain(np.abs(ea[m]), np.abs(eb[m]), x.index[m])[: 3 if many else 1],
                  "too high by, MW": [float(eb[m].mean()), float(ea[m].mean())]}
        if many:
            out[k]["statistic"] = float(statistic(np.bincount(w, la[m]), np.bincount(w, lb[m]), together=TOGETHER_MILD))
    return out


def develop() -> None:
    """The ways of marking against the frozen calendar on 2011 to 2014."""
    x, out = inputs("old"), {}
    frozen = forecast("frozen", *DEVELOPED)
    for way in hk.WAYS[1:]:
        q = forecast(way, *DEVELOPED)
        out[way] = {k: compare(x, q[k], frozen[k]) for k in q}
    record("2011 to 2014, where the way was chosen", out)
    show(out)


def show(out: dict) -> None:
    for way, both in out.items():
        for part, r in both.items():
            print(f"\n{way}, {part}")
            for k, v in r.items():
                c, e = v["cut in range loss"], v["mean error, MW"]
                print(f"  {k:58s}{v['days']:5d}  {v['range loss, MW'][0]:6.1f} -> {v['range loss, MW'][1]:6.1f}  {100 * c[0]:6.1f}%" + (f" ({100 * c[1]:.1f} to {100 * c[2]:.1f})" if len(c) > 1 else "")
                      + f"   error {e[0]:6.1f} -> {e[1]:6.1f}   high by {v['too high by, MW'][0]:6.1f} -> {v['too high by, MW'][1]:6.1f}" + (f"   t {v['statistic']:.1f}" if "statistic" in v else ""))


def judge() -> None:
    """Once: a mark for each kind on 2015 to 2019."""
    if CHOSEN_JUDGED in kept():
        raise SystemExit("judged already")
    x, new, frozen = inputs("old"), forecast(CHOSEN, *HELD_BACK), forecast("frozen", *HELD_BACK)
    out = {k: compare(x, new[k], frozen[k]) for k in new}
    named, plain = out["average"]["named days"], out["average"]["ordinary days"]
    marks = {"named days cut by 2% or more": named["cut in range loss"][0] >= LEAST, "statistic of 2.0 or more": named["statistic"] >= BOUNDARY,
             "other days no worse than 0.2%": plain["cut in range loss"][0] >= -HARM}
    record(CHOSEN_JUDGED, {"passes": all(marks.values()), "marks": marks} | out)
    print(marks)
    show({CHOSEN: out})


def recent() -> None:
    """The same on 2025 and January to November 2026, seen before, and the check that the frozen parts made here are the saved forecast."""
    x, new, frozen = inputs("recent"), forecast(CHOSEN, *SEEN), forecast("frozen", *SEEN)
    out = {k: compare(x, new[k], frozen[k]) for k in new}
    saved = pd.concat([pd.read_parquet(bronze.SILVER / f"load_model_{y}.parquet") for y in (2025, 2026)]).set_axis(ls.LEVELS, axis=1).loc[frozen["average"].index]
    apart = float(np.abs(saved.to_numpy()[:, ls.MIDDLE] - frozen["average"].to_numpy()[:, ls.MIDDLE]).mean())
    record("2025 to November 2026, seen before", {"carries over": out["average"]["named days"]["cut in range loss"][0] > 0, "mean distance of the middle from the saved frozen forecast, MW": apart} | out)
    print(f"distance from the saved forecast {apart:.2f} MW")
    show({CHOSEN: out})


# --- how far each kind lowers load, and what NYISO's forecast misses of it --------------------------------------------------------


MISSED = "load against NYISO's forecast, %"


def interval(each: pd.DataFrame) -> list[float]:
    """Mean over years of one kind's effect, with a 95% interval from the spread between years."""
    v = 100 * each.groupby(each.index.year).mean()
    half = stats.t.ppf(0.975, len(v) - 1) * v.std() / np.sqrt(len(v)) if len(v) > 1 else np.nan
    return [float(v.mean()), float(v.mean() - half), float(v.mean() + half)]


def measured(r: pd.DataFrame) -> dict:
    hours = range(24)
    load, ahead = (r[[f"{n} {h}" for h in hours]].set_axis(hours, axis=1) for n in ("load", "iso"))
    b, each, sunday = hk.effects(r, np.log(load))
    _, missed, _ = hk.effects(r, np.log(load) - np.log(ahead))
    step, out = float(100 * sunday.mean()), {}
    for k in hk.KINDS:
        if not each["kind"].eq(k).any():
            continue
        one = interval(each.loc[each["kind"] == k].drop(columns="kind").mean(axis=1))
        miss = interval(missed.loc[missed["kind"] == k].drop(columns="kind").mean(axis=1))
        out[k] = {"days": int(each["kind"].eq(k).sum()), "load, %": one, "share of a Sunday": one[0] / step, MISSED: miss,
                  "load by hour, %": [round(float(100 * v), 1) for v in b.loc[k]]}
    return {"a Sunday against a weekday, %": step, "kinds": out}


def measure() -> None:
    r = known_before(pd.Timestamp("2026-12-03"))
    out = {"2005 to 2019": measured(r[:"2019"]), "2023 to November 2026": measured(r["2023":])}
    record("how far each kind lowers load", out)
    for name, m in out.items():
        print(f"\n{name}: a Sunday {m['a Sunday against a weekday, %']:.1f}%")
        for k, v in m["kinds"].items():
            print(f"  {k:36s}{v['days']:4d}  load {v['load, %'][0]:6.1f}% ({v['load, %'][1]:.1f} to {v['load, %'][2]:.1f})  share {v['share of a Sunday']:5.2f}   against NYISO "
                  f"{v[MISSED][0]:5.1f}% ({v[MISSED][1]:.1f} to {v[MISSED][2]:.1f})")


# --- Christmas ------------------------------------------------------------------------------------------------------------------


def simple(x: pd.DataFrame) -> pd.DataFrame:
    """NYISO's forecast, the same with its mean miss of 28 days at that hour, and the stronger simple rule."""
    late = 0.25 * (x["miss_morning"] - x["miss_28d"])
    return pd.DataFrame({"NYISO": x["iso"], "NYISO with its mean miss of 28 days": x["iso"] + x["miss_hour_28d"].fillna(0.0),
                         "stronger simple rule": x["iso"] + x["miss_hour_faded"].fillna(0.0) + late.fillna(0.0)})


def errors() -> pd.DataFrame:
    """How far every forecast of 2011 to 2019 and 2024 to November 2026 was above load, hour by hour."""
    out = []
    for years, span in (("old", (DEVELOPED[0], HELD_BACK[1])), ("recent", ("2024-01", SEEN[1]))):
        x, frozen, own = inputs(years), forecast("frozen", *span)["average"], forecast(CHOSEN, *span)["average"]
        x = x.loc[frozen.index]
        x = x[ls.usable(x) & x["iso"].notna()]
        e = simple(x).assign(**{"frozen Gridcast": frozen[0.5], CHOSEN: own[0.5]}).sub(x["load"], axis=0)
        out.append(e.assign(day=x["local_day"], before=x["miss_28d"]))
    return pd.concat(out)


def slope(days: pd.DataFrame) -> list[float]:
    """MW by which NYISO's forecast falls short on a day for each MW it fell short over the 28 days before, with a 95% interval."""
    days = days.dropna()
    fit_ = stats.linregress(days["before"], -days["NYISO"])
    half = stats.t.ppf(0.975, len(days) - 2) * fit_.stderr
    return [float(fit_.slope), float(fit_.slope - half), float(fit_.slope + half)]


LIVE = bronze.ROOT / "data" / "live"


def remade(job: tuple[str, str]) -> np.ndarray:
    """The middle forecast for Christmas 2026 by one way and one part, from the saved training table and inputs."""
    way, part = job
    train, now = pd.read_parquet(LIVE / "train_2026-12.parquet"), pd.read_parquet(LIVE / "inputs" / f"{CHRISTMAS:%Y-%m-%d}.parquet")
    train = train[ls.usable(train)]
    table = hk.strengths(known_before(pd.Timestamp("2026-12-01"))) if way.startswith("strength") else None
    return hk.with_kinds(part, way, table, PARTS)(train.drop(columns="load"), train["load"].copy(), now[train.columns.drop("load")].copy())[:, ls.MIDDLE]


def falls(later: pd.DataFrame) -> dict[str, float]:
    """How far load fell on every Christmas against an ordinary day of that month, weekday and weather, in percent."""
    with old.apart():
        wx = pd.concat([pd.read_csv(bronze.ROOT / r["path"]) for r in bronze.read_manifest("iem") if r["key"] == "daily/2026"])
    december = by_hour(later["load"], "load").loc["2026-12-01":"2026-12-26"]
    r = pd.concat([long_record()[:"2026-11-30"], warmth(december, wx)])
    r = r[~((r.index >= STORM[0]) & (r.index <= STORM[1]))]
    _, each, _ = hk.effects(r, np.log(r[[f"load {h}" for h in range(24)]].set_axis(range(24), axis=1)))
    each = each[each["kind"] == "Christmas Day"].drop(columns="kind").mean(axis=1)
    return {f"{d:%d %b %Y}": float(100 * v) for d, v in each.items()}


def christmas() -> None:
    """The practice day the question came from, then all earlier Christmases. Means over blocks of hours, so that no load value can be worked out."""
    now, later = (pd.read_parquet(LIVE / "inputs" / name) for name in (f"{CHRISTMAS:%Y-%m-%d}.parquet", "2026-12-28.main.parquet"))
    jobs = [(w, p) for w in hk.WAYS for p in load_models.PARTS if p != "boosted trees" or w == "frozen" or w.startswith("strength")]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        done = dict(zip(jobs, pool.map(remade, jobs)))
    made = simple(now)
    for way in hk.WAYS:
        parts = {p: done.get((way, p), done["frozen", p]) for p in load_models.PARTS}
        made[f"{way}, average"] = np.mean(list(parts.values()), axis=0)
        for p, q in parts.items():
            made[f"{way}, {p}"] = q
    e = made.sub(later.loc[now.index, "load"], axis=0)
    hour = now["local_hour"].to_numpy()
    day = {k: {"too high by, MW": float(v.mean()), "mean error, MW": float(v.abs().mean()), "hours too high": int((v > 0).sum())} for k, v in e.items()}
    for k in ("NYISO", "stronger simple rule", "frozen, average", f"{CHOSEN}, average"):
        day[k]["too high by, in blocks of hours"] = {b: float(e[k][np.isin(hour, list(h))].mean()) for b, h in BLOCKS.items()}

    past = errors()
    kind, names = past["day"].map(hk.kinds(pd.DatetimeIndex(past["day"].unique()))), list(past.columns.drop(["day", "before"]))
    each = past[kind.eq("Christmas Day") | ((past["day"].dt.month == 12) & (past["day"].dt.day == 25))].groupby("day")
    high, miss = each[names].mean(), each[names].agg(lambda v: v.abs().mean())
    true = (high.index.dayofweek < 5) & (high.index.day == 25)
    daily = past.groupby("day")[["NYISO", "frozen Gridcast", "before"]].mean()
    name, half = hk.kinds(pd.DatetimeIndex(daily.index)), stats.t.ppf(0.975, true.sum() - 1) / np.sqrt(true.sum())
    lately = daily.loc["2025":, "frozen Gridcast"].abs()
    record("Christmas", {
        "25 December 2026, one day": day,
        "fall of load, %": falls(later),
        "earlier years, too high by, MW": {f"{d:%d %b %Y}": {k: float(v) for k, v in r.items()} for d, r in high.iterrows()},
        "25 December on a weekday, 2012 to 2025": {"days": int(true.sum()), "too high by, MW": {k: [float(v.mean()), float(v.mean() - half * v.std()), float(v.mean() + half * v.std())] for k, v in high[true].items()},
                                                   "mean error, MW": miss[true].mean().to_dict()},
        "days of 2025 to November 2026 whose mean was as far off, %": float(100 * (lately >= abs(day["frozen, average"]["too high by, MW"])).mean()),
        "NYISO's miss that carries over from the 28 days before, looked at after the results": {
            g: {"days": int(m.sum()), "slope": slope(daily[m])} for g, m in {"six big holidays": name.isin(hk.BIG).to_numpy(), "ordinary days": name.eq("").to_numpy()}.items()},
    })
    print(json.dumps(kept()["Christmas"], indent=1))


def kept() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}


COMMANDS = {"download": download, "measure": measure, "develop": develop, "judge": judge, "recent": recent, "christmas": christmas}

if __name__ == "__main__":
    if sys.argv[1:2] == ["fit"]:
        fit(*sys.argv[2:4], *([tuple(sys.argv[4].split(","))] if len(sys.argv) > 4 else []))
    elif len(sys.argv) == 2 and sys.argv[1] in COMMANDS:
        COMMANDS[sys.argv[1]]()
    else:
        sys.exit(__doc__)
