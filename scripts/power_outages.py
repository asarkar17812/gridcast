"""Can power outages in New York City be forecast by borough and by district? The study behind docs/power_outages.md.

    python scripts/power_outages.py explore   the years up to 2021, on which the method was chosen
    python scripts/power_outages.py judge     2022 to 2025 for the boroughs and 2022 to 2026 for the districts, once, as the plan says
    python scripts/power_outages.py review    the same days with what two independent checks asked for afterward
    python scripts/power_outages.py record    what the page says about the two records themselves; needs review first
    python scripts/power_outages.py past DIR  the days with an outage so far, by month and area, for the site
    python scripts/power_outages.py fit       the weights for a daily forecast, learnt from all years, to src/gridcast/outages.json

Needs scripts/outage_data.py. Each year is forecast with weights learnt from earlier years only, from the weather forecast that was out by
the morning. ``judge`` writes data/audit/power_outages.json, which holds scores and counts and no source data.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import outage_data as data  # noqa: E402
from gridcast import outages as o  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

AUDIT = bronze.ROOT / "data" / "audit" / "power_outages.json"
WEIGHTS = bronze.ROOT / "src" / "gridcast" / "outages.json"
COUNTY = dict(zip(data.COUNTIES, "23145"))  # Bronx, Kings, New York, Queens, Richmond
# EAGLE-I had no numbers of Manhattan and Staten Island in this span, but for a few days
GAP = {b: (pd.Timestamp("2017-11-15"), pd.Timestamp("2019-09-25")) for b in ("1", "5")}
TESTED = {"homes": range(2022, 2026), "reports": range(2022, 2027)}
SEEN = {"homes": range(2017, 2022), "reports": range(2018, 2022)}
LAST = {"homes": pd.Timestamp("2025-12-31"), "reports": pd.Timestamp("2026-12-28")}
FIRST = {"homes": pd.Timestamp("2014-11-02"), "reports": pd.Timestamp("2015-06-01")}
KINDS = ("warned_heat", "warned_rain", "warned_snow", "warned_storm", "warned_wind")
HOUR = 10  # a warning counts if it was sent before 10:00 in New York on the day of making
DRAWS, SEED = 4000, 2027
BANDS = (0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 1)

# --- what happened ------------------------------------------------------------------------


def customers_out(readings: int = 1) -> pd.DataFrame:
    """Per day and borough the most customers without power at one reading, or the most at this many. No row in the source means that no outage was shown."""
    parts = []
    for year in data.EAGLE:
        t = pd.read_csv(data.HOME / f"eagle_{year}.csv", dtype={"fips_code": str})
        t["out"] = t["customers_out"] if "customers_out" in t else t["sum"]  # one year names the column differently
        parts.append(t[["fips_code", "run_start_time", "out"]])
    t = pd.concat(parts, ignore_index=True).dropna()
    local = pd.to_datetime(t["run_start_time"], utc=True).dt.tz_convert(EASTERN).dt.tz_localize(None)
    keys = [local.dt.normalize().rename("day"), t["fips_code"].map(COUNTY).rename("area")]
    t = t.sort_values("out", ascending=False)
    most = t[t.groupby(keys).cumcount() == readings - 1].groupby(keys)["out"].max().unstack()
    most = most.reindex(pd.date_range(FIRST["homes"], LAST["homes"], name="day")).fillna(0)
    for b, (a, z) in GAP.items():
        most.loc[a:z, b] = np.nan
    return most


def buildings_reported() -> pd.DataFrame:
    """Per day and community district the number of different buildings with a report to 311."""
    t = pd.concat([pd.read_csv(data.HOME / f"{name}.csv", dtype=str) for name in data.REPORTS], ignore_index=True).drop_duplicates("unique_key")
    number = {name.upper(): code for code, name in o.BOROUGHS.items()}
    place = t["community_board"].str.extract(r"^(\d\d) (.+)$")
    t["area"] = place[1].map(number) + place[0]
    t["building"] = t["bbl"].where(t["bbl"].notna() & (t["bbl"] != "0"), t["latitude"].fillna("") + t["longitude"].fillna(""))
    t = t[t["area"].isin(o.DISTRICTS)]
    day = pd.to_datetime(t["created_date"]).dt.normalize().rename("day")
    wide = t.groupby([day, "area"])["building"].nunique().unstack()
    return wide.reindex(index=pd.date_range("2014-04-01", LAST["reports"], name="day"), columns=list(o.DISTRICTS)).fillna(0)


def kind(name: str) -> str | None:
    n = name.lower()
    if "wind advisory" in n or "high wind" in n or "tropical" in n or "hurricane" in n:
        return "wind"
    if "heat" in n:
        return "heat"
    if "thunderstorm" in n or "tornado" in n:
        return "storm"
    if "flood" in n and "coastal" not in n:
        return "rain"
    if any(w in n for w in ("winter", "snow", "blizzard", "freezing rain", "ice storm")):
        return "snow"
    return None


def warnings(ahead: int) -> pd.DataFrame:
    """1 where a warning, watch or advisory of a kind touches the borough's day and was sent in time, by day and borough."""
    rows = set()
    local = lambda s, f=None: pd.to_datetime(s, utc=True, format=f).tz_convert(EASTERN).tz_localize(None)  # noqa: E731
    for zone, borough in data.ZONES.items():
        for e in json.loads((data.HOME / "alerts" / f"{zone}.json").read_text(encoding="utf-8"))["events"]:
            if what := kind(e["name"]):
                sent, begins, ends = local(e["product_id"][:12], "%Y%m%d%H%M"), local(e["issue"]), local(e["expire"])
                last = max((ends - pd.Timedelta(minutes=1)).normalize(), begins.normalize())  # one that was cancelled before it began still counts for its first day
                for day in pd.date_range(begins.normalize(), last):
                    if sent < day - ahead * o.DAY + pd.Timedelta(hours=HOUR):
                        rows.add((day, borough, f"warned_{what}"))
    t = pd.DataFrame(sorted(rows), columns=["day", "borough", "kind"]).assign(v=1.0)
    return t.pivot(index=["day", "borough"], columns="kind", values="v").reindex(columns=list(KINDS)).fillna(0)


_kept: dict = {}


def weather() -> dict[int, pd.DataFrame]:
    if "weather" not in _kept:
        parts = [o.bulletin_rows(pd.read_csv(p, low_memory=False), p.name.startswith("NBS")) for p in sorted((data.HOME / "weather").glob("*.csv"))]
        _kept["weather"] = o.daily_weather(pd.concat(parts, ignore_index=True))
    return _kept["weather"]


def table(event: str, ahead: int, until: pd.Timestamp) -> pd.DataFrame:
    """One row per day and area with what is known on the morning of making, and what happened. Nothing after ``until``."""
    if event == "homes":
        t = customers_out().stack().rename("size").reset_index()
        t["y"] = (t["size"] >= o.CUSTOMERS).astype(float)
    else:
        seen = buildings_reported()
        t = o.lately(seen, ahead).merge(seen.rename_axis(columns="area").stack().rename("size").reset_index(), on=["day", "area"])
        t["y"] = (t["size"] >= o.BUILDINGS).astype(float)
    t = t[t["day"].between(FIRST[event], min(until, LAST[event]))]
    t = t.join(weather()[ahead], on="day").dropna(subset=list(o.WEATHER))
    t = t.assign(borough=t["area"].str[0]).join(warnings(ahead), on=["day", "borough"])
    t[list(KINDS)] = t[list(KINDS)].fillna(0)
    return t.reset_index(drop=True)


# --- the forecasts ---------------------------------------------------------------------------


def design(event: str, d: pd.DataFrame, kind_: str) -> tuple[np.ndarray, np.ndarray]:
    """``warned`` is the rule from warnings: the usual chance, raised for each kind of warning. ``known_warned`` starts from what is known without weather."""
    of = o.homes_design if event == "homes" else o.reports_design
    if "warned" not in kind_:
        return of(d, kind_)
    x, penalty = of(d, "usual" if kind_ == "warned" else "known")
    w = d[list(KINDS)].to_numpy(dtype=float)
    x, penalty = np.hstack([x, w]), np.r_[penalty, np.full(5, 3.0)]
    if event == "homes":
        x, penalty = np.hstack([x, o._by(o._marks(d["area"], o.BOROUGHS), w.max(axis=1, keepdims=True))]), np.r_[penalty, np.full(5, 10.0)]
    return x, penalty


def learn(event: str, d: pd.DataFrame, kind_: str) -> tuple[np.ndarray, float | None]:
    x, penalty = design(event, d, kind_)
    if event == "homes":
        return o.fit(x, d["y"].to_numpy(), penalty), None
    y = d["size"].to_numpy(dtype=float)
    beta = o.fit(x, y, penalty, counts=True)
    return beta, o.spread(np.exp(x @ beta), y)


def chance(event: str, d: pd.DataFrame, kind_: str, beta: np.ndarray, size: float | None) -> np.ndarray:
    line = design(event, d, kind_)[0] @ beta
    return np.clip(o.chance_of_event(line) if event == "homes" else o.chance_of_two(np.exp(line), size), 1e-4, 1 - 1e-4)


def forward(event: str, d: pd.DataFrame, years, kinds=("usual", "warned", "weather")) -> pd.DataFrame:
    """Every year with weights learnt from the days before it. For the first days of January the days ahead of the last making are left out."""
    out = []
    for year in years:
        past, now = d[d["day"] < pd.Timestamp(year, 1, 1) - 4 * o.DAY], d[d["day"].dt.year == year]
        out.append(now.assign(**{k: chance(event, now, k, *learn(event, past, k)) for k in kinds}))
    return pd.concat(out, ignore_index=True)


# --- the judging --------------------------------------------------------------------------------


def surprise(p: pd.Series, y: pd.Series) -> pd.Series:
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def squared(p: pd.Series, y: pd.Series) -> pd.Series:
    return (p - y) ** 2


def cut(f: pd.DataFrame, better: str, than: str, loss=surprise, level: float = 95.0) -> list[float]:
    """The loss of ``better`` in percent below that of ``than``, with an interval from resampled weeks, all areas of a week together."""
    week = (f["day"] - pd.Timestamp("2014-01-06")).dt.days // 7
    s = pd.DataFrame({"a": loss(f[better], f["y"]), "b": loss(f[than], f["y"])}).groupby(week).sum().to_numpy()
    draw = np.random.default_rng(SEED).integers(0, len(s), (DRAWS, len(s)))
    a, b = s[draw, 0].sum(axis=1), s[draw, 1].sum(axis=1)
    tail = (100 - level) / 2
    return [round(100 * float(v), 2) for v in (1 - s[:, 0].sum() / s[:, 1].sum(), *np.percentile(1 - a / b, [tail, 100 - tail]))]


def bands(f: pd.DataFrame, column: str = "weather") -> list[dict]:
    g = f.groupby(pd.cut(f[column], BANDS, include_lowest=True), observed=True)
    return [{"from": float(k.left), "to": float(k.right), "area_days": int(len(t)), "forecast": round(float(t[column].mean()), 4), "happened": round(float(t["y"].mean()), 4), "events": int(t["y"].sum())} for k, t in g]


def summary(f: pd.DataFrame, level: float) -> dict:
    parts = {"rows": len(f), "days": int(f["day"].nunique()), "events": int(f["y"].sum()), "rate": round(float(f["y"].mean()), 4), "expected_events": round(float(f["weather"].sum()), 1),
             "against_usual": cut(f, "weather", "usual", level=level), "against_warned": cut(f, "weather", "warned", level=level), "squared_against_usual": cut(f, "weather", "usual", squared, level),
             "warned_against_usual": cut(f, "warned", "usual", level=level), "bands": bands(f)}
    top = f.nlargest(max(1, len(f) // 20), "weather")
    parts["highest_5_percent"] = {"share_of_events": round(float(top["y"].sum() / f["y"].sum()), 3), "by_usual": round(float(f.nlargest(len(top), "usual")["y"].sum() / f["y"].sum()), 3)}
    return parts


def more(f: pd.DataFrame, event: str) -> dict:
    """What is reported beside the verdict, without a claim."""
    out = {"by_year": {int(y): {"events": int(t["y"].sum()), "expected": round(float(t["weather"].sum()), 1), "cut": cut(t, "weather", "usual")} for y, t in f.groupby(f["day"].dt.year)},
           "by_season": {n: {"events": int(t["y"].sum()), "cut": cut(t, "weather", "usual")} for n, t in f.groupby(f["day"].dt.month.map(lambda m: ("winter", "spring", "summer", "autumn")[m % 12 // 3]))},
           "by_borough": {o.BOROUGHS[b]: {"events": int(t["y"].sum()), "expected": round(float(t["weather"].sum()), 1), "rate": round(float(t["y"].mean()), 4), "cut": cut(t, "weather", "usual")} for b, t in f.groupby(f["area"].str[0])}}
    if event == "homes":
        big = f[f["size"] >= 5 * o.CUSTOMERS]
        out["five_times_as_many"] = {"events": len(big), "median_chance": round(float(big["weather"].median()), 3), "median_usual": round(float(big["usual"].median()), 3)}
    return out


def explore() -> None:
    for event in ("homes", "reports"):
        for h in o.AHEAD:
            f = forward(event, table(event, h, pd.Timestamp("2021-12-31")), SEEN[event])
            s = summary(f, 95)
            print(event, h, {k: v for k, v in s.items() if k != "bands"})
            print(pd.DataFrame(s["bands"]).to_string())


def judge() -> None:
    out = {}
    for event in ("homes", "reports"):
        out[event] = {}
        for h in o.AHEAD:
            f = forward(event, table(event, h, LAST[event]), TESTED[event])
            out[event][str(h)] = summary(f, 97.5) | (more(f, event) if h == 1 else {})
            f.to_parquet(data.HOME / f"judged_{event}_{h}.parquet")
    save("judged", out)


def without_best(f: pd.DataFrame, than: str, days: int = 10) -> list[float]:
    """The same cut without the days that gain most."""
    gain = (surprise(f[than], f["y"]) - surprise(f["weather"], f["y"])).groupby(f["day"]).sum()
    return cut(f[~f["day"].isin(gain.nlargest(days).index)], "weather", than, level=97.5)


def review() -> None:
    """What two independent checks asked for after the judging, with the faults that they found repaired. It changes no verdict."""
    out = {}
    for event in ("homes", "reports"):
        out[event] = {}
        for h in o.AHEAD:
            extra = ("known", "known_warned") if event == "reports" else ()
            f = forward(event, table(event, h, LAST[event]), TESTED[event], ("usual", "warned", "weather", *extra))
            s = summary(f, 97.5)
            high = f[f["weather"] >= 0.2]
            s["chance_of_20_percent_or_more"] = {"area_days": len(high), "expected": round(float(high["weather"].sum()), 1), "happened": int(high["y"].sum())}
            s["without_the_10_best_days"] = {k: without_best(f, k) for k in ("usual", "warned", *extra)}
            for k in extra:
                s[f"against_{k}"], s[f"squared_against_{k}"] = cut(f, "weather", k, level=97.5), cut(f, "weather", k, squared, 97.5)
            if extra:
                s["known_against_usual"] = cut(f, "known", "usual", level=97.5)
            out[event][str(h)] = s
            f.to_parquet(data.HOME / f"review_{event}_{h}.parquet")
    save("after_review", out)


def record() -> None:
    """What the page says about the two records themselves, on the days that were judged."""
    parts = [pd.read_csv(data.HOME / f"eagle_{y}.csv", dtype={"fips_code": str}).rename(columns={"sum": "customers_out"}) for y in TESTED["homes"]]
    t = pd.concat(parts, ignore_index=True).dropna(subset=["customers_out"])
    day = pd.to_datetime(t["run_start_time"], utc=True).dt.tz_convert(EASTERN).dt.tz_localize(None).dt.normalize()
    high = (t["customers_out"] >= o.CUSTOMERS).groupby([day.rename("day"), t["fips_code"].map(COUNTY).rename("area")]).sum()
    high = high[(high > 0) & (high.index.get_level_values("day") >= pd.Timestamp(TESTED["homes"][0], 1, 1))]
    f = pd.read_parquet(data.HOME / "review_reports_1.parquet", columns=["day", "area", "size", "y"])
    hit = f[f["y"] == 1]
    out = customers_out().stack().rename("out").reset_index()
    both = hit.assign(borough=hit["area"].str[0]).merge(out, left_on=["day", "borough"], right_on=["day", "area"])
    share = lambda by: f["y"].groupby(by).mean().round(4)  # noqa: E731
    save("about_the_record", {
        "homes": {"events": len(high), "with_one_reading_only": int((high == 1).sum())},
        "reports": {"share_of_district_days_by_year": {int(k): float(v) for k, v in share(f["day"].dt.year).items()}, "by_weekday_from_monday": share(f["day"].dt.dayofweek).tolist(),
                    "events_from_exactly_two_buildings": round(float((hit["size"] == 2).mean()), 3),
                    "events_up_to_2025": len(both), "of_these_with_under_100_customers_out_in_the_borough": round(float((both["out"] < 100).mean()), 3)}})


EVENTS = {  # what the site says that it counts
    "homes": "At least 1,000 electricity customers in the borough without power at the same time, on the utilities' own outage maps",
    "reports": "People in at least two different buildings in the district reported to 311 that they had no electricity",
}


def past(folder: Path) -> None:
    """The days with the event so far, by month of the year, for the site: ``covered`` is the number of days that the record holds."""
    out = {"version": 1, "from": {}, "to": {}}
    for event, level in (("homes", "boroughs"), ("reports", "districts")):
        size, least = (customers_out(), o.CUSTOMERS) if event == "homes" else (buildings_reported(), o.BUILDINGS)
        month, hit = size.index.month, (size >= least)
        out["from"][level], out["to"][level] = (f"{d:%Y-%m-%d}" for d in (size.index[0], size.index[-1]))
        out[level] = {"event": EVENTS[event], "areas": {a: {"months": [int(v) for v in hit[a].groupby(month).sum()], "covered": [int(v) for v in size[a].notna().groupby(month).sum()], "days": int(hit[a].sum())} for a in size}}
        if event == "homes":
            out[level]["any"] = {"days": int(hit.any(axis=1).sum()), "covered": len(hit)}
            sure = customers_out(readings=2)  # one reading by itself can be an error of the map
            out[level]["worst"] = {a: [{"day": f"{d:%Y-%m-%d}", "customers": int(v)} for d, v in sure[a].nlargest(5).items()] for a in sure}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "past_outages.json").write_text(json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    for level in ("boroughs", "districts"):
        t = pd.DataFrame({a: v["months"] for a, v in out[level]["areas"].items()}).T
        print(t.assign(days=t.sum(axis=1), covered=[sum(v["covered"]) for v in out[level]["areas"].values()]).to_string() if level == "boroughs" else t.sum(axis=1).describe())


def fit() -> None:
    """The weights for a daily forecast of the reports, learnt from every day that is known. The boroughs did not pass, so they get none."""
    out = {}
    for h in o.AHEAD:
        d = table("reports", h, LAST["reports"])
        out[str(h)] = {}
        for k in ("usual", "weather"):
            beta, size = learn("reports", d, k)
            out[str(h)] |= {k: beta.tolist(), f"{k}_size": size}
    about = f"Weights of the daily forecast of reports to 311, by days ahead, from scripts/power_outages.py fit. Learnt from {d['day'].min():%Y-%m-%d} to {d['day'].max():%Y-%m-%d}."
    WEIGHTS.write_text(json.dumps({"about": about, "reports": out}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(about)


def save(part: str, result: dict) -> None:
    have = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    have[part] = result
    AUDIT.write_text(json.dumps(have, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "past":
        past(Path(sys.argv[2]))
    else:
        {"explore": explore, "judge": judge, "review": review, "record": record, "fit": fit}[sys.argv[1]]()
