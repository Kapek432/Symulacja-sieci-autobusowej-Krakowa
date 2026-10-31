import numpy as np
import pandas as pd

from tests.sim.operational_fixtures import operational_net


def test_distribution_comparison_uses_only_common_good_keys():
    from krakbus.scenarios.chronology_baseline import compare_routes

    net = operational_net(starts=(25200,), offsets=tuple(range(0, 1920, 60)))
    n = len(net.stop_times)
    obs = net.stop_times[["trip_id", "stop_sequence"]].copy()
    obs["service_date"] = net.service_date
    obs["arr_delay_s"] = 0.0
    obs.loc[obs.stop_sequence.gt(30), "arr_delay_s"] = np.nan
    # Bardzo duże wartości poza wsparciem nie mogą zmieniać porównania.
    legacy = np.full(n, 10.0)
    legacy[-2:] = 99999
    chronological = np.full(n, 20.0)
    chronological[-2:] = 99999
    out = compare_routes(net, np.array([0]), legacy, chronological, obs, {"A": "route"})
    assert out.n.item() == 30 and out.n_planned.item() == 32
    assert out.legacy_median_s.item() == 10 and out.chronological_p90_s.item() == 20
    obs.loc[0, "arr_delay_s"] = np.nan
    out = compare_routes(net, np.array([0]), legacy, chronological, obs, {"A": "route"})
    assert out.n.item() == 29 and pd.isna(out.chronological_median_s.item())


def test_night_route_without_daytime_support_retains_explicit_empty_row():
    from krakbus.scenarios.chronology_baseline import compare_routes

    net = operational_net(starts=(90000,))
    obs = pd.DataFrame(
        columns=["service_date", "trip_id", "stop_sequence", "arr_delay_s"]
    )
    result = compare_routes(
        net, np.array([0]), np.zeros(3), np.zeros(3), obs, {"A": "group:pooled"}
    )
    assert len(result) == 1
    assert (
        result.route_id.item() == "A"
        and result.n.item() == 0
        and result.n_planned.item() == 0
    )
    assert pd.isna(result.coverage.item()) and pd.isna(
        result.chronological_median_s.item()
    )
