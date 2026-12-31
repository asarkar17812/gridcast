"""The figures of the documentation are what their descriptions give, and say what their pages say."""
import json
import re
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIGURES = runpy.run_path(str(ROOT / "scripts" / "doc_figures.py"))
NAMES = sorted(file.stem for file in FIGURES["SOURCES"].glob("*.json"))
SPECS = {name: json.loads((FIGURES["SOURCES"] / f"{name}.json").read_text(encoding="utf-8")) for name in NAMES}


@pytest.mark.parametrize("name", NAMES)
def test_the_figure_is_drawn_from_its_description_and_is_on_its_page(name):
    if not (ROOT / SPECS[name]["page"]).exists():
        pytest.skip("the page is not here, as in the container")
    picture, lines = FIGURES["draw"](name)
    assert (ROOT / "docs" / "images" / f"{name}.svg").read_text(encoding="utf-8") == picture  # python scripts/doc_figures.py
    assert all(line in (ROOT / page).read_text(encoding="utf-8") for page, line in lines.items())


@pytest.mark.parametrize("name", [name for name in NAMES if "rows" in SPECS[name] and SPECS[name]["kind"] in ("intervals", "bars")])
def test_every_number_in_a_chart_is_written_on_its_page(name):
    """Value and interval stand in one line of the page, outside the description of the figure."""
    page = ROOT / SPECS[name]["page"]
    if not page.exists():
        pytest.skip("the page is not here, as in the container")
    lines = [line.replace("\u2212", "-") for line in page.read_text(encoding="utf-8").splitlines() if "<img" not in line]
    for row in SPECS[name]["rows"]:
        if "value" in row:
            wanted = [row["value"], *([f"{row['low']} to {row['high']}"] if "low" in row else [])]
            assert any(all(re.search(rf"(?<![\d.]){re.escape(w)}(?![\d]|\.\d)", line) for w in wanted) for line in lines), row


def test_every_drawn_figure_has_a_description():
    drawn = {file.stem for file in (ROOT / "docs" / "images").glob("*.svg")}
    assert drawn - set(NAMES) == {"misses_2026", "amazon"}  # those two are drawn by scripts/readme_chart.py


def test_an_arrow_through_a_box_is_refused():
    boxes = {name: {"at": [0, row], "title": name} for row, name in enumerate("abc")}
    with pytest.raises(ValueError, match="runs through"):
        FIGURES["flow"](FIGURES["Sheet"](), {"title": "t", "columns": 1, "boxes": boxes, "arrows": [["a", "c"]]})
