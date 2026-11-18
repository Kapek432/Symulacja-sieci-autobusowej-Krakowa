"""Odtwarza propagację GPS między planowymi kursami w ośmiu dobach TEST."""

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.snapshot import sha256, verify_snapshot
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
from krakbus.validation.loops import loop_pairs

logger = logging.getLogger(__name__)
RESERVES = ["0-<5", "5-<10", "10-<15", "15+"]
DELAYS = ["<5", "5-<10", "10+"]
MODES = ["planned_endpoints", "same_vehicle", "observed_sequence"]
SCOPES = ["all", "without_704"]


def matched_links(plan, observed, chains):
    """Rozróżnia planową parę, zgodność pojazdu i następstwo w dostępnych raportach.

    Nie przeskakuje brakujących kursów ani końców. Puste identyfikatory nie
    potwierdzają zgodności pojazdu. Opóźnienia i planowana przerwa są w sekundach.
    """
    values = observed[KEY + ["arr_delay_s", "dep_delay_s", "vehicle_id"]].copy()
    values["vehicle_id"] = (
        values.vehicle_id.astype("string").str.strip().replace("", pd.NA)
    )
    links = loop_pairs(plan, values, require_same_vehicle=False)
    links = links.merge(values[KEY + ["vehicle_id"]], on=KEY, validate="one_to_one")
    end_keys = (
        plan.sort_values(["service_date", "trip_id", "arr_s", "dep_s"])
        .groupby(["service_date", "trip_id"], sort=False)
        .tail(1)[KEY]
    )
    vehicles = end_keys.merge(
        values[KEY + ["vehicle_id"]], on=KEY, validate="one_to_one"
    ).rename(columns={"trip_id": "prev_trip", "vehicle_id": "end_vehicle_id"})
    links = links.merge(
        vehicles[["service_date", "prev_trip", "end_vehicle_id"]],
        on=["service_date", "prev_trip"],
        validate="many_to_one",
    )
    missing = links.vehicle_id.isna() | links.end_vehicle_id.isna()
    same = links.vehicle_id.eq(links.end_vehicle_id).fillna(False) & ~missing
    links["vehicle_status"] = np.where(
        missing, "missing", np.where(same, "same", "different")
    )
    meta = (
        plan[["service_date", "trip_id", "route_id"]]
        .drop_duplicates()
        .rename(columns={"trip_id": "prev_trip", "route_id": "prev_route_id"})
    )
    links = links.merge(meta, on=["service_date", "prev_trip"], validate="many_to_one")
    chain = chains.loc[
        chains.follows_block.fillna(False) & chains.next_trip_id.notna(),
        ["service_date", "vehicle_id", "trip_id", "next_trip_id"],
    ].copy()
    chain.vehicle_id = chain.vehicle_id.astype("string").str.strip().replace("", pd.NA)
    chain = chain.rename(columns={"trip_id": "prev_trip", "next_trip_id": "trip_id"})
    identity = ["service_date", "vehicle_id", "prev_trip", "trip_id"]
    if chain.duplicated(identity).any():
        raise ValueError("niejednoznaczne obserwowane następstwo kursów")
    links = links.merge(
        chain.assign(observed_consecutive=True),
        on=identity,
        how="left",
        validate="one_to_one",
    )
    links["observed_consecutive"] = links.observed_consecutive.fillna(False).astype(
        bool
    ) & links.vehicle_status.eq("same")
    return links


def binned_counts(links):
    """Zlicza pełną siatkę 12 komórek, zachowując zera liczebności jako braki odsetka."""
    links = links.copy()
    links["reserve_bin_min"] = pd.cut(
        links.reserve_s, [0, 300, 600, 900, np.inf], right=False, labels=RESERVES
    )
    links["end_delay_bin_min"] = pd.cut(
        links.end_delay_s, [-np.inf, 300, 600, np.inf], right=False, labels=DELAYS
    )
    links["delayed"] = links.dep_delay_s.ge(120)
    masks = {
        "planned_endpoints": np.ones(len(links), bool),
        "same_vehicle": links.vehicle_status.eq("same"),
        "observed_sequence": links.observed_consecutive,
    }
    grid = pd.MultiIndex.from_product(
        [RESERVES, DELAYS], names=["reserve_bin_min", "end_delay_bin_min"]
    )
    rows = []
    for mode, mask in masks.items():
        selected = links.loc[mask]
        for scope in SCOPES:
            subset = (
                selected
                if scope == "all"
                else selected.loc[
                    selected.route_id.ne("704") & selected.prev_route_id.ne("704")
                ]
            )
            summary = (
                subset.groupby(["reserve_bin_min", "end_delay_bin_min"], observed=True)
                .delayed.agg(n_pairs="size", n_delayed="sum")
                .reindex(grid, fill_value=0)
                .reset_index()
            )
            if int(summary.n_pairs.sum()) != len(subset):
                raise ValueError("para poza zakresem przedziałów")
            rows.append(summary.assign(mode_name=mode, scope=scope))
    return pd.concat(rows, ignore_index=True)


def run(root, output):
    """Sprawdza źródła głównego TEST i zapisuje niezmienne pary oraz audyt jakości."""
    reference_path = root / "comparison-test/run.json"
    reference = json.loads(reference_path.read_text())["identity"]
    for folder, key in [("raw-inputs", "raw"), ("cohort-inputs", "cohorts")]:
        verify_snapshot(root / folder)
        if sha256(root / folder / "snapshot.json") != reference[key]:
            raise ValueError("zmienione dane głównego TEST")
    for name, digest in reference["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("zmieniony kod przetwarzania głównego TEST")
    identity = {
        "days": reference["days"],
        "reference_run_sha256": sha256(reference_path),
        "raw": reference["raw"],
        "cohorts": reference["cohorts"],
        "reserve_edges_s": [0, 300, 600, 900, "inf"],
        "delay_edges_s": ["-inf", 300, 600, "inf"],
        "departure_threshold_ge_s": 120,
        "primary_mode": "same_vehicle",
        "modes": MODES,
        "scopes": SCOPES,
        "runtime": runtime_fingerprint(
            ROOT, extra_files=("tools/calibration/run_final_propagation.py",)
        ),
        "pandas": pd.__version__,
        "numpy": np.__version__,
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        pending = [d for d in reference["days"] if not completed_partition(output, d)]
        index = (
            index_schedule(load_schedule(root / "raw-inputs/static"))
            if pending
            else None
        )
        for day in pending:
            net = build_network(index, day, "Europe/Warsaw")
            plan = plan_frame(net).join(
                net.trips[["prev_trip", "layover_in_s"]], on="trip_id"
            )
            raw = pd.read_parquet(root / "cohort-inputs/events" / (day + ".parquet"))
            obs = _observation(raw, plan_frame(net))
            chains = pd.read_parquet(root / "cohort-inputs/chains" / (day + ".parquet"))
            links = matched_links(plan, obs, chains)
            trips = net.trips
            planned = trips.prev_trip.notna()
            nonnegative = planned & trips.layover_in_s.ge(0)
            n_ambiguous = int(
                raw.groupby(["service_date", "trip_id"])
                .vehicle_id.nunique(dropna=False)
                .gt(1)
                .sum()
            )
            audit = {
                "day": day,
                "n_planned_links": int(planned.sum()),
                "n_nonnegative_links": int(nonnegative.sum()),
                "n_good_endpoints": len(links),
                "n_missing_endpoints": int(nonnegative.sum()) - len(links),
                "n_same_vehicle": int(links.vehicle_status.eq("same").sum()),
                "n_different_vehicle": int(links.vehicle_status.eq("different").sum()),
                "n_missing_vehicle": int(links.vehicle_status.eq("missing").sum()),
                "n_observed_sequence": int(links.observed_consecutive.sum()),
                "n_ambiguous_trips_excluded": n_ambiguous,
            }
            if audit["n_missing_endpoints"] < 0:
                raise ValueError("więcej par niż planowych połączeń")
            counts = binned_counts(links).assign(day=day, cohort=reference["days"][day])
            write_partition(
                output,
                day,
                {
                    "links.parquet": links,
                    "counts.parquet": counts,
                    "audit.parquet": pd.DataFrame([audit]),
                },
            )
            atomic_write_bytes(
                output / "progress.json",
                json.dumps(
                    {
                        "status": "running",
                        "completed_days": sum(
                            completed_partition(output, d) for d in reference["days"]
                        ),
                        "planned_days": len(reference["days"]),
                    }
                ).encode(),
            )
            logger.info(
                "%s: %d par, ten sam pojazd %d, kolejne w raportach %d",
                day,
                len(links),
                audit["n_same_vehicle"],
                audit["n_observed_sequence"],
            )
        atomic_write_bytes(
            output / "progress.json",
            json.dumps(
                {"status": "complete", "completed_days": len(reference["days"])}
            ).encode(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    setup_logging("INFO")
    run(args.root.resolve(), args.out or args.root / "gps-propagation-test")
