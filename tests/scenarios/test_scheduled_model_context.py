"""Nowe scenariusze wymagają jawnej, zgodnej tożsamości modelu."""

from dataclasses import replace

import pytest

from krakbus.scenarios import threshold_inputs
from tests.sim.conftest import zero_model


def test_scheduled_context_accepts_only_explicit_matching_new_policy():
    raw = {
        "model": {
            "revision": "scheduled-start-v2",
            "min_travel_s": 1.0,
            "not_before_schedule": True,
        }
    }
    model = zero_model(min_travel_s=1.0)
    threshold_inputs._check_model_context(raw, model)
    for changed in [
        replace(model, not_before_schedule=False),
        replace(model, min_travel_s=None),
        replace(model, min_travel_s=2.0),
        replace(model, gamma=1.0),
    ]:
        with pytest.raises(ValueError, match="kontekst"):
            threshold_inputs._check_model_context(raw, changed)


def test_historical_context_does_not_silently_accept_new_minimum():
    with pytest.raises(ValueError, match="kontekst"):
        threshold_inputs._check_model_context(
            {"model": {}}, zero_model(min_travel_s=1.0)
        )
    with pytest.raises(ValueError, match="kontekst"):
        threshold_inputs._check_model_context(
            {"model": {}}, zero_model(min_travel_s=None)
        )
    threshold_inputs._check_model_context(
        {"model": {}}, zero_model(min_travel_s=None, not_before_schedule=False)
    )
