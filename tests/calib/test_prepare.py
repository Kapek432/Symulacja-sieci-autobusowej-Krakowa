import json

import pandas as pd
import pytest
import yaml

from krakbus.calib.prepare import main


def workspace(tmp_path):
    from krakbus.config import DEFAULT_CONFIG

    raw = yaml.safe_load(DEFAULT_CONFIG.read_text())
    processed = tmp_path / "processed"
    raw["data"]["processed_dir"] = str(processed)
    raw["days"]["special_days_file"] = str(tmp_path / "special.yaml")
    raw["days"]["split_file"] = str(tmp_path / "days_split.yaml")
    (tmp_path / "special.yaml").write_text("days: []")
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump(raw))
    dates = ["2026-10-05", "2026-10-06", "2026-10-07"]
    processed.mkdir()
    pd.DataFrame({"service_date": dates, "status": "complete"}).to_csv(
        processed / "days.csv", index=False
    )
    for kind in ["events", "chains"]:
        (processed / kind).mkdir()
        for d in dates:
            pd.DataFrame(
                {"service_date": [d], "service_id": ["generation_1"]}
            ).to_parquet(processed / kind / f"{d}.parquet")
    (processed / "manifest.json").write_text(
        json.dumps({"days": {d: {"fingerprint": "fp"} for d in dates}})
    )
    return config


def test_preview_writes_nothing_and_freeze_is_idempotent(tmp_path):
    config = workspace(tmp_path)
    before = sorted(p for p in tmp_path.rglob("*"))
    main(["--config", str(config)])
    assert sorted(p for p in tmp_path.rglob("*")) == before
    main(["--config", str(config), "--freeze"])
    split = tmp_path / "days_split.yaml"
    content = split.read_bytes()
    main(["--config", str(config), "--freeze"])
    assert split.read_bytes() == content
    assert len(list((tmp_path / "calib/splits").glob("*.yaml"))) == 1


def test_missing_file_is_not_silently_skipped(tmp_path):
    config = workspace(tmp_path)
    (tmp_path / "processed/chains/2026-10-05.parquet").unlink()
    with pytest.raises(FileNotFoundError):
        main(["--config", str(config)])
    assert not (tmp_path / "days_split.yaml").exists()


def test_refresh_preview_then_explicit_new_version(tmp_path):
    config = workspace(tmp_path)
    main(["--config", str(config), "--freeze"])
    path = tmp_path / "days_split.yaml"
    old = yaml.safe_load(path.read_text())
    processed = tmp_path / "processed"
    registry = pd.read_csv(processed / "days.csv")
    registry.loc[len(registry)] = ["2026-10-08", "complete"]
    registry.to_csv(processed / "days.csv", index=False)
    for kind in ["events", "chains"]:
        pd.DataFrame(
            {"service_date": ["2026-10-08"], "service_id": ["generation_1"]}
        ).to_parquet(processed / kind / "2026-10-08.parquet")
    manifest = json.loads((processed / "manifest.json").read_text())
    manifest["days"]["2026-10-08"] = {"fingerprint": "fp-new"}
    (processed / "manifest.json").write_text(json.dumps(manifest))
    main(["--config", str(config), "--dry-run"])
    assert yaml.safe_load(path.read_text()) == old
    main(["--config", str(config), "--refresh"])
    new = yaml.safe_load(path.read_text())
    assert new["calib"] == old["calib"]
    assert new["valid"] == old["valid"] + ["2026-10-08"]
    assert new["parent_id"] == old["split_id"]
    assert len(list((tmp_path / "calib/splits").glob("*.yaml"))) == 2
