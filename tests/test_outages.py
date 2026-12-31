"""Power outages: no forecast sees a later day, the small program for Amazon gives what the tested method gives, and the site is told no more than was tested."""
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from gridcast import outage_forecast as small
from gridcast import outages as o

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import outages_on_amazon  # noqa: E402
import power_outages as study  # noqa: E402

TODAY = date(2026, 7, 16)
ROWS = {"TMP": "tmp", "DPT": "dpt", "GST": "gst", "Q06": "q06", "T03": "t03", "PSN": "psn", "PZR": "pzr"}


def bulletin(station: str, day: date, seed: int) -> tuple[str, list[dict]]:
    """A made-up station bulletin of 06 UTC, as NOAA's text and as rows of the archive that the study used."""
    rng, run = np.random.default_rng(seed), datetime(day.year, day.month, day.day, 6)
    ahead = list(range(6, 73, 3))
    v = {"TMP": rng.integers(60, 100, 23), "DPT": rng.integers(40, 75, 23), "GST": rng.integers(5, 45, 23), "Q06": rng.integers(0, 90, 23), "T03": rng.integers(0, 60, 23), "PSN": rng.integers(0, 60, 23), "PZR": rng.integers(0, 30, 23)}
    there = lambda name, i: (i % 2 == 0 and not (name == "Q06" and i == 0 and seed % 2)) if name == "Q06" else True  # noqa: E731  rain stands under every second hour, and sometimes not under the first
    lines = [f" {station}    NBM  NBS GUIDANCE    {run:%m/%d/%Y}  0600 UTC", " UTC " + "".join(f"{(run + timedelta(hours=h)).hour:3d}" for h in ahead), " FHR " + "".join(f" {h:02d}" for h in ahead)]
    lines += [f" {name} " + "".join(f"{v[name][i]:3d}" if there(name, i) else "   " for i in range(23)) for name in ROWS]
    table = [{"station": station, "runtime": f"{run}", "ftime": f"{run + timedelta(hours=h)}", **{c: v[n][i] if there(n, i) else None for n, c in ROWS.items()}} for i, h in enumerate(ahead)]
    return "\n".join(lines), table


def week_of_runs() -> tuple[dict, pd.DataFrame]:
    texts, table = {}, []
    for back in range(4):
        day = TODAY - timedelta(days=back)
        both = [bulletin(s, day, 10 * back + i) for i, s in enumerate(small.STATIONS)]
        texts[day] = [t for t, _ in both]
        table += [row for _, rows in both for row in rows]
    return texts, pd.DataFrame(table)


def reports(until: date, days: int = 380, seed: int = 1) -> pd.DataFrame:
    """Made-up reports: more in some districts, some of the same building, some without a building's number, some twice."""
    rng, rows = np.random.default_rng(seed), []
    for back in range(days):
        for area in o.DISTRICTS:
            for _ in range(rng.poisson(0.2 + 0.02 * int(area[1:]))):
                house = int(rng.integers(1, 4))
                rows.append({"unique_key": str(len(rows)), "created_date": f"{until - timedelta(days=back)}T{rng.integers(0, 24):02d}:10:00.000", "community_board": f"{area[1:]} {o.BOROUGHS[area[0]].upper()}",
                             "bbl": "" if house == 1 else f"{area}{house}", "latitude": "40.7", "longitude": f"-73.{house}"})
    rows += [rows[0], {**rows[1], "unique_key": "x", "community_board": "0 Unspecified"}]
    return pd.DataFrame(rows)


def counted(table: pd.DataFrame, until: date, monkeypatch, tmp_path) -> pd.DataFrame:
    monkeypatch.setattr(study.data, "HOME", tmp_path)
    monkeypatch.setattr(study.data, "REPORTS", {"all": ""})
    monkeypatch.setitem(study.LAST, "reports", pd.Timestamp(until))
    table.to_csv(tmp_path / "all.csv", index=False)
    return study.buildings_reported()


def test_the_small_program_gives_what_the_tested_method_gives(monkeypatch, tmp_path):
    texts, archive = week_of_runs()
    table = reports(TODAY + timedelta(days=2))
    seen = counted(table, TODAY + timedelta(days=2), monkeypatch, tmp_path)
    known = table[table["created_date"].str[:10] <= f"{TODAY - timedelta(days=2)}"]  # what the city has published that morning
    weights = small.weights()
    days = small.forecast(TODAY, texts, known.to_csv(index=False), weights)
    weather = o.daily_weather(o.bulletin_rows(archive, blend=True))
    assert list(days) == [TODAY + timedelta(days=h) for h in o.AHEAD]
    for h, (day, made) in enumerate(days.items()):
        d = o.lately(seen, h)
        d = d[d["day"] == pd.Timestamp(day)].join(weather[h], on="day")
        assert len(d) == 59 == len(made["areas"]) and d[list(o.WEATHER)].notna().all().all()
        for kind, name in (("weather", "chance"), ("usual", "usual")):
            expected = study.chance("reports", d, kind, np.array(weights[str(h)][kind]), weights[str(h)][f"{kind}_size"])
            np.testing.assert_allclose([made["areas"][a][name] for a in d["area"]], expected, rtol=1e-9)


def test_a_missing_older_run_does_not_stop_the_forecast_but_a_missing_new_one_does():
    texts, _ = week_of_runs()
    lines, weights = reports(TODAY - timedelta(days=2), 365).to_csv(index=False), small.weights()
    assert len(small.forecast(TODAY, texts | {TODAY - timedelta(days=2): None}, lines, weights)) == 3
    with pytest.raises(ValueError, match="no weather run"):
        small.forecast(TODAY, texts | {TODAY: None}, lines, weights)


def test_no_forecast_is_made_from_reports_that_stop_too_early():
    texts, _ = week_of_runs()
    with pytest.raises(ValueError, match="not complete"):
        small.forecast(TODAY, texts, reports(TODAY - timedelta(days=3), 365).to_csv(index=False), small.weights())


def test_what_is_known_of_the_reports_ends_two_days_before_the_making(monkeypatch, tmp_path):
    seen = counted(reports(TODAY), TODAY, monkeypatch, tmp_path)
    for h in o.AHEAD:
        later = seen.copy()
        later.iloc[-(h + o.REPORTS_LATE) :] = 99  # the days from the day before the making of today's forecast on
        a, b = (o.lately(t, h).query("day == @last") for t, last in ((seen, seen.index[-1]), (later, seen.index[-1])))
        pd.testing.assert_frame_equal(a, b)


def test_a_warning_counts_only_if_it_was_sent_by_ten_and_even_if_it_was_cancelled(monkeypatch, tmp_path):
    event = lambda name, sent, a, b: {"name": name, "product_id": f"{sent}-KOKX-X", "issue": a, "expire": b}  # noqa: E731
    events = [event("Heat Advisory", "202607151300", "2026-07-16T15:00Z", "2026-07-17T00:00Z"),  # sent at 9:00 in New York on the day before
              event("Wind Advisory", "202607151500", "2026-07-16T15:00Z", "2026-07-16T20:00Z"),  # an hour too late for tomorrow's forecast
              event("Flood Watch", "202607151200", "2026-07-16T15:00Z", "2026-07-15T18:00Z")]  # called off before it began
    (tmp_path / "alerts").mkdir()
    (tmp_path / "alerts" / "Z.json").write_text(json.dumps({"events": events}), encoding="utf-8")
    monkeypatch.setattr(study.data, "HOME", tmp_path)
    monkeypatch.setattr(study.data, "ZONES", {"Z": "3"})
    tomorrow, today = (study.warnings(h).loc[(pd.Timestamp("2026-07-16"), "3")] for h in (1, 0))
    assert tomorrow[tomorrow > 0].index.tolist() == ["warned_heat", "warned_rain"]
    assert today[today > 0].index.tolist() == ["warned_heat", "warned_rain", "warned_wind"]
    assert [study.kind(n) for n in ("Severe Thunderstorm Warning", "Coastal Flood Advisory", "Winter Storm Watch", "Flood Advisory")] == ["storm", None, "snow", "rain"]


def test_the_chance_of_two_is_that_of_a_negative_binomial():
    from scipy.stats import nbinom
    for mean, size in ((0.05, 0.7), (0.6, 2.5), (3.0, 1e6)):
        true = nbinom.sf(1, size, size / (size + mean))
        assert o.chance_of_two(mean, size) == pytest.approx(true, rel=1e-6) and small.chance(np.log(mean), size) == pytest.approx(true, rel=1e-6)


def test_the_site_never_gets_a_chance_above_what_held_in_the_test():
    areas = {"101": {"chance": 0.31, "usual": 0.123456}, "102": {"chance": 0.0002, "usual": 0.21}}
    out = small.for_site({TODAY: {"areas": areas, "why": ["heat"]}}, datetime(2026, 7, 16, 13, 41, tzinfo=timezone.utc))
    assert out["made"] == "2026-07-16T13:41:00Z" and "boroughs" not in out and "reported to 311" in out["districts"]["event"]
    assert out["districts"]["days"] == [{"day": "2026-07-16", "why": ["heat"], "areas": {"101": {"chance": 0.2, "usual": 0.123, "top": True}, "102": {"chance": 0.001, "usual": 0.2, "usual_top": True}}}]


def test_a_station_is_found_with_a_few_small_reads(monkeypatch):
    names = [f"K{a}{b}{c}" for a in "ABCDEFGHJKLMN" for b in "AEJNRWY" for c in "ACRY"]
    names = sorted({*names, *small.STATIONS})
    file, reads = "\n".join(bulletin(n, TODAY, i)[0] for i, n in enumerate(names)).encode(), []

    def ask(address, headers):
        first, last = map(int, headers["Range"][6:].split("-"))
        reads.append(last - first)
        return file[first : last + 1], {}

    monkeypatch.setattr(small, "ask", ask)
    for station in small.STATIONS:
        found = small.block("the file", len(file), station)
        assert found.strip() == bulletin(station, TODAY, names.index(station))[0].strip()
    assert len(reads) < 50


def test_amazon_gets_the_same_program_and_little_power():
    whole = outages_on_amazon.template()
    start = whole.index("        ZipFile: |\n") + len("        ZipFile: |\n")
    inside = whole[start : whole.index("\n  StartRole:")]
    code = "\n".join(line[10:] for line in inside.split("\n"))
    space = {"__name__": "index", "__file__": "index.py"}
    exec(compile(code, "index.py", "exec"), space)  # noqa: S102  our own file
    assert space["weights"]() == small.weights() and callable(space["run"])
    rights = whole[: whole.index("  Run:\n")]
    assert rights.count("Action:") == 4 and "s3:PutObject" in rights and "s3:Delete" not in rights and "s3:GetObject" not in rights


def test_the_second_start_of_a_morning_changes_nothing(monkeypatch):
    kept = {}

    class Storage:
        def list_objects_v2(self, Bucket, Prefix):
            return {"KeyCount": sum(b == Bucket and k.startswith(Prefix) for b, k in kept)}

        def put_object(self, Bucket, Key, Body, ContentType, IfNoneMatch=None):
            assert not (IfNoneMatch and (Bucket, Key) in kept)
            kept[Bucket, Key] = json.loads(Body)

    monkeypatch.setitem(sys.modules, "boto3", type("boto3", (), {"client": staticmethod(lambda name: Storage())}))
    monkeypatch.setenv("BUCKET", "site")
    monkeypatch.setenv("RECORD", "record")
    made = []
    monkeypatch.setattr(small, "make", lambda today, weights: made.append(today) or {today: {"areas": {"101": {"chance": 0.3, "usual": 0.1}}, "why": []}})
    first, second = small.run({}, None), small.run({}, None)
    assert len(made) == 1 and first["made"] == second["made before"] == f"{made[0]}.json" and set(kept) == {("site", "outages.json"), ("record", first["made"])}
    assert kept["record", first["made"]]["days"][f"{made[0]}"]["areas"]["101"]["chance"] == 0.3  # kept whole, to be scored


def test_the_audit_file_holds_no_source_data():
    text = (ROOT / "data" / "audit" / "power_outages.json").read_text(encoding="utf-8")
    kept = json.loads(text)
    assert set(kept) == {"judged", "after_review", "about_the_record"} and len(text) < 60_000
    assert kept["judged"]["reports"]["1"]["against_usual"][1] > 0 > kept["judged"]["homes"]["1"]["against_warned"][1]  # the verdicts of the page
