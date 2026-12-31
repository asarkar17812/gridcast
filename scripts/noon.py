"""Is a forecast of the rest of the day, brought up to date at noon, better than that of 06:00 and than NYISO's forecast brought up to
date at noon as well? The plan and the results are in docs/noon_forecast.md.

    python scripts/noon.py develop    the choices, on 2012 to 2019, with 2011 to learn from as well
    python scripts/noon.py judge      once: the two questions on February 2005 to 2008, with every number learnt from 2011 to 2019
    python scripts/noon.py checked    what an independent check asked for afterwards: stronger rivals, and bad meter readings
    python scripts/noon.py recent     after that: the same numbers on 2025 and January to November 2026, on top of the forecasts as they run now

Needs ``scripts/old_years.py download`` and ``build``, ``scripts/structure.py fit 2011-01 2019-12``, ``scripts/first_years.py download``,
``inputs`` and ``forecasts``, and for ``recent`` what scripts/evening_hourly.py needs. Results go to data/audit/noon.json: cuts, and losses
and errors in MW, none of NYISO's values.
"""
from __future__ import annotations

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import evening_hourly  # noqa: E402
import first_years  # noqa: E402
import heavy_weather  # noqa: E402
import same_day  # noqa: E402
import structure  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast import evening_gains, today  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

DAY = pd.Timedelta(days=1)
AUDIT = bronze.ROOT / "data" / "audit" / "noon.json"
FITS_RECENT = bronze.ROOT / "data" / "research" / "forecasts_recent.parquet"
MADE_AT, LAST_KNOWN = 12, 10  # New York time; load for an hour counts as known two hours after it starts
HOURS = range(13, 24)  # an hour counts only if it begins after the forecast is saved, some minutes after noon
LEARNT, CHOSEN_ON = ("2011-01", "2019-12"), "2012-01-01"
JUDGED = ("2005-02-08", "2008-12-31")  # from 31 January 2005 the city has a load of its own, and a week before is needed

# Settings, chosen on 2012 to 2019
PENALTY, CAP = 30.0, 3.0
WIDTHS = np.round(np.arange(0.3, 1.61, 0.05), 2)  # factors tried on the range

# The rule
LEAST, BOUNDARY = 0.05, 2.242  # 2.5% shared by two questions
SEASONS = {"December to February": (12, 1, 2), "March to May": (3, 4, 5), "June to August": (6, 7, 8), "September to November": (9, 10, 11)}


# --- the update ------------------------------------------------------------------


def quarters(f: pd.DataFrame) -> pd.Series:
    return (f.iloc[:, -1] - f.iloc[:, 0]) / 4


def without_jumps(miss: pd.DataFrame, most: tuple[float, float]) -> pd.DataFrame:
    """The misses of today without a bad meter reading at 09:00 or 10:00. If the miss jumps between the two by more than is believed, the one
    further from the median of 06:00 to 08:00 counts as missing and takes the miss of the hour before. ``most``: the largest jumps believed
    over one hour, and over two if 09:00 is missing. Asked for by the review, after the judging."""
    out = miss.loc[:, :LAST_KNOWN].ffill(axis=1).fillna(0.0)
    usual, there = out.loc[:, 6:8].median(axis=1), miss[9].notna()
    jump = (out[10] - out[9]).abs() > np.where(there, *most)
    nine = jump & there & ((out[9] - usual).abs() > (out[10] - usual).abs())
    out[10] = out[10].where(~jump | nine, out[9])
    out[9] = out[9].where(~nine, out[8])
    return out


def seen(miss: pd.DataFrame, how: str = "four numbers") -> np.ndarray:
    """What is known at noon of a forecast's misses today, a row a day: the mean of the hours from 00:00 to 05:00, that of 06:00 to 08:00,
    09:00 and 10:00. An hour without a miss takes that of the hour before."""
    known = miss.loc[:, :LAST_KNOWN].ffill(axis=1).fillna(0.0)
    if how == "every hour":
        return known.to_numpy()
    if how == "none":  # only the range changes
        return np.zeros((len(known), 0))
    if how == "last hour":
        return known[[LAST_KNOWN]].to_numpy()
    return np.column_stack([known.loc[:, :5].mean(axis=1), known.loc[:, 6:8].mean(axis=1), known[9], known[10]])


def place(x: pd.DataFrame, table: pd.DataFrame) -> np.ndarray:
    """A table of days by hours as one value for every row of ``x``. Hours before noon get none."""
    return pd.Series(table.stack(future_stack=True).reindex(pd.MultiIndex.from_arrays([x["local_day"], x["local_hour"]])).to_numpy(), index=x.index).fillna(0.0).to_numpy()


def weights(x: pd.DataFrame, start: pd.DataFrame, past: np.ndarray, how: str) -> dict[int, np.ndarray]:
    """For each hour left an intercept and a share of each number that is known, learnt from the days ``past``."""
    miss, size = structure.by_day(x, same_day.misses(x, start)), structure.by_day(x, quarters(start))
    z, out = seen(miss, how), {}
    for h in range(MADE_AT, 24):
        ok = past & miss[h].notna().to_numpy()
        out[h] = structure.gains(z[ok], miss.loc[ok, h].to_numpy(), size.loc[ok, h].to_numpy(), PENALTY)
    return out


def moves(x: pd.DataFrame, start: pd.DataFrame, table: dict[int, np.ndarray], how: str, most: tuple[float, float] | None = None) -> pd.DataFrame:
    miss = structure.by_day(x, same_day.misses(x, start))
    z = seen(without_jumps(miss, most) if most else miss, how)
    return pd.DataFrame({h: np.clip(g[0] + z @ g[1:], -CAP, CAP) for h, g in table.items()}, index=miss.index)


def narrowed(f: pd.DataFrame, x: pd.DataFrame, factor: dict[int, float]) -> pd.DataFrame:
    middle, c = f.iloc[:, [ls.MIDDLE]].to_numpy(), x["local_hour"].map(factor).fillna(1.0).to_numpy()[:, None]
    return pd.DataFrame(middle + c * (f.to_numpy() - middle), index=f.index, columns=f.columns)


def width_losses(x: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    """The range loss of every usable hour from 12:00 on, with the range multiplied by each factor of ``WIDTHS``."""
    k = (ls.usable(x) & (x["local_hour"] >= MADE_AT)).to_numpy()
    q, load = f.to_numpy()[k], x["load"].to_numpy()[k]
    middle = q[:, [ls.MIDDLE]]
    return pd.DataFrame({c: ls.pinball(load, middle + c * (q - middle)) for c in WIDTHS}, index=x.index[k])


def best_widths(x: pd.DataFrame, losses: pd.DataFrame, rows: np.ndarray) -> dict[int, float]:
    """The factor on the range that did best in each hour of the day, on ``rows``."""
    past = losses[pd.Series(rows, index=x.index).loc[losses.index].to_numpy()]
    return past.groupby(x["local_hour"].loc[past.index]).mean().idxmin(axis=1).astype(float).to_dict()


def month_by_month(x: pd.DataFrame, start: pd.DataFrame, how: str = "four numbers", widths: bool = True) -> pd.DataFrame:
    """``start`` brought up to date at noon, refitted every month on the days that ended two days before it. For the years of the choices."""
    days, parts = pd.date_range(x["local_day"].iloc[0], x["local_day"].iloc[-1]), []
    span = pd.period_range(CHOSEN_ON, days[-1], freq="M")
    for m in span:
        moved = moves(x, start, weights(x, start, np.asarray(days < m.start_time - 2 * DAY), how), how)
        parts.append(moved[(moved.index >= m.start_time) & (moved.index <= m.end_time)])
    out = start.add(place(x, pd.concat(parts)) * quarters(start), axis=0)
    if not widths:
        return out
    day, done, losses = x["local_day"], out.copy(), width_losses(x, out)
    for m in span[3:]:
        now = ((day >= m.start_time) & (day <= m.end_time)).to_numpy()
        factor = best_widths(x, losses, ((day >= CHOSEN_ON) & (day < m.start_time - 2 * DAY)).to_numpy())
        done[now] = narrowed(out[now], x[now], factor)
    return done


# --- the forecasts it starts from ---------------------------------------------------


def on_operator(x: pd.DataFrame, rule: pd.DataFrame, miss_from: int | None = None) -> pd.DataFrame:
    """NYISO's forecast with the ranges of the stronger simple rule; with ``miss_from`` moved by its mean miss from that hour to 10:00 today."""
    middle = x["iso"]
    if miss_from is not None:
        miss = (x["load"] - x["iso"]).where(ls.usable(x) & x["local_hour"].between(miss_from, LAST_KNOWN))
        middle = middle + miss.groupby(x["local_day"]).transform("mean").fillna(0.0)
    return rule.add(middle - rule.iloc[:, ls.MIDDLE], axis=0)


def old_years() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    parts = structure.old_parts(*LEARNT)
    base = structure.mix(parts, structure.PLAIN)
    return structure.old_inputs().loc[base.index], base, parts["simple rule"]


def earlier(x: pd.DataFrame, base: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The evening forecast and that of 06:00 from their load alone, refitted every month on the days before: in the form that runs now, and
    with a gain for every known hour, which was the stronger one on old years."""
    evening = structure.hourly_gain(x, base, 21)
    return {"evening": evening, "06:00": structure.corrected(x, evening, same_day.load_terms(x, evening, today.MADE_AT), today.CAP, today.MADE_AT), "06:00, a gain for every hour": structure.hourly_gain(x, base, today.MADE_AT)}


# --- scores --------------------------------------------------------------------------


def scored(x: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    k = x["local_hour"].isin(HOURS)
    return heavy_weather.losses(x[k], f[k])


def day_sets(x: pd.DataFrame) -> dict[str, pd.DatetimeIndex]:
    days = pd.DatetimeIndex(x["local_day"].unique())
    peak = x.groupby("local_day")["iso"].max()
    busy = peak.index[peak >= peak.quantile(0.95)]
    return {"all days": days} | {s: days[days.month.isin(m)] for s, m in SEASONS.items()} | {"5% of days forecast highest": pd.DatetimeIndex(busy)} | {str(y): days[days.year == y] for y in sorted(set(days.year))}


def against(x: pd.DataFrame, new: pd.DataFrame, old: pd.DataFrame) -> dict:
    """The new forecast against an old one on 13:00 to 23:00, by case and by hours ahead."""
    a, b, hour = scored(x, new), scored(x, old), x["local_hour"]
    out = heavy_weather.compare(x, [(a, b)], day_sets(x))
    for name, (first, last) in {"13:00 to 15:00": (13, 15), "16:00 to 19:00": (16, 19), "20:00 to 23:00": (20, 23)}.items():
        k = hour.reindex(a.index).between(first, last)
        out[name] = heavy_weather.compare(x, [(a[k], b[k])], {"all days": pd.DatetimeIndex(x["local_day"].unique())})["all days"]
    return out


def show(name: str, r: dict) -> None:
    print(f"\n{name}")
    heavy_weather.show_days(r)


def record(name: str, result: dict) -> None:
    whole = json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}
    whole[name] = result
    AUDIT.write_text(json.dumps(whole, indent=1) + "\n", encoding="utf-8", newline="\n")


# --- the choices, on 2012 to 2019 -------------------------------------------------------


def develop() -> None:
    x, base, rule = old_years()
    known, operator = earlier(x, base), on_operator(x, rule)
    known |= {"operator": operator, "operator, mean miss of today": on_operator(x, rule, 0), "operator, miss of the last hour": on_operator(x, rule, LAST_KNOWN), "forecast of 10:00": base}
    known["operator, miss of the last hour, narrowed"] = month_by_month(x, known["operator, miss of the last hour"], "none")
    for how in ("last hour", "four numbers", "every hour"):
        known[f"noon, {how}"] = month_by_month(x, known["06:00"], how)
        known[f"operator, {how}"] = month_by_month(x, operator, how)
    known["noon, four numbers, ranges as they were"] = month_by_month(x, known["06:00"], widths=False)
    known["noon on the other 06:00"] = month_by_month(x, known["06:00, a gain for every hour"])
    rows = x["local_day"] >= CHOSEN_ON
    x, known = x[rows], {k: f[rows] for k, f in known.items()}
    table = {k: {"range loss, MW": float(s["range"].mean()), "mean error, MW": float(s["error"].mean())} for k, s in ((k, scored(x, f)) for k, f in known.items())}
    out = {"13:00 to 23:00": table, "noon against 06:00": against(x, known["noon, four numbers"], known["06:00"]), "noon against the operator's forecast at noon": against(x, known["noon, four numbers"], known["operator, four numbers"])}
    record("2012 to 2019, chosen on", out)
    print(pd.DataFrame(table).T.sort_values("range loss, MW").round(2).to_string())
    for name in list(out)[1:]:
        show(name, out[name])


# --- the numbers, fitted once on 2011 to 2019, and the forecasts made with them ----------------


def fixed(x: pd.DataFrame, base: pd.DataFrame, rule: pd.DataFrame) -> dict:
    """Every number that the judged forecasts use. Each step is learnt on top of forecasts that had not seen the day: of the step
    before it refitted month by month. 2011 is left out of all but the first, because nothing came before it."""
    miss, size = structure.by_day(x, same_day.misses(x, base)), structure.by_day(x, quarters(base))
    known, out = structure.known(miss, 21), {"evening": {}}
    for h in range(24):
        ok = miss[h].notna()
        out["evening"][h] = structure.gains(known[ok].to_numpy(), miss.loc[ok, h].to_numpy(), size.loc[ok, h].to_numpy(), structure.PENALTY[21])
    late, rows = (x["local_day"] >= CHOSEN_ON).to_numpy(), pd.date_range(x["local_day"].iloc[0], x["local_day"].iloc[-1]) >= CHOSEN_ON
    before = earlier(x, base)
    terms = same_day.load_terms(x, before["evening"], today.MADE_AT)
    k = late & (ls.usable(x) & (x["local_hour"] >= today.MADE_AT)).to_numpy()
    a = terms.fillna(0).clip(-3, 3).to_numpy()[k]
    out["06:00"] = dict(zip(terms, np.linalg.solve(a.T @ a + structure.RIDGE * np.eye(a.shape[1]), a.T @ same_day.misses(x, before["evening"]).to_numpy()[k])))
    for name, start in (("noon", before["06:00"]), ("operator at noon", on_operator(x, rule))):
        unseen = month_by_month(x, start, widths=False)
        out[name] = {"shares": weights(x, start, rows, "four numbers"), "widths": best_widths(x, width_losses(x, unseen), late)}
    return out


def shifted(x: pd.DataFrame, start: pd.DataFrame, numbers: dict, most: tuple[float, float] | None = None) -> pd.DataFrame:
    """``start`` moved at noon by today's misses with fixed numbers, its ranges as wide as they were. ``most`` as in ``without_jumps``."""
    return start.add(place(x, moves(x, start, numbers["shares"], "four numbers", most)) * quarters(start), axis=0)


def at_noon(x: pd.DataFrame, start: pd.DataFrame, numbers: dict, most: tuple[float, float] | None = None) -> pd.DataFrame:
    """``start`` brought up to date at noon with fixed numbers."""
    return narrowed(shifted(x, start, numbers, most), x, numbers["widths"])


def with_numbers(x: pd.DataFrame, base: pd.DataFrame, numbers: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The evening forecast and that of 06:00, from load alone."""
    known = structure.known(structure.by_day(x, same_day.misses(x, base)), 21)
    move = pd.DataFrame({h: np.clip(g[0] + known.to_numpy() @ g[1:], -CAP, CAP) for h, g in numbers["evening"].items()}, index=known.index)
    evening = base.add(place(x, move) * quarters(base), axis=0)
    return evening, structure.published(x, evening, same_day.load_terms(x, evening, today.MADE_AT), numbers["06:00"], today.CAP, today.MADE_AT)


def readable(numbers: dict) -> dict:
    """The numbers of the noon forecast and of the operator's rule, rounded, for the page."""
    return {n: {"shares": {h: [round(float(v), 3) for v in g] for h, g in numbers[n]["shares"].items()}, "widths": numbers[n]["widths"]} for n in ("noon", "operator at noon")}


# --- the held-back years ----------------------------------------------------------------


def first_years_forecasts() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Inputs, forecast of 10:00 and stronger simple rule from ``JUDGED[0]`` less nine days, so that a week of misses is known."""
    x, f = first_years.inputs(), first_years.forecasts()
    parts = {p: f[[c for c in f if c.startswith(f"{p}|")]].set_axis(ls.LEVELS, axis=1) for p in (*structure.PLAIN, "simple rule")}
    k = f.index[(x["local_day"].reindex(f.index) >= first_years.ALONE) & (x["local_day"].reindex(f.index) <= JUDGED[1])]
    return x.loc[k], structure.mix({p: q.loc[k] for p, q in parts.items()}, structure.PLAIN), parts["simple rule"].loc[k]


def passed(r: dict) -> bool:
    """The rule for one question."""
    whole = r["all days"]
    return bool(whole["cut"][0] >= LEAST and whole["statistic"] >= BOUNDARY and all(r[s]["cut"][0] > 0 for s in SEASONS))


SAME_WAY, SIMPLE = "the operator's forecast, brought up to date in the same way", "the operator's forecast plus its mean miss of today"


def rivals(x: pd.DataFrame, rule: pd.DataFrame, numbers: dict) -> dict[str, pd.DataFrame]:
    """NYISO's forecast brought up to date at noon: as Gridcast's is, and by its mean miss of today alone, the simple rule of 06:00."""
    return {SAME_WAY: at_noon(x, on_operator(x, rule), numbers["operator at noon"]), SIMPLE: on_operator(x, rule, 0)}


def inside(x: pd.DataFrame, f: pd.DataFrame) -> float:
    """Share of the hours scored that lie within the 90% range."""
    k = (x["local_hour"].isin(HOURS) & ls.usable(x)).to_numpy()
    load = x["load"].to_numpy()[k]
    return float(((load >= f.iloc[:, 0].to_numpy()[k]) & (load <= f.iloc[:, -1].to_numpy()[k])).mean())


def judge() -> None:
    name = "2005 to 2008, judged once"
    if AUDIT.exists() and name in json.loads(AUDIT.read_text(encoding="utf-8")):
        sys.exit("These years have been judged. The result is in data/audit/noon.json.")
    numbers = fixed(*old_years())
    x, base, rule = first_years_forecasts()
    evening, morning = with_numbers(x, base, numbers)
    f = {"noon": at_noon(x, morning, numbers["noon"]), "06:00": morning, "evening": evening, "noon, ranges as they were": shifted(x, morning, numbers["noon"])} | rivals(x, rule, numbers)
    rows = x["local_day"] >= JUDGED[0]
    x, f = x[rows], {k: v[rows] for k, v in f.items()}
    out = {"numbers": readable(numbers), "questions": {}, "beside them": {}}
    for question, old in {"A. noon against 06:00": "06:00", f"B. noon against {SAME_WAY}": SAME_WAY}.items():
        r = against(x, f["noon"], f[old])
        out["questions"][question] = {"passed": passed(r), "days": r}
        show(f"{question}: {'PASSED' if passed(r) else 'not passed'}", r)
    for old in (SIMPLE, "evening", "noon, ranges as they were"):
        out["beside them"][f"noon against {old}"] = r = against(x, f["noon"], f[old])
        show(f"noon against {old}", r)
    out["share of hours inside the 90% range"] = {k: inside(x, v) for k, v in f.items()}
    print(out["share of hours inside the 90% range"])
    record(name, out)


# --- asked for by the independent check, after the judging ---------------------------------------


def largest_jumps(x: pd.DataFrame, start: pd.DataFrame) -> tuple[float, float]:
    """Of the days from 2012 to 2019, 999 in 1,000 had smaller jumps to 10:00 from 09:00, and from 08:00. Rounded up to a tenth."""
    known = structure.by_day(x, same_day.misses(x, start)).loc[CHOSEN_ON:, :LAST_KNOWN].ffill(axis=1).fillna(0.0)
    return tuple(float(np.ceil((known[10] - known[h]).abs().quantile(0.999) * 10) / 10) for h in (9, 8))


FAULTS = {
    "none": lambda load, hour, nine: load,
    "09:00 missing": lambda load, hour, nine: load.where(hour != 9),
    "10:00 missing": lambda load, hour, nine: load.where(hour != 10),
    "09:00 and 10:00 missing": lambda load, hour, nine: load.where(~hour.isin([9, 10])),
    "09:00 reads 5% too high": lambda load, hour, nine: load.where(hour != 9, load * 1.05),
    "10:00 reads 5% too high": lambda load, hour, nine: load.where(hour != 10, load * 1.05),
    "10:00 repeats 09:00": lambda load, hour, nine: load.where(hour != 10, nine),
    "09:00 reads zero": lambda load, hour, nine: load.where(hour != 9, 0.0),
    "10:00 reads zero": lambda load, hour, nine: load.where(hour != 10, 0.0),
}


def checked() -> None:
    old, (x, base, rule) = old_years(), first_years_forecasts()
    numbers, rows, out = fixed(*old), x["local_day"] >= JUDGED[0], {"stronger rivals": {}, "faults, range loss in MW": {}}
    _, morning = with_numbers(x, base, numbers)
    noon, now = at_noon(x, morning, numbers["noon"]), x[rows]
    # the stronger simple rule in place of NYISO's forecast: with the noon step alone, and with all three steps of Gridcast's own
    own = fixed(old[0], old[2], old[2])
    alone = {"shares": weights(old[0], old[2], pd.date_range(old[0]["local_day"].iloc[0], old[0]["local_day"].iloc[-1]) >= CHOSEN_ON, "four numbers")}
    alone["widths"] = best_widths(old[0], width_losses(old[0], month_by_month(old[0], old[2], widths=False)), (old[0]["local_day"] >= CHOSEN_ON).to_numpy())
    for name, f in {"the stronger simple rule, brought up to date at noon": at_noon(x, rule, alone), "the stronger simple rule, brought up to date in the evening, at 06:00 and at noon": at_noon(x, with_numbers(x, rule, own)[1], own["noon"])}.items():
        out["stronger rivals"][name] = r = against(now, noon[rows], f[rows])
        show(f"noon against {name}: {'passes' if passed(r) else 'does not pass'}", r)
    most = largest_jumps(old[0], earlier(old[0], old[1])["06:00"])
    out["largest jumps believed, over one hour and over two"] = list(most)
    nine = x["local_day"].map(x[x["local_hour"] == 9].groupby("local_day")["load"].first())
    loss = lambda f: float(scored(now, f[rows])["range"].mean())  # noqa: E731
    print(f"\nlargest jumps believed {most}; range loss of 06:00 {loss(morning):.2f} MW")
    for name, change in FAULTS.items():
        seen_load = x.assign(load=change(x["load"], x["local_hour"], nine))
        k = structure.by_day(x, same_day.misses(seen_load, morning))
        acted = float((without_jumps(k, most)[[9, 10]] != k.loc[:, :LAST_KNOWN].ffill(axis=1).fillna(0.0)[[9, 10]]).where(k[[9, 10]].notna(), False).any(axis=1).mean())
        two = [loss(at_noon(seen_load, morning, numbers["noon"], m)) for m in (None, most)]
        out["faults, range loss in MW"][name] = {"as judged": two[0], "with the check on jumps": two[1], "share of days it acts on": acted}
        print(f"    {name:26s} as judged {two[0]:7.2f}  with the check {two[1]:6.2f}  acts on {acted:.1%} of days")
    record("2005 to 2008, asked for by the check", out)


# --- 2025 and 2026, seen many times ----------------------------------------------------------


def recent() -> None:
    """The same numbers from 2011 to 2019, on top of the forecast of 06:00 as it runs now, with its weather news. It confirms nothing."""
    numbers, w = fixed(*old_years()), evening_hourly.world()
    now = {"known": evening_gains.KNOWN, "gains": {h: list(evening_gains.GAINS[h]) for h in range(24)}, "weather": evening_gains.WEATHER, "same day": today.WEIGHTS}
    x, (evening, morning) = w["x"], evening_hourly.with_fixed_numbers(w, now)
    k = x["local_day"] >= "2025-01-01"
    x, morning = x[k], morning[k]
    simple = pd.read_parquet(FITS_RECENT).filter(like="simple rule|").set_axis(ls.LEVELS, axis=1).reindex(x.index)
    noon, out = at_noon(x, morning, numbers["noon"]), {}
    warned = x["local_day"].isin(heavy_weather.day_sets(x)["heavy weather"])
    for old, f in ({"06:00": morning} | rivals(x, simple, numbers)).items():
        out[f"noon against {old}"] = r = against(x, noon, f)
        r["days with a weather warning"] = against(x[warned], noon[warned], f[warned])["all days"]
        show(f"noon against {old}", r)
    out["share of hours inside the 90% range"] = {"06:00": inside(x, morning), "noon": inside(x, noon)}
    print(out["share of hours inside the 90% range"])
    record("2025 and January to November 2026, seen before", out)


if __name__ == "__main__":
    jobs = {"develop": develop, "judge": judge, "checked": checked, "recent": recent}
    if len(sys.argv) != 2 or sys.argv[1] not in jobs:
        sys.exit(__doc__)
    jobs[sys.argv[1]]()
