"""The record page: every forecast as it was saved before its day began, what the city then used, what the weather was, and how far off
the forecast was. Beside it stand the days of 2026 on which Gridcast was tested afterward. The two are never averaged together.

What the city used comes from the U.S. Energy Information Administration. For a day of 2027 no number is made from it, and it is
drawn over the forecast of 10:00 only. The same goes for the grid operator's forecast and the simple rule's, drawn beside it: see "What the city used, drawn on the site" in forecasts/README.md, which also says what the
scores mean. None of the days and none of the averages here are questions of the 2027 test.
"""
import hashlib
import json
from datetime import date, timedelta

import service
from kinds import NAMES
from service import AVERAGED, BEGINS, CHANGED, ENDS, JUDGED, MADE, OFFICIAL, VERDICT, WHO, broken, clock, counted, entries, forecasts, long_date, midnight, moment, new_york, short_date, sun

DAY = timedelta(days=1)
NEWEST = 7  # days that the week shows
YEARS = (2026, 2027)
MONTHS = [f"{year}-{month:02}" for year in YEARS for month in range(1, 13)]
SHOWN = ("q05", "q50", "q95")
PRACTICE = "Practice for the 2027 test."
COMBINED = "combined"  # what the list of the forecasts of record calls the official model. The other one is "frozen"


# What was published ----------------------------------------------------------------------------------------------------------

def public_days(body, kept, get, counts=None):
    """Each day's forecast as it was published, with its line in GitHub's public list. A file is read once, and one whose code isn't the
    one in the list is refused. `counts` says which of the days and times of making to read, if not all."""
    if number := broken(lines := entries(body)):
        raise ValueError(f"Line {number} of the public list does not fit the one before it")
    listed = {line["day"]: line for line in map(json.loads, lines) if line["made"] == MADE[0] and (counts is None or (line["day"], line["made"]) in counts)}
    days = {}
    for day, line in sorted(listed.items()):
        if (known := kept.get(day)) and known["code"] == line["file_sha256"]:
            days[day] = known
            continue
        file = get(line["file"])
        if hashlib.sha256(file).hexdigest() != line["file_sha256"]:
            raise ValueError(f"The code of {line['file']} is not the one in the public list")
        each = json.loads(file)
        made, hours, _ = forecasts(json.dumps(each | {"forecasts": [each]}))[day]
        days[day] = {"file": line["file"], "code": line["file_sha256"], "published_at": line["published_at"],
                     "hours": [[levels[name] for name in SHOWN] for levels in hours.values()],
                     **({} if counts is None else {"made_at": made.isoformat(), "saved": line["record_sha256"]})}
    return days


def with_official(newest, public, get):
    """The contents of FORECAST and PUBLIC, the backup model's forecasts, with the official model's beside them, from CHANGED on.
    `get` returns a file of the official model's, or None if GitHub has no such file. Without their list, everything is as before.

    Which of the two is the forecast of record is decided by the daily run and listed on GitHub once a day has begun. Before that, the
    official one counts if it was published before the day."""
    def need(name):
        if not (body := get(name)):
            raise ValueError(f"{name} of the official forecasts is not on GitHub")
        return body

    known = public.get(OFFICIAL, {})
    newest, public = ({name: value for name, value in each.items() if name != OFFICIAL} for each in (newest, public))
    if not (listed := get("ledger.jsonl")):
        return newest, public
    decided = get("record.jsonl") or b""
    if number := broken(entries(decided)):
        raise ValueError(f"Line {number} of the forecasts of record does not fit the one before it")
    of = lambda body: {(line["day"], line["made"]): line for line in map(json.loads, entries(body)) if line["day"] >= CHANGED}
    said, there = of(decided), of(listed)
    if not (said or there):  # only trials from before
        return newest, public
    counts = {key for key, line in there.items() if (said[key]["model"] == COMBINED if key in said else moment(line["published_at"]) < midnight(line["day"]))}
    days = public_days(listed, known, need, counts)
    latest = json.loads(need("latest.json"))
    newest |= {OFFICIAL: {"levels": latest["levels"], "forecasts": [each for each in latest["forecasts"] if (each["day"], each["made"]) in counts]}}
    forecasts(json.dumps(newest))  # a damaged one stops here
    return newest, public | {OFFICIAL: days}


def other_days(body, kept, get):
    """The grid operator's forecast and the simple rule's for each hour of the days that are over: those of the test on 2026 from one file, and
    then one file for each day, read once and compared with its code in the public list."""
    if number := broken(lines := entries(body)):
        raise ValueError(f"Line {number} of the list of the two other forecasts does not fit the one before it")
    pick = lambda hours: [[hour["operator"], hour["simple_rule"]] for hour in hours]
    days = {day: known for day, known in kept.items() if known["code"] is None} or {
        each["day"]: {"code": None, "hours": pick(each["hours"])} for each in json.loads(get("others_by_hour_2026.json"))["days"]}
    for line in map(json.loads, lines):
        if (known := kept.get(line["day"])) and known["code"] == line["file_sha256"]:
            days[line["day"]] = known
            continue
        file = get(line["file"])
        if hashlib.sha256(file).hexdigest() != line["file_sha256"]:
            raise ValueError(f"The code of {line['file']} is not the one in the list of the two other forecasts")
        days[line["day"]] = {"code": line["file_sha256"], "hours": pick(json.loads(file)["hours"])}
    return days


def others(read):
    """By day, each hour's two forecasts. Nothing, if they were taken off GitHub."""
    return {day: each["hours"] for day, each in json.loads(read(service.OTHERS) or b"{}").items()}


def when(at):
    """'Dec 28, 9:41 AM'."""
    at = new_york(at)
    return f"{at:%b} {at.day}, {clock(at)}"


def _peak(day, hours):
    """'Forecast peak: 6,150 MW at 5 PM', by the middle of the forecast."""
    middle, begins = [hour[1] for hour in hours], midnight(day)
    top = middle.index(max(middle))
    names = service._hour_names([new_york(begins + timedelta(hours=h)) for h in range(len(middle))])
    return f"Forecast peak: {service.about(middle[top])} MW at {names[top].replace('12 PM', 'noon').replace('12 AM', 'midnight')}"


# One day ---------------------------------------------------------------------------------------------------------------------

def weather(seen):
    """'High 31°F, snow 4 in'."""
    if not seen or seen["high"] is None:
        return None
    fell = f", snow {seen['snow']:g} in" if seen["snow"] else f", rain {seen['precip']:g} in" if seen["precip"] and seen["snow"] == 0 else ""
    return f"High {seen['high']}°F{fell}"


def _line(day, seen, state, why=None, miss=None, hours=0, trial=None):
    """What a list or a calendar shows of a day. `state` is scored, wait, practice or none. The misses keep their decimals for the averages.
    `trial` is how far off the forecasts of a practice day were, which enters no average and no order."""
    return {"day": day, "title": short_date(day), "state": state, "why": why, "weather": weather(seen), "kinds": seen["kinds"] if seen else [],
            "miss": miss, "hours": hours, "trial": trial}


def _light(line):
    return {**{key: line[key] for key in ("day", "title", "state", "why", "weather", "kinds")},
            **{name: line[of] and {who: round(line[of][who]) for who in WHO} for name, of in (("score", "miss"), ("trial", "trial"))}}


def tested(read):
    """The days of 2026 up to the end of November, forecast in December 2026 by the model that makes the forecasts now. From then to the
    record's first day there is no forecast."""
    past = json.loads(read(service.PAST))["days"]
    scored = {each["day"]: each for each in service.of_2026(read, service.TESTS)["days"]}
    return {day: _line(day, seen, "scored", None, scored[day]["mean_miss_mw"], scored[day]["hours"]) for day, seen in past.items()}


def practiced(read):
    """How far off the forecasts of the practice days were."""
    return {each["day"]: each["mean_miss_mw"] for each in json.loads(read(service.PRACTICED) or b'{"days": []}')["days"] if each["mean_miss_mw"]}


def saved_lines(read):
    """A day's first line in the ledger counts."""
    first = {}
    for line in map(json.loads, entries(read(service.LEDGER))):
        if line["set"] == "main":
            first.setdefault(line["day"], line)
    return first


def _saved(read, now, first):
    """Every day from the record's first to the newest that has a forecast, or to today, if none has come since. The record ends with the test."""
    seen, scores = json.loads(read(service.DAYS) or b"{}"), {line["day"]: line for line in map(json.loads, entries(read(service.DAILY)))}
    official = json.loads(read(service.PUBLIC) or b"{}").get(OFFICIAL, {})  # whether a day counts still follows from the backup model's forecast
    lines, today, trials = {}, f"{new_york(now).date()}", practiced(read)
    day = date.fromisoformat(min(first, default=BEGINS))
    while first and f"{day}" <= min(max(today, *first), ENDS):
        name = f"{day}"
        score, known = scores.get(name), seen.get(name)
        if name not in first:
            lines[name] = _line(name, known, "none", "The backup model made no forecast, so the day doesn't count." if name in official else "No forecast, no score.")
        elif name < JUDGED:
            lines[name] = _line(name, known, "practice", PRACTICE, trial=trials.get(name))
        elif score and score["counts"] and score["mean_miss_mw"]:
            lines[name] = _line(name, known, "scored", None, score["mean_miss_mw"], score["hours"])
        elif score:
            why, what = service.plain(score.get("why"), name in official), "No score" if score["counts"] else "Not counted"
            lines[name] = _line(name, known, "none", f"{what}: {why}." if why else f"{what}.")
        else:
            since = now - midnight(f"{day + DAY}")
            lines[name] = _line(name, known, "wait", None if name >= today else "No score yet. The score is late." if since > service.LATE else "No score yet. It can take a few days.")
        day += DAY
    return lines


def _letter(line, saved, public, seen, now, beside=None, backup=None):
    """A day with its forecast, as it was before the day began, and with what happened. `backup` says why it is the backup model's, if it is."""
    day, made = line["day"], saved and moment(saved["made_at"])
    over = midnight(f"{date.fromisoformat(day) + DAY}") <= now
    return {
        **_light(line), **dict(zip(("sunrise", "sunset"), (at.hour for at in sun(day)))),
        "over": over,
        "saved": saved and {"made": when(made), "in_time": made < midnight(day), "checksum": saved["forecast_sha256"],
                            "hours": round((made - midnight(day)).total_seconds() / 3600, 2)},  # from the day's first moment: negative is before it
        "public": public and {"when": when(moment(public["published_at"])), "in_time": moment(public["published_at"]) < midnight(day), "file": public["file"],
                              "official": "saved" in public},
        "backup": public and backup,
        "band": public and public["hours"], "peak": public and _peak(day, public["hours"]),
        "used": seen["used"] if public and seen and any(seen["used"]) else None,  # only over a forecast, and once the first hour is out
        "others": beside if public and over else None,  # the same, and only once the day is over
    }


def _letters(read, now, days):
    first, public, seen = saved_lines(read), json.loads(read(service.PUBLIC) or b"{}"), json.loads(read(service.DAYS) or b"{}")
    lines, beside, official = _saved(read, now, first), others(read), public.get(OFFICIAL)  # whether a day is in the test depends on the backup model's file alone
    here = []
    for day in (day for day in sorted(lines) if days is None or days(day)):
        saved, shown, backup = first.get(day), public.get(day), None
        if day < JUDGED:
            if official and day in official:  # the practice days stay with the model that their scores are for
                backup = f"The backup model's forecast, as on every practice day. The Live page {'showed' if midnight(f'{date.fromisoformat(day) + DAY}') <= now else 'shows'} the main model's."
        elif official is not None:
            if own := official.get(day):
                saved, shown = {"made_at": own["made_at"], "forecast_sha256": own["saved"]}, own
            elif saved:
                backup = service.stands_in(day, now) if now < midnight(day) else "The backup model stood in on this day."
        here.append(_letter(lines[day], saved, shown, seen.get(day), now, beside.get(day), backup))
    return here


def letters(read, month, now):
    """The days of a month, '2027-01', each with its hours."""
    here = _letters(read, now, lambda day: day[:7] == month)
    if month >= BEGINS[:7]:
        return {"days": here}
    seen = json.loads(read(service.PAST))["days"]
    beside = others(read)
    levels = {each["day"]: [hour["mw"] for hour in each["hours"]] for each in service.of_2026(read, service.CURVES)["days"] if each["day"][:7] == month}
    return {"days": [{**_letter(line, None, None, None, now), "band": levels[day], "peak": _peak(day, levels[day]), "used": seen[day]["used"], "others": beside.get(day)}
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


def _all(read, year, lines):
    """The average of a whole year. That of 2027 stands ready in the newest line of the score."""
    whole = average(lines)
    if year == YEARS[1] and whole["miss"]:
        means = json.loads(entries(read(service.DAILY))[-1])["so_far"]["mean_miss_mw"]
        whole["miss"] = {who: round(means[who]) for who in WHO}
    return whole


def days(read, year, now):
    """A year at a glance: every day's score and kinds, and the averages by month and by kind of day."""
    lines, today = _of_year(read, year, now), new_york(now).date()
    months = [[line for line in lines if int(line["day"][5:7]) == month] for month in range(1, 13)]
    return {
        "year": year, "how": "replayed" if service.begun(read) else "tested afterward", "days": [_light(line) for line in lines], "all": _all(read, year, lines),
        "months": [{"over": f"{today:%Y-%m}" > f"{year}-{number:02}", **average(month)} for number, month in enumerate(months, start=1)],
        "kinds": {name: average([line for line in lines if name in line["kinds"]]) for name in NAMES},
    }


def past(official):
    """The same for the days of 2026 before the record began."""
    made = "The forecasts for January to November were made in December 2026, after the days were over."
    if official:
        return {"title": "Most of 2026 was forecast afterward", "note": f"{made} The same days helped to choose how Gridcast works, so expect it to do less well on new days."}
    return {"title": "Most of 2026 was tested afterward", "note": f"{made} The 2027 test counts only forecasts saved before their day began."}


def standing(scored, now, waits=False):
    """What the 2027 test has come to, for the top of the page, and what a reader has to know about its scores. `waits` says whether some are still to come."""
    today = f"{new_york(now).date()}"
    if today < JUDGED:
        return {"title": "The 2027 test starts on January\u00a01", "note": "The days in December are practice and count for nothing."}
    title = f"The test year is over, with {counted(scored)} scored{' so far' if waits else ''}" if today > ENDS else f"The 2027 test: {counted(scored)} scored so far" if scored else "The 2027 test has begun"
    return {"title": title, "note": f"Daily scores decide nothing. {VERDICT}"}


def record(read, now):
    """The newest days, and what the page needs to begin."""
    here, lines = _letters(read, now, None), entries(read(service.LEDGER))
    scored = [each["day"] for each in here if each["score"]]
    tomorrow = f"{new_york(now).date() + DAY}"
    made = {each["day"]: each["saved"]["made"] for each in here if each["saved"]}
    return {
        "official": service.begun(read),
        "tomorrow": {"title": long_date(tomorrow), "made": made.get(tomorrow)},
        "test": standing(len(scored), now, any(each["state"] == "wait" for each in here)), "past": past(service.begun(read)), "days": (in_time := sum(bool(each["saved"] and each["saved"]["in_time"]) for each in here)), "missed": len(here) - in_time,
        "entries": len(lines), "broken": broken(lines), "newest": here[::-1][:NEWEST],
        "first": here[0]["day"] if here else None, "last": here[-1]["day"] if here else None,
        "opens": {"year": YEARS[1] if len(scored) >= AVERAGED else YEARS[0], "day": scored[-1] if scored else max(json.loads(read(service.PAST))["days"])},
    }
