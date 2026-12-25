import sys
from fnmatch import fnmatch
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_an_installed_copy_gets_every_file_it_needs():
    """setuptools leaves out files that are not Python code unless pyproject.toml names them."""
    tomllib = pytest.importorskip("tomllib" if sys.version_info >= (3, 11) else "tomli")
    named = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]["gridcast"]
    package = ROOT / "src" / "gridcast"
    others = [p.relative_to(package).as_posix() for p in package.rglob("*") if p.is_file() and p.suffix not in (".py", ".pyc")]
    assert others and all(any(fnmatch(f, pattern) for pattern in named) for f in others)
