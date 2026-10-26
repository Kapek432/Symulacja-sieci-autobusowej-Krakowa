"""Rozszerzenie wsparcia tras bez zmiany dni ani surowych danych calib."""

import argparse
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.leave_line_out import calibration_identity, plan_frame
from krakbus.calib.snapshot import create_snapshot, load_network, verify_snapshot
from krakbus.calib.summary import KEY, Settings, prepare_support


def prepare_scaleout_snapshot(source: Path, output: Path) -> Path:
    """Tworzy migawkę calib dla kalibracji modeli kolejnych linii.

    Args:
        source: Katalog źródłowej, niezmiennej migawki.
        output: Docelowy katalog artefaktu lub plik wynikowy.

    Returns:
        Ścieżka niezmiennej migawki z planem, obserwacjami i warunkami brzegowymi.
    """
    record = verify_snapshot(source)
    metadata = record["metadata"].copy()
    raw_settings = metadata["settings"].copy()
    for name in ("quantiles", "reserve_bins_s"):
        raw_settings[name] = tuple(raw_settings[name])
    settings = Settings(**raw_settings)
    plans, events, chains, routes = [], [], [], set()
    for day in metadata["split"]["calib"]:
        network = load_network(source, day)
        routes.update(network.trips.route_id.astype(str))
        plans.append(
            plan_frame(network).merge(
                network.trips[["prev_trip"]],
                left_on="trip_id",
                right_index=True,
                validate="many_to_one",
            )
        )
        events.append(pd.read_parquet(source / f"raw/events/{day}.parquet"))
        chains.append(pd.read_parquet(source / f"raw/chains/{day}.parquet"))
    plan = pd.concat(plans, ignore_index=True)
    support = prepare_support(
        pd.concat(events, ignore_index=True),
        plan,
        pd.concat(chains, ignore_index=True),
        settings,
        sorted(routes),
    )
    ends = plan.sort_values(KEY).groupby(["service_date", "trip_id"]).tail(1)
    boundary = ends[KEY].merge(support.observed, on=KEY, validate="one_to_one")
    boundary = boundary.loc[np.isfinite(boundary.arr_delay_s)]
    sources = {
        name: source / name
        for name in record["files"]
        if name.startswith(("raw/", "network/")) or name in ("config.yaml", "sim.yaml")
    }
    sources["parent-snapshot.json"] = source / "snapshot.json"
    metadata.update(
        routes=sorted(routes),
        settings=asdict(settings),
        coverage=support.coverage,
        partition="calib",
        parent_training_identity=calibration_identity(record),
        summary_scope="per-route objective; no all-city objective",
    )
    return create_snapshot(
        output.parent,
        output.name,
        metadata,
        {
            "plan.parquet": plan,
            "observed.parquet": support.observed,
            "boundary.parquet": boundary,
            "support/segments.parquet": support.segments,
            "support/loops.parquet": support.loops,
        },
        sources,
        expected_sources={
            name: record["files"][name] for name in sources if name in record["files"]
        },
    )


def main():
    """Uruchamia interfejs wiersza poleceń modułu i zapisuje lub loguje wyniki."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare_scaleout_snapshot(args.source, args.output)


if __name__ == "__main__":
    main()
