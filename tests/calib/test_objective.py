import numpy as np
import pandas as pd
import pytest

from krakbus.calib.objective import FrozenObjective, freeze_objective, resample_days
from krakbus.calib.summary import Settings, Support


def test_weighted_distance_is_fixed_and_missing_values_rejected():
    features = pd.DataFrame(
        {"value": [10.0, 0.5], "scale": [5.0, 0.1], "weight": [0.5, 0.5]},
        index=["segment/179/poza/q0.5", "chain/179/correlation"],
    )
    objective = FrozenObjective(features)
    assert objective.distance(features[["value"]]) == 0
    changed = features[["value"]].copy()
    changed["value"] = [15.0, 0.7]
    assert objective.distance(changed) == pytest.approx(1.5)
    with pytest.raises(ValueError):
        objective.distance(changed.iloc[:1])
    changed.iloc[0, 0] = np.nan
    with pytest.raises(ValueError):
        objective.distance(changed)


def tiny_support():
    observations, segments = [], []
    for day, delta in [("2026-10-05", 10.0), ("2026-10-06", 30.0)]:
        for seq in [1, 2]:
            observations.append(
                {
                    "service_date": day,
                    "trip_id": "a",
                    "stop_sequence": seq,
                    "vehicle_id": "v",
                    "arr_delay_s": delta if seq == 2 else 0.0,
                    "dep_delay_s": 0.0,
                }
            )
        segments.append(
            {
                "service_date": day,
                "trip_id": "a",
                "stop_sequence": 1,
                "next_sequence": 2,
                "route_id": "179",
                "stop_id": "a",
                "to_stop": "b",
                "dep_s": 1.0,
                "period": "poza",
                "window": 0,
            }
        )
    loops = pd.DataFrame(
        columns=[
            "service_date",
            "trip_id",
            "next_trip_id",
            "end_sequence",
            "start_sequence",
            "route_id",
            "reserve_s",
            "bin",
        ]
    )
    return Support(
        pd.DataFrame(observations), pd.DataFrame(segments), loops, Settings(min_n=1), {}
    )


def test_resampling_replicates_entire_days_with_unique_keys():
    support = tiny_support()
    boot = resample_days(support, ["2026-10-06", "2026-10-06"])
    assert len(boot.observed) == 4
    assert boot.observed.service_date.nunique() == 2
    assert set(boot.observed.arr_delay_s) == {0.0, 30.0}
    assert not boot.observed.duplicated(
        ["service_date", "trip_id", "stop_sequence"]
    ).any()
    assert len(boot.segments) == 2


def test_bootstrap_scales_are_repeatable_and_weights_sum_per_family():
    kwargs = {
        "n_bootstrap": 30,
        "seed": 7,
        "min_valid_fraction": 0.8,
        "scale_floors": {"s": 5.0, "fraction": 0.05, "correlation": 0.05},
        "family_weights": {"segment": 2.0, "chain": 1.0, "loop": 1.0, "u": 1.0},
    }
    first = freeze_objective(tiny_support(), **kwargs)
    second = freeze_objective(tiny_support(), **kwargs)
    pd.testing.assert_frame_equal(first.features, second.features)
    assert first.features.weight.sum() == pytest.approx(1)
    assert first.features.scale.min() >= 5
    assert first.features.loc["segment/179/poza/q0.5", "value"] == 20


def test_families_keep_equal_mass_despite_different_feature_counts():
    support = tiny_support()
    support.loops = pd.DataFrame(
        [
            {
                "service_date": day,
                "trip_id": "a",
                "next_trip_id": "a",
                "end_sequence": 2,
                "start_sequence": 1,
                "route_id": "179",
                "reserve_s": 300.0,
                "bin": 0,
            }
            for day in ["2026-10-05", "2026-10-06"]
        ]
    )
    objective = freeze_objective(
        support,
        n_bootstrap=10,
        seed=1,
        min_valid_fraction=0.8,
        scale_floors={"s": 5, "fraction": 0.05, "correlation": 0.05},
        family_weights={"segment": 1.0, "loop": 1.0, "chain": 1.0, "u": 1.0},
    )
    mass = objective.features.groupby("family").weight.sum()
    assert mass["segment"] == pytest.approx(0.5)
    assert mass["loop"] == pytest.approx(0.5)
