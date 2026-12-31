"""Draw the flow charts and result charts of the documentation.

    python scripts/doc_figures.py            draws every figure
    python scripts/doc_figures.py NAME ...   draws only these

Each figure is described in docs/images/source/NAME.json and drawn into docs/images/NAME.svg, in the look of the
README's chart and with its letters (scripts/readme_chart.py). The same file gives the words for screen readers. After
drawing, the program prints the line that the page needs, and a line for each further page named in "also". tests/test_doc_figures.py checks that figure, page and
description agree, and that every number in a chart is written on its page.

Three kinds, and in every one a text may hold only the characters of CHARACTERS in readme_chart.py:

flow       "columns": 3, "boxes": {"name": {"at": [column, row], "title": "...", "text": "...", "look": "source"}},
           "arrows": [["from", "to", "label"]], "alt": "the whole chart in words"
           A box may have "wide": 2 to span columns. Columns may be halves (0.5) to center a box. "look" is one of LOOKS.
           An arrow runs straight between neighbors and otherwise bends halfway. A fourth entry "left" or "right" leads it
           around that side, for a way back. "key": {"source": "from outside"} explains the colors.
intervals  "axis": "...", "rows": [{"label": "...", "note": "...", "value": "3.2", "low": "1.5", "high": "5.0"},
           {"group": "..."}], "unit": "%". Numbers are written as on the page. To the right is better. A dot is
           full if its interval leaves out zero. "sides": ["worse", "better"] names the two sides of zero.
           "level": "97.5%" for intervals other than 95%.
bars       "rows": [{"label": "...", "note": "...", "value": "119", "look": "ours"}], "unit": " MW". Bars start at zero.
           "low" and "high" add an interval.

day, year and ranges are drawings for one page each.
"""
import json
import math
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "docs" / "images" / "source"
chart = runpy.run_path(str(ROOT / "scripts" / "readme_chart.py"))
Sheet, WIDTH = chart["Sheet"], chart["WIDTH"]
COAL, PAPER, ROAD, YELLOW, TEAL, SKY, SOFT = (chart[c] for c in ("COAL", "PAPER", "ROAD", "YELLOW", "TEAL", "SKY", "SOFT"))
MINT, WHITE, GREY = "#c2dfd3", "#ffffff", "#5c6a6b"

LOOKS = {  # wall and ink of a box
    "source": (MINT, COAL),  # comes from outside
    "step": (PAPER, COAL),  # something is done
    "ours": (YELLOW, COAL),  # a forecast or a result of Gridcast
    "question": (TEAL, PAPER),  # a decision
    "end": (ROAD, PAPER),  # nothing follows
}
EDGE, GAP, LINE = 24, 34, 1.5  # margin, space between boxes, outline
TITLE, TEXT, NOTE = 15, 13.5, 13  # sizes of type


def wrap(sheet, words: str, width: float, size: float, face: str = "text", even: bool = False) -> list[str]:
    """Lines no wider than this. "|" forces a new line. Even lines are as narrow as their number allows."""

    def lines_of(part: str, width: float) -> list[str]:
        lines, line = [], ""
        for word in part.split():
            longer = f"{line} {word}".strip()
            if line and sheet.length(longer, size, face) > width:
                lines.append(line)
                longer = word
            line = longer
        return [*lines, line]

    out = []
    for part in words.split("|"):
        lines = lines_of(part, width)
        if max(sheet.length(line, size, face) for line in lines) > width + 0.5:
            raise ValueError(f"does not fit: {part!r}")
        while even and len(lines) > 1:
            narrower = lines_of(part, max(sheet.length(line, size, face) for line in lines) - 0.5)
            if len(narrower) > len(lines) or narrower == lines or max(sheet.length(line, size, face) for line in narrower) > width:
                break
            lines = narrower
        out += lines
    return out


def head(sheet, spec: dict) -> float:
    """The title and the line under it. Returns where the picture may begin."""
    y = 18
    for line in wrap(sheet, spec["title"], WIDTH - 2 * EDGE, 27, "title"):
        y += 29
        sheet.write(EDGE, y, line, 27, "title")
    for n, line in enumerate(wrap(sheet, spec["note"], WIDTH - 2 * EDGE, 15) if spec.get("note") else []):
        y += 25 if n == 0 else 20
        sheet.write(EDGE, y, line, 15)
    return y + 22


def street(sheet, y: float) -> int:
    """The strip of road under every figure. Returns the height of the whole."""
    sheet.box(0, y, WIDTH, 16, ROAD)
    for x in range(12, WIDTH, 48):
        sheet.box(x, y + 7, 24, 2, YELLOW)
    return round(y + 16)


# ---------------------------------------------------------------- flow charts


def crosses(line: tuple, box: tuple) -> bool:
    """Whether a level or upright line runs through a box."""
    (a, b), (c, d) = line
    x, y, w, h = box
    return min(a, c) < x + w - 1 and max(a, c) > x + 1 and min(b, d) < y + h - 1 and max(b, d) > y + 1


def route(a: tuple, b: tuple, side: str | None) -> list[tuple]:
    """The way of an arrow from box to box."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    if side:
        x = 11 if side == "left" else WIDTH - 11
        start, end = (ax, bx) if side == "left" else (ax + aw, bx + bw)
        return [(start, ay + ah / 2), (x, ay + ah / 2), (x, by + bh / 2), (end, by + bh / 2)]
    if abs(ay - by) < 1:  # the same row
        y = ay + min(ah, bh) / 2
        return [(ax + aw, y), (bx, y)] if bx > ax else [(ax, y), (bx + bw, y)]
    down = by > ay
    start, end = (ay + ah, by) if down else (ay, by + bh)
    left, right = max(ax, bx), min(ax + aw, bx + bw)
    if right - left > 30:  # one above the other
        x = (left + right) / 2
        for middle in (bx + bw / 2, ax + aw / 2):
            if left + 12 < middle < right - 12:
                x = middle
                break
        return [(x, start), (x, end)]
    turn = end - GAP / 2 if down else end + GAP / 2
    x, z = ax + aw / 2, bx + bw / 2
    return [(x, start), (x, turn), (z, turn), (z, end)]


def flow(sheet, spec: dict) -> int:
    columns = spec["columns"]
    unit = (WIDTH - 2 * EDGE - GAP * (columns - 1)) / columns
    boxes, lines = {}, {}
    for name, box in spec["boxes"].items():
        width = unit * box.get("wide", 1) + GAP * (box.get("wide", 1) - 1)
        lines[name] = (wrap(sheet, box["title"], width - 18, TITLE, "strong", True), wrap(sheet, box["text"], width - 18, TEXT, even=True) if box.get("text") else [])
        boxes[name] = [EDGE + box["at"][0] * (unit + GAP), box["at"][1], width, 20 + 18 * len(lines[name][0]) + 17 * len(lines[name][1])]
    top = head(sheet, spec)
    if spec.get("key"):
        x = EDGE
        for look, words in spec["key"].items():
            sheet.box(x, top - 6, 14, 14, LOOKS[look][0], LINE)
            sheet.write(x + 21, top + 6, words, NOTE)
            x += 21 + sheet.length(words, NOTE, "text") + 24
        top += 26
    y = top
    for row in sorted({box[1] for box in boxes.values()}):  # rows as high as their highest box
        names = [name for name, box in boxes.items() if spec["boxes"][name]["at"][1] == row]
        height = max(boxes[name][3] for name in names)
        for name in names:
            boxes[name][1], boxes[name][3] = y, height
        y += height + GAP
    for arrow in spec["arrows"]:
        a, b, label, side = (*arrow, None, None)[:4]
        way = route(boxes[a], boxes[b], side)
        for step in zip(way, way[1:]):
            hit = [name for name, box in boxes.items() if name not in (a, b) and crosses(step, box)]
            if hit:
                raise ValueError(f"the arrow from {a} to {b} runs through {hit}")
        sheet.arrow(*[(round(p, 1), round(q, 1)) for p, q in way])
        if label:
            (p, q), (r, s) = way[0], way[1]
            if abs(q - s) < 1:  # beside a level arrow there is little room: above its middle
                if sheet.length(label, NOTE, "strong") > abs(r - p) - 2:
                    raise ValueError(f"no room for the label {label!r}")
                sheet.write((p + r) / 2 + (3 if r < p else -3), q - 7, label, NOTE, "strong", COAL, "middle")  # clear of the tip
            else:
                sheet.write(p + 7, q + (18 if s > q else -9), label, NOTE, "strong")
    for name, (x, top, w, h) in boxes.items():
        wall, ink = LOOKS[spec["boxes"][name].get("look", "step")]
        sheet.box(round(x, 1), round(top, 1), round(w, 1), h, wall, LINE)
        titles, texts = lines[name]
        at = top + (h - 18 * len(titles) - 17 * len(texts)) / 2 + 14
        for line in titles:
            sheet.write(x + w / 2, at, line, TITLE, "strong", ink, "middle")
            at += 18
        for line in texts:
            sheet.write(x + w / 2, at - 1, line, TEXT, "text", ink, "middle")
            at += 17
    return street(sheet, y - GAP + 22)


# ---------------------------------------------------------------- charts


def steps(low: float, high: float) -> list[float]:
    """Round numbers for the axis, four to eight of them."""
    size = 10 ** math.floor(math.log10(high - low))
    size = next(size * k for k in (0.1, 0.2, 0.25, 0.5, 1, 2) if (high - low) / (size * k) <= 7)
    return [size * n for n in range(math.floor(low / size), math.ceil(high / size) + 1)]


def said(row: dict, unit: str) -> tuple[str, str]:
    minus = lambda n: n.replace("-", "\u2212")
    return f"{minus(row['value'])}{unit}", f"({minus(row['low'])} to {minus(row['high'])})" if "low" in row else ""


def rows_of(sheet, spec: dict, draw_mark) -> int:
    """What intervals and bars share: labels to the left, the picture in the middle, the numbers to the right."""
    unit = spec.get("unit", "%")
    rows = spec["rows"]
    data = [row for row in rows if "value" in row]
    ends = [float(row[k]) for row in data for k in ("value", "low", "high") if k in row]
    ticks = steps(min(0, *ends), max(0, *ends))
    left = EDGE + spec.get("label_width", 220) + 14
    numbers = max(sheet.length(a, 15, "strong") + (sheet.length(b, NOTE, "text") + 6 if b else 0) for a, b in (said(row, unit) for row in data))
    right = WIDTH - EDGE - numbers - 16
    place = lambda v: round(left + (v - ticks[0]) / (ticks[-1] - ticks[0]) * (right - left), 1)
    top = head(sheet, spec)
    sheet.box(0, top, WIDTH, 0, PAPER)  # its height is set once it is known
    paper = len(sheet.parts) - 1
    y = top + 24
    if spec.get("axis"):
        for line in wrap(sheet, spec["axis"], WIDTH - 2 * EDGE, NOTE):
            sheet.write(EDGE, y, line, NOTE, "text", GREY)
            y += 18
    if spec.get("sides"):
        worse, better = spec["sides"]
        if ticks[0] < 0 and place(0) - left > sheet.length(worse, NOTE, "strong") + 8:
            sheet.write(place(0) - 8 - sheet.length(worse, NOTE, "strong"), y + 4, worse, NOTE, "strong", GREY)
        sheet.write(place(0) + 8, y + 4, better, NOTE, "strong", GREY)
        y += 14
    start = y
    grid = len(sheet.parts)
    for row in rows:
        if "group" in row:
            y += 27
            sheet.write(EDGE, y, row["group"], 14.5, "strong")
            y += 5
            continue
        labels = wrap(sheet, row["label"], left - EDGE - 14, 14.5)
        notes = wrap(sheet, row["note"], left - EDGE - 14, NOTE) if row.get("note") else []
        height = max(34, 14 + 18 * len(labels) + 16 * len(notes))
        middle = y + height / 2
        at = middle - (18 * len(labels) + 16 * len(notes)) / 2 + 14
        for line in labels:
            sheet.write(EDGE, at, line, 14.5)
            at += 18
        for line in notes:
            sheet.write(EDGE, at - 1, line, NOTE, "text", GREY)
            at += 16
        draw_mark(sheet, row, place, round(middle, 1))
        value, interval = said(row, unit)
        sheet.write(right + 16, middle + 5, value, 15, "strong")
        if interval:
            sheet.write(right + 22 + sheet.length(value, 15, "strong"), middle + 5, interval, NOTE)
        y += height
    lines = [f'<path d="M{place(t)} {start:g}V{y + 6:g}" stroke="{COAL if abs(t) < 1e-9 else "#d6d6c8"}" stroke-width="{1.5 if abs(t) < 1e-9 else 1}"/>' for t in ticks]
    sheet.parts[grid:grid] = lines  # behind the marks
    for t in ticks:
        sheet.write(place(t), y + 21, f"{t:g}".replace("-", "\u2212") + (unit if unit == "%" else ""), 12.5, "text", GREY, "middle")
    y += 34
    for line in wrap(sheet, spec["foot"], WIDTH - 2 * EDGE, NOTE) if spec.get("foot") else []:
        y += 17
        sheet.write(EDGE, y - 2, line, NOTE, "text", GREY)
    y += 12 if spec.get("foot") else 0
    sheet.parts[paper] = f'<rect x="0" y="{top:g}" width="{WIDTH}" height="{y - top:g}" fill="{PAPER}"/>'
    return street(sheet, y)


def intervals(sheet, spec: dict) -> int:
    def mark(sheet, row, place, y):
        clear = float(row["low"]) * float(row["high"]) > 0
        colour = TEAL if clear else GREY
        sheet.parts.append(f'<path d="M{place(float(row["low"]))} {y}H{place(float(row["high"]))}" stroke="{colour}" stroke-width="2.5"/>')
        sheet.parts.append(f'<circle cx="{place(float(row["value"]))}" cy="{y}" r="6" fill="{TEAL if clear else PAPER}" stroke="{colour}" stroke-width="2.5"/>')

    return rows_of(sheet, {"foot": f"Lines are {spec.get('level', '95%')} intervals. A full dot: the interval leaves out zero. A hollow one: it could be chance.", "sides": ["worse", "better"], **spec}, mark)


def bars(sheet, spec: dict) -> int:
    def mark(sheet, row, place, y):
        value = float(row["value"])
        wall = {"ours": YELLOW, "rule": WHITE, "iso": TEAL}.get(row.get("look"), MINT)
        x = min(place(0), place(value))
        sheet.box(x, y - 9, round(abs(place(value) - place(0)), 1), 18, wall, LINE)
        if "low" in row:
            sheet.parts.append(f'<path d="M{place(float(row["low"]))} {y}H{place(float(row["high"]))}" stroke="{COAL}" stroke-width="2"/>')

    return rows_of(sheet, spec, mark)


# ---------------------------------------------------------------- three drawings of their own


def day(sheet, spec: dict) -> int:
    """Two days from left to right, with each forecast: when its knowledge ends, and the hours it is for."""
    hour, y = (WIDTH - 2 * EDGE) / 48, head(sheet, spec)
    place = lambda h: round(EDGE + h * hour, 1)
    top, lane = y, 74
    bottom = top + 36 + lane * len(spec["rows"])
    sheet.box(place(24), top, place(48) - place(24), bottom - top, PAPER, LINE)
    sheet.box(EDGE, top, place(24) - EDGE, bottom - top, "#b9dee6", LINE)
    for name, h in zip(spec["days"], (12, 36)):
        sheet.write(place(h), top + 22, name, TITLE, "strong", COAL, "middle")
    for h in range(6, 48, 6):
        if h != 24:
            sheet.parts.append(f'<path d="M{place(h)} {top + 32}V{bottom}" stroke="{SOFT}" stroke-width="1"/>')
        sheet.write(place(h), bottom + 18, f"{h % 24:02d}:00", NOTE, "text", COAL, "middle")
    for n, row in enumerate(spec["rows"]):
        y = top + 36 + lane * n
        at, first = place(row["at"]), place(row["first"])
        sheet.parts.append(f'<path d="M{at} {y + 48}H{first}" stroke="{COAL}" stroke-width="2" stroke-dasharray="3 4"/>')
        sheet.box(first, y + 37, round(place(48) - first, 1), 22, YELLOW, LINE)
        sheet.parts.append(f'<circle cx="{at}" cy="{y + 48}" r="8" fill="{TEAL}" stroke="{COAL}" stroke-width="{LINE}"/>')
        sheet.write((first + place(48)) / 2, y + 53, row["covers"], NOTE, "strong", COAL, "middle")
        side = (EDGE, place(24)) if row["at"] < 24 else (place(24), WIDTH - EDGE)  # the words stay in their own day
        x = min(at, side[1] - max(sheet.length(row["title"], TITLE, "strong"), sheet.length(row["text"], NOTE, "text")))
        if x - 8 < side[0]:
            raise ValueError(f"no room for {row['text']!r}")
        sheet.write(x - 8, y + 11, row["title"], TITLE, "strong")
        sheet.write(x - 8, y + 28, row["text"], NOTE)
    y = bottom + 42
    sheet.parts.append(f'<circle cx="{EDGE + 8}" cy="{y - 4}" r="8" fill="{TEAL}" stroke="{COAL}" stroke-width="{LINE}"/>')
    sheet.write(EDGE + 24, y + 1, spec["dot"], NOTE)
    x = EDGE + 24 + sheet.length(spec["dot"], NOTE, "text") + 26
    sheet.box(x, y - 13, 26, 18, YELLOW, LINE)
    sheet.write(x + 34, y + 1, spec["bar"], NOTE)
    return street(sheet, y + 22)


def year(sheet, spec: dict) -> int:
    """A road through the months of the test, with a sign at each date."""
    step = (WIDTH - 2 * EDGE) / spec["months"]
    place = lambda m: round(EDGE + m * step, 1)
    signs = []
    for sign in spec["signs"]:
        lines, w = wrap(sheet, sign["text"], sign["width"] - 14, NOTE, even=True), sign["width"]
        left = min(max(EDGE, place(sign["at"]) - w * sign.get("lean", 0.5)), WIDTH - EDGE - w)
        signs.append((sign, lines, round(left, 1), w, 32 + 16 * len(lines), sign.get("above", True)))
    for n, (_, _, x, w, _, above) in enumerate(signs):
        if any(above == up and x < z + v + 6 and z < x + w + 6 for _, _, z, v, _, up in signs[:n]):
            raise ValueError("two signs overlap")
    road = head(sheet, spec) + max(h for *_, h, above in signs if above) + 20
    low = road + 34 + 20
    a, b = spec["counts"]
    sheet.box(0, road, WIDTH, 34, ROAD)
    sheet.box(place(a), road, round(place(b) - place(a), 1), 34, YELLOW, LINE)
    sheet.write((place(a) + place(b)) / 2, road + 22, spec["counts_label"], TITLE, "strong", COAL, "middle")
    for sign, lines, left, w, h, above in signs:
        x, top = place(sign["at"]), road - 20 - h if above else low
        sheet.parts.append(f'<path d="M{x} {road if above else road + 34}V{top + h if above else top}" stroke="{COAL}" stroke-width="3"/>')
        wall, ink = LOOKS[sign.get("look", "step")]
        sheet.box(left, top, w, h, wall, LINE)
        for n, line in enumerate(lines):
            sheet.write(left + w / 2, top + 38 + 16 * n, line, NOTE, "text", ink, "middle")
        sheet.write(left + w / 2, top + 21, sign["title"], TITLE, "strong", ink, "middle")
    return low + max([h for *_, h, above in signs if not above], default=0) + 24


LEVELS = {0.05: -1.645, 0.10: -1.282, 0.25: -0.674, 0.50: 0.0, 0.75: 0.674, 0.90: 1.282, 0.95: 1.645}  # of the bell curve


def range_loss(middle: float, half: float, real: float) -> float:
    """The mean pinball loss of seven levels, spread like a bell curve whose 90% range is this wide either way."""
    levels = {share: middle + half * z / 1.645 for share, z in LEVELS.items()}
    return sum(max(share * (real - q), (share - 1) * (real - q)) for share, q in levels.items()) / len(levels)


def ranges(sheet, spec: dict) -> int:
    """Forecasts of one hour, each with its range, the real figure and the loss."""
    low, high = spec["from"], spec["to"]
    left, right = 236, WIDTH - EDGE - 96
    place = lambda v: round(left + (v - low) / (high - low) * (right - left), 1)
    top = head(sheet, spec)
    bottom = top + 34 + 66 * len(spec["rows"])
    sheet.box(0, top, WIDTH, bottom + 66 - top, PAPER)
    sheet.write(right + 28, top + 22, "Range loss", NOTE, "strong")
    for v in range(low, high + 1, spec["step"]):
        sheet.parts.append(f'<path d="M{place(v)} {top + 34}V{bottom}" stroke="#d6d6c8" stroke-width="1"/>')
        sheet.write(place(v), bottom + 17, f"{v} MW", 12.5, "text", GREY, "middle")
    for n, row in enumerate(spec["rows"]):
        y = top + 34 + 66 * n + 33
        middle, half, real = row["middle"], row["half"], row["real"]
        lines = wrap(sheet, row["text"], left - EDGE - 20, NOTE)
        sheet.write(EDGE, y - 8 * len(lines) + 2, row["title"], TITLE, "strong")
        for k, line in enumerate(lines):
            sheet.write(EDGE, y - 8 * len(lines) + 19 + 16 * k, line, NOTE, "text", GREY)
        sheet.box(place(middle - half), y - 11, round(place(middle + half) - place(middle - half), 1), 22, YELLOW, LINE)
        sheet.parts.append(f'<path d="M{place(middle)} {y - 11}v22" stroke="{COAL}" stroke-width="3"/>')
        sheet.parts.append(f'<circle cx="{place(real)}" cy="{y}" r="7" fill="{TEAL}" stroke="{PAPER}" stroke-width="2"/>')
        sheet.write(right + 28, y + 6, f"{range_loss(middle, half, real):.0f} MW", 17, "strong")
    y = bottom + 45
    sheet.box(EDGE, y - 13, 30, 18, YELLOW, LINE)
    sheet.parts.append(f'<path d="M{EDGE + 15} {y - 13}v18" stroke="{COAL}" stroke-width="3"/>')
    sheet.write(EDGE + 40, y + 1, "forecast with its 90% range", NOTE)
    sheet.parts.append(f'<circle cx="{EDGE + 256}" cy="{y - 4}" r="7" fill="{TEAL}"/>')
    sheet.write(EDGE + 270, y + 1, "what was really used", NOTE)
    return street(sheet, bottom + 66)


KINDS = {"flow": flow, "intervals": intervals, "bars": bars, "day": day, "year": year, "ranges": ranges}


def alt_text(spec: dict) -> str:
    """A flow chart brings its description. That of a chart is made from its rows."""
    if "alt" in spec:
        return spec["alt"]
    unit, out = spec.get("unit", "%"), [f"Chart. {spec['title']}."]
    out += [f"{spec['note'].rstrip('.')}." if spec.get("note") else "", f"{spec['axis'].rstrip('.')}." if spec.get("axis") else ""]
    out.append(f"In brackets: {spec.get('level', '95%')} intervals." if any("low" in row for row in spec["rows"]) else "")
    for row in spec["rows"]:
        if "group" in row:
            out.append(f"{row['group']}:")
            continue
        value, interval = said(row, unit)
        name = f"{row['label']}, {row['note']}" if row.get("note") else row["label"]
        out.append(f"{name}: {value} {interval}".strip() + ".")
    return " ".join(part for part in out if part).replace("|", " ")


def draw(name: str) -> tuple[str, dict[str, str]]:
    """The figure, and the line for each page that shows it."""
    spec = json.loads((SOURCES / f"{name}.json").read_text(encoding="utf-8"))
    sheet = Sheet()
    sheet.parts.append("")  # the ground, once the height is known
    height = KINDS[spec["kind"]](sheet, spec)
    sheet.parts[0] = f'<rect width="{WIDTH}" height="{height}" fill="{SKY}"/>'
    words = alt_text(spec)
    if any(c in words for c in '"<>&'):
        raise ValueError(f"{name}: the description can't hold quotation marks, <, > or &")
    lines = {}
    for page in (spec["page"], *spec.get("also", [])):
        folder = "docs/images" if page == "README.md" else "images" if page.startswith("docs/") else "../docs/images"
        lines[page] = f'<img src="{folder}/{name}.svg" width="820" alt="{words}">'
    return chart["svg"](sheet, height, words), lines


if __name__ == "__main__":
    for name in sys.argv[1:] or sorted(file.stem for file in SOURCES.glob("*.json")):
        picture, lines = draw(name)
        (ROOT / "docs" / "images" / f"{name}.svg").write_text(picture, encoding="utf-8", newline="\n")
        for line in lines.values():
            print(ascii(line) if not line.isascii() and not sys.stdout.encoding.lower().startswith("utf") else line)
