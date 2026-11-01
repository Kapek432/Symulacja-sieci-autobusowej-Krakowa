import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.cascade_stats import geometric_tail, summarize_cascades


def test_censored_geometric_mle_and_repeated_source_support():
    result = geometric_tail(
        [5, 6, 8], [10, 10, 8], [False, False, True], min_cases=1, min_sources=1
    )
    assert result["status"] == "descriptive_fit" and result["q"] == pytest.approx(2 / 3)
    assert result["n_ended"] == 2 and 0 <= result["ccdf_distance"] <= 1
    repeated = geometric_tail(
        np.full(60, 6), np.full(60, 20), np.zeros(60, bool), source_ids=np.zeros(60)
    )
    assert repeated["status"] == "insufficient_support" and repeated["n_sources"] == 1
    unidentified = geometric_tail(
        [5, 6], [5, 6], [True, True], min_cases=1, min_sources=1
    )
    assert unidentified["status"] == "unidentified_tail"
    with pytest.raises(ValueError):
        geometric_tail([5], [6], [True])


def data(n=30):
    settings = {
        "sources_used": 3,
        "replications_used": n,
        "factors": [0.25, 1.0, 2.0],
        "bootstrap_seed": 3421,
        "bootstrap_resamples": 100,
        "confidence": 0.95,
        "tail_min_size": 5,
        "tail_min_cases": 50,
        "tail_min_sources": 20,
        "tail_bootstrap_valid_fraction": 0.95,
    }
    rows = []
    for day in ["a", "b"]:
        for source in range(3):
            for rep in range(n):
                for m, extra in [(0.25, 3), (1.0, 1), (2.0, 0)]:
                    size = source + rep % 2 + extra
                    rows.append(
                        {
                            "scope": "city",
                            "service_date": day,
                            "source_index": source,
                            "replication": rep,
                            "factor": m,
                            "threshold_s": 30,
                            "size": size,
                            "lines": min(size, 2),
                            "capacity": 20,
                            "boundary_limited": False,
                        }
                    )
    return pd.DataFrame(rows), settings


def test_crossed_bootstrap_preserves_constant_paired_difference():
    samples, settings = data()
    result = summarize_cascades(samples, settings, ["a", "b"])
    pair = result["paired"].query("factor==.25 and metric=='mean_size'").iloc[0]
    assert pair.effect == pytest.approx(2)
    assert pair.ci_low == pytest.approx(2) and pair.ci_high == pytest.approx(2)
    main = result["summary"].query("factor==1 and metric=='mean_size'").iloc[0]
    assert main.ci_low < main.value < main.ci_high
    for broken in [samples.iloc[1:], pd.concat([samples, samples.iloc[:1]])]:
        with pytest.raises(ValueError):
            summarize_cascades(broken, settings, ["a", "b"])


def test_smoke_has_no_scientific_ci_and_zero_sizes_are_kept():
    samples, settings = data(n=1)
    samples[["size", "lines"]] = 0
    result = summarize_cascades(samples, settings, ["a", "b"])
    assert result["summary"].ci_low.isna().all()
    assert result["summary"].query("metric=='p_zero'").value.eq(1).all()
    assert result["ccdf"].probability.eq(0).all()
