"""Four untried ideas for the next version of the load forecast, for docs/next_ideas.md. Nothing here runs live.

    python scripts/next_ideas.py series choose      the pretrained models on every third day of 2011 to 2014, with each setting
    python scripts/next_ideas.py series adjusted    then adjusted: the second pretrained model with the adjustments that its makers recommend
    python scripts/next_ideas.py networks choose    the neural network on the ten other zones, taught on one zone or on all
    python scripts/next_ideas.py choose             the settings, from those years. Each idea is chosen once, by name if wanted
    python scripts/next_ideas.py series faults      then faults: the later runs once more on those years, with errors or gaps in the load they read
    python scripts/next_ideas.py series judge       then networks judge: the chosen forms on 31 January 2005 to 2008
    python scripts/next_ideas.py judge              each question once, by name if wanted: the city from 31 January 2005 to 2008, by the rule on the page
    python scripts/next_ideas.py series recent      then networks recent: 16 January 2025 to November 2026
    python scripts/next_ideas.py recent             whether it carries over to those days, seen before. Then news: the same with the weather news that the live forecasts use
    python scripts/next_ideas.py combined FOLDER    would the later runs add to the forecast of record for 2027? Its past forecasts are in FOLDER
    python scripts/next_ideas.py together           everything that passed, as one forecast
    python scripts/next_ideas.py weather            does tomorrow's weather bulletin err as today's did? Weather records only

It needs first_years.py, older_years.py and all_zones.py up to their inputs, the forecasts kept from docs/other_methods.md and
docs/extreme_days.md, and an environment of its own: the packages of requirements-mix.txt and tfc-t0 0.6.1. Results go to
data/audit/next_ideas.json: cuts as shares (0.05 is 5%) and losses in MW, none of NYISO's values.
"""
from __future__ import annotations

import json
import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from functools import lru_cache  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_zones as az  # noqa: E402
import first_years as fy  # noqa: E402
import holiday_check as old  # noqa: E402
import older_years as oy  # noqa: E402
import other_methods as om  # noqa: E402
import same_day  # noqa: E402
import structure  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, nyiso  # noqa: E402
from gridcast.load_inputs import frozen  # noqa: E402

DAY = pd.Timedelta(days=1)
HOME = old.HOME / "next_ideas"
AUDIT = bronze.ROOT / "data" / "audit" / "next_ideas.json"
CORES = int(os.environ.get("CORES", "4"))
NAMES = [str(level) for level in ls.LEVELS]
JOIN = pd.Timestamp("2008-11-01")  # first_years.py gives the inputs before it, older_years.py those from it on
CHOICE = ("2011-01", "2014-12")
JUDGED = (fy.ALONE, pd.Timestamp("2008-12-31"))
QUEENS = (pd.Timestamp("2006-07-17"), pd.Timestamp("2006-07-25"))  # a power cut in Queens
CLEAN = om.CLEAN  # 16 January 2025: the pretrained model of the mix has seen nothing from this day on


# --- the city's past, for models that read it --------------------------------------


def _shares(row: dict) -> pd.DataFrame:
    f = nyiso.parse_month("load_forecast", row)
    f = f[f["zone"].isin(["N.Y.C.", "Longil"])]
    in_time = f["file_mtime"] <= f["local_time"].dt.normalize() - DAY + pd.Timedelta(hours=10)
    f = f[in_time | (f["file_mtime"] > f["file_date"] + 2 * DAY)].sort_values("file_date")
    return f.drop_duplicates(["zone", "valid_time"], keep="last").pivot(index="valid_time", columns="zone", values="value")


def city_share() -> pd.Series:
    """The city's part of NYISO's day-ahead forecast for the city and Long Island, hour by hour, June 2001 to 2006."""
    path = HOME / "share.parquet"
    if not path.exists():
        with old.apart():
            rows = {r["key"]: r for r in bronze.read_manifest(nyiso.SOURCE)}
        months = pd.period_range(fy.START, "2006-12", freq="M").strftime("%Y%m")
        with ProcessPoolExecutor(CORES) as pool:
            f = pd.concat(pool.map(_shares, [rows[f"load_forecast/{m}"] for m in months]))
        f = f[~f.index.duplicated(keep="last")].sort_index()
        (f["N.Y.C."] / f.sum(axis=1, min_count=2)).rename("share").to_frame().to_parquet(path)
    return pd.read_parquet(path)["share"]


@lru_cache
def past(years: str) -> pd.DataFrame:
    """Load, bulletin and calendar, an hour a row. ``old``: June 2001 to 2014. ``first``: the same to 2008, all from one study, for the judged
    years. Until 30 January 2005 NYISO measured the city and Long Island together. That load times the city's hourly share of the
    forecast stands in for the city's, where the earlier studies took a fixed share."""
    if years == "recent":
        return pd.read_parquet(bronze.ROOT / "data" / "silver" / "load_inputs.parquet")
    first, later = fy.inputs(), oy.inputs()
    share = city_share().reindex(first.index).interpolate(limit=24)
    first = first.assign(load=first["load"].where(first["local_day"] >= fy.ALONE, first["load"] / fy.SHARE * share))
    if years == "first":
        return first[first["local_day"] <= JUDGED[1]]
    x = pd.concat([first[first["local_day"] < JOIN], later[later["local_day"] >= JOIN]])
    return x[x["local_day"] <= "2014-12-31"]


def whole(x: pd.DataFrame, years: str) -> pd.Series:
    known = x["iso"].notna().groupby(x["local_day"]).transform("all")
    return known if years == "recent" else known & ~x["local_day"].between(*fy.BLACKOUT) & ~x["local_day"].between(*oy.SANDY)


# --- pretrained models -----------------------------------------------------------------

BASE = ("temp", "wet", "off")
HEAT = ("temp", "wet", "off", "temp 24", "temp 72")
DAYS = ("temp", "wet", "saturday", "sunday", "holiday", "bridge")
LONG = 32768  # hours: 44 months, the most that Chronos-3 can read
SETTINGS = {  # model, hours read, what is known ahead, when it is made (hour, the day before or, at 6, the day itself)
    "as now": ("chronos", om.REACH, BASE, 10),
    "44 months": ("chronos", LONG, BASE, 10),
    "past warmth": ("chronos", om.REACH, HEAT, 10),
    "kinds of day": ("chronos", om.REACH, DAYS, 10),
    "at 21:00": ("chronos", om.REACH, BASE, 21),
    "at 06:00": ("chronos", om.REACH, BASE, 6),
    "second model, 22 months": ("t0", om.REACH, BASE, 10),
    "second model, 11 months": ("t0", om.REACH // 2, BASE, 10),
    "second model, 11 months, all adjustments": ("t0 adjusted", om.REACH // 2, BASE, 10),  # added after a check of the first two
}
ADJUSTED = {k: True for k in ("symmetric_averaging", "trim_leading_missing", "clip_nonnegative", "snap_integers")}  # off by default, but its makers recommend them
SPOILT = ", errors in the load"  # added to a setting: every hour of load read with an error of its own, as first published values may have
MISSING = ", last two hours missing"
SETTINGS |= {f"{n}{more}": SETTINGS[n] for n in ("at 21:00", "at 06:00") for more in (SPOILT, MISSING)}
ERROR = 28.0  # MW, as in docs/evening_hourly.md
T0 = ("theforecastingcompany/t0-gamma", "fef67abad3eed4f227c7b536a6e8ee4e9ab1080d")


def covariates(x: pd.DataFrame, known: tuple[str, ...], fill: bool = False) -> pd.DataFrame:
    """What is known up to the end of the day forecast. The means over 24 and 72 hours end with the hour itself. They come from the bulletin of each day.
    Chronos passes over missing weather. The second model cannot, so with ``fill`` a missing hour takes the same hour of the day before."""
    if fill:
        wx = x[["temp", "wet"]]
        for back in (24, 48, 72):
            wx = wx.fillna(x[["temp", "wet"]].shift(back))
        x = x.assign(**wx)
    weekday, holiday = x["weekday"], x["holiday"] > 0
    z = {"temp": x["temp"], "wet": x["wet"], "off": (weekday >= 5) | holiday, "saturday": weekday == 5, "sunday": weekday == 6, "holiday": holiday, "bridge": (x["bridge"] > 0) & ~holiday}
    z |= {f"temp {n}": x["temp"].rolling(n, min_periods=n // 2).mean() for n in (24, 72)}
    return pd.DataFrame({k: z[k].astype(np.float32) for k in known})


def last_known(day: np.ndarray, hour: np.ndarray, d: pd.Timestamp, made_at: int) -> int:
    """Row of the last hour whose load is out: two hours after it starts."""
    on = d if made_at < 9 else d - DAY
    return int(np.flatnonzero((day == np.datetime64(on)) & (hour <= made_at - 2))[-1])


@lru_cache
def model(name: str):
    import torch

    torch.set_num_threads(1)
    if name == "chronos":
        from chronos import Chronos3Pipeline

        return Chronos3Pipeline.from_pretrained("amazon/chronos-3-mini", revision=om.REVISION, device_map="cpu")
    from t0 import T0Forecaster

    return T0Forecaster.from_pretrained(T0[0], revision=T0[1]).eval()


def levels_of(name: str, load: np.ndarray, known: np.ndarray, ahead: int) -> np.ndarray:
    """Seven levels for the next ``ahead`` hours. ``load`` ends where it is known, ``known`` holds a column for each thing known up to the last hour."""
    import torch

    if name == "chronos":
        n = len(load)
        task = {"target": load, "past_covariates": {str(i): known[:n, i] for i in range(known.shape[1])}, "future_covariates": {str(i): known[n:, i] for i in range(known.shape[1])}}
        q, _ = model(name).predict_quantiles([task], prediction_length=ahead, quantile_levels=list(ls.LEVELS), cross_learning=False, snap_integers=False, clip_nonnegative=False)
        q = q[0].squeeze(0).numpy()
    else:
        with torch.inference_mode():
            q = model(name).predict(torch.tensor(load[None]), horizon=ahead, quantile_levels=list(ls.LEVELS), future_covariates=torch.tensor(known.T[None]), **(ADJUSTED if name == "t0 adjusted" else {})).quantiles[0].numpy()
    return np.sort(q if q.shape[-1] == 7 else q.T, axis=1)


def series_days(x: pd.DataFrame, days: list[pd.Timestamp], setting: str) -> pd.DataFrame:
    """Each day by itself. It never sees NYISO's forecast."""
    name, reach, known, made_at = SETTINGS[setting]
    z, load = covariates(x, known, name.startswith("t0")).to_numpy(np.float32), x["load"].where(~frozen(x.index)).to_numpy(np.float32)
    day, hour, out = x["local_day"].to_numpy(), x["local_hour"].to_numpy(), []
    for d in days:
        rows = np.flatnonzero(day == np.datetime64(d))
        start, end = last_known(day, hour, d, made_at) + 1 - 2 * setting.endswith(MISSING), rows[-1] + 1
        first = max(0, start - reach)
        q, rows = levels_of(name, load[first:start], z[first:end], int(end - start)), rows[rows >= start]
        out.append(pd.DataFrame(q[-len(rows):], x.index[rows], NAMES))
    return pd.concat(out)


def with_errors(x: pd.DataFrame) -> pd.DataFrame:
    """The same errors for an hour whichever table it comes from."""
    index = pd.date_range("2001-01-01", "2027-01-01", freq="h", tz="UTC")
    e = pd.Series(np.random.default_rng(28).normal(0, ERROR, len(index)), index)
    return x.assign(load=x["load"] + e.reindex(x.index))


def series_month(job: tuple[str, str, str, int]) -> None:
    """``every`` 3: only the days that the earlier study forecast. -3: only the others."""
    setting, years, month, every = job
    path = HOME / setting / f"{month}{'' if every == 1 else f' {every}'}.parquet"
    if path.exists():
        return
    x, m = past(years), pd.Period(month, "M")
    days = [d for d in pd.DatetimeIndex(x.loc[whole(x, years), "local_day"].unique()) if d.to_period("M") == m]
    turn = [(d - om.EPOCH).days % 3 == 0 for d in days]
    days = [d for d, t in zip(days, turn) if every == 1 or t == (every == 3)]
    if years == "first":
        days = [d for d in days if d >= JUDGED[0]]
    elif years == "recent":
        days = [d for d in days if d >= CLEAN]
    if days:
        path.parent.mkdir(parents=True, exist_ok=True)
        series_days(with_errors(x) if setting.endswith(SPOILT) else x, days, setting).to_parquet(path)


def series(jobs: list[tuple[str, str, str, str, int]]) -> None:
    """``jobs``: setting, years, first and last month, every."""
    todo = [(s, y, str(m), e) for s, y, a, b, e in jobs for m in pd.period_range(a, b, freq="M")]
    with ProcessPoolExecutor(CORES) as pool:
        list(pool.map(series_month, todo, chunksize=1))

# --- a network taught on several zones ---------------------------------------------------

ZONE_WAYS = {  # taught on, steps, neurons, further steps on the zone itself
    "own zone, as now": ("own", 300, 128, 0),
    "all zones": ("all", 300, 128, 0),
    "all zones, longer": ("all", 1000, 128, 0),
    "all zones, longer and wider": ("all", 1000, 256, 0),
    "all zones, longer, then its own": ("all", 1000, 128, 100),
}


def table_of_zone(zone: str, years: str = "old") -> pd.DataFrame:
    """The inputs of one zone. The city's until 30 January 2005 are those of the city and Long Island together, as in first_years.py."""
    if years == "recent":
        x = past("recent") if zone == az.CITY else az.table(zone, "recent")
        return x[x["local_day"] >= "2023-02-01"]  # as in the live forecast
    if zone != az.CITY:
        x = az.table(zone)
    else:
        first, later = fy.inputs(), oy.inputs()
        x = first if years == "first" else pd.concat([first[first["local_day"] < JOIN], later[later["local_day"] >= JOIN]])
    return x[(x["local_day"] >= "2001-07-20") & (x["local_day"] <= (JUDGED[1] if years == "first" else "2014-12-31"))]


def lesson(x: pd.DataFrame, month: pd.Period, years: str) -> dict | None:
    """What one zone gives to learn from before a month, and the month itself: rows of inputs in units of the zone's own spread, and what is left to learn."""
    day, start = x["local_day"], month.start_time
    good = whole(x, years)
    train = good & ls.usable(x) & (day < start - 2 * DAY) & (day >= start - (pd.DateOffset(years=9) if years == "recent" else oy.MEMORY))  # as in other_methods.py
    now = good & (day >= start) & (day <= month.end_time)
    if day[train].nunique() < 300:
        return None
    xt, yt, xn = x[train].drop(columns="load"), x.loc[train, "load"], x[now].drop(columns="load")
    a, b, left, begin, unit = om.start_from(xt, yt, xn)
    recent = xt["miss_abs_28d"].median()
    before, ahead = om.day_inputs(xt, a, recent), om.day_inputs(xn, b, recent)
    mean, sd = before.mean(), before.std().replace(0, 1).fillna(1)
    standard = lambda v: ((v - mean) / sd).clip(-4, 4).fillna(0).to_numpy(np.float32)  # noqa: E731
    table = pd.Series(left, [xt["local_day"].to_numpy(), xt["local_hour"].to_numpy()]).groupby(level=[0, 1]).mean().unstack().reindex(index=before.index, columns=range(24))
    hours = xt["local_hour"].to_numpy()
    usual = np.stack([np.quantile(left[om.apart(hours, h) <= 1], ls.LEVELS) for h in range(24)])
    age = (before.index.max() - before.index).days.to_numpy()
    return {"z": standard(before), "zn": standard(ahead), "left": table.to_numpy(np.float32), "usual": usual.astype(np.float32), "weight": 0.5 ** (age / 720),
            "month": (before.index.year * 12 + before.index.month).to_numpy(), "index": xn.index, "begin": begin, "unit": unit,
            "place": (ahead.index.get_indexer(xn["local_day"]), xn["local_hour"].to_numpy())}


def taught(lessons: dict[str, dict], targets: list[str], steps: int = 300, hidden: int = 128, more: int = 0, nets: int = 20, folds: int = 5) -> dict[str, pd.DataFrame]:
    """The network of other_methods.py, learning from the days of every zone in ``lessons``. With one zone it is that network. With several, a mark
    tells it the zone, and the same months are left out for all. ``more``: further steps on the target's own days."""
    import copy

    import torch
    from torch import nn

    torch.set_num_threads(1)
    zones = list(lessons)
    several = len(zones) > 1
    tensor = lambda v: torch.tensor(np.asarray(v), dtype=torch.float32)  # noqa: E731
    marked = lambda zone, v: np.hstack([v, np.tile([1.0 * (q == zone) for q in zones], (len(v), 1))]) if several else v  # noqa: E731
    join = lambda key: np.concatenate([lessons[q][key] for q in zones])  # noqa: E731
    who = np.concatenate([np.full(len(lessons[q]["z"]), i) for i, q in enumerate(zones)])
    z, left = tensor(np.concatenate([marked(q, lessons[q]["z"]) for q in zones])), join("left")
    known, y, weight, month = tensor(np.isfinite(left)), tensor(np.nan_to_num(left)), tensor(join("weight"))[:, None, None], join("month")
    usual = np.stack([lessons[q]["usual"] for q in zones])
    middle, above, below = tensor(usual[..., 3]), tensor(np.log(np.diff(usual[..., 3:]))), tensor(np.log(np.diff(usual[..., :4])))
    levels, angle, zone_of = tensor(ls.LEVELS), 2 * np.pi * np.arange(24) / 24, torch.tensor(who)
    waves = tensor(np.column_stack([np.ones(24)] + [g(k * angle) for k in (1, 2, 3, 4) for g in (np.sin, np.cos)]))

    def shaped(o, w):
        o = (o.view(-1, 7, 9) @ waves.T).permute(0, 2, 1)  # days, hours, seven numbers
        m = middle[w] + o[..., 0]
        up = torch.cumsum(torch.exp(above[w] + 0.5 * o[..., 1:4]), -1)
        down = torch.flip(torch.cumsum(torch.flip(torch.exp(below[w] + 0.5 * o[..., 4:7]), [-1]), -1), [-1])
        return torch.cat([m[..., None] - down, m[..., None], m[..., None] + up], -1)

    def learn(net, pool, steps, rate):
        optimiser = torch.optim.AdamW(net.parameters(), lr=rate, weight_decay=3e-2)
        schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, rate, total_steps=steps)
        net.train()
        for _ in range(steps):
            i = pool[torch.randint(0, len(pool), (256,))]
            e = y[i][..., None] - shaped(net(z[i]), zone_of[i])
            loss = (torch.maximum(levels * e, (levels - 1) * e) * known[i][..., None] * weight[i]).mean()
            optimiser.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimiser.step()
            schedule.step()
        net.eval()

    made = {t: 0.0 for t in targets}
    unseen, count = {t: np.zeros((len(lessons[t]["z"]), 24, 7)) for t in targets}, {t: np.zeros(len(lessons[t]["z"])) for t in targets}
    for n in range(nets):
        torch.manual_seed(n)
        months = np.unique(month)[np.random.default_rng(1000 + n // folds).permutation(len(np.unique(month)))]
        out = np.isin(month, months[n % folds :: folds])
        net = nn.Sequential(nn.Dropout(0.075), nn.Linear(z.shape[1], hidden), nn.SiLU(), nn.Dropout(0.15), nn.Linear(hidden, hidden), nn.SiLU(), nn.Linear(hidden, 63))
        with torch.no_grad():
            net[-1].weight *= 0.05
            net[-1].bias *= 0
        learn(net, torch.tensor(np.flatnonzero(~out)), steps, 3e-3)
        for t in targets:
            k, own = zones.index(t), net
            mine = who == k
            if more:
                own = copy.deepcopy(net)
                learn(own, torch.tensor(np.flatnonzero(mine & ~out)), more, 5e-4)
            zn, hold = tensor(marked(t, lessons[t]["zn"])), out[mine]
            with torch.no_grad():
                made[t] = made[t] + shaped(own(zn), torch.full((len(zn),), k)).numpy() / nets
                unseen[t][hold] += shaped(own(z[torch.tensor(mine & out)]), torch.full((int(hold.sum()),), k)).numpy()
            count[t][hold] += 1
    results = {}
    wider = lambda v, k: v[..., 3:4] + k * (v - v[..., 3:4])  # noqa: E731
    for t in targets:  # the misses in months not learnt from size the range, each zone by its own
        one = lessons[t]
        seen = np.isfinite(one["left"])
        q, truth, w = (unseen[t] / count[t][:, None, None])[seen], one["left"][seen], np.repeat(one["weight"][:, None], 24, axis=1)[seen]
        widths = np.arange(0.8, 2.01, 0.05)
        best = widths[np.argmin([w @ ls.pinball(truth, wider(q, k)) for k in widths])]
        r = one["begin"][:, None] + one["unit"][:, None] * wider(made[t], best)[one["place"]]
        results[t] = pd.DataFrame(r, one["index"], NAMES)
    return results


def network_month(job: tuple[str, str, tuple[str, ...], str]) -> None:
    """One way of teaching, one month, for some zones. Before 31 January 2005 Long Island has no load of its own, so it joins once it has 300 days."""
    way, month, targets, years = job
    paths = {t: HOME / "networks" / way / f"{t} {month}.parquet" for t in targets}
    if all(p.exists() for p in paths.values()):
        return
    taught_on, steps, hidden, more = ZONE_WAYS[way]
    zones = [az.CITY, *az.ZONES] if taught_on == "all" else targets
    lessons = {q: lesson(table_of_zone(q, years), pd.Period(month, "M"), years) for q in zones}
    lessons = {q: v for q, v in lessons.items() if v is not None}
    for t, q in taught(lessons, list(targets), steps, hidden, more).items():
        paths[t].parent.mkdir(parents=True, exist_ok=True)
        q.to_parquet(paths[t])


SPARSE = [str(m) for m in pd.period_range("2012-01", "2014-12", freq="M")][::3]  # January, April, July and October


def networks(ways: list[str], months: list[str], targets: list[str], years: str = "old") -> None:
    jobs = [(w, m, g, years) for w in ways for m in months for g in ([(t,) for t in targets] if ZONE_WAYS[w][0] == "own" else [tuple(targets)])]
    with ProcessPoolExecutor(CORES) as pool:
        list(pool.map(network_month, jobs, chunksize=1))


CHOOSE = [("at 21:00", "old", "2012-01", "2014-12", 3), ("at 06:00", "old", "2012-01", "2014-12", 3), ("as now", "old", *CHOICE, -3),
          ("past warmth", "old", "2012-01", "2014-12", 3), ("kinds of day", "old", "2012-01", "2014-12", 3), ("44 months", "old", "2012-01", "2014-12", 3),
          ("second model, 22 months", "old", "2012-01", "2014-12", 3), ("second model, 11 months", "old", "2012-01", "2014-12", 3)]


# --- the later forecasts, at 21:00 and 06:00 -------------------------------------------------

MEMBERS = ("weather-driven", fy.NETWORK, fy.SERIES)  # the mix recorded in 2027: a third each
SERIES = MEMBERS[2]
SPANS = {"choose": ("2012-01-01", "2014-12-31"), "judge": (JUDGED[0], JUDGED[1]), "recent": (CLEAN, "2026-11-30")}
GAINS_FROM = {"choose": "2011-07", "judge": "2003-06", "recent": "2012-01"}  # the first month moved by gains, which are learnt from every day forecast before it


def known_misses(miss: pd.DataFrame, made_at: int) -> pd.DataFrame:
    """The misses known at 21:00 the day before or at 06:00 on the day (rows are days forecast), with the repair of the live
    evening forecast: a missing hour takes the miss of the hour before it. At 21:00 this is ``evening_hourly.known``."""
    parts = [miss.shift(2).add_prefix("D-2, hour ")]
    parts += [miss.shift(1).loc[:, : made_at - 2].add_prefix("D-1, hour ")] if made_at == 21 else [miss.shift(1).add_prefix("D-1, hour "), miss.loc[:, : made_at - 2].add_prefix("D, hour ")]
    means = [miss.mean(axis=1).shift(k).fillna(0.0).rename(f"D-{k}, mean") for k in range(3, 8)]
    return pd.concat([pd.concat(parts, axis=1).ffill(axis=1).fillna(0.0), *means], axis=1)


def later(x: pd.DataFrame, f: pd.DataFrame, made_at: int, when: str, gap: bool = False) -> pd.DataFrame:
    """A forecast of 10:00 moved by the load seen since, as the live forecasts of 21:00 and 06:00 do it: a gain for every known
    hour, and at 06:00 the four terms of the day's own load on top. Fitted every month on earlier days. The weather news of
    the evening, which the live forecasts also use, is left out on both sides of every comparison. ``gap``: the last two hours are missing."""
    before, structure.known = structure.known, known_misses
    try:
        evening = structure.hourly_gain(x, f, 21, GAINS_FROM[when], gap=(2, "carried") if gap and made_at == 21 else None)
    finally:
        structure.known = before
    if made_at == 21:
        return evening
    learnt = (x["local_day"] >= pd.Period(GAINS_FROM[when], "M").start_time).to_numpy()  # only from evening forecasts that were moved themselves
    months = [(past & learnt, now) for past, now in structure.months(x, str(pd.Timestamp(SPANS[when][0]).to_period("M")))]
    seen = x.assign(load=x["load"].where(~x["local_hour"].isin([made_at - 3, made_at - 2]))) if gap else x
    return same_day.moved(evening, x, same_day.load_terms(seen, evening, made_at), made_at, months)


def run_of(setting: str, index: pd.DatetimeIndex) -> pd.DataFrame:
    """What ``series`` made with one setting, on the hours asked for. Missing where it was not run."""
    files = sorted((HOME / setting).glob("*.parquet"))
    f = pd.concat([pd.read_parquet(p) for p in files])
    return f[~f.index.duplicated()].reindex(index)


def _monthly(folder: Path, name: str) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(p) for p in sorted(folder.glob(f"{name}-*.parquet"))]).set_axis(NAMES, axis=1)


def _part(table: pd.DataFrame, name: str) -> pd.DataFrame:
    return table[[f"{name}|{level}" for level in ls.LEVELS]].set_axis(NAMES, axis=1)


@lru_cache
def world(when: str) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Every hour forecast before the end of a span, and there the average of Gridcast's three parts and the three members of the mix.
    The days before the span are what the later forecasts learn from: from 2011 for the choice, from June 2002 for the judged years,
    and from 2011 to 2019 as well as 2025 on for the recent ones."""
    old_home, recent_home = om.HOME / "old", om.HOME / "recent"
    if when == "judge":
        x, parts = fy.inputs(), fy.forecasts()
        x = x[fy.whole(x)]
        made = {n: _part(parts, n) for n in om.PARTS} | {n: _monthly(fy.OTHERS, n) for n in MEMBERS[1:]}
        again, need = run_of("as now", made[SERIES].index), x.loc[x["local_day"].between(JUDGED[0], "2006-12-31")].index
        if again.loc[need].isna().any(axis=None):
            raise SystemExit("the pretrained model has not run again with the better load before 31 January 2005")
        made[SERIES] = again.where(again.notna(), made[SERIES])
    else:
        x, parts = oy.inputs(), oy.forecasts()
        x = x[oy.whole(x) & (x["local_day"] >= "2011-01-01") & (x["local_day"] <= ("2014-12-31" if when == "choose" else "2019-12-31"))]
        third = _monthly(old_home, SERIES)
        between = pd.concat([pd.read_parquet(p) for p in sorted((HOME / "as now").glob("* -3.parquet"))])
        made = {n: _part(parts, n) for n in om.PARTS} | {MEMBERS[1]: _monthly(old_home, MEMBERS[1]), SERIES: pd.concat([third, between]).sort_index()}
        if when == "recent":
            y = pd.read_parquet(bronze.ROOT / "data" / "silver" / "load_inputs.parquet")
            y = y[(y["local_day"] >= "2025-01-01") & y["iso"].notna().groupby(y["local_day"]).transform("all")]
            x = pd.concat([x, y], join="inner")
            made = {n: pd.concat([f, _monthly(recent_home, n)]) for n, f in made.items()}
    x = x[x.index.isin(made[SERIES].index)]
    if not all(x.index.isin(f.index).all() for f in made.values()):
        raise SystemExit("a forecast of 10:00 is missing: see the list at the top of this page's program")
    made = {n: f.loc[x.index] for n, f in made.items()}
    return x, {"Gridcast": mean([made[n] for n in om.PARTS])} | {n: made[n] for n in MEMBERS}


def mean(tables: list[pd.DataFrame], weights: list | None = None) -> pd.DataFrame:
    """Level by level. A weight may be a number or one for every hour."""
    w = [np.full(len(tables[0]), 1 / len(tables)) for _ in tables] if weights is None else [np.broadcast_to(v, len(tables[0])) for v in weights]
    return pd.DataFrame(sum(v[:, None] * t.to_numpy() for v, t in zip(w, tables)), tables[0].index, NAMES)


def mix(made: dict[str, pd.DataFrame], **instead: pd.DataFrame) -> pd.DataFrame:
    """A third each. ``network`` or ``series``: another forecast in place of a member."""
    return mean([made[MEMBERS[0]], instead.get("network", made[MEMBERS[1]]), instead.get("series", made[SERIES])])


@lru_cache
def evenings(when: str, made_at: int, fault: str = "") -> dict[str, pd.DataFrame]:
    """At 21:00 or 06:00: today's way, the mix of 10:00 moved the same way, and its members each moved by itself."""
    x, made = world(when)
    x, gap = with_errors(x) if fault == SPOILT else x, fault == MISSING
    one = {n: later(x, made[n], made_at, when, gap) for n in MEMBERS}
    return {"Gridcast": later(x, made["Gridcast"], made_at, when, gap), "mix, moved": later(x, mix(made), made_at, when, gap), "members, moved": mean([*one.values()])} | one


def lead(x: pd.DataFrame, made_at: int) -> np.ndarray:
    """Hours from the last known hour."""
    return x["local_hour"].to_numpy() + (24 - 19 if made_at == 21 else -4)


def fading(ahead: np.ndarray, numbers: tuple[float, float, float]) -> np.ndarray:
    """Weight of the fresh run: ``first`` right after the last known hour, falling to ``last``, by the time ``tau`` in hours."""
    first, last, tau = numbers
    return last + (first - last) * np.exp(-ahead / tau)


FADES = [(a, b, t) for a in (0.33, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0) for b in (0.2, 0.25, 0.33, 0.4, 0.5) for t in (3, 6, 12, 24) if a >= b]


def with_fresh(when: str, made_at: int, numbers: tuple | None = None, fault: str = "") -> pd.DataFrame:
    """The two moved members and the pretrained model run again with the newer load. A third each, or with a weight that fades."""
    x, e = world(when)[0], evenings(when, made_at, fault)
    fresh = run_of(f"at {made_at:02d}:00{fault}", x.index)
    w = np.full(len(x), 1 / 3) if numbers is None else fading(lead(x, made_at), numbers)
    return mean([e[MEMBERS[0]], e[MEMBERS[1]], fresh], [(1 - w) / 2, (1 - w) / 2, w])


# --- scores -------------------------------------------------------------------------------


def rows_of(when: str, made_at: int = 10) -> np.ndarray:
    x, _ = world(when)
    a, b = SPANS[when]
    k = ls.usable(x) & x["local_day"].between(a, b)
    if when == "choose":
        k &= (x["local_day"] - om.EPOCH).dt.days % 3 == 0
    return (k & (x["local_hour"] >= (6 if made_at == 6 else 0))).to_numpy()


def by_blocks(new: np.ndarray, old_one: np.ndarray, day: pd.Series, weeks: int = 4, draws: int = 4000) -> list[float]:
    """``load_score.gain`` with blocks of four weeks in place of weeks, for savings that last."""
    block = np.unique((day - pd.Timestamp("2001-01-01")).dt.days.to_numpy() // (7 * weeks), return_inverse=True)[1]
    n, o = np.bincount(block, new), np.bincount(block, old_one)
    pick = np.random.default_rng(0).integers(0, len(n), (draws, len(n)))
    low, high = np.quantile(1 - n[pick].sum(1) / o[pick].sum(1), [0.025, 0.975])
    return [float(1 - n.sum() / o.sum()), float(low), float(high)]


def compared(when: str, new: pd.DataFrame, old_one: pd.DataFrame, made_at: int = 10, full: bool = True) -> dict:
    """``new`` against ``old_one`` over a span, in June to August, and in its two halves. An hour that one side lacks stops it."""
    x, k = world(when)[0], rows_of(when, made_at)
    a, b = new.to_numpy(), old_one.to_numpy()
    if not (np.isfinite(a[k]).all() and np.isfinite(b[k]).all()):
        raise SystemExit(f"{(~np.isfinite(a[k]).all(axis=1)).sum()} hours have no forecast yet, and {(~np.isfinite(b[k]).all(axis=1)).sum()} of the other side")
    out = om.against(x, a, b, k)
    if full:
        out["cut, blocks of four weeks"] = by_blocks(ls.pinball(x["load"].to_numpy()[k], a[k]), ls.pinball(x["load"].to_numpy()[k], b[k]), x["local_day"][k])
        half = pd.Timestamp({"choose": "2013-07-01", "judge": "2007-01-01", "recent": "2026-01-01"}[when])
        for name, more in (("June to August", x["local_day"].dt.month.isin([6, 7, 8])), ("first half", x["local_day"] < half), ("second half", x["local_day"] >= half),
                           ("5% of hours forecast highest", x["iso"] >= x.loc[k, "iso"].quantile(0.95)), ("without the power cut of July 2006", ~x["local_day"].between(*QUEENS))):
            out[name] = {q: v for q, v in om.against(x, a, b, k & more.to_numpy()).items() if q in ("hours", "loss", "cut", "statistic")}
    return out


def record(part: str, value: dict) -> None:
    out = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    AUDIT.write_text(json.dumps(out | {part: value}, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


def kept() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8"))


def say(name: str, s: dict) -> None:
    c = lambda v: f"{v[0]:+.1%} ({v[1]:+.1%} to {v[2]:+.1%})"  # noqa: E731
    more = f"  June to August {c(s['June to August']['cut'])}  halves {s['first half']['cut'][0]:+.1%} {s['second half']['cut'][0]:+.1%}" if "June to August" in s else ""
    print(f"{name:52} {s['loss'][0]:6.2f} to {s['loss'][1]:6.2f} MW  {c(s['cut'])}  statistic {s['statistic']:+.1f}  alike {s['misses alike']:.2f}{more}", flush=True)


# --- does a wrong weather bulletin stay wrong? ------------------------------------------------


def days_of(x: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    """A row per day: by how much the bulletin of 10:00 was too cool, in °C of the day's mean of high and low and of wet bulb, and the load's miss."""
    day = x.drop_duplicates("local_day").set_index("local_day").asfreq("D")
    level = lambda kind, a: (day[f"{kind}_{a}max"] + day[f"{kind}_{a}min"]) / 2  # noqa: E731
    miss = same_day.misses(x, f).groupby(x["local_day"]).mean()
    return pd.DataFrame({"warmth": level("actual2", "t").shift(-2) - level("blend", "t"), "humid heat": level("actual2", "wb").shift(-2) - level("blend", "wb"), "miss": miss, "mean": level("blend", "t")})


def weather() -> dict:
    """The day's misses split into what the wrong bulletin explains and the rest, by season, 2011 to 2019. If only the rest lasted, carrying
    misses forward whole would be a fault worth mending."""
    x, parts = oy.inputs(), oy.forecasts()
    x = x[oy.whole(x) & (x["local_day"] >= "2010-01-01")]
    d = days_of(x, mean([_part(parts, n) for n in om.PARTS]).loc[x.index])
    out = {}
    for name, months in {"June to August": (6, 7, 8), "December to February": (12, 1, 2), "other months": (3, 4, 5, 9, 10, 11), "all": range(1, 13)}.items():
        k = d.index.month.isin(list(months))
        after = d.shift(-1).add_prefix("next ")
        t = d.join(after)[k].dropna()
        a = np.column_stack([np.ones(len(t)), t["warmth"], t["humid heat"]])
        by_weather = a @ np.linalg.lstsq(a, t["miss"], rcond=None)[0]
        rest = t["miss"] - by_weather
        fit = lambda *z: np.linalg.lstsq(np.column_stack([np.ones(len(t)), *z]), t["next miss"], rcond=None)[0]  # noqa: E731
        left = lambda *z: float(1 - np.var(t["next miss"] - np.column_stack([np.ones(len(t)), *z]) @ fit(*z)) / np.var(t["next miss"]))  # noqa: E731
        out[name] = {"days": len(t), "bulletin errors, day to day": [float(t[c].corr(t[f"next {c}"])) for c in ("warmth", "humid heat")], "misses, day to day": float(t["miss"].corr(t["next miss"])),
                     "share of the miss that the bulletin explains": float(1 - np.var(rest) / np.var(t["miss"])), "carried to the next day": {"explained by the bulletin": float(fit(by_weather, rest)[1]), "the rest": float(fit(by_weather, rest)[2])},
                     "of the next day's variance foreseen": {"misses whole": left(t["miss"]), "split": left(by_weather, rest)}}
    return out


# --- the questions ----------------------------------------------------------------------------

FED = ("44 months", "past warmth", "kinds of day")
PAIR = ("second model, 22 months", "second model, 11 months")
ADJUSTED_PAIR = ("second model, 11 months, all adjustments",)
FRESH = {21: "at 21:00", 6: "at 06:00"}
LEAST = 0.01  # what fading weights must add to a plain third before they are taken
NOW = "own zone, as now"
RIVALS = {"against today's way": "Gridcast", "against the mix of 10:00, moved": "mix, moved", "against its members, each moved": "members, moved"}  # of the later runs


def pair(when: str, setting: str) -> pd.DataFrame:
    """The mean of the two pretrained models, in place of the one."""
    x, made = world(when)
    return mean([made[SERIES], run_of(setting, x.index)])


def fitted_fade(when: str, made_at: int, rows: np.ndarray) -> tuple:
    """The weights of ``FADES`` with the least range loss on some hours."""
    x, e = world(when)[0][rows], evenings(when, made_at)
    fresh, others = (t.to_numpy()[rows] for t in (run_of(FRESH[made_at], world(when)[0].index), mean([e[n] for n in MEMBERS[:2]])))
    y, ahead = x["load"].to_numpy(), lead(x, made_at)
    loss = [ls.pinball(y, others + fading(ahead, f)[:, None] * (fresh - others)).mean() for f in FADES]
    return FADES[int(np.argmin(loss))]


def choose_later(made_at: int) -> dict:
    x, k = world("choose")[0], rows_of("choose", made_at)
    e, plain, best = evenings("choose", made_at), with_fresh("choose", made_at), fitted_fade("choose", made_at, k)
    unseen, year = with_fresh("choose", made_at, best), x["local_day"].dt.year.to_numpy()
    for y in (2012, 2013, 2014):  # each year by the weights of the other two
        unseen[year == y] = with_fresh("choose", made_at, fitted_fade("choose", made_at, k & (year != y)))[year == y]
    fades = compared("choose", unseen, plain, made_at)
    fresh = run_of(FRESH[made_at], x.index)
    form = "fading weights" if fades["cut"][0] >= LEAST else "a third each"
    new = unseen if form == "fading weights" else plain
    out = {n: compared("choose", new, e[rival], made_at) for n, rival in RIVALS.items()}
    ahead = all(t["cut"][0] > 0 for t in out.values())
    return out | {"fading weights against a third each": fades, "the fresh run by itself, next to today's way": compared("choose", fresh, e["Gridcast"], made_at),
                  "the mix of 10:00, moved, next to today's way": compared("choose", e["mix, moved"], e["Gridcast"], made_at), "fading weights, on all three years": list(best), "chosen": form if ahead else None}


def choose_series(settings: tuple[str, ...]) -> dict:
    """Each setting in the mix against the mix, and by itself against the pretrained model as it is now. The best one that helps is judged."""
    x, made = world("choose")
    out = {}
    for s in settings:
        f = run_of(s, x.index) if s not in PAIR + ADJUSTED_PAIR else pair("choose", s)
        out[s] = {"in the mix": compared("choose", mix(made, series=f), mix(made)), "by itself": compared("choose", run_of(s, x.index), made[SERIES])}
    best = max(out, key=lambda s: out[s]["in the mix"]["cut"][0])
    return out | {"chosen": best if out[best]["in the mix"]["cut"][0] > 0 else None}


def zone_losses(way: str) -> pd.DataFrame:
    """Range loss of the ten other zones as a share of the network taught on the zone itself, a row per zone."""
    rows = []
    for zone in az.ZONES:
        x = table_of_zone(zone)
        a, b = (pd.concat([pd.read_parquet(HOME / "networks" / w / f"{zone} {m}.parquet") for m in SPARSE]) for w in (way, NOW))
        x = x[x.index.isin(b.index)]
        x = x[ls.usable(x)]
        y, a, b = x["load"].to_numpy(), a.loc[x.index].to_numpy(), b.loc[x.index].to_numpy()
        la, lb = ls.pinball(y, a), ls.pinball(y, b)
        rows.append({"zone": zone, "cut": ls.gain(la, lb, x.index), "alike": float(np.corrcoef(a[:, 3] - y, b[:, 3] - y)[0, 1])})
    return pd.DataFrame(rows).set_index("zone")


def choose_networks() -> dict:
    """The mean cut over the ten zones, each counting the same."""
    out = {}
    for way in list(ZONE_WAYS)[1:]:
        t = zone_losses(way)
        cuts = np.array([c[0] for c in t["cut"]])
        out[way] = {"mean cut": float(cuts.mean()), "zones it helps": int((cuts > 0).sum()), "by zone": {z: c for z, c in t["cut"].items()}, "misses alike": float(t["alike"].mean())}
    best = max(out, key=lambda w: out[w]["mean cut"])
    return out | {"chosen": best if out[best]["mean cut"] > 0 else None}


IDEAS = {"at 21:00": lambda: choose_later(21), "at 06:00": lambda: choose_later(6), "better fed": lambda: choose_series(FED), "taught on all zones": choose_networks, "second pretrained model": lambda: choose_series(PAIR)}


def once(part: str, value: dict) -> None:
    """Add to a part of the results. What is there already stays: each idea is chosen once and each question judged once."""
    before = kept().get(part, {})
    if set(before) & set(value):
        raise SystemExit(f"{part} was done already: {sorted(set(before) & set(value))}")
    record(part, before | value)


def faults() -> dict:
    """The later runs on the choice years when the load they read is faulty, on both sides: an error in every hour, or the last two hours missing.
    The load that is scored has no fault. The numbers of the gains are learnt with the errors, but without the gap."""
    chosen, out = kept()["choose"], {}
    for made_at, name in FRESH.items():
        fade = tuple(chosen[name]["fading weights, on all three years"]) if chosen[name]["chosen"] == "fading weights" else None
        for fault in (SPOILT, MISSING):
            e, new = evenings("choose", made_at, fault), with_fresh("choose", made_at, fade, fault)
            out[name + fault] = {n: compared("choose", new, e[rival], made_at) for n, rival in RIVALS.items()} | {"the mix of 10:00, moved, next to today's way": compared("choose", e["mix, moved"], e["Gridcast"], made_at)}
    return out


def with_news(asked: list[str]) -> dict:
    """The recent days once more, closer to what runs: the weather news of the evening and of the night moves every side by the
    published weights, and the weather corrections of 10:00 are added. The weights were fitted for today's way, not for the others."""
    import evening_hourly

    from gridcast import evening_gains, today

    x, w, out = world("recent")[0], evening_hourly.world(), {}
    for made_at, name in FRESH.items():
        e, form, sides = evenings("recent", made_at), kept()["choose"][name]["chosen"], {}
        if name in asked:
            sides[name] = with_fresh("recent", made_at, tuple(kept()["choose"][name]["fading weights, on all three years"]) if form == "fading weights" else None)
        size = np.clip(w["news"].fillna(0).clip(-3, 3)[list(evening_gains.WEATHER)] @ np.array(list(evening_gains.WEATHER.values())), -1, 1)
        if made_at == 6:
            size = size + np.clip(w["since"].fillna(0).clip(-3, 3) @ np.array([today.WEIGHTS[c] for c in w["since"]]), -today.CAP, today.CAP)
        size, fixed = size.reindex(x.index).fillna(0).to_numpy(), w["corrections"].reindex(x.index).fillna(0).to_numpy()
        moved = {n: f + (size * (f["0.95"] - f["0.05"]).to_numpy() / 4)[:, None] + fixed for n, f in (sides | {n: e[n] for n in RIVALS.values()}).items()}
        if f"the mix {name}" in asked:
            out[f"the mix {name}"] = {"against today's way": compared("recent", moved["mix, moved"], moved["Gridcast"], made_at)}
        if name in asked:
            out[name] = {n: compared("recent", moved[name], moved[rival], made_at) for n, rival in RIVALS.items()}
    return out


def beside_combined(folder: Path) -> dict:
    """Would the later runs add to the forecast of record for 2027? Its forecasts of the recent days, with weights learnt month by month, are in
    ``folder`` as recent_21.parquet and recent_06.parquet. Two ways: move it by what the new run changes in the plain moved mix, or average the new run in."""
    x, out = world("recent")[0], {}
    for made_at, name in FRESH.items():
        now, e = pd.read_parquet(folder / f"recent_{made_at:02d}.parquet").reindex(x.index).set_axis(NAMES, axis=1), evenings("recent", made_at)
        c = kept()["choose"][name]
        new = with_fresh("recent", made_at, tuple(c["fading weights, on all three years"]) if c["chosen"] == "fading weights" else None)
        moved = pd.DataFrame(np.sort((now + (new - e["mix, moved"])).to_numpy(), axis=1), x.index, NAMES)
        fresh = run_of(name, x.index)
        out[name] = {"the combined forecast, next to the plain moved mix": compared("recent", now, e["mix, moved"], made_at), "moved by the same difference": compared("recent", moved, now, made_at)}
        out[name] |= {f"the new run averaged in, weight {w}": compared("recent", mean([now, fresh], [1 - w, w]), now, made_at) for w in (0.1, 0.2, 0.33)}
    return out


def together() -> dict:
    """Everything that passed, as one forecast: Chronos reads 44 months at 10:00, the mix is moved at 21:00, and Chronos runs again at 06:00, there
    with 22 months. The hours the gains learn from before a span have only the forecasts with 22 months. A description: the parts were picked on these years."""
    kinds, out = kept()["verdicts"], {}
    for when in ("judge", "recent"):
        x, made = world(when)
        longer = run_of(kept()["choose"]["better fed"]["chosen"], x.index)
        ten = mix(made, series=longer.where(longer.notna(), made[SERIES])) if kinds["better fed"] != "dropped" else mix(made)
        new = {10: ten} | {h: with_fresh(when, h) if kinds[name] != "dropped" else later(x, ten, h, when) for h, name in FRESH.items()}
        out[when] = {f"at {h:02d}:00": {"against today's way": compared(when, f, made["Gridcast"] if h == 10 else evenings(when, h)["Gridcast"], h),
                                        "against the mix, moved": compared(when, f, mix(made) if h == 10 else evenings(when, h)["mix, moved"], h)} for h, f in new.items()}
    return out


def questions(when: str, chosen: dict) -> dict[str, dict]:
    """The chosen forms on a span not used to choose them. ``chosen`` holds the ideas asked about."""
    x, made = world(when)
    now, out = mix(made), {}  # at 21:00 and 06:00 the mix itself is a question too: no later forecast was ever made from it
    for made_at, name in FRESH.items():
        e, form = evenings(when, made_at), chosen.get(name, {}).get("chosen")
        if f"the mix {name}" in chosen:
            out[f"the mix {name}"] = {"against today's way": compared(when, e["mix, moved"], e["Gridcast"], made_at)}
        if form:
            new = with_fresh(when, made_at, tuple(chosen[name]["fading weights, on all three years"]) if form == "fading weights" else None)
            out[name] = {n: compared(when, new, e[rival], made_at) for n, rival in RIVALS.items()}
    if chosen.get("better fed", {}).get("chosen"):
        out["better fed"] = {"against the mix": compared(when, mix(made, series=run_of(chosen["better fed"]["chosen"], x.index)), now)}
    if chosen.get("second pretrained model", {}).get("chosen"):
        out["second pretrained model"] = {"against the mix": compared(when, mix(made, series=pair(when, chosen["second pretrained model"]["chosen"])), now)}
    way = chosen.get("taught on all zones", {}).get("chosen")
    files = sorted((HOME / "networks" / way).glob(f"{az.CITY} *.parquet")) if way else []
    if way and (when == "judge" or any(p.stem[-7:-3] == "2025" for p in files)):
        net = pd.concat([pd.read_parquet(p) for p in files]).reindex(x.index)
        out["taught on all zones"] = {"against the mix": compared(when, mix(made, network=net), now), "by itself, against the network as it is": compared(when, net, made[MEMBERS[1]])}
    return out


def verdicts(judged: dict, recent: dict) -> dict[str, str]:
    """The rule on the page. ``by itself`` comparisons decide nothing. Nobody knows what the second model learnt from, so it is never "shown"."""
    out = {}
    for name, tables in judged.items():
        a = [t for n, t in tables.items() if n.startswith("against")]
        b = [t for n, t in recent.get(name, {}).items() if n.startswith("against")]
        if not b and all(t["statistic"] >= 1 for t in a):
            raise SystemExit(f"{name}: the recent days are missing")
        ahead = bool(b) and all(t["cut"][0] > 0 for t in a + b)
        calm = all(t["June to August"]["cut"][2] > 0 for t in a + b)
        if name != "second pretrained model" and ahead and calm and all(t["statistic"] >= 2.5 for t in a) and all(t["June to August"]["cut"][0] >= 0 for t in a + b):
            out[name] = "shown"
        elif ahead and calm and all(t["statistic"] >= 1 for t in a):
            out[name] = "taken along"
        else:
            out[name] = "dropped"
    return out


def report(out: dict, prefix: str = "") -> None:
    for name, t in out.items():
        if isinstance(t, dict) and "statistic" in t:
            say(f"{prefix}{name}", t)
        elif isinstance(t, dict):
            report(t, f"{prefix}{name}: ")
        elif name in ("chosen", "mean cut", "zones it helps", "misses alike"):
            print(f"{prefix}{name}: {t}", flush=True)


def jobs_of(when: str, chosen: dict) -> list[tuple[str, str, str, str, int]]:
    """What ``series judge`` and ``series recent`` have to make."""
    form = {q: c["chosen"] for q, c in chosen.items() if c["chosen"]}
    settings = [n for n in FRESH.values() if n in form] + [form[q] for q in ("better fed", "second pretrained model") if q in form]
    years, first, last = ("first", "2005-01", "2008-12") if when == "judge" else ("recent", "2025-01", "2026-11")
    again = [("as now", "first", "2005-01", "2006-12", 1)] if when == "judge" else []  # with the better stand-in for the load before 31 January 2005
    return again + [(s, years, first, last, 1) for s in settings]


if __name__ == "__main__":
    HOME.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1:]
    if what == ["series", "choose"]:
        series(CHOOSE)
    elif what == ["series", "adjusted"]:
        series([(s, "old", "2012-01", "2014-12", 3) for s in ADJUSTED_PAIR])
    elif what == ["adjusted"]:
        record("second model with its makers' adjustments", choose_series(ADJUSTED_PAIR))
        report(kept()["second model with its makers' adjustments"])
    elif what == ["together"]:
        record("everything that passed, together", together())
        report(kept()["everything that passed, together"])
    elif what == ["networks", "choose"]:
        networks([*ZONE_WAYS], SPARSE, [*az.ZONES])
    elif what in (["series", "judge"], ["series", "recent"]):
        series(jobs_of(what[1], kept()["choose"]))
    elif what == ["series", "faults"]:
        series([(n + fault, "old", "2012-01", "2014-12", 3) for fault in (SPOILT, MISSING) for n in FRESH.values()])
    elif what == ["faults"]:
        record("faulty load", faults())
        report(kept()["faulty load"])
    elif what[:1] == ["news"]:
        once("recent days with the evening's weather news", with_news(what[1:] or [f"the mix {n}" for n in FRESH.values()] + [n for n in FRESH.values() if kept()["choose"][n]["chosen"]]))
        report(kept()["recent days with the evening's weather news"])
    elif what[:1] == ["combined"] and len(what) == 2:
        once("beside the forecast of record for 2027", beside_combined(Path(what[1])))
        report(kept()["beside the forecast of record for 2027"])
    elif what in (["networks", "judge"], ["networks", "recent"]):
        years, first, last = ("first", "2005-01", "2008-12") if what[1] == "judge" else ("recent", "2025-01", "2026-11")
        networks([kept()["choose"]["taught on all zones"]["chosen"]], [str(m) for m in pd.period_range(first, last, freq="M")], [az.CITY], years)
    elif what == ["weather"]:
        record("weather", weather())
        print(json.dumps(kept()["weather"], indent=1))
    elif what[:1] == ["choose"]:
        for name in what[1:] or IDEAS:
            once("choose", {name: IDEAS[name]()})
        report(kept()["choose"])
    elif what[:1] in (["judge"], ["recent"]):
        asked = {f"the mix {n}": {} for n in FRESH.values()} | kept()["choose"]  # the mix carried on needs no choice
        once(what[0], questions(what[0], {n: asked[n] for n in what[1:] or asked}))
        report(kept()[what[0]])
        if what[0] == "recent":
            record("verdicts", verdicts({n: t for n, t in kept()["judge"].items() if n in kept()["recent"]}, kept()["recent"]))
            print(kept()["verdicts"])
    else:
        raise SystemExit(__doc__)
