"""A mix of three methods against Gridcast's 10:00 forecast on the days of 2027. The rule was fixed before 2027 began: docs/mix_2027.md

    python scripts/compare_mix.py --chances          how likely an answer is, from the weeks of 2025 and 2026
    python scripts/compare_mix.py --days             which days have a mix that counts so far, and why others do not; scores nothing
    python scripts/compare_mix.py --score            once, from 1 March 2028, after the final score of the 2027 test
    python scripts/compare_mix.py --score --second   once, from 1 March 2029, if the comparison is still open
    ... --with-gaps                                  goes on although recorded files are lost, after the program has listed them

The mix is read as scripts/mix_forecast.py recorded it before each day began, and never made again. Which days of Gridcast's
forecast count, and which load they are scored with, is decided as in scripts/compare_2027.py. The result is written to
data/audit/compare_mix_2027.json (or 2028) before anything is shown. It needs no PyTorch and runs with the frozen packages.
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
import live_report  # noqa: E402
import mix_forecast as record  # noqa: E402
import mix_model as model  # noqa: E402
import remake_days  # noqa: E402
from gridcast import evening_upload, live  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

DAY = pd.Timedelta(days=1)
MIX, WEATHER = "mix", c.SINGLE
WITHOUT = "without the pretrained model"  # two thirds weather-driven, one third network
LOST = "file is missing", "file does not match"
ENOUGH, ENOUGH_MIXED, ENOUGH_SUMMER = 300, 250, 75  # days in each year: all, with the mix, with the mix in June to August


# --- which recorded days count ----------------------------------------------------------


def recorded() -> tuple[dict[pd.Timestamp, dict], str | None]:
    """For each day in the mix's ledger the line that decides, with ``why not`` empty if it counts; and what went wrong if GitHub
    could not be asked. The list of uploads that each run saved here is always read as well.

    A day counts by its first line that meets every condition: its file is the one it names, the mix was made from the two tables
    behind the forecast of 10:00 that counts, with the model of the rule, and the line was on GitHub before the day began. The
    public ledger decides, so nothing is read from a ledger here that lacks one of its lines."""
    lines, official = bronze.read_jsonl(record.ledger_path()), remake_days.recorded()["main"]
    public, problem = evening_upload.first_seen(branch=record.BRANCH, place=record.home())
    if lacking := public.keys() - {line for line, _ in lines}:
        first = min(json.loads(line)["day"] for line in lacking)
        raise SystemExit(f"The ledger here lacks {len(lacking)} line{'s that are' if len(lacking) > 1 else ' that is'} on GitHub, the first for {first}. Bring back data/mix/ledger.jsonl from the branch {record.BRANCH} or from the second copy.")
    broken = {i for i, ((line, _), (_, after)) in enumerate(zip(lines, lines[1:])) if after["previous_line_sha256"] != live.sha(line)}
    out: dict[pd.Timestamp, dict] = {}
    for i, (line, e) in enumerate(lines):
        day, path = pd.Timestamp(e["day"]), record.file_of(e["day"])
        begins, when, main = day.tz_localize(live.EASTERN), public.get(line), official.get(e["day"])
        why = (LOST[path.exists()] if not path.exists() or live.sha(path.read_bytes()) != e["forecast_sha256"] else
               "ledger line was changed, or lines after it were removed" if i in broken else
               "made with another model" if e["model_sha256"] != record.MODEL | record.WEIGHTS else
               "made from other inputs than the forecast of 10:00" if main is None or any(e[k] != main[k] for k in ("inputs_sha256", "training_sha256")) else
               "made after the day began" if pd.Timestamp(e["made_at"]) >= begins else
               "not on GitHub before the day began" if when is None or pd.Timestamp(when) >= begins else "")
        if day not in out or (out[day]["why not"] and (not why or out[day]["why not"] in LOST)):
            out[day] = e | {"why not": why}
    return out, problem


def why_not(days: list[pd.Timestamp], mix: dict[pd.Timestamp, dict]) -> dict[str, list[str]]:
    """The days without a mix that counts, by reason."""
    out: dict[str, list[str]] = {}
    for d in days:
        if reason := mix[d]["why not"] if d in mix else "not recorded":
            out.setdefault(reason, []).append(f"{d:%Y-%m-%d}")
    return out


# --- the forecasts and their judgement ---------------------------------------------------


def forecasts(days: list[pd.Timestamp], mix: dict[pd.Timestamp, dict]) -> tuple[pd.Series, dict[str, pd.DataFrame], pd.Series]:
    """For the hours of ``days``: the day, the forecasts, and which hours have the mix. A day without a mix that counts keeps
    Gridcast's average. The two forecasts that only stand beside the comparison are empty there."""
    day, parts, whole = [], {MIX: [], c.AVERAGE: [], c.RULE: [], WEATHER: [], WITHOUT: []}, []
    for d in days:
        saved = pd.read_csv(live.file_of(f"{d:%Y-%m-%d}", "main"), index_col=0, parse_dates=True)
        average, counts = c.quantiles(saved, "model"), d in mix and not mix[d]["why not"]
        made = {name: average * np.nan for name in (WEATHER, WITHOUT)} | {MIX: average}
        if counts:
            table = pd.read_csv(record.file_of(f"{d:%Y-%m-%d}"), index_col=0, parse_dates=True)
            if list(table.index) != list(saved.index):
                raise ValueError(f"{d:%Y-%m-%d}: the mix and the forecast of 10:00 have other hours")
            q = {name: c.quantiles(table, name) for name in (model.MIX, *model.PARTS)}
            made = {MIX: q[model.MIX], WEATHER: q[model.WEATHER], WITHOUT: (2 * q[model.WEATHER] + q[model.NETWORK]) / 3}
        for name, q in (made | {c.AVERAGE: average, c.RULE: c.quantiles(saved, "strong_rule")}).items():
            parts[name].append(q)
        day.append(pd.Series(d, index=saved.index))
        whole.append(pd.Series(counts, index=saved.index))
    return pd.concat(day), {name: pd.concat(q) for name, q in parts.items()}, pd.concat(whole)


def enough(days: pd.DatetimeIndex, with_mix: pd.DatetimeIndex, look: int) -> list[str]:
    year = 2026 + look
    have, mix = days[days.year == year], with_mix[with_mix.year == year]
    counts = ((len(have), ENOUGH, "in"), (len(mix), ENOUGH_MIXED, "with the mix in"), (int(mix.month.isin([6, 7, 8]).sum()), ENOUGH_SUMMER, "with the mix in June to August"))
    return [f"{n} days {what} {year}, {needed} are needed" for n, needed, what in counts if n < needed]


def judge(losses: pd.DataFrame, day: pd.Series, look: int) -> dict:
    """The claim of docs/mix_2027.md, with the formula and boundaries of the correction for mild days."""
    claim = c.passes(losses, day, MIX, c.AVERAGE, 0.0, look, c.TOGETHER_MILD)
    summer = losses[day.dt.month.isin([6, 7, 8])].sum()
    claim["june to august"] = float(1 - summer[MIX] / summer[c.AVERAGE])
    if claim["holds"] and claim["june to august"] >= 0:
        said = "better than the average: the mix may replace it in the next version"
    elif look == 1 and claim["cut"] <= 0:
        said = "no gain: the mix is dropped"
    else:
        said = ("better over all days, but not in June to August" if claim["holds"] else "not shown") + (", and the comparison runs on" if look == 1 else ": the mix is dropped")
    return {"claim": claim, "answer": said, "open": said.endswith("runs on")}


def result(look: int, today: pd.Timestamp, day: pd.Series, f: dict[str, pd.DataFrame], whole: pd.Series, load: pd.Series) -> dict:
    """The comparison. Nothing is printed here."""
    y = load.reindex(day.index)
    hours = (y.notna() & ~ls.frozen(day.index)).to_numpy()
    y, day, whole = y[hours], day[hours], whole[hours]
    lacking = enough(pd.DatetimeIndex(day.unique()), pd.DatetimeIndex(day[whole.to_numpy()].unique()), look)
    out = {"look": look, "made_on": f"{today:%Y-%m-%d}", "weeks_in_period": c.LOOKS[look][2], "days": int(day.nunique()), "days with the mix": int(day[whole.to_numpy()].nunique()), "hours": len(y)}
    q = {name: v[hours] for name, v in f.items()}
    losses = pd.DataFrame({name: ls.pinball(y.to_numpy(), v.to_numpy()) for name, v in q.items()}, index=y.index)
    out |= {"answer": "incomplete: " + "; ".join(lacking), "open": False} if lacking else judge(losses, day, look)
    beside = {}
    for name, v in q.items():  # the weather-driven part and the mix without the pretrained model have no forecast on days without the mix
        k = v.notna().all(axis=1).to_numpy()
        if k.any():
            beside[name] = {"hours": int(k.sum()), "scores": ls.summary(y[k], v[k])} | ({} if name == MIX else {"cut in range loss by the mix on these hours, with a 95% interval from resampled weeks": ls.gain(losses[MIX].to_numpy()[k], losses[name].to_numpy()[k], y.index[k])})
    return out | {"deciding nothing": beside}


def counting(look: int, today: pd.Timestamp) -> tuple[list[pd.Timestamp], list[pd.Timestamp], pd.Series]:
    """The days that count, the days whose files are lost, and the load, all as for the final score of the 2027 test."""
    last, begins, _ = c.LOOKS[look]
    final = json.loads((bronze.ROOT / "data" / "audit" / "load_2027.json").read_text(encoding="utf-8"))
    days = live_report.check()
    if (days["does not count"].str.contains(live_report.UNKNOWN).any() or days.attrs["github"]) and today < begins + live_report.PATIENCE:
        raise SystemExit("GitHub's list of uploads cannot be read in full. Try again later. After 30 days the list saved here decides, as for the final score.")
    main = days[(days["set"] == "main") & days["day"].between(live_report.TEST[0], max(last, live_report.TEST[1]))]
    good = sorted(main.loc[main["does not count"] == "", "day"])
    gone = sorted(set(main.loc[main["does not count"].isin(["file is missing", "file does not match"]), "day"]) - set(good))
    in_2027 = lambda days: [f"{d:%Y-%m-%d}" for d in days if d <= live_report.TEST[1]]  # noqa: E731
    load = c.scored_load(in_2027(good), in_2027(gone), final)
    if look == 2:
        if not any(d > last - pd.Timedelta(days=31) for d in good):
            raise SystemExit("The daily run ended before December 2028, so there is no second look.")
        if c.files_changed(main):
            raise SystemExit("The frozen files changed before the end of 2028, so there is no second look.")
        joined = c.without_stuck(live_report.actual_load(pd.Timestamp("2027-12-01"), last))
        load = pd.concat([load, joined[joined.index > load.index.max()]])
    return good, gone, load


# --- commands -----------------------------------------------------------------------------


def kept(look: int) -> Path:
    return bronze.ROOT / "data" / "audit" / f"compare_mix_{2026 + look}.json"


def too_early(look: int, today: pd.Timestamp) -> None:
    if today < c.LOOKS[look][1] or not (kept(look).parent / "load_2027.json").exists():
        raise SystemExit(f"Not before {c.LOOKS[look][1]:%d %B %Y}, and only after the final score of the 2027 test. Until then the mix is not scored.")
    if look == 2 and not (kept(1).exists() and json.loads(kept(1).read_text(encoding="utf-8"))["open"]):
        raise SystemExit("The comparison ended at the first look, or that look was never made.")


def score(look: int, with_gaps: bool = False) -> None:
    today, answer = live.now().tz_localize(None).normalize(), kept(look)
    if answer.exists():
        raise SystemExit(f"This was made on {json.loads(answer.read_text(encoding='utf-8'))['made_on']} and is made only once: see {answer.name} in data/audit.")
    too_early(look, today)
    if live.code_checksums("main") != json.loads((live.OUT / "frozen.json").read_text(encoding="utf-8"))["main"]:
        raise SystemExit("Nothing is made: the scoring code is not the frozen one.")
    good, gone, load = counting(look, today)
    mix, problem = recorded()
    if problem and today < c.LOOKS[look][1] + live_report.PATIENCE:
        raise SystemExit(f"{problem}. Try again later. After 30 days the list saved on this computer decides, as for the final score.")
    inside = lambda days: [d for d in days if c.START <= d <= c.LOOKS[look][0]]  # noqa: E731
    good, without = inside(good), why_not(inside(good), mix)
    gaps = {f"the mix: {reason}": without[reason] for reason in LOST if reason in without} | ({"the forecast of 10:00: file is missing or does not match": [f"{d:%Y-%m-%d}" for d in inside(gone)]} if inside(gone) else {})
    if gaps and not with_gaps:  # lost files can often be brought back from the second copy
        raise SystemExit("Nothing is written yet, and no loss was computed. These are lost:\n" + json.dumps(gaps, indent=1) + "\nBring back what can be brought back. If nothing more can, add --with-gaps.")
    if not good:
        raise SystemExit("No day counts.")
    used = [mix[d] for d in good if d in mix and not mix[d]["why not"]]
    out = result(look, today, *forecasts(good, mix), load)
    out |= {"days that keep the average": without, "lost": gaps, "GitHub's list of uploads could not be read, so only the list saved here was used": bool(problem),
            "packages of the mix": [json.loads(v) for v in sorted({json.dumps(e["versions"], sort_keys=True) for e in used})],
            "code": {f"{n}.py": record.plain(HERE / f"{n}.py") for n in ("compare_mix", "mix_forecast", "mix_model", "compare_2027", "live_report", "remake_days")}}
    draft = answer.with_suffix(".part")
    draft.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    os.replace(draft, answer)  # nothing is seen before the result is on disk, or it could be made again
    print(answer.read_text(encoding="utf-8"))


def days() -> None:
    """The state of the record. No load is read and nothing is scored."""
    mix, problem = recorded()
    if problem:
        print(f"PROBLEM: {problem}")
    saved = [d for d in map(pd.Timestamp, sorted(remake_days.recorded()["main"])) if d >= live_report.TEST[0]]
    without = why_not(saved, mix)
    print(f"{len(saved)} days since 1 January 2027 with a forecast of 10:00 so far, {len(saved) - sum(map(len, without.values()))} of them with a mix that counts")
    for reason, some in without.items():
        print(f"  {reason}: {', '.join(some)}")


def chances(draws: int = 20_000, block: int = 8) -> pd.DataFrame:
    """How often the claim would hold if a share of the gain seen since 16 January 2025 were real. Weeks are drawn in blocks of eight."""
    methods = model.methods
    x, made = methods.forecasts("recent", (2025, 2026))
    keep = (x["local_day"] >= methods.CLEAN).to_numpy()
    q = {MIX: np.mean([made[n] for n in (c.SINGLE, "neural network", methods.SERIES_NAME)], axis=0), c.AVERAGE: np.mean([made[p] for p in methods.PARTS], axis=0)}
    w = c.weekly(pd.DataFrame({m: ls.pinball(x["load"].to_numpy()[keep], v[keep]) for m, v in q.items()}, index=x.index[keep]), x["local_day"][keep])
    new, old = w[MIX].to_numpy(), w[c.AVERAGE].to_numpy()
    seen, rng = c.cut(new, old), np.random.default_rng(0)
    first, both = c.LOOKS[1][2], c.LOOKS[2][2]
    rows = (rng.integers(0, len(w), (draws, -(-both // block)))[..., None] + np.arange(block)).reshape(draws, -1)[:, :both] % len(w)
    out = {}
    for share in (0, 0.25, 0.5, 0.75, 1):
        d = (new + (1 - share) * seen * old - old)[rows]
        square = lambda v: ((v - v.mean(1, keepdims=True)) ** 2)  # noqa: E731
        value = lambda v: -v.sum(1) / (c.TOGETHER_MILD * np.sqrt(v.shape[1] / (v.shape[1] - 1) * square(v).sum(1)))  # noqa: E731
        early = value(d[:, :first]) >= c.first_boundary(first)
        part = (square(d)[:, :first].sum(1) / square(d).sum(1)).round(2)
        bound = {g: c.second_boundary(both, g) for g in np.unique(part)}
        late = value(d) >= np.array([bound[g] for g in part])
        out[f"{share * seen:.1%}"] = {"at the first look": early.mean(), "by the second": (early | late).mean()}
    return pd.DataFrame(out).T.rename_axis("true gain")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = a.add_mutually_exclusive_group(required=True)
    for name in ("chances", "days", "score"):
        what.add_argument(f"--{name}", action="store_true")
    a.add_argument("--second", action="store_true")
    a.add_argument("--with-gaps", action="store_true")
    options = a.parse_args()
    if options.chances:
        print(chances().map("{:.1%}".format).to_string())
    elif options.days:
        days()
    else:
        score(2 if options.second else 1, options.with_gaps)
