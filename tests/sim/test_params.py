from pathlib import Path

import pytest
import yaml

from krakbus.sim.params import DEFAULT_SIM_CONFIG, OFF_PEAK, load_sim_config


def test_default_config_loads() -> None:
    cfg = load_sim_config()
    assert cfg.scopes["pilot"] == ["179"]
    assert cfg.scopes["city"] is None
    assert cfg.model.u.spatial == "independent"
    assert cfg.model.gamma == 0.0
    assert OFF_PEAK in cfg.model.drift_s_per_min
    assert cfg.boundary in ("observed", "delta")


def test_unknown_spatial_is_rejected(tmp_path: Path) -> None:
    text = DEFAULT_SIM_CONFIG.read_text(encoding="utf-8")
    bad = tmp_path / "sim.yaml"
    bad.write_text(
        text.replace("spatial: independent", "spatial: neighbors"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="spatial"):
        load_sim_config(bad)


def test_chronology_is_opt_in_and_configurable(tmp_path):
    assert load_sim_config().model.min_travel_s is None
    path = tmp_path / "sim.yaml"
    raw = yaml.safe_load(DEFAULT_SIM_CONFIG.read_text())
    raw["model"]["min_travel_s"] = 1.0
    path.write_text(yaml.safe_dump(raw))
    assert load_sim_config(path).model.min_travel_s == 1
