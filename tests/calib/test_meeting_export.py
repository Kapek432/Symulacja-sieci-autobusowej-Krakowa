"""Regresje okna pokazu: interpolacja brzegów i dokładne identyfikatory kursów."""

import importlib.util
import json

import numpy as np
import pandas as pd
import pytest

from krakbus.config import ROOT

spec = importlib.util.spec_from_file_location(
    "prepare_meeting179", ROOT / "tools/calibration/prepare_meeting179.py"
)
meeting = importlib.util.module_from_spec(spec)
spec.loader.exec_module(meeting)


def test_window_preserves_interpolation_and_excludes_unrelated_track():
    rows = pd.DataFrame(
        {
            "vehicle_id": ["a"] * 6 + ["b"] * 2,
            "t": [0, 5, 10, 15, 20, 25, 30, 35],
            "x": [0, 1, 4, 9, 16, 25, 30, 35],
        }
    )
    clipped = meeting.limit_to_window(rows, 7, 18)
    assert set(clipped.vehicle_id) == {"a"}
    original = rows.loc[rows.vehicle_id.eq("a")]
    np.testing.assert_array_equal(
        np.interp([7, 12, 18], original.t, original.x),
        np.interp([7, 12, 18], clipped.t, clipped.x),
    )


@pytest.mark.parametrize(
    "identifiers",
    [
        ["2026102411296640001", "2026102411296640002", "2026102411296640003"],
        ["20261024_1_129663649_5", "20261024_1_129663746_2", "20261024_1_129663484_4"],
    ],
)
def test_window_export_preserves_long_numeric_string_ids(tmp_path, identifiers):
    rows = [
        {"vehicle_id": "block-a", "trip_id": trip, "route_id": "179", "t": i * 5}
        for i, trip in enumerate(identifiers)
    ]
    (tmp_path / "test.jsonl").write_text("\n".join(json.dumps(row) for row in rows))
    (tmp_path / "test.meta.json").write_text(
        json.dumps(
            {
                "rows": 3,
                "vehicles": 1,
                "accepted_trips": 3,
                "sha256": "parent",
                "t_min": 0,
                "t_max": 10,
            }
        )
    )
    meta = meeting.trim_export(tmp_path, "test", {"t_min": 0, "t_max": 10})
    actual = [
        json.loads(line)["trip_id"]
        for line in (tmp_path / "test.jsonl").read_text().splitlines()
    ]
    assert actual == identifiers
    assert meta["accepted_trips"] == 3
