"""Would a weather bulletin that is two hours old serve the evening and the same-day forecast better than one that is six? The plan
is docs/fresher_bulletin.md. Exploratory, on years already seen.

    python scripts/fresher_bulletin.py fetch   the bulletins that start two hours before 21:00 and before 06:00, from NOAA's public archive
    python scripts/fresher_bulletin.py         the screen
    python scripts/fresher_bulletin.py after   three things looked at after the result, on an independent reviewer's questions
    python scripts/fresher_bulletin.py fit     the weights written in src/gridcast/fresher.py, from all months
    python scripts/fresher_bulletin.py keep    the same two bulletins for every day from December 2026 to yesterday, with NOAA's upload times
    python scripts/fresher_bulletin.py fetch-ten   the bulletins that start two hours before 10:00, for a later question: docs/fresher_bulletin_ten.md
    python scripts/fresher_bulletin.py ten     that question's screen

``keep`` is for the candidates of docs/fresher_bulletin_2027.md. It makes and scores nothing: it only saves what NOAA's archive
holds now, so that an upload time that changes later is still on record. A bulletin that is kept is not fetched again.

``fetch`` reads Central Park's few lines of each bulletin with small range requests and keeps them, with NOAA's upload time, in
data/research/nbs_fresh.jsonl. It can be stopped and started again. The screen needs what scripts/same_day.py needs. Results go to
data/audit/fresher_bulletin.json, and for ``ten`` to fresher_bulletin_ten.json: cuts as shares (0.05 is 5%) and
range losses in MW, none of NYISO's values. Run ``after`` after the screen, which writes its file anew.
"""
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import all_cases  # noqa: E402
import evening_fit  # noqa: E402
import four_ideas  # noqa: E402
import same_day  # noqa: E402
from gridcast import evening, today  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze, bulletin  # noqa: E402
from gridcast.timeutil import EASTERN  # noqa: E402

DAY = pd.Timedelta(days=1)
AGE = pd.Timedelta(hours=2)  # the fresher bulletin starts this long before the forecast is made, and must be uploaded by then
EVENING, MORNING = evening.MADE_AT, today.MADE_AT  # 21:00 on the day before, 06:00 on the day itself
TEN = 10  # the hour of the day-ahead forecast, on the day before
STORE = four_ideas.ROOT / "data" / "research" / "nbs_fresh.jsonl"
KEPT_FROM = pd.Timestamp("2026-12-01")  # the screen's days end in November 2026; ``keep`` goes on from here
STATION = "KNYC"


def made(day: pd.Timestamp, hour: int) -> pd.Timestamp:
    """``hour`` New York time on ``day``, in UTC."""
    return (day + pd.Timedelta(hours=hour)).tz_localize(EASTERN).tz_convert("UTC")


# --- from NOAA's archive ------------------------------------------------------


def fetch_one(run: pd.Timestamp) -> dict:
    """Central Park's block of the bulletin started at ``run`` and the time NOAA's archive gives for the file's upload."""
    with bulletin._session() as session:
        address = bulletin.url(run)
        head = session.head(address, headers={"User-Agent": bronze.USER_AGENT}, timeout=30)
        if head.status_code == 404:  # only this says that the archive does not hold it; a refusal is an error
            return {"run": run.isoformat(), "missing": True}
        head.raise_for_status()
        text = bulletin._find(session, address, int(head.headers["Content-Length"]), STATION)
    return {"run": run.isoformat(), "uploaded": pd.to_datetime(head.headers["Last-Modified"], utc=True).isoformat(), "text": text.decode("ascii"),
            "fetched": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds")}


def stored() -> dict[pd.Timestamp, dict]:
    """What is kept for each bulletin: the text and upload time saved first, or the note that the archive did not hold it. A last
    line that was cut off while it was written is passed over."""
    out: dict[pd.Timestamp, dict] = {}
    for line in STORE.read_text(encoding="utf-8").splitlines() if STORE.exists() else []:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        run = pd.Timestamp(row["run"])
        if "text" not in out.get(run, {}):
            out[run] = row
    return out


def wanted_for(days: pd.DatetimeIndex) -> list[pd.Timestamp]:
    """The starts of the two fresher bulletins of each day: 19:00 New York time on the day before and 04:00 on the day itself."""
    return sorted({made(d - DAY, EVENING) - AGE for d in days} | {made(d, MORNING) - AGE for d in days})


def keep() -> None:
    yesterday = pd.Timestamp.now(tz=EASTERN).tz_localize(None).normalize() - DAY
    fetch(pd.date_range(KEPT_FROM, yesterday))


def fetch(days: pd.DatetimeIndex | None = None, ten: bool = False) -> None:
    if days is None:
        days = pd.DatetimeIndex(four_ideas.load()[1]["local_day"].unique())
    wanted = sorted({made(d - DAY, TEN) - AGE for d in days}) if ten else wanted_for(days)
    have = stored()
    todo, lock, failed = [r for r in wanted if "text" not in have.get(r, {})], threading.Lock(), []  # one the archive did not hold is asked for again
    STORE.parent.mkdir(parents=True, exist_ok=True)

    def one(run: pd.Timestamp) -> None:
        try:
            row = fetch_one(run)
        except Exception as exc:  # one bulletin that cannot be read now is fetched by the next call
            failed.append(f"{run:%Y-%m-%d %H} UTC: {exc!r}")
            return
        with lock, STORE.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row) + "\n")

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, todo))
    have = stored()
    print(f"{len(wanted)} bulletins wanted, {len(have)} kept, {sum('missing' in r for r in have.values())} of them not in the archive, {len(failed)} failed this time")
    for line in failed[:5]:
        print("  ", line)


def read(text: str) -> pd.DataFrame:
    """Central Park's temperature, wet bulb and cloud by forecast time, from its block of a bulletin.

    ``bulletin.parse`` insists on three stations, so the block is handed to it under each of their names."""
    block = text.encode("ascii")
    return evening.station_weather(bulletin.parse(b"".join(block.replace(STATION.encode(), s.encode(), 1) for s in bulletin.STATIONS)))


def counted(rows: dict[pd.Timestamp, dict]) -> dict[pd.Timestamp, pd.DataFrame]:
    """The fetched bulletins that NOAA's archive shows uploaded no later than two hours after their start."""
    return {run: read(row["text"]) for run, row in rows.items() if "text" in row and pd.Timestamp(row["uploaded"]) <= run + AGE}


# --- the terms, with the fresher bulletin where it counts ---------------------


def evening_terms(x: pd.DataFrame, runs: dict, used: pd.Series, fresh: dict, hour: int = EVENING) -> pd.DataFrame:
    """As ``all_cases.weather_terms`` at 21:00, but with the bulletin of 19:00 where it counts. With no fresh bulletin it is the
    same. With another ``hour`` on the day before, the bulletin that starts two hours before it."""
    starts, parts = pd.DatetimeIndex(sorted(runs)), []
    for day in pd.DatetimeIndex(x["local_day"].unique()):
        at = made(day - DAY, hour)
        i, first = starts.searchsorted(at - evening.OLD, side="right") - 1, used.get(day)
        if at - AGE in fresh:
            start, newer = at - AGE, fresh[at - AGE]
        elif i >= 0:
            start, newer = starts[i], runs[starts[i]]
        else:
            continue
        if first not in runs or start <= first:
            continue
        parts.append(evening.change(newer, runs[first], day))
    return evening.weather_terms(x, pd.concat(parts) if parts else None)


def morning_terms(x: pd.DataFrame, runs: dict, fresh: dict, evening_fresh: dict | None = None) -> pd.DataFrame:
    """As ``same_day.weather_terms`` at 06:00, but with the bulletin of 04:00 where it counts. The older bulletin is the one the
    evening forecast used: as screened, or with ``evening_fresh`` the bulletin of 19:00 where that counted."""
    starts, parts = pd.DatetimeIndex(sorted(runs)), []
    for day in pd.DatetimeIndex(x["local_day"].unique()):
        at, before = made(day, MORNING), made(day - DAY, EVENING)
        new, old = starts.searchsorted(at - evening.OLD, side="right") - 1, starts.searchsorted(before - evening.OLD, side="right") - 1
        newer = (at - AGE, fresh[at - AGE]) if at - AGE in fresh else (starts[new], runs[starts[new]]) if new >= 0 else None
        older = (before - AGE, evening_fresh[before - AGE]) if evening_fresh and before - AGE in evening_fresh else (starts[old], runs[starts[old]]) if old >= 0 else None
        if newer is None or older is None or newer[0] <= older[0]:
            continue
        parts.append(evening.change(newer[1], older[1], day))
    return evening.weather_terms(x, pd.concat(parts) if parts else None)


def morning_terms_otherwise(x: pd.DataFrame, runs: dict, fresh: dict, how: str) -> pd.DataFrame:
    """``morning_terms`` with one thing changed, to tell freshness from the hours the bulletin covers. The bulletin of 04:00 has
    no value before 08:00 or 10:00, so its day's mean is a mean over the later hours only.

    ``whole day``: the hours it lacks are taken from the bulletin used now, so that the mean is again the day's.
    ``same hours``: the bulletin used now, cut to the hours the bulletin of 04:00 covers. Nothing is fresher."""
    starts, parts = pd.DatetimeIndex(sorted(runs)), []
    for day in pd.DatetimeIndex(x["local_day"].unique()):
        at, before = made(day, MORNING), made(day - DAY, EVENING)
        new, old = starts.searchsorted(at - evening.OLD, side="right") - 1, starts.searchsorted(before - evening.OLD, side="right") - 1
        if new < 0 or old < 0 or new <= old:
            continue
        now, newer = runs[starts[new]], fresh.get(at - AGE)
        if newer is not None:
            now = pd.concat([now[now.index < newer.index[0]], newer]) if how == "whole day" else now[now.index >= newer.index[0]]
        parts.append(evening.change(now, runs[starts[old]], day))
    return evening.weather_terms(x, pd.concat(parts) if parts else None)


def newer_by(x: pd.DataFrame, runs: dict, fresh: dict, hour: int, back: pd.Timedelta) -> dict:
    """On the scored days: how often the fresher bulletin counted, and by how many hours it is newer than the one used now."""
    starts, hours, days = pd.DatetimeIndex(sorted(runs)), [], pd.DatetimeIndex(x.loc[x["local_day"].dt.year.isin(four_ideas.SCORED), "local_day"].unique())
    for day in days:
        at = made(day - back, hour)
        i = starts.searchsorted(at - evening.OLD, side="right") - 1
        if at - AGE in fresh and i >= 0:
            hours.append((at - AGE - starts[i]) / pd.Timedelta(hours=1))
    return {"days": len(days), "days on which it counted": len(hours), "hours newer, on average": float(np.mean(hours)) if hours else None}


def main() -> None:
    base, x, _ = four_ideas.load()
    runs = all_cases.bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    fresh = counted(stored())
    candidate, load = evening_fit.candidate(), all_cases.load_terms(x, base, EVENING)
    step = lambda terms: four_ideas.moved(base, x, terms.join(load)) - base  # noqa: E731  the evening forecast's step, in MW
    start = candidate + step(all_cases.weather_terms(x, runs, used, EVENING))  # the evening forecast as screened
    if not np.array_equal(start.to_numpy(), (candidate + all_cases.additions(base, x, runs, used)["C: 21:00, with today's load"]).to_numpy()):
        raise SystemExit("This is not the evening forecast as it was screened.")
    start_e = candidate + step(evening_terms(x, runs, used, fresh))
    same = same_day.forecasts(x, start, runs, MORNING)  # the same-day forecast as screened
    same_s = same_day.moved(start, x, same_day.load_terms(x, start, MORNING).join(morning_terms(x, runs, fresh)), MORNING)
    same_t = same_day.moved(start_e, x, same_day.load_terms(x, start_e, MORNING).join(morning_terms(x, runs, fresh, fresh)), MORNING)
    stored_parts = pd.read_parquet(four_ideas.SILVER / "load_parts.parquet")
    rule = same_day.simple_rule(x, stored_parts[[f"simple rule|{level}" for level in ls.LEVELS]].set_axis(ls.LEVELS, axis=1).loc[x.index], MORNING)

    k = x["local_hour"] >= MORNING
    part = lambda t: t[k]  # noqa: E731
    out = {"the fresher bulletin, evening": newer_by(x, runs, fresh, EVENING, DAY), "the fresher bulletin, morning": newer_by(x, runs, fresh, MORNING, 0 * DAY),
           "E: the evening forecast with the bulletin of 19:00, against the evening forecast": all_cases.table(start_e, start, x),
           "S: the same-day forecast with the bulletin of 04:00, against the same-day forecast": all_cases.table(part(same_s), part(same), x[k]),
           "both together, against the same-day forecast": all_cases.table(part(same_t), part(same), x[k]),
           "S against the simple rule made at 06:00": all_cases.table(part(same_s), part(rule), x[k]),
           "the same-day forecast against the simple rule made at 06:00": all_cases.table(part(same), part(rule), x[k])["all hours"]}
    (four_ideas.ROOT / "data" / "audit" / "fresher_bulletin.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")

    for name in ("the fresher bulletin, evening", "the fresher bulletin, morning"):
        print(name, out[name])
    first = out["E: the evening forecast with the bulletin of 19:00, against the evening forecast"]
    print("cases: " + " | ".join(n for n in first if n != "better in all cases"))
    for name, t in out.items():
        if "better in all cases" in t:
            print(f"{name}:\n     " + "  ".join(f"{t[n]['cut'][0]:+.1%}" for n in t if n != "better in all cases") + f"   all cases: {t['better in all cases']}")
            print("     all hours [{:+.1%}, {:+.1%}]  June to August [{:+.1%}, {:+.1%}]  9,000 MW or more [{:+.1%}, {:+.1%}]".format(*t["all hours"]["cut"][1:], *t["June to August"]["cut"][1:], *t["9,000 MW or more"]["cut"][1:]))
    c = out["the same-day forecast against the simple rule made at 06:00"]["cut"]
    print(f"the same-day forecast as screened against the simple rule: {c[0]:+.1%} [{c[1]:+.1%}, {c[2]:+.1%}]")


def after() -> None:
    """Looked at after the result. Added to the results file under its own heading."""
    base, x, _ = four_ideas.load()
    runs = all_cases.bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    fresh = counted(stored())
    candidate, load = evening_fit.candidate(), all_cases.load_terms(x, base, EVENING)
    step = lambda terms: four_ideas.moved(base, x, terms.join(load)) - base  # noqa: E731
    start = candidate + step(all_cases.weather_terms(x, runs, used, EVENING))
    start_e = candidate + step(evening_terms(x, runs, used, fresh))
    same = same_day.forecasts(x, start, runs, MORNING)
    with_terms = lambda terms: same_day.moved(start, x, same_day.load_terms(x, start, MORNING).join(terms), MORNING)  # noqa: E731
    same_s = with_terms(morning_terms(x, runs, fresh))

    k = x["local_hour"] >= MORNING
    rows = lambda m: x.index[m & ls.usable(x) & x["local_day"].dt.year.isin(four_ideas.SCORED)]  # noqa: E731
    cut = lambda new, old, r: ls.gain(ls.pinball(x.loc[r, "load"].to_numpy(), new.loc[r].to_numpy()), ls.pinball(x.loc[r, "load"].to_numpy(), old.loc[r].to_numpy()), r)  # noqa: E731
    every, change = pd.Series(True, index=x.index), pd.Timestamp("2026-05-05")  # from then on the archive's six-hourly bulletins start at 00, 06, 12 and 18 UTC
    early, late = x["local_day"] <= change, x["local_day"] > change
    out = {"S with the hours before the bulletin of 04:00 begins taken from the bulletin used now": cut(with_terms(morning_terms_otherwise(x, runs, fresh, "whole day")), same, rows(k)),
           "S with the bulletin used now, cut to the hours the bulletin of 04:00 covers": cut(with_terms(morning_terms_otherwise(x, runs, fresh, "same hours")), same, rows(k)),
           "S, to 5 May 2026": cut(same_s, same, rows(k & early)), "S, from 6 May 2026": cut(same_s, same, rows(k & late)),
           "E, to 5 May 2026": cut(start_e, start, rows(every & early)), "E, from 6 May 2026": cut(start_e, start, rows(every & late)),
           "S, all hours, once more": cut(same_s, same, rows(k))}
    path = four_ideas.ROOT / "data" / "audit" / "fresher_bulletin.json"
    kept = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(kept | {"looked at after the result": out}, indent=1), encoding="utf-8", newline="\n")
    for name, c in out.items():
        print(f"{name}: {c[0]:+.1%} [{c[1]:+.1%}, {c[2]:+.1%}]")
    times = pd.read_csv(four_ideas.ROOT / "data" / "bronze" / "weather" / "nbm_upload_times.csv", parse_dates=["run", "uploaded"])
    lag = (times["uploaded"] - times["run"]) / pd.Timedelta(hours=1)
    print(f"the one bulletin a day recorded since 2023: half within {lag.median():.2f} hours, 99% within {lag.quantile(0.99):.2f}, {(lag > 2).mean():.1%} later than two hours")


def ten() -> None:
    """The forecast of 10:00 with the news of the bulletin of 08:00. The plan is docs/fresher_bulletin_ten.md."""
    base, x, _ = four_ideas.load()
    runs, start = all_cases.bulletins(), evening_fit.candidate()  # the forecast of 10:00 with its two weather corrections, as screened
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    fresh = counted(stored())
    step = lambda terms: four_ideas.moved(base, x, terms) - base  # noqa: E731
    with_a = start + step(all_cases.weather_terms(x, runs, used, TEN))
    if not np.array_equal(with_a.to_numpy(), (start + all_cases.additions(base, x, runs, used)["A: 10:00, newer bulletin"]).to_numpy()):
        raise SystemExit("This is not forecast A as it was screened.")
    with_f = start + step(evening_terms(x, runs, used, fresh, TEN))
    scored = pd.DatetimeIndex(x.loc[x["local_day"].dt.year.isin(four_ideas.SCORED), "local_day"].unique())
    first = [(made(d - DAY, TEN) - used[d]) / pd.Timedelta(hours=1) for d in scored if d in used.index]
    out = {"the bulletin of 08:00": newer_by(x, runs, fresh, TEN, DAY), "how old the bulletin behind the forecast of 10:00 is when it is made, hours, on average": float(np.mean(first)),
           "F against the frozen forecast of 10:00": all_cases.table(with_f, base, x), "A against the frozen forecast of 10:00": all_cases.table(with_a, base, x),
           "the starting point against the frozen forecast of 10:00": all_cases.table(start, base, x),
           "F against the starting point": all_cases.table(with_f, start, x), "F against A": all_cases.table(with_f, with_a, x)}
    (four_ideas.ROOT / "data" / "audit" / "fresher_bulletin_ten.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    print("the bulletin of 08:00:", out["the bulletin of 08:00"], "| the first bulletin is %.1f hours old at 10:00" % np.mean(first))
    print("cases: " + " | ".join(n for n in out["F against A"] if n != "better in all cases"))
    for name, t in out.items():
        if isinstance(t, dict) and "better in all cases" in t:
            print(f"{name}:\n     " + "  ".join(f"{t[n]['cut'][0]:+.1%}" for n in t if n != "better in all cases") + f"   all cases: {t['better in all cases']}")
            print("     all hours [{:+.1%}, {:+.1%}]  June to August [{:+.1%}, {:+.1%}]  9,000 MW or more [{:+.1%}, {:+.1%}]".format(*t["all hours"]["cut"][1:], *t["June to August"]["cut"][1:], *t["9,000 MW or more"]["cut"][1:]))


def fit() -> None:
    """The weights of the two candidates from every usable hour, January 2024 to November 2026: fitted as the weights of the
    evening and the same-day forecast were (scripts/evening_fit.py, scripts/same_day.py), with the fresher bulletin where it counted."""
    from gridcast import mild_day

    base, x, _ = four_ideas.load()
    runs = all_cases.bulletins()
    used = pd.read_parquet(four_ideas.SILVER / "weather_forecast.parquet", filters=[("source", "==", "nbm")]).groupby("local_day")["run_time"].first()
    fresh, good = counted(stored()), ls.usable(x)
    solve = lambda a, target, penalty: np.linalg.solve(a.T @ a + penalty * np.eye(a.shape[1]), a.T @ target)  # noqa: E731
    terms = evening_terms(x, runs, used, fresh).join(all_cases.load_terms(x, base, EVENING)).fillna(0).clip(-3, 3)
    fitted = solve(terms.loc[good, list(evening.WEIGHTS)].to_numpy(), four_ideas.shares(base, x)[1][good].to_numpy(), mild_day.PENALTY)
    print("fresher.EVENING =", {name: round(float(w), 3) for name, w in zip(evening.WEIGHTS, fitted)})
    start = evening_fit.candidate() + all_cases.additions(base, x, runs, used)["C: 21:00, with today's load"]  # the evening forecast as screened
    terms = same_day.load_terms(x, start, MORNING).join(morning_terms(x, runs, fresh)).fillna(0).clip(-3, 3)
    k = (good & (x["local_hour"] >= MORNING)).to_numpy()
    fitted = solve(terms.loc[k, list(today.WEIGHTS)].to_numpy(), same_day.misses(x, start).to_numpy()[k], four_ideas.PENALTY)
    print("fresher.SAME_DAY =", {name: round(float(w), 3) for name, w in zip(today.WEIGHTS, fitted)})
    print("for comparison: evening.WEIGHTS =", evening.WEIGHTS, "\n                today.WEIGHTS =", today.WEIGHTS)


if __name__ == "__main__":
    {"fetch": fetch, "after": after, "fit": fit, "keep": keep, "fetch-ten": lambda: fetch(ten=True), "ten": ten}.get("".join(sys.argv[1:]), main)()
