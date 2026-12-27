"""The two candidates with a fresher weather bulletin, made again from saved files and compared with the forecasts they change.

The candidates and the rule were fixed before the first day of 2027: docs/fresher_bulletin_2027.md.

    python scripts/compare_fresher.py --check            the evening and same-day forecasts, made again with their own bulletins and weights: are they the saved ones?
    python scripts/compare_fresher.py --interim          January to April 2027, from 1 May 2027: labelled interim, deciding and keeping nothing
    python scripts/compare_fresher.py --score            once, from 1 March 2028, after the final score of the 2027 test
    python scripts/compare_fresher.py --score --second   once, from 1 March 2029, if the first look left it open

``--check`` makes no candidate and scores nothing, so it may be run at any time. It shows that the way a forecast is made again
here gives the forecast that was saved. A candidate is then the same steps with the fresher bulletin and the candidate's weights.
Which days count, and which load they are scored with, is decided as in scripts/compare_evening.py and scripts/compare_today.py.
The result is written to data/audit/fresher_2027.json (or 2028) before anything is shown.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
import compare_2027 as c  # noqa: E402
import compare_evening as ce  # noqa: E402
import compare_today as ct  # noqa: E402
import fresher_bulletin as fb  # noqa: E402
import live_report  # noqa: E402
from gridcast import evening, evening_run, fresher, live, today, today_run  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast import rain_snow_sun as rss  # noqa: E402
from gridcast.ingestion import bronze, bulletin, nyiso, weather  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
TOGETHER, ENOUGH, FRESH_ENOUGH = 1.3, 300, 270
CANDIDATE, FORECAST = "candidate", "forecast"
# the files a candidate is made with: the checksums on the page
FILES = {"fresher.py": "b0e4faf3fc389d50321106c233c9bb37d9d6333f5b695e0012ea0942e50e3b03",
         "evening.py": "f9e05744b2695ed9111f96158e447c58152a662743059dfbcd058afad08591c8",
         "today.py": "47f0c29cdd107e79722d6376a599fb845d69b18d1406cd5f53969bb76e709654",
         "mild_day.py": "9b7579abb38f8a704cfaa03eb6dc9ff9398998095359508bf15645bfe6c6e778",
         "rain_snow_sun.py": "97d6e35b5e87990e5feaf0c010dd0cc8555390be8c62538419376c60021df2e8",
         "load_inputs.py": "21e8f911c5c1136418f05075b869506cb6092c753c039d23fad8f4fe6cd3b05d",
         "timeutil.py": "28dddc6752e6e4bb25814ed8b6f627772b90b8a9f3af8f9c76e1052bb558087e",
         "ingestion/bulletin.py": "5c5dc0cfc04d64fb8fcaa1f9ee0899b7f123adf818a7ba5032835c9a89fbccee",
         "ingestion/weather.py": "e09920a8814be0222245e1b6d256faea74ff3f4408aeff920f0d0097387b0aec"}


class Lost(Exception):
    """A file that a candidate needs can no longer be read."""


# --- saved files, by the checksums the ledgers name ---------------------------


def manifests(*programs: str) -> list[Path]:
    places = {"evening": evening_run.home() / "manifest.jsonl", "today": today_run.home() / "manifest.jsonl", "daily": bronze.manifest_path(weather.SOURCE)}
    return [places[p] for p in programs]


def kept_row(sha: str, *programs: str) -> dict:
    """The list entry of a kept download whose file still has this checksum."""
    for manifest in manifests(*programs):
        for _, row in bronze.read_jsonl(manifest):
            path = bronze.ROOT / row["path"]
            if row.get("sha256") == sha and path.exists() and live.sha(path.read_bytes()) == sha:
                return row
    raise Lost(f"no kept file with checksum {sha[:12]}")


def kept(sha: str, *programs: str) -> bytes:
    return (bronze.ROOT / kept_row(sha, *programs)["path"]).read_bytes()


def city_load(row: dict) -> pd.Series:
    """New York City's hourly load in a kept file of NYISO's."""
    table = nyiso.parse_month("load", row)
    return table[table["zone"] == "N.Y.C."].drop_duplicates("valid_time").set_index("valid_time")["value"].sort_index()


def saved_table(path: Path, sha: str) -> pd.DataFrame:
    """A saved forecast, if the file is the one with this checksum."""
    if not path.exists() or live.sha(path.read_bytes()) != sha:
        raise Lost(f"{path.name} is not the file with checksum {sha[:12]}")
    return pd.read_csv(path, index_col=0, parse_dates=True)


def saved_inputs(day: pd.Timestamp, sha: str) -> pd.DataFrame:
    x = evening_run.saved_inputs(day, {"inputs_sha256": sha})
    if x is None:
        raise Lost(f"the inputs of 10:00 for {day:%Y-%m-%d} are not the file with checksum {sha[:12]}")
    return x


def station(text: bytes) -> pd.DataFrame:
    return evening.station_weather(bulletin.parse(text))


def named(entry: dict, key: str) -> str:
    """The checksum a ledger line gives under ``key``. A line that does not say what it started from cannot be made again."""
    if key not in entry:
        raise Lost(f"the ledger line names no {key}")
    return entry[key]


# --- a forecast, or its candidate, made again ---------------------------------


def evening_again(day: pd.Timestamp, entry: dict, fresh: pd.DataFrame | None = None, formula=evening.forecast) -> pd.DataFrame:
    """The evening forecast for ``day`` from the files its ledger line names, as ``evening_run.make`` made it. With ``fresh``, the
    bulletin of 19:00 takes the place of the newer bulletin; with ``fresher.evening_forecast`` as ``formula`` it is the candidate."""
    saved = saved_table(live.file_of(f"{day:%Y-%m-%d}", "main"), named(entry, "morning_forecast_sha256"))
    x = saved_inputs(day, named(entry, "morning_inputs_sha256"))
    sky, changed = pd.DataFrame(columns=list(rss.FIELDS.values()), index=x.index[:0], dtype=float), None
    if "first_bulletin_sha256" in entry:  # without it the run had neither rain, snow and sun nor weather news
        first = kept(entry["first_bulletin_sha256"], "daily")
        sky = rss.hourly(rss.read(first), day)
        newer = fresh if fresh is not None else station(kept(entry["newer_bulletin_sha256"], "evening")) if "newer_bulletin_sha256" in entry else None
        if newer is not None:
            changed = evening.change(newer, station(first), day)
    so_far = float("nan")
    if "load_sha256" in entry:  # without it the run had no news from the load
        before = evening_run.saved_forecast(day - DAY)
        if before is None:
            raise Lost(f"the forecast of 10:00 for {day - DAY:%Y-%m-%d} is not the file the daily ledger names")
        load, hours = city_load(kept_row(entry["load_sha256"], "evening")), before[0].index
        local = load.index.tz_convert(EASTERN)
        load = load[(local.normalize().tz_localize(None) == day - DAY) & (local.hour <= evening.LAST_HOUR)]
        so_far = evening.so_far(load.reindex(hours).to_numpy(), evening_run.levels(before[0]), hours.tz_convert(EASTERN).hour)
    return pd.DataFrame(formula(x, evening_run.levels(saved), sky, changed, so_far), index=x.index, columns=ls.LEVELS)


def older_bulletin(day: pd.Timestamp, entry: dict) -> bytes | None:
    """The same-day forecast's older bulletin: the copy its line names, or else the copy that the evening forecast it started
    from names as its newer bulletin, if that is the bulletin which was six hours old at 21:00 the evening before."""
    if "older_bulletin_sha256" in entry:
        return kept(entry["older_bulletin_sha256"], "today", "evening")
    start = today_run.known_at(day - DAY, evening.MADE_AT)
    for line in evening_run.ledger():
        if line["day"] == f"{day:%Y-%m-%d}" and line["forecast_sha256"] == entry["evening_forecast_sha256"] and line.get("newer_bulletin_run") == f"{start:%Y-%m-%d %H:%M} UTC":
            return kept(line["newer_bulletin_sha256"], "evening")
    return None


def today_again(day: pd.Timestamp, entry: dict, fresh: pd.DataFrame | None = None, formula=today.forecast) -> pd.DataFrame:
    """The same-day forecast for ``day`` from the files its ledger line names, as ``today_run.make`` made it. With ``fresh``, the
    bulletin of 04:00 takes the place of the newer bulletin; with ``fresher.same_day_forecast`` as ``formula`` it is the candidate."""
    saved = saved_table(evening_run.file_of(f"{day:%Y-%m-%d}"), named(entry, "evening_forecast_sha256"))
    x = saved_inputs(day, named(entry, "morning_inputs_sha256"))
    hours = saved.index
    local = hours.tz_convert(EASTERN).hour
    so_far = late = float("nan")
    if "load_sha256" in entry:
        load = city_load(kept_row(entry["load_sha256"], "today"))
        so_far = today.so_far(load.reindex(hours).where(local <= today.LAST_KNOWN).to_numpy(), today_run.levels(saved), local)
    if "yesterday_evening_forecast_sha256" in entry and "yesterday_load_sha256" in entry:
        before = saved_table(evening_run.file_of(f"{day - DAY:%Y-%m-%d}"), entry["yesterday_evening_forecast_sha256"])
        load = city_load(kept_row(entry["yesterday_load_sha256"], "today"))
        late = today.late_yesterday(load.reindex(before.index).to_numpy(), today_run.levels(before), before.index.tz_convert(EASTERN).hour)
    newer = fresh if fresh is not None else station(kept(entry["newer_bulletin_sha256"], "today", "evening")) if "newer_bulletin_sha256" in entry else None
    older = older_bulletin(day, entry) if newer is not None else None
    changed = evening.change(newer, station(older), day) if older is not None else None
    rows = local >= today.MADE_AT
    return pd.DataFrame(formula(x[rows], today_run.levels(saved)[rows], changed, so_far, late), index=hours[rows], columns=ls.LEVELS)


# --- the check: are the forecasts made again the saved ones? -------------------


def first_lines(lines: list[tuple[bytes, dict]], file_of) -> dict[pd.Timestamp, dict]:
    """For each day, its first ledger line whose file is the one it names."""
    out = {}
    for _, e in lines:
        path = file_of(e["day"])
        if pd.Timestamp(e["day"]) not in out and path.exists() and live.sha(path.read_bytes()) == e["forecast_sha256"]:
            out[pd.Timestamp(e["day"])] = e
    return out


def check() -> dict:
    """How far each saved forecast is from the same forecast made again, in MW. Nothing is scored and no candidate is made."""
    out = {}
    for name, lines, file_of, again, prefix in (("evening forecast", bronze.read_jsonl(evening_run.ledger_path()), evening_run.file_of, evening_again, "evening"),
                                               ("same-day forecast", bronze.read_jsonl(today_run.ledger_path()), today_run.file_of, today_again, "today")):
        apart, lost = {}, {}
        for day, entry in first_lines(lines, file_of).items():
            saved = pd.read_csv(file_of(entry["day"]), index_col=0, parse_dates=True)[ct.names(prefix)].to_numpy()
            try:
                made = again(day, entry)
            except Lost as exc:
                lost[entry["day"]] = str(exc)
                continue
            apart[entry["day"]] = float(np.abs(made.to_numpy().round(2) - saved).max()) if made.shape == saved.shape else float("inf")
        out[name] = {"days made again": len(apart), "largest difference from the saved forecast, MW": max(apart.values(), default=None),
                     "days that differ by more than 0.01 MW": sorted(d for d, v in apart.items() if v > 0.01), "days with a file that cannot be read": lost}
    return out


# --- the fresher bulletin, when it counts -------------------------------------


def bulletins() -> "callable":
    """A function that gives Central Park's weather in the bulletin started at a given time, if it counts. Its text and upload
    time are taken together: as ``fresher_bulletin.py keep`` first saved them, or else as NOAA's archive gives them now."""
    store = fb.stored()

    def table(run: pd.Timestamp) -> pd.DataFrame | None:
        row = store.get(run)
        if row is None or "text" not in row:
            row = fb.fetch_one(run)  # NOAA's archive is asked; if it cannot be, the error stops everything
        if "text" not in row or not fresher.counts(run, pd.Timestamp(row["uploaded"])):
            return None
        try:
            return fb.read(row["text"])
        except (ValueError, KeyError):  # a text that cannot be read does not count
            return None

    return table


# --- forecasts and scores -----------------------------------------------------


def forecast_peak(day: pd.Timestamp) -> float:
    """NYISO's forecast peak for the day, from the saved file of 10:00: the load level of the day."""
    return float(pd.read_csv(live.file_of(f"{day:%Y-%m-%d}", "main"), index_col=0, parse_dates=True)["iso_forecast"].max())


def forecasts(which: str, days: list[pd.Timestamp], lines: dict, fresh_table) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], dict[str, str]]:
    """For the hours of ``days``: the day, NYISO's forecast peak, when the forecast was saved, whether the fresher bulletin counted
    and whether the daily run had a newer bulletin of its own; the candidate and the forecast it changes; and the days left out
    because a file the candidate needs cannot be read."""
    evening_one = which == "evening"
    info, parts, lost = [], {CANDIDATE: [], FORECAST: []}, {}
    for day in days:
        text, entry = f"{day:%Y-%m-%d}", lines[day][1]
        fresh = fresh_table(fresher.start(day - DAY, evening.MADE_AT) if evening_one else fresher.start(day, today.MADE_AT))
        saved = pd.read_csv((evening_run.file_of if evening_one else today_run.file_of)(text), index_col=0, parse_dates=True)
        own = saved[ct.names("evening" if evening_one else "today")].to_numpy()
        try:
            again = evening_again(day, entry) if evening_one else today_again(day, entry)  # the forecast itself, as a check of the steps
            made = evening_again(day, entry, fresh, fresher.evening_forecast) if evening_one else today_again(day, entry, fresh, fresher.same_day_forecast)
        except Lost as exc:
            lost[text] = str(exc)
            continue
        if again.shape != own.shape or np.abs(again.to_numpy().round(2) - own).max() > 0.01:
            lost[text] = "made again with its own bulletin and weights, the forecast is not the saved one"
            continue
        if list(saved.index) != list(made.index):
            raise ValueError(f"{text}: the candidate and the forecast have other hours")
        parts[CANDIDATE].append(made)
        parts[FORECAST].append(saved[ct.names("evening" if evening_one else "today")].set_axis(ls.LEVELS, axis=1))
        info.append(pd.DataFrame({"local_day": day, "peak": forecast_peak(day), "saved": pd.Timestamp(entry["made_at"]).tz_convert("UTC"), "fresh": fresh is not None,
                                  "own": "newer_bulletin_sha256" in entry}, index=saved.index))
    if not info:
        return pd.DataFrame(), {}, lost
    return pd.concat(info), {k: pd.concat(v) for k, v in parts.items()}, lost


def measured(which: str, info: pd.DataFrame, f: dict[str, pd.DataFrame], load: pd.Series) -> tuple[dict, pd.DataFrame, pd.Series, pd.Series]:
    """Scores and cuts that decide nothing, the hourly losses, each hour's day and whether the fresher bulletin counted on it.
    For the same-day candidate only the hours that began after the same-day forecast was saved, as for that forecast."""
    y = load.reindex(info.index)
    hours = (y.notna() & ~ls.frozen(info.index)).to_numpy()
    if which == "same-day":
        hours &= ct.after(info["saved"])
    y, day, peak, index = y[hours], info.loc[hours, "local_day"], info.loc[hours, "peak"], info.index[hours]
    q = {k: v[hours] for k, v in f.items()}
    losses = pd.DataFrame({k: ls.pinball(y.to_numpy(), v.to_numpy()) for k, v in q.items()}, index=index)
    cut = lambda m: ls.gain(losses[CANDIDATE].to_numpy()[m], losses[FORECAST].to_numpy()[m], index[m]) if m.any() else None  # noqa: E731
    cases = {name: cut((day.dt.month.map(ce.SEASONS) == name).to_numpy()) for name in dict.fromkeys(ce.SEASONS.values())}
    cases |= {name: cut((peak.ge(low) & peak.lt(high)).to_numpy()) for name, (low, high) in ce.LEVELS.items()}
    out = {"days": int(day.nunique()), "hours": len(y), "scores": {k: ls.summary(y, v) for k, v in q.items()},
           "cut with a 95% interval from resampled weeks": cut(np.ones(len(y), dtype=bool)), "cut by case": cases,
           "cut without the days on which the daily run had no newer bulletin of its own": cut(info.loc[hours, "own"].to_numpy())}
    return out, losses, day, info.loc[hours, "fresh"]


def judge(losses: pd.DataFrame, day: pd.Series, look: int, name: str) -> dict:
    a = c.passes(losses, day, CANDIDATE, FORECAST, 0.0, look, TOGETHER)
    if a["holds"]:
        said = f"better than the {name}: the fresher bulletin belongs in its next version"
    elif look == 2 or a["cut"] <= 0:
        said = ("no gain" if a["cut"] <= 0 else "not shown") + ": the candidate is dropped"
    else:
        said = "not shown, and the comparison runs on"
    return {"test": a, "answer": said, "open": said.endswith("runs on")}


def counting(which: str, first: pd.Timestamp, last: pd.Timestamp, today_is: pd.Timestamp) -> tuple[list[pd.Timestamp], dict, dict, pd.DataFrame]:
    """The days that count for the forecast the candidate changes, its ledger lines, what that forecast's own comparison leaves
    out, and the daily forecast's table of days."""
    if which == "evening":
        days, lines, left_out, _, table = ce.counting(first, last)
    else:
        days, lines, left_out, table = ct.counting(first, last, today_is)
    return days, lines, left_out, table


def one(which: str, look: int, first: pd.Timestamp, last: pd.Timestamp, today_is: pd.Timestamp, load_for, fresh_table, decide: bool, guard) -> dict:
    """One candidate against the forecast it changes. ``guard`` sees the daily forecast's table of days first, and stops
    everything if GitHub's lists of uploads could not be read."""
    name = f"{which} forecast"
    days, lines, left_out, table = counting(which, first, last, today_is)
    guard(table)
    info, f, lost = forecasts(which, days, lines, fresh_table)
    head = left_out | {"days left out because a file the candidate needs cannot be read": lost}
    if not len(info):
        return head | ({"answer": f"incomplete: 0 days in {2026 + look}, {ENOUGH} are needed", "open": False} if decide else {})
    out, losses, day, fresh = measured(which, info, f, load_for(table))
    year = pd.DatetimeIndex(day.unique()).year == 2026 + look
    with_fresh = pd.DatetimeIndex(day[fresh.to_numpy()].unique())
    counts = {"days": out["days"], "days on which the fresher bulletin counted": len(with_fresh)}
    if not decide:
        return head | counts | {k: v for k, v in out.items() if k != "days"}
    this_year, fresh_year = int(year.sum()), int((with_fresh.year == 2026 + look).sum())
    if this_year < ENOUGH or fresh_year < FRESH_ENOUGH:
        said = {"answer": f"incomplete: {this_year} days in {2026 + look} and {fresh_year} with the fresher bulletin, {ENOUGH} and {FRESH_ENOUGH} are needed", "open": False}
    else:
        said = judge(losses, day, look, name)
    return said | head | counts | {"deciding nothing": out}


def final_load(look: int, last: pd.Timestamp):
    """The load of the 2027 test's final score, with later months as published now for the second look, as in compare_evening.py."""
    final = json.loads((bronze.ROOT / "data" / "audit" / "load_2027.json").read_text(encoding="utf-8"))

    def load_for(table: pd.DataFrame) -> pd.Series:
        main = table[(table["set"] == "main") & table["day"].between(live_report.TEST[0], max(last, live_report.TEST[1]))]
        good = sorted(main.loc[main["does not count"] == "", "day"])
        gone = sorted(set(main.loc[main["does not count"].isin(["file is missing", "file does not match"]), "day"]) - set(good))
        in_2027 = lambda some: [f"{d:%Y-%m-%d}" for d in some if d <= live_report.TEST[1]]  # noqa: E731
        load = c.scored_load(in_2027(good), in_2027(gone), final)
        if look == 2:
            if not any(d > last - pd.Timedelta(days=31) for d in good):
                raise SystemExit("The daily run ended before December 2028, so there is no second look.")
            if c.files_changed(main):
                raise SystemExit("The frozen files changed before the end of 2028, so there is no second look.")
            later = c.without_stuck(live_report.actual_load(pd.Timestamp("2027-12-01"), last))
            load = pd.concat([load, later[later.index > load.index.max()]])
        return load

    return load_for


def interim(today_is: pd.Timestamp) -> None:
    """January to April 2027 with the load as published now. It decides nothing and is not kept."""
    first, last, from_day = ce.INTERIM
    if today_is < from_day:
        raise SystemExit(f"Not before {from_day:%d %B %Y}. Until then no candidate is made or scored.")
    load, fresh_table = c.without_stuck(live_report.actual_load(first - DAY, last)), bulletins()

    def guard(table: pd.DataFrame) -> None:
        if ce.unread(table):
            raise SystemExit("GitHub's list of uploads cannot be read in full. Try again later.")

    made = {which: one(which, 1, first, last, today_is, lambda _: load, fresh_table, False, guard) for which in ("evening", "same-day")}
    for which, out in made.items():
        print(f"INTERIM, {first:%d %B} to {last:%d %B %Y}, the {which} candidate against the {which} forecast: it decides nothing.")
        print(json.dumps(out, indent=1))


def still_running(which: str, last: pd.Timestamp) -> bool:
    """Was the forecast the candidate changes kept at its own first look, and did it run to December 2028?"""
    audit = bronze.ROOT / "data" / "audit" / ("evening_2027.json" if which == "evening" else "today_2027.json")
    if not audit.exists():
        raise SystemExit(f"The {which} forecast's own first look ({audit.name}) has not been made. Make it first.")
    kept_on = "dropped" not in json.loads(audit.read_text(encoding="utf-8"))["answer"]
    days = [pd.Timestamp(e["day"]) for e in (evening_run.ledger() if which == "evening" else today_run.ledger())]
    return kept_on and any(d > last - pd.Timedelta(days=31) for d in days)


def result(look: int, today_is: pd.Timestamp, before: dict | None = None) -> dict:
    """Both comparisons. Nothing is printed here. At the second look only a candidate that was left open is read again."""
    last, begins, weeks = c.LOOKS[look]
    load_for, fresh_table, out = final_load(look, last), bulletins(), {}

    def guard(table: pd.DataFrame) -> None:
        if ce.unread(table) and today_is < begins + live_report.PATIENCE:
            raise SystemExit("GitHub's list of uploads cannot be read in full. Try again later. After 30 days the lists saved on this computer decide, as for the final score.")

    for which in ("evening", "same-day"):
        if look == 2 and not before[which]["open"]:
            continue
        if look == 2 and not still_running(which, last):
            out[which] = {"answer": f"not shown: the {which} forecast was dropped or stopped before December 2028, so there is no second look", "open": False}
            continue
        out[which] = one(which, look, c.START, last, today_is, load_for, fresh_table, True, guard)
    versions = {p: live.version(p) for p in ("numpy", "pandas", "scipy")} | {"python": live.platform.python_version()}
    return {"look": look, "made_on": f"{today_is:%Y-%m-%d}", "weeks_in_period": weeks, "open": any(v["open"] for v in out.values())} | out | {"versions": versions}


def score(look: int) -> None:
    audit, today_is = bronze.ROOT / "data" / "audit", live.now().tz_localize(None).normalize()
    kept_file, first = audit / f"fresher_{2026 + look}.json", audit / "fresher_2027.json"
    if kept_file.exists():
        raise SystemExit(f"This was made on {json.loads(kept_file.read_text(encoding='utf-8'))['made_on']} and is made only once: see {kept_file.name} in data/audit.")
    if today_is < c.LOOKS[look][1] or not (audit / "load_2027.json").exists():
        raise SystemExit(f"Not before {c.LOOKS[look][1]:%d %B %Y}, and only after the final score of the 2027 test.")
    before = json.loads(first.read_text(encoding="utf-8")) if look == 2 and first.exists() else None
    if look == 2 and not (before and before["open"]):
        raise SystemExit("The comparison ended at the first look, or that look was never made.")
    frozen = json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))
    if live.code_checksums("main") != frozen["main"]:
        raise SystemExit("Nothing is made: the scoring code is not the frozen one.")
    if evening_run.checksums(tuple(FILES)) != FILES:
        raise SystemExit("Nothing is made: the files the candidates are made with are not the ones named on their page.")
    made = result(look, today_is, before)
    made["code"] = {p.name: live.sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in (HERE / "compare_fresher.py", HERE / "compare_evening.py", HERE / "compare_today.py", HERE / "compare_2027.py", HERE / "fresher_bulletin.py", HERE / "live_report.py")}
    draft = kept_file.with_suffix(".part")
    draft.write_text(json.dumps(made, indent=1), encoding="utf-8", newline="\n")
    os.replace(draft, kept_file)  # nothing is seen before the result is on disk, or it could be made again
    print(kept_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = a.add_mutually_exclusive_group(required=True)
    what.add_argument("--check", action="store_true")
    what.add_argument("--interim", action="store_true")
    what.add_argument("--score", action="store_true")
    a.add_argument("--second", action="store_true")
    options = a.parse_args()
    if options.check:
        print(json.dumps(check(), indent=1))
    elif options.interim:
        interim(live.now().tz_localize(None).normalize())
    else:
        score(2 if options.second else 1)
