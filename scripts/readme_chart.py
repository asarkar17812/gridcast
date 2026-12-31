"""Draw the two figures of the READMEs: the results, and how the site runs on Amazon.

    python scripts/readme_chart.py

The results come from the saved scores in data/audit/combined_2026.json: average misses only, none of NYISO's own
values. The other figure shows what app/infra sets up. No other package is needed. The look is that of the app's
street. A picture on GitHub can't load a typeface, so the letters are drawn as outlines. They are kept in
docs/images/letters.json, taken from the app's two typefaces by

    python scripts/readme_chart.py --letters        (needs fonttools and brotli)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "data" / "audit" / "combined_2026.json"
FILE = ROOT / "docs" / "images" / "misses_2026.svg"
AMAZON = ROOT / "docs" / "images" / "amazon.svg"
LETTERS = ROOT / "docs" / "images" / "letters.json"
FONTS = ROOT / "app" / "client" / "public"
FACES = {"title": ("sansita.woff2", None), "text": ("overpass.woff2", 500), "strong": ("overpass.woff2", 750)}
CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;'()/%+-\u2212?_"

MODEL, RULE, ISO = "combined", "ISO, stronger simple rule", "ISO as published"
OPPONENTS = {RULE: "simple rule", ISO: "grid operator"}  # the names in the scores are "against ..."
GROUPS = [  # name in the scores, label, note
    ("all hours", "All hours", "January to November"),
    ("other months", "Outside summer", "the other eight months"),
    ("June-August", "Summer", "June to August"),
    ("5% of hours forecast highest", "Busiest hours", "top 5% by forecast"),
]

# The app's colours: app/client/src/theme.ts
COAL, PAPER, ROAD, YELLOW, TEAL, SKY, SOFT, GREEN = "#122022", "#f7f4e6", "#2a3234", "#ffcb2e", "#0b5f6b", "#9dd0dc", "#aab5b0", "#2d6b55"
HOUSES = [("ours", "Gridcast", YELLOW, COAL), ("rule", "Simple rule", PAPER, COAL), ("iso", "Grid operator", TEAL, "#cfe6ea")]  # wall, windows

WIDTH, HEIGHT, STREET = 720, 650, 424  # STREET: where the houses stand, which is zero
SCALE, FLOOR = 0.8, 20  # pixels for one MW; a row of windows for every 20 MW
LEFT, GROUP, HOUSE, GAP = 156, 142, 38, 3


def rows() -> list[dict]:
    """Average misses in MW, and the change against both opponents with its 95% interval in percent (negative = smaller misses)."""
    scores = json.loads(SCORES.read_text(encoding="utf-8"))
    out = []
    for key, label, note in GROUPS:
        row = dict(label=label, note=note, change={})
        for name, field in ((RULE, "rule"), (ISO, "iso")):
            group = scores[f"against {name}"][key]
            row[field] = group[name]["mae"]
            row["ours"] = group[MODEL]["mae"]
            cut, low, high = group[MODEL]["mae_gain"]
            row["change"][name] = (-100 * cut, -100 * high, -100 * low)
        out.append(row)
    return out


def signed(x: float) -> str:
    n = round(x)
    return ("+" if n > 0 else "\u2212" if n < 0 else "") + str(abs(n))


def said(change: tuple) -> tuple[str, str]:
    value, low, high = map(signed, change)
    return f"{value}%", f"({low} to {high}%)"


def alt_text() -> str:
    """The whole chart in words, for the README."""
    out = "Chart of how far next-day forecasts of electricity use missed on average, in MW, January to November 2026. Gridcast's were made afterward. Each forecast is a house, and a lower one is better. In brackets: 95% intervals."
    for r in rows():
        changes = ", ".join(f"{' '.join(said(r['change'][name]))} against the {short}" for name, short in OPPONENTS.items())
        out += f" {r['label']}: Gridcast {r['ours']:.0f}, simple rule {r['rule']:.0f}, grid operator {r['iso']:.0f}. Gridcast's misses: {changes}."
    return out


class Sheet:
    """An SVG that writes with outlines."""

    def __init__(self):
        self.faces = json.loads(LETTERS.read_text(encoding="utf-8"))
        self.parts, self.words, self.used = [], [], {}  # used: the letters that occur

    def length(self, words: str, size: float, face: str) -> float:
        letters = self.faces[face]
        return sum(letters[c][0] for c in words) * size / 1000

    def write(self, x: float, y: float, words: str, size: float = 15, face: str = "text", colour: str = COAL, anchor: str = "start"):
        if anchor == "middle":
            x -= self.length(words, size, face) / 2
        at, line = 0, []
        for c in words:
            step, outline = self.faces[face][c]
            if outline:
                name = f"{face}{ord(c)}"
                self.used[name] = outline
                line.append(f'<use href="#{name}" x="{at}"/>')
            at += step
        self.words.append(words)
        self.parts.append(f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 1000:g})" fill="{colour}">{"".join(line)}</g>')

    def box(self, x: float, y: float, w: float, h: float, fill: str, line: float = 0):
        edge = f' stroke="{COAL}" stroke-width="{line:g}"' if line else ""
        self.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{edge}/>')

    def arrow(self, *points: tuple, colour: str = COAL):
        """A line through the points, with a head at the last one."""
        (a, b), (x, y) = points[-2:]
        dx, dy = (x > a) - (x < a), (y > b) - (y < b)
        line = [*points[:-1], (x - 7 * dx, y - 7 * dy)]
        self.parts.append(f'<path d="M{"L".join(f"{p} {q}" for p, q in line)}" fill="none" stroke="{colour}" stroke-width="2"/>')
        self.parts.append(f'<path d="M{x} {y}L{x - 9 * dx - 5 * dy} {y - 9 * dy - 5 * dx}L{x - 9 * dx + 5 * dy} {y - 9 * dy + 5 * dx}z" fill="{colour}"/>')

    def sign(self, x: float, y: float, w: float, h: float, title: str, *lines: str, wall: str = PAPER, ink: str = COAL):
        """A box with a title and some smaller lines, in the middle of it."""
        self.box(x, y, w, h, wall, 1.5)
        top = y + (h - 18 - 16 * len(lines)) / 2 + 14
        self.write(x + w / 2, top, title, 14.5, "strong", ink, "middle")
        for n, words in enumerate(lines):
            self.write(x + w / 2, top + 17 + 16 * n, words, 12.5, "text", ink, "middle")


def house(sheet: Sheet, x: float, mw: float, wall: str, window: str):
    """A house as tall as the miss, measured from the street to the top of its roof."""
    top = round(STREET - SCALE * mw, 1)
    sheet.box(x, top, HOUSE, round(STREET - top, 1), wall, 1.5)
    for n in range(int(mw // FLOOR)):
        y = round(STREET - SCALE * FLOOR * (n + 1) + 5, 1)
        for side in (8, 22):
            sheet.box(x + side, y, 8, 8, window)
    sheet.box(x, top, HOUSE, 3.5, COAL)


def draw() -> Sheet:
    s = Sheet()
    data = rows()
    s.box(0, 0, WIDTH, HEIGHT, SKY)
    s.write(24, 46, "Smaller misses in 2026,", 31, "title")
    s.write(24, 80, "with forecasts made afterward", 31, "title")
    s.write(24, 109, "How far next-day forecasts were off on average, in megawatts (MW),", 15.5)
    s.write(24, 130, "January to November 2026. A lower house is better.", 15.5)
    s.box(0, STREET, WIDTH, HEIGHT - STREET, ROAD)
    for i, (_, name, wall, window) in enumerate(HOUSES):
        y = STREET - 154 + 28 * i
        s.box(24, y, 18, 18, wall, 1.5)
        s.write(50, y + 14, name, 15, "strong")
    s.write(24, STREET - 43, "A row of", 13)
    s.write(24, STREET - 27, "windows is", 13)
    s.write(24, STREET - 11, f"{FLOOR} MW", 13)
    for n, short in enumerate(OPPONENTS.values()):
        s.write(24, STREET + 86 + 50 * n, "Against the", 14, "strong", PAPER)
        s.write(24, STREET + 104 + 50 * n, short, 14, "strong", PAPER)
    s.write(24, HEIGHT - 34, "Percentages: how much larger or smaller Gridcast's misses are, so a minus is good.", 13, "text", PAPER)
    s.write(24, HEIGHT - 15, "In brackets: 95% intervals. Grey: the difference could be chance.", 13, "text", PAPER)
    for g, r in enumerate(data):
        left = LEFT + GROUP * g
        middle = left + (3 * HOUSE + 2 * GAP) / 2
        for h, (field, _, wall, window) in enumerate(HOUSES):
            x = left + h * (HOUSE + GAP)
            house(s, x, r[field], wall, window)
            s.write(x + HOUSE / 2, STREET - SCALE * r[field] - 7, f"{r[field]:.0f}", 16, "strong" if h == 0 else "text", anchor="middle")
        s.write(middle, STREET + 28, r["label"], 16.5, "strong", PAPER, "middle")
        s.write(middle, STREET + 47, r["note"], 12.5, "text", SOFT, "middle")
        for n, name in enumerate(OPPONENTS):
            clear = r["change"][name][1] * r["change"][name][2] > 0
            value, interval = said(r["change"][name])
            y = STREET + 88 + 50 * n
            s.write(middle, y, value, 20, "strong", YELLOW if clear else SOFT, "middle")
            s.write(middle, y + 18, interval, 13.5, "text", PAPER if clear else SOFT, "middle")
    return s


AMAZON_HEIGHT = 510
AMAZON_TEXT = (
    "How the site runs on Amazon. When someone visits: the visitor's browser asks CloudFront. It takes the pages from the website's S3 bucket, "
    "and passes requests to /api on to API Gateway, which asks a Lambda function in Python, which reads the data's S3 bucket. "
    "Every hour, at ten to: EventBridge Scheduler starts a second Lambda function. It gathers Gridcast's forecasts, records and scores from GitHub, "
    "the city's electricity use from the EIA and the weather from the National Weather Service and Iowa State University, and writes them to the data's bucket."
)


def draw_amazon() -> Sheet:
    """What app/infra sets up, without the budget alarm and the publishing by GitHub."""
    s = Sheet()
    s.box(0, 0, WIDTH, 312, SKY)
    s.box(0, 312, WIDTH, 198, ROAD)
    s.write(24, 44, "How the site runs on Amazon", 28, "title")
    s.box(24, 62, 14, 14, GREEN, 1.5)
    s.write(45, 74, "Gridcast's own Python", 13.5)
    s.box(196, 62, 14, 14, PAPER, 1.5)
    s.write(217, 74, "Amazon's services", 13.5)
    s.write(24, 128, "When someone visits", 16.5, "strong")
    s.write(24, 344, "Every hour, at ten to", 16.5, "strong", PAPER)
    s.arrow((104, 205), (138, 205))
    s.arrow((264, 190), (284, 190), (284, 130), (588, 130))
    s.arrow((264, 224), (302, 224))
    s.arrow((408, 224), (434, 224))
    s.arrow((532, 224), (588, 224))
    s.arrow((264, 440), (434, 440), colour=PAPER)
    s.arrow((408, 370), (484, 370), (484, 408), colour=PAPER)
    s.arrow((532, 440), (588, 440), colour=PAPER)
    s.write(290, 122, "pages", 12.5)
    s.write(269, 243, "/api", 12.5)
    s.write(558, 216, "reads", 12.5, anchor="middle")
    s.write(558, 432, "writes", 12.5, "text", PAPER, "middle")
    s.sign(24, 180, 80, 50, "Visitor", wall="#c2dfd3")
    s.sign(140, 168, 124, 74, "CloudFront", "one address, with", "copies near visitors")
    s.sign(590, 100, 106, 60, "S3", "the website")
    s.sign(304, 194, 104, 60, "API Gateway", "limits requests")
    s.sign(436, 194, 96, 60, "Lambda", "answers", wall=GREEN, ink=PAPER)
    s.sign(590, 194, 106, 276, "S3", "the data")
    s.sign(24, 384, 240, 112, "Public sources", "GitHub: forecasts, records, scores", "EIA: the city's electricity use",
           "National Weather Service and", "Iowa State University: weather", wall="#c2dfd3")
    s.sign(304, 340, 104, 60, "Scheduler", "EventBridge")
    s.sign(436, 410, 96, 60, "Lambda", "gathers", wall=GREEN, ink=PAPER)
    return s


def svg(s: Sheet | None = None, height: int = HEIGHT, words: str = "") -> str:
    """The results, or another sheet with its height and its description."""
    s = s or draw()
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" role="img" aria-labelledby="d">',
        f'<desc id="d">{words or alt_text()}</desc>',
        "<defs>", *(f'<path id="{name}" d="M0 0{outline}"/>' for name, outline in sorted(s.used.items())), "</defs>",
        *s.parts, "</svg>"]) + "\n"


def letters() -> dict:
    """The outlines of the two typefaces, 1000 units to the size of the type, each as steps from its own start."""
    from fontTools.pens.basePen import BasePen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    class Steps(BasePen):
        def __init__(self, glyphs):
            super().__init__(glyphs)
            self.at, self.path = (0, 0), []

        def step(self, kind, *points):
            points = [(round(x), round(y)) for x, y in points]
            self.path.append(kind + " ".join(f"{x - self.at[0]} {y - self.at[1]}" for x, y in points))
            self.at = points[-1]

        def _moveTo(self, p):
            self.step("m", p)
            self.start = self.at

        def _lineTo(self, p):
            self.step("l", p)

        def _curveToOne(self, a, b, c):
            self.step("c", a, b, c)

        def _qCurveToOne(self, a, b):
            self.step("q", a, b)

        def _closePath(self):
            self.path.append("z")
            self.at = self.start

    out = {}
    for face, (file, weight) in FACES.items():
        font = TTFont(FONTS / file)
        if weight:
            font = instantiateVariableFont(font, {"wght": weight})
        glyphs, names, unit = font.getGlyphSet(), font.getBestCmap(), 1000 / font["head"].unitsPerEm
        out[face] = {}
        for c in CHARACTERS:
            pen = Steps(glyphs)
            glyph = glyphs[names[ord(c)]]
            glyph.draw(TransformPen(pen, (unit, 0, 0, -unit, 0, 0)))
            out[face][c] = [round(glyph.width * unit), "".join(pen.path)]
    return out


if __name__ == "__main__":
    if "--letters" in sys.argv:
        faces = letters()
        lines = [f' "{face}": {{\n' + ",\n".join(f"  {json.dumps(c)}: {json.dumps(v)}" for c, v in drawn.items()) + "\n }" for face, drawn in faces.items()]
        LETTERS.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8", newline="\n")
        print(LETTERS.relative_to(ROOT).as_posix())
    for file, drawn in ((FILE, svg()), (AMAZON, svg(draw_amazon(), AMAZON_HEIGHT, AMAZON_TEXT))):
        file.write_text(drawn, encoding="utf-8", newline="\n")
        print(file.relative_to(ROOT).as_posix())
    print("description for the README:", ascii(alt_text()))
