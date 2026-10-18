from dataclasses import asdict

import pandas as pd
import pytest

from krakbus.calib.interaction_fit import GammaSpace, InteractionContext
from krakbus.sim.interactions import InteractionPolicy

from .test_calibration_api import context


def test_gamma_space_keeps_all_nuisance_parameters_fixed(small_net):
    base, _, _ = context(small_net)
    space = GammaSpace()
    assert space.values(base.sim_config) == {"gamma": 0.0}
    changed = space.apply(base.sim_config, {"gamma": 0.02})
    before, after = asdict(base.sim_config.model), asdict(changed.model)
    assert after.pop("gamma") == 0.02
    before.pop("gamma")
    assert after == before
    with pytest.raises(ValueError):
        space.apply(base.sim_config, {"eta.scale_s": 10.0})


def test_interaction_context_matches_baseline_and_records_simpy_diagnostics(small_net):
    base, _, _ = context(small_net)
    ctx = InteractionContext(base, InteractionPolicy("stop", 20.0, 0.0))
    expected = base.evaluate(base.sim_config, [101, 202, 303])
    pd.testing.assert_frame_equal(
        ctx.evaluate(base.sim_config, [101, 202, 303]), expected, check_exact=True
    )
    simulated = ctx.evaluate_engine(base.sim_config, [101, 202, 303], "simpy")
    pd.testing.assert_frame_equal(
        simulated, expected, check_exact=False, atol=1e-6, rtol=0
    )
    assert len(ctx.last_diagnostics) == 3
    assert set(ctx.last_diagnostics.engine) == {"simpy"}
    active = GammaSpace().apply(base.sim_config, {"gamma": 0.02})
    ctx.evaluate(active, [101])
    assert set(ctx.last_diagnostics.engine) == {"simpy"}
