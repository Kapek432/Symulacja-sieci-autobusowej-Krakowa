import pandas as pd
import pytest

from krakbus.validation.inputs import load_inputs
from krakbus.validation.predict import predict_des
from krakbus.validation.protocol import load_protocol
from krakbus.validation.report_map import map_cells, render_maps


def test_map_compares_same_segments_and_keeps_day_and_window(workspace, tmp_path):
    inputs = load_inputs(workspace[0], workspace[1], load_protocol(workspace[2]))
    protocol = load_protocol(workspace[2])
    predictions = predict_des(inputs, protocol, variant="m3")
    cells = map_cells(inputs.plan, inputs.observed, predictions, protocol)
    assert (cells.difference_s == 0).all()
    assert cells.service_date.unique().tolist() == ["2026-10-14"]
    assert cells.window.unique().tolist() == [3]
    pytest.importorskip("pydeck")
    paths = render_maps(cells, inputs.stops, tmp_path)
    assert paths
    assert all((tmp_path / p).is_file() for p in paths)
    assert "LineLayer" in (tmp_path / paths[0]).read_text()


def test_map_refuses_missing_observed_segment(workspace):
    protocol = load_protocol(workspace[2])
    inputs = load_inputs(workspace[0], workspace[1], protocol)
    predictions = predict_des(inputs, protocol, variant="m3")
    broken = predictions.loc[
        ~(predictions.trip_id.eq("A0") & predictions.stop_sequence.eq(2))
    ]
    with pytest.raises(ValueError, match="wsparci"):
        map_cells(inputs.plan, inputs.observed, broken, protocol)


def test_map_keeps_variant_identity(workspace):
    protocol = load_protocol(workspace[2])
    inputs = load_inputs(workspace[0], workspace[1], protocol)
    predictions = predict_des(inputs, protocol, variant="m3")
    other = predictions.assign(variant="other", arr_delay_s=20.0)
    cells = map_cells(
        inputs.plan, inputs.observed, pd.concat([predictions, other]), protocol
    )
    assert cells.groupby("variant").difference_s.mean().to_dict() == {
        "m3": 0.0,
        "other": 20.0,
    }
