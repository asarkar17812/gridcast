"""Should the ranges of the recorded mix widen when its three parts disagree? The plan is docs/disagreement.md; nothing here runs live.

    python scripts/disagreement.py judge     once: the candidates on 2003 to 2008, 2011 to 2019 and January 2025 to November 2026
    python scripts/disagreement.py after     beside the judgement: other tails, each group's own best numbers, and a rule for the days of disagreement alone

Needs everything that ``extreme_days.py after`` needs. Results go to data/audit/disagreement.json: shares, cuts and losses, none of NYISO's values.
"""
from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import extreme_days as ex  # noqa: E402  (first: it keeps the number of threads down)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import compare_2027 as c  # noqa: E402
import other_methods as om  # noqa: E402
import pooled_mix  # noqa: E402
from gridcast import load_score as ls  # noqa: E402
from gridcast.ingestion import bronze  # noqa: E402

AUDIT = bronze.ROOT / "data" / "audit" / "disagreement.json"
FACTORS = np.round(np.arange(0.70, 1.101, 0.01), 2)
SHARES = np.round(np.arange(0, 1.001, 0.05), 2)
SLOPES = np.round(np.arange(0, 0.401, 0.01), 2)
NARROW, POOL, BETWEEN, DAILY = "narrowing only", "by probability", "in between", "one factor a day"
VARIANTS = {NARROW: SHARES[:1], POOL: SHARES[-1:], BETWEEN: SHARES, DAILY: SLOPES}  # what the second number of each may be: a share, or for the last a slope
CANDIDATES = POOL, BETWEEN, DAILY
SIMPLER = 0.001  # another candidate has to be better than "by probability" by a tenth of a point
BOUND, HALF = 2.5, 0.5
RECENT = "2025 and 2026"


class Group:
    """Some years: hours, load, the three parts, and what kind of day it is."""

    def __init__(self, years: ex.Years):
        self.x, self.y, self.parts = years.z, years.z["load"].to_numpy(), list(years.parts.values())
        day = self.x["local_day"]
        self.apart = day.map(years.terms["disagreement"]).to_numpy()
        self.kinds = {"all days": np.ones(len(day), bool), "far apart": self.apart >= 1, "June to August": day.dt.month.isin([6, 7, 8]).to_numpy(),
                      "B of 1.25 or more": (day.map(years.b) >= ex.BUSY).to_numpy(), "B of 1.40 or more": (day.map(years.b) >= ex.BUSIEST).to_numpy()}
        self.kinds["other days"] = ~self.kinds["far apart"]

    def mixed(self, name: str, numbers: tuple[float, float]) -> np.ndarray:
        return by_day(self.parts, self.apart, *numbers) if name == DAILY else pooled_mix.mixed(self.parts, *numbers)


def groups() -> dict[str, Group]:
    recent = ex.today()
    recent._cut(om.CLEAN)
    return {"2003 to 2008": Group(ex.first()), "2011 to 2019": Group(ex.older()), RECENT: Group(recent)}


# --- the numbers -----------------------------------------------------------------


def by_day(parts: list[np.ndarray], apart: np.ndarray, factor: float, slope: float) -> np.ndarray:
    """The recorded mix with every distance from its middle times one factor a day, larger when the parts lie further apart than usual."""
    return ex.scaled(np.mean(parts, axis=0), factor * np.exp(slope * apart))


def _row(job: tuple[np.ndarray, list[np.ndarray], float, np.ndarray | None]) -> list[float]:
    y, parts, factor, apart = job
    if apart is not None:
        return [float(ls.pinball(y, by_day(parts, apart, factor, v)).mean()) for v in SLOPES]
    ends = [pooled_mix.mixed(parts, factor, w) for w in (0, 1)]
    return [float(ls.pinball(y, (1 - w) * ends[0] + w * ends[1]).mean()) for w in SHARES]


def surface(y: np.ndarray, parts: list[np.ndarray], apart: np.ndarray | None = None, factors: np.ndarray = FACTORS, workers: int = 4) -> pd.DataFrame:
    """Range loss over that of the recorded mix, for every factor (rows) and share (columns). With ``apart`` the columns are slopes of the factor a day."""
    jobs = [(y, parts, f, apart) for f in factors]
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            rows = list(pool.map(_row, jobs))
    else:
        rows = [_row(job) for job in jobs]
    return pd.DataFrame(rows, factors, SHARES if apart is None else SLOPES) / ls.pinball(y, np.mean(parts, axis=0)).mean()


def best(surfaces: list[pd.DataFrame], second: np.ndarray = SHARES) -> tuple[float, float]:
    """The two numbers with the least loss, each surface counting the same."""
    mean = (sum(surfaces) / len(surfaces))[list(second)]
    factor, number = mean.stack().idxmin()
    if factor in (mean.index[0], mean.index[-1]):
        raise SystemExit(f"the best factor, {factor}, lies at the end of the search: widen it")
    return float(factor), float(number)


# --- scores ----------------------------------------------------------------------


def shares_inside(y: np.ndarray, q: np.ndarray) -> list[float]:
    return [float(((y >= q[:, i]) & (y <= q[:, -1 - i])).mean()) for i in (2, 1, 0)]


def score(g: Group, new: np.ndarray, old: np.ndarray) -> dict:
    out = {}
    for kind, rows in g.kinds.items():
        s = om.against(g.x, new, old, rows)
        out[kind] = {"days": int(g.x["local_day"][rows].nunique()), **{k: s[k] for k in ("hours", "loss", "cut", "statistic", "mean error")}, "inside 50, 80, 90%, before and after": [shares_inside(g.y[rows], q[rows]) for q in (old, new)],
                     "width of the 90% range": float((new[rows][:, -1] - new[rows][:, 0]).mean() / (old[rows][:, -1] - old[rows][:, 0]).mean())}
    return out


def together(some: list[Group], new: list[np.ndarray], old: list[np.ndarray]) -> dict:
    s = om.against(pd.concat([g.x[["local_day", "load"]] for g in some]), np.concatenate(new), np.concatenate(old))
    return {k: s[k] for k in ("hours", "cut", "statistic")}


def chances(new: np.ndarray, old: np.ndarray, gains: list[float], draws: int = 20_000, block: int = 8) -> list[list[float]]:
    """How often the claim of docs/mix_2027.md would hold at the first look, and by the second, if the true cut were each of ``gains``.
    ``new`` and ``old`` are weekly losses. The weeks are drawn in blocks of eight."""
    seen, rng = c.cut(new, old), np.random.default_rng(0)
    first, both = c.LOOKS[1][2], c.LOOKS[2][2]
    rows = (rng.integers(0, len(new), (draws, -(-both // block)))[..., None] + np.arange(block)).reshape(draws, -1)[:, :both] % len(new)
    square = lambda v: (v - v.mean(1, keepdims=True)) ** 2  # noqa: E731
    value = lambda v: -v.sum(1) / (c.TOGETHER_MILD * np.sqrt(v.shape[1] / (v.shape[1] - 1) * square(v).sum(1)))  # noqa: E731
    out = []
    for gain in gains:
        d = (new + (seen - gain) * old - old)[rows]
        early = value(d[:, :first]) >= c.first_boundary(first)
        part = (square(d)[:, :first].sum(1) / square(d).sum(1)).round(2)
        bound = {g: c.second_boundary(both, g) for g in np.unique(part)}
        late = value(d) >= np.array([bound[g] for g in part])
        out.append([float(early.mean()), float((early | late).mean())])
    return out


def marks(name: str, out: dict) -> dict:
    """The five marks of the plan."""
    s, narrow = out["with numbers from the other groups"][name], out["against narrowing only"][name]
    cut = lambda kind: [v[kind]["cut"][0] for v in s.values()]  # noqa: E731
    off = lambda v: [abs(inside[-1] - 0.9) for inside in v["inside 50, 80, 90%, before and after"]]  # noqa: E731
    found = {
        "1. better than the recorded mix": min(cut("all days")) > 0 and out["together"][name]["statistic"] >= BOUND,
        "2. because of the disagreement": min(v["cut"][0] for v in narrow.values()) > 0,
        "3. repairs the hard days": all(off(v["far apart"])[1] < off(v["far apart"])[0] and v["far apart"]["cut"][0] >= 0 for v in s.values()),
        "4. no harm elsewhere": all(np.mean(cut(kind)) >= 0 for kind in ("June to August", "B of 1.25 or more")),
        "5. a test can answer": out["chance of an answer"][name]["at the average cut"][1] >= HALF,
    }
    return {k: bool(v) for k, v in found.items()} | {"worth a test": bool(all(found.values()))}


# --- commands --------------------------------------------------------------------


def kept() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8")) if AUDIT.exists() else {}


def keep(part: str, value: dict) -> None:
    tidy = lambda v: {str(k): tidy(u) for k, u in v.items()} if isinstance(v, dict) else [tidy(u) for u in v] if isinstance(v, (list, tuple)) else round(float(v), 5) if isinstance(v, (float, np.floating)) else v.item() if isinstance(v, np.generic) else v  # noqa: E731
    text = json.dumps(kept() | {part: tidy(value)}, indent=1)
    AUDIT.write_text(re.sub(r"\[[^\[\]{}]*\]", lambda m: " ".join(m[0].split()), text) + "\n", encoding="utf-8", newline="\n")


def study(some: dict[str, Group]) -> dict:
    pools, days = ({k: surface(g.y, g.parts, *more) for k, g in some.items() for more in [(g.apart,) * daily]} for daily in (0, 1))
    of = lambda n: days if n == DAILY else pools  # noqa: E731
    base = {k: np.mean(g.parts, axis=0) for k, g in some.items()}
    own = {n: {k: best([of(n)[k]], w) for k in some} for n, w in VARIANTS.items()}
    numbers = {n: {k: best([of(n)[j] for j in some if j != k], w) for k in some} for n, w in VARIANTS.items()}
    made = {n: {k: g.mixed(n, numbers[n][k]) for k, g in some.items()} for n in VARIANTS}
    out = {"numbers from the other groups": numbers, "numbers from all groups": {n: best(list(of(n).values()), w) for n, w in VARIANTS.items()}, "each group's own best": own,
           "with numbers from the other groups": {n: {k: score(g, made[n][k], base[k]) for k, g in some.items()} for n in VARIANTS},
           "against narrowing only": {n: {k: {q: v for q, v in om.against(g.x, made[n][k], made[NARROW][k]).items() if q in ("cut", "statistic")} for k, g in some.items()} for n in CANDIDATES},
           "together": {n: together(list(some.values()), list(made[n].values()), list(base.values())) for n in VARIANTS}}
    average = {n: float(np.mean([v["all days"]["cut"][0] for v in out["with numbers from the other groups"][n].values()])) for n in VARIANTS}
    out["average cut"], out["chance of an answer"] = average, {}
    g = some[RECENT]
    for n in CANDIDATES:
        w = c.weekly(pd.DataFrame({"new": ls.pinball(g.y, made[n][RECENT]), "old": ls.pinball(g.y, base[RECENT])}, index=g.x.index), g.x["local_day"])
        gains = [0.0, average[n], 2 * average[n], c.cut(w["new"], w["old"])]
        out["chance of an answer"][n] = dict(zip(("without a gain", "at the average cut", "at twice the average", "at the cut seen since January 2025"), chances(w["new"].to_numpy(), w["old"].to_numpy(), gains)))
    rival = max((BETWEEN, DAILY), key=average.get)
    out["candidate"] = rival if average[rival] - average[POOL] >= SIMPLER else POOL
    return out | {"marks": {n: marks(n, out) for n in CANDIDATES}}


def judge() -> None:
    if "judgement" in kept():
        raise SystemExit("this was judged, and that is done once")
    keep("judgement", study(groups()))
    show()


def after() -> None:
    """Looked at after the results; decides nothing."""
    judged, some = kept()["judgement"], groups()
    name = judged["candidate"]
    numbers, base = judged["numbers from the other groups"][name], {k: np.mean(g.parts, axis=0) for k, g in some.items()}
    made = {k: g.mixed(name, numbers[k]) for k, g in some.items()}
    everywhere = lambda g, new, old: {q: v for q, v in om.against(g.x, new, old).items() if q in ("cut", "statistic")}  # noqa: E731
    out = {"other tails": {f"{tail:g} times as long": {k: everywhere(g, pooled_mix.mixed(g.parts, *numbers[k], tail), base[k]) for k, g in some.items()} for tail in (0.5, 2)}}
    out["each group with its own best numbers"] = {n: {k: everywhere(g, g.mixed(n, own[k]), base[k]) for k, g in some.items()} for n, own in judged["each group's own best"].items()}
    # a rule that leaves all other days as they are recorded
    only = {k: np.where(g.kinds["far apart"][:, None], made[k], base[k]) for k, g in some.items()}
    few = {k: everywhere(g, only[k], base[k]) | {"share of the range loss on those days": float(ls.pinball(g.y, base[k])[g.kinds["far apart"]].sum() / ls.pinball(g.y, base[k]).sum())} for k, g in some.items()}
    average, g = float(np.mean([v["cut"][0] for v in few.values()])), some[RECENT]
    w = c.weekly(pd.DataFrame({"new": ls.pinball(g.y, only[RECENT]), "old": ls.pinball(g.y, base[RECENT])}, index=g.x.index), g.x["local_day"])
    out["only the days when they lie far apart"] = few | {"together": together(list(some.values()), list(only.values()), list(base.values())), "average cut": average, "chance at the average cut": chances(w["new"].to_numpy(), w["old"].to_numpy(), [average])[0]}
    keep("after the results", out)
    print(json.dumps(kept()["after the results"], indent=1))


def show() -> None:
    out = kept()["judgement"]
    for n in ("numbers from the other groups", "numbers from all groups", "each group's own best", "average cut", "together", "against narrowing only", "chance of an answer"):
        print(f"\n{n}")
        for k, v in out[n].items():
            print(f"  {k:16s} {json.dumps(v)}")
    for n, by in out["with numbers from the other groups"].items():
        print(f"\n{n}")
        for k, kinds in by.items():
            for kind, v in kinds.items():
                before, after = v["inside 50, 80, 90%, before and after"]
                print(f"  {k:13s}{kind:18s}{v['days']:5d} days  loss {v['loss'][0]:6.2f} to {v['loss'][1]:6.2f}  cut {100 * v['cut'][0]:5.2f}% ({100 * v['cut'][1]:.2f} to {100 * v['cut'][2]:.2f})  statistic {v['statistic']:5.1f}"
                      f"  inside {' '.join(f'{100 * i:.1f}' for i in before)} to {' '.join(f'{100 * i:.1f}' for i in after)}  width {v['width of the 90% range']:.3f}  mean error {v['mean error'][0]:.1f} to {v['mean error'][1]:.1f}")
    print(f"\ncandidate: {out['candidate']}\n{json.dumps(out['marks'], indent=1)}")


if __name__ == "__main__":
    {"judge": judge, "after": after, "show": show}[sys.argv[1]]()
