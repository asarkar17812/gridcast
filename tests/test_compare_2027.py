"""The two comparisons on 2027: their formulas, their answers, and one whole year with a known result."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import arrival, live, load_models
from gridcast.ingestion import bronze, nyiso
from gridcast.load_score import LEVELS
from gridcast.timeutil import EASTERN

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_2027 as c  # noqa: E402
import live_report  # noqa: E402
from test_live import OnTime, at  # noqa: E402

WEEKS = pd.date_range("2027-01-04", periods=104, freq="7D")


def test_the_boundaries_are_the_published_ones():
    assert round(c.first_boundary(51), 3) == 2.242
    assert [round(c.second_boundary(104, g), 2) for g in (0.29, 0.5, 0.64)] == [2.27, 2.21, 2.16]
    assert c.second_boundary(104, 0.1) == c.second_boundary(104, 0.29) and c.second_boundary(104, 0.9) == c.second_boundary(104, 0.64)


def test_the_correction_has_the_higher_hurdle():
    losses, day = weeks(51, **{c.CORRECTED: (0.01, 0.05), c.SINGLE: (0.01, 0.05)})
    assert c.judge_mild(losses, day, 1)["claim"]["statistic"] == pytest.approx(c.passes(losses, day, c.SINGLE, c.AVERAGE, 0.0, 1)["statistic"] * 1.07 / 1.3)


def test_two_looks_let_through_two_and_a_half_percent():
    d = np.random.default_rng(1).normal(size=(40_000, 104)) * c.TOGETHER  # no gain; weeks as uneven as the factor allows for
    z1 = -d[:, :51].sum(1) / c.TOGETHER / 51**0.5
    z2 = -d.sum(1) / c.TOGETHER / 104**0.5
    late = c.stats.norm.isf(c.stats.t.sf(c.second_boundary(104, 51 / 104), 103))
    assert abs(((z1 >= c.FIRST) | (z2 >= late)).mean() - 0.025) < 0.0025


def test_the_statistic_is_the_published_formula():
    new, old = np.array([9.0, 11.0, 8.0, 10.0]), np.array([10.0, 11.5, 10.0, 10.5])
    d = new - 1.02 * old
    by_hand = -d.sum() / (1.07 * np.sqrt(4 / 3 * ((d - d.mean()) ** 2).sum()))
    assert c.statistic(new, old, -0.02) == pytest.approx(by_hand)
    assert c.statistic(old, old) == 0.0  # no difference at all is no gain


def weeks(count, **cuts):
    """Weekly losses on one day a week. Each method cuts the average's loss by a mean and a scatter."""
    day, rng = pd.Series(WEEKS[:count]), np.random.default_rng(0)
    old = 1000 + 50 * rng.normal(size=count)
    noise = rng.permutation(np.linspace(-1, 1, count))
    return pd.DataFrame({c.AVERAGE: old} | {k: old * (1 - mean - spread * noise) for k, (mean, spread) in cuts.items()}), day


@pytest.mark.parametrize("single, rule, answer, still_open", [
    ((0.00, 0.03), (-0.06, 0.0), "may replace", False),
    ((-0.01, 0.10), (-0.06, 0.0), "insufficient evidence", True),
    ((-0.03, 0.03), (-0.09, 0.0), "more than 2% worse", False),
    ((0.00, 0.03), (0.00, 0.0), "not better than the simple rule", False),
])
def test_the_answers_of_the_single_model(single, rule, answer, still_open):
    losses, day = weeks(51, **{c.SINGLE: single, c.RULE: rule})
    said = c.judge_single(losses, day, 1)
    assert answer in said["answer"] and said["open"] is still_open


def test_without_a_summer_lead_the_single_model_does_not_pass():
    losses, day = weeks(51, **{c.SINGLE: (0.0, 0.03), c.RULE: (-0.06, 0.0)})
    losses.loc[day.dt.month.isin([6, 7, 8]), c.RULE] = losses[c.SINGLE] - 1
    said = c.judge_single(losses, day, 1)
    assert said["claim 1"]["holds"] and said["claim 2"]["holds"] and "insufficient" in said["answer"] and said["open"]


@pytest.mark.parametrize("look, gain, answer, still_open", [
    (1, (0.03, 0.05), "better than the average", False), (1, (0.01, 0.10), "runs on", True), (1, (-0.001, 0.05), "no gain", False),
    (2, (0.01, 0.10), "not shown: the correction is dropped", False), (2, (0.02, 0.05), "better than the average", False),
])
def test_the_answers_of_the_correction(look, gain, answer, still_open):
    losses, day = weeks(c.LOOKS[look][2], **{c.CORRECTED: gain})
    said = c.judge_mild(losses, day, look)
    assert answer in said["answer"] and said["open"] is still_open
    assert ("first_years_share" in said["claim"]) == (look == 2)


def test_the_second_look_reads_only_the_second_claim():
    losses, day = weeks(104, **{c.SINGLE: (0.0, 0.05), c.RULE: (0.0, 0.05)})
    assert "claim 1" not in c.judge_single(losses, day, 2)


def test_too_few_days_are_named():
    year = pd.date_range("2027-01-04", "2027-12-26")
    mild = year[~year.month.isin([6, 7, 8])]
    assert c.enough(year, mild, 1) == {"single": [], "mild_day": []}
    lacking = c.enough(year[~year.isin(pd.date_range("2027-06-01", "2027-06-20"))], mild[80:], 1)
    assert "72 days in June to August 2027" in lacking["single"][0] and "185 days that the correction may change in 2027" in lacking["mild_day"][0]
    # the second look asks for days of 2028 only: what 2027 lacked was settled at the first
    later = pd.date_range("2028-01-01", "2028-12-31")
    assert c.enough(later, later, 2) == {"single": [], "mild_day": []} and all(len(v) == 2 and "in 2028" in v[0] for v in c.enough(year, mild, 2).values())


# --- two whole years -----------------------------------------------------------


@pytest.fixture(scope="module")
def years(tmp_path_factory):
    """Every day of 2027 and 2028 saved as the daily run saves it, with simple models whose errors are known, and the final score made."""
    folder = tmp_path_factory.mktemp("years")
    put = pytest.MonkeyPatch()
    for name, value in {"OUT": folder / "forecasts", "LIVE": folder / "live"}.items():
        put.setattr(live, name, value)
    put.setattr(live, "FROZEN_FILES", {"main": ["baselines.py"], "timing": ["timeutil.py"]})
    put.setattr(bronze, "ROOT", folder)
    put.setattr(bronze, "BRONZE", folder / "bronze")
    put.setattr(arrival, "Record", OnTime)
    put.setattr(live_report, "METHODS", {"main": live_report.METHODS["main"]})
    (folder / "live" / "inputs").mkdir(parents=True)
    (folder / "forecasts").mkdir()
    (folder / "data" / "audit").mkdir(parents=True)

    hours = pd.date_range("2027-01-01", "2029-01-01", freq="h", inclusive="left", tz=EASTERN).tz_convert("UTC")
    local = hours.tz_convert(EASTERN)
    day = pd.to_datetime(local.strftime("%Y-%m-%d"))
    load = pd.Series(5000.0 + 30 * np.sin(np.arange(len(hours))), index=hours)
    week = ((day - pd.Timestamp("2027-01-04")).days // 7).to_numpy()
    wobble = np.random.default_rng(0).normal(size=110)[week]
    # the average runs 60 MW high, the single model 50, the simple rule 90. It has turned warmer, so the correction lowers
    x = pd.DataFrame({"load": load, "iso": load + 60 + 5 * wobble, "better_by": 10 + 5 * np.random.default_rng(1).normal(size=110)[week], "local_hour": local.hour, "local_day": day,
                      "iso_day_max": 6500.0, "blend_tmean": 5.0, "blend_tmean_1": 5.0, "blend_tmean_2": 0.0, "wind": 4.0 + wobble, "cloud": 50.0, "site_spread": 1.0}, index=hours)
    offsets = np.arange(-3, 4) * 20.0
    model = lambda sign: lambda xt, yt, rows: (rows["iso"] + sign * rows["better_by"]).to_numpy()[:, None] + offsets  # noqa: E731
    put.setattr(load_models, "PARTS", {"linear": model(1), "boosted trees": model(0), "weather-driven": model(-1)})
    methods = {"model": x["iso"], "strong_rule": x["iso"] + 30, "benchmark": x["iso"] + 40, "iso": x["iso"] + 50}
    versions = {p: live.version(p) for p in ("numpy", "pandas", "scipy", "lightgbm")} | {"python": live.platform.python_version()}
    sums = {s: live.code_checksums(s) for s in ("main", "timing")}
    (live.OUT / "frozen.json").write_text(json.dumps(sums | {"versions": versions, "lock": "x"}))
    code = {f"{k}_code_sha256": live.sha(json.dumps(v, sort_keys=True).encode()) for k, v in zip(("model", "timing"), sums.values())}
    for month in pd.period_range("2027-01", "2028-12", freq="M"):
        x.iloc[:24].to_parquet(live.LIVE / f"train_{month}.parquet")
    line = None
    with (live.OUT / "ledger.jsonl").open("wb") as ledger:
        for d, rows in x.groupby("local_day"):
            text = f"{d:%Y-%m-%d}"
            table = pd.DataFrame({"local_hour": rows["local_hour"], "iso_forecast": rows["iso"]}
                                 | {f"{m}_q{round(q * 100):02d}": v.loc[rows.index] + o for m, v in methods.items() for q, o in zip(LEVELS, offsets)}).rename_axis("valid_time_utc")
            live.file_of(text, "main").write_bytes(table.round(2).to_csv(lineterminator="\n").encode())
            snapshot = live.LIVE / "inputs" / f"{text}.main.parquet"
            rows.assign(load=np.nan).to_parquet(snapshot)
            entry = {"day": text, "set": "main", "made_at": f"{d - live.DAY:%Y-%m-%d}T09:30:00-05:00", "by_10am": True, "missing_inputs": [], "methods": list(methods), "frozen_code": True,
                     "forecast_sha256": live.sha(live.file_of(text, "main").read_bytes()), "inputs_sha256": live.sha(snapshot.read_bytes()),
                     "training_sha256": live.sha((live.LIVE / f"train_{d:%Y-%m}.parquet").read_bytes()), "versions": versions, "previous_line_sha256": line and live.sha(line), **code}
            line = json.dumps(entry).encode()
            ledger.write(line + b"\n")
    of = lambda first, last: load[(day >= first) & (day <= last)]  # noqa: E731
    put.setattr(live_report, "actual_load", of)
    put.setattr(live_report, "expected_high", lambda first, last: pd.Series(20.0, index=pd.date_range(first, last)))
    put.setattr(c, "load_as_scored", lambda first, last, until: of(first, last))
    put.setattr(live, "now", at("2028-03-02 12:00"))
    table = live_report.check()
    assert (table["does not count"] == "").all() and len(table) == 731
    put.setattr(live_report, "check", lambda: table)
    final = live_report.score(table[table["day"] <= live_report.TEST[1]], ("main",), "final")
    (folder / "data" / "audit" / "load_2027.json").write_text(json.dumps({"scored_on": "2028-03-02", "main": {"scores": final}}))
    yield folder
    put.undo()


@pytest.fixture
def world(years, monkeypatch):
    for kept in (years / "data" / "audit").glob("compare_*"):
        kept.unlink()
    monkeypatch.setattr(c, "parts_again", lambda x, workers, made=c.parts_again: made(x, 1))  # other processes would not see these models
    return years


def test_a_whole_year_gives_the_known_answer_once(world, capsys):
    c.score(1)
    kept = json.loads((world / "data" / "audit" / "compare_2027.json").read_text())
    assert (kept["days_with_lost_files"], kept["days_not_made_again_within_1_MW"]) == ([], []) and kept["largest_difference_on_the_others_MW"] < 0.02
    single, mild = kept["single"], kept["mild_day"]
    assert single["days"] == mild["days"] == 357 and single["hours"] == 357 * 24  # 14 March has 23 hours, 7 November 25
    assert "may replace" in single["answer"] and single["claim 1"]["weeks"] == 51 and "better than the average" in mild["answer"]
    scores = single["deciding nothing"]["scores"]
    assert scores[c.AVERAGE]["mae"] - scores[c.SINGLE]["mae"] == pytest.approx(10, abs=1.5) and scores[c.RULE]["mae"] - scores[c.AVERAGE]["mae"] == pytest.approx(30, abs=0.1)
    # 0.244 of a quarter of the 120 MW range is 7 MW, and nothing in June to August
    assert 4 < mild["deciding nothing"]["scores"][c.AVERAGE]["mae"] - mild["deciding nothing"]["scores"][c.CORRECTED]["mae"] < 7
    assert "may replace" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="made only once"):
        c.score(1)
    monkey = pytest.MonkeyPatch()
    monkey.setattr(live, "now", at("2029-03-02 12:00"))
    with pytest.raises(SystemExit, match="ended at the first look"):
        c.score(2)
    monkey.undo()


def test_nothing_is_made_too_early_or_with_other_code(world, monkeypatch, capsys):
    monkeypatch.setattr(live, "now", at("2028-02-29 23:00"))
    with pytest.raises(SystemExit, match="Not before 01 March 2028"):
        c.score(1)
    monkeypatch.setattr(live, "now", at("2028-03-02 12:00"))
    with monkeypatch.context() as m:
        m.setattr(c, "MILD_DAY", "another file")
        with pytest.raises(SystemExit, match="mild_day.py"):
            c.score(1)
    final = world / "data" / "audit" / "load_2027.json"
    text = final.read_text()
    final.unlink()
    with pytest.raises(SystemExit, match="after the final score"):
        c.score(1)
    final.write_text(text)
    monkeypatch.setattr(c, "load_as_scored", lambda *_, before=c.load_as_scored: before(*_) + 1)  # a later version of NYISO's file
    with pytest.raises(SystemExit, match="not the days or the load of the final score"):
        c.score(1)
    assert not (world / "data" / "audit" / "compare_2027.json").exists() and capsys.readouterr().out == ""


def test_a_lost_training_table_costs_the_single_model_a_month_and_the_correction_nothing(world):
    table = live.LIVE / "train_2027-07.parquet"
    kept = table.read_bytes()
    table.write_bytes(b"damaged")
    try:
        made = c.result(1, pd.Timestamp("2028-03-02"), 1)
    finally:
        table.write_bytes(kept)
    assert len(made["days_not_made_again_within_1_MW"]) == 31 and made["single"]["days"] == 326 and made["mild_day"]["days"] == 357
    assert made["single"]["answer"].startswith("incomplete: 61 days in June to August 2027")


def test_with_every_training_table_lost_the_correction_is_still_compared(world, monkeypatch):
    real = c.remake_days.damaged
    monkeypatch.setattr(c.remake_days, "damaged", lambda e: [*real(e), "train_x.parquet is missing"])
    made = c.result(1, pd.Timestamp("2028-03-02"), 1)
    assert made["single"]["answer"].startswith("incomplete: 0 days in 2027") and "better" in made["mild_day"]["answer"]
    json.dumps(made, allow_nan=False)


def gone(monkeypatch, day):
    """The day's forecast file was lost after the final score."""
    table = live_report.check()
    lost = table.assign(**{"does not count": table["does not count"].mask(table["day"] == day, "file is missing")})
    lost.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: lost)


@pytest.mark.parametrize("day, days, reported", [("2027-05-04", 356, ["2027-05-04"]), ("2027-01-02", 357, [])])
def test_a_forecast_lost_since_the_final_score_costs_its_day_only(world, monkeypatch, day, days, reported):
    gone(monkeypatch, day)
    made = c.result(1, pd.Timestamp("2028-03-02"), 1)
    assert made["single"]["days"] == made["mild_day"]["days"] == days and made["days_with_lost_files"] == reported


def test_a_load_file_stored_later_on_the_day_of_the_final_score_is_told_apart(world, monkeypatch):
    noon, evening = pd.Timestamp("2028-03-02 17:00", tz="UTC"), pd.Timestamp("2028-03-02 23:00", tz="UTC")
    monkeypatch.setattr(bronze, "read_manifest", lambda source: [{"key": "load/202705", "retrieved_at": t.isoformat()} for t in (noon, evening)])
    monkeypatch.setattr(c, "load_as_scored", lambda first, last, until, before=c.load_as_scored: before(first, last, until) + (until >= evening))
    assert c.result(1, pd.Timestamp("2028-03-02"), 1)["single"]["days"] == 357


def test_the_second_look_reads_two_years_and_only_what_is_open(world, monkeypatch):
    audit = world / "data" / "audit"
    (audit / "compare_2027.json").write_text(json.dumps({"single": {"open": False}, "mild_day": {"open": True}}))
    with pytest.raises(SystemExit, match="Not before 01 March 2029"):
        c.score(2)
    monkeypatch.setattr(live, "now", at("2029-03-02 12:00"))
    c.score(2)
    kept = json.loads((audit / "compare_2028.json").read_text())
    assert "single" not in kept and "better than the average" in kept["mild_day"]["answer"]
    assert kept["mild_day"]["claim"]["weeks"] == 104 and kept["mild_day"]["days"] == 728 and 0.3 < kept["mild_day"]["claim"]["first_years_share"] < 0.7


def test_there_is_no_second_look_if_the_frozen_files_changed(world, monkeypatch):
    table = live_report.check()
    for since, stops in (("2028-12-10", True), ("2028-12-31", True), ("2029-01-01", False)):
        changed = table.assign(**{"does not count": table["does not count"].mask(table["day"] >= since, "made with changed code")})
        changed.attrs = table.attrs
        monkeypatch.setattr(live_report, "check", lambda changed=changed: changed)
        if stops:
            with pytest.raises(SystemExit, match="frozen files changed"):
                c.result(2, pd.Timestamp("2029-03-02"), 1)
        else:
            assert c.result(2, pd.Timestamp("2029-03-02"), 1)["mild_day"]["days"] == 728
    one_bad_day = table.assign(**{"does not count": table["does not count"].mask(table["day"] == "2028-06-10", "made with changed code")})
    one_bad_day.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: one_bad_day)
    assert c.result(2, pd.Timestamp("2029-03-02"), 1)["mild_day"]["days"] == 727


def test_there_is_no_second_look_if_the_daily_run_ended(world, monkeypatch):
    table = live_report.check()
    short = table[table["day"] < "2028-11-20"]
    short.attrs = table.attrs
    monkeypatch.setattr(live_report, "check", lambda: short)
    with pytest.raises(SystemExit, match="ended before December 2028"):
        c.result(2, pd.Timestamp("2029-03-02"), 1)


def test_a_model_that_does_not_come_out_again_is_left_out_for_all(world, monkeypatch):
    real = load_models.PARTS["linear"]
    monkeypatch.setitem(load_models.PARTS, "linear", lambda xt, yt, rows: real(xt, yt, rows) + 6.0 * (rows["local_day"] == "2027-05-04").to_numpy()[:, None])
    made = c.result(1, pd.Timestamp("2028-03-02"), 1)
    assert made["days_not_made_again_within_1_MW"] == ["2027-05-04"] and made["single"]["days"] == 356 and made["mild_day"]["days"] == 357


def test_the_load_files_are_those_stored_by_the_day_of_the_final_score(monkeypatch):
    rows = [{"key": f"load/2027{m:02d}", "retrieved_at": when, "value": v} for m in (1, 2) for when, v in
            (("2027-06-01T12:00:00+00:00", 1.0), ("2028-03-03T04:59:00+00:00", 2.0), ("2028-03-03T05:01:00+00:00", 3.0))]  # midnight in New York is 05:00 UTC
    monkeypatch.setattr(bronze, "read_manifest", lambda source: rows)
    monkeypatch.setattr(nyiso, "parse_month", lambda report, row: pd.DataFrame({"zone": ["N.Y.C.", "WEST"], "valid_time": pd.Timestamp(row["key"][5:] + "02", tz="UTC"), "value": [row["value"], 9.0]}))
    end, stored = c.moments(pd.Timestamp("2028-03-02"))
    months = pd.Timestamp("2027-01-01"), pd.Timestamp("2027-02-28")
    assert LOAD_AS_SCORED(*months, end).tolist() == [2.0, 2.0] and stored == pd.Timestamp("2028-03-03T04:59Z")
    assert LOAD_AS_SCORED(*months, stored - pd.Timedelta(seconds=1)).tolist() == [1.0, 1.0]


LOAD_AS_SCORED = c.load_as_scored


def test_the_correction_is_the_file_the_rule_names():
    assert live.sha(Path(c.mild_day.__file__).read_bytes().replace(b"\r\n", b"\n")) == c.MILD_DAY
