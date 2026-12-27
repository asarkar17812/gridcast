"""Rain, snow and sun: how the bulletin is read, and what each kind of weather moves."""
import numpy as np
import pandas as pd
import pytest

from gridcast import rain_snow_sun as v

DAY = pd.Timestamp("2027-01-12")


def station(name, temperature):
    """One station's block as NOAA writes it: three characters a value, blanks where there is none."""
    ahead = range(6, 73, 3)  # from 00 UTC on 11 January
    cell = lambda f: "".join(f"{f(h):>3}" for h in ahead)  # noqa: E731
    six = lambda f: cell(lambda h: f(h) if h % 6 == 0 else "")  # noqa: E731
    rows = {"UTC": cell(lambda h: f"{h % 24:02d}"), "FHR": cell(lambda h: f"{h:02d}"), "TMP": cell(lambda h: temperature + h % 24 // 3), "DPT": cell(lambda h: 20), "WSP": cell(lambda h: 10),
            "SKY": cell(lambda h: 50), "P06": six(lambda h: 100 if h == 48 else 15), "S06": six(lambda h: 58 if h == 48 else 0), "SOL": cell(lambda h: 40 if h % 24 == 18 else 0)}
    return f" {name}    NBM  NBS GUIDANCE     1/11/2027  0000 UTC\n" + "".join(f" {k} {v}\n" for k, v in rows.items())


TEXT = "".join(station(n, t) for n, t in (("KJFK", 30), ("KLGA", 31), ("KNYC", 32))).encode()


def day_inputs(**changes):
    hours = v.local_day_hours(DAY)
    plain = dict(local_day=DAY, local_hour=hours.tz_convert("America/New_York").hour, iso_day_max=6500.0, blend_tmean=5.0, blend_tmean_1=5.0, blend_tmean_2=5.0, wind=4.0, cloud=50.0, site_spread=1.0)
    return pd.DataFrame(plain | changes, index=hours)


Q = np.tile(5000.0 + 50 * np.arange(-3, 4), (24, 1))  # a quarter of the range is 75 MW


def test_the_bulletin_is_read_for_the_right_hours():
    sky = v.hourly(v.read(TEXT), DAY)
    at_utc = lambda text: sky.loc[pd.Timestamp(text, tz="UTC")]  # noqa: E731
    assert len(sky) == 24 and sky.notna().all().all()
    # the value for 00 UTC on 13 January covers the hours from 18 to 24 UTC on the 12th, 13:00 to 19:00 in New York
    assert at_utc("2027-01-12 17:00")["rain"] == 15 and at_utc("2027-01-12 18:00")["rain"] == at_utc("2027-01-12 23:00")["rain"] == 100 and at_utc("2027-01-13 00:00")["rain"] == 15
    assert at_utc("2027-01-12 20:00")["snow"] == 58 and at_utc("2027-01-12 18:00")["sun"] == 40 and at_utc("2027-01-12 17:00")["sun"] == pytest.approx(80 / 3)


def usual(x):
    return pd.DataFrame({"rain": 15.0, "snow": 0.0, "sun": v.USUAL_SUN[x["local_day"].dt.month - 1, x["local_hour"]]}, index=x.index)


def test_usual_weather_moves_nothing():
    x = day_inputs(blend_tmean_2=0.0)
    for sky in (usual(x), usual(x).iloc[:0], usual(x) * np.nan):  # usual weather, no bulletin, an empty one
        np.testing.assert_allclose(v.shift(x, sky), 0, atol=1e-12)


def test_each_kind_of_weather_moves_the_load_by_its_weight():
    x, warm = day_inputs(), day_inputs(blend_tmean=25.0, local_day=pd.Timestamp("2027-07-12"), iso_day_max=9500.0)
    moved = lambda x, **sky: v.shift(x, usual(x).assign(**sky))[12]  # noqa: E731
    np.testing.assert_allclose(moved(x, rain=100.0), 0.85 * v.WEIGHTS["cold rain"])
    np.testing.assert_allclose(moved(x, snow=58.0), 3 * v.WEIGHTS["snow"])  # 5.8 inches count as three
    np.testing.assert_allclose(moved(x, sun=usual(x)["sun"] + 20), v.WEIGHTS["cold sun"])
    np.testing.assert_allclose(moved(warm, sun=usual(warm)["sun"] + 20), v.WEIGHTS["warm sun"])  # in summer and on days of high load too
    np.testing.assert_allclose(moved(warm, rain=100.0), 0.85 * v.WEIGHTS["warm rain"])
    assert v.WEIGHTS["cold rain"] > 0 > v.WEIGHTS["cold sun"] and v.USUAL_SUN.shape == (12, 24) and v.USUAL_SUN.min() >= 0


def test_what_noaa_leaves_out_counts_as_usual_weather():
    lines = TEXT.decode().split("\n")
    six = lambda f: "".join(f"{f(h):>3}" if h % 6 == 0 else "   " for h in range(6, 73, 3))  # noqa: E731
    changed = [" P06 " + six(lambda h: "" if h == 48 else 15) if t.startswith(" P06") else " S06 " + six(lambda h: -99) if t.startswith(" S06") else t for t in lines]
    sky = v.hourly(v.read("\n".join(changed).encode()), DAY)
    # no value for 00 UTC on 13 January: its six hours have none, and none is borrowed from the next period
    assert sky["snow"].isna().all() and list(sky.index[sky["rain"].isna()].hour) == [18, 19, 20, 21, 22, 23]
    none = v.hourly(v.read("\n".join(t for t in lines if not t.startswith(" S06")).encode()), DAY)
    assert none["snow"].isna().all() and none["rain"].notna().all() and none["sun"].notna().all()
