from dataclasses import asdict
from pathlib import Path

import pytest
import yaml

from krakbus.calib.batch import fit_route
from krakbus.calib.route_api import CalibrationAPI

from .test_calibration_api import context
from .test_registry import registry


def test_batch_optimizes_only_local_coefficients_and_has_low_n_fallback(
    small_net, tmp_path
):
    ctx, _, frozen = context(small_net)
    reg = registry(tmp_path)
    raw = yaml.safe_load(Path("configs/config.yaml").read_text())["calibration"]
    raw["batch"]["default_trials"] = 2
    raw["batch"]["min_observed_events"] = 1
    with CalibrationAPI(ctx, frozen=frozen) as api:
        result = fit_route(api, reg, "A", tmp_path / "fit", raw, {"test": True})
        assert result["status"] == "ok"
        from krakbus.sim.params import load_sim_config

        fitted = load_sim_config(tmp_path / "fit/best.yaml")
        assert asdict(fitted.model.u) == asdict(reg.base.model.u)
        assert fitted.model.day_effect_sd_s == reg.base.model.day_effect_sd_s
        assert fitted.model.gamma == reg.base.model.gamma
        low = {**raw, "batch": {**raw["batch"], "min_observed_events": 10**9}}
        result = fit_route(api, reg, "A", tmp_path / "low", low, {"test": True})
        assert result["status"] == "low_n"
        assert not (tmp_path / "low/study.sqlite3").exists()
        with pytest.raises(ValueError, match="leave-line-out"):
            fit_route(api, reg, "X", tmp_path / "no", raw, {})
