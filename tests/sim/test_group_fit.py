from dataclasses import asdict
from pathlib import Path

import yaml

from krakbus.calib.group_fit import group_settings, layer_payload
from krakbus.calib.groups import GroupSpace

from .test_calibration_api import context


def test_group_fit_uses_shared_positive_domain_and_exports_pooled_fallback(small_net):
    ctx, _, _ = context(small_net)
    space = GroupSpace({"frequent": ["A"], "regular": ["B"]})
    raw = yaml.safe_load(Path("configs/config.yaml").read_text())["calibration"]
    settings = group_settings(raw, space, ctx.sim_config, 1317)
    assert len(settings["bounds"]) == 16
    assert settings["bounds"]["group.frequent.loop.delta_sd_s"]["low"] == 0.001
    plan = {
        "members": space.members,
        "training_routes": ["A", "B"],
        "excluded_routes": ["X"],
        "assignments": {"A": "frequent", "B": "regular", "X": "regular"},
    }
    payload = layer_payload(ctx.sim_config, plan)
    assert set(payload["groups"]) == {"frequent", "regular", "pooled"}
    assert "u" not in payload["groups"]["frequent"]
    assert payload["groups"]["frequent"] == asdict(ctx.sim_config.model)["routes"].get(
        "A", payload["groups"]["frequent"]
    )
