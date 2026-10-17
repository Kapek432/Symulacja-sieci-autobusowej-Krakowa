"""Testy skryptu src/viz/export_unity.py: opoznienie z pozycji i rozkladu."""

import importlib.util
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON

_PATH = Path(__file__).resolve().parents[2] / "src" / "viz" / "export_unity.py"
_spec = importlib.util.spec_from_file_location("export_unity_obs", _PATH)
eu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eu)

DAY = "2026-10-16"
# dwa przystanki ~1 km od siebie; na obu planowy postoj 07:55 -> 08:00
STOPS = [(ORIGIN_LAT, ORIGIN_LON), (ORIGIN_LAT + 0.009, ORIGIN_LON)]


def _sec(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return h * 3600 + m * 60


def _st(arr2: str = "07:55", dep2: str = "08:00") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "trip_id": ["T", "T"],
            "stop_sequence": [1, 2],
            "arr_s": [_sec("07:55"), _sec(arr2)],
            "dep_s": [_sec("08:00"), _sec(dep2)],
            "stop_lat": [STOPS[0][0], STOPS[1][0]],
            "stop_lon": [STOPS[0][1], STOPS[1][1]],
        }
    )


def _vp(at: str, seq: int, status: int = 1) -> pd.DataFrame:
    lat, lon = STOPS[seq - 1]
    ts = int(pd.Timestamp(f"{DAY} {at}", tz=eu.TZ).timestamp())
    return pd.DataFrame(
        {
            "vehicle_id": ["v"],
            "trip_id": ["T"],
            "route_id": ["R"],
            "lat": [lat],
            "lon": [lon],
            "bearing": [0.0],
            "veh_ts": [ts],
            "current_stop_sequence": [seq],
            "current_status": [status],
        }
    )


@pytest.mark.parametrize(
    ("at", "delay"), [("07:50", -300), ("07:59", 0), ("08:00", 0), ("08:02", 120)]
)
def test_stopped_delay_respects_scheduled_dwell(at, delay) -> None:
    row = eu.build(_vp(at, 2), _st()).iloc[0]
    assert row["delay_s"] == delay
    assert not row["layover"]


def test_stopped_without_dwell_unchanged() -> None:
    st = _st("07:55", "07:55")
    assert eu.build(_vp("07:59", 2), st).iloc[0]["delay_s"] == 240


def test_waiting_at_origin_before_departure_is_layover() -> None:
    row = eu.build(_vp("07:59", 1), _st()).iloc[0]
    assert row["layover"]
    assert pd.isna(row["delay_s"])


def test_origin_after_departure_is_delay() -> None:
    row = eu.build(_vp("08:03", 1), _st()).iloc[0]
    assert not row["layover"]
    assert row["delay_s"] == 180


def test_no_matched_trips_keeps_positions(tmp_path) -> None:
    z = tmp_path / "gtfs.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr(
            "stop_times.txt",
            "trip_id,stop_sequence,stop_id,arrival_time,departure_time\n"
            "OTHER,1,s1,07:55:00,08:00:00\n",
        )
        f.writestr(
            "stops.txt", f"stop_id,stop_lat,stop_lon\ns1,{STOPS[0][0]},{STOPS[0][1]}\n"
        )
    st = eu.load_schedule(z, {"T"})
    assert st.empty
    out = eu.build(_vp("07:59", 1), st)
    assert len(out) == 1
    assert pd.isna(out.iloc[0]["delay_s"])
    assert not out.iloc[0]["layover"]
    assert pd.isna(out.iloc[0]["service_date"])
