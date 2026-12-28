"""The record page: every forecast as it was saved before its day began, what the city then used, what the weather was, and how far off
the forecast was. Beside it stand the days of 2026 on which Gridcast was tested afterward. The two are never averaged together.

What the city used comes from the U.S. Energy Information Administration. For a day of 2027 no number is made from it, and it is
drawn over the forecast of 10:00 only: see "What the city used, drawn on the site" in forecasts/README.md, which also says what the
scores mean. None of the days and none of the averages here are questions of the 2027 test.
"""
import hashlib
import json
from datetime import date, timedelta

import service
from kinds import NAMES
from service import BEGINS, JUDGED, MADE, WHO, broken, clock, entries, forecasts, long_date, midnight, moment, new_york, short_date, sun

DAY = timedelta(days=1)
NEWEST = 7  # days that the week shows
AVERAGED = 10  # scored days. The average of fewer is not shown
YEARS = (2026, 2027)
MONTHS = [f"{year}-{month:02}" for year in YEARS for month in range(1, 13)]
OPENS = 30  # scored days, from which on the year opens with 2027
SHOWN = ("q05", "q50", "q95")
PRACTICE = "Practice, not scored."
PLAIN = {"fewer than 12 usable hours": "too many hours are missing", "NYISO's load for the day could not be read": "the real numbers can't be read"}  # the reasons of scripts/daily_score.py in other words


# What was published ----------------------------------------------------------------------------------------------------------

def public_days(body, kept, get):
    """Each day's forecast as it was published, with its line in GitHub's public list. A file is read once, and one whose code isn't the
    one in the list is refused."""
    if number := broken(lines := entries(body)):
        raise ValueError(f"Line {number} of the public list does not fit the one before it")
    listed = {line["day"]: line for line in map(json.loads, lines) if line["made"] == MADE[0]}
    days = {}
    for day, line in sorted(listed.items()):
        if (known := kept.get(day)) and known["code"] == line["file_sha256"]:
            days[day] = known
            continue
        file = get(line["file"])
        if hashlib.sha256(file).hexdigest() != line["file_sha256"]:
            raise ValueError(f"The code of {line['file']} is not the one in the public list")
        each = json.loads(file)
        _, hours = forecasts(json.dumps(each | {"forecasts": [each]}))[day]
        days[day] = {"file": line["file"], "code": line["file_sha256"], "published_at": line["published_at"],
                     "hours": [[levels[name] for name in SHOWN] for levels in hours.values()]}
    return days


def when(at):
    """'Dec 28, 9:41 AM'."""
    at = new_york(at)
    return f"{at:%b} {at.day}, {clock(at)}"


def _peak(day, hours):
    """'Forecast peak 6,150 MW, 5 PM', by the middle of the forecast."""
    middle, begins = [hour[1] for hour in hours], midnight(day)
    top = middle.index(max(middle))
    names = service._hour_names([new_york(begins + timedelta(hours=h)) for h in range(len(middle))])
    return f"Forecast peak {service.about(middle[top])} MW, {names[top].replace('12 PM', 'noon').replace('12 AM', 'midnight')}"


# One day ---------------------------------------------------------------------------------------------------------------------

def weather(seen):
    """'High 31°F, snow 4 in'."""
    if not seen or seen["high"] is None:
        return None
    fell = f", snow {seen['snow']:g} in" if seen["snow"] else f", rain {seen['precip']:g} in" if seen["precip"] and seen["snow"] == 0 else ""
    return f"High {seen['high']}°F{fell}"


def _line(day, seen, state, why=None, miss=None, hours=0):
    """What a list or a calendar shows of a day. `state` is scored, wait, practice or none. The misses keep their decimals for the averages."""
    return {"day": day, "title": short_date(day), "state": state, "why": why, "weather": weather(seen), "kinds": seen["kinds"] if seen else [],
            "miss": miss, "hours": hours}


def _light(line):
    miss = line["miss"]
    return {**{key: line[key] for key in ("day", "title", "state", "why", "weather", "kinds")}, "score": miss and {who: round(miss[who]) for who in WHO}}


def tested(read):
    """The days of 2026 up to the end of November, forecast in December 2026. From then to the record's first day there is no forecast."""
    past = json.loads(read(service.PAST))["days"]
    scored = {each["day"]: each for each in json.loads(read(service.TESTS))["days"]}
    return {day: _line(day, seen, "scored", None, scored[day]["mean_miss_mw"], scored[day]["hours"]) for day, seen in past.items()}


def saved_lines(read):
    """A day's first line in the ledger counts."""
    first = {}
    for line in map(json.loads, entries(read(service.LEDGER))):
        if line["set"] == "main":
            first.setdefault(line["day"], line)
    return first


def _saved(read, now, first):
    """Every day from the record's first to the newest that has a forecast."""
    seen, scores = json.loads(read(service.DAYS) or b"{}"), {line["day"]: line for line in map(json.loads, entries(read(service.DAILY)))}
    lines, today = {}, f"{new_york(now).date()}"
    day = date.fromisoformat(min(first, default=BEGINS))
    while f"{day}" <= max(first, default=""):
        name = f"{day}"
        score, known = scores.get(name), seen.get(name)
        if name not in first:
            lines[name] = _line(name, known, "none", "No forecast, no score.")
        elif name < JUDGED:
            lines[name] = _line(name, known, "practice", PRACTICE)
        elif score and score["counts"] and score["mean_miss_mw"]:
            lines[name] = _line(name, known, "scored", None, score["mean_miss_mw"], score["hours"])
        elif score:
            why, what = score.get("why"), "No score" if score["counts"] else "Not counted"
            lines[name] = _line(name, known, "none", f"{what}: {PLAIN.get(why, why)}." if why else f"{what}.")
        else:
            lines[name] = _line(name, known, "wait", None if name >= today else "No score yet. It can take up to five days.")
        day += DAY
    return lines


def _letter(line, saved, public, seen, now):
    """A day with its forecast, as it was before the day began, and with what happened."""
    day, made = line["day"], saved and moment(saved["made_at"])
    return {
        **_light(line), **dict(zip(("sunrise", "sunset"), (at.hour for at in sun(day)))),
        "over": midnight(f"{date.fromisoformat(day) + DAY}") <= now,
        "saved": saved and {"made": when(made), "in_time": made < midnight(day), "checksum": saved["forecast_sha256"],
                            "hours": round((made - midnight(day)).total_seconds() / 3600, 2)},  # from the day's first moment: negative is before it
        "public": public and {"when": when(moment(public["published_at"])), "in_time": moment(public["published_at"]) < midnight(day), "file": public["file"]},
        "band": public and public["hours"], "peak": public and _peak(day, public["hours"]),
        "used": seen["used"] if public and seen else None,  # only over a forecast
    }


def _letters(read, now, days):
    first, public, seen = saved_lines(read), json.loads(read(service.PUBLIC) or b"{}"), json.loads(read(service.DAYS) or b"{}")
    lines = _saved(read, now, first)
    return [_letter(lines[day], first.get(day), public.get(day), seen.get(day), now) for day in sorted(lines) if days is None or days(day)]


def letters(read, month, now):
    """The days of a month, '2027-01', each with its hours."""
    here = _letters(read, now, lambda day: day[:7] == month)
    if month >= BEGINS[:7]:
        return {"days": here}
    seen = json.loads(read(service.PAST))["days"]
    levels = {each["day"]: [hour["mw"] for hour in each["hours"]] for each in json.loads(read(service.CURVES))["days"] if each["day"][:7] == month}
    return {"days": [{**_letter(line, None, None, None, now), "band": levels[day], "peak": _peak(day, levels[day]), "used": seen[day]["used"]}
                     for day, line in tested(read).items() if day[:7] == month]}


# Many days -------------------------------------------------------------------------------------------------------------------

def average(lines):
    """How many of the days have a score, and how far off each forecast was on average, over all their hours."""
    scored = [line for line in lines if line["miss"]]
    hours = sum(line["hours"] for line in scored)
    return {"days": len(scored), "miss": {who: round(sum(line["miss"][who] * line["hours"] for line in scored) / hours) for who in WHO}
            if len(scored) >= AVERAGED else None}


def _of_year(read, year, now):
    lines = (tested(read) if year == YEARS[0] else {}) | {day: line for day, line in _saved(read, now, saved_lines(read)).items() if day[:4] == str(year)}
    return [lines[day] for day in sorted(lines)]


def days(read, year, now):
    """A year at a glance: every day's score and kinds, and the averages by month and by kind of day."""
    lines, today = _of_year(read, year, now), new_york(now).date()
    months = [[line for line in lines if int(line["day"][5:7]) == month] for month in range(1, 13)]
    return {
        "year": year, "days": [_light(line) for line in lines], "all": average(lines),
        "months": [{"over": f"{today:%Y-%m}" > f"{year}-{number:02}", **average(month)} for number, month in enumerate(months, start=1)],
        "kinds": {name: average([line for line in lines if name in line["kinds"]]) for name in NAMES},
    }


def record(read, now):
    """The newest days, and what the page needs to begin."""
    here, lines = _letters(read, now, None), entries(read(service.LEDGER))
    scored = [each["day"] for each in here if each["score"]]
    tomorrow = f"{new_york(now).date() + DAY}"
    made = {each["day"]: each["saved"]["made"] for each in here if each["saved"]}
    return {
        "tomorrow": {"title": long_date(tomorrow), "made": made.get(tomorrow)},
        "days": len(made), "missed": sum(not (each["saved"] and each["saved"]["in_time"]) for each in here),
        "entries": len(lines), "broken": broken(lines), "newest": here[::-1][:NEWEST],
        "first": here[0]["day"] if here else None, "last": here[-1]["day"] if here else None,
        "opens": {"year": YEARS[1] if len(scored) >= OPENS else YEARS[0], "day": scored[-1] if scored else max(json.loads(read(service.PAST))["days"])},
    }
