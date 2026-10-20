import pandas as pd

from krakbus.validation.loops import loop_pairs


def test_observed_loop_support_rejects_vehicle_change_but_not_ablation_ids(workspace):
    from krakbus.validation.inputs import load_inputs
    from krakbus.validation.metrics import score
    from krakbus.validation.predict import predict_des
    from krakbus.validation.protocol import load_protocol

    protocol = load_protocol(workspace[2])
    inputs = load_inputs(workspace[0], workspace[1], protocol)
    predictions = predict_des(inputs, protocol, variant="m3")
    changed = inputs.observed.copy()
    changed.loc[changed.trip_id.eq("A1"), "vehicle_id"] = "replacement"
    assert score(inputs.plan, changed, predictions, protocol)["loops"].empty
    predictions["vehicle_id"] = (
        predictions.trip_id
    )  # valid independent IDs after cutting chains
    loops = score(inputs.plan, inputs.observed, predictions, protocol)["loops"]
    assert len(loops.loc[loops.source.eq("observed")]) == 1
    assert len(loops.loc[loops.source.eq("simulated")]) == len(protocol.seeds)


def test_departure_only_validation_starts_keep_loop_pairs(workspace, tmp_path):
    from krakbus.validation.inputs import load_inputs
    from krakbus.validation.metrics import score
    from krakbus.validation.predict import predict_des
    from krakbus.validation.protocol import load_protocol
    from tests.validation.conftest import amended_snapshot

    snapshot, registry, config = workspace

    def departure_only(name, table):
        if name == "raw/events/2026-10-14.parquet":
            mask = table.stop_sequence.astype(int).eq(1)
            table.loc[mask, "arr_good"] = False
            table.loc[mask, "arr_delay_s"] = float("nan")
        return table

    changed = amended_snapshot(
        snapshot, tmp_path / "departure", change_table=departure_only
    )
    protocol = load_protocol(config)
    inputs = load_inputs(changed, registry, protocol)
    predicted = predict_des(inputs, protocol, variant="m3")
    result = score(inputs.plan, inputs.observed, predicted, protocol)
    observed = result["loops"].loc[result["loops"].source.eq("observed")]
    assert len(observed) == 1
    assert observed.trip_id.tolist() == ["A1"]
    assert result["metrics"].loc[
        result["metrics"].metric.eq("rmse_s"), "n"
    ].tolist() == [8]


def test_loop_absorption_uses_actual_predecessor_and_departure():
    plan = pd.DataFrame(
        {
            "service_date": ["d"] * 4,
            "trip_id": ["a", "a", "b", "b"],
            "stop_sequence": [1, 2, 1, 2],
            "route_id": ["A"] * 4,
            "arr_s": [0.0, 100.0, 400.0, 500.0],
            "dep_s": [0.0, 100.0, 400.0, 500.0],
            "prev_trip": [None, None, "a", "a"],
            "layover_in_s": [None, None, 300.0, 300.0],
        }
    )
    values = plan[["service_date", "trip_id", "stop_sequence"]].assign(
        arr_delay_s=[0.0, 300.0, 50.0, 0.0], dep_delay_s=[0.0, 300.0, 60.0, 0.0]
    )
    pairs = loop_pairs(plan, values)
    assert pairs.absorption_s.tolist() == [240.0]
    assert pairs.reserve_s.tolist() == [300.0]
    # An unobserved middle trip must not be replaced by the previous visible trip.
    plan.loc[plan.trip_id.eq("b"), "prev_trip"] = "missing"
    assert loop_pairs(plan, values).empty
