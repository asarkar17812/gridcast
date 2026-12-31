"""The whole template of the daily forecast of outage reports on Amazon: infra/outages.yaml with the program and its weights put in.

    python scripts/outages_on_amazon.py > outages_whole.yaml

Amazon takes a function's program as one file. So the weights, which are a file of their own here, become its last line. How the stack is
made and changed is in docs/power_outages.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LONGEST = 51_200  # bytes that Amazon takes as text


def program() -> str:
    source = (ROOT / "src" / "gridcast" / "outage_forecast.py").read_text(encoding="utf-8")
    weights = json.loads((ROOT / "src" / "gridcast" / "outages.json").read_text(encoding="utf-8"))["reports"]
    return f"{source}\nWEIGHTS = {json.dumps(weights, separators=(',', ':'))}\n"


def template() -> str:
    text, mark = (ROOT / "infra" / "outages.yaml").read_text(encoding="utf-8"), "          PROGRAM\n"
    if text.count(mark) != 1:
        raise ValueError("infra/outages.yaml has no single place for the program")
    whole = text.replace(mark, "".join(f"          {line}\n" if line else "\n" for line in program().splitlines()))
    if len(whole.encode()) > LONGEST:
        raise ValueError("the template is too long to be sent as text")
    return whole


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print(template(), end="")
