from dataclasses import asdict

import numpy as np
import pandas as pd
import pytest

from krakbus.calib.fit import RouteSpace
from krakbus.calib.groups import GroupSpace, group_plan, route_descriptors
from krakbus.sim.params import load_sim_config


def test_group_threshold_uses_only_training_schedule_and_not_holdout_metadata():
    features = pd.DataFrame({"median_headway_s": [600., 1200., 1800., 300., np.nan]}, index=["A", "B", "C", "validation", "sparse"])
    plan = group_plan(features, ["A", "B", "C"], ["validation"])
    assert plan["cutoff_s"] == 1200
    assert plan["assignments"]["validation"] == "frequent"
    assert plan["assignments"]["sparse"] == "pooled"
    assert plan["members"] == {"frequent": ["A", "B"], "regular": ["C"]}
    features.loc["validation", "median_headway_s"] = 5000
    assert group_plan(features, ["A", "B", "C"], ["validation"])["cutoff_s"] == 1200
    with pytest.raises(ValueError, match="walidacyj"):
        group_plan(features, ["A", "validation"], ["validation"])


def test_group_projection_uses_medians_and_preserves_frozen_globals():
    cfg = load_sim_config()
    for route, scale in [("179", 10.), ("169", 30.), ("174", 50.)]:
        space = RouteSpace(route)
        values = space.values(cfg)
        cfg = space.apply(cfg, {**values, "eta.scale_s": scale})
    groups = GroupSpace({"frequent": ("179", "169"), "regular": ("174",)}, ("194",))
    values = groups.values(cfg)
    assert values["group.frequent.eta.scale_s"] == 20
    projected = groups.apply(cfg, values)
    assert projected.model.routes["179"].eta.scale_s == 20
    assert projected.model.routes["169"].eta.scale_s == 20
    assert projected.model.routes["174"].eta.scale_s == 50
    assert projected.model.u == cfg.model.u
    assert projected.model.day_effect_sd_s == cfg.model.day_effect_sd_s
    assert projected.model.gamma == cfg.model.gamma
    assert asdict(groups.apply(projected, groups.values(projected))) == asdict(projected)
    assert cfg.model.routes["179"].eta.scale_s == 10
    with pytest.raises(ValueError):
        GroupSpace({"bad": ("194",)}, ("194",))
    with pytest.raises(ValueError):
        GroupSpace({"a": ("179",), "b": ("179",)}, ())


def test_frequency_features_use_gtfs_direction_and_keep_sparse_routes(small_net):
    features = route_descriptors({small_net.service_date: small_net})
    assert features.loc["A", "median_headway_s"] == 4800
    assert features.loc["A", "median_duration_s"] == 900
    assert features.loc["A", "n_trips"] == 3
    assert features.loc["B", "n_trips"] == 2
    assert np.isnan(features.loc["B", "median_headway_s"])
