"""The README's chart and the numbers beside it must match the saved scores, and the figure of the site its set-up."""
import json
import re
import runpy
from calendar import month_name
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
            assert (low < 0 < high) == (r["label"] == "Busiest hours")
    clear, chance = (svg.count(f'scale(0.02)" fill="{CHART[colour]}"') for colour in ("YELLOW", "SOFT"))
    assert (clear, chance) == (6, 2)


def test_the_figure_of_the_site_matches_its_set_up():
    text = CHART["AMAZON_TEXT"]
    assert CHART["AMAZON"].read_text(encoding="utf-8") == CHART["svg"](CHART["draw_amazon"](), CHART["AMAZON_HEIGHT"], text)
    assert f'<img src="../docs/images/amazon.svg" width="820" alt="{text}">' in (ROOT / "app" / "README.md").read_text(encoding="utf-8")
    infra = "".join(f.read_text(encoding="utf-8") for f in sorted((ROOT / "app" / "infra").glob("*.tf")))
    assert 'schedule_expression          = "cron(50 * * * ? *)"' in infra and "Every hour, at ten to" in text
    drawn = {"aws_s3_bucket": "S3", "aws_lambda_function": "Lambda", "aws_apigatewayv2_api": "API Gateway",
             "aws_cloudfront_distribution": "CloudFront", "aws_scheduler_schedule": "EventBridge Scheduler"}
    assert all(f'resource "{kind}"' in infra and name in text for kind, name in drawn.items())


def test_the_load_numbers_in_the_text_match_the_scores():
    s, backup = saved("combined_2026.json"), saved("load_2026.json")
    against = [s[f"against {name}"] for name in CHART["OPPONENTS"]]
    rule, iso = (group["all hours"][name]["mae"] for group, name in zip(against, CHART["OPPONENTS"]))
    ours = against[0]["all hours"][MODEL]["mae"]
    year = saved("baselines.json")["forecast"]["load"]["ISO forecast (posted D-1)"]["2026"]
    assert abs(year["mae"] - iso) < 1e-6  # the same hours, so Gridcast's share of the city's use follows from the operator's
    use, = {f"{year['wape'] * mae / iso:.0%}" for mae in (ours, rule, iso)}  # one figure for all three
    first, last = (month_name[int(month[-2:])] for month in (min(s["by month"]), max(s["by month"])))
    assert re.search(rf"from {first} to {last} 2026, Gridcast missed by {ours:.0f} megawatts on average and the operator by {iso:.0f},", TEXT)
    assert f"the operator's forecast, corrected for its recent misses. It missed by {rule:.0f}. All three are about {use} of what the city uses." in TEXT
    for group in against:
        low, high = group["5% of hours forecast highest"][MODEL]["mae_gain"][1:]
        assert low < 0 < high and "At the busiest hours there was no clear difference from either opponent." in TEXT
    assert "were made afterward, in December 2026. The same days helped to choose how it works, so expect it to do less well on new days." in TEXT
    alone = backup["against benchmark"]["all hours"]
    earlier = alone["FINAL MODEL (average of three)"]["mae"]
    assert f"finished on December 24 before it was scored on 2026, missed by {earlier:.0f} megawatts on the same days." in TEXT
    top = saved("combined_days_2026.json")["9,000 MW or more"]
    assert f"the real figure 90% of the time. They managed {s['against benchmark']['all hours'][MODEL]['cover_90']:.0%}, but only {top['model']['cover_90']:.0%} on the {top['days']} days" in TEXT
    assert top["model"]["bias"] > 0 and "the forecast itself was too high" in TEXT  # bias: forecast less actual use
    best = min(("linear", "boosted trees", "weather-driven"), key=lambda name: alone[name]["mae"])
    assert best == "weather-driven" and "[strongest model](src/gridcast/load_models/weather.py)" in TEXT


def test_the_operators_steady_error_in_the_text_matches_the_scores():
    s = saved("what_each_part_adds.json")["10:00, recent years"]["mean error"]["all hours"]
    gain = s["loss"]["NYISO"] - s["loss"]["the three models"]
    assert round(s["a fixed correction for each hour"]["MW"][0] / gain, 1) == 0.5
    assert "About half of the earlier model's gain on the operator in 2025 and 2026 was a [fixed correction for each hour]" in TEXT
    misses = saved("why_simple_works.json")["mean miss of each hour"]["2025 to November 2026, other months"]  # actual use less forecast
    years = [saved("baselines.json")["forecast"]["load"]["ISO forecast (posted D-1)"][y] for y in ("2025", "2026")]
    use = sum(y["n"] * y["mae"] / y["wape"] for y in years) / sum(y["n"] for y in years)  # of all months: that of the other months is not saved
    assert f"Outside summer the operator's forecast was [about {sum(misses) / len(misses) / use:.0%} too low]" in TEXT


def test_the_filter_was_weaker_in_2025():
    s = saved("assimilation.json")["score 2025"]["all hours"]
    assert all(s["Bayesian filter"][k] > s["frozen model"][k] for k in ("mae", "pinball")) and "Kalman filter with MCMC. Weaker in 2025 |" in TEXT


def test_the_battery_sentence_in_the_text_matches_the_scores():
    gain, low, high = saved("shortrange_2025.json")["ours"]["battery"]["checks | $0"]["main_vs_raised"]  # $0: without wear
    assert low < 0 < gain < high and "In 2025, without wear or fees, price forecasts did not clearly beat a simple bidding rule" in TEXT
