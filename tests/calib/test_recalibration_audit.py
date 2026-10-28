"""Regresje diagnostyki raportu: kanoniczne dane i naruszenia chronologii."""

import importlib.util

import pandas as pd
import pytest

from krakbus.calib.summary import Settings, prepare_support
from krakbus.config import ROOT

from .test_summary import sample

spec = importlib.util.spec_from_file_location(
    "audit_recalibration179", ROOT / "tools/calibration/audit_recalibration179.py"
)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_canonical_observed_distribution_needs_no_timestamps():
    events, plan, chains = sample()
    support = prepare_support(events, plan, chains, Settings(min_n=1))
    assert "arr_ts" not in support.observed
    result = audit.distributions(support.observed, support)
    assert result["n_arrivals"] == 6
    assert result["delay_quantiles_s"]["0.5"] == 17.5
    features = {row["feature"]: row["value"] for row in result["features"]}
    assert features["segment/179/poza/q0.5"] == 10
    assert features["loop/179/0/absorption"] == 35


def test_distribution_rejects_lost_observed_key():
    events, plan, chains = sample()
    support = prepare_support(events, plan, chains, Settings(min_n=1))
    with pytest.raises(ValueError, match="klucze"):
        audit.distributions(events.iloc[1:], support)


def test_chronology_detects_overlap_and_counts_floor():
    events = pd.DataFrame(
        {
            "service_date": ["d"] * 4,
            "trip_id": ["a", "a", "b", "b"],
            "stop_sequence": [1, 2, 1, 2],
            "vehicle_id": ["v"] * 4,
            "arr_s": [0, 1, 2, 4],
            "dep_s": [0, 1, 2, 4],
            "arr_ts": [0, 1, 0.5, 2.5],
            "dep_ts": [0, 1, 0.5, 2.5],
        }
    )
    result = audit.chronology(events)
    assert result["segments"] == 2
    assert result["at_1s"] == 1
    assert result["below_1s"] == 0
    assert result["block_pairs"] == 1
    assert result["block_overlap"] == 1
