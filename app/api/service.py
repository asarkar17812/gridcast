"""What the app shows, worked out from files that are public in this repository and, for the live page's weather, from city.py's data.

One function for each part of the app: `year`, `live`, `scores`, `method` and `daily`. The record (record.py) and the real days of How it
works (real.py) have their own files. Each function takes `read`, which returns a file by name, so the same code runs on a laptop
(local.py, reading this repository) and on Amazon (aws.py, reading a bucket).

Of NYISO's files, the answers hold one thing: its forecast of days that are over, and the simple rule made from it, as two lines on the
record page (see OTHERS). The other forecasts are Gridcast's own, what the city used comes from the US government (city.py and
typical.py), and the scores and the record are already public.
"""
import hashlib
import json
import math
from contextlib import suppress
from datetime import date, datetime, timedelta, timezone
from statistics import mean

SCORES, HOTTEST, LEDGER = "load_2026.json", "load_days_2026.json", "ledger.jsonl"
FORECAST = "forecast.json"  # Gridcast's own forecasts for yesterday, today and tomorrow, as the daily run publishes them on GitHub
PUBLIC = "public.json"  # the published forecast of each of the newest days, for the record page
CITY = "city.json"  # electricity use and weather, gathered every hour by city.py
EARLIER = {"2024": "load_2024.json", "2025": "load_2025.json"}  # the same scores of the years on which the model was built
TOGETHER = "together.json"  # the official model on days of 2025 and 2026, beside the simple rule and the backup model, by scripts/together.py
ADDS = "what_each_part_adds.json"  # the average miss of 2025 and 2026, taken apart by scripts/what_each_part_adds.py
YEAR = "year.json"  # average past days of each month, made by typical.py
PAST = "past.json"  # what the city used on each day of the 2026 test, the weather and the kind of day, made by typical.py
TESTS = "load_by_day_2026.json"  # how far off each forecast was on those days
CURVES = "load_levels_2026.json"  # and what Gridcast forecast for them, made afterward: the middle and both ends of the band
REPLAYED = {  # the same four files with the official model's forecasts of 2026. Other than the backup model, it was partly chosen on that year
    SCORES: "combined_2026.json", HOTTEST: "combined_days_2026.json", TESTS: "combined_by_day_2026.json", CURVES: "combined_levels_2026.json"}
DAYS = "days.json"  # the same as in PAST for each day since the record began, gathered every hour by kinds.py
BEGINS, JUDGED, ENDS = "2026-12-25", "2027-01-01", "2027-12-31"  # the record's first day, the first one that is scored, and the last
OFFICIAL, OFFICIAL_BY = "official", 11  # in FORECAST and PUBLIC, the forecasts of the model that is official from JUDGED on. The hour by which they are here
CHANGED = "2026-12-30"  # the first day whose forecast the live page takes from it, by the author's wish. It is practice until JUDGED
BACKUP = "frozen"  # the backup model's name in DAILY. It is the model of 24 December 2026, which also made the forecasts of the record's practice days and the 2026 test
PRACTICED = "practice.json"  # how far off each forecast was on the practice days of December 2026. They count for nothing
OTHERS = "others.json"  # the grid operator's and the simple rule's forecast of each hour, for the record page only. Without the file, the page has no such lines
DAILY = "score.jsonl"  # the 2027 test's score for each day, made by scripts/daily_score.py. Empty until the first
OUTAGES, OUT_BEFORE = "outages.json", "past_outages.json"  # the chance of reports about power outages by district, and what happened in past years
LOCAL, USUAL = "local.json", "local_usual.json"  # each community district's part of the city's use, hour by hour, for the days of the live page, and on average days
OPERATOR, SIMPLE = "ISO as published", "ISO, stronger simple rule"
GRIDCAST, COMBINED = "FINAL MODEL (average of three)", "combined"  # the backup model and the official one in the scores
GROUPS = [  # name in the scores, name in the app
    ("all hours", "All hours"),
    ("other months", "Outside summer"),
    ("June-August", "Summer, June to August"),
    ("5% of hours forecast highest", "The 5% of hours expected to be busiest"),
]
BUSY = 9000  # MW. On days expected to reach this much, the band held less often than they should: see HOTTEST


# New York time. Written out, because Python on Windows has no time zone tables of its own ------------------------------

def _sunday(year, month, nth):
    first = date(year, month, 1)
    return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (nth - 1))


def new_york(moment):
    """A moment in New York time. Summer time runs from the second Sunday in March to the first in November, at 2 AM."""
    utc = moment.astimezone(timezone.utc)
    start = datetime.combine(_sunday(utc.year, 3, 2), datetime.min.time(), timezone.utc) + timedelta(hours=7)
    end = datetime.combine(_sunday(utc.year, 11, 1), datetime.min.time(), timezone.utc) + timedelta(hours=6)
    hours, name = (-4, "EDT") if start <= utc < end else (-5, "EST")
    return utc.astimezone(timezone(timedelta(hours=hours), name))


def midnight(day):
    """The moment a day begins in New York."""
    begins = datetime.combine(date.fromisoformat(day), datetime.min.time(), timezone.utc)
    return next(at for at in (begins + timedelta(hours=h) for h in (4, 5)) if new_york(at).hour == 0)


def sun(day):
    """When the sun rises and sets in New York on a date, to within a few minutes."""
    day = date.fromisoformat(day)
    year = 2 * math.pi * (day.timetuple().tm_yday - 81) / 365
    tilt, latitude = 0.4093 * math.sin(year), math.radians(40.71)
    half = math.acos((math.cos(math.radians(90.833)) - math.sin(latitude) * math.sin(tilt)) / (math.cos(latitude) * math.cos(tilt)))
    minutes = 720 + 4 * 74.0 - (9.87 * math.sin(2 * year) - 7.53 * math.cos(year) - 1.5 * math.sin(year))
    noon = datetime.combine(day, datetime.min.time(), timezone.utc) + timedelta(minutes=minutes)
    return tuple(new_york(noon + side * timedelta(minutes=math.degrees(half) * 4)) for side in (-1, 1))


def moment(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def clock(at, minutes=True):
    """'9:30 AM', or '9 AM' without the minutes."""
    return f"{at.hour % 12 or 12}{f':{at.minute:02}' if minutes else ''} {at:%p}"


def long_date(day):
    """'Wednesday, July 15, 2026'."""
    day = date.fromisoformat(day)
    return f"{day:%A, %B} {day.day}, {day.year}"


def _named(day):
    """'Wednesday, July 15'."""
    return f"{day:%A, %B} {day.day}"


def short_date(day):
    """'Wed, Jul 15'."""
    day = date.fromisoformat(day)
    return f"{day:%a, %b} {day.day}"


def about(value):
    """To the nearest 10 MW: '9,150'. The ranges are too wide for the last digit to mean anything."""
    return f"{(value + 5) // 10 * 10:,}"


def _hour_names(times):
    """'5 PM'. The hour that comes twice when the clocks go back also gets its time zone."""
    names = [clock(at, minutes=False) for at in times]
    return [f"{name} {at:%Z}" if names.count(name) > 1 else name for name, at in zip(names, times)]


# Today and tomorrow ------------------------------------------------------------------------------------------------------

LEVELS = {"q05": 0.05, "q25": 0.25, "q50": 0.5, "q75": 0.75, "q95": 0.95}
MADE = ("10:00", "21:00")  # of a day's forecasts, the one whose misses the app shows, or else the one made that evening
DUE = 11  # o'clock. By then tomorrow's forecast has usually been here for an hour


def forecasts(body):
    """Gridcast's forecast for each day: when it was made, the levels of each hour by the moment it begins, and whether it is the official
    model's, which comes first. A file with a damaged forecast is refused as a whole."""
    saved, found = json.loads(body), {}
    every = [(each, own is not saved, own["levels"]) for own in (saved.get(OFFICIAL), saved) if own for each in own.get("forecasts", []) if each["made"] in MADE]
    for each, official, names in sorted(every, key=lambda one: MADE.index(one[0]["made"])):
        at = {name: names.index(level) for name, level in LEVELS.items()}
        begins, ends = midnight(each["day"]), midnight((date.fromisoformat(each["day"]) + timedelta(days=1)).isoformat())
        hours = {moment(hour["start"]): hour["mw"] for hour in each["hours"]}
        if list(hours) != [begins + timedelta(hours=h) for h in range(int((ends - begins).total_seconds()) // 3600)]:
            raise ValueError(f"The forecast for {each['day']} does not hold each of its hours once")
        if any(sorted(levels) != levels or not 1000 < levels[0] <= levels[-1] < 20000 for levels in hours.values()):
            raise ValueError(f"The forecast for {each['day']} holds numbers that can't be right")
        found.setdefault(each["day"], (moment(each["made_at"]), {start: {name: round(levels[i]) for name, i in at.items()} for start, levels in hours.items()}, official))
    return found


def begun(read):
    """Whether the site has changed to the official model. Without that model's files nothing on it speaks of a backup."""
    return OFFICIAL in json.loads(read(PUBLIC) or b"{}")


def of_2026(read, name):
    """One of the four files on the days of 2026, for the model that makes the forecasts now."""
    return json.loads(read(REPLAYED[name] if begun(read) else name))


REPLAY = "The forecasts were made in December 2026, for days already past. The same days helped to choose how Gridcast works, so expect it to do less well on new days."
LIMIT = "The days of 2026 also helped to choose how Gridcast works, so expect it to do less well on new days."  # where the words beside it already say how they were made


def stands_in(day, now):
    """Why the backup model's forecast shows, in a sentence. Before the day the official one may still come. Visitors read "main", because
    the page also says that Gridcast isn't an official forecast."""
    if now >= midnight(day):
        return "A forecast by Gridcast's backup model, not a measurement. The main model had no usable forecast in time."
    if new_york(now).hour < OFFICIAL_BY:
        return f"This forecast is from Gridcast's backup model. The main model's usually comes before {OFFICIAL_BY}\u00a0AM and replaces it."
    return "The main model's forecast is late, so this one is from Gridcast's backup model."


# Without a forecast, today gets a rough estimate from public data
WEEKS = 3  # that many of the same weekday are averaged
# Fitted to 2023 to 2025 and tested on 2026 by fit_live.py. Megawatts for each degree Fahrenheit above 60, more above 72, and below 50.
WARMTH = {"above_60": 70, "above_72": 136, "below_50": 44}
BANDS = {"half": 0.026, "most": 0.075}  # the band is this much of the estimate up and down
TESTED = {"miss": 217, "inside": 88, "inside_summer": 82}  # January to November 2026: average miss in megawatts, and hours inside the band in percent


def temperature(degrees, at):
    """In that hour, or in the closest one if the thermometer fell silent for up to three."""
    for hours in (0, -1, 1, -2, 2, -3, 3):
        if (value := degrees.get(at + timedelta(hours=hours))) is not None:
            return value
    raise LookupError(f"No temperature for {at:%Y-%m-%d %H}:00 UTC")


def felt(degrees, at):
    """The temperature that matters for heating and cooling. Buildings warm up slowly, so the two days before count too."""
    before = [degrees.get(at - timedelta(hours=h)) for h in range(48)]
    known = [value for value in before if value is not None]
    if len(known) < 40:
        raise LookupError(f"Too few temperatures before {at:%Y-%m-%d %H}:00 UTC")
    return 0.4 * temperature(degrees, at) + 0.3 * mean(value for value in before[:24] if value is not None) + 0.3 * mean(known)


def warmth(degrees, at):
    """What the weather adds to the city's use, in megawatts."""
    now = felt(degrees, at)
    return WARMTH["above_60"] * max(0, now - 60) + WARMTH["above_72"] * max(0, now - 72) + WARMTH["below_50"] * max(0, 50 - now)


def estimate(use, degrees, at):
    """The same weekday and hour of the last three weeks, moved to this hour's temperature."""
    known = []
    for then in (at - timedelta(weeks=w) for w in range(1, WEEKS + 1)):
        if then in use:
            with suppress(LookupError):  # a week without temperatures is left out
                known.append(use[then] - warmth(degrees, then))
    if len(known) < 2:
        raise LookupError(f"No use for the weeks before {at:%Y-%m-%d %H}:00 UTC")
    return mean(known) + warmth(degrees, at)


def _rough(middle):
    levels = {"q05": -BANDS["most"], "q25": -BANDS["half"], "q50": 0, "q75": BANDS["half"], "q95": BANDS["most"]}
    return {level: round(middle * (1 + share)) for level, share in levels.items()}


def _live_day(day, levels, degrees, sky):
    """One day on the street. `levels` gives an hour's megawatts from the moment it begins. An hour without known weather has no degrees."""
    begins, ends = midnight(day), midnight((date.fromisoformat(day) + timedelta(days=1)).isoformat())
    times = [begins + timedelta(hours=h) for h in range(int((ends - begins).total_seconds()) // 3600)]
    local = [new_york(at) for at in times]
    hours = []
    for at, here, name in zip(times, local, _hour_names(local)):
        weather, warm = sky.get(at, {}), None
        with suppress(LookupError):
            warm = round(temperature(degrees, at))
        hours.append({"name": name, "clock": here.hour, "start": int(at.timestamp()), **levels(at),
                      "degrees": warm, "sky": weather.get("sky", "clear"), "words": weather.get("words", "")})
    middle = [hour["q50"] for hour in hours]
    sunrise, sunset = sun(day)
    return {"date": day, "title": _named(date.fromisoformat(day)), "weekday": f"{date.fromisoformat(day):%A}",
            "month": date.fromisoformat(day).month, "hot": max(hour["degrees"] or 0 for hour in hours) >= 90, "sunrise": sunrise.hour, "sunset": sunset.hour, "peak": middle.index(max(middle)), "hours": hours}


def live(read, now):
    """Gridcast's forecast for today and tomorrow. Today's was made yesterday. If there is none for today, a rough estimate stands
    in and says so, or nothing if the weather for it is missing too. Tomorrow's is left out until it is there."""
    city, own, official = json.loads(read(CITY)), forecasts(body) if (body := read(FORECAST)) else {}, begun(read)
    use, sky = ({moment(f"{hour}:00Z"): value for hour, value in city[name].items()} for name in ("use", "expected"))
    degrees = {at: hour["degrees"] for at, hour in sky.items()} | {moment(f"{hour}:00Z"): value for hour, value in city["measured"].items()}
    today, tomorrow = (str(new_york(now).date() + timedelta(days=n)) for n in (0, 1))
    days = []
    for day in (today, tomorrow):
        if day in own:
            made, levels, is_official = own[day]
            shown = _live_day(day, levels.get, degrees, sky)
            busy = max(hour["q50"] for hour in shown["hours"]) >= BUSY
            days.append(shown | {"made": f"{new_york(made):%A} at {clock(new_york(made))}", "busy": _hottest(read)["inside_90"] if busy else None, "busy_days": _hottest(read)["days"] if busy else None,
                                 "backup": stands_in(day, now) if official and day >= CHANGED and not is_official else None})
        elif day == today:
            with suppress(LookupError):
                days.append(_live_day(day, lambda at: _rough(estimate(use, degrees, at)), degrees, sky) | {"made": None, "busy": None, "busy_days": None, "backup": None})
    saved = of_2026(read, SCORES)
    whole, simple = saved["against ISO as published"]["all hours"][COMBINED if official else GRIDCAST]["mae"], saved["against ISO, stronger simple rule"]["all hours"][SIMPLE]["mae"]
    return {
        "now": int(now.timestamp()), "days": days, "official": official,
        "next": None if tomorrow in own else f"Tomorrow's forecast comes {f'by about {OFFICIAL_BY}' if official else 'at about 10'} AM." if new_york(now).hour < DUE else "Tomorrow's forecast is late." if today in own else "There's no forecast for tomorrow either.",
        "rough": None if today in own else f"{'On past days of' if official else 'In a test on'} 2026, rough estimates like this one missed by {TESTED['miss']} megawatts on average, a simple rule by {round(simple)}, and Gridcast's forecasts{', made afterward,' if official else ''} by "
                                           f"{round(whole)}. Lower is better. The estimate's band held the real number {TESTED['inside']}% of the time, and "
                                           f"{TESTED['inside_summer']}% in summer. It aims for 90%.",
        "until": _named(new_york(max(use)).date()) if today not in own else None,  # the last day with published use, on which the estimate rests
    }


# The city by district ----------------------------------------------------------------------------------------------------

DISTRICTS = {f"{borough}{number:02}" for borough, count in enumerate((12, 12, 18, 14, 3), start=1) for number in range(1, count + 1)} - {"414"}  # another utility serves the Rockaways


def by_district(read, now):
    """Gridcast's forecast for the city, split by community district, for the days of the live page. What belongs to no district, such as the
    airports, is in LOCAL too, so that all of it adds up to the forecast. Each hour is brought to the one that the live page shows, which may be
    a newer one. "homes" is the part of a district's use over a year that belongs to its homes, in percent."""
    split, days = {each["day"]: each for each in json.loads(read(LOCAL) or b'{"days": []}')["days"]}, []
    for day in live(read, now)["days"] if split else []:
        if not (each := split.get(day["date"])) or not day["made"]:  # a rough estimate is not split
            continue
        parts = {name: area["mw"] for name, area in each["areas"].items()}
        whole = [sum(hour) for hour in zip(*parts.values(), each["other"]["mw"], strict=True)]
        if set(parts) != DISTRICTS or len(whole) != len(day["hours"]) or min(min(mw) for mw in parts.values()) <= 0:
            raise ValueError(f"The districts of {day['date']} are not all there")
        scale = [hour["q50"] / total for hour, total in zip(day["hours"], whole)]
        if not all(0.8 < one < 1.25 for one in scale):
            raise ValueError(f"The districts of {day['date']} don't add up to the city's forecast")
        days.append({"date": day["date"], "areas": {name: [round(mw * one, 1) for mw, one in zip(parts[name], scale)] for name in sorted(parts)}})
    return {"days": days, "homes": {name: round(100 * part) for name, part in json.loads(read(USUAL))["homes"].items()}}


def outages(read, now):
    """The chance of reports about outages in each district, today and tomorrow, in percent and beside the usual one. "top" and "often" mark a chance
    and a usual chance that are at least so high, because higher ones were not true enough in the test. The test knew forecasts for the same day and
    the next one, so older ones don't come out. The boroughs' forecast failed its test, so they have the record of past years. It also stands in for
    the districts' chances when those are missing or don't fit, so that the page keeps the numbers to call."""
    before = json.loads(read(OUT_BEFORE) or b"{}")
    try:
        days = _chances(json.loads(read(OUTAGES) or b"{}"), now)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"{OUTAGES}: {type(error).__name__}: {error}")  # for Amazon's log
        days = []
    past = [{"level": level, "from": before["from"][level], "to": before["to"][level],
             "areas": {name: {"months": area["months"], "days": area["days"], "covered": sum(area["covered"]), "worst": max(before[level].get("worst", {}).get(name, []), key=lambda day: day["customers"], default=None)}
                       for name, area in before[level]["areas"].items()}}
            for level in ("districts", "boroughs") if level in before and not (days and level == "districts")]
    return {"days": days, "past": past}


def _chances(ahead, now):
    yesterday, *dates = [str(new_york(now).date() + timedelta(days=n)) for n in (-1, 0, 1)]
    given = ahead.get("districts", {}).get("days", [])
    days = [{"date": day["day"], "today": day["day"] == dates[0], "why": day.get("why", []),
             "areas": {name: {"chance": round(100 * area["chance"], 1), "usual": round(100 * area["usual"], 1), "top": area.get("top", False), "often": area.get("usual_top", False)}
                       for name, area in sorted(day["areas"].items())}}
            for day in given if day["day"] in dates and given[0]["day"] >= yesterday]
    if any(set(day["areas"]) != DISTRICTS | {"414"} or not all(0 <= area[name] <= 100 for area in day["areas"].values() for name in ("chance", "usual")) for day in days):
        raise ValueError("The districts' chances of reports about outages don't fit")
    return days


# A typical day of each month, from public data -------------------------------------------------------------------------------

KINDS = {"normal": ("Normal", "A normal"), "hot": ("Hot", "A hot"), "stormy": ("Stormy", "A stormy"), "snowy": ("Snowy", "A snowy")}  # as the button and the table's title say it


def _typical(month, name, kind, normal):
    at = lambda pick: kind["q50"].index(pick(kind["q50"]))
    hour = lambda clock: _hour_names([datetime(2026, 1, 1, clock)])[0].replace("12 PM", "noon").replace("12 AM", "midnight")
    top, low, usual = max(kind["q50"]), min(kind["q50"]), max(normal["q50"])
    more = top - usual
    than = f"about {about(abs(more))} MW {'more' if more > 0 else 'less'} than" if abs(more) >= 100 else "about the same as"
    compared = "" if kind is normal else f" That's {than} on a normal {month} day."
    button, heading = KINDS[name]
    return {
        **kind, "kind": name, "name": button, "title": f"{heading} {month} day", "peak": at(max),
        "lead": f"The city's average use on {kind['days']} {button.lower()} {month} weekdays.",
        "note": f"Highest around {hour(at(max))}, at about {about(top)} megawatts\u00a0(MW)." + (compared or f" Lowest around {hour(at(min))}, at about {about(low)}."),
    }


def _tens(share):
    """In percent, to the nearest ten."""
    return round(10 * share) * 10


def year(read):
    """What the city used on past weekdays, averaged by month and by weather."""
    saved = json.loads(read(YEAR))
    months = []
    for number, kinds in enumerate(saved["months"], start=1):
        middle = date(saved["to"], number, 15)
        sunrise, sunset = sun(middle.isoformat())
        months.append({"month": number, "name": f"{middle:%B}", "sunrise": sunrise.hour, "sunset": sunset.hour,
                       "kinds": [_typical(f"{middle:%B}", name, kinds[name], kinds["normal"]) for name in KINDS if name in kinds]})
    peaks = {name: max(kinds["normal"]["q50"]) for name, kinds in zip((month["name"] for month in months), saved["months"])}
    busiest, quietest = max(peaks, key=peaks.get), min(peaks, key=peaks.get)
    asleep = mean(min(kinds["normal"]["q50"]) / max(kinds["normal"]["q50"]) for kinds in saved["months"])
    return {"months": months, "home": _home(months),
            "busiest": f"A normal {busiest} weekday peaks about {_tens(peaks[busiest] / peaks[quietest] - 1)}% higher than one in {quietest}. That's largely air conditioning.",
            "night": f"At 4 AM the city still uses about {_tens(asleep)}% of what it uses in that day's busiest hour. Refrigerators, subways and hospitals keep running.",
            "since": saved["from"], "until": long_date(saved["until"]).split(", ", 1)[1]}


# What it means at home -------------------------------------------------------------------------------------------------

# From the U.S. government's lists of efficient products on 27 December 2026, and Con Edison's bills of 2025: see appliances.py
CENTS = 33  # for one more kilowatt-hour in New York City, besides the fixed monthly charge
COOLER = 533  # watts, of a window air conditioner of 8,000 BTU while it cools
HOME = [  # watt-hours a day, the most first
    ("heater", "Space heater on high", "8 hours", 8 * 1500),
    ("tank", "Electric water heater", "55 gallons used", 3437000 / 365),
    ("cooler", "Window air conditioner", "8 hours", 8 * COOLER),
    ("dryer", "Electric dryer", "1 load a day", 2150),
    ("fridge", "Refrigerator", "All day", 24 * 41.4),
    ("tv", "55-inch TV", "4 hours", 4 * 99),
    ("washer", "Washer", "1 load a day", 373),
    ("desktop", "Desktop and monitor", "8 hours", 8 * (10.3 + 12.9)),
    ("laptop", "Laptop, screen on", "8 hours", 8 * 4.9),
]


def _money(cents):
    return f"${cents / 100:,.0f}" if cents >= 1000 else f"${cents / 100:.2f}" if cents >= 100 else f"{cents:.0f}¢"


def _home(months):
    """What common appliances use and cost, and how many air conditioners the city's megawatts would run."""
    july = {kind["kind"]: kind for kind in months[6]["kinds"]}
    extra = round(max(july["hot"]["q50"]) - max(july["normal"]["q50"]), -1)
    each = round(1e6 / COOLER, -2)
    return {
        "rows": [{"key": key, "name": name, "use": use, "share": round(day / HOME[0][3], 4), "kwh": f"{day / 1000:.{0 if day > 9500 else 1 if day >= 995 else 2}f}",
                  "day": _money(day / 1000 * CENTS), "month": _money(30 * day / 1000 * CENTS)} for key, name, use, day in HOME],
        "cents": CENTS, "coolers": f"{each:,.0f}",
        "city": f"On a hot July afternoon the city uses about {extra:,.0f} megawatts more than on a normal one, as much as "
                f"{extra * 1e6 / COOLER / 1e6:.1f} million window air conditioners.",
    }


# The scores of the 2026 test ---------------------------------------------------------------------------------------------

def _side(percent):
    whole = round(abs(percent))
    return f"{whole}% {'smaller' if percent > 0 else 'larger'}" if whole else "the same"


def _change(gain):
    """In words, how much smaller the misses are. Smaller or larger only if the whole 95% interval says so."""
    middle, low, high = (100 * x for x in gain)
    if low < 0 < high:
        return {"verdict": "No clear difference", "interval": f"{_side(low)} to {_side(high)}"}
    small, large = sorted(round(abs(x)) for x in (low, high))
    return {"verdict": _side(middle), "interval": f"{small} to {large}%"}


def _hottest(read):
    hottest = of_2026(read, HOTTEST)["9,000 MW or more"]
    return {"days": hottest["days"], "inside_90": round(100 * hottest["model"]["cover_90"])}


COUNTS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven"]


def _months(read):
    """How far off the three forecasts were in each month of 2026, over all its hours. In words, where Gridcast wasn't the closest. After a
    replay the words don't count who was the closest, because the same months helped to choose the model."""
    days, rows, behind = of_2026(read, TESTS)["days"], [], []
    for month in sorted({day["day"][:7] for day in days}):
        own = [day for day in days if day["day"].startswith(month)]
        miss = {who: sum(day["mean_miss_mw"][who] * day["hours"] for day in own) / sum(day["hours"] for day in own) for who in WHO}
        rows.append({"name": f"{date.fromisoformat(f'{month}-01'):%B}", **{who: round(miss[who]) for who in WHO}})
        first = min(miss, key=miss.get)
        if first != "gridcast":
            behind.append(f"the {'grid operator' if first == 'operator' else 'simple rule'} was closest in {rows[-1]['name']}")
    if begun(read):
        most = {max(rows, key=lambda row: row[who])["name"] for who in WHO}
        return {"rows": rows, "words": f"All three missed by the most in {most.pop()}." if len(most) == 1 else ""}
    others = len(rows) - len(behind)
    words = f"{'; '.join(behind)}, and Gridcast in the other {COUNTS[others]} months" if behind else "Gridcast was the closest of the three in every month"
    return {"rows": rows, "words": f"{words[0].upper()}{words[1:]}, sometimes by only a few megawatts."}


def scores(read):
    official = begun(read)
    saved, own = of_2026(read, SCORES), COMBINED if official else GRIDCAST
    operator, simple = saved["against ISO as published"], saved["against ISO, stronger simple rule"]
    groups = [{
        "name": name,
        "operator_mw": round(operator[key][OPERATOR]["mae"]),
        "simple_mw": round(simple[key][SIMPLE]["mae"]),
        "gridcast_mw": round(operator[key][own]["mae"]),
        **_change(operator[key][own]["mae_gain"]),
    } for key, name in GROUPS]
    rule = {key: _change(simple[key][own]["mae_gain"]) for key, _ in GROUPS}
    alike = [name for key, name in (("June-August", "in summer"), ("5% of hours forecast highest", "in the busiest hours"))
             if {rule[key]["verdict"], *(group["verdict"] for group, (each, _) in zip(groups, GROUPS) if each == key)} == {"No clear difference"}]
    return {
        "summary": (f"Gridcast's forecasts for January to November 2026 were made afterward. Their average miss was {rule['all hours']['verdict']} than a simple rule's and {groups[0]['verdict']} than the grid operator's." if official else
                    f"In a test covering January to November 2026, Gridcast's average miss was {groups[0]['verdict']} than the grid operator's and {rule['all hours']['verdict']} than a simple rule's.") + (f" There was no clear difference {' or '.join(alike)}." if alike else ""),
        "limits": [LIMIT, _fixed_before(read)] if official else
                  ["The test was run in December 2026, on days already past, and you only have the author's word that the model was finished beforehand. The 2027 test is public."],
        "groups": groups,
        "simple_mw": round(simple["all hours"][SIMPLE]["mae"]),
        "months": _months(read),
        "simple_rule": rule["all hours"],
        "hottest": _hottest(read),
        "official": official,
    }


def _fixed_before(read):
    """The one result on 2026 that wasn't chosen on 2026."""
    backup = json.loads(read(SCORES))["against ISO, stronger simple rule"]["all hours"][GRIDCAST]
    return (f"Gridcast's backup is an earlier model that steps in when the main one has no forecast in time. It missed by {round(backup['mae'])}\u00a0megawatts on average, "
            f"{_change(backup['mae_gain'])['verdict'].replace('smaller', 'less')} than the simple rule. It was finished before it was scored on 2026, but you only have the author's word for that.")


# For technical readers ------------------------------------------------------------------------------------------------

SLICES = [("all hours", "All hours"), ("other months", "Outside June to August"), ("June-August", "June to August"),
          ("hour of the forecast peak", "Daily peak hour"), ("5% of hours forecast highest", "Busiest 5% of hours")]
PARTS = [(OPERATOR, "Grid operator's forecast"), (SIMPLE, "Simple rule"), ("linear", "Linear model alone"), ("boosted trees", "Boosted trees alone"),
         ("weather-driven", "Weather-driven model alone"), (GRIDCAST, "Gridcast, their average")]
KNOWN = [("weather forecasts", "Weather forecasts"), ("calendar", "Calendar"), ("newest load", "Newest load"), ("past misses", "Past misses"),
         ("NYISO's other forecasts", "Operator's other forecasts")]
MODELS = [("weather-driven", "Weather-driven"), ("linear", "Linear"), ("boosted trees", "Boosted trees")]
PEAKS = [("below 8,000 MW", "Below 8,000 MW"), ("8,000 to 9,000 MW", "8,000 to 9,000 MW"), ("9,000 MW or more", "9,000 MW or more")]


def _percent(gain):
    """A cut in the misses and its 95% interval, in percent."""
    return [round(100 * x, 1) for x in gain]


def _held(each):
    """How often the ranges held that should hold 50, 80 and 90% of the time."""
    return [round(100 * each[f"cover_{share}"]) for share in (50, 80, 90)]


def _adds(read):
    """What each part takes off the operator's average miss in 2025 and 2026, in megawatts, with 95% intervals. Its average over every order."""
    cases = json.loads(read(ADDS))["10:00, recent years"]["mean error"]
    every, megawatts = cases["all hours"], lambda part: [round(x, 1) for x in part["MW"]]
    models = every["models, on top of the simple rule"]
    whole = {case: megawatts(cases[case]["steps"]["all steps"]) for case in ("all hours", "2026", "June to August")}
    return {
        "whole": whole["all hours"], "tested": whole["2026"], "summers": whole["June to August"],
        "inputs": [{"name": "All together", "adds": whole["all hours"]}, {"name": "Fixed hourly correction", "adds": megawatts(every["a fixed correction for each hour"])},
                   *({"name": name, "adds": megawatts(every["inputs"][key]["average"])} for key, name in KNOWN)],
        "models": [{"name": "All three", "adds": megawatts(models["all parts together"])}, *({"name": name, "adds": megawatts(models[key]["average"])} for key, name in MODELS)],
    }


def _kinds(rule, own):
    """How much smaller a model's misses were than the simple rule's, by kind of hour."""
    return [{"name": name, "miss": _percent(rule[key][own]["mae_gain"]), "loss": _percent(rule[key][own]["pinball_gain"])} for key, name in SLICES]


def _ranges(whole, peaks):
    """How often a model's ranges held, on all days and by expected peak."""
    return [{"name": "All days", "days": sum(peaks[key]["days"] for key, _ in PEAKS), "held": _held(whole)},
            *({"name": name, "days": peaks[key]["days"], "held": _held(peaks[key]["model"])} for key, name in PEAKS)]


def _together(read):
    """How far off the official model was on days of 2025 and 2026, and how much less than the simple rule and the backup model. Its parts
    were chosen on these years. The days of 2026 are also those of the backup model's test, the other pages show them, and here is more on them."""
    replay = of_2026(read, SCORES)["against ISO, stronger simple rule"]
    found, span = json.loads(read(TOGETHER)), "2025 and 2026"
    rule, backup = found[f"the questions of 2027 on {span}"]["new"]["10:00, against the simple rule"], found["as it will run"][span]["10:00, against today's"]
    return {
        "days": round(backup["hours"] / 24), "inside_90": round(100 * backup["inside 90%"][1]),
        "misses": {"gridcast": round(backup["mean error"][1]), "backup": round(backup["mean error"][0]), "simple_rule": round(rule["mean error"][0])},
        "cuts": [{"name": name, "simple_rule": _percent(of(rule)), "backup": _percent(of(backup))} for name, of in (
            ("Both years", lambda each: each["cut"]), ("2025", lambda each: each["cases"]["2025"]), ("2026", lambda each: each["cases"]["2026"]))],
        "of_2026": {"gridcast": round(replay["all hours"][COMBINED]["mae"]), "backup": round(json.loads(read(SCORES))["against benchmark"]["all hours"][GRIDCAST]["mae"]),
                    "simple_rule": round(replay["all hours"][SIMPLE]["mae"])},
        "kinds": _kinds(replay, COMBINED), "held": _ranges(replay["all hours"][COMBINED], of_2026(read, HOTTEST)),
    }


def _backups_miss(read):
    """How far off the backup model was on the same days of 2027 as the official forecast, on average, once that may be shown."""
    lines = [json.loads(line) for line in entries(read(DAILY))]
    scored, means = sum(bool(line.get("mean_miss_mw")) for line in lines), lines[-1]["so_far"]["mean_miss_mw"] if lines else None
    if scored < AVERAGED or BACKUP not in means:
        return None
    stood_in = sum(bool(line.get("mean_miss_mw")) and line.get("record") == BACKUP for line in lines)
    return {"days": scored, "stood_in": stood_in, **{name: round(means[who]) for name, who in (("backup", BACKUP), *((who, who) for who in WHO))}}


def method(read):
    """How Gridcast was tested, against the simple rule made at the same time. Misses are in megawatts, cuts and shares in percent."""
    years = {year: json.loads(read(name)) for year, name in (EARLIER | {"2026": SCORES}).items()}
    fair = {year: saved["against ISO, stronger simple rule"] for year, saved in years.items()}
    each = {year: saved["against benchmark"]["all hours"] for year, saved in years.items()}
    peaks = json.loads(read(HOTTEST))
    tested = fair["2026"]["all hours"][GRIDCAST]
    month, weakest = min(years["2026"]["by month"].items(), key=lambda item: item[1]["final"]["cover_90"])
    return {
        "hours": tested["hours"],
        "years": [{
            "name": year, "inside_90": round(100 * each[year][GRIDCAST]["cover_90"]),
            "miss": _percent(kinds["all hours"][GRIDCAST]["mae_gain"]), "loss": _percent(kinds["all hours"][GRIDCAST]["pinball_gain"]),
        } for year, kinds in fair.items()],
        "first_rule": _percent(each["2026"][GRIDCAST]["mae_gain"]),  # against the simple rule that was fixed before the test
        "kinds": _kinds(fair["2026"], GRIDCAST), "held": _ranges(tested, peaks),
        "below": round(100 * peaks[PEAKS[-1][0]]["model"]["below_5"]),  # of the hours on the busiest days, the real load was under the 90% range
        "weakest": {"month": date.fromisoformat(f"{month}-01").strftime("%B"), "inside_90": round(100 * weakest["final"]["cover_90"])},
        "parts": [{"name": name, "misses": [round(each[year][key]["mae"], 1) for year in years]} for key, name in (PARTS if not begun(read) else [*PARTS[:-1], (GRIDCAST, "The backup model, their average")])],
        "adds": _adds(read),
        "together": _together(read) if begun(read) else None, "backup": _backups_miss(read),
    }


# The 2027 test, day by day ---------------------------------------------------------------------------------------------

WHO = ("gridcast", "operator", "simple_rule")
SUMMER = [("2027-06-01", " and nothing about summer"), ("2027-07-01", " or about summer")]  # what the score can't say yet, before each of these days
LATE = timedelta(days=5)  # after its end. By then a day's score has usually come
AVERAGED = 10  # scored days. The average of fewer is not shown
VERDICT = "The result comes once, on or after March\u00a01, 2028."


def counted(number):
    """'1 day' or '12 days', on one line."""
    return f"{number}\u00a0{'day' if number == 1 else 'days'}"


def plain(why, official=False):
    """Why a day has no score: the reasons of scripts/daily_score.py and scripts/live_report.py in other words. Once another model makes the
    forecasts, whether a day counts still follows from the backup model's."""
    if not why:
        return None
    who = "the backup model" if official else "Gridcast"
    words = {
        "no forecast was saved": f"{who} made no forecast",
        "fewer than 12 usable hours": "too many hours are missing",
        "NYISO's load for the day could not be read": "the real numbers can't be read",
        "made after the day began": f"{who}'s forecast was made after the day began",
        "not on GitHub before the day began": f"{who}'s forecast wasn't on public record before the day began",
        "not known whether it was on GitHub in time": f"it isn't certain that {who}'s forecast was on public record in time",
    }
    return " and ".join(dict.fromkeys(words.get(each, f"{who}'s saved forecast failed a check") for each in why.split("; ")))


def daily(read, now):
    """How far off each forecast was on each day of 2027, and on average once there are enough days. The words are right on any day."""
    lines, official = [json.loads(line) for line in entries(read(DAILY))], begun(read)
    days = [{"day": line["day"], "title": short_date(line["day"]), "counts": line["counts"], "why": plain(line.get("why"), official),
             **{who: round(miss[who]) if (miss := line.get("mean_miss_mw")) else None for who in WHO}} for line in lines]
    so_far = lines[-1]["so_far"] if lines else {}
    means, scored = so_far.get("mean_miss_mw"), sum(day["gridcast"] is not None for day in days)
    if f"{new_york(now).date()}" > ENDS:
        words = f"The year is over, with {counted(scored)} scored{'' if days and days[-1]['day'] == ENDS else ' so far'}. The score is still unfinished and decides nothing."
    elif scored:
        words = f"So far {'one day is' if scored == 1 else f'{counted(scored)} are'} scored. "
        words += next((f"That says little about a year{more}. " for until, more in SUMMER if days[-1]["day"] < until), "") + "The score is unfinished and decides nothing."
    else:
        words = "It runs from January 1 to December 31, 2027. Each day's score appears here once the day is over, usually the next morning."
    if stood_in := sum(bool(line.get("mean_miss_mw")) and line.get("record") == BACKUP for line in lines):
        words += f" On {counted(stood_in)} Gridcast's main model had no usable forecast in time, so its backup's forecast was scored."
    result = VERDICT if scored or f"{new_york(now).date()}" > ENDS else None
    return {"words": words, "result": result, "so_far": {**{who: round(means[who]) for who in WHO}, "days": scored} if scored >= AVERAGED else None, "days": days}


# The record of daily forecasts ---------------------------------------------------------------------------------------------

def entries(ledger):
    """The ledger's lines, as bytes. The daily run may be adding one just now, so a cut-off last line is left out."""
    return ledger.split(b"\n")[:-1]


def broken(lines):
    """Each line holds the checksum of the one before it. The first line that does not fit, counted from 1, or None."""
    before = None
    for number, line in enumerate(lines, start=1):
        if json.loads(line)["previous_line_sha256"] != before:
            return number
        before = hashlib.sha256(line).hexdigest()
    return None
