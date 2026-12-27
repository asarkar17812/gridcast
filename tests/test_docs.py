"""The documentation holds together: links and anchors lead somewhere, and every page is in the index of docs/."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")), *(ROOT / name / "README.md" for name in ("app", "data", "demo", "forecasts"))]
PAGES = [page for page in PAGES if page.exists()]  # the container holds only some of them


def links(page: Path) -> list[str]:
    found = re.findall(r'\]\(([^)\s]+)\)|\b(?:src|srcset|href)="([^"]+)"', page.read_text(encoding="utf-8"))
    return [a or b for a, b in found if not re.match(r"[a-z]+:", a or b)]


def anchors(page: Path) -> set[str]:
    """The headings as GitHub names them in an address."""
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
    words = (re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading).strip().lower() for heading in re.findall(r"^#{1,6} (.+)$", text, flags=re.M))
    return {re.sub(r"[^\w\- ]", "", w).replace(" ", "-") for w in words}


@pytest.mark.skipif(not (ROOT / "app").exists(), reason="only part of the project is here, as in the container")
def test_every_link_leads_somewhere():
    broken = []
    for page in PAGES:
        for link in links(page):
            path, _, anchor = link.partition("#")
            target = (page.parent / path).resolve() if path else page
            if not target.exists() or (anchor and target.suffix == ".md" and anchor not in anchors(target)):
                broken.append(f"{page.relative_to(ROOT).as_posix()}: {link}")
    assert not broken


@pytest.mark.skipif(not (ROOT / "docs" / "README.md").exists(), reason="the docs are not here")
def test_every_page_is_in_the_index():
    index = {link.partition("#")[0] for link in links(ROOT / "docs" / "README.md")}
    assert {page.name for page in (ROOT / "docs").glob("*.md")} - index == {"README.md"}  # a new page needs its line in docs/README.md
