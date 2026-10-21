import pandas as pd

from krakbus.validation.inputs import load_inputs
from krakbus.validation.predict import predict_des
from krakbus.validation.protocol import load_protocol


def test_predictions_ignore_observed_valid(workspace):
    snapshot, registry, config = workspace
    protocol = load_protocol(config)
    inputs = load_inputs(snapshot, registry, protocol)
    first = predict_des(inputs, protocol, variant="m3")
    inputs.observed["arr_delay_s"] = 9999
    second = predict_des(inputs, protocol, variant="m3")
    pd.testing.assert_frame_equal(first, second)
    assert first.replication.unique().tolist() == [1, 2]
    assert first.cohort.unique().tolist() == ["valid"]
    assert first.route_id.unique().tolist() == ["A"]
