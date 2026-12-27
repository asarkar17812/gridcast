"""What the app shows, worked out from files that are public in this repository.

Three functions, one for each screen: `examples`, `scores` and `record`. Each takes `read`, a function that returns a file
by name, so the same code runs on a laptop (local.py, reading this repository) and on Amazon (aws.py, reading a bucket).

Nothing here holds a value of NYISO's: the example days are made up, and the scores and the record are already public.
"""
import hashlib
import json
from datetime import date, datetime, timedelta, timezone

SCORES, HOTTEST, LEDGER = "load_2026.json", "load_days_2026.json", "ledger.jsonl"  # and examples/YYYY-MM-DD.json
OPERATOR, SIMPLE, GRIDCAST = "ISO as published", "ISO, stronger simple rule", "FINAL MODEL (average of three)"
GROUPS = [  # name in the scores, name in the app
    ("all hours", "All hours"),
    ("other months", "Outside summer"),
    ("June-August", "Summer (June to August)"),
    ("5% of hours forecast highest", "Busiest 5% of hours"),
]
CLOCK_DAYS = {23: "Clocks go forward", 25: "Clocks go back"}  # hours in the day, name in the app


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


def moment(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def clock(at, minutes=True):
    """'9:30 AM', or '9 AM' without the minutes."""
    return f"{at.hour % 12 or 12}{f':{at.minute:02}' if minutes else ''} {at:%p}"


def long_date(day):
    """'Wednesday, July 15, 2026'."""
    day = date.fromisoformat(day)
    return f"{day:%A, %B} {day.day}, {day.year}"


def short_date(day):
    """'Wed, Jul 15'."""
    day = date.fromisoformat(day)
    return f"{day:%a, %b} {day.day}"


# The example days --------------------------------------------------------------------------------------------------------

def _example(day):
    # Real forecasts hold values that may not be shown, so a file that does not call itself made up stops everything.
    if day.get("simulated") is not True or day.get("source") != "Gridcast synthetic demo":
        raise ValueError(f"{day.get('date')} is not marked as made up")
    times = [new_york(moment(row["start"])) for row in day["hours"]]
    names = [clock(at, minutes=False) for at in times]
    hours = [{
        **{key: row[key] for key in ("q05", "q25", "q50", "q75", "q95", "baseline", "outcome")},
        "clock": at.hour,
        # the hour that comes twice when the clocks go back also gets its time zone
        "name": f"{name} {at:%Z}" if names.count(name) > 1 else name,
        "outside": not row["q05"] <= row["outcome"] <= row["q95"],
    } for row, at, name in zip(day["hours"], times, names)]

    middle = [row["q50"] for row in hours]
    peak, low = middle.index(max(middle)), middle.index(min(middle))
    miss, worst = max((abs(row["outcome"] - row["q50"]), -i) for i, row in enumerate(hours))
    inside = sum(not row["outside"] for row in hours)
    landed = f"All {inside}" if inside == len(hours) else f"{inside} of {len(hours)}"
    return {
        "date": day["date"], "name": CLOCK_DAYS.get(len(hours), day["name"]), "title": long_date(day["date"]), "note": day["note"], "peak": peak, "hours": hours,
        "summary": f"Highest: {middle[peak]:,} MW at {hours[peak]['name']}. Lowest: {middle[low]:,} MW at {hours[low]['name']}.",
        "verdict": f"{landed} hours landed in the light band. The forecast was furthest off at {hours[-worst]['name']}, by {miss:,} MW."
                   + (f" {day['outcome_note']}" if day.get("outcome_note") else ""),
    }


def examples(read, names):
    """In the order of their dates, but the two days on which the clocks change come last: they are the odd ones."""
    days = [_example(json.loads(read(name))) for name in sorted(names)]
    return {"days": sorted(days, key=lambda day: len(day["hours"]) in CLOCK_DAYS)}


# The scores of the 2026 test ---------------------------------------------------------------------------------------------

def _side(percent):
    whole = round(abs(percent))
    return f"{whole}% {'better' if percent > 0 else 'worse'}" if whole else "the same"


def _change(gain):
    """In words, how much smaller the misses are. Better or worse only if the whole 95% interval says so."""
    middle, low, high = (100 * x for x in gain)
    if low < 0 < high:
        return {"verdict": "No clear difference", "interval": f"{_side(low)} to {_side(high)}"}
    small, large = sorted(round(abs(x)) for x in (low, high))
    return {"verdict": _side(middle), "interval": f"{small} to {large}% {'better' if middle > 0 else 'worse'}"}


def scores(read):
    saved = json.loads(read(SCORES))
    hottest = json.loads(read(HOTTEST))["9,000 MW or more"]
    operator, simple = saved["against ISO as published"], saved["against ISO, stronger simple rule"]["all hours"]
    groups = [{
        "name": name,
        "operator_mw": round(operator[key][OPERATOR]["mae"]),
        "gridcast_mw": round(operator[key][GRIDCAST]["mae"]),
        **_change(operator[key][GRIDCAST]["mae_gain"]),
    } for key, name in GROUPS]
    year, _, summer, _ = groups
    return {
        "summary": f"On average, Gridcast was off by {year['gridcast_mw']} megawatts and the grid operator's own forecast by {year['operator_mw']}. "
                   f"Overall: {year['verdict'].lower()}. In summer: {summer['verdict'].lower()}.",
        "groups": groups,
        "simple_rule": _change(simple[GRIDCAST]["mae_gain"]),
        "inside_90": round(100 * operator["all hours"][GRIDCAST]["cover_90"]),
        "hottest": {"days": hottest["days"], "inside_90": round(100 * hottest["model"]["cover_90"])},
    }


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


def record(read, now, newest=7):
    lines = entries(read(LEDGER))
    days = {}
    for line in map(json.loads, lines):
        if line["set"] == "main" and line["day"] not in days:  # a day's first line counts
            made = moment(line["made_at"])
            days[line["day"]] = {
                "day": line["day"], "title": short_date(line["day"]),
                "made": f"{new_york(made):%b} {new_york(made).day}, {clock(new_york(made))}",
                "in_time": made < midnight(line["day"]), "checksum": line["forecast_sha256"],
            }
    saved = [days[day] for day in sorted(days)]
    span = (date.fromisoformat(saved[-1]["day"]) - date.fromisoformat(saved[0]["day"])).days + 1 if saved else 0
    tomorrow = (new_york(now).date() + timedelta(days=1)).isoformat()
    return {
        "tomorrow": {"title": long_date(tomorrow), "made": days[tomorrow]["made"] if tomorrow in days else None},
        "days": len(saved),
        "since": long_date(saved[0]["day"]) if saved else None,
        "missed": span - sum(day["in_time"] for day in saved),
        "entries": len(lines),
        "broken": broken(lines),
        "newest": saved[::-1][:newest],
    }
