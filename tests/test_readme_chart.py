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


def test_the_saved_charts_are_what_the_saved_scores_give():
    for mode, path in CHART["FILES"].items():
        assert path.read_text(encoding="utf-8") == CHART["draw"](mode)
        assert path.relative_to(ROOT).as_posix() in README


def test_the_description_for_screen_readers_gives_every_number_in_the_chart():
    alt = re.search(r'<img src="docs/images/load_error_2026.svg".* alt="([^"]+)"', README).group(1)
    assert alt == CHART["alt_text"]()
    for shown in re.findall(r">(\(?[+\u2212]?\d+(?: to [+\u2212]?\d+)?%?\)?)</text>", CHART["draw"]("light")):
        assert shown.strip("()") in alt


def test_bar_lengths_are_proportional_to_the_errors():
    drawn = [float(w) + 4 for w in re.findall(rf'<path d="M{CHART["LEFT"]} \d+h([\d.]+)a4', CHART["draw"]("light"))]
    errors = [r[k] for r in CHART["rows"]() for k in ("iso", "ours")]
    assert len(drawn) == len(errors) == 8
    assert all(abs(w / mw - drawn[0] / errors[0]) < 1e-3 for w, mw in zip(drawn, errors))


def test_the_load_numbers_in_the_text_match_the_scores():
    s = saved("load_2026.json")
    cut, low, high = (100 * x for x in s["against ISO as published"]["all hours"][MODEL]["mae_gain"])
    assert f"**Its misses were {cut:.0f}% smaller than the grid operator's** ({low:.0f} to {high:.0f}%)" in TEXT
    wape = saved("baselines.json")["forecast"]["load"]["ISO forecast (posted D-1)"]["2026"]["wape"]
    assert f"within about {wape:.0%} of actual use" in TEXT
    cut, low, high = (100 * x for x in s["against ISO, stronger simple rule"]["all hours"][MODEL]["mae_gain"])
    assert f"a simple fix of the operator's forecast, its misses were {cut:.0f}% smaller ({low:.0f} to {high:.0f}%)" in TEXT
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
