"""How much electricity does each community district use, and when? For the local map and docs/local_demand.md.

    python scripts/local_demand.py get      downloads what is public (about 200 MB, 5 minutes) to data/research/local_demand
    python scripts/local_demand.py fit      makes app/api/areas.json and app/api/local_usual.json, which the app reads

The checks are in local_demand_check.py. Nothing here reads a file of NYISO's: what the city used comes from the U.S. Energy Information Administration.
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy.optimize import nnls

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/research/local_demand"
MADE = ROOT / "app/api"
AUDIT = ROOT / "data/audit/local_demand.json"



def months(first, last):
    return [p for p in range(first, last + 1) if 1 <= p % 100 <= 12]


MONTHS = months(202407, 202606)  # the fit that the app uses: the newest two years, as the meters were read
FIRST, UNSEEN = 202310, months(202507, 202606)  # check 1. Before October 2023 the registry's months are noisy
COOL, HEAT = 62, 55  # degrees Fahrenheit, a day's average. Chosen for the city's total use by month
LOSS = 0.045  # lost between the edge of the city and the meters, so that measured use and the city's total agree
DISTRICTS = [100 * borough + n for borough, last in ((1, 12), (2, 12), (3, 18), (4, 14), (5, 3)) for n in range(1, last + 1)]
BUSIEST = {"2023-09-06 21:00": months(202405, 202504), "2024-07-08 21:00": months(202505, 202604), "2025-06-24 22:00": months(202605, 202606)}  # the state's, in UTC, and the months of the tags set from it
ROCKAWAYS = 414  # another utility's, and not in the city's total
MONTH = 30.4375  # days

# Downloads ----------------------------------------------------------------------------------------------------------------

STATE, CITY = "https://data.ny.gov/resource/", "https://data.cityofnewyork.us/resource/"
COUNTIES = ("0050", "0470", "0610", "0810", "0850")
MODELS = "https://oedi-data-lake.s3.amazonaws.com/"
STOCK = "nrel-pds-building-stock/end-use-load-profiles-for-us-building-stock/"
LOTS = ("bbl,borocode,cd,zipcode,bldgclass,ownertype,ownername,bldgarea,comarea,resarea,officearea,retailarea,garagearea,strgearea,factryarea,otherarea,"
        "unitsres,numfloors,latitude,longitude")
REPORTS = ("report_year,property_id,parent_property_id,nyc_borough_block_and_lot,primary_property_type_self,electricity_use_grid_purchase_1,property_gfa_calculated")
TABLES = {  # file: address, columns, which rows
    "uer.csv": (STATE + "g2x3-izm4", "year,month,zip_code,zip_city,data_field_display_name,value,number_of_accounts",
                "utility_display_name like '%Consolidated Edison%' and data_field_display_name in ('Residential Consumption (R)','Non-Residential Consumption (C+I)',"
                "'ICAP Capacity Tag (R)','ICAP Capacity Tag (C+I)') and upper(unit) in ('MWH','MW')"),
    "pluto.csv": (CITY + "64uk-42ks", LOTS, "bbl is not null"),
    "ll84.csv": (CITY + "5zyy-y8am", REPORTS, "report_year in ('2024','2025')"),
    "nycha.csv": (CITY + "jr24-e7cr", "tds,revenue_month,sum(consumption_kwh) as kwh", "tds is not null"),
    "nycha_book.csv": (CITY + "evjd-dqpz", "tds_,borough,community_distirct", "tds_ is not null"),
    "modzcta.csv": (CITY + "pri4-ifjk", "modzcta,zcta,pop_est", "modzcta is not null"),
}


def fetch(address):
    """A server that is asked too often, as Iowa State's is at the second request, is asked again after a pause."""
    for pause in (15, 60, None):
        try:
            with urllib.request.urlopen(address, timeout=300) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if pause is None or error.code not in (429, 503):
                raise
        time.sleep(pause)


def table(address, columns, rows, step=50000):
    """All rows of an open-data table, in parts."""
    group = "&$group=tds,revenue_month&$order=tds,revenue_month" if "sum(" in columns else "&$order=:id"  # an order without ties, or parts could overlap
    parts = []
    while not parts or len(parts[-1]) == step:
        query = urllib.parse.quote(f"$select={columns}&$where={rows}{group}&$limit={step}&$offset={step * len(parts)}", safe="=&$,()':")
        parts.append(pd.read_csv(io.BytesIO(fetch(f"{address}.csv?{query}")), dtype=str))
    return pd.concat(parts)


def use_of(column):
    """The end use a column of the building models belongs to, or None."""
    name = column.lower()
    if "electricity" not in name or "energy_consumption" not in name or any(word in name for word in ("total", "intensity", "generator", "pv", "savings", "purchased", "net.")):
        return None
    if any(word in name for word in ("cool", "heat_rejection", "ceiling_fan")):
        return "cool"
    if any(word in name for word in ("heating", "heat_recovery", "supplement")) and "water" not in name and "hot" not in name:
        return "heat"
    return "base"


def building(name):
    """One type of building in one county, by the hour of 2018 (Eastern Standard Time)."""
    body = fetch(MODELS + urllib.parse.quote(name))
    columns = next(csv.reader([body.split(b"\n", 1)[0].decode()]))
    uses = {column: use for column in columns if (use := use_of(column))}
    stamp = "timestamp" if "timestamp" in columns else "time"
    data = pd.read_csv(io.BytesIO(body), usecols=[stamp, *uses])
    hour = (pd.to_datetime(data[stamp]) - pd.Timedelta(minutes=15)).dt.floor("h")
    found = pd.DataFrame({use: data[[c for c in uses if uses[c] == use]].sum(axis=1).groupby(hour).sum() for use in ("base", "cool", "heat")})
    return found.assign(src=name.rsplit("/", 1)[1][:-4]).rename_axis("t").reset_index()


def get():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, what in TABLES.items():
        table(*what).to_csv(RAW / name, index=False)
        print(name)
    halves = [f"{year}_{half}" for year in (2023, 2024, 2025, 2026) for half in ("Jan_Jun", "Jul_Dec")][1:7]
    region = []
    for half in halves:
        data = pd.read_csv(io.BytesIO(fetch(f"https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_SUBREGION_{half}.csv")), low_memory=False)
        region.append(data[data["Sub-Region"] == "ZONJ"])
    pd.concat(region).to_csv(RAW / "zonj.csv", index=False)
    for name, first, last in (("weather.csv", "2023-06-01", "2026-07-02"), ("weather_2018.csv", "2017-12-30", "2019-01-02")):
        dates = "&".join(f"year{i}={d[:4]}&month{i}={int(d[5:7])}&day{i}={int(d[8:])}" for i, d in ((1, first), (2, last)))
        (RAW / name).write_bytes(fetch(f"https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=NYC&data=tmpf&{dates}&tz=Etc/UTC"
                                       "&format=onlycomma&latlon=no&missing=empty&report_type=3"))
    names = []
    for county in COUNTIES:
        for part in (f"2025/comstock_amy2018_release_3/timeseries_aggregates/by_county/upgrade=0/county=G360{county}/",
                     f"2021/resstock_amy2018_release_1/timeseries_aggregates/by_county/state=NY/g360{county}-"):
            listed = fetch(f"{MODELS}?list-type=2&max-keys=1000&prefix={urllib.parse.quote(STOCK + part)}").decode()
            names += [key for key in re.findall(r"<Key>(.*?)</Key>", listed) if ".csv" in key and "mobile" not in key]
    with ThreadPoolExecutor(8) as pool:
        pd.concat(pool.map(building, names)).to_csv(RAW / "stock.csv", index=False)
    (RAW / "districts.geojson").write_bytes(fetch(CITY + "5crt-au7u.geojson?$limit=100"))


# The city by the hour ---------------------------------------------------------------------------------------------------

def temperatures(name):
    data = pd.read_csv(RAW / name, parse_dates=["valid"]).dropna()
    return data.groupby(data.valid.dt.floor("h")).tmpf.mean().resample("h").mean().interpolate(limit=6)


def clock(utc):
    """New York's day, hour, month and kind of day for each hour in UTC."""
    here = utc.tz_localize("UTC").tz_convert("America/New_York")
    out = pd.DataFrame({"day": here.tz_localize(None).normalize(), "hour": here.hour, "month": here.month}, index=utc)
    closed = out.day.isin(USFederalHolidayCalendar().holidays("2017-12-01", "2027-12-31")) | (here.dayofweek == 6)
    out["kind"] = np.where(closed, 2, np.where(here.dayofweek == 5, 1, 0))
    return out


def daily_mean(name):
    warm = temperatures(name)
    return warm.groupby(clock(warm.index).day.values).mean()


def city(first="2024-07-01", last="2026-07-01"):
    """What the city used in each hour, in MW, and the degree-days of its day."""
    data = pd.read_csv(RAW / "zonj.csv")
    data.index = pd.to_datetime(data["UTC Time at End of Hour"], format="%m/%d/%Y %I:%M:%S %p") - pd.Timedelta(hours=1)
    out = clock(data.index.sort_values())
    out["mw"] = data["Demand (MW)"].astype(float).sort_index()
    mean = daily_mean("weather.csv")
    out["cool"], out["heat"] = out.day.map((mean - COOL).clip(lower=0)), out.day.map((HEAT - mean).clip(lower=0))
    return out[(out.day >= first) & (out.day < last)].dropna()


def meter_months(which):
    """Days, cooling and heating degree-days behind each month of the registry. Meters are read all through a month, and each reading covers
    about 30 days, so the days of the month before count more and more, and those of the month less and less."""
    mean, rows = daily_mean("weather.csv"), {}
    cool, heat = (mean - COOL).clip(lower=0), (HEAT - mean).clip(lower=0)
    for month in which:
        begins = pd.Timestamp(month // 100, month % 100, 1)
        days = pd.date_range(begins - pd.Timedelta(days=30), begins + pd.offsets.MonthEnd(1))
        weight = np.minimum(np.arange(1, len(days) + 1), np.arange(len(days), 0, -1)).clip(max=30)
        weight = weight * MONTH / weight.sum()
        rows[month] = MONTH, np.nansum(weight * cool.reindex(days)), np.nansum(weight * heat.reindex(days))
    return pd.DataFrame(rows, index=["base", "cool", "heat"]).T


# Measured use by ZIP code area ------------------------------------------------------------------------------------------------

BUILDINGS = {  # ZIP codes of single buildings, and the one around them
    "10041": "10004", "10045": "10038", "10080": "10038", "10055": "10022", "10104": "10019", "10105": "10019", "10106": "10019", "10107": "10019",
    "10118": "10001", "10120": "10001", "10121": "10001", "10122": "10001", "10123": "10001", "10151": "10022", "10155": "10022", "10158": "10016",
    "10175": "10036", "10176": "10036", "10178": "10016", "10281": "10280", "10285": "10280", "10313": "10314", "11241": "11201", "11242": "11201",
    "11243": "11217", "11249": "11211", "11251": "11205", "11252": "11209", "11437": "11434", "11439": "11432"}


def zip_areas():
    """Each ZIP code's area, as the city's health department joins them."""
    rows = pd.read_csv(RAW / "modzcta.csv", dtype=str)
    area = {code.strip(): row.modzcta for row in rows.itertuples() for code in str(row.zcta).split(",") if row.modzcta != "99999"}
    return area | {code: area.get(around, around) for code, around in BUILDINGS.items()}


def registry():
    """MWh by ZIP code area and month, for homes and for businesses, with each one's part in the state's busiest hour (`tag`, MW)."""
    data = pd.read_csv(RAW / "uer.csv", dtype={"zip_code": str})
    names = {"Residential Consumption (R)": "homes", "Non-Residential Consumption (C+I)": "business", "ICAP Capacity Tag (R)": "homes_tag", "ICAP Capacity Tag (C+I)": "business_tag"}
    data = data[data.data_field_display_name.isin(names)].assign(p=data.year.astype(int) * 100 + data.month.astype(int), what=data.data_field_display_name.map(names))
    data = data.drop_duplicates(["p", "zip_code", "what"]).pivot(index=["zip_code", "p"], columns="what", values="value").astype(float).replace(-999, np.nan).reset_index()
    data = data[(data.p >= FIRST) & (data.zip_code.between("10000", "10499") | data.zip_code.between("11004", "11697")) & (data.zip_code != "11693")]  # the last is Broad Channel
    # Some business months are wrong meter readings: a use that the area's highest hour can't hold, or far too little for it
    tag = data.groupby("zip_code").business_tag.transform("median")
    factor = data.business / (tag * 730)
    factor = factor.where(factor.between(0.2, 0.9))
    data["repaired"] = data.business.notna() & factor.isna()
    data["business"] = (factor * tag * 730).fillna(tag * 730 * data.p.map(factor.groupby(data.p).median()))
    data["area"] = data.zip_code.map(zip_areas())
    return data.groupby(["area", "p"])[["homes", "business", "homes_tag", "business_tag"]].sum(min_count=1).join(data.groupby(["area", "p"]).repaired.sum()).reset_index()


def weather_part(use, which, meters):
    """For each area, homes and businesses apart: MWh on a day without cooling or heating, and for each degree-day. Odd months are left out."""
    out = {}
    for who in ("homes", "business"):
        for area, row in use[use.p.isin(which)].pivot(index="area", columns="p", values=who).iterrows():
            row = row[row > 0]
            if len(row) < 6:
                continue
            y, x, good = row.values, meters.loc[row.index].values, np.ones(len(row), bool)
            for _ in range(3):
                fit, _ = nnls(x[good], y[good])
                miss = np.abs(y - x @ fit) / np.median(y)
                good = miss < max(0.25, 3.5 * np.median(miss))
            out[who, area] = fit
    return pd.DataFrame(out, index=["base", "cool", "heat"]).T


# Buildings ------------------------------------------------------------------------------------------------------------------

GOVERNMENT = (r"^NYC |^NEW YORK CITY|CITY OF NEW YORK|DEPARTMENT OF|^DEPT |HOUSING AUTHORITY|TRANSIT AUTH|METROPOLITAN TRANSP|PORT AUTHORITY|DORMITORY AUTH|"
              "HEALTH AND HOSPITALS|HEALTH & HOSPITALS|NEW YORK CONVENTION|STATE OF NEW YORK|STATE OF NY|NEW YORK STATE|FIRE DEPARTMENT|QUEENS COLLEGE|BROOKLYN COLLEGE|"
              "BRONX COMMUNITY COLLEGE|BATTERY PARK CITY AUTH|TRIBOROUGH BRIDGE|CITY UNIVERSITY|COUNTY COURTS|SCHOOL CONSTRUCTION|LONG ISLAND RAIL|UNITED NATIONS|GOVERNORS ISLAND")
LET = ("HOUSING DEVELOPMENT|HOUSING PRESERVATION|PACT PRESERVATION|EDUCATIONAL CONSTRUCTION|SMALL BUSINESS SERVICES|ECONOMIC DEVELOPMENT|URBAN DEVELOPMENT|BATTERY PARK CITY|"
       "TRUSTEES OF COLUMBIA|OF THE ARMY|VETERAN")  # public owners whose tenants, or they themselves, are ordinary customers and so in the registry
SPACE = ["office", "shops", "industry", "hotel", "health", "school", "other"]
REPORTED = {  # what owners report to the city, as one of the kinds of use here
    "Office": "office", "Financial Office": "office", "Mixed Use Property": "office", "Courthouse": "office", "Medical Office": "health",
    "Hospital (General Medical & Surgical)": "health", "Laboratory": "health", "Residential Care Facility": "health", "K-12 School": "school",
    "College/University": "school", "Hotel": "hotel", "Residence Hall/Dormitory": "shared", "Senior Living Community": "shared", "Multifamily Housing": "shared",
    "Retail Store": "shops", "Supermarket/Grocery Store": "shops", "Strip Mall": "shops", "Enclosed Mall": "shops", "Data Center": "steady",
    "Wastewater Treatment Plant": "steady", "Other - Technology/Science": "steady", "Non-Refrigerated Warehouse": "industry", "Distribution Center": "industry",
    "Manufacturing/Industrial Plant": "industry", "Self-Storage Facility": "industry"}
TYPICAL = {"reported": 1.0, "office": 11.8, "shops": 16.0, "industry": 7.0, "hotel": 13.0, "health": 20.0, "school": 8.0, "other": 10.0, "shared": 3.0}  # kWh a square foot and year, about what owners report
TRUST = 10  # how hard the fit is held near TYPICAL


def lots():
    """One row per tax lot: where it is, whose it is, its floor area by use in thousands of square feet, and what its owner reported."""
    data = pd.read_csv(RAW / "pluto.csv", low_memory=False)
    size, letter = (lambda name: data[name].fillna(0) / 1e3), data.bldgclass.fillna("Z").str[0]
    own = letter.isin(list("HIW"))  # hotels, health and schools have no areas of their own in the city's table
    out = pd.DataFrame({
        "bbl": data.bbl, "area": data.zipcode.fillna(0).astype(int).astype(str).map(zip_areas()), "district": data.cd.fillna(0).astype(int), "borough": data.borocode,
        "lat": data.latitude, "lon": data.longitude, "floor": size("bldgarea"), "flats": data.unitsres.fillna(0),
        "office": size("officearea").where(~own, 0), "shops": size("retailarea").where(~own, 0), "industry": (size("strgearea") + size("factryarea")).where(~own, 0),
        "hotel": (size("bldgarea") - size("officearea") - size("retailarea")).where(letter == "H", 0), "health": size("comarea").where(letter == "I", 0),
        "school": size("comarea").where(letter == "W", 0), "other": size("otherarea").where(~own, 0) + size("garagearea").where(~own, 0),
        "lift": size("resarea").where((letter == "D") | ((letter == "R") & (data.numfloors >= 6)), 0),
        "small": data.unitsres.fillna(0).where(letter.isin(list("AB")), 0), "walkup": data.unitsres.fillna(0).where(letter.isin(list("CS")), 0)})
    owner = data.ownername.fillna("").str.upper()
    out["public_homes"] = owner.str.contains("HOUSING AUTHORITY")
    out["public"] = owner.str.contains(GOVERNMENT, regex=True) & data.ownertype.isin(["C", "O", "M", "X"]) & ~out.public_homes & ~owner.str.contains(LET, regex=True)
    out = out.merge(reports(), on="bbl", how="left")
    # The towers of Brookfield Place: the registry withholds them as too few customers and gives them no tag either, so their owners' reports count
    out.loc[(out.area == "10280") & out.what.isin(["Office", "Financial Office"]), "public"] = True
    return out


def reports():
    """Electricity by lot from the buildings' own reports, in MWh. Those far from others of their kind are left out."""
    data = pd.read_csv(RAW / "ll84.csv", dtype=str)
    data["lots"] = data.nyc_borough_block_and_lot.fillna("").str.findall(r"\d{10}")
    data["mwh"], data["feet"] = (pd.to_numeric(data[name], errors="coerce") / 1e3 for name in ("electricity_use_grid_purchase_1", "property_gfa_calculated"))
    data["what"], data["rate"] = data.primary_property_type_self, data.mwh / data.feet
    data = data[(data.mwh > 0) & (data.feet > 0) & (data.lots.str.len() > 0)]
    usual = data.groupby("what").rate.transform("median")
    data = data[(data.rate > usual / 12) & ((data.rate < usual * 8) | (data.rate < 60))]
    one = data.groupby("property_id").agg(mwh=("mwh", "median"), lots=("lots", "first"), what=("what", "first"), parent=("parent_property_id", "first")).reset_index()
    one = one[~one.parent.isin(one.property_id) | (one.parent == one.property_id)]  # a campus reports as a whole, and its buildings once more
    one["on"], one["mwh"] = one.lots.str.join(" "), one.mwh / one.lots.str.len()
    one = one.sort_values(["on", "mwh"])
    one = one[~(one.groupby("on").mwh.pct_change() < 0.05)].explode("lots")  # the same buildings entered twice, in some years by different people
    return one.assign(bbl=one.lots.astype("int64")).groupby("bbl").agg(reported=("mwh", "sum"), what=("what", "first")).reset_index()


def spaces(lot):
    """What each lot brings to the estimate of business use: its report, or else its floor area. Flats' reports say too little of who pays."""
    counts = lot.reported.notna() & (lot.what != "Multifamily Housing")
    out = lot[SPACE].where(~counts, 0).assign(shared=lot.lift.where(~counts, 0), reported=lot.reported.where(counts, 0))
    return out[list(TYPICAL)], lot.what.map(REPORTED).fillna("other").where(counts)


def rates(x, y):
    """kWh for each square foot, so that areas come out as measured, held near what is typical."""
    weight, typical = 1 / np.sqrt(y + 20000), np.array(list(TYPICAL.values()))
    hold = np.sqrt(TRUST / len(typical)) * np.median(y * weight)
    return nnls(np.vstack([x * weight[:, None], np.diag(hold / typical)]), np.r_[y * weight, np.full(len(typical), hold)])[0]


def home_rates(x, y):
    """MWh for each flat in small houses and walk-ups, and for each thousand square feet in buildings with a lift."""
    weight = 1 / np.sqrt(y + 5000)
    return nnls(x * weight[:, None], y * weight)[0]


def known_areas(lot, use):
    """Side by side for each ZIP code area: what its buildings hold, and MWh a year."""
    private = lot[~lot.public & ~lot.public_homes & lot.area.notna()]
    year = use.groupby("area")[["homes", "business"]].mean() * 12
    business = spaces(private)[0].groupby(private.area).sum()
    homes = private.groupby("area")[["small", "walkup", "lift"]].sum()
    both = business.index.intersection(year.dropna(subset=["business"]).index)
    return private, business.loc[both], homes.loc[both], year.loc[both].fillna(0)


def used_by(lot, use, meters, which):
    """The table behind everything: for each area, district and network, and each kind of use, kWh a day (base) and for each degree-day (cool, heat)."""
    use = use[use.p.isin(which)]
    fitted = weather_part(use, which, meters)
    lot = lot[lot.district != ROCKAWAYS]
    private, business, homes, year = known_areas(lot, use)
    rate = dict(zip(TYPICAL, rates(business.values, year.business.values)))
    flat = home_rates(homes.values, year.homes.values)
    keys = ["area", "district", *(["network"] if "network" in lot else [])]
    space, what = spaces(private)
    by_kind = {kind: space[kind] * rate[kind] if kind in space else 0 for kind in [*SPACE, "shared", "steady"]}
    split = {"business": pd.DataFrame({kind: value + (space.reported * rate["reported"]).where(what == kind, 0) for kind, value in by_kind.items()}),
             "homes": pd.DataFrame({"small homes": private.small * flat[0], "large homes": private.walkup * flat[1] + private.lift * flat[2]})}
    tables = []
    for who, value in split.items():  # each area's measured use, divided as its buildings suggest
        cells = value.groupby([private[key] for key in keys]).sum()
        share = cells.div(cells.groupby(level=0).sum().sum(axis=1).reindex(cells.index, level=0), axis=0).stack()
        measured = fitted.loc[who].reindex(share.index.get_level_values(0)).fillna(0)
        tables.append(pd.DataFrame(measured.values * share.values[:, None] * 1e3, index=share.index, columns=measured.columns).rename_axis([*keys, "kind"]).reset_index().assign(who=who))
    tables += [public_homes(lot, meters, which, keys), public_buildings(lot, fitted.loc["business"].sum(), meters.loc[which], keys)]
    return pd.concat(tables, ignore_index=True)


def public_homes(lot, meters, which, keys):
    """Public housing's use is measured by development. It goes to the housing authority's lots in the same district."""
    data, book = pd.read_csv(RAW / "nycha.csv"), pd.read_csv(RAW / "nycha_book.csv", dtype=str)
    borough = book.borough.str.upper().str.strip().map({"MANHATTAN": 1, "BRONX": 2, "BROOKLYN": 3, "QUEENS": 4, "STATEN ISLAND": 5})
    place = pd.Series((borough * 100 + book.community_distirct.str.extract(r"(\d+)")[0].astype(float)).values, index=pd.to_numeric(book.tds_, errors="coerce")).dropna()
    data["district"] = pd.to_numeric(data.tds, errors="coerce").map(place[place.index.notna() & ~place.index.duplicated()])
    data["p"] = data.revenue_month.str.replace("-", "").astype(int)
    kwh = data[data.p.isin(which)].groupby(["district", "p"]).kwh.sum().unstack()
    kwh = kwh.loc[:, kwh.sum() > 0.6 * kwh.sum().median()]  # months that are complete
    floor, rows = lot[lot.public_homes].fillna({"network": ""} if "network" in lot else {}).groupby(["district", *[key for key in keys if key != "district"]]).floor.sum(), []
    for district, row in kwh.iterrows():
        row = row.dropna()
        if district == ROCKAWAYS or len(row) < 8 or district not in floor.index.get_level_values(0):
            continue
        fit, _ = nnls(meters.loc[row.index].values, row.values)
        for cell, part in (floor[district] / floor[district].sum()).items():
            rows.append(dict(zip([key for key in keys if key != "district"], cell if isinstance(cell, tuple) else (cell,))) | dict(zip(["base", "cool", "heat"], fit * part)) | {"district": int(district)})
    return pd.DataFrame(rows).assign(kind="large homes", who="public homes")


def public_buildings(lot, city_business, meters, keys):
    """The state's power authority supplies them, and the registry leaves them out. So: their reports, or else floor area. Weather acts as on businesses."""
    here = lot[lot.public].fillna({"area": ""})
    counts, what = here.reported.notna() & (here.what != "Multifamily Housing"), here.what.map(REPORTED).fillna("other")
    year = pd.DataFrame({kind: here.reported.where(counts & (what == kind), 0) + (here[kind].where(~counts, 0) * {"other": 6.0}.get(kind, TYPICAL[kind]) if kind in SPACE else 0)
                         for kind in [*SPACE, "shared", "steady"]}).groupby([here[key] for key in keys]).sum().stack() * 1e3
    days = meters.sum() * 12 / len(meters)
    year = year[year > 0].rename("kwh").rename_axis([*keys, "kind"]).reset_index()
    for part in ("base", "cool", "heat"):
        year[part] = year.kwh * city_business[part] / (city_business * days).sum()
    return year.drop(columns="kwh").assign(who="public buildings")


# Hours ----------------------------------------------------------------------------------------------------------------------

MODELED = {  # kinds of use here, and the laboratories' types of building
    "small homes": ["single-family_attached", "single-family_detached", "multi-family_with_2_-_4_units"], "large homes": ["multi-family_with_5plus_units"],
    "office": ["largeoffice", "mediumoffice", "smalloffice"], "shops": ["retailstandalone", "retailstripmall", "grocery", "fullservicerestaurant", "quickservicerestaurant"],
    "industry": ["warehouse"], "hotel": ["largehotel", "smallhotel"], "health": ["hospital", "outpatient"], "school": ["primaryschool", "secondaryschool"]}
HOMES, WORK = ["small homes", "large homes", "shared"], SPACE  # `shared` is what flats without a meter of their own, halls and lifts use
# Trains by hour, on a workday and on a Sunday: my guess from how many run. The rest of what belongs to no district is taken as steady
TRAINS = np.array([[.5, .4, .35, .35, .45, .8, 1.2, 1.5, 1.55, 1.3, 1.1, 1.1, 1.1, 1.1, 1.2, 1.4, 1.5, 1.5, 1.35, 1.15, 1., .9, .8, .65],
                   [.44, .36, .32, .32, .36, .48, .6, .72, .8, .84, .88, .88, .88, .88, .92, .96, .96, .96, .88, .84, .76, .68, .6, .52],
                   [.385, .315, .28, .28, .315, .42, .525, .63, .7, .735, .77, .77, .77, .77, .805, .84, .84, .84, .77, .735, .665, .595, .525, .455]])


def modeled():
    """Hours by month and kind of day from the models of 2018. Each adds up to 1 on an average day: `base` in a month, `cool` for a degree-day."""
    data = pd.read_csv(RAW / "stock.csv", parse_dates=["t"])
    if "fans" in data:
        data["base"] += data.fans
    data["type"] = data.src.str.extract(r"g\d+-(.*)")[0]
    when = clock(pd.DatetimeIndex(data.t.unique()) + pd.Timedelta(hours=5))
    data = data.join(when.set_index(when.index - pd.Timedelta(hours=5)), on="t")
    degree, out = (daily_mean("weather_2018.csv") - COOL).clip(lower=0), {}
    for kind, types in MODELED.items():
        here = data[data.type.isin(types)].groupby(["day", "hour", "month", "kind"])[["base", "cool"]].sum().reset_index()
        days = here.drop_duplicates("day")
        hours, count = here.groupby(["month", "kind", "hour"]).base.mean().unstack(), days.groupby(["month", "kind"]).size().unstack()
        base = np.stack([hours.loc[month].values / (hours.loc[month].sum(axis=1) * count.loc[month]).sum() * count.loc[month].sum() for month in range(1, 13)])
        hot, need = here[here.day.map(degree) > 3], days.day.map(degree)
        need = need[need > 3]
        cool = np.stack([hot[hot.kind == k].groupby("hour").cool.sum().values / need[days.kind[need.index] == k].sum() for k in range(3)])
        out[kind] = {"base": base, "cool": cool / (hot.cool.sum() / need.sum())}
    steady = {"base": np.full((12, 3, 24), 1 / 24), "cool": np.full((3, 24), 1 / 24)}
    trains = TRAINS / ((TRAINS.sum(axis=1) * [5, 1, 1]).sum() / 7) / 2 + 1 / 48
    out |= {"steady": steady, "elsewhere": {"base": np.repeat(trains[None], 12, axis=0), "cool": np.zeros((3, 24))},
            "shared": {part: (out["large homes"][part] + steady[part]) / 2 for part in steady},
            "other": {part: (out["office"][part] + out["shops"][part] + out["school"][part] + steady[part]) / 4 for part in steady}}
    return out


def mw(uses, shapes, hours):
    """MW of each kind of use in each hour. `uses` has a row for each kind."""
    month, kind, hour = hours.month.values - 1, hours.kind.values, hours.hour.values
    return pd.DataFrame({name: (use.base * shapes[name]["base"][month, kind, hour] + use.cool * hours.cool.values * shapes[name]["cool"][kind, hour]
                                + use.heat * hours.heat.values / 24) / 1e3 for name, use in uses.iterrows()}, index=hours.index)


def by_hour(hours, values):
    """For each kind of day and hour, MW without cooling and heating, and for each degree. Three tables of 3 by 24."""
    out = np.zeros((3, 3, 24))
    for kind in range(3):
        for hour in range(24):
            here = ((hours.kind == kind) & (hours.hour == hour)).values
            out[:, kind, hour] = np.linalg.lstsq(np.c_[np.ones(here.sum()), hours.cool.values[here], hours.heat.values[here]], values[here], rcond=None)[0]
    return out


def home_part(use, months):
    """Homes' part in the capacity tags, which is how the utility sees the state's busiest hour."""
    tags = use[use.p.isin(months)][["homes_tag", "business_tag"]].sum()
    return tags.homes_tag / tags.sum()


def damped(shapes, shown):
    """The models' ups and downs times the three numbers, so that an average day keeps its use."""
    out = dict(shapes)
    for name in [*HOMES, *WORK]:
        for part, (home, within, between) in shown.items():
            shape = shapes[name][part]
            level = shape.mean(axis=-1, keepdims=True)
            new = 1 / 24 + home * (shape - 1 / 24) if name in HOMES else 1 / 24 + between * (level - 1 / 24) + within * (shape - level)
            average = (new.sum(axis=-1) * np.array([5, 1, 1]) / 7).sum(axis=-1)
            out[name] = {**out[name], part: new / np.reshape(average, (*np.shape(average), 1, 1))}
    return out


def shapes_for(table, uses, hours, use):
    """The models' hours, made to agree with the city's own as far as three numbers can: how much of the models' ups and downs shows in the city's
    total, for homes, for businesses within a day, and for businesses from workday to Sunday. Offices get the city's own workday. For cooling,
    the city's total can't tell homes from businesses, so there the homes' number is the one that gives them their part in the capacity tags."""
    shapes, delivered = modeled(), hours.mw * (1 - LOSS)
    uses.loc["elsewhere"] = [(delivered.sum() - mw(uses, shapes, hours).sum().sum()) / len(hours) * 24e3, 0, 0]
    rest = by_hour(hours, (delivered - mw(uses.loc[[*HOMES, "steady", "elsewhere"]], shapes, hours).sum(axis=1)).values)[0]
    workday = (rest[0] - rest[2]) - (rest[0] - rest[2]).min()
    office = shapes["office"]["base"].copy()
    office[:, 0] = office[:, 2] + (office[:, 0].sum(axis=1) - office[:, 2].sum(axis=1))[:, None] * workday / workday.sum()
    shapes["other"]["base"] = shapes["other"]["base"] + (office - shapes["office"]["base"]) / 4
    shapes["office"] = {**shapes["office"], "base": office}

    level = {name: {part: np.repeat(shape.mean(axis=-1, keepdims=True), 24, axis=-1) for part, shape in both.items()} for name, both in shapes.items()}
    total = by_hour(hours, (delivered - mw(uses.loc[["elsewhere", "steady"]], shapes, hours).sum(axis=1)).values)
    homes, work, days = (by_hour(hours, mw(uses.loc[names], which, hours).sum(axis=1).values) for names, which in ((HOMES, shapes), (WORK, shapes), (WORK, level)))
    weight = np.sqrt(np.repeat([5.0, 1, 1], 24))

    def three(i, home=None):
        x, y = [(work - days)[i].ravel(), days[i].ravel(), np.ones(72)], total[i].ravel()
        if home is None:
            return np.linalg.lstsq(np.c_[homes[i].ravel(), *x] * weight[:, None], y * weight, rcond=None)[0][:3].clip(0, 1)
        return np.r_[home, np.linalg.lstsq(np.c_[*x] * weight[:, None], (y - home * homes[i].ravel()) * weight, rcond=None)[0][:2].clip(0, 1)]

    base, peak, own = three(0), city("2023-07-01").loc[list(BUSIEST)], table[table.who.isin(["homes", "business"])]
    target = np.mean([home_part(use, months) for months in BUSIEST.values()])

    def part_of_homes(home):
        now = damped(shapes, {"base": base, "cool": three(1, home)})
        each = {who: mw(rows.groupby("kind")[["base", "cool", "heat"]].sum(), now, peak).sum(axis=1) for who, rows in own.groupby("who")}
        return float((each["homes"] / (each["homes"] + each["business"])).mean())

    options = np.linspace(0, 1, 21)
    home = min(options, key=lambda option: abs(part_of_homes(option) - target))
    shown = {"base": base, "cool": three(1, home)}
    print(f"Homes at the state's busiest hours: {part_of_homes(home):.1%} of what is metered, by the tags {target:.1%}")
    return damped(shapes, shown), {part: [round(float(v), 3) for v in value] for part, value in shown.items()}


def places(table, shapes, uses, hours, key):
    """MW in each hour for each place in the column `key`. They and what lies elsewhere add up to the city's use."""
    out = pd.DataFrame({place: mw(each.groupby("kind")[["base", "cool", "heat"]].sum(), shapes, hours).sum(axis=1) for place, each in table.groupby(key)})
    outside = mw(uses.loc[["elsewhere"]], shapes, hours).sum(axis=1)
    return out.mul(hours.mw / (out.sum(axis=1) + outside), axis=0)


def everything(lot):
    """The table, the hours of each kind of use, and the city's hours that both were fitted to."""
    use, meters, hours = registry(), meter_months(MONTHS), city()
    table = used_by(lot, use, meters, MONTHS)
    uses = table.groupby("kind")[["base", "cool", "heat"]].sum()
    shapes, shown = shapes_for(table, uses, hours, use)
    return table, uses, shapes, shown, hours


# The app's files --------------------------------------------------------------------------------------------------------------

def fit():
    table, uses, shapes, shown, hours = everything(lots())
    table["place"] = table.district.where(table.district.isin(DISTRICTS), 0).astype(int).astype(str).replace("0", "other")
    amounts = table.groupby(["place", "kind"])[["base", "cool", "heat"]].sum()
    amounts.loc[("other", "elsewhere"), :] = uses.loc["elsewhere"].values
    days = hours.drop_duplicates("day").groupby("month")[["cool", "heat"]].mean()
    number = lambda values, digits: np.asarray(values, float).round(digits).tolist()  # noqa: E731
    fixed = {"version": 1, "months": [min(MONTHS), max(MONTHS)], "normal": number(days.values, 1),
             "kinds": {name: {part: number(shape, 5) for part, shape in both.items()} for name, both in shapes.items()},
             "areas": {place: {kind: number(row, 0) for kind, row in each.droplevel(0).iterrows() if row.sum() > 0} for place, each in amounts.groupby(level=0)}}
    (MADE / "areas.json").write_text(json.dumps(fixed, separators=(",", ":")) + "\n", encoding="utf-8")

    by_place = places(table, shapes, uses, hours, "place").drop(columns="other")
    ends = (hours.kind > 0).map({False: "weekday", True: "weekend"})
    usual = by_place.groupby([hours.month, ends, hours.hour]).mean()
    year = table[table.who.isin(["homes", "public homes"]) | (table.kind == "shared")].groupby("place").apply(kwh_a_year, include_groups=False) / table.groupby("place").apply(kwh_a_year, include_groups=False)
    (MADE / "local_usual.json").write_text(json.dumps({"version": 1, "unit": "MW", "from": "2024-07", "to": "2026-06",
        "areas": {place: {str(month): {name: number(usual.loc[(month, name), place].values, 1) for name in ("weekday", "weekend")} for month in range(1, 13)} for place in by_place},
        "homes": {place: round(float(year.get(place, 0)), 2) for place in by_place}}, separators=(",", ":")) + "\n", encoding="utf-8")
    print("Part of the models' ups and downs that the city's total shows (homes, businesses in a day, from day to day):", shown)


def kwh_a_year(each):
    normal = city().drop_duplicates("day")[["cool", "heat"]].mean() * 365.25
    return float((each.base * 365.25 + each.cool * normal.cool + each.heat * normal.heat).sum())


if __name__ == "__main__":
    commands = {"get": get, "fit": fit}
    commands[sys.argv[1]]()
