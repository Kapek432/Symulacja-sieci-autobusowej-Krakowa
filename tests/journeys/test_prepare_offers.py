import json
import runpy
from pathlib import Path

import pytest
import yaml

from krakbus.journeys.codec import read_timetable
from krakbus.journeys.inputs import file_sha
from tests.journeys.full_fixture import full_protocol

TOOL = Path(__file__).resolve().parents[2] / "tools/journeys/prepare_offers.py"


def test_preparation_cli_preserves_raw_flags_and_all_variants(tmp_path, monkeypatch):
    _, p = full_protocol(tmp_path, monkeypatch)
    spec = {
        "schema": "s83-preparation-v1",
        "s6_run": p["s6_run"],
        "days": p["days"],
        "sources": {
            day: {
                ns: {"path": path, "sha256": file_sha(path)}
                for ns, path in sources.items()
            }
            for day, sources in p["sources"].items()
        },
    }
    path = tmp_path / "prepare.yaml"
    path.write_text(yaml.safe_dump(spec))
    main = runpy.run_path(str(TOOL))["main"]
    output = tmp_path / "prepared"
    args = [
        "--spec",
        str(path),
        "--config",
        str(tmp_path / "config.yaml"),
        "--output",
        str(output),
    ]
    main(args)
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["full_comparison_ready"] is False
    assert len(manifest["datasets"]) == 3
    for variants in manifest["datasets"].values():
        assert set(variants) == {"baseline", "new_line", "strengthening"}
        baseline, _ = read_timetable(Path(variants["baseline"]))
        original = next(t for t in baseline.trips if t.trip_id == "A:t")
        assert not original.stops[0].pickup
        assert not original.stops[-1].dropoff
        strengthened, blocks = read_timetable(Path(variants["strengthening"]))
        extra = next(t for t in strengthened.trips if t.trip_id == "A:extra-strength")
        assert [s.pickup for s in extra.stops] == [s.pickup for s in original.stops]
        assert blocks
    with pytest.raises(FileExistsError):
        main(args)
    spec["sources"][p["days"][0]]["A"]["sha256"] = "0" * 64
    path.write_text(yaml.safe_dump(spec))
    with pytest.raises(ValueError, match="SHA"):
        main(
            [
                "--spec",
                str(path),
                "--config",
                str(tmp_path / "config.yaml"),
                "--output",
                str(tmp_path / "bad"),
            ]
        )


def test_zero_headway_is_not_silently_replaced_by_default(tmp_path, monkeypatch):
    _, p = full_protocol(tmp_path, monkeypatch)
    spec = {
        "schema": "s83-preparation-v1",
        "s6_run": p["s6_run"],
        "days": p["days"],
        "sources": {
            day: {
                ns: {"path": path, "sha256": file_sha(path)}
                for ns, path in sources.items()
            }
            for day, sources in p["sources"].items()
        },
    }
    path = tmp_path / "prepare.yaml"
    path.write_text(yaml.safe_dump(spec))
    with pytest.raises(ValueError, match="odstęp"):
        runpy.run_path(str(TOOL))["main"](
            [
                "--spec",
                str(path),
                "--config",
                str(tmp_path / "config.yaml"),
                "--headway-s",
                "0",
                "--output",
                str(tmp_path / "zero"),
            ]
        )
