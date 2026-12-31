"""Says what kind of day each day was, for the record page and for How it works: hot, freezing, stormy, snowy, a sudden surge or a sudden drop.

These rules were fixed on 28 December 2026, before the 2027 test began, so that nobody can choose them after seeing its scores.
No forecast and no miss, Gridcast's or anybody's, comes in here. The kinds are no questions of the test. They only help to look at it.

    weather     the National Weather Service's daily climate report for Central Park (station KNYC), as Iowa State University keeps it: the
                highest temperature, the rain and melted snow, and the snow that fell on the day, not the snow on the ground
    use         New York City's in each hour, region ZONJ of the U.S. Energy Information Administration
    a day       from midnight to midnight in New York. The Weather Service stays on standard time, so in summer its day runs from 1 AM to 1 AM
    days off    Saturdays, Sundays and the federal holidays, on the days when offices are closed for them: see `holidays`
    kinds       a day can be of several, and three in four are of none. How it works calls a day normal if it is neither hot, stormy nor snowy
    changes     a day's kinds are decided anew every hour until it has been over for three days. From then on they stay, whatever the
                sources correct later. A kind that a missing figure could change is unknown, for up to 30 days, and then stays unknown

A later change to a kind of day is written here, with its date:
    28 December 2026    only the words for stormy: "no measurable snow" instead of "no snow", because a trace has always counted as none
    31 December 2026    a figure for an hour's use outside 1,000 to 20,000 megawatts counts as missing, because it can only be a mistake (city.py)
"""
import json
from datetime import date, datetime, timedelta
from itertools import product

import service

DAY = timedelta(days=1)
STEP = 10  # percent, for a surge or a drop
SETTLED, GIVE_UP = 3 * DAY, 30 * DAY  # after a day has ended
WEATHER = {  # degrees Fahrenheit and inches
    "hot": lambda day: day["high"] >= 90,
    "freezing": lambda day: day["high"] <= 32,
    "stormy": lambda day: day["precip"] >= 0.5 and day["snow"] == 0 and day["high"] < 90,  # or else the heat would show, not the rain
    "snowy": lambda day: day["snow"] >= 0.1,
}
NAMES = [*WEATHER, "surge", "drop"]
SHOWN = ["normal", "hot", "stormy", "snowy"]  # on How it works
RULES = {  # the record page says the same (client/src/parts/window.tsx)
    "hot": "It reached 90°F in Central Park.",
    "freezing": "It never got above 32°F in Central Park.",
    "stormy": "At least half an inch of rain, no measurable snow, and below 90°F.",
    "snowy": "At least a tenth of an inch of snow.",
    "surge": "Its busiest hour was at least 10% above that of the day before and of the last workday (for a weekend or holiday, the last day off).",
    "drop": "Its busiest hour was at least 10% below that of the day before and of the last workday (for a weekend or holiday, the last day off).",
}


def holidays(year):
    """The federal ones, on the days when offices are closed for them."""
    def nth(month, weekday, n):
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))
    fixed = [date(year, 1, 1), date(year + 1, 1, 1), date(year, 6, 19), date(year, 7, 4), date(year, 11, 11), date(year, 12, 25)]
    last_of_may = max(date(year, 5, n) for n in range(25, 32) if date(year, 5, n).weekday() == 0)
    return {day + timedelta(days={5: -1, 6: 1}.get(day.weekday(), 0)) for day in fixed} | {
        nth(1, 0, 3), nth(2, 0, 3), last_of_may, nth(9, 0, 1), nth(10, 0, 2), nth(11, 3, 4)}


def off(day):
    """A Saturday, a Sunday, or a weekday when federal offices are closed."""
    return day.weekday() > 4 or day in holidays(day.year)


def reported(body):
    """The high, rain and snow of each day by its date. T is a trace, too little to measure, and None is missing. The first report for a
    day comes out on its afternoon, so one written before midnight, Eastern Standard Time, is not used."""
    days = {}
    for row in json.loads(body)["results"]:
        day = date.fromisoformat(row["valid"])
        if datetime.strptime(row["product"][:12], "%Y%m%d%H%M") >= datetime(day.year, day.month, day.day, 5) + DAY:  # in UTC
            days[row["valid"]] = {name: 0 if row[name] == "T" else row[name] if isinstance(row[name], (int, float)) else None
                                  for name in ("high", "precip", "snow")}
    return days


def used(use, day):
    """The city's use in each hour of a day, in megawatts, by the clock in New York. None is an hour that isn't known."""
    begins, ends = service.midnight(day), service.midnight(f"{date.fromisoformat(day) + DAY}")
    return [use.get(f"{begins + timedelta(hours=h):%Y-%m-%dT%H}") for h in range(int((ends - begins).total_seconds()) // 3600)]


def by_weather(day):
    """True, False, or None if a missing figure could change the answer. Without a report every answer is None."""
    day = day or dict.fromkeys(("high", "precip", "snow"))
    missing = [name for name, value in day.items() if value is None]
    could = [{**day, **dict(zip(missing, guess))} for guess in product((0, 99), repeat=len(missing))]
    answers = {name: {fits(one) for one in could} for name, fits in WEATHER.items()}
    return {name: answer.pop() if len(answer) == 1 else None for name, answer in answers.items()}


def alike(day):
    """The last day of the same sort: a workday for a workday, a weekend day or holiday for one of those."""
    before = day - DAY
    while off(before) != off(day):
        before -= DAY
    return before


def by_use(day, use):
    """The same for a surge and a drop, in whole numbers, so that exactly 10% counts."""
    hours = [used(use, f"{one}") for one in (day, day - DAY, alike(day))]
    if any(None in each for each in hours):
        return {"surge": None, "drop": None}
    peak, *others = map(max, hours)
    return {"surge": 100 * peak >= (100 + STEP) * max(others), "drop": 100 * peak <= (100 - STEP) * min(others)}


def look(day, use, weather):
    """What is known of a day, and what kinds of day that makes it."""
    answers = by_weather(weather.get(day)) | by_use(date.fromisoformat(day), use)
    return {"used": used(use, day), **(weather.get(day) or dict.fromkeys(("high", "precip", "snow"))),
            "kinds": [name for name in NAMES if answers[name]], "unknown": [name for name in NAMES if answers[name] is None]}


def shows(kind, seen):
    """Whether How it works calls a day so. One whose weather isn't fully known is not normal."""
    return kind in seen["kinds"] if kind != SHOWN[0] else not {*SHOWN[1:]} & {*seen["kinds"], *seen["unknown"]}


def pick(days):
    """For How it works, one day for each month and kind of weather, chosen without a look at any forecast or miss: of the month's workdays of
    that kind the one in the middle by its busiest hour (of an even number, the lower of the two in the middle). If it had no such workday,
    the same among its weekends and holidays."""
    picked = {}
    for kind in SHOWN:
        for month in range(1, 13):
            here = [day for day, seen in days.items() if int(day[5:7]) == month and None not in seen["used"] and shows(kind, seen)]
            work = [day for day in here if not off(date.fromisoformat(day))]
            if some := sorted(work or here, key=lambda day: (max(days[day]["used"]), day)):
                picked.setdefault(str(month), {})[kind] = some[(len(some) - 1) // 2]
    return picked


def settled(day, seen, now):
    """Whether a day stays as it was seen."""
    since = now - service.midnight(f"{date.fromisoformat(day) + DAY}")
    return since >= (GIVE_UP if seen["unknown"] or None in seen["used"] else SETTLED)


def follow(old, use, weather, now, first=service.BEGINS):
    """Each day of the record that is over. What was seen of a settled day stays. Without a newer report on a day's weather, the last one counts."""
    days, day = {}, date.fromisoformat(first)
    while service.midnight(f"{day + DAY}") <= now:
        name, seen = f"{day}", old.get(f"{day}")
        if seen and settled(name, seen, now):
            days[name] = seen
        else:
            days[name] = look(name, use, weather | ({name: {each: seen[each] for each in ("high", "precip", "snow")}} if seen and name not in weather else {}))
        day += DAY
    return days


def years(old, now):
    """The years whose daily reports are needed now: none while the last ones are still fresh."""
    yesterday = f"{service.new_york(now).date() - DAY}"
    if now.hour % 3 and None not in (old.get(yesterday) or {"high": None}).values():  # these reports are corrected for a day or so
        return []
    return sorted({int(yesterday[:4]), (now - GIVE_UP).year})
