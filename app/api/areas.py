"""Splits Gridcast's forecast for New York City over its community districts, for the local map.

No hourly electricity use is published for any part of the city, so each number here is an estimate: the city's forecast times the
district's estimated part of the city's use in that hour. AREAS, made by scripts/local_demand.py, holds what each district's homes,
offices, shops and so on use on an average day and for each degree of heat or cold, and at which hours. How it is made and how well it
did against measured use: docs/local_demand.md.

    split      what aws.py keeps as LOCAL: today and the other days that have a forecast
    USUAL      a fixed file beside it: each district's average by month and hour, for "busier than usual here"
"""
import json
from datetime import date, timedelta

import kinds
import service

AREAS, USUAL, LOCAL = "areas.json", "local_usual.json", "local.json"
COOL, HEAT = 62, 55  # degrees Fahrenheit, a day's average, above or below which cooling and heating add to use
ENOUGH = 18  # known hours, from which a day's average temperature is taken


def kind_of_day(day):
    """0 is a workday, 1 a Saturday, 2 a Sunday or federal holiday."""
    return 2 if day.weekday() == 6 or day in kinds.holidays(day.year) else int(day.weekday() == 5)


def degrees(day, weather, normal):
    """The day's degrees of cooling and heating, from what was measured and, for the hours to come, what is forecast."""
    begins, ends = service.midnight(day), service.midnight(f"{date.fromisoformat(day) + timedelta(days=1)}")
    names = [f"{begins + timedelta(hours=h):%Y-%m-%dT%H}" for h in range(int((ends - begins).total_seconds()) // 3600)]
    known = [at for name in names if (at := weather.get(name)) is not None]
    if len(known) < ENOUGH:
        return tuple(normal[int(day[5:7]) - 1])
    middle = sum(known) / len(known)
    return max(0, middle - COOL), max(0, HEAT - middle)


def temperatures(city):
    """By hour, in UTC. A measured one comes before a forecast one."""
    return {name: hour["degrees"] for name, hour in city.get("expected", {}).items()} | city.get("measured", {})


def parts(fixed, day, hour, cool, heat):
    """What each district and what lies outside them would use in an hour, in megawatts, before they are made to add up to the forecast."""
    month, kind = int(day[5:7]) - 1, kind_of_day(date.fromisoformat(day))
    each = {name: (use["base"][month][kind][hour], cool * use["cool"][kind][hour], heat / 24) for name, use in fixed["kinds"].items()}
    return {area: sum(a * b for name, amounts in uses.items() for a, b in zip(amounts, each[name])) / 1000 for area, uses in fixed["areas"].items()}


def split(forecasts, city, fixed, made):
    """`forecasts` is what service.forecasts returns. The districts and `other` add up to the city's forecast in each hour, up to rounding."""
    weather, days = temperatures(city), []
    for day, (_, hours, official) in sorted(forecasts.items()):
        cool, heat = degrees(day, weather, fixed["normal"])
        mw = {area: [] for area in fixed["areas"]}
        for start, levels in hours.items():
            each = parts(fixed, day, service.new_york(start).hour, cool, heat)
            scale = levels["q50"] / sum(each.values())
            for area, value in each.items():
                mw[area].append(round(value * scale, 1))
        days.append({"day": day, "hours": len(hours), "basis": "combined" if official else "frozen",
                     "areas": {area: {"mw": values} for area, values in mw.items() if area != "other"}, "other": {"mw": mw["other"]}})
    return {"version": 1, "made": f"{made:%Y-%m-%dT%H:%M:%SZ}", "days": days}


def make(read, made):
    """LOCAL, from the files that the hourly run has just brought up to date."""
    return split(service.forecasts(body) if (body := read(service.FORECAST)) else {}, json.loads(read(service.CITY) or b"{}"), json.loads(read(AREAS)), made)
