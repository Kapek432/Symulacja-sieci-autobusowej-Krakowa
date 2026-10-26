"""Smoke DES na stałym wsparciu migawki; bez fitu i bez odczytu bieżącego GTFS."""

import argparse
import logging
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import (
    create_snapshot,
    load_network,
    load_support,
    verify_snapshot,
)
from krakbus.calib.summary import Support, summarize
from krakbus.logger import setup_logging
from krakbus.sim.params import load_sim_config
from krakbus.sim.run import simulate

logger = logging.getLogger("check_calibration")


def check_snapshot(
    path: Path, routes: list[str], seed: int = 0
) -> tuple[pd.DataFrame, dict]:
    """Uruchamia bazową symulację i kontroluje pokrycie migawki.

    Args:
        path: Ścieżka wejściowego lub chronionego artefaktu.
        routes: Identyfikatory wybranych linii.
        seed: Nieujemny seed generatora losowego.

    Returns:
        Tabela porównania statystyk i raport pokrycia.

    Raises:
        ValueError: Linie poza zakresem przygotowanej migawki; brak wsparcia odcinków
            wybranych linii.
    """
    meta = verify_snapshot(path)["metadata"]
    if set(routes) - set(meta["routes"]):
        raise ValueError("linie poza zakresem przygotowanej migawki")
    support = load_support(path)
    cfg = load_sim_config(path / "sim.yaml")
    boundary = pd.read_parquet(path / "boundary.parquet")
    frames = []
    selected = []
    for day in meta["split"]["calib"]:
        net = load_network(path, day)
        ends = (
            boundary.loc[boundary.service_date.eq(day)].set_index("trip_id").arr_delay_s
        )
        events, _ = simulate(net, cfg, routes, "check", seed, "fast", ends)
        frames.append(events)
        selected.append(
            net.trips.loc[net.trips.route_id.astype(str).isin(routes)]
            .reset_index()[["trip_id"]]
            .assign(service_date=day)
        )
    selected = pd.concat(selected).assign(_chosen=True)
    loops = support.loops.merge(selected, on=["service_date", "trip_id"])
    # Poprzednik spoza zakresu staje się boundary, więc nie punktujemy tej pary.
    loops = loops.merge(
        selected.rename(columns={"trip_id": "next_trip_id"}),
        on=["service_date", "next_trip_id"],
        suffixes=("", "_next"),
    )
    paired = Support(
        support.observed,
        support.segments.loc[support.segments.route_id.isin(routes)],
        loops,
        support.settings,
        support.coverage,
    )
    if paired.segments.empty:
        raise ValueError("brak wsparcia odcinków wybranych linii")
    result = summarize(pd.concat(frames, ignore_index=True), paired, source="sim")
    report = {
        "routes": routes,
        "seed": seed,
        "days": len(frames),
        "events": sum(map(len, frames)),
        "segments": len(paired.segments),
        "loops": len(loops),
        "features": len(result),
        "finite": int(result.value.notna().sum()),
    }
    return result, report


def main(argv: list[str] | None = None) -> None:
    """Uruchamia interfejs CLI: Smoke DES na stałym wsparciu migawki; bez fitu i bez odczytu bieżącego GTFS.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--routes", required=True, nargs="+")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--output", required=True, type=Path, help="nowy katalog wyniku"
    )
    args = parser.parse_args(argv)
    setup_logging()
    summary, report = check_snapshot(args.snapshot, args.routes, args.seed)
    create_snapshot(
        args.output.parent,
        args.output.name,
        report,
        {"summary.parquet": summary.reset_index()},
        {"input-snapshot.json": args.snapshot / "snapshot.json"},
    )
    logger.info("smoke %s; wynik %s", report, args.output)


if __name__ == "__main__":
    main()
