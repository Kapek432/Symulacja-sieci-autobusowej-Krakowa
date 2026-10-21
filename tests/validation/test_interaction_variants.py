from dataclasses import replace

import pandas as pd
import pytest
import yaml

from krakbus.calib.snapshot import create_snapshot
from krakbus.validation.inputs import load_inputs
from krakbus.validation.predict import predict_des
from krakbus.validation.protocol import load_protocol


def test_frozen_interaction_variant_uses_completed_artifact(workspace, tmp_path):
    snapshot, registry, config = workspace
    p = load_protocol(config)
    inputs = load_inputs(snapshot, registry, p)
    model = yaml.safe_load((registry / "global.yaml").read_text())
    model["model"]["gamma"] = 0.01
    model["interaction_policy"] = {
        "gamma_scope": "route",
        "clearance_window_s": 20.0,
        "blocking_gain": 0.0,
    }
    source = tmp_path / "variant.yaml"
    source.write_text(yaml.safe_dump(model))
    artifact = create_snapshot(
        tmp_path,
        "interaction",
        {"contract": {"routes": list(p.routes)}},
        {},
        {
            "inputs/training-snapshot.json": snapshot / "snapshot.json",
            "variants/positive-route.yaml": source,
        },
    )
    p = replace(p, interaction_artifact=str(artifact))
    first = predict_des(inputs, p, variant="interaction:positive-route")
    inputs.observed["arr_delay_s"] = 9999
    second = predict_des(inputs, p, variant="interaction:positive-route")
    pd.testing.assert_frame_equal(first, second)
    assert first.engine.eq("simpy").all()
    source_copy = artifact / "variants/positive-route.yaml"
    source_copy.write_text("corrupt")
    with pytest.raises(ValueError, match="SHA"):
        predict_des(inputs, p, variant="interaction:positive-route")
