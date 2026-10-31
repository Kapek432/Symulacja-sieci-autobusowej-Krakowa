from dataclasses import asdict, replace
from pathlib import Path

import pandas as pd
import pytest
import yaml

from krakbus.calib.snapshot import create_snapshot, sha256
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.sim.params import SimConfig
from tests.sim.conftest import DATE, TRIPS, TZ, make_schedule, zero_model


@pytest.fixture
def frozen_workspace(tmp_path):
    cfg = SimConfig(
        {"pilot": ["A"]}, replace(zero_model(), min_travel_s=1.0), "observed", 0
    )
    raw = asdict(cfg)
    raw["periods"] = raw["model"].pop("periods")
    model = tmp_path / "model.yaml"
    model.write_text(yaml.safe_dump(raw))
    split = {
        "calib": ["2026-10-12", "2026-10-13"],
        "valid": [DATE, "2026-10-15"],
        "excluded": [],
    }
    base = build_network(index_schedule(make_schedule(TRIPS)), DATE, TZ)

    def tables(days):
        out = {}
        info = {}
        for day in days:
            net = replace(base, service_date=day)
            info[day] = {"day_start": net.day_start}
            for name, frame in [
                ("trips", net.trips.reset_index()),
                ("stop_times", net.stop_times),
                ("segments", net.segments.reset_index()),
            ]:
                out[f"network/{day}/{name}.parquet"] = frame
        return out, info

    t, info = tables(split["calib"])
    t["boundary.parquet"] = pd.DataFrame(
        [
            {"service_date": d, "trip_id": tid, "arr_delay_s": 42.0}
            for d in split["calib"]
            for tid in base.trips.index
        ]
    )
    train = create_snapshot(
        tmp_path,
        "training",
        {"split": split, "networks": info, "routes": ["A", "B"]},
        t,
        {},
    )
    t, info = tables(split["valid"])
    t["observed.parquet"] = pd.DataFrame({"irrelevant_observation": [999.0]})
    valid = create_snapshot(
        tmp_path,
        "evaluation",
        {"split": split, "networks": info, "routes": ["A", "B"], "partition": "valid"},
        t,
        {"training-snapshot.json": train / "snapshot.json"},
    )
    return train, valid, model


def source(paths):
    from krakbus.scenarios.protocol import FrozenModelSource

    train, valid, model = paths
    return FrozenModelSource(
        valid,
        model,
        "reference",
        sha256(train / "snapshot.json"),
        sha256(valid / "snapshot.json"),
        sha256(model),
    )


def test_frozen_source_uses_separate_validation_networks(frozen_workspace):
    from krakbus.scenarios.frozen_inputs import load_frozen_source

    data, cfg, origins = load_frozen_source(
        frozen_workspace[0], source(frozen_workspace), ("A",), (DATE,)
    )
    assert set(data.networks) == {DATE}
    assert set(data.plan.route_id) == {"A"}
    assert set(data.boundary.table.service_date) == {"2026-10-12", "2026-10-13"}
    assert set(data.boundary.table.end_delay_s) == {42.0}
    assert cfg.model.min_travel_s == 1.0
    assert origins["A"] == "frozen_file:reference"


def test_training_parent_and_model_sha_mismatch_refused(frozen_workspace):
    from krakbus.scenarios.frozen_inputs import load_frozen_source

    paths = frozen_workspace
    with pytest.raises(ValueError, match="SHA"):
        load_frozen_source(
            paths[0], replace(source(paths), model_sha="0" * 64), ("A",), (DATE,)
        )
    # An intact but unrelated training manifest is still an invalid parent.
    parent = create_snapshot(
        paths[0].parent, "other-parent", {"different": True}, {}, {}
    )
    with pytest.raises(ValueError, match="trening|rodzic"):
        load_frozen_source(
            parent,
            replace(source(paths), training_sha=sha256(parent / "snapshot.json")),
            ("A",),
            (DATE,),
        )


def test_evaluation_observations_do_not_drive_boundary(frozen_workspace, tmp_path):
    from krakbus.scenarios.frozen_inputs import load_frozen_source
    from tests.validation.conftest import amended_snapshot

    paths = frozen_workspace
    first, _, _ = load_frozen_source(paths[0], source(paths), ("A",), (DATE,))
    changed = amended_snapshot(
        paths[1],
        tmp_path / "changed",
        change_table=lambda name, frame: (
            frame * 0 if name == "observed.parquet" else frame
        ),
    )
    spec = replace(
        source(paths),
        evaluation_snapshot=changed,
        evaluation_sha=sha256(changed / "snapshot.json"),
    )
    second, _, _ = load_frozen_source(paths[0], spec, ("A",), (DATE,))
    pd.testing.assert_frame_equal(first.boundary.table, second.boundary.table)
    pd.testing.assert_frame_equal(first.plan, second.plan)


def test_frozen_protocol_excludes_registry_and_legacy_interventions(frozen_workspace):
    from krakbus.scenarios.protocol import ScenarioProtocol, Variant

    args = {
        "name": "test",
        "snapshot": frozen_workspace[0],
        "registry": None,
        "model_mode": "frozen_file",
        "routes": ("A",),
        "days": (DATE,),
        "engine": "operational",
        "base_seed": 1,
        "replications": 1,
        "variants": (Variant("baseline"),),
        "smoke": True,
        "frozen_model": source(frozen_workspace),
    }
    p = ScenarioProtocol(**args)
    with pytest.raises(ValueError):
        replace(p, registry=Path("registry"))
    with pytest.raises(ValueError):
        replace(p, engine="fast")
    with pytest.raises(ValueError):
        replace(p, variants=(Variant("baseline"), Variant("half", 0.5)))


@pytest.mark.parametrize(
    "label,provenance", [("reference", "f" * 64), ("candidate", None)]
)
def test_model_training_provenance_must_match(frozen_workspace, label, provenance):
    from krakbus.scenarios.frozen_inputs import load_frozen_source

    train, _, model = frozen_workspace
    raw = yaml.safe_load(model.read_text())
    if provenance is not None:
        raw["provenance"] = {"training_snapshot_sha256": provenance}
    model.write_text(yaml.safe_dump(raw))
    spec = replace(source(frozen_workspace), label=label)
    with pytest.raises(ValueError, match="pochodzenie|provenance"):
        load_frozen_source(train, spec, ("A",), (DATE,))


def test_candidate_accepts_matching_training_provenance(frozen_workspace):
    from krakbus.scenarios.frozen_inputs import load_frozen_source

    train, _, model = frozen_workspace
    raw = yaml.safe_load(model.read_text())
    raw["provenance"] = {"training_snapshot_sha256": sha256(train / "snapshot.json")}
    model.write_text(yaml.safe_dump(raw))
    load_frozen_source(
        train, replace(source(frozen_workspace), label="candidate"), ("A",), (DATE,)
    )
