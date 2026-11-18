"""Audyt chronologii GPS we wszystkich kohortach bez zmiany zamrożonych danych."""

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from run_final_propagation import matched_links

from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.sim.network import build_network
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from krakbus.validation.inputs import _observation

logger = logging.getLogger(__name__)


def endpoint_evidence(raw, kind):
    """Wybiera dokładnie ten sam dobry epizod co normalizacja zdarzeń."""
    good = raw[f"{kind}_good"].fillna(False) & np.isfinite(raw[f"{kind}_delay_s"])
    selected = raw.loc[good].sort_values([f"{kind}_ts", f"{kind}_delay_s"])
    columns = KEY + [f"{kind}_ts", f"{kind}_unc", "lat", "lon", "trip_remapped"]
    return selected.drop_duplicates(KEY, keep="first" if kind == "arr" else "last")[
        columns
    ]


def classify_timing(frame):
    """Porównuje chronologię punktową i przedziały [poprzedni, następny raport]."""
    frame = frame.copy()
    gap = frame.reserve_s + frame.dep_delay_s - frame.end_delay_s
    source_gap = frame.next_dep_ts - frame.previous_arr_ts
    if not np.isfinite(np.r_[gap, source_gap]).all() or not np.allclose(
        gap, source_gap, atol=1e-6, rtol=0
    ):
        raise ValueError("błąd arytmetyki czasu względem źródłowych epizodów")
    frame["actual_gap_s"] = gap
    frame["interval_gap_s"] = gap + frame.previous_arr_unc + frame.next_dep_unc
    if not np.isfinite(frame.interval_gap_s.to_numpy(float)).all():
        raise ValueError("brak niepewności dla dobrych końców")
    frame["timing_status"] = np.where(
        gap.ge(0),
        "ordered",
        np.where(
            frame.interval_gap_s.ge(0), "uncertainty_overlap", "disjoint_intervals"
        ),
    )
    return frame


def day_audit(root, output, day, cohort, net):
    """Łączy pary z dowodami czasów i wyznacza klucze do niezależnej analizy wrażliwości."""
    plan = plan_frame(net)
    raw = pd.read_parquet(root / "cohort-inputs/events" / (day + ".parquet"))
    observed = _observation(raw, plan)
    chains = pd.read_parquet(root / "cohort-inputs/chains" / (day + ".parquet"))
    links = matched_links(
        plan.join(net.trips[["prev_trip", "layover_in_s"]], on="trip_id"),
        observed,
        chains,
    )
    links = links.loc[links.vehicle_status.eq("same")].copy()
    previous = endpoint_evidence(raw, "arr").rename(
        columns={
            "trip_id": "prev_trip",
            "stop_sequence": "prev_sequence",
            "arr_ts": "previous_arr_ts",
            "arr_unc": "previous_arr_unc",
            "lat": "previous_lat",
            "lon": "previous_lon",
            "trip_remapped": "previous_remapped",
        }
    )
    following = endpoint_evidence(raw, "dep").rename(
        columns={
            "dep_ts": "next_dep_ts",
            "dep_unc": "next_dep_unc",
            "lat": "next_lat",
            "lon": "next_lon",
            "trip_remapped": "next_remapped",
        }
    )
    links = links.merge(
        previous,
        on=["service_date", "prev_trip", "prev_sequence"],
        validate="one_to_one",
    ).merge(following, on=KEY, validate="one_to_one")
    links = classify_timing(links)
    rows = []
    for route, part in [("__all__", links), *links.groupby("route_id", sort=True)]:
        rows.append(
            {
                "day": day,
                "cohort": cohort,
                "route_id": route,
                "n_same_vehicle": len(part),
                "n_point_reversed": int(part.actual_gap_s.lt(0).sum()),
                "n_disjoint_intervals": int(
                    part.timing_status.eq("disjoint_intervals").sum()
                ),
                "n_uncertainty_overlap": int(
                    part.timing_status.eq("uncertainty_overlap").sum()
                ),
                "min_gap_s": float(part.actual_gap_s.min()) if len(part) else np.nan,
            }
        )
    suspect = links.loc[links.actual_gap_s.lt(0)].copy()
    endpoint_flags = (
        suspect[["service_date", "prev_trip", "prev_sequence", "timing_status"]]
        .rename(columns={"prev_trip": "trip_id", "prev_sequence": "stop_sequence"})
        .assign(endpoint="previous_arrival")
    )
    endpoint_flags = pd.concat(
        [
            endpoint_flags,
            suspect[KEY + ["timing_status"]].assign(endpoint="next_departure"),
        ],
        ignore_index=True,
    )
    write_partition(
        output,
        day,
        {
            "audit.parquet": pd.DataFrame(rows),
            "suspect.parquet": suspect.assign(cohort=cohort),
            "endpoint-flags.parquet": endpoint_flags,
        },
    )
    logger.info(
        "%s %s: %d par, %d odwróceń, %d rozłącznych przedziałów",
        day,
        cohort,
        len(links),
        len(suspect),
        int(suspect.timing_status.eq("disjoint_intervals").sum()),
    )


def fit_support_audit(root, output, days):
    """Zlicza przecięcia problematycznych par z faktycznie zapisanym wsparciem CALIB."""
    if completed_partition(output, "fit-support"):
        return
    bad = pd.concat(
        [pd.read_parquet(output / "partitions" / d / "suspect.parquet") for d in days],
        ignore_index=True,
    )
    bad = bad.loc[bad.cohort.eq("calib")].rename(
        columns={"trip_id": "next_trip_id", "prev_trip": "trip_id"}
    )
    loops = pd.read_parquet(root / "local-training/support/loops.parquet")
    joined = loops.merge(
        bad[
            [
                "service_date",
                "trip_id",
                "next_trip_id",
                "timing_status",
                "prev_route_id",
            ]
        ],
        on=["service_date", "trip_id", "next_trip_id"],
        how="left",
        validate="one_to_one",
    )
    rows = []
    scopes = [("all_saved_support", joined)] + [
        (str(route), frame) for route, frame in joined.groupby("route_id", sort=True)
    ]
    for scope, frame in scopes:
        rows.append(
            {
                "scope": scope,
                "n_support_loops": len(frame),
                "n_point_reversed": int(frame.timing_status.notna().sum()),
                "n_disjoint_intervals": int(
                    frame.timing_status.eq("disjoint_intervals").sum()
                ),
            }
        )
    write_partition(
        output,
        "fit-support",
        {
            "counts.parquet": pd.DataFrame(rows),
            "affected-loops.parquet": joined.loc[joined.timing_status.notna()],
        },
    )


def run(root, output):
    """Audytuje wszystkie przyjęte kohorty, zachowując niezmienność źródeł i modeli."""
    cohorts = verify_snapshot(root / "cohort-inputs")["metadata"]["cohorts"]
    days = {d: name for name, ds in cohorts.items() if name != "excluded" for d in ds}
    verify_snapshot(root / "local-training")
    reference = json.loads((root / "comparison-test/run.json").read_text())["identity"]
    if sha256(root / "cohort-inputs/snapshot.json") != reference["cohorts"]:
        raise ValueError("inne wejścia niż główny TEST")
    for name, digest in reference["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("zmieniony kod źródłowy zamrożenia")
    identity = {
        "days": days,
        "cohorts_sha256": reference["cohorts"],
        "raw_sha256": reference["raw"],
        "local_training_sha256": sha256(root / "local-training/snapshot.json"),
        "reference_run_sha256": sha256(root / "comparison-test/run.json"),
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/calibration/audit_final_chronology.py",
                "tools/calibration/run_final_propagation.py",
            ),
        ),
        "interpretation": "post_freeze_quality_audit_no_refit",
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        pending = [d for d in days if not completed_partition(output, d)]
        outside = [d for d in pending if days[d] != "calib"]
        index = (
            index_schedule(load_schedule(root / "raw-inputs/static"))
            if outside
            else None
        )
        for day in pending:
            net = (
                load_network(root / "local-training", day)
                if days[day] == "calib"
                else build_network(index, day, "Europe/Warsaw")
            )
            day_audit(root, output, day, days[day], net)
            atomic_write_bytes(
                output / "progress.json",
                json.dumps(
                    {
                        "completed_days": sum(
                            completed_partition(output, d) for d in days
                        ),
                        "planned_days": len(days),
                        "status": "running",
                    }
                ).encode(),
            )
        fit_support_audit(root, output, days)
        atomic_write_bytes(
            output / "progress.json",
            json.dumps({"completed_days": len(days), "status": "complete"}).encode(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    setup_logging("INFO")
    run(args.root.resolve(), args.out or args.root / "chronology-audit-v1")
