import pandas as pd
import pytest

from krakbus.validation.shared import segment_increments


def test_shared_profile_refuses_lost_observed_segment(workspace):
    from dataclasses import replace

    from krakbus.validation.inputs import load_inputs
    from krakbus.validation.predict import predict_des
    from krakbus.validation.protocol import load_protocol
    from krakbus.validation.shared import fit_centres, score_shared_segments

    protocol = replace(load_protocol(workspace[2]), routes=("A", "B"), seeds=(1,))
    inputs = load_inputs(workspace[0], workspace[1], protocol)
    predictions = predict_des(inputs, protocol, variant="m3")
    predictions = predictions.loc[
        ~(predictions.trip_id.eq("A0") & predictions.stop_sequence.eq(2))
    ]
    pairs = pd.DataFrame({"route_a": ["A"], "route_b": ["B"]})
    with pytest.raises(ValueError, match="wsparci"):
        score_shared_segments(
            pairs,
            fit_centres(inputs.training),
            inputs.plan,
            predictions,
            inputs.observed,
            protocol,
        )


def test_shared_segments_keep_departure_only_start_and_require_actual_next_stop():
    plan = pd.DataFrame(
        {
            "service_date": ["d"] * 3,
            "trip_id": ["a"] * 3,
            "stop_sequence": [1, 2, 3],
            "next_sequence": [2.0, 3.0, None],
            "route_id": ["A"] * 3,
            "stop_id": ["s1", "s2", "s3"],
            "to_stop": ["s2", "s3", None],
            "dep_s": [0.0, 60.0, 120.0],
        }
    )
    events = plan[["service_date", "trip_id", "stop_sequence"]].assign(
        arr_delay_s=[float("nan"), 20.0, 40.0], dep_delay_s=[10.0, 25.0, 40.0]
    )
    result = segment_increments(plan, events)
    assert result.increment_s.tolist() == [10.0, 15.0]
    missing_middle = events.loc[events.stop_sequence.ne(2)]
    assert segment_increments(plan, missing_middle).empty
