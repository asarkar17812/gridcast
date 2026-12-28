"""Averages New York City's electricity use over past weekdays of each month, for How it works. Writes year.json. And says of each day
of 2026 what the city used, what the weather was and what kind of day that made it, for the record page. For the days that How it works
shows, also the weather of each hour, for the drawing. Writes past.json.

    python app/api/typical.py folder      keeps what it downloads (about 10 MB) in that folder

    use       U.S. Energy Information Administration, each hour (see city.py)
    weather   the National Weather Service's daily report for Central Park, through Iowa State University
    hours     its hourly reports, also through Iowa State: the sky, rain and snow at Central Park, and thunder at LaGuardia Airport,
              because Central Park's station does not report it

Both are public domain. Saturdays, Sundays and federal holidays stay out, because the city uses less then and a few of them
would blur what the weather does. What a hot, stormy or snowy day is, kinds.py says.
"""
import csv
import io
import json
import statistics
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import city
import kinds
import service

YEARS = range(2022, 2027)
PAST = 2026  # the year of the test on past days, which ends on 30 November
SKY = ("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=NYC&station=LGA&data=skyc1&data=skyc2&data=skyc3&data=p01i&data=wxcodes"
       f"&year1={PAST}&month1=1&day1=1&year2={PAST}&month2=12&day2=1&tz=America%2FNew_York&format=onlycomma&latlon=no&missing=empty&trace=0.0001&report_type=3")
KINDS = {name: kinds.WEATHER[name] for name in kinds.SHOWN[1:]}
FEWEST = 2  # days. One is no average
MANY = 20  # From here on the band leaves out the lowest and the highest twentieth. Of fewer days it holds all


def kept(file, make):
    """What the file says. If there is none yet, it is made and written first."""
    if not file.exists():
        file.write_text(json.dumps(make()))
        time.sleep(5)  # these services are shared
    return json.loads(file.read_text())


def by_day(use):
    """The 24 hours of each weekday, by New York's clock. The days when the clocks change are Sundays."""
    days = {}
    for hour, megawatts in use.items():
        at = service.new_york(datetime.fromisoformat(f"{hour}:00+00:00").astimezone(timezone.utc))
        days.setdefault(at.date(), {})[at.hour] = megawatts
    closed = set().union(*(kinds.holidays(year) for year in YEARS))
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
        some = {name: {day: hours for day, hours in here.items() if fits(weather[day])} for name, fits in KINDS.items()}
        rest = {day: hours for day, hours in here.items() if not any(day in kind for kind in some.values())}
        months.append({name: average(kind, weather) for name, kind in {"normal": rest, **some}.items() if len(kind) >= FEWEST})
    return {"from": YEARS[0], "to": YEARS[-1], "until": max(days), "months": months}


def skies(rows, days):
    """How the sky looked in each hour of some days, from the reports of that hour: storm, snow, rain, clouds or clear."""
    codes = {}
    for row in rows:
        here = codes.setdefault((row["valid"][:10], int(row["valid"][11:13])), set())
        here |= {"thunder"} if "TS" in row["wxcodes"] else set()
        if row["station"] == "NYC":
            here |= {name for name, there in (("snow", "SN" in row["wxcodes"]), ("rain", "RA" in row["wxcodes"] or "DZ" in row["wxcodes"] or float(row["p01i"] or 0) >= 0.01),
                                              ("clouds", {"BKN", "OVC"} & {row["skyc1"], row["skyc2"], row["skyc3"]})) if there}
    return {day: [next((name for code, name in (("thunder", "storm"), ("snow", "snow"), ("rain", "rain"), ("clouds", "clouds")) if code in codes.get((day, hour), ())), "clear")
                  for hour in range(24)] for day in days}


def past(use, weather, until, rows):
    days = {day: kinds.look(day, use, weather) for n in range(366) if (day := f"{date(PAST, 1, 1) + timedelta(days=n)}") <= until}
    picked = kinds.pick(days)
    return {"days": days, "picked": picked, "sky": skies(rows, sorted(day for month in picked.values() for day in month.values()))}


def save(name, what):
    Path(__file__).with_name(name).write_text(json.dumps(what) + "\n", encoding="utf-8")


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    use, weather = {}, {}
    for year in YEARS:
        for half in ("Jan_Jun", "Jul_Dec"):
            use |= kept(folder / f"use_{year}_{half}.json", lambda: city.used(city.get(city.USE.format(f"{year}_{half}"))[0]))
        weather |= kinds.reported(json.dumps(kept(folder / f"cli_{year}.json", lambda: json.loads(city.get(city.DAILY.format(year))[0]))))
    known = {day: seen for day, seen in weather.items() if None not in seen.values()}
    year = typical(use, known)
    save(service.YEAR, year)
    rows = csv.DictReader(io.StringIO(kept(folder / "sky.json", lambda: city.get(SKY)[0].decode())))
    save(service.PAST, past(use, weather, f"{PAST}-11-30", list(rows)))
    for number, month in enumerate(year["months"], start=1):
        print(number, *(f"{name}: {kind['days']} days, high {kind['high']}, {min(kind['q50'])} to {max(kind['q50'])} MW;" for name, kind in month.items()))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
