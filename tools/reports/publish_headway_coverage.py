"""Przenosi zweryfikowane podsumowanie #21 i trzy figury do dokumentacji."""

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT

FIGURES = ["coverage_by_headway", "observed_gaps", "dwell_by_headway"]


def main():
    """Publikuje małe agregaty i figury, pozostawiając dane jednostkowe lokalnie."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    if Path(args.name).name != args.name or args.name in (".", ".."):
        raise ValueError("name musi być pojedynczą nazwą pliku")
    manifest_path = args.audit / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    for name, digest in manifest["output_sha256"].items():
        path = args.audit / name
        if (
            not path.resolve().is_relative_to(args.audit.resolve())
            or sha256(path) != digest
        ):
            raise ValueError(f"niespójny plik audytu: {name}")
    gaps = pd.read_parquet(args.audit / "observed_gaps.parquet")
    actual = pd.read_csv(args.audit / "by_actual_headway.csv")
    actual = actual.groupby("headway_bin", sort=False)[
        ["n_visits", "n_reports", "n_status1"]
    ].sum()
    actual["status1_share"] = actual.n_status1 / actual.n_reports.replace(
        0, float("nan")
    )
    summary = {
        key: manifest[key]
        for key in [
            "schema_version",
            "issue",
            "days",
            "routes",
            "timezone",
            "settings",
            "quality",
            "base_commit",
            "packages",
            "summary",
            "by_day",
            "code_sha256",
        ]
    }
    summary.update(
        audit=str(args.audit),
        manifest_sha256=sha256(manifest_path),
        input_files=len(manifest["input_sha256"]),
        publisher_sha256=sha256(Path(__file__)),
        n_routes=pd.read_csv(args.audit / "by_route_period.csv").route_id.nunique(),
        by_headway=json.loads(
            pd.read_csv(args.audit / "by_headway.csv").to_json(
                orient="records", double_precision=15
            )
        ),
        by_actual_headway=json.loads(
            actual.reset_index().to_json(orient="records", double_precision=15)
        ),
        output_sha256=manifest["output_sha256"],
    )
    summary["observed_gap_cohorts"] = {
        name: {
            "n": len(d),
            "median_headway_s": None
            if d.empty
            else float(d.observed_headway_s.median()),
        }
        for name, d in [
            ("no_missing", gaps.loc[gaps.skipped_planned_visits.eq(0)]),
            ("missing", gaps.loc[gaps.skipped_planned_visits.gt(0)]),
            ("reordered", gaps.loc[gaps.skipped_planned_visits.isna()]),
        ]
    }
    target = ROOT / "docs/benchmarks" / (args.name + ".json")
    images = [ROOT / "docs/images" / f"{args.name}_{name}.png" for name in FIGURES]
    for path in [target, *images]:
        if path.exists():
            raise FileExistsError(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    images[0].parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    for name, path in zip(FIGURES, images):
        shutil.copyfile(args.audit / (name + ".png"), path)


if __name__ == "__main__":
    main()
