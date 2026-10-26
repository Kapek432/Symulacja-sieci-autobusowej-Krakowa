"""Wejścia walidacji z kontrolą podziału, kalendarza i pochodzenia modeli."""

from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.empirical_boundary import EmpiricalBoundary
from krakbus.calib.leave_line_out import (
    calibration_identity,
    check_schedule,
    plan_frame,
)
from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.calib.summary import KEY, normalize
from krakbus.config import ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.sim.network import Network, build_network
from krakbus.validation.protocol import Protocol


@dataclass
class Inputs:
    """Zweryfikowane dane wspólne dla predykcji i oceny walidacyjnej.

    Attributes:
        split: Zamrożone zbiory dat `calib`, `valid` i opcjonalnie `additional`.
        networks: Data obsługi YYYY-MM-DD -> sieć GTFS.
        plan: Plan oceny z kluczem (`service_date`, `trip_id`, `stop_sequence`),
            sąsiedztwem przystanków i czasami w sekundach GTFS.
        observed: Zdarzenia oceny po kontroli rozkładu i jakości; opóźnienia w
            sekundach.
        training: Zdarzenia wyłącznie z calib, z `partition=calib` i metadanymi planu.
        registry: Rejestr parametrów z potwierdzonym pochodzeniem i wykluczeniami linii.
        boundary: Empiryczne warunki brzegowe utworzone wyłącznie z calib.
        fingerprints: Sumy SHA-256 migawki, modeli i dodatkowych artefaktów.
        statuses: Tabela dzień/linia z `n_planned`, `n_good` i statusem braku aktywności
            lub obserwacji.
        stops: Tabela przystanków i współrzędnych; pusta, gdy migawka ich nie zawiera.
    """

    split: dict
    networks: dict[str, Network]
    plan: pd.DataFrame
    observed: pd.DataFrame
    training: pd.DataFrame
    registry: ModelRegistry
    boundary: EmpiricalBoundary
    fingerprints: dict
    statuses: pd.DataFrame
    stops: pd.DataFrame = field(default_factory=pd.DataFrame)


def _observation(raw, plan):
    check_schedule(raw, plan)
    observed, _ = normalize(raw, "obs")
    observed = observed.merge(plan, on=KEY, how="left", validate="one_to_one")
    if observed.route_id.isna().any():
        raise ValueError("obserwacja poza GTFS")
    return observed.loc[
        np.isfinite(observed.arr_delay_s) | np.isfinite(observed.dep_delay_s)
    ].copy()


def load_inputs(snapshot: Path, registry: Path, protocol: Protocol) -> Inputs:
    """Odtwarza wejścia i sprawdza rozdział calib/oceny oraz pochodzenie modeli.

    Args:
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.
        registry: Katalog rejestru zamrożonych modeli.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Wejścia z sieciami dla wszystkich wymaganych dni, treningiem calib i
        obserwacjami oceny; brak obserwacji linii jest opisany w `statuses`.

    Raises:
        ValueError: Gdy wykryto przeciek dni, niezgodny rozkład, model lub tożsamość
            migawki.
        FileNotFoundError: Gdy trzeba odtworzyć sieć, a brakuje archiwów GTFS.
    """
    record = verify_snapshot(snapshot)
    meta = record["metadata"]
    split = meta["split"]
    calib, valid = set(split["calib"]), set(split["valid"])
    evaluation = {d for _, ds in protocol.cohorts for d in ds}
    if not calib or calib & (valid | evaluation):
        raise ValueError("przeciek calib/valid lub pusty calib")
    if set(protocol.calibration_days) != calib:
        raise ValueError("protokół nie pokrywa dni calib migawki")
    if evaluation - (valid | set(split.get("additional", []))):
        raise ValueError("dni oceny poza snapshotem podziału")
    for name, days in protocol.cohorts:
        if name == "valid" and set(days) - valid:
            raise ValueError("kohorta valid poza zamrożonym valid")
    reg = ModelRegistry.load(registry)
    if set(protocol.excluded_routes) != set(reg.excluded_routes):
        raise ValueError("niezgodne wykluczenia linii LOO")
    require_loo_freeze(reg, protocol.routes)
    frozen = yaml.safe_load((registry / "global.yaml").read_text())["calibration"]
    if frozen.get("calibration_identity") != calibration_identity(record):
        raise ValueError("zmienione dane calib względem modelu M3")
    fingerprints = {
        "snapshot": sha256(snapshot / "snapshot.json"),
        "model": {
            **reg.hashes,
            **{
                str(p.relative_to(registry)): sha256(p)
                for p in sorted((registry / "routes").glob("*.yaml"))
            },
        },
    }
    freeze_file = registry / "loo_freeze.yaml"
    if freeze_file.is_file():
        fingerprints["model"]["loo_freeze.yaml"] = sha256(freeze_file)
    if protocol.model_mode == "spatial_loo":
        freeze = yaml.safe_load(freeze_file.read_text())
        artifact = Path(freeze["artifact"])
        if not artifact.is_absolute():
            artifact = ROOT / artifact
        fingerprints["loo_predictions"] = {
            "artifact": sha256(artifact / "snapshot.json"),
            "predictions": sha256(artifact / "predictions/snapshot.json"),
        }
    if any(v.startswith("interaction:") for v in protocol.variants):
        if not protocol.interaction_artifact:
            raise ValueError("brak artefaktu interakcji w protokole")
        interaction_root = Path(protocol.interaction_artifact)
        if not interaction_root.is_absolute():
            interaction_root = ROOT / interaction_root
        verify_snapshot(interaction_root)
        fingerprints["interactions"] = sha256(interaction_root / "snapshot.json")
    # Existing M3 snapshots contain raw valid but cache networks only for calib.
    networks, index = {}, None
    stops = (
        pd.read_parquet(snapshot / "stops.parquet")
        if "stops.parquet" in record["files"]
        else pd.DataFrame()
    )
    feeds = {}
    for day in sorted(calib | evaluation):
        if day in meta["networks"]:
            networks[day] = load_network(snapshot, day)
        else:
            if index is None:
                cfg = load_config(snapshot / "config.yaml")
                static = cfg.data.raw_dir / "static"
                feeds = {p: sha256(p) for p in sorted(static.glob("GTFS_KRK_A_*.zip"))}
                if not feeds:
                    raise FileNotFoundError("brak statycznego GTFS")
                schedule = load_schedule(static)
                stops = schedule.stops
                index = index_schedule(schedule)
            networks[day] = build_network(
                index, day, meta["config"]["data"]["timezone"]
            )
    if any(sha256(p) != checksum for p, checksum in feeds.items()):
        raise ValueError("GTFS zmienił się podczas odczytu")
    fingerprints["gtfs"] = {p.name: checksum for p, checksum in feeds.items()}
    plans, train, observed, statuses, ends = [], [], [], [], {}
    for day, net in networks.items():
        plan = plan_frame(net)
        adjacency = net.stop_times[["trip_id", "stop_sequence"]].copy()
        grouping = net.stop_times.groupby("trip_id", sort=False)
        adjacency["next_sequence"] = grouping.stop_sequence.shift(-1)
        adjacency["to_stop"] = grouping.stop_id.shift(-1)
        adjacency["position"] = grouping.cumcount() / (
            grouping.trip_id.transform("size") - 1
        ).clip(lower=1)
        plan = plan.drop(columns="position").merge(
            adjacency, on=["trip_id", "stop_sequence"], validate="one_to_one"
        )
        plan = plan.merge(
            net.trips[["prev_trip", "layover_in_s"]],
            left_on="trip_id",
            right_index=True,
            validate="many_to_one",
        )
        raw = pd.read_parquet(snapshot / f"raw/events/{day}.parquet")
        if set(raw.service_date.astype(str)) != {day}:
            raise ValueError("obcy dzień w surowych obserwacjach")
        frame = _observation(raw, plan)
        if day in calib:
            last = plan.groupby(["service_date", "trip_id"], sort=False).tail(1)[KEY]
            boundary = frame.loc[frame.route_id.astype(str).isin(reg.training_routes)]
            ends[day] = last.merge(boundary, on=KEY).set_index("trip_id").arr_delay_s
            if protocol.model_mode == "spatial_loo":
                frame = frame.loc[~frame.route_id.astype(str).isin(reg.excluded_routes)]
            train.append(frame.assign(partition="calib"))
        else:
            selected = plan.loc[plan.route_id.astype(str).isin(protocol.routes)]
            frame = frame.loc[frame.route_id.astype(str).isin(protocol.routes)]
            plans.append(selected)
            observed.append(frame)
            for route in protocol.routes:
                n_plan = int(selected.route_id.astype(str).eq(route).sum())
                n_good = int(
                    (
                        frame.route_id.astype(str).eq(route)
                        & np.isfinite(frame.arr_delay_s)
                    ).sum()
                )
                statuses.append(
                    {
                        "service_date": day,
                        "route_id": route,
                        "cohort": protocol.cohort_for(day),
                        "n_planned": n_plan,
                        "n_good": n_good,
                        "status": "inactive"
                        if not n_plan
                        else ("ok" if n_good else "no_good_observations"),
                    }
                )
    bank = EmpiricalBoundary.from_context(
        SimpleNamespace(networks={d: networks[d] for d in calib}, end_delays=ends),
        reg.training_routes,
        reg.excluded_routes,
        reg.assignments,
    )
    empty = pd.DataFrame(columns=KEY + ["route_id", "arr_delay_s"])
    return Inputs(
        split,
        networks,
        pd.concat(plans, ignore_index=True) if plans else empty.copy(),
        pd.concat(observed, ignore_index=True) if observed else empty.copy(),
        pd.concat(train, ignore_index=True),
        reg,
        bank,
        fingerprints,
        pd.DataFrame(statuses),
        stops,
    )
