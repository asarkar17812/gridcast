"""Can better weather cut the summer error? The plan is docs/hot_days_weather.md.

    python scripts/hot_days_weather.py old       stage 1: four ideas on June to August 2009 to 2019
    python scripts/hot_days_weather.py recent    stage 2: what passed, on 2025 and January to November 2026
    python scripts/hot_days_weather.py after     in hindsight: how much of the old misses goes with weather errors

Needs scripts/hot_weather_data.py and scripts/school_days.py download; stage 2 also what scripts/four_ideas.py needs.
Results go to data/audit/hot_days_weather.json: shares and scores, none of NYISO's values.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize, minimize_scalar

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import four_ideas  # noqa: E402
import holiday_check as archive  # noqa: E402
from gridcast import load_inputs  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso, weather  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY, HOUR = pd.Timedelta(days=1), pd.Timedelta(hours=1)
HOT, OUT = archive.HOME / "hot", bronze.ROOT / "data" / "audit" / "hot_days_weather.json"
CITY, NEWARK = ["KNYC", "KLGA", "KJFK"], "KEWR"
KINDS = ("dry", "wet")
SUMMERS = range(2009, 2020)
PENALTY = 10.0  # on standardised terms
IDEAS = ("1 more weather models", "2 heat of the past week", "3 more stations, sea breeze", "4 disagreement as a warning")
DRAWS = 4000


# --- days and their weather ---------------------------------------------------


def warm(mean: pd.Series) -> pd.Series:
    return ((mean - 15) / 6).clip(0, 1)


def usual(z, days: int = 21, least: int = 7):
    """Mean over the days D-(days+1) to D-2 of a table with one row per calendar day."""
    return z.shift(2).rolling(days, min_periods=least).mean()


def unusual(z):
    return z - usual(z)


def hourly(table: pd.DataFrame, run_of: dict[pd.Timestamp, pd.Timestamp]) -> pd.DataFrame:
    """Dry and wet bulb by station for every hour of each day D, interpolated inside the one run that serves D."""
    runs, parts = {k: g for k, g in table.groupby("run_time")}, []
    for day, run in run_of.items():
        if run not in runs:
            continue
        hours = weather.local_day_hours(day)
        wide = runs[run].drop_duplicates(["valid_time", "station"]).pivot(index="valid_time", columns="station", values=["tmp", "dpt"])
        wide = wide.reindex(wide.index.union(hours)).interpolate("time", limit_area="inside").reindex(hours)
        parts.append(pd.concat({"dry": wide["tmp"], "wet": load_inputs.wet_bulb(wide["tmp"], wide["dpt"])}, axis=1).assign(local_day=day))
    return pd.concat(parts)


def daily(hours: pd.DataFrame) -> pd.DataFrame:
    """Mean over the three city stations and all hours of a day. A day with a gap is missing."""
    three = pd.DataFrame({k: hours[k][CITY].mean(axis=1, skipna=False) for k in KINDS})
    return three.groupby(hours["local_day"].to_numpy()).agg(lambda v: v.mean() if v.notna().all() else np.nan)


def observed_hours(years) -> pd.DataFrame:
    """Reports at each station by hour. Gaps of up to three hours are closed."""
    o = pd.read_parquet(HOT / "observed.parquet")
    o = o[o["valid_time"].dt.year.isin(years)]
    wide = o.pivot(index="valid_time", columns="station", values=["tmpc", "dwpc"])
    parts = []
    for _, one in wide.groupby(wide.index.year):
        parts.append(one.asfreq("h").interpolate(limit=3, limit_area="inside"))
    wide = pd.concat(parts)
    out = pd.concat({"dry": wide["tmpc"], "wet": load_inputs.wet_bulb(wide["tmpc"], wide["dwpc"])}, axis=1)
    return out.assign(local_day=pd.to_datetime(out.index.tz_convert(EASTERN).strftime("%Y-%m-%d")))


def seen(hours: pd.DataFrame, stations: list[str] = CITY) -> pd.DataFrame:
    """Observed mean of a day at the given stations. A day needs 20 hours at each of them."""
    day = hours["local_day"].to_numpy()
    out = {}
    for k in KINDS:
        g = hours[k][stations].groupby(day)
        out[k] = g.mean().where(g.count() >= 20).mean(axis=1, skipna=False)
    return pd.DataFrame(out)


def ridge(z: np.ndarray, y: np.ndarray, middle: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Penalty on terms brought to unit size. Returns what ``predict`` needs."""
    centre = z.mean(0) if middle else np.zeros(z.shape[1])
    size = np.maximum(z.std(0) if middle else np.sqrt((z**2).mean(0)), 1e-9)
    a, m = (z - centre) / size, y.mean() if middle else 0.0
    return centre, size, np.linalg.solve(a.T @ a + PENALTY * np.eye(a.shape[1]), a.T @ (y - m)), m


def predict(fit, z: np.ndarray) -> np.ndarray:
    centre, size, w, m = fit
    return m + (z - centre) / size @ w


def blend(truth: pd.Series, anchor: pd.Series, others: dict[str, pd.Series], first: pd.Timestamp) -> pd.Series:
    """What the other sources add to the anchor's forecast of a day, learned from weather records of earlier days only, renewed every month."""
    target = unusual(truth - anchor)
    news = pd.DataFrame({k: unusual(v - anchor) for k, v in others.items()}).fillna(0)
    fit_on, out = target.notna() & (warm(anchor) > 0), pd.Series(0.0, index=anchor.index)
    for m in anchor.index[anchor.index >= first].to_period("M").unique():
        past, now = fit_on & (anchor.index < m.start_time - 2 * DAY), anchor.index.to_period("M") == m
        if past.sum() >= 20:
            out[now] = predict(ridge(news[past].to_numpy(), target[past].to_numpy(), middle=False), news[now].to_numpy())
    return out


def more_models(truth: pd.DataFrame, anchor: pd.DataFrame, held: dict, new: dict, first: pd.Timestamp) -> pd.DataFrame:
    """Idea 1: the blend of all sources less the blend of those the forecast already holds, in degrees C."""
    return pd.DataFrame({k: blend(truth[k], anchor[k], {n: s[k] for n, s in (held | new).items()}, first)
                         - blend(truth[k], anchor[k], {n: s[k] for n, s in held.items()}, first) for k in KINDS})


def past_week(truth: pd.DataFrame) -> pd.Series:
    """Idea 2: mean over D-9 to D-3 of the degrees above 20 of the day's observed mean."""
    return (truth["dry"] - 20).clip(lower=0).shift(3).rolling(7, min_periods=5).mean()


def stations(hours: pd.DataFrame) -> pd.DataFrame:
    """Idea 3: Newark less the city, and Kennedy less LaGuardia from 12:00 to 18:00, as forecast."""
    day, dry = hours["local_day"].to_numpy(), hours["dry"]
    noon = hours.index.tz_convert(EASTERN).hour.isin(range(12, 18))
    inland = (dry[NEWARK] - dry[CITY].mean(axis=1, skipna=False)).groupby(day).mean()
    return pd.DataFrame({"inland": inland, "breeze": (dry["KJFK"] - dry["KLGA"])[noon].groupby(day[noon]).mean()})


def disagreement(truth: pd.DataFrame, sources: dict[str, pd.DataFrame]) -> pd.Series:
    """Idea 4: log of the standard deviation among the sources' daily means, each less its mean error of the 21 days before."""
    each = pd.DataFrame({k: v["dry"] - usual(v["dry"] - truth["dry"]) for k, v in sources.items()})
    return np.log(each.std(axis=1, ddof=1, skipna=False).clip(lower=0.2))


# --- the old summers ----------------------------------------------------------


@lru_cache
def old_load() -> pd.DataFrame:
    """Hourly load and the forecast NYISO had posted by 10:00 the day before, April to September 2009 to 2019."""
    months = [f"{y}{m:02d}" for y in SUMMERS for m in range(4, 10)]
    with archive.apart():
        rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
    with ProcessPoolExecutor(4) as pool:
        load, ahead = (pd.concat(pool.map(archive._month, [(r, rows[f"{r}/{m}"]) for m in months])) for r in ("load", "load_forecast"))
    load = load.drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()
    same = load.groupby((load != load.shift()).cumsum()).transform("size")  # three or more equal values: a stuck meter
    load = load.where((same < 3) & (load > 0))
    in_time = ahead["file_mtime"] <= ahead["local_time"].dt.normalize() - DAY + 10 * HOUR
    ahead = ahead[in_time].sort_values("file_date").drop_duplicates("valid_time", keep="last").set_index("valid_time")["value"]
    local = load.index.tz_convert(EASTERN)
    return pd.DataFrame({"load": load, "iso": ahead.reindex(load.index), "local_day": pd.to_datetime(local.strftime("%Y-%m-%d")), "hour": local.hour})


def misses(h: pd.DataFrame) -> pd.DataFrame:
    """By day: mean load and forecast in MW over the hours that have both, the log miss in %, and that of the hours 0 to 8."""
    both = h.dropna()
    g, early = both.groupby("local_day"), both[both["hour"] <= 8].groupby("local_day")
    out = g[["load", "iso"]].mean().where(g.size() >= 23)
    out["miss"] = 100 * np.log(out["load"] / out["iso"])
    morning = early[["load", "iso"]].mean().where(early.size() >= 8)
    return out.assign(morning=100 * np.log(morning["load"] / morning["iso"])).asfreq("D")


def old_weather() -> dict:
    """Daily means of NYISO's, GFS's and NAM's forecasts and of the records, and GFS by hour and station."""
    mos, truth = pd.read_parquet(HOT / "mos_old.parquet"), observed_hours(SUMMERS)
    days = pd.DatetimeIndex([d for y in SUMMERS for d in pd.date_range(f"{y}-04-22", f"{y}-08-31")])
    start = {"GFS": 6 * HOUR, "NAM": 0 * HOUR}
    by_hour = {m: hourly(mos[mos["model"] == m], {d: (d - DAY + s).tz_localize("UTC") for d in days}) for m, s in start.items()}
    w = pd.read_parquet(HOT / "nyiso_weather_old.parquet")
    kept = (w["posted"] <= w["file_date"] + 10 * HOUR) | (w["posted"].dt.year > w["file_date"].dt.year)  # the files of 2019 were packed again in 2020
    w = w[kept & (w["kind"] == "forecast") & (w["date"] == w["file_date"] + DAY)].groupby("date")[load_inputs.WX].mean()
    out = {m: daily(h).asfreq("D") for m, h in by_hour.items()}
    out["NYISO"] = pd.DataFrame({"dry": (w["tmax"] + w["tmin"]) / 2, "wet": (w["wbmax"] + w["wbmin"]) / 2}).asfreq("D")
    whole = pd.date_range(days.min(), days.max())
    return {k: v.reindex(whole) for k, v in out.items()} | {"seen": seen(truth).reindex(whole), "hours": by_hour["GFS"], "seen hours": truth}


def base_terms(m: pd.DataFrame, w: dict) -> pd.DataFrame:
    """What the simple rule and the frozen model already hold, by day."""
    gfs, own = w["GFS"], w["NYISO"]
    apart = usual(gfs - own)
    own, gfs = own.fillna(gfs - apart), gfs.fillna(own + apart)  # a missing source brings no news
    mean = m["miss"].shift(2).rolling(28, min_periods=14).mean()
    days, c = own.index, load_inputs._calendar(own.index)
    season = (days.dayofyear.to_numpy() - 197) / 45
    out = pd.DataFrame({"mean miss": mean.reindex(days), "morning": (m["morning"].shift(1) - mean).reindex(days).fillna(0)}, index=days)
    for k in KINDS:
        out[f"own {k}"], out[f"change {k}"], out[f"gap {k}"] = own[k], own[k] - own[k].shift(1), gfs[k] - own[k]
    return out.assign(saturday=(c["weekday"] == 5) * 1.0, sunday=(c["weekday"] == 6) * 1.0, holiday=c["holiday"], after=c["after_holiday"], season=season, season2=season**2)


def old_terms(w: dict) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """The terms each idea adds, and those that only the base of idea 2 gets."""
    gfs, days = w["GFS"], w["GFS"].index
    heat = warm(gfs["dry"].fillna(w["NYISO"]["dry"]))
    lift = {k: heat * v for k, v in more_models(w["seen"], gfs, {"NYISO": w["NYISO"]}, {"NAM": w["NAM"]}, pd.Timestamp("2009-06-01")).items()}
    place = stations(w["hours"]).reindex(days)
    s = disagreement(w["seen"], {k: w[k] for k in ("NYISO", "GFS", "NAM")})
    ideas = {IDEAS[0]: pd.DataFrame(lift) / 0.5, IDEAS[1]: pd.DataFrame({"week": heat * past_week(w["seen"]) / 3}),
             IDEAS[2]: unusual(place).mul(heat, axis=0), IDEAS[3]: pd.DataFrame({"s": s})}
    extra = pd.DataFrame({"warm": heat, "above": heat * (gfs["dry"].fillna(w["NYISO"]["dry"]) - 20).clip(lower=0) / 3})
    return ideas, extra


def left_out(z: pd.DataFrame, y: pd.Series, forward: bool = False) -> pd.Series:
    """Each summer forecast from the other ten, or only from the earlier ones."""
    year, out = z.index.year, pd.Series(np.nan, index=z.index)
    for now in np.unique(year):
        train = (year < now) if forward else (year != now)
        if not forward or now >= 2012:
            out[year == now] = predict(ridge(z[train].to_numpy(), y[train].to_numpy()), z[year == now].to_numpy())
    return out


def stamps(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return (days + 12 * HOUR).tz_localize(EASTERN)


def slope(miss: np.ndarray, shift: np.ndarray, days: pd.DatetimeIndex) -> list[float]:
    """Slope of the base's miss on the added shift, without intercept, with an interval from drawing weeks. 1 means the shift has the right size."""
    week = np.unique((days - pd.Timestamp("2007-01-01")).days // 7, return_inverse=True)[1]
    top, low = np.bincount(week, miss * shift), np.bincount(week, shift**2)
    if low.sum() == 0:
        return [0.0, 0.0, 0.0]
    pick = np.random.default_rng(0).integers(0, len(top), (DRAWS, len(top)))
    return [float(top.sum() / low.sum()), *map(float, np.quantile(top[pick].sum(1) / np.maximum(low[pick].sum(1), 1e-9), [0.025, 0.975]))]


def judge(m: pd.DataFrame, before: pd.Series, after: pd.Series) -> dict:
    """Mean absolute daily miss with and without the idea's terms, and the pass mark of stage 1."""
    ok = before.notna() & after.notna()
    m, a, b = m[ok], m["iso"][ok] * np.exp(after[ok] / 100), m["iso"][ok] * np.exp(before[ok] / 100)
    ea, eb, days = np.abs(m["load"] - a).to_numpy(), np.abs(m["load"] - b).to_numpy(), m.index
    early = days.year <= 2014
    cut = lambda r: float(1 - ea[r].sum() / eb[r].sum())  # noqa: E731
    out = {"days": len(m), "weeks": len(np.unique((days - pd.Timestamp("2007-01-01")).days // 7)), "cut": ls.gain(ea, eb, stamps(days)), "cut 2009 to 2014": cut(early), "cut 2015 to 2019": cut(~early),
           "cut without 2019": cut(days.year != 2019), "slope": slope((m["load"] - b).to_numpy(), (a - b).to_numpy(), days),
           "cut by summer": {str(y): cut(days.year == y) for y in np.unique(days.year)}}
    return out | {"passes": bool(out["cut"][0] >= 0.01 and out["cut 2009 to 2014"] > 0 and out["cut 2015 to 2019"] > 0 and out["slope"][1] > 0)}


def widths(e: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Most likely log standard deviation, linear in the columns of ``z``, for normal misses ``e``."""
    def loss(b):
        size = z @ b
        left = e**2 * np.exp(-2 * size)
        return (size + left / 2).sum(), z.T @ (1 - left)
    start = np.r_[np.log(e.std()), np.zeros(z.shape[1] - 1)]
    return minimize(loss, start, jac=True, method="BFGS").x


def judge_ranges(m: pd.DataFrame, before: pd.Series, above: pd.Series, s: pd.Series, draws: int = 1000) -> dict:
    """Range loss of a normal range that widens with heat, with and without the sources' disagreement."""
    s = (s - s.mean()).fillna(0)
    e, z = (m["miss"] - before).to_numpy(), np.column_stack([np.ones(len(m)), above, s])
    year, days, level = m.index.year, m.index, stats.norm.ppf(ls.LEVELS)
    q = {n: np.zeros((len(m), len(level))) for n in (2, 3)}
    for now in np.unique(year):
        t, r = year != now, year == now
        for n in q:
            size = np.exp(z[r][:, :n] @ widths(e[t], z[t][:, :n]))
            q[n][r] = m["iso"].to_numpy()[r, None] * np.exp((before.to_numpy()[r, None] + size[:, None] * level) / 100)
    y = m["load"].to_numpy()
    new, old = ls.pinball(y, q[3]), ls.pinball(y, q[2])
    week = np.unique((days - pd.Timestamp("2007-01-01")).days // 7, return_inverse=True)[1]
    rows, rng = [np.flatnonzero(week == w) for w in range(week.max() + 1)], np.random.default_rng(0)
    each = [widths(e[r], z[r])[2] for r in (np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))]) for _ in range(draws))]
    g, cut = [float(widths(e, z)[2]), *map(float, np.quantile(each, [0.025, 0.975]))], ls.gain(new, old, stamps(days))
    early = year <= 2014
    return {"days": len(m), "g": g, "cut": cut, "cut 2009 to 2014": float(1 - new[early].sum() / old[early].sum()), "cut 2015 to 2019": float(1 - new[~early].sum() / old[~early].sum()),
            "inside 90%": [float(np.mean((y >= q[n][:, 0]) & (y <= q[n][:, -1]))) for n in (2, 3)], "passes": bool(g[1] > 0 and cut[0] >= 0)}


def table(w: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, pd.DataFrame], pd.DataFrame]:
    """The summer days with everything: load and miss, base terms, the ideas' terms, idea 2's extra base."""
    m = misses(old_load())
    base = base_terms(m, w)
    ideas, extra = old_terms(w)
    m = m.reindex(base.index)
    ok = m["miss"].notna() & base.notna().all(axis=1) & m.index.month.isin([6, 7, 8])
    return m[ok], base[ok], {k: v[ok] for k, v in ideas.items()}, extra[ok]


def all_ideas(m, base, ideas, extra, forward: bool = False, draws: int = 1000) -> dict:
    out = {}
    plain = left_out(base, m["miss"], forward)
    for name in IDEAS[:3]:
        z = base.join(extra) if name == IDEAS[1] else base
        before = plain if z is base else left_out(z, m["miss"], forward)
        out[name] = judge(m, before, left_out(z.join(ideas[name].fillna(0)), m["miss"], forward))
    if not forward:
        out[IDEAS[3]] = judge_ranges(m, plain, extra["above"], ideas[IDEAS[3]]["s"], draws)
    return out


def rotated(ideas: dict[str, pd.DataFrame], days: pd.DatetimeIndex, by: int, whole: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """The ideas' terms of the same calendar day in another summer: true in every way but for belonging to other days."""
    first = SUMMERS[0]
    other = pd.DatetimeIndex([d.replace(year=first + (d.year - first + by) % len(SUMMERS)) for d in days])
    return {k: whole[k].reindex(other).set_axis(days) for k in ideas}


def _rotation(job) -> dict[str, bool]:
    m, base, ideas, extra, whole, by = job
    return {k: v["passes"] for k, v in all_ideas(m, base, rotated(ideas, m.index, by, whole), extra, draws=200).items()}


def record(name: str, result: dict) -> None:
    before = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    OUT.write_text(json.dumps(before | {name: result}, indent=1) + "\n", encoding="utf-8", newline="\n")


def old() -> None:
    w = old_weather()
    m, base, ideas, extra = table(w)
    whole = old_terms(w)[0]
    out = all_ideas(m, base, ideas, extra)
    share = {k: float(v.notna().all(axis=1).mean()) for k, v in ideas.items()}
    plain = m["iso"] * np.exp(left_out(base, m["miss"]) / 100)
    out["base"] = {"days": len(m), "cut by the base against NYISO's forecast": ls.gain(np.abs(m["load"] - plain).to_numpy(), np.abs(m["load"] - m["iso"]).to_numpy(), stamps(m.index)),
                   "share of days with the idea's terms": share}
    out["forward, 2012 to 2019"] = {k: {n: v[n] for n in ("days", "cut", "slope")} for k, v in all_ideas(m, base, ideas, extra, forward=True).items()}
    with ProcessPoolExecutor(4) as pool:
        turns = list(pool.map(_rotation, [(m, base, ideas, extra, whole, k) for k in range(1, len(SUMMERS))]))
    out["passes with the terms of another summer, of 10"] = {k: sum(t[k] for t in turns) for k in IDEAS}
    record("old summers", out)
    print(json.dumps(out, indent=1))


# --- recent years -------------------------------------------------------------


def recent_sources(x: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Daily means of the six forecasts that were out by 10:00 the day before, and of the records, April 2023 to November 2026."""
    first = x.groupby("local_day").first()
    truth, days = observed_hours(range(2023, 2027)), first.index
    mos = pd.read_parquet(HOT / "mos_new.parquet")
    out = {"NBM": pd.DataFrame({"dry": x["temp"].groupby(x["local_day"]).mean(), "wet": x["wet"].groupby(x["local_day"]).mean()}),
           "NYISO": pd.DataFrame({"dry": (first["nyiso_tmax"] + first["nyiso_tmin"]) / 2, "wet": (first["nyiso_wbmax"] + first["nyiso_wbmin"]) / 2}),
           "GFS": daily(hourly(mos[mos["model"] == "GFS"], {d: (d - DAY + 6 * HOUR).tz_localize("UTC") for d in days}))}
    for name in ("gefs", "hrrr"):
        t = pd.read_parquet(HOT / f"{name}.parquet")
        t = t[t["available_at"] <= weather.decision_time(pd.DatetimeIndex(t["local_day"]))]
        out[name.upper()] = daily(hourly(t, dict(t.groupby("local_day")["run_time"].first())))
    e = pd.read_parquet(bronze.SILVER / "weather_forecast.parquet", filters=[("source", "==", "ecmwf_ifs")])
    e = e[~(e["available_at"] > weather.decision_time(pd.DatetimeIndex(e["local_day"])))]  # runs made afterwards have no time
    out["ECMWF"] = pd.DataFrame({"dry": e["temperature_2m"], "wet": load_inputs.wet_bulb(e["temperature_2m"], e["dew_point_2m"])}).groupby(e["local_day"]).mean()
    whole = pd.date_range(days.min(), days.max())
    return {k: v.reindex(whole) for k, v in out.items()}, seen(truth).reindex(whole)


def scaled(base: pd.DataFrame, by: np.ndarray) -> np.ndarray:
    q = base.to_numpy()
    middle = q[:, [ls.MIDDLE]]
    return middle + (q - middle) * by[:, None]


def strength(base: pd.DataFrame, y: np.ndarray, z: np.ndarray, weight: np.ndarray | None = None) -> float:
    """The g between -1 and 1 that gives the lowest range loss."""
    loss = lambda g: float(np.average(ls.pinball(y, scaled(base, np.exp(g * z))), weights=weight))  # noqa: E731
    return float(minimize_scalar(loss, bounds=(-1, 1), method="bounded", options={"xatol": 1e-3}).x)


def warned(base: pd.DataFrame, x: pd.DataFrame, s: pd.Series, heat: pd.Series) -> tuple[pd.DataFrame, dict[str, float]]:
    """The frozen ranges scaled by exp(g (s - mean s) warm), with g and the mean from days that ended two days before the month."""
    day, out, used = x["local_day"], base.copy(), {}
    level, weight = day.map(s), day.map(heat).fillna(0)
    for m in pd.period_range(f"{four_ideas.SCORED[0]}-01", day.max(), freq="M"):
        past, now = ls.usable(x) & (day < m.start_time - 2 * DAY) & (weight > 0) & level.notna(), day.dt.to_period("M") == m
        mean = s[(s.index < m.start_time - 2 * DAY) & (heat.reindex(s.index) > 0)].mean()
        used[str(m)] = strength(base[past], x.loc[past, "load"].to_numpy(), ((level - mean) * weight)[past].to_numpy())
        out[now] = scaled(base[now], np.exp(used[str(m)] * ((level - mean) * weight)[now].fillna(0).to_numpy()))
    return out, used


def summer_rows(x: pd.DataFrame, s: pd.Series, heat: pd.Series) -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
    """The scored hours of both summers with their warning and their week."""
    day = x["local_day"]
    rows = x.index[ls.usable(x) & day.dt.year.isin(four_ideas.SCORED) & day.dt.month.isin([6, 7, 8]) & day.map(s).notna()]
    return rows, ((day.map(s) - s[heat > 0].mean()) * day.map(heat))[rows].to_numpy(), day[rows].dt.to_period("W-SUN").factorize()[0]


def recent() -> None:
    base, x, history = four_ideas.load()
    sources, truth = recent_sources(history)
    s, heat = disagreement(truth, sources), warm(sources["NBM"]["dry"])
    new, used = warned(base, x, s, heat)
    r = four_ideas.compare(new, base, x)
    cut = lambda k: r[k]["range loss"]  # noqa: E731
    r["passes"] = bool(cut("summer")[1] > 0 and cut("summer 2025")[0] > 0 and cut("summer 2026")[0] > 0 and cut("other months")[0] >= -0.003)
    rows, z, week = summer_rows(x, s, heat)
    y, rng = x.loc[rows, "load"].to_numpy(), np.random.default_rng(0)
    each = [strength(base.loc[rows], y, z, np.bincount(rng.integers(0, week.max() + 1, week.max() + 1), minlength=week.max() + 1)[week] + 1e-12) for _ in range(500)]
    r["g over both summers"] = [strength(base.loc[rows], y, z), *map(float, np.quantile(each, [0.025, 0.975]))]
    r["g used"], r["share of summer days with all six forecasts"] = used, float(s[s.index.year.isin(four_ideas.SCORED) & s.index.month.isin([6, 7, 8])].notna().mean())
    r["ten cases"] = all_cases.table(new, base, x)
    record("recent years", {IDEAS[3]: r})
    print(json.dumps(r, indent=1))


# --- in hindsight -------------------------------------------------------------


def weighted_cut(new: pd.Series, before: pd.Series, weight: pd.Series, half: pd.Timestamp) -> dict:
    """Share by which one forecast of the weather cuts the weighted squared error of another, with an interval from drawing weeks."""
    ok = new.notna() & before.notna() & (weight > 0)
    a, b, days = (new[ok] ** 2 * weight[ok]).to_numpy(), (before[ok] ** 2 * weight[ok]).to_numpy(), new.index[ok]
    early = days <= half
    part = lambda r: float(1 - a[r].sum() / b[r].sum())  # noqa: E731
    return {"days": int(ok.sum()), "cut": ls.gain(a, b, stamps(days)), "first half": part(early), "second half": part(~early), "error before": float(np.sqrt(b.sum() / weight[ok].sum()))}


def more_from_known(truth: pd.DataFrame, anchor: pd.DataFrame, held: dict, kind: str) -> dict[str, pd.Series]:
    """What a better blend could still take from the sources the forecast holds: the anchor's errors of D-2 and D-3, its level and change,
    and the other bulb. ``blend`` uses each series less the anchor."""
    a, other = anchor[kind], KINDS[1 - KINDS.index(kind)]
    return {"D-2": a + (truth[kind] - a).shift(2), "D-3": a + (truth[kind] - a).shift(3), "level": a + unusual(a), "change": a + (a - a.shift(1)), "other bulb": a + unusual(anchor[other]),
            **{f"{n} other bulb": a + unusual(s[other] - anchor[other]) for n, s in held.items()}}


def weather_gain(truth: pd.DataFrame, anchor: pd.DataFrame, held: dict, new: dict, first: pd.Timestamp, days: pd.DatetimeIndex, half: pd.Timestamp, best: bool = False) -> dict:
    """The blend of all sources against the blend of those the forecast holds: squared error of the mean of dry and wet bulb. No load.
    With ``best``, both blends also hold ``more_from_known``."""
    def error(sources: dict) -> pd.Series:
        each = {k: {n: s[k] for n, s in sources.items()} | (more_from_known(truth, anchor, held, k) if best else {}) for k in KINDS}
        return sum(unusual(truth[k] - anchor[k]) - blend(truth[k], anchor[k], each[k], first) for k in KINDS) / 2
    return weighted_cut(error(held | new).reindex(days), error(held).reindex(days), warm(anchor["dry"]).fillna(0).reindex(days), half)


def explained(left: pd.Series, z: pd.DataFrame) -> float:
    """Share of the squared misses that goes with ``z``, each summer judged by the others."""
    ok = left.notna() & z.notna().all(axis=1)
    return float(1 - ((left - left_out(z[ok], left[ok])) ** 2)[ok].sum() / (left[ok] ** 2).sum())


def per_degree(y: pd.Series, z: pd.DataFrame, held: np.ndarray, draws: int = 1000) -> dict[str, list[float]]:
    """Coefficient of each column of ``z`` beside the columns of ``held``, by least squares, with intervals from drawing weeks."""
    week = np.unique((y.index - pd.Timestamp("2007-01-01")).days // 7, return_inverse=True)[1]
    rows, rng, a, v = [np.flatnonzero(week == w) for w in range(week.max() + 1)], np.random.default_rng(0), np.c_[z.to_numpy(), held], y.to_numpy()
    fit = lambda r: np.linalg.lstsq(a[r], v[r], rcond=None)[0][: z.shape[1]]  # noqa: E731
    each = [fit(np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))])) for _ in range(draws)]
    whole, each = fit(np.arange(len(v))), np.array(each)
    out = {c: [float(whole[i]), *map(float, np.quantile(each[:, i], [0.025, 0.975]))] for i, c in enumerate(z.columns)}
    return out | {f"{b} less {a}": [float(whole[j] - whole[i]), *map(float, np.quantile(each[:, j] - each[:, i], [0.025, 0.975]))] for (i, a), (j, b) in [tuple(enumerate(z.columns))[:2]]}


def foreseeable(m: pd.DataFrame, base: pd.DataFrame, w: dict) -> dict:
    """Split the error of the first blend into what NAM foresaw and the rest, both as mean of dry and wet bulb in degrees C, and see what
    the load, NYISO's own load forecast and its miss (all in %) do with each, beside the same controls. Only the difference in NYISO's forecast could
    say that the operator knew the news: the load cannot know who foresaw what."""
    first, held = pd.Timestamp("2009-06-01"), {"NYISO": w["NYISO"]}
    known = pd.DataFrame({k: blend(w["seen"][k], w["GFS"][k], {"NYISO": w["NYISO"][k]}, first) for k in KINDS})
    error = pd.DataFrame({k: unusual(w["seen"][k] - w["GFS"][k]) - known[k] for k in KINDS}).reindex(m.index).mean(axis=1, skipna=False)
    told = more_models(w["seen"], w["GFS"], held, {"NAM": w["NAM"]}, first).reindex(m.index).mean(axis=1)
    ok = error.notna()
    z = pd.DataFrame({"foreseen by NAM": told, "not foreseen": error - told})[ok]
    unit = lambda t: ((t - t.mean()) / t.std()).fillna(0)[ok].to_numpy()  # noqa: E731
    years = pd.get_dummies(m.index[ok].year).to_numpy(float)
    bends = [unit((s[k] - s[k].mean()) ** 2) for s in (w["GFS"].reindex(m.index), w["NYISO"].reindex(m.index)) for k in KINDS]
    level = np.c_[years, unit(base), np.column_stack(bends)]
    each = {"load": 100 * np.log(m["load"]), "NYISO's load forecast": 100 * np.log(m["iso"]), "miss": m["miss"]}
    return {"spread of the part foreseen, C": float(z["foreseen by NAM"].std()), "spread of the rest, C": float(z["not foreseen"].std())} | {f"{k}, % per C": per_degree(v[ok], z, level) for k, v in each.items()}


def without_a_week(base: pd.DataFrame, y: np.ndarray, z: np.ndarray, week: np.ndarray) -> list[float]:
    """The strength g with an interval from leaving out one week at a time, for a period of few weeks."""
    n = week.max() + 1
    each = np.array([strength(base[week != w], y[week != w], z[week != w]) for w in range(n)])
    g, wide = strength(base, y, z), stats.t.ppf(0.975, n - 1) * np.sqrt((n - 1) / n * ((each - each.mean()) ** 2).sum())
    return [g, g - wide, g + wide]


def after() -> None:
    w = old_weather()
    m, base, ideas, extra = table(w)
    left, days = m["miss"] - left_out(base, m["miss"]), m.index
    ports, park, newark = (seen(w["seen hours"], s) for s in (["KLGA", "KJFK"], ["KNYC"], [NEWARK]))
    error = lambda t: unusual(t - w["NYISO"]).reindex(days)  # noqa: E731
    first = error(ports).add_prefix("ports ")
    old_out = {"share of the squared daily miss that goes with the errors of NYISO's weather at LaGuardia and Kennedy": explained(left, first),
               "with Central Park as well": explained(left, first.join(error(park).add_prefix("park "))),
               "with Newark as well": explained(left, first.join(error(newark).add_prefix("newark "))),
               "with both": explained(left, first.join(error(park).add_prefix("park ")).join(error(newark).add_prefix("newark "))),
               "weather, NAM added to GFS and NYISO": weather_gain(w["seen"], w["GFS"], {"NYISO": w["NYISO"]}, {"NAM": w["NAM"]}, pd.Timestamp("2009-06-01"), days, pd.Timestamp("2014-12-31"))}
    old_out["the same beside the best blend of the known sources"] = weather_gain(w["seen"], w["GFS"], {"NYISO": w["NYISO"]}, {"NAM": w["NAM"]}, pd.Timestamp("2009-06-01"), days, pd.Timestamp("2014-12-31"), best=True)
    old_out["what the extra model foresaw"] = foreseeable(m, base, w)
    s, year, e = (ideas[IDEAS[3]]["s"] - ideas[IDEAS[3]]["s"].mean()).fillna(0), days.year, left.to_numpy()
    z = np.c_[np.ones(len(m)), extra["above"], s]
    old_out["idea 4"] = {"g without 2019": float(widths(e[year != 2019], z[year != 2019])[2]),
                         "g with the season and a level for every summer in the width": float(widths(e, np.c_[z, base[["season", "season2"]], pd.get_dummies(year).to_numpy(float)[:, 1:]])[2])}
    frozen, x, history = four_ideas.load()
    sources, truth = recent_sources(history)
    held, scored = {"NYISO": sources["NYISO"]}, truth.index[truth.index.month.isin(range(4, 11)) & (truth.index.year >= 2024)]
    trial = lambda names, d, best=False: weather_gain(truth, sources["NBM"], held, {n: sources[n] for n in names}, pd.Timestamp("2024-04-01"), d, pd.Timestamp("2025-07-15"), best)  # noqa: E731
    free = ("GFS", "GEFS", "HRRR")
    new_out = {"without ECMWF: GFS, GEFS and HRRR": trial(free, scored)} | {f"{n} alone": trial((n,), scored) for n in free}
    late = scored[scored.year >= 2025]
    new_out |= {"2025 and 2026: ECMWF alone": trial(("ECMWF",), late), "2025 and 2026: all four": trial((*free, "ECMWF"), late), "2025 and 2026: without ECMWF": trial(free, late)}
    new_out |= {"GFS, GEFS and HRRR beside the best blend of the known sources": trial(free, scored, True), "2025 and 2026: all four beside the best blend of the known sources": trial((*free, "ECMWF"), late, True)}
    rows, z, week = summer_rows(x, disagreement(truth, sources), warm(sources["NBM"]["dry"]))
    new_out["idea 4: g over both summers, leaving out one week at a time"] = without_a_week(frozen.loc[rows], x.loc[rows, "load"].to_numpy(), z, week)
    record("in hindsight", {"old summers": old_out, "recent years": new_out})
    print(json.dumps({"old": old_out, "new": new_out}, indent=1))


if __name__ == "__main__":
    {"old": old, "recent": recent, "after": after}[sys.argv[1]]()
