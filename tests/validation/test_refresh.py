import pandas as pd

from krakbus.validation.refresh import cohort_days


def test_new_complete_days_are_oot_and_weekends_remain_separate():
    split = {"calib": ["2026-10-13"], "valid": ["2026-10-14"], "excluded": []}
    registry = pd.DataFrame(
        {
            "service_date": [
                "2026-10-13",
                "2026-10-14",
                "2026-10-15",
                "2026-10-16",
                "2026-10-17",
                "2026-10-18",
            ],
            "status": [
                "complete",
                "complete",
                "complete",
                "complete",
                "complete",
                "provisional",
            ],
        }
    )
    result = cohort_days(registry, split, {"2026-10-16"})
    assert result == {
        "valid": ["2026-10-14"],
        "out_of_time": ["2026-10-15"],
        "weekend": ["2026-10-17"],
        "special": ["2026-10-16"],
    }
