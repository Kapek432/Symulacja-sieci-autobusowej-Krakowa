"""Eksportuje pierwszą replikację proponowanej linii przez Libertów do Unity."""

import argparse
import json
import shutil
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.new_line_audit import audit_trajectory
from krakbus.scenarios.new_line_noise import extend_base_noise, remap_new_line_noise
from krakbus.sim.chronological import run_chronological
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition
from krakbus.viz.export_network import build_network, read_gtfs, write_network
from krakbus.viz.geo import to_xz
from tools.journeys.compare_libertow_des import ARCHIVES, DATES, NEW_ROUTE, _prep_day
from tools.unity.export_final_demo import export_events

STUDY = ROOT / "data/processed/scenarios/libertow-des-mpk-v1"
FROZEN = ROOT / "data/processed/final-v1-extended-test"
DESTINATION = ROOT / "unity/Assets/StreamingAssets/data/libertow"


def _geometry(archive, network):
    gtfs = read_gtfs(archive)
    selected = np.flatnonzero(network.trips.route_id.eq(NEW_ROUTE))
    trips = network.trips.index[selected]
    times = network.stop_times.loc[network.stop_times.trip_id.isin(trips)]
    ids = sorted(set(times.stop_id))
    stop_table = gtfs["stops"].drop_duplicates("stop_id").set_index("stop_id").loc[ids]
    x, z = to_xz(stop_table.stop_lat.astype(float), stop_table.stop_lon.astype(float))
    stops = [
        {
            "stop_id": stop.Index,
            "name": stop.stop_name,
            "x": round(stop.x, 1),
            "z": round(stop.z, 1),
        }
        for stop in stop_table.assign(x=x, z=z).itertuples()
    ]
    by_id = {stop["stop_id"]: [stop["x"], stop["z"]] for stop in stops}
    source = build_network(gtfs, ["233", "235"], archive.name)
    existing = {
        (edge["from_stop"], edge["to_stop"]): edge["points"]
        for edge in source["segments"]
    }
    segments = []
    for start, end in network.segments.loc[
        sorted(set(times.seg_id) - {-1}), ["from_stop", "to_stop"]
    ].itertuples(index=False, name=None):
        points = existing.get((start, end))
        # W Korabnikach projekt łączy wzorce o różnych słupkach. Odcinek bez
        # odpowiednika w GTFS pokazujemy jako umowną prostą i wyróżniamy na mapie.
        needs_review = points is None
        segments.append(
            {
                "from_stop": start,
                "to_stop": end,
                "points": by_id[start] + by_id[end] if needs_review else points,
                "routes": [NEW_ROUTE],
                "requires_review": needs_review,
            }
        )
    vx, vz = (
        np.asarray([v for edge in segments for v in edge["points"]]).reshape(-1, 2).T
    )
    meta = {
        "schema_version": source["meta"]["schema_version"],
        "gtfs": archive.name,
        "origin": source["meta"]["origin"],
        "routes": [NEW_ROUTE],
        "n_stops": len(stops),
        "n_segments": len(segments),
        "bbox": {
            "x_min": min(vx.min(), x.min()),
            "x_max": max(vx.max(), x.max()),
            "z_min": min(vz.min(), z.min()),
            "z_max": max(vz.max(), z.max()),
        },
    }
    return {"meta": meta, "stops": stops, "segments": segments}, selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=STUDY / "unity")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.output.exists() or (args.publish and DESTINATION.exists()):
        parser.error("Katalog docelowy już istnieje. Wybierz nowy katalog eksportu.")

    day = DATES[0]
    study = json.loads((STUDY / "run.json").read_text())["identity"]
    seed = study["seeds"][0]
    key = f"{day}-s{seed}"
    partition = STUDY / "partitions" / key
    if study["scope"] != "mpk-maki" or not completed_partition(STUDY, key):
        raise ValueError("Brak kompletnej replikacji referencyjnej Libertowa")
    frozen = FROZEN / "selected-model"
    verify_snapshot(frozen)
    verify_snapshot(frozen / "models")
    archive = FROZEN / "raw-inputs/static" / ARCHIVES[0]
    if (
        sha256(frozen / "snapshot.json") != study["model"]
        or sha256(archive) != study["archives"][archive.name]
    ):
        raise ValueError("Model lub rozkład różni się od użytego w eksperymencie")

    original, _, _, plans, _ = _prep_day(day, archive, study["scope"])
    network = plans["nowa_linia"][0]
    model, origins = ModelRegistry.load(frozen / "models").resolve(
        sorted(original.trips.route_id.unique())
    )
    model = model.model
    actual_seed = CalibrationContext.day_seed(seed, day.isoformat())
    noise = draw_noise(original, model, actual_seed)
    baseline = run_chronological(
        original, np.arange(len(original.trips)), noise, model, {}
    )
    horizon = max(
        net.stop_times[["arr_s", "dep_s"]].max().max() for net, *_ in plans.values()
    )
    bank = extend_base_noise(original, noise, network, model, actual_seed, horizon)
    keys = ["trip_id", "stop_sequence"]
    original_rows = pd.MultiIndex.from_frame(network.stop_times[keys]).get_indexer(
        pd.MultiIndex.from_frame(original.stop_times[keys])
    )
    if (original_rows < 0).any():
        raise ValueError("Brak oryginalnych kursów w wariancie")

    geometry, selected = _geometry(archive, network)
    expected = pd.read_parquet(partition / "audit.parquet")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent, prefix="libertow-unity-") as work:
        folder = Path(work) / "data"
        path = write_network(geometry, folder)
        sources = {
            "selected_model_sha256": study["model"],
            "scenario_partition_sha256": sha256(partition / "snapshot.json"),
            "network_sha256": sha256(path),
            "hypothetical": True,
        }
        for donor in ("235", "233"):
            if origins.get(donor) != "route":
                raise ValueError(f"Brak indywidualnych parametrów linii {donor}")
            variant = replace(
                model, routes=model.routes | {NEW_ROUTE: model.routes[donor]}
            )
            mapped = remap_new_line_noise(
                original, bank, network, variant, actual_seed, bank_network=network
            )
            delays = run_chronological(
                network, np.arange(len(network.trips)), mapped, variant, {}
            )
            np.testing.assert_allclose(
                delays[original_rows], baseline, atol=1e-6, rtol=0
            )
            audit = audit_trajectory(network, delays, variant)
            row = expected.loc[
                expected.variant.eq("nowa_linia") & expected.donor.eq(donor)
            ]
            np.testing.assert_allclose(
                list(audit.values()),
                row[list(audit)].iloc[0].to_numpy(float),
                atol=1e-6,
                rtol=0,
            )
            events = to_events(network, selected, delays, "libertow", seed)
            events = events.loc[events.route_id.eq(NEW_ROUTE)]
            if len(events.trip_id.unique()) != len(selected):
                raise ValueError("Niekompletny eksport zdarzeń nowej linii")
            export_events(
                events,
                geometry,
                variant,
                folder,
                f"libertow_{donor}",
                {**sources, "parameter_donor": donor},
                family="libertow",
                step=5,
                day=day.isoformat(),
                seed=seed,
            )
        folder.rename(args.output)
    if args.publish:
        shutil.copytree(args.output, DESTINATION)


if __name__ == "__main__":
    main()
