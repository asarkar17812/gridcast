"""Draw the README's chart from the saved scores in data/audit/load_2026.json.

    python scripts/readme_chart.py

It holds average errors only, none of NYISO's own values, and needs no plotting
package. There are two files because GitHub shows a light or a dark page.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "data" / "audit" / "load_2026.json"
FILES = {"light": ROOT / "docs/images/load_error_2026.svg", "dark": ROOT / "docs/images/load_error_2026_dark.svg"}
ISO, MODEL = "ISO as published", "FINAL MODEL (average of three)"
GROUPS = [  # name in the scores, label, note
    ("all hours", "All hours", "January to November"),
    ("other months", "Outside summer", "January to May, Sept. to Nov."),
    ("June-August", "Summer", "June to August"),
    ("5% of hours forecast highest", "Busiest hours", "top 5% by operator's forecast"),
]
COLOURS = {
    "light": dict(page="#ffffff", ink="#191919", soft="#59636e", line="#c2c2c2", ours="#257de0", iso="#8c959f"),
    "dark": dict(page="#0d1117", ink="#f0f6fc", soft="#9198a1", line="#3d444d", ours="#338ced", iso="#7d8590"),
}
WIDTH, LEFT, FULL, MAX_MW = 600, 226, 240, 350  # FULL pixels stand for MAX_MW; narrow, so that it stays readable on a phone
TOP, STEP, BAR = 146, 66, 20


def rows() -> list[dict]:
    """Average errors in MW, and the change with its 95% interval in percent (negative = smaller error)."""
    scores = json.loads(SCORES.read_text(encoding="utf-8"))["against ISO as published"]
    out = []
    for key, label, note in GROUPS:
        cut, low, high = scores[key][MODEL]["mae_gain"]
        out.append(dict(label=label, note=note, iso=scores[key][ISO]["mae"], ours=scores[key][MODEL]["mae"],
                        change=-100 * cut, low=-100 * high, high=-100 * low))
    return out


def signed(x: float) -> str:
    n = round(x)
    return ("+" if n > 0 else "\u2212" if n < 0 else "") + str(abs(n))


def alt_text() -> str:
    """The whole chart in words, for the README."""
    return "Bar chart of how far next-day forecasts of electricity use missed on average, in MW, January to November 2026, with the change and its 95% interval. " + " ".join(
        f"{r['label']}: grid operator {r['iso']:.0f}, Gridcast {r['ours']:.0f} ({signed(r['change'])}%, {signed(r['low'])} to {signed(r['high'])}%)." for r in rows())


def bar(y: float, mw: float, colour: str) -> str:
    w = FULL * mw / MAX_MW
    return f'<path d="M{LEFT} {y}h{w - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1 -4 4h-{w - 4:.1f}z" fill="{colour}"/>'


def draw(mode: str) -> str:
    c = COLOURS[mode]
    data = rows()
    height = TOP + STEP * len(data) + 52
    right = WIDTH - 12

    def text(x, y, s, size=15, colour="ink", weight=400, anchor="start"):
        return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{c[colour]}" text-anchor="{anchor}">{s}</text>'

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" role="img" aria-labelledby="t d" font-family="system-ui, -apple-system, \'Segoe UI\', sans-serif">',
        '<title id="t">Average miss of next-day forecasts of electricity use, January to November 2026</title>',
        f'<desc id="d">{alt_text()}</desc>',
        f'<rect width="{WIDTH}" height="{height}" fill="{c["page"]}"/>',
        text(12, 30, "Smaller misses overall, but no measurable gain in summer", 20, weight=600),
        text(12, 53, "How far next-day forecasts missed on average, in megawatts (MW),", 14, "soft"),
        text(12, 72, "January to November 2026. Shorter is better.", 14, "soft"),
        f'<rect x="{LEFT}" y="97" width="12" height="12" rx="3" fill="{c["iso"]}"/>', text(LEFT + 18, 108, "Grid operator", 14, "soft"),
        f'<rect x="{LEFT + 124}" y="97" width="12" height="12" rx="3" fill="{c["ours"]}"/>', text(LEFT + 142, 108, "Gridcast", 14, "soft"),
        text(right, 99, "Change", 14, "soft", anchor="end"), text(right, 116, "(95% interval)", 14, "soft", anchor="end"),
    ]
    for i, r in enumerate(data):
        y = TOP + STEP * i - 12
        out += [
            text(12, y + 17, r["label"], 16, weight=600), text(12, y + 36, r["note"], 13, "soft"),
            bar(y, r["iso"], c["iso"]), text(round(LEFT + FULL * r["iso"] / MAX_MW + 8, 1), y + 15, f"{r['iso']:.0f}"),
            bar(y + BAR + 2, r["ours"], c["ours"]),
            text(round(LEFT + FULL * r["ours"] / MAX_MW + 8, 1), y + BAR + 17, f"{r['ours']:.0f}", weight=600),
            text(right, y + 17, f"{signed(r['change'])}%", 16, weight=600, anchor="end"),
            text(right, y + 36, f"({signed(r['low'])} to {signed(r['high'])}%)", 13, "soft", anchor="end"),
        ]
    out += [
        f'<path d="M{LEFT} {TOP - 18}V{TOP + STEP * len(data) - 18}" stroke="{c["line"]}" stroke-width="1"/>',
        text(12, height - 32, "A minus means smaller misses. The busiest hours are also in the groups above.", 13, "soft"),
        text(12, height - 14, "Computed from NYISO data on electricity use.", 13, "soft"),
        "</svg>",
    ]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    for mode, path in FILES.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(draw(mode), encoding="utf-8", newline="\n")
        print(path.relative_to(ROOT).as_posix())
    print("description for the README:", ascii(alt_text()))
