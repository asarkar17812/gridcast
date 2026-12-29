"""How it works: for each month of 2026 a real normal, hot, stormy and snowy day, as far as it had one, with Gridcast's own forecast for it,
what the city used, and how far off the three forecasts were.

kinds.pick chooses the days by a rule that looks at no forecast and no miss. Up to November the forecasts were made afterward, in December
2026: see service.of_2026. December has the practice days before the 2027 test: they were saved in advance and have no score.
"""
import json
from datetime import date

import kinds
import record
import service
from service import WHO, about, clock, long_date, midnight, moment, new_york, sun

YEAR = record.YEARS[0]
SHOWN = kinds.SHOWN
SHOULD = 22  # of a day's 24 hours, the ones that a band of 90% should hold
NAMES = {"simple_rule": "the simple rule", "operator": "the grid operator"}
HOURS = [clock(new_york(midnight("2026-01-01")).replace(hour=hour), minutes=False).replace("12 PM", "noon").replace("12 AM", "midnight") for hour in range(24)]


def closest(score):
    """In words, whether one of the others was closer than Gridcast on this day. By the whole numbers that stand beside it."""
    own, others = score["gridcast"], ("simple_rule", "operator")
    closer, even = ([NAMES[who] for who in others if test(score[who])] for test in (lambda miss: miss < own, lambda miss: miss == own))
    if closer:
        return f"On this day, {' and '.join(closer)} {'were' if len(closer) > 1 else 'was'} closer than Gridcast."
    if len(even) == 2:
        return "On this day, all three were equally close."
    return f"On this day, Gridcast and {even[0]} were equally close." if even else "On this day, Gridcast was the closest of the three."


def _guess(seen):
    """The drawing's weather for a day without hourly reports."""
    return ["snow" if seen["snow"] else "clouds" if seen["precip"] and seen["precip"] >= 0.1 else "clear"] * 24


def _landed(levels, used):
    """What a look back at the day shows: how many hours landed in the band, and the biggest miss."""
    inside = sum(low <= real <= high for (low, _, high), real in zip(levels, used))
    miss, worst = max((abs(real - middle), -hour) for hour, ((_, middle, _), real) in enumerate(zip(levels, used)))
    held = "all 24 hours" if inside == 24 else f"{inside} of 24 hours, and the other {'one is' if inside == 23 else f'{24 - inside} are'} circled"
    return f"The yellow band held {held}. It aims for about {SHOULD}. The biggest miss was {about(miss)} MW, at {HOURS[-worst]}.", -worst


def _day(name, kind, seen, levels, sky, score, saved, hottest, official):
    middle = [hour[1] for hour in levels]
    peak = middle.index(max(middle))
    verdict, worst = _landed(levels, seen["used"])
    sunrise, sunset = sun(name)
    return {
        "kind": kind, "date": name, "title": long_date(name), "sunrise": sunrise.hour, "sunset": sunset.hour,
        "levels": levels, "used": seen["used"], "sky": sky, "peak": peak, "worst": worst, **{key: hottest[of] if middle[peak] >= service.BUSY else None for key, of in (("busy", "inside_90"), ("busy_days", "days"))},
        "note": f"{record.weather(seen)}. The forecast had the busiest hour at {HOURS[peak]}, with about {about(middle[peak])} megawatts (MW).",
        "verdict": verdict,
        "made": saved[1] if saved else "This forecast was made in December 2026, after the day was over, with only what was public by 10 AM the day before. "
                                     "One thing was different: past electricity use came from the grid operator's final figures.",
        "saved": saved and saved[0],
        "score": score, "words": score and (f"This was a practice day for the 2027 test{', forecast by the model that is now the backup' if official else ''}, so its score counts for nothing." if saved else closest(score)),
    }


def _made(day, line, public, official):
    """When a practice day's forecast was saved, by itself and in a sentence that says whether it was also published in time, and by which
    model it was made if another one makes the forecasts now."""
    saved, shown = (new_york(moment(at)) for at in (line["made_at"], public["published_at"]))
    late = f", and published late, on {shown:%B} {shown.day}" if moment(public["published_at"]) >= midnight(day) else ""
    return f"{saved:%B} {saved.day}", f"This forecast was practice for the 2027 test{', by the model that is now the backup' if official else ''}. It was saved on {saved:%B} {saved.day}, before the day began{late}."


def _practice(read):
    """The days of December that are over, as kinds.follow saw them, and the forecasts that were saved for them."""
    seen, public, first = json.loads(read(service.DAYS) or b"{}"), json.loads(read(service.PUBLIC) or b"{}"), record.saved_lines(read)
    days = {day: each for day, each in seen.items() if day[:4] == str(YEAR) and day in public and day in first}
    return days, {day: public[day]["hours"] for day in days}, {day: _made(day, first[day], public[day], service.begun(read)) for day in days}


def real(read):
    past, levels = json.loads(read(service.PAST)), {day["day"]: [hour["mw"] for hour in day["hours"]] for day in service.of_2026(read, service.CURVES)["days"]}
    lines, hottest, official = record.tested(read), service._hottest(read), service.begun(read)
    scores = {day: {who: round(line["miss"][who]) for who in WHO} for day, line in lines.items()}
    scores |= {day: {who: round(miss[who]) for who in WHO} for day, miss in record.practiced(read).items()}
    recent, saved, made = _practice(read)
    picked, days = past["picked"] | kinds.pick(recent), past["days"] | recent
    months = [{"name": f"{date(YEAR, month, 1):%B}", "days": [
        _day(day, kind, days[day], (saved | levels)[day], past["sky"].get(day) or _guess(days[day]), scores.get(day), made.get(day), hottest, official)
        for kind, day in picked.get(str(month), {}).items()]} for month in range(1, 13)]
    alike = {kind: record.average([lines[day] for day, seen in past["days"].items() if kinds.shows(kind, seen)]) for kind in SHOWN}
    return {"year": YEAR, "official": official, "limit": service.REPLAY if official else None, "months": months, "kinds": alike,
            "most": max(day["score"][who] for month in months for day in month["days"] if day["score"] for who in WHO)}
