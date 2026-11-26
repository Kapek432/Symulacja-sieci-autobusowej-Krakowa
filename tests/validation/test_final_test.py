"""Sprawdza zamrożony wybór przed otwarciem danych TEST."""

import importlib.util
from copy import deepcopy
from pathlib import Path

import pytest


def test_guard_requires_identical_decision_and_disjoint_test_days(monkeypatch):
    import sys
    from types import SimpleNamespace

    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_test.py"
    monkeypatch.setitem(
        sys.modules, "run_final_selection", SimpleNamespace(compare=None, ranking=None)
    )
    spec = importlib.util.spec_from_file_location("final_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    cohorts = {
        "calib": ["2026-10-05"],
        "selection": ["2026-10-26"],
        "test": ["2026-11-07"],
        "special_test": ["2026-11-11"],
    }
    decision = {
        "chosen_des_variant": "m3",
        "selection_days": cohorts["selection"],
        "seeds": [1, 2],
        "test_outcomes_used": False,
    }
    selection = {"days": cohorts["selection"], "seeds": [1, 2]}
    assert module.validate_decision(decision, decision, selection, cohorts) == {
        "2026-11-07": "test",
        "2026-11-11": "special_test",
    }
    changed = {**decision, "chosen_des_variant": "no_u"}
    with pytest.raises(ValueError, match="zamrożonego"):
        module.validate_decision(changed, decision, selection, cohorts)
    overlap = deepcopy(cohorts)
    overlap["test"] = cohorts["selection"]
    with pytest.raises(ValueError, match="nakładające"):
        module.validate_decision(decision, decision, selection, overlap)
    with pytest.raises(ValueError, match="protokół"):
        module.validate_decision(
            decision, decision, {**selection, "seeds": [3]}, cohorts
        )
