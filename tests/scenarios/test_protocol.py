from copy import deepcopy

import pytest
import yaml

from krakbus.scenarios.protocol import load_protocol, replication_seeds


def raw_protocol():
    return {
        "name": "s1",
        "snapshot": "snapshot",
        "registry": "registry",
        "model_mode": "post_route_fit",
        "routes": ["179"],
        "days": ["2026-10-06"],
        "engine": "fast",
        "base_seed": 404,
        "replications": 30,
        "variants": [{"name": "baseline"}, {"name": "half", "layover_factor": 0.5}],
    }


def load(tmp_path, raw):
    path = tmp_path / "scenario.yaml"
    path.write_text(yaml.safe_dump(raw))
    config = tmp_path / "config.yaml"
    config.write_text("scenarios: {}\n")
    return load_protocol(path, config)


def test_full_and_smoke(tmp_path):
    p = load(tmp_path, raw_protocol())
    assert p.replications == 30
    assert len(set(replication_seeds(404, 30))) == 30
    assert replication_seeds(404, 30) == replication_seeds(404, 30)
    raw = raw_protocol() | {"replications": 29}
    with pytest.raises(ValueError):
        load(tmp_path, raw)
    assert load(tmp_path, raw | {"replications": 2, "smoke": True}).replications == 2


@pytest.mark.parametrize(
    "change",
    [
        {"typo": 1},
        {"replications": True},
        {"replications": 0},
        {"base_seed": -1},
        {"routes": ["179", "179"]},
        {"days": ["2026-10-06", "2026-10-06"]},
        {"days": ["not-a-date"]},
        {"name": "../escape"},
        {"smoke": "false"},
        {"variants": [{"name": "baseline"}, {"name": "baseline"}]},
        {"variants": [{"name": "baseline", "layover_factor": 0.5}]},
        {
            "variants": [
                {"name": "baseline"},
                {"name": "bad", "layover_factor": float("nan")},
            ]
        },
        {
            "variants": [
                {"name": "baseline"},
                {"name": "bad", "overrides": {"u.window_s": 30}},
            ]
        },
        {
            "variants": [
                {"name": "baseline"},
                {"name": "bad", "overrides": {"eta.scale_s": True}},
            ]
        },
        {
            "variants": [
                {"name": "baseline"},
                {"name": "bad", "overrides": {"u.rho": 1}},
            ]
        },
        {
            "variants": [
                {"name": "baseline"},
                {"name": "bad", "overrides": {"gamma": 1}},
            ]
        },
    ],
)
def test_reject_invalid(tmp_path, change):
    with pytest.raises((ValueError, TypeError)):
        load(tmp_path, deepcopy(raw_protocol()) | change)


def test_duplicate_nested_yaml_keys_refused(tmp_path):
    path = tmp_path / "scenario.yaml"
    path.write_text(
        yaml.safe_dump(raw_protocol()).replace(
            "layover_factor: 0.5", "layover_factor: 0.5\n  layover_factor: 1.5"
        )
    )
    config = tmp_path / "config.yaml"
    config.write_text("scenarios: {}\n")
    with pytest.raises(ValueError, match="powtórzony klucz"):
        load_protocol(path, config)
    path.write_text(yaml.safe_dump(raw_protocol()))
    config.write_text("scenarios:\n  confidence: 0.95\n  confidence: 0.9\n")
    with pytest.raises(ValueError, match="powtórzony klucz"):
        load_protocol(path, config)
