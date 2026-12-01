"""Deterministyczny audyt kosztu rzeczywistych rezerw C2, bez skanu szoku."""

import argparse
import logging
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.threshold_inputs import load_design, prepare_inputs
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)


def audit_reserve(design: Path, output: Path, *, resume: bool = False) -> Path:
    """Materializuje pełne sieci C2 i zapisuje koszty bez losowych realizacji.

    Args:
        design: Historyczny YAML #33 z zamrożonymi źródłami, dniami i mnożnikami.
        output: Nowy katalog wyników C2 z atomowymi partycjami i SHA.
        resume: Czy zweryfikować i pominąć ukończone partycje tej samej tożsamości.

    Returns:
        Katalog z planami wejściowymi, przesunięciami, kosztami obiegów i audytem
        każdego wariantu. Czasy mają jednostkę sekund doby GTFS, koszty godzin.

    Raises:
        ValueError: Niezgodna tożsamość źródeł, kodu, wariantu lub wznowienia.
        AssertionError: Naruszenie chronologii planu albo bilansu czasu obiegów.
    """
    raw = load_design(design)
    inputs, cfg, _, _ = prepare_inputs(raw)
    protocol = ROOT / "docs/experiments/REZERWA_PLAN_ODJAZDOW.md"
    identity = {
        "revision": "C2-timetable-audit-only",
        "source_design": raw,
        "protocol_sha256": sha256(protocol),
        "inputs": inputs.fingerprints,
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name) for name in ["numpy", "pandas", "pyarrow", "PyYAML"]
        },
    }
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        sources = {"design.yaml": design, "protocol.md": protocol}
        expected = {name: sha256(path) for name, path in sources.items()}
        for kind in ["training", "evaluation", "registry"]:
            spec = raw["model"][kind]
            sources[f"{kind}-origin.json"] = ROOT / spec["path"] / "snapshot.json"
            expected[f"{kind}-origin.json"] = spec["sha256"]
        registry = ROOT / raw["model"]["registry"]["path"]
        for name, h in verify_snapshot(registry)["files"].items():
            sources[f"models/{name}"] = registry / name
            expected[f"models/{name}"] = h
        tables = {}
        for day in raw["days"]:
            net = inputs.networks[day]
            for name, frame in [
                ("trips", net.trips.reset_index()),
                ("stop_times", net.stop_times),
                ("segments", net.segments.reset_index()),
            ]:
                tables[f"network/{day}/{name}.parquet"] = frame
        write_partition(
            output, "inputs", tables, sources=sources, expected_sources=expected
        )
    for day in raw["days"]:
        net = inputs.networks[day]
        for factor in raw["layover_factors"]:
            key = f"{day}-m{factor:g}"
            if completed_partition(output, key):
                continue
            variant, lineage, blocks = materialize_reserve(net, cfg.model, factor)
            first = variant.trips.row_start.to_numpy(int)
            parent = variant.trips.prev_trip.map(variant.trips.end_s)
            linked = parent.notna()
            actual_gap = variant.trips.start_s - parent
            planned_first = variant.stop_times.arr_s.iloc[first].to_numpy()
            assert np.all(
                actual_gap[linked].to_numpy()
                >= lineage.floor_s[linked.to_numpy()].to_numpy() - 1e-6
            )
            assert np.all(planned_first[linked] >= parent[linked].to_numpy() - 1e-6)
            assert np.allclose(
                actual_gap[linked],
                variant.trips.layover_in_s[linked],
                atol=1e-6,
                rtol=0,
            )
            assert np.isclose(
                blocks.span_change_s.sum(),
                (lineage.new_gap_s - lineage.original_gap_s).sum(),
                atol=1e-5,
                rtol=0,
            )
            pd.testing.assert_frame_equal(
                net.stop_times[["trip_id", "stop_sequence", "t_s"]],
                variant.stop_times[["trip_id", "stop_sequence", "t_s"]],
            )
            old_start, new_start = net.trips.start_s, variant.trips.start_s
            old_window = old_start.ge(25200) & old_start.lt(27000)
            new_window = new_start.ge(25200) & new_start.lt(27000)
            summary = {
                "service_date": day,
                "factor": factor,
                "trips": len(net.trips),
                "blocks": len(blocks),
                "normalized_gaps": int(lineage.normalized.sum()),
                "vehicle_span_change_h": float(blocks.span_change_s.sum() / 3600),
                "gap_change_h": float(
                    (lineage.new_gap_s - lineage.original_gap_s).sum() / 3600
                ),
                "median_abs_shift_s": float(lineage.shift_s.abs().median()),
                "p90_abs_shift_s": float(lineage.shift_s.abs().quantile(0.9)),
                "max_abs_shift_s": float(lineage.shift_s.abs().max()),
                "latest_departure_s": float(variant.stop_times.dep_s.max()),
                "crossing_23h_out": int(
                    (old_start.lt(82800) & new_start.ge(82800)).sum()
                ),
                "crossing_23h_in": int(
                    (old_start.ge(82800) & new_start.lt(82800)).sum()
                ),
                "source_window_in": int((~old_window & new_window).sum()),
                "source_window_out": int((old_window & ~new_window).sum()),
                "schedule_overlaps": int(
                    (planned_first[linked] < parent[linked].to_numpy() - 1e-6).sum()
                ),
            }
            write_partition(
                output,
                key,
                {
                    "lineage.parquet": lineage,
                    "blocks.parquet": blocks,
                    "summary.parquet": pd.DataFrame([summary]),
                },
            )
            LOG.info(
                "C2 %s: zmiana czasu obiegów %.2f h, max przesunięcia %.2f h",
                key,
                summary["vehicle_span_change_h"],
                summary["max_abs_shift_s"] / 3600,
            )
    return output


def main():
    """Uruchamia wyłącznie audyt rozkładów C2 z kontrolą wznowienia."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    audit_reserve(args.design, args.output, resume=args.resume)


if __name__ == "__main__":
    main()
