"""Tworzy lokalną bazę pilotażu z równaniem chronologicznym."""

import shutil
import sys
from pathlib import Path

import yaml

from krakbus.calib.snapshot import verify_snapshot

root = Path(sys.argv[1]).resolve()
source = root / "scaleout-remaining-v1/registry"
verify_snapshot(source)
target = root / "chronological-pilot-v1/registry"
target.mkdir(parents=True)
raw = yaml.safe_load((source / "global.yaml").read_text())
raw["model"]["min_travel_s"] = 1.0
(target / "global.yaml").write_text(yaml.safe_dump(raw, sort_keys=False))
shutil.copyfile(source / "groups.yaml", target / "groups.yaml")
