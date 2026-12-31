"""How far off are the estimates of scripts/local_demand.py? The four checks of docs/local_demand.md, to data/audit/local_demand.json.

    python scripts/local_demand_check.py            needs the files of ``local_demand.py get``

The third also needs shapely, the program pdftocairo and two documents by Con Edison in the same folder: ``dps2022.pdf``, its Demand Response
Annual Report for 2022, and ``net2024.pdf``, its call windows for 2024 with maps of the networks. Without them it is left out. Only counts
and misses are saved, no figure of Con Edison's.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_demand as ld

share = lambda x: x / x.sum()  # noqa: E731


def misses(estimate, measured):
    """Sum of all differences as a share of the total, and the median area's difference, in percent."""
    e, m = np.asarray(estimate, float), np.asarray(measured, float)
    return {"sum": round(100 * float(np.abs(e - m).sum() / m.sum()), 1), "median": round(100 * float(np.median(np.abs(e / m - 1))), 1)}


def plain(lot, areas):
    residents = pd.read_csv(ld.RAW / "modzcta.csv", dtype={"modzcta": str}).drop_duplicates("modzcta").set_index("modzcta").pop_est
    return {"floor area": lot[lot.area.notna()].groupby("area").floor.sum().reindex(areas), "residents": residents.reindex(areas)}


def unseen_months(lot, use):
    """Check 1: fitted to October 2023 to June 2025, compared with July 2025 to June 2026."""
    seen = [p for p in sorted(use.p.unique()) if p not in ld.UNSEEN]
    fitted, meters = ld.weather_part(use, seen, ld.meter_months(seen)), ld.meter_months(ld.UNSEEN)
    whole = use.assign(all=use.homes.fillna(0) + use.business)
    measured = whole[whole.p.isin(ld.UNSEEN)].pivot(index="area", columns="p", values="all").dropna()
    estimate = sum(fitted.loc[who].reindex(measured.index).fillna(0) @ meters.T for who in ("homes", "business"))
    rows = {"estimate": estimate, "year before": whole[whole.p.isin(seen[-12:])].groupby("area")["all"].sum().reindex(measured.index)} | plain(lot, measured.index)
    out = {"areas": len(measured)}
    for name, each in rows.items():
        months = [misses(share(each[p] if each.ndim == 2 else each), share(measured[p])) for p in measured]
        out[name] = {key: round(float(np.mean([m[key] for m in months])), 1) for key in ("sum", "median")}
    return out


def unseen_places(lot, use):
    """Check 2: each area from its buildings alone, then pairs of neighbors measured only together."""
    private, business, homes, year = ld.known_areas(lot, use[use.p.isin(ld.MONTHS)])
    b, h, total = year.business.values, year.homes.values, year.sum(axis=1).values

    def estimate(out):
        keep = ~np.isin(np.arange(len(year)), out)
        return business.values[out] @ ld.rates(business.values[keep], b[keep]), homes.values[out] @ ld.home_rates(homes.values[keep], h[keep])

    alone = np.array([sum(part[0] for part in estimate([i])) for i in range(len(year))])
    middle = private.groupby("area")[["lat", "lon"]].mean().loc[year.index].values * [110.95, 84.3]
    borough, floor = private.groupby("area").borough.agg(lambda v: v.mode()[0]).loc[year.index].values, private.groupby("area").floor.sum().loc[year.index].values
    distance = ((middle[:, None] - middle[None]) ** 2).sum(axis=-1)
    distance[(borough[:, None] != borough[None]) | np.eye(len(year), dtype=bool)] = np.inf
    pairs = sorted({tuple(sorted((i, int(distance[i].argmin())))) for i in range(len(year))})
    split, by_floor, halves, true = [], [], [], []
    for pair in map(list, pairs):
        x, y = estimate(pair)
        split += list(share(x) * b[pair].sum() + (share(y) * h[pair].sum() if y.sum() else 0))
        by_floor += list(share(floor[pair]) * total[pair].sum())
        halves += [total[pair].sum() / 2] * 2
        true += list(total[pair])
    return {"areas": len(year), "from buildings alone": misses(alone, total), "pairs": len(pairs), "pairs split by buildings": misses(split, true),
            "pairs split by floor area": misses(by_floor, true), "pairs split in halves": misses(halves, true)}


def busiest_hour(lot, use, table, shapes, uses):
    """Check 4: each area's part in the state's busiest hour, against the capacity tags that the utility set from that hour."""
    hours, own, out = ld.city("2023-07-01"), table[table.who.isin(["homes", "business"])], {}
    for at, months in ld.BUSIEST.items():
        at = pd.Timestamp(at)
        tag = use[use.p.isin(months)].groupby("area")[["homes_tag", "business_tag"]].mean().sum(axis=1)
        estimate = ld.places(own, shapes, uses, hours.loc[[at]], "area").iloc[0]
        average = use[use.p.isin(ld.MONTHS)].assign(all=lambda x: x.homes.fillna(0) + x.business).groupby("area")["all"].mean()
        both = pd.DataFrame({"tag": tag, "estimate": estimate, "yearly use": average} | plain(lot, tag.index)).dropna()
        both = both[both.tag > 0].apply(share)
        out[f"{at.tz_localize('UTC').tz_convert('America/New_York'):%Y-%m-%d %H}:00"] = {"areas": len(both)} | {name: misses(both[name], both.tag) for name in both if name != "tag"}
    return out


# Check 3: the networks. Con Edison draws them on six maps ---------------------------------------------------------------------

LABELS = {  # page of net2024.pdf: a point inside each network, in the picture's units
    8: {"Riverdale": (250, 320), "Fordham": (235, 460), "West Bronx": (150, 580), "Central Bronx": (240, 620), "Northeast Bronx": (360, 390), "Southeast Bronx": (400, 570), "Co-op City": (460, 425)},
    9: {"Williamsburg": (320, 270), "Ridgewood": (410, 330), "Borough Hall": (200, 420), "Prospect Park": (262, 455), "Crown Heights": (430, 490), "Park Slope": (260, 600), "Bay Ridge": (160, 600),
        "Flatbush": (520, 610), "Flatbush 2": (310, 450), "Ocean Parkway": (300, 640), "Sheepshead Bay": (410, 640), "Brighton Beach": (340, 765)},
    10: {"Washington Heights": (400, 310), "Harlem": (320, 440), "Triboro": (400, 500), "Central Park": (250, 570), "Yorkville": (350, 690), "Lincoln Square": (215, 710), "Lenox Hill": (300, 715)},
    11: {"Hudson": (250, 285), "Columbus Circle": (300, 325), "Plaza": (365, 270), "Hunter": (401, 297), "Roosevelt": (440, 318), "Sutton": (405, 325), "Beekman": (430, 365), "Turtle Bay": (362, 362),
         "Rockefeller Center": (354, 332), "Times Square": (325, 345), "Grand Central": (406, 411), "Greeley Square": (326, 397), "Herald Square": (297, 382), "Empire": (305, 413),
         "Fashion": (286, 432), "Midtown West": (265, 353), "Pennsylvania": (210, 340), "Chelsea": (200, 405), "Sheridan Square": (190, 560), "Greenwich": (262, 544), "Madison Square": (340, 480),
         "Cooper Square": (310, 600), "Canal": (160, 600), "City Hall": (340, 680), "Park Place": (168, 675), "Battery Park City": (135, 684), "Freedom": (153, 703), "Cortlandt": (125, 770),
         "Fulton": (215, 730), "Bowling Green": (165, 775)},
    12: {"Long Island City": (200, 270), "Borden": (134, 355), "Sunnyside": (177, 360), "Jackson Heights": (255, 290), "Flushing": (400, 240), "Rego Park": (440, 370), "Maspeth": (250, 400),
         "Jamaica": (500, 430), "Richmond Hill": (317, 560)},
    13: {"Fox Hills": (530, 430), "Fresh Kills": (270, 270), "Willowbrook": (300, 420), "Wainwright": (380, 460), "Woodrow": (200, 600)}}
CORNERS = {  # Manhattan's maps are placed by street corners and piers, the others by the outline of their borough
    10: [((315, 562), (40.8005, -73.9582)), ((354, 582), (40.7969, -73.9494)), ((223, 727), (40.7681, -73.9819)), ((262, 747), (40.7644, -73.9730))],
    11: [((263, 512), (40.7361, -73.9942)), ((152, 462), (40.7420, -74.0090)), ((395, 585), (40.7270, -73.9735)), ((243, 220), (40.7716, -73.9938)), ((390, 275), (40.7644, -73.9730)),
         ((135, 797), (40.7010, -74.0150)), ((480, 325), (40.7592, -73.9590))]}
EAST, NORTH = 111.32 * np.cos(np.radians(40.72)), 110.95  # kilometers in a degree


def outline(path, matrix):
    """The corners of each closed line in a drawing command."""
    words, i, lines, line, at, command = re.findall(r"[MLCZHV]|-?\d+\.?\d*", path), 0, [], [], (0, 0), None
    put = lambda x, y: line.append((matrix[0] * x + matrix[2] * y + matrix[4], matrix[1] * x + matrix[3] * y + matrix[5]))  # noqa: E731
    while i < len(words):
        if words[i].isalpha():
            command, i = words[i], i + 1
            if command == "Z":
                lines, line = [*lines, line], []
                continue
        if command in "ML":
            if command == "M":
                lines, line, command = [*lines, line], [], "L"
            at, i = (float(words[i]), float(words[i + 1])), i + 2
        elif command in "HV":
            at, i = ((float(words[i]), at[1]) if command == "H" else (at[0], float(words[i]))), i + 1
        else:
            a, b, c = ((float(words[i + k]), float(words[i + k + 1])) for k in (0, 2, 4))
            for t in np.linspace(0.2, 0.8, 4):
                put(*((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * q + 3 * (1 - t) * t * t * r + t**3 * s for p, q, r, s in zip(at, a, b, c)))
            at, i = c, i + 6
        put(*at)
    return [each for each in [*lines, line] if len(each) > 3]


def drawn(page, lines):
    """The shapes on a page: filled ones, or with `lines` also those that are only outlined."""
    from shapely.geometry import Polygon
    svg = subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page), str(ld.RAW / "net2024.pdf"), "-"], check=True, stdout=subprocess.PIPE).stdout.decode()
    svg, out = svg if lines else re.sub(r"<defs>.*?</defs>", "", svg, flags=re.S), []
    for text in re.findall(r"<path ([^>]*)/>", svg):
        mark = dict(re.findall(r'([\w-]+)="([^"]*)"', text))
        if mark.get("fill", "none") == "none" and not lines:
            continue
        matrix = list(map(float, re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", mark["transform"]))) if "transform" in mark else [1, 0, 0, 1, 0, 0]
        for corners in outline(mark["d"], matrix):
            shape = Polygon(corners).buffer(0)
            box = shape.minimum_rotated_rectangle.area if not shape.is_empty else 0
            frame = isinstance(shape, Polygon) and box and shape.area / box > 0.985 and len(shape.exterior.coords) <= 6
            if not shape.is_empty and shape.area >= 40 and shape.bounds[1] >= 120 and not frame:
                out.append(shape)
    return out


def networks(lot):
    """The network of each lot, from the maps. Lots more than 80 meters from any get none."""
    import shapely
    from scipy.optimize import minimize
    from shapely.affinity import affine_transform
    from shapely.geometry import Point, shape
    from shapely.ops import unary_union
    ground = {int(f["properties"]["boro_cd"]): affine_transform(shape(f["geometry"]), [EAST, 0, 0, NORTH, 73.95 * EAST, -40.72 * NORTH]).simplify(0.03).buffer(0)
              for f in json.loads((ld.RAW / "districts.geojson").read_text())["features"]}
    placed = {}
    for page, labels in LABELS.items():
        filled, every, got = drawn(page, False), drawn(page, True), {}
        for name, (x, y) in labels.items():
            point = Point(x * 0.9, y * 0.9)
            if around := [s for s in filled if s.contains(point)] or [s for s in every if s.contains(point) and s.area < 30000]:
                got[name] = min(around, key=lambda s: s.area)
        if page in CORNERS:
            there = np.array([((lon + 73.95) * EAST, (lat - 40.72) * NORTH) for _, (lat, lon) in CORNERS[page]])
            m = np.linalg.lstsq(np.array([[x * 0.9, y * 0.9, 1] for (x, y), _ in CORNERS[page]]), there, rcond=None)[0]
            matrix = [m[0, 0], m[1, 0], m[0, 1], m[1, 1], m[2, 0], m[2, 1]]
        else:
            here = {8: lambda d: d // 100 == 2, 9: lambda d: d // 100 == 3 and d != 305, 12: lambda d: d == 305 or (d // 100 == 4 and d not in (414, 483, 484)), 13: lambda d: d // 100 == 5}[page]
            whole, target = unary_union([s.buffer(1) for s in got.values()]).simplify(1), unary_union([s for d, s in ground.items() if here(d)]).simplify(0.05)
            a, b = whole.bounds, target.bounds
            wide, high = (b[2] - b[0]) / (a[2] - a[0]), (b[3] - b[1]) / (a[3] - a[1])
            start, step = np.array([wide, 0, 0, -high, b[0] - wide * a[0], b[3] + high * a[1]]), np.array([0.02, 0.02, 0.02, 0.02, 3, 3])
            matrix = list(start + step * minimize(lambda v: affine_transform(whole, list(start + v * step)).symmetric_difference(target).area / target.area, np.zeros(6), method="Nelder-Mead",
                                                  options={"maxfev": 350, "xatol": 1e-3, "fatol": 1e-4, "initial_simplex": np.vstack([np.zeros(6), np.eye(6) * 0.5])}).x)
        placed |= {name: affine_transform(s, matrix) for name, s in got.items()}
    known, names, out = lot.lat.notna(), list(placed), pd.Series("", index=lot.index)
    points = shapely.points((lot.lon[known] + 73.95) * EAST, (lot.lat[known] - 40.72) * NORTH)
    i, j = shapely.STRtree(list(placed.values())).query_nearest(points, max_distance=0.08, all_matches=False)
    out[lot.index[known][i]] = [names[k].removesuffix(" 2").upper() for k in j]
    return out


def published():
    """When each network's four busiest hours begin in summer, by the lists of 2022 and 2024, and the peak expected for 2022, in MW."""
    text = lambda name: subprocess.run(["pdftotext", "-layout", str(ld.RAW / name), "-"], check=True, stdout=subprocess.PIPE).stdout.decode()  # noqa: E731
    hour = lambda number, half: int(number) % 12 + 12 * (half == "PM")  # noqa: E731
    old, new = {}, {}
    for line in text("dps2022.pdf").split("Appendix B")[-1].splitlines():
        if m := re.match(r"\s*(.+?)\s{2,}(\d+) (AM|PM)\s*[-–]\s*\d+ (?:AM|PM)\s+[\d.]+\s+[\d.]+\s+\d+%\s+(\d+)\s+\d+%", line):
            old[m[1].strip().upper()] = hour(m[2], m[3]), float(m[4])
    for line in text("net2024.pdf").split("Table 2:")[1].splitlines():
        if m := re.match(r"\s*(?:Bronx|Brooklyn|Manhattan|Queens|Staten Island)\s+(.+?)\s{2,}(\d+):00 (AM|PM)", line):
            new[m[1].strip().upper()] = hour(m[2], m[3])
    return pd.DataFrame({"2022": {k: v[0] for k, v in old.items()}, "2024": new, "peak": {k: v[1] for k, v in old.items()}})


def peak_hours(table, shapes, uses, hours):
    """Check 3, on the ten warmest workdays of each summer."""
    warm = hours[(hours.kind == 0) & hours.month.between(6, 9)]
    days = warm.drop_duplicates("day").sort_values("cool", ascending=False).groupby(lambda i: i.year).head(10).day
    warm = warm[warm.day.isin(days)]
    curve = ld.places(table, shapes, uses, warm, "network").groupby(warm.hour).mean().drop(columns="")
    whole = warm.groupby("hour").mw.mean().idxmax()
    found = published().join(pd.DataFrame({"hour": curve.idxmax(), "mw": curve.max(), "noon": curve.loc[11:14].mean() / curve.loc[19:22].mean()}), how="inner")
    out = {"days": len(days), "the city's busiest hour": int(whole)}
    for year in ("2022", "2024"):
        rows = found.dropna(subset=[year])
        out[year] = {"networks": len(rows), "estimate in the window": int(rows.hour.between(rows[year], rows[year] + 3).sum()), "city's hour in the window": int((rows[year].le(whole) & rows[year].ge(whole - 3)).sum()),
                     "rank correlation of window and noon over evening": round(float(rows[year].corr(rows.noon, method="spearman")), 2),
                     "mean estimated hour by window": {f"{int(k)}": round(float(v), 1) for k, v in rows.groupby(year).hour.mean().items()}}
    rows = found.dropna(subset=["peak"])
    return out | {"peak in MW, median difference": round(100 * float(np.median(np.abs(share(rows.mw) / share(rows.peak) - 1))), 1)}


def main():
    lot, use = ld.lots(), ld.registry()
    out = {"note": "How far off the estimates of docs/local_demand.md are. 'sum': all differences added, as a percentage of the total. 'median': the median area's difference in percent.",
           "1 unseen months": unseen_months(lot, use), "2 unseen places": unseen_places(lot, use)}
    if (ld.RAW / "net2024.pdf").exists():
        table, uses, shapes, _, hours = ld.everything(lot.assign(network=networks(lot)))
        out["3 busiest hours of networks"] = peak_hours(table, shapes, uses, hours)
    table, uses, shapes, shown, _ = ld.everything(lot)
    out["4 the state's busiest hour"] = busiest_hour(lot, use, table, shapes, uses)
    out["part of the models' ups and downs in the city's total"] = shown
    ld.AUDIT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
