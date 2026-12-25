"""New York State hospital bed capacity (HCDA) and its companion public sources.

HCDA is a daily ~2 p.m. snapshot of ADULT staffed beds per facility. The
publisher's column metadata says which suffix is which: no suffix = total,
``_1`` = occupied, ``_2`` = available.
"""
from __future__ import annotations

import csv
import io
import json

import pandas as pd
import requests

from gridcast.ingestion import bronze

SOURCE = "healthcare"
HCDA = ("health.data.ny.gov", "2dbc-sqe7")
HERDS = ("health.data.ny.gov", "jw46-jpb7")  # HCDA's predecessor, archived 2025-10-07
FACILITY_REFERENCE = ("health.data.ny.gov", "vn5v-hh5r")
NHSN_PRELIMINARY = ("data.cdc.gov", "mpgq-jmmr")  # history is revised every week
NHSN_AS_PUBLISHED = ("data.cdc.gov", "rhwp-grxi")  # each week frozen at first publication
# healthdata.gov was shut down on 2026-12-10; this is the last full capture of anag-cw7u.
HHS_ARCHIVE = (
    "https://web.archive.org/web/20260224024925id_/https://healthdata.gov/api/views/anag-cw7u/rows.csv"
    "?fourfour=anag-cw7u&cacheBust=1719604641&date=20241124&accessType=DOWNLOAD"
)
PAGE = 50_000
KEY = ["facility_pfi", "date"]
NYC_COUNTIES = ["BRONX", "KINGS", "NEW YORK", "QUEENS", "RICHMOND"]
SENTINEL_PFI = "-00001"  # two stray rows carrying no geography
MEASURES = {
    "total_staffed_acute_care": "acute_total",
    "total_staffed_acute_care_1": "acute_occupied",
    "total_staffed_acute_care_2": "acute_available",
    "total_staffed_icu_beds": "icu_total",
    "total_staffed_icu_beds_1": "icu_occupied",
    "total_staffed_icu_beds_2": "icu_available",
}


# The same suffixes mean different things in the predecessor table, by its own metadata.
HERDS_MEASURES = {
    "total_staffed_acute_care": "acute_total",
    "total_staffed_acute_care_1": "acute_occupied",
    "total_staffed_icu_beds_1": "icu_total",
    "total_staffed_icu_beds_3": "icu_occupied",
}


def read_json(row: dict):
    return json.loads((bronze.ROOT / row["path"]).read_text(encoding="utf-8"))


def fetch_json(key: str, url: str, params: dict | None = None, refresh: bool = False) -> dict:
    """Manifest row for ``key``, downloaded only if absent or refreshed."""
    have = bronze.latest(SOURCE, key)
    if have and not refresh:
        return have
    return bronze.store(SOURCE, key, ".json", bronze.get(url, params))


def fetch_table(
    dataset: tuple[str, str], order: str, where: str | None = None, select: str | None = None, refresh: bool = False
) -> list[dict]:
    """Download a whole Socrata table in pages under a total order.

    ``:id`` breaks ties, so pages can neither overlap nor skip. The source's
    update stamp is read before and after; if it moved, the pages may mix two
    versions and the download is rejected. ``complete.json`` lists the pages of
    the last finished download, so an interrupted refresh is never read back.
    """
    host, uid = dataset
    complete = bronze.BRONZE / SOURCE / uid / "complete.json"
    if complete.exists() and not refresh:
        return json.loads(complete.read_text(encoding="utf-8"))
    meta_url = f"https://{host}/api/views/{uid}.json"
    before = bronze.get(meta_url).json()["rowsUpdatedAt"]
    rows, offset = [], 0
    while True:
        params = {"$order": f"{order},:id", "$limit": PAGE, "$offset": offset}
        params |= {k: v for k, v in [("$where", where), ("$select", select)] if v}
        response = bronze.get(f"https://{host}/resource/{uid}.json", params)
        rows.append(bronze.store(SOURCE, f"{uid}/page-{offset // PAGE:03d}", ".json", response))
        if len(response.json()) < PAGE:
            break
        offset += PAGE
    after = bronze.get(meta_url)
    if after.json()["rowsUpdatedAt"] != before:
        raise RuntimeError(f"{uid} was updated during the download; run again")
    bronze.store(SOURCE, f"{uid}/metadata", ".json", after)
    complete.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return rows


def load_table(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([record for row in rows for record in read_json(row)])


def column_roles(metadata: dict) -> dict[str, str]:
    """Official display name of each bed column, straight from the publisher."""
    return {c["fieldName"]: c["name"] for c in metadata["columns"] if c["fieldName"] in MEASURES}


def clean_hcda(raw: pd.DataFrame) -> pd.DataFrame:
    """Typed copy of every source row; nothing dropped or de-duplicated.

    ``nyc`` belongs to the facility, not the row: PFI 001630 was labelled NASSAU
    until 2025-12-08 and QUEENS afterwards. ``occurrence`` counts earlier rows
    for the same facility and date.
    """
    out = raw.rename(columns=MEASURES)
    out.insert(0, "date", pd.to_datetime(out.pop("as_of_date")))
    for column in MEASURES.values():
        out[column] = pd.to_numeric(out[column])
    in_city = out["facility_county"].isin(NYC_COUNTIES)
    out["nyc"] = in_city.groupby(out["facility_pfi"]).transform("any")
    out = out.sort_values(KEY, kind="stable", ignore_index=True)
    out["occurrence"] = out.groupby(KEY).cumcount()
    return out


def clean_herds(raw: pd.DataFrame) -> pd.DataFrame:
    """Predecessor table reduced to the four bed counts; rows without a bed count are dropped.

    All four counts, acute and ICU, are zero in every row before 2021-01-05 and
    filled from that day on, although the column metadata says these fields took
    over on 2021-05-19. Reports are daily until 2022-06-05 and weekdays only
    afterwards, with some holidays absent. The survey counts all staffed acute
    beds, so levels do not line up with HCDA's adult beds.
    """
    out = raw.rename(columns=HERDS_MEASURES)
    out["date"] = pd.to_datetime(out["as_of_date"])
    for column in HERDS_MEASURES.values():
        out[column] = pd.to_numeric(out[column])
    keep = (out["acute_total"] > 0) & out["acute_occupied"].notna()
    return out.loc[keep, [*KEY, *HERDS_MEASURES.values()]].drop_duplicates(KEY, keep="last").sort_values(KEY, ignore_index=True)


def facility_days(silver: pd.DataFrame) -> pd.DataFrame:
    """One row per facility and calendar day, with an explicit ``status``.

    The publisher emits one row per facility per day. When a feed is silent the
    row holds nulls and either carries its own date or repeats the stamp of the
    row before it, which may be a reported row or an earlier silent one:
    Brookdale (001286) and Interfaith (001309) are silent every weekend, with a
    null Saturday row and a null Sunday row stamped Saturday again. Repeated
    stamps leave the silent day itself absent, so rows per facility look
    complete when they are not. A reported row always wins over a null
    duplicate; the absent days come back here as ``missing``.
    """
    s = silver[silver["facility_pfi"] != SENTINEL_PFI]
    filled = s.assign(_reported=s["acute_total"].notna())
    one = filled.sort_values([*KEY, "_reported"], ascending=[True, True, False]).drop_duplicates(KEY)
    calendar = pd.date_range(s["date"].min(), s["date"].max())
    spans = s.groupby("facility_pfi")["date"].agg(["min", "max"])
    grid = pd.MultiIndex.from_tuples(
        [(p, d) for p, (a, b) in zip(spans.index, spans.to_numpy()) for d in calendar[(calendar >= a) & (calendar <= b)]],
        names=KEY,
    )
    out = one.set_index(KEY)[list(MEASURES.values())].reindex(grid)
    out["status"] = "usable"
    out.loc[out["acute_total"] == 0, "status"] = "zero_beds"
    out.loc[out["acute_total"].isna() | out["acute_occupied"].isna(), "status"] = "null"
    out.loc[~grid.isin(pd.MultiIndex.from_frame(one[KEY])), "status"] = "missing"
    out["acute_ratio"] = (out["acute_occupied"] / out["acute_total"]).where(out["status"] == "usable")
    # a silent feed reports 0/0 ICU beds, so the ICU ratio also needs a usable acute row
    icu_ok = (out["icu_total"] > 0) & (out["status"] == "usable")
    out["icu_ratio"] = (out["icu_occupied"] / out["icu_total"]).where(icu_ok)
    return out.reset_index()


def run_lengths(values: pd.Series) -> pd.Series:
    """Length of the run of identical consecutive values each row belongs to; nulls count 0."""
    run = (values != values.shift()).cumsum()
    return values.groupby(run).transform("size").where(values.notna(), 0).astype(int)


def fetch_hhs_archive_ny() -> dict:
    """NY rows of the retired HHS weekly facility file, from the Internet Archive.

    The capture is several hundred MB, so it is streamed and only NY is kept.
    """
    key = "hhs-anag-cw7u-ny"
    have = bronze.latest(SOURCE, key)
    if have:
        return have
    with requests.get(HHS_ARCHIVE, stream=True, timeout=120, headers={"User-Agent": bronze.USER_AGENT}) as r:
        r.raise_for_status()
        rows = csv.reader(line.decode("utf-8") for line in r.iter_lines(chunk_size=1 << 20))
        header = next(rows)
        state = header.index("state")
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(header)
        writer.writerows(row for row in rows if row[state] == "NY")
        r._content = buffer.getvalue().encode("utf-8")
        return bronze.store(SOURCE, key, ".csv", r)
