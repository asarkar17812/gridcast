"""Averages New York City's electricity use over past weekdays of each month, for the app's Year page. Writes year.json.

    python app/api/typical.py folder      keeps what it downloads (about 10 MB) in that folder

    use       U.S. Energy Information Administration, each hour (see city.py)
    weather   the National Weather Service's daily report for Central Park, through Iowa State University

Both are public domain. Saturdays, Sundays and federal holidays stay out, because the city uses less then and a few of them
would blur what the weather does. What a hot, stormy or snowy day is, KINDS says.
"""
import json
import statistics
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import city
import service

YEARS = range(2022, 2027)
DAILY = "https://mesonet.agron.iastate.edu/json/cli.py?station=KNYC&year={}"
KINDS = {  # degrees Fahrenheit, and inches from midnight to midnight
    "hot": lambda day: day["high"] >= 90,
    "stormy": lambda day: day["precip"] >= 0.5 and day["snow"] == 0 and day["high"] < 90,  # or else the heat would show, not the rain
    "snowy": lambda day: day["snow"] >= 0.1,
}
FEWEST = 4  # days. An average of fewer is not shown
MANY = 20  # From here on the band leaves out the lowest and the highest twentieth. Of fewer days it holds all


def kept(file, make):
    """What the file says. If there is none yet, it is made and written first."""
    if not file.exists():
        file.write_text(json.dumps(make()))
        time.sleep(5)  # these services are shared
    return json.loads(file.read_text())


def holidays(year):
    """The federal ones, on the days when offices are closed for them."""
    def nth(month, weekday, n):
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))
    fixed = [date(year, 1, 1), date(year + 1, 1, 1), date(year, 6, 19), date(year, 7, 4), date(year, 11, 11), date(year, 12, 25)]
    last_of_may = max(date(year, 5, n) for n in range(25, 32) if date(year, 5, n).weekday() == 0)
    return {day + timedelta(days={5: -1, 6: 1}.get(day.weekday(), 0)) for day in fixed} | {
        nth(1, 0, 3), nth(2, 0, 3), last_of_may, nth(9, 0, 1), nth(10, 0, 2), nth(11, 3, 4)}


def reported(body):
    """The high, rain and snow of each day. T is a trace, too little to measure, and M is missing."""
    days = {}
    for row in json.loads(body)["results"]:
        day = {name: 0 if row[name] == "T" else row[name] for name in ("high", "precip", "snow")}
        if all(isinstance(value, (int, float)) for value in day.values()):
            days[row["valid"]] = day
    return days


def by_day(use):
    """The 24 hours of each weekday, by New York's clock. The days when the clocks change are Sundays."""
    days = {}
    for hour, megawatts in use.items():
        at = service.new_york(datetime.fromisoformat(f"{hour}:00+00:00").astimezone(timezone.utc))
        days.setdefault(at.date(), {})[at.hour] = megawatts
    closed = set().union(*(holidays(year) for year in YEARS))
    return {day.isoformat(): [hours[hour] for hour in range(24)]
            for day, hours in days.items() if len(hours) == 24 and day.weekday() < 5 and day not in closed}


def part(values, share):
    """The value that this share of the others lies below."""
    values, place = sorted(values), share * (len(values) - 1)
    low = int(place)
    return values[low] + (values[min(low + 1, len(values) - 1)] - values[low]) * (place - low)


def average(days, weather):
    """The average day, and around it a band for each hour. Of few days it holds all, and there is no narrower one in it."""
    hours, many = list(zip(*days.values())), len(days) >= MANY
    edges = {"q05": 0.05, "q25": 0.25, "q75": 0.75, "q95": 0.95} if many else {"q05": 0, "q95": 1}
    return {
        "days": len(days), "all": not many, "high": round(statistics.mean(weather[day]["high"] for day in days)),
        "q50": [round(statistics.mean(hour)) for hour in hours],
        **{name: [round(part(hour, share)) for hour in hours] for name, share in edges.items()},
    }


def typical(use, weather):
    days, months = by_day(use), []
    for month in range(1, 13):
        here = {day: hours for day, hours in days.items() if int(day[5:7]) == month and day in weather}
        kinds = {name: {day: hours for day, hours in here.items() if fits(weather[day])} for name, fits in KINDS.items()}
        rest = {day: hours for day, hours in here.items() if not any(day in kind for kind in kinds.values())}
        months.append({name: average(kind, weather) for name, kind in {"normal": rest, **kinds}.items() if len(kind) >= FEWEST})
    return {"from": YEARS[0], "to": YEARS[-1], "until": max(days), "months": months}


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    use, weather = {}, {}
    for year in YEARS:
        for half in ("Jan_Jun", "Jul_Dec"):
            use |= kept(folder / f"use_{year}_{half}.json", lambda: city.used(city.get(city.USE.format(f"{year}_{half}"))[0]))
        weather |= kept(folder / f"daily_{year}.json", lambda: reported(city.get(DAILY.format(year))[0]))
    year = typical(use, weather)
    Path(__file__).with_name(service.YEAR).write_text(json.dumps(year) + "\n", encoding="utf-8")
    for number, month in enumerate(year["months"], start=1):
        print(number, *(f"{name}: {kind['days']} days, high {kind['high']}, {min(kind['q50'])} to {max(kind['q50'])} MW;" for name, kind in month.items()))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
