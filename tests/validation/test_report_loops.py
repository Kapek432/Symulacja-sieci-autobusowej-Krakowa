import pandas as pd

from krakbus.validation.report_loops import loop_curves


def test_loop_curve_weights_days_equally_and_keeps_reserve_bins():
    frame = pd.DataFrame(
        {
            "service_date": ["a", "a", "b"],
            "route_id": ["179"] * 3,
            "cohort": ["valid"] * 3,
            "variant": ["m3"] * 3,
            "source": ["simulated"] * 3,
            "replication": [1, 1, 1],
            "end_delay_s": [100.0] * 3,
            "reserve_s": [600.0] * 3,
            "absorption_s": [0.0, 0.0, 100.0],
        }
    )
    result = loop_curves(frame)
    assert result.absorption_s.tolist() == [50.0]
    assert result.n_days.tolist() == [2]
    assert result.n_pairs.tolist() == [3]
