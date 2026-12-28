"""The README's chart and the numbers beside it must match the saved scores."""
import json
import re
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHART = runpy.run_path(str(ROOT / "scripts" / "readme_chart.py"))
README = (ROOT / "README.md").read_text(encoding="utf-8")
TEXT = " ".join(README.split())
MODEL = CHART["MODEL"]


def saved(name: str) -> dict:
    return json.loads((ROOT / "data" / "audit" / name).read_text(encoding="utf-8"))


def test_the_saved_chart_is_what_the_saved_scores_give():
    assert CHART["FILE"].read_text(encoding="utf-8") == CHART["svg"]()


def test_the_description_for_screen_readers_gives_every_number_in_the_chart():
    path = CHART["FILE"].relative_to(ROOT).as_posix()
    alt = re.search(rf'<img src="{path}".* alt="([^"]+)"', README).group(1)
    assert alt == CHART["alt_text"]()
    numbers = [w for w in CHART["draw"]().words if re.fullmatch(r"\(?[+\u2212]?\d+(?: to [+\u2212]?\d+)?%?\)?", w)]
    assert len(numbers) == 4 * (3 + 2 * 2)
    assert all(re.search(rf"(?<![\d+\u2212]){re.escape(n)}(?!\d)", alt) for n in numbers)


def test_the_houses_are_as_tall_as_the_misses():
    roofs = re.findall(rf'<rect x="[\d.]+" y="[\d.]+" width="{CHART["HOUSE"]}" height="([\d.]+)" fill="[^"]+" stroke', CHART["svg"]())
    misses = [r[k] for r in CHART["rows"]() for k in ("ours", "rule", "iso")]
    assert len(roofs) == len(misses) == 12
    assert all(abs(float(tall) - CHART["SCALE"] * mw) < 0.06 for tall, mw in zip(roofs, misses))


def test_a_difference_that_could_be_chance_is_grey():
    svg = CHART["svg"]()
    for r in CHART["rows"]():
        for _, low, high in r["change"].values():
            assert (low < 0 < high) == (r["label"] in ("Summer", "Busiest hours"))
    assert svg.count(f'scale(0.02)" fill="{CHART["YELLOW"]}"') == svg.count(f'scale(0.02)" fill="{CHART["SOFT"]}"') == 4


def test_the_load_numbers_in_the_text_match_the_scores():
    s = saved("load_2026.json")
    cut, low, high = (100 * x for x in s["against ISO as published"]["all hours"][MODEL]["mae_gain"])
    assert f"**Its misses were {cut:.0f}% smaller than the grid operator's** ({low:.0f} to {high:.0f}%)" in TEXT
    wape = saved("baselines.json")["forecast"]["load"]["ISO forecast (posted D-1)"]["2026"]["wape"]
    assert f"within about {wape:.0%} of actual use" in TEXT
    cut, low, high = (100 * x for x in s["against ISO, stronger simple rule"]["all hours"][MODEL]["mae_gain"])
    assert f"Against it, Gridcast's were {cut:.0f}% smaller ({low:.0f} to {high:.0f}%)" in TEXT
    assert f"**It helps outside summer ({s['against ISO as published']['other months'][MODEL]['mae_gain'][0]:.0%} smaller). In summer no gain could be shown.**" in TEXT
    low, high = s["against ISO as published"]["June-August"][MODEL]["mae_gain"][1:]
    assert low < 0 < high
    cut, low, high = s["against ISO as published"]["5% of hours forecast highest"][MODEL]["mae_gain"]
    assert low < cut < 0 < high and "When the city uses the most electricity it did no better, and possibly worse." in TEXT
    top = saved("load_days_2026.json")["9,000 MW or more"]
    assert f"90% of the time did so {s['against benchmark']['all hours'][MODEL]['cover_90']:.0%} of the time, but only {top['model']['cover_90']:.0%} on the {top['days']} days" in TEXT


def test_the_battery_numbers_in_the_text_match_the_scores():
    s = saved("shortrange_2025.json")["ours"]["battery"]
    gain, low, high = (100 * x for x in s["price bids | $0 | boosted trees"]["gain_vs_day_ahead"])
    assert f"added {gain:.1f}% ({low:.0f} to {high:.0f}%) to its simulated 2025 earnings" in TEXT
    gain, low, high = s["checks | $0"]["main_vs_raised"]
    assert low < 0 < gain < high and "their lead over a simple bidding rule could be chance." in TEXT
