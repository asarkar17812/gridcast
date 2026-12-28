"""Do the days around a holiday, when people host and stay in, change the city's electricity use, above all in storms and heat?

    python scripts/holiday_windows.py download      weather measured in Central Park, and the bulletins of 2023 to 2026, into data/research
    python scripts/holiday_windows.py count         how many window days there are, and how many of them were wet, snowy or hot
    python scripts/holiday_windows.py measure       electricity use on window days, by themselves and with rain, snow and heat
    python scripts/holiday_windows.py fit FIRST LAST [ways]    the model's parts with each way of marking windows, month by month
    python scripts/holiday_windows.py develop       the ways on 2011 to 2019, where they were chosen
    python scripts/holiday_windows.py judge         once: on 2003 to 2008 and 2010, by the rule in docs/holiday_windows.md
    python scripts/holiday_windows.py recent        the same on 2025 to November 2026, years already seen

Needs the downloads and inputs of each_holiday.py, old_years.py and first_years.py. Results go to data/audit/holiday_windows.json: shares and
errors, none of NYISO's values. The plan and the results are in docs/holiday_windows.md.
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import each_holiday as eh  # noqa: E402  (first: it keeps the number of threads down)
import first_years as fy  # noqa: E402
import holiday_check as old  # noqa: E402
import numpy as np  # noqa: E402
import old_years  # noqa: E402
import older_years as oy  # noqa: E402
import pandas as pd  # noqa: E402
import structure  # noqa: E402
from gridcast import holiday_kinds as hk  # noqa: E402
from gridcast import holiday_windows as hw  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, weather  # noqa: E402
from gridcast.load_models import weather as weather_part  # noqa: E402

DAY = pd.Timedelta(days=1)
AUDIT = bronze.ROOT / "data" / "audit" / "holiday_windows.json"
HOME = bronze.ROOT / "data" / "research" / "holiday_windows"
PARK = "https://www.ncei.noaa.gov/access/services/data/v1"
SPANS = (("2001-06-21", "2019-12-31"), ("2023-01-01", "2026-11-30"))  # nothing of the closed years 2021 and 2022
RUNS = (2023, 2024, 2025, 2026)
SITES = ("LGA", "JFK")  # the two stations that have bulletins in every year
INCHES = {0: 0.0, 1: 0.05, 2: 0.17, 3: 0.37, 4: 0.75, 5: 1.25}  # middle of each class of rain or melted snow in six hours
DEVELOPED, SEEN = [("2011-01", "2019-12")], [("2025-01", "2026-11")]
HELD_BACK, JUDGED = [("2003-01", "2008-12"), ("2010-01", "2010-12")], "2003 to 2008 and 2010, judged once"
LEAST, BOUNDARY, HARM = 0.02, 2.24, 0.002  # the rule of docs/holiday_windows.md
MARK = ("one window", "each window")  # the better of these on 2011 to 2019 answers the first question
FULL = "storms and windows"  # and this one the second


def kept() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}


def record(name: str, result: dict) -> None:
    AUDIT.write_text(json.dumps(kept() | {name: result}, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


# --- weather --------------------------------------------------------------------------------------------------------------------


def download() -> None:
    def bulletin(job: tuple[str, int]) -> None:
        site, year = job
        if not bronze.latest("mos", f"GFS/{site}/{year}"):
            query = {"station": oy.STATIONS[site], "model": "GFS", "sts": f"{year}-01-01T00:00Z", "ets": f"{year + 1}-01-01T00:00Z", "format": "csv"}
            bronze.store("mos", f"GFS/{site}/{year}", ".csv", bronze.get(f"{weather.IEM}/mos.py", query))

    with old.apart():
        for first, last in SPANS:
            if not bronze.latest("noaa", f"central_park/{first}"):
                query = {"dataset": "daily-summaries", "stations": "USW00094728", "startDate": first, "endDate": last, "dataTypes": "PRCP,SNOW,TMAX,TMIN", "format": "csv", "units": "standard"}
                bronze.store("noaa", f"central_park/{first}", ".csv", bronze.get(PARK, query))
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(bulletin, [(s, y) for s in SITES for y in RUNS]))


@lru_cache
def park() -> pd.DataFrame:
    """Rain and snow in inches and the day's highest temperature in degrees Fahrenheit, as measured in Central Park."""
    with old.apart():
        rows = [bronze.latest("noaa", f"central_park/{first}") for first, _ in SPANS]
    d = pd.concat([pd.read_csv(bronze.ROOT / r["path"], parse_dates=["DATE"]) for r in rows]).set_index("DATE").sort_index()
    snowy = d["SNOW"] >= 1
    return pd.DataFrame({"rain": d["PRCP"].where(~snowy, 0.0), "snow": d["SNOW"], "high": d["TMAX"], "an inch of rain": (d["PRCP"] >= 1) & ~snowy, "an inch of snow": snowy,
                         "two inches of rain": (d["PRCP"] >= 2) & ~snowy, "six inches of snow": d["SNOW"] >= 6, "90 degrees": d["TMAX"] >= 90, "95 degrees": d["TMAX"] >= 95})


def expected(site: str, eras: tuple[str, ...]) -> pd.DataFrame:
    """Rain and melted snow of each day in inches, by the bulletin of 00 UTC on the day before: known by six in the morning."""
    paths = []
    if "first" in eras or "recent" in eras:
        years = [y for era, span in (("first", range(2001, 2009)), ("recent", RUNS)) if era in eras for y in span]
        with old.apart():
            paths += [bronze.ROOT / r["path"] for r in bronze.read_manifest("mos") if r["key"].startswith(f"GFS/{site}/") and int(r["key"][-4:]) in years]
    if "old" in eras:
        with old_years.apart():
            paths += [bronze.ROOT / r["path"] for r in bronze.read_manifest("iem") if r["key"].startswith(f"mos/K{site}/")]
    raw = pd.concat([pd.read_csv(p, usecols=["runtime", "ftime", "q06", "typ"], low_memory=False) for p in paths], ignore_index=True)
    raw["run"], raw["time"] = pd.to_datetime(raw["runtime"]), pd.to_datetime(raw["ftime"])
    raw = raw[raw["run"].dt.hour == 0].drop_duplicates(["run", "time"])
    raw["lead"] = (raw["time"] - raw["run"]) / pd.Timedelta(hours=1)
    raw = raw[(raw["lead"] > 30) & (raw["lead"] <= 54)]  # four periods of six hours, together 01:00 to 01:00 in winter and 02:00 to 02:00 in summer
    g = raw.assign(period=np.ceil(raw["lead"] / 6), white=raw["typ"].str.strip().eq("S")).groupby(["run", "period"])
    each = pd.DataFrame({"water": g["q06"].max().map(INCHES).fillna(0.0), "white": g["white"].mean()})
    daily = pd.DataFrame({"rain": each["water"] * (1 - each["white"]), "snow": each["water"] * each["white"]}).groupby("run").sum()
    return daily.set_axis(daily.index + DAY)


@lru_cache
def storms(era: str) -> pd.DataFrame:
    path = HOME / f"storms_{era}.parquet"
    if not path.exists():
        HOME.mkdir(parents=True, exist_ok=True)
        (sum(expected(s, (era,)) for s in SITES) / len(SITES)).dropna().to_parquet(path)
    return pd.read_parquet(path)


def count() -> None:
    d = park()
    d = d[(d.index >= "2003-01-01")]
    w, kinds_of = hw.windows(d.index), ["an inch of rain", "two inches of rain", "an inch of snow", "six inches of snow", "90 degrees", "95 degrees"]
    out = {}
    for name, m in {**{k: w.eq(k) for k in hw.WINDOWS}, "all windows": w.ne(""), "other days": w.eq("")}.items():
        out[name] = {"days": int(m.sum()), "not marked in the frozen calendar": int((m & ~hw.marked(d.index)).sum())} | {k: int((m & d[k]).sum()) for k in kinds_of}
    record("days of 2003 to 2019 and 2023 to November 2026", out)
    print(pd.DataFrame(out).T.to_string())


# --- electricity use ------------------------------------------------------------------------------------------------------------

BLOCKS = {"whole day": range(24), **eh.BLOCKS}
SHOWN = 5  # an effect seen in fewer separate windows than this gets no interval


def regress(r: pd.DataFrame, y: pd.DataFrame, extra: pd.DataFrame) -> pd.DataFrame:
    """Coefficients of ``extra`` on daily means of ``y`` (percent), next to weather, weekday, season, month and every named day. Errors are clustered by week."""
    z = hk.surroundings(r)
    month = pd.Series(r.index.strftime("%Y-%m"), index=r.index)
    z = z[[c for c in z if not c[:4].isdigit()]].join(pd.get_dummies(hk.kinds(r.index), dtype=float).drop(columns="", errors="ignore")).join(extra)
    ok = y.notna().all(axis=1) & z.notna().all(axis=1) & ~hk.unknown(r.index)
    z, y, month = z[ok], y[ok], month[ok]
    z, y = z - z.groupby(month).transform("mean"), y - y.groupby(month).transform("mean")
    z = z.loc[:, z.std() > 1e-9]
    a = z.to_numpy() / z.std().to_numpy()
    inverse = np.linalg.pinv(a.T @ a)
    b = inverse @ a.T @ y.to_numpy()
    left = y.to_numpy() - a @ b
    week = np.unique((r.index[ok] - pd.Timestamp("2001-01-01")).days // 7, return_inverse=True)[1]
    out = {}
    for j, c in enumerate(y.columns):
        s = np.zeros((week.max() + 1, a.shape[1]))
        np.add.at(s, week, a * left[:, [j]])
        out[c] = pd.DataFrame({"effect": b[:, j], "error": np.sqrt(np.diag(inverse @ (s.T @ s) @ inverse) * len(s) / (len(s) - 1))}, index=z.columns).div(z.std(), axis=0)
    result = pd.concat(out, axis=1)
    hot = park()["95 degrees"].reindex(y.index).eq(True).to_numpy()  # how far a single day usually lies from what the regression expects
    result.attrs["spread"] = {"any day": dict(zip(y.columns, left.std(axis=0))), "95 degrees or more": dict(zip(y.columns, left[hot].std(axis=0)))}
    return result


def described(days: pd.DatetimeIndex, temp: pd.Series) -> pd.DataFrame:
    """What is asked of the days: the unmarked window days, storms in general, and heat, rain and snow inside a window."""
    name, new, d = hw.windows(days), ~hw.marked(days), park().reindex(days)
    weekend, z = days.dayofweek >= 5, {}
    for w in hw.WINDOWS:
        z[f"{w}, Monday to Friday"], z[f"{w}, weekend"] = name.eq(w) & new & ~weekend, name.eq(w) & new & weekend
    for storm in ("an inch of rain", "an inch of snow"):
        z[storm] = d[storm].eq(True)
        z[f"{storm}, more on weekends and holidays"] = d[storm].eq(True) & (weekend | hk.kinds(days).isin(hk.BIG))
        z[f"{storm}, more in a window"] = d[storm].eq(True) & name.ne("")
    z = pd.DataFrame(z, index=days).astype(float)
    summer, above = name.isin(hw.SUMMER), np.maximum(temp - 18, 0.0)
    z["each degree above 18, more in a summer window"] = above * summer
    return z


def blocks(r: pd.DataFrame, against: str | None = None) -> pd.DataFrame:
    load = np.log(r[[f"load {h}" for h in range(24)]].set_axis(range(24), axis=1))
    y = load if against is None else load - np.log(r[[f"{against} {h}" for h in range(24)]].set_axis(range(24), axis=1))
    return pd.DataFrame({b: 100 * y[list(h)].mean(axis=1, skipna=False) for b, h in BLOCKS.items()})


def table(r: pd.DataFrame, against: str | None = None) -> dict:
    extra = described(r.index, r["temp"])
    result = regress(r, blocks(r, against), extra)
    name = hw.windows(r.index)
    out = {}
    for c in extra:
        if c not in result.index:
            continue
        on = extra[c] != 0
        apart = len({(w, d.year + (d.month == 1)) for d, w in name[on].items()}) if (name[on] != "").all() else int(on.sum())
        half = 1.96
        out[c] = {"days": int(on.sum()), "separate windows" if (name[on] != "").all() else "separate days": apart}
        for b in BLOCKS:
            e, s = result.loc[c, (b, "effect")], result.loc[c, (b, "error")]
            out[c][f"{b}, %"] = [float(e), float(e - half * s), float(e + half * s)] if apart >= SHOWN else [float(e)]
    return out


def single_days(r: pd.DataFrame) -> dict:
    """Every window day with a great storm or 95 degrees: load against an ordinary day of that kind, month and weather."""
    load, d = blocks(r), park().reindex(r.index)
    extra = described(r.index, r["temp"])
    extra = extra[[c for c in extra if "in a" not in c]]
    great = (hw.windows(r.index) != "") & (d["six inches of snow"].eq(True) | d["two inches of rain"].eq(True) | d["95 degrees"].eq(True))
    out = {f"usual spread of a single day, {k}": {f"{b}, %": v for b, v in s.items()} for k, s in regress(r, load, extra).attrs["spread"].items()}
    for day in r.index[great]:  # each day by itself, as one more column
        alone = pd.Series((r.index == day).astype(float), r.index, name="this day")
        e = regress(r, load, extra.join(alone))
        if "this day" in e.index:
            out[f"{day:%d %b %Y}"] = {"window": hw.windows(pd.DatetimeIndex([day])).iloc[0], "rain, inches": float(d["rain"][day]), "snow, inches": float(d["snow"][day]), "high, F": float(d["high"][day])} | {
                f"{b}, %": float(e.loc["this day", (b, "effect")]) for b in BLOCKS}
    return out


def measure() -> None:
    r = eh.known_before(pd.Timestamp("2026-12-03"))
    out = {"load, 2005 to 2019 and 2023 to November 2026": table(r), "load, 2005 to 2019": table(r[:"2019"]), "load, 2023 to November 2026": table(r["2023":]),
           "load against NYISO's forecast, both periods": table(r, "iso"), "single days": single_days(r)}
    record("electricity use on window days", out)
    for name, t in out.items():
        print(f"\n{name}")
        for k, v in t.items():
            cells = [f"{v[f'{b}, %'][0]:6.1f} ({v[f'{b}, %'][1]:5.1f} to {v[f'{b}, %'][2]:5.1f})" if isinstance(v[f"{b}, %"], list) and len(v[f"{b}, %"]) == 3 else f"{np.ravel(v[f'{b}, %'])[0]:6.1f}                 " for b in BLOCKS]
            print(f"  {k:52s}{v.get('days', ''):>5}", *cells)


# --- the model's parts ----------------------------------------------------------------------------------------------------------

FITS = HOME / "fits"


def world(month: pd.Period) -> tuple[pd.DataFrame, pd.Series, pd.Series, str]:
    """The inputs a month's model is made from, its training hours and its own hours: three years of memory before 2009 as in first_years.py, four later as in each_holiday.py."""
    if month.year <= 2008:
        x = _first()
        train = oy.whole(x) & ls.usable(x) & (x["local_day"] >= month.start_time - oy.MEMORY)
        era = "first"
    else:
        era = "old" if month.year < 2021 else "recent"
        x = eh.inputs(era)
        train = ls.usable(x) & (x["local_day"] >= month.start_time - pd.DateOffset(years=eh.YEARS))
    now = (x["local_day"] >= month.start_time) & (x["local_day"] <= month.end_time)
    return x, train & (x["local_day"] < month.start_time - 2 * DAY), now & (oy.whole(x) if era == "first" else True), era


@lru_cache
def _first() -> pd.DataFrame:
    x = fy.inputs()
    return x[x["local_day"] >= "2001-07-20"]  # the first month has no 28-day history


def file_of(job: tuple[str, str, str]) -> Path:
    return FITS / ("_".join(job).replace(" ", "-") + ".parquet")


def one_month(job: tuple[str, str, str]) -> None:
    part, way, name = job
    if file_of(job).exists():
        return
    weather_part.fit_scale = structure.quick_scale
    x, train, now, era = world(pd.Period(name, "M"))
    z = x.drop(columns="load")
    call = (z[train].copy(), x.loc[train, "load"].copy(), z[now].copy())
    if way == "frozen" or part == "boosted trees":
        q = eh.PARTS[part](*call)
    else:
        with hk.own_columns(lambda v: hw.columns(v, way, storms(era))):
            q = eh.PARTS[part](*call)
    pd.DataFrame(q, index=x.index[now], columns=[str(v) for v in ls.LEVELS]).to_parquet(file_of(job))


def fit(first: str, last: str, ways: str = ",".join(("frozen", *hw.WAYS))) -> None:
    FITS.mkdir(parents=True, exist_ok=True)
    months = pd.period_range(first, last, freq="M")
    for era in {"first" if m.year <= 2008 else "old" if m.year < 2021 else "recent" for m in months}:
        storms(era)
    jobs = [(p, w, str(m)) for m in months for w in ways.split(",") for p in eh.PARTS if p != "boosted trees" or w == "frozen"]
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(one_month, sorted(jobs, key=lambda j: j[0] != "boosted trees")))


def forecast(way: str, spans: list[tuple[str, str]]) -> dict[str, pd.DataFrame]:
    months = [str(m) for a, b in spans for m in pd.period_range(a, b, freq="M")]
    parts = {p: pd.concat([pd.read_parquet(file_of((p, "frozen" if p == "boosted trees" else way, m))) for m in months]).set_axis(ls.LEVELS, axis=1) for p in eh.PARTS}
    return {"average": sum(parts.values()) / len(parts), "linear part": parts["linear"], "weather-driven part": parts["weather-driven"]}


def cases(x: pd.DataFrame) -> dict[str, np.ndarray]:
    day = x["local_day"]
    days = pd.DatetimeIndex(day.unique())
    of = lambda daily: day.map(pd.Series(np.asarray(daily), days)).to_numpy()  # noqa: E731
    name, d = hw.windows(days), park().reindex(days)
    inside, off = name.ne(""), hw.marked(days)
    bad = d["an inch of rain"].eq(True) | d["an inch of snow"].eq(True)
    hot = d["90 degrees"].eq(True)
    out = {"window days": of(inside), "of these, not marked in the frozen calendar": of(inside & ~off), "other days": of(~inside), "all days": of(inside | True),
           "window days with an inch of rain or snow": of(inside & bad), "window days with 90 degrees or more": of(inside & hot),
           "other days with an inch of rain or snow": of(~inside & bad), "other days with 90 degrees or more": of(~inside & hot)}
    out |= {f"window of {w}": of(name.eq(w)) for w in hw.WINDOWS}
    return out | {f"window days, {y}": of(inside & (days.year == y)) for y in sorted(set(days.year))}


def scored(spans: list[tuple[str, str]], ways: tuple[str, ...]) -> dict:
    x = pd.concat([{"first": _first, "old": lambda: eh.inputs("old"), "recent": lambda: eh.inputs("recent")}[era]().loc[lambda t: (t["local_day"] >= a) & (t["local_day"] <= pd.Period(b, "M").end_time)]
                   for a, b in spans for era in ["first" if int(a[:4]) <= 2008 else "old" if int(a[:4]) < 2021 else "recent"]])
    frozen = forecast("frozen", spans)
    return {way: {k: eh.compare(x, q, frozen[k], cases) for k, q in forecast(way, spans).items()} for way in ways}


def develop() -> None:
    out = scored(DEVELOPED, hw.WAYS)
    record("2011 to 2019, where the ways were chosen", out)
    eh.show(out)


def chosen() -> str:
    past = kept()["2011 to 2019, where the ways were chosen"]
    return max(MARK, key=lambda w: past[w]["average"]["window days"]["cut in range loss"][0])


def judge() -> None:
    """Once: the better mark, and windows with storms, on years whose forecasts were never used for a holiday."""
    if JUDGED in kept():
        raise SystemExit("judged already")
    out = scored(HELD_BACK, (chosen(), "storms", FULL))
    verdict = {}
    for way in (chosen(), FULL):
        inside, other = out[way]["average"]["window days"], out[way]["average"]["other days"]
        marks = {"window days cut by 2% or more": inside["cut in range loss"][0] >= LEAST, "statistic of 2.24 or more": inside["statistic"] >= BOUNDARY,
                 "other days no worse than 0.2%": other["cut in range loss"][0] >= -HARM}
        verdict[way] = {"passes": all(marks.values()), "marks": marks}
    record(JUDGED, {"verdict": verdict} | out)
    print(json.dumps(verdict, indent=1))
    eh.show(out)


def recent() -> None:
    out = scored(SEEN, (chosen(), "storms", FULL))
    record("2025 to November 2026, seen before", out)
    eh.show(out)


COMMANDS = {"download": download, "count": count, "measure": measure, "develop": develop, "judge": judge, "recent": recent}

if __name__ == "__main__":
    if sys.argv[1:2] == ["fit"] and len(sys.argv) in (4, 5):
        fit(*sys.argv[2:])
    elif len(sys.argv) == 2 and sys.argv[1] in COMMANDS:
        COMMANDS[sys.argv[1]]()
    else:
        sys.exit(__doc__)
