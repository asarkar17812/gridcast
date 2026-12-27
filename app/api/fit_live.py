"""Fits the live estimate of service.py to 2023 to 2025 and tests it on 2026, on public data.

    python app/api/fit_live.py folder      needs numpy; keeps the city's use and temperatures in that folder (under 2 MB)

It prints the numbers that service.py holds. The temperatures are those that were measured, not forecast, so the live page
does a little worse than this.
"""
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy

import city
import service

YEARS = range(2023, 2027)


def kept(file, make):
    if not file.exists():
        file.write_text(json.dumps(make()))
        time.sleep(5)  # these services are shared
    return json.loads(file.read_text())


def history(folder):
    use, degrees = {}, {}
    for year in YEARS:
        for half in ("Jan_Jun", "Jul_Dec"):
            use |= kept(folder / f"use_{year}_{half}.json", lambda: city.used(city.get(city.USE.format(f"{year}_{half}"))[0]))
        days = f"year1={year}&month1=1&day1=1", f"year2={year + 1}&month2=1&day2=1"
        degrees |= kept(folder / f"degrees_{year}.json", lambda: city.measured(city.get(city.MEASURED.format(*days))[0]))
    return ({service.moment(f"{hour}:00Z"): value for hour, value in hours.items()} for hours in (use, degrees))


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    use, degrees = history(folder)
    parts = {}  # what the weather could add, in the three parts of service.warmth
    for at in use:
        try:
            now = service.felt(degrees, at)
        except LookupError:
            continue
        parts[at] = numpy.array([max(0, now - 60), max(0, now - 72), max(0, 50 - now)])

    rows = []
    for at in sorted(parts):
        weeks = [at - timedelta(weeks=w) for w in range(1, service.WEEKS + 1)]
        if all(then in parts for then in weeks):
            rows.append((at, use[at] - numpy.mean([use[then] for then in weeks]), parts[at] - numpy.mean([parts[then] for then in weeks], axis=0)))
    first = datetime(2026, 1, 1, 5, tzinfo=timezone.utc)
    fit, test = [row for row in rows if row[0] < first], [row for row in rows if row[0] >= first]
    warmth, *_ = numpy.linalg.lstsq(numpy.array([row[2] for row in fit]), numpy.array([row[1] for row in fit]), rcond=None)
    print("WARMTH", dict(zip(service.WARMTH, warmth.round(1).tolist())))

    def misses(rows):
        """Of the estimate as service.py makes it, in megawatts and as a share of it."""
        guess = numpy.array([service.estimate(use, degrees, at) for at, *_ in rows])
        miss = numpy.array([use[at] for at, *_ in rows]) - guess
        return miss, miss / guess, numpy.array([service.new_york(at).month in (6, 7, 8) for at, *_ in rows])

    share = misses(fit)[1]
    print("BANDS", {name: round(float(numpy.quantile(abs(share), part)), 3) for name, part in (("half", 0.5), ("most", 0.9))})
    miss, share, summer = misses(test)
    print("TESTED", {"miss": round(float(abs(miss).mean())), "inside": int(100 * (abs(share) <= service.BANDS["most"]).mean())},
          f"on {len(test):,} hours of 2026, {abs(share).mean():.1%} of the estimate")
    print(f"In summer: misses of {abs(miss[summer]).mean():.0f}, {(abs(share[summer]) <= service.BANDS['most']).mean():.1%} inside")
    plain = numpy.array([row[1] for row in test])
    print(f"Without the weather: misses of {abs(plain).mean():.0f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
