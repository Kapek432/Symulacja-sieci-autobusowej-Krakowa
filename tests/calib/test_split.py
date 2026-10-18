import pandas as pd
import pytest

from krakbus.calib.split import propose, save_split


def registry(extra=()):
    dates = ["2026-10-05", "2026-10-06", "2026-10-07", *extra]
    return pd.DataFrame({"service_date": dates, "status": ["complete"] * len(dates)})


def generations(days):
    return pd.Series("g1", index=days.service_date)


def test_refresh_keeps_training_and_promotes_new_complete_only():
    r = registry()
    first = propose(r, generations(r), set())
    r = registry(["2026-10-08", "2026-10-10"])
    updated = propose(r, generations(r), set(), parent=first)
    assert updated["calib"] == first["calib"]
    assert updated["valid"] == sorted(first["valid"] + ["2026-10-08"])
    assert "2026-10-10" not in updated["calib"] + updated["valid"]
    assert updated["parent_id"] == first["split_id"]
    assert propose(r, generations(r), set(), parent=updated) == updated


def test_extend_protects_existing_holdout_and_rejects_incomplete():
    r = registry()
    first = propose(r, generations(r), set())
    with pytest.raises(ValueError, match="valid"):
        propose(r, generations(r), set(), parent=first, extend=first["valid"])
    r = registry(["2026-10-08"])
    child = propose(r, generations(r), set(), parent=first, extend=["2026-10-08"])
    assert child["calib"] == sorted(first["calib"] + ["2026-10-08"])
    r.loc[r.service_date == "2026-10-08", "status"] = "provisional"
    with pytest.raises(ValueError):
        propose(r, generations(r), set(), parent=first, extend=["2026-10-08"])
    with pytest.raises(ValueError):
        propose(r.iloc[:1], generations(r), set(), parent=first)


def test_version_immutable_and_activation_explicit(tmp_path):
    r = registry()
    split = propose(r, generations(r), set())
    save_split(split, tmp_path, activate=False)
    assert not (tmp_path / "days_split.yaml").exists()
    save_split(split, tmp_path, activate=True)
    original = (tmp_path / "days_split.yaml").read_bytes()
    save_split(split, tmp_path, activate=True)
    assert (tmp_path / "days_split.yaml").read_bytes() == original
    changed = dict(split, calib=["2026-10-05"])
    with pytest.raises(ValueError):
        save_split(changed, tmp_path, activate=True)
