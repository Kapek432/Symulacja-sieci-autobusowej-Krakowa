"""Najpierw niezmienne prognozy global+grupa, potem metryki sześciu linii OOS."""

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.empirical_boundary import EmpiricalBoundary, audit_training_boundary
from krakbus.calib.loo_metrics import compare_events, slopes
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import (
    create_snapshot,
    sha256,
    verify_snapshot,
)
from krakbus.calib.summary import KEY, normalize
from krakbus.config import DEFAULT_CONFIG, ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.sim.run import simulate


def calibration_identity(record):
    """Wybiera tożsamość utrwalonych wejść dotyczących wyłącznie dni calib.

    Args:
        record: Manifest źródłowego dopasowania.

    Returns:
        Daty treningowe i skróty wymaganych plików migawki.
    """
    days = record["metadata"]["split"]["calib"]
    return {
        "days": days,
        "files": {
            name: value
            for name, value in record["files"].items()
            if name in ["boundary.parquet", "observed.parquet", "sim.yaml"]
            or name.startswith("support/")
            or any(
                name.startswith(f"network/{day}/")
                or name in [f"raw/events/{day}.parquet", f"raw/chains/{day}.parquet"]
                for day in days
            )
        },
    }


def plan_frame(net):
    """Łączy czasy przystankowe z metadanymi kursów i datą obsługi.

    Args:
        net: Dzienna sieć GTFS.

    Returns:
        Tabela planu GTFS z identyfikatorami linii, bloków i pozycją na trasie.
    """
    frame = (
        net.stop_times.merge(
            net.trips[["route_id", "direction_id", "block_key"]],
            left_on="trip_id",
            right_index=True,
            validate="many_to_one",
        )
        .assign(service_date=net.service_date)
        .sort_values(KEY)
    )
    group = frame.groupby(["service_date", "trip_id"], sort=False)
    denominator = (group.trip_id.transform("size") - 1).clip(lower=1)
    frame["position"] = group.cumcount() / denominator
    return frame.reset_index(drop=True)


def check_schedule(raw, plan):
    """Sprawdza zgodność poprawnych obserwacji z utrwalonym rozkładem.

    Args:
        raw: Surowe obserwacje z flagami jakości i metadanymi rozkładu.
        plan: Rozkład GTFS z datą, kursem, linią i czasami w sekundach.

    Raises:
        ValueError: GTFS nie pokrywa poprawnych kluczy obserwacji; GTFS zmienił metadane
            obserwacji; GTFS zmienił czas rozkładowy.
    """
    required = raw.loc[raw.arr_good.fillna(False) | raw.dep_good.fillna(False)]
    joined = required.merge(
        plan[KEY + ["route_id", "stop_id", "arr_s", "dep_s"]],
        on=KEY,
        how="left",
        validate="many_to_one",
        suffixes=("_obs", "_plan"),
        indicator=True,
    )
    if joined._merge.ne("both").any():
        raise ValueError("GTFS nie pokrywa poprawnych kluczy obserwacji")
    for name in ["route_id", "stop_id"]:
        if (
            not joined[name + "_obs"]
            .astype(str)
            .eq(joined[name + "_plan"].astype(str))
            .all()
        ):
            raise ValueError("GTFS zmienił metadane obserwacji")
    for name in ["arr_s", "dep_s"]:
        if not np.allclose(
            joined[name + "_obs"].to_numpy(float),
            joined[name + "_plan"].to_numpy(float),
            rtol=0,
            atol=1e-6,
            equal_nan=True,
        ):
            raise ValueError("GTFS zmienił czas rozkładowy")


def predict(networks, registry, routes, bank, seeds, output, split, provenance):
    """Zamraża prognozy linii wyłączonych, korzystając tylko z banku treningowego.

    Args:
        networks: Mapowanie dat obsługi na sieci GTFS.
        registry: Rejestr zamrożonych warstw globalnej, grupowej i lokalnych.
        routes: Identyfikatory wybranych linii.
        bank: Empiryczny bank warunków brzegowych z treningu.
        seeds: Różne nieujemne seedy replikacji symulacji.
        output: Katalog docelowy artefaktów.
        split: Wersjonowany podział dat na calib i valid.
        provenance: Metadane pochodzenia danych i modeli.

    Returns:
        Ścieżka migawki prognoz wraz z modelami i pochodzeniem.

    Raises:
        ValueError: Ten protokół prognoz wymaga wybranego bazowego gamma=0; żadna linia
            walidacyjna nieaktywna w GTFS.
    """
    model, origins = registry.resolve(routes, leave_line_out=True)
    if model.model.gamma != 0:
        raise ValueError("ten protokół prognoz wymaga wybranego bazowego gamma=0")
    model = replace(
        model, boundary="observed"
    )  # Series zawiera losowania banku, nigdy końce kursów OOS.
    events = []
    tables = {}
    statuses = []
    for day, net in sorted(networks.items()):
        plan = plan_frame(net)
        selected = plan.loc[plan.route_id.astype(str).isin(routes)].copy()
        tables[f"plan/{day}.parquet"] = selected
        for route in routes:
            statuses.append(
                {
                    "service_date": day,
                    "route_id": route,
                    "n_planned": int(selected.route_id.astype(str).eq(route).sum()),
                    "active": bool(selected.route_id.astype(str).eq(route).any()),
                    "source": origins[route],
                }
            )
        if selected.empty:
            continue
        for seed in seeds:
            day_seed = CalibrationContext.day_seed(seed, day)
            end_delays = bank.draw(net, routes, day_seed)
            ev, _ = simulate(
                net, model, routes, "leave-line-out", day_seed, "fast", end_delays
            )
            events.append(ev.assign(replication=seed))
    if not events:
        raise ValueError("żadna linia walidacyjna nieaktywna w GTFS")
    tables |= {
        "events.parquet": pd.concat(events, ignore_index=True),
        "coverage.parquet": pd.DataFrame(statuses),
        "bank.parquet": bank.table,
    }
    return create_snapshot(
        output.parent,
        output.name,
        {
            "routes": routes,
            "split": split,
            "seeds": seeds,
            "boundary": "empirical_training_only",
            "model_hashes": registry.hashes,
            "training_routes": list(bank.training_routes),
            "excluded_routes": list(bank.excluded_routes),
            "provenance": provenance,
        },
        tables,
        {
            "global.yaml": registry.root / "global.yaml",
            "groups.yaml": registry.root / "groups.yaml",
        },
    )


def evaluate(
    snapshot, registry_path, output, config=DEFAULT_CONFIG, *, static_dir=None
):
    """Ocenia wyłączone linie na dniach calib i valid bez dopasowania lokalnego.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        registry_path: Katalog rejestru zamrożonych warstw modeli.
        output: Katalog docelowy artefaktów.
        config: Ścieżka głównej konfiguracji projektu.
        static_dir: Katalog statycznych rozkładów GTFS; None używa konfiguracji.

    Returns:
        Ścieżka niezmiennego raportu oceny poza próbą linii.

    Raises:
        ValueError: Wyniki leave-line-out są niezmienne; nowy katalog; zmienione dane
            calib względem zamrożonych parametrów; niepoprawny split calib/valid; GTFS
            zmienił się w trakcie przygotowania; inna zamrożona prognoza; nowy katalog;
            obserwacje poza zamrożonym planem.
        FileNotFoundError: Brak statycznego GTFS.
    """
    if output.exists():
        raise ValueError("wyniki leave-line-out są niezmienne; nowy katalog")
    registry = ModelRegistry.load(registry_path)
    options = yaml.safe_load(config.read_text())["calibration"]["leave_line_out"]
    routes = list(registry.excluded_routes)
    source_record = verify_snapshot(snapshot)
    origin = source_record["metadata"]
    frozen_global = yaml.safe_load((registry_path / "global.yaml").read_text())[
        "calibration"
    ]
    if frozen_global.get("calibration_identity") != calibration_identity(source_record):
        raise ValueError("zmienione dane calib względem zamrożonych parametrów")
    split = origin["split"]
    if (
        not split["calib"]
        or not split["valid"]
        or set(split["calib"]) & set(split["valid"])
    ):
        raise ValueError("niepoprawny split calib/valid")
    train = CalibrationContext.load(snapshot, list(registry.training_routes))
    audit = audit_training_boundary(train, registry.training_routes, routes)
    bank = EmpiricalBoundary.from_context(
        train, registry.training_routes, routes, registry.assignments
    )
    networks = dict(train.networks)
    static_dir = (
        static_dir or load_config(snapshot / "config.yaml").data.raw_dir / "static"
    )
    feeds = sorted(static_dir.glob("GTFS_KRK_A_*.zip"))
    if not feeds:
        raise FileNotFoundError("brak statycznego GTFS")
    feed_hashes = {p.name: sha256(p) for p in feeds}
    idx = index_schedule(load_schedule(static_dir))
    for day in split["valid"]:
        networks[day] = build_network(idx, day, origin["config"]["data"]["timezone"])
    if {p.name: sha256(p) for p in feeds} != feed_hashes:
        raise ValueError("GTFS zmienił się w trakcie przygotowania")
    # Przed prognozą odczytujemy wyłącznie klucze, jakość i czasy rozkładowe.
    columns = KEY + ["route_id", "stop_id", "arr_s", "dep_s", "arr_good", "dep_good"]
    for day, net in networks.items():
        raw = pd.read_parquet(snapshot / f"raw/events/{day}.parquet", columns=columns)
        raw = raw.loc[raw.route_id.astype(str).isin(routes)]
        check_schedule(raw, plan_frame(net))
    prediction = output.parent / (output.name + "-predictions")
    if prediction.exists():
        frozen = verify_snapshot(prediction)["metadata"]
        expected = {
            "training_snapshot_sha256": sha256(snapshot / "snapshot.json"),
            "gtfs_sha256": feed_hashes,
        }
        if (
            frozen["model_hashes"] != registry.hashes
            or frozen["split"] != split
            or frozen["seeds"] != options["seeds"]
            or frozen["provenance"] != expected
        ):
            raise ValueError("inna zamrożona prognoza; nowy katalog")
    else:
        predict(
            networks,
            registry,
            routes,
            bank,
            options["seeds"],
            prediction,
            split,
            {
                "training_snapshot_sha256": sha256(snapshot / "snapshot.json"),
                "gtfs_sha256": feed_hashes,
            },
        )
    # Dopiero po utrwaleniu predykcji odczytujemy opóźnienia linii walidacyjnych.
    simulations = pd.read_parquet(prediction / "events.parquet")
    tables = {"boundary-audit.parquet": audit}
    metrics = []
    positions = []
    hours = []
    coverage = []
    for day, net in sorted(networks.items()):
        plan = pd.read_parquet(prediction / f"plan/{day}.parquet")
        raw = pd.read_parquet(snapshot / f"raw/events/{day}.parquet")
        raw = raw.loc[raw.route_id.astype(str).isin(routes)]
        observed, ambiguous = normalize(raw, "obs")
        observed = observed.merge(
            plan[KEY + ["route_id"]], on=KEY, how="left", validate="one_to_one"
        )
        if observed.route_id.isna().any():
            raise ValueError("obserwacje poza zamrożonym planem")
        simulated = simulations.loc[simulations.service_date.eq(day)]
        result, bins, hourly, pairs = compare_events(
            plan,
            observed,
            simulated,
            min_n=options["min_bin_n"],
            position_bins=options["position_bins"],
            headway_min_s=options["headway_min_s"],
            headway_max_s=options["headway_max_s"],
        )
        partition = "calib" if day in split["calib"] else "valid"
        metrics.append(result.assign(partition=partition))
        positions.append(bins.assign(partition=partition))
        hours.append(hourly.assign(partition=partition))
        tables[f"observed/{day}.parquet"] = observed
        tables[f"headway-pairs/{day}.parquet"] = pairs
        for route in routes:
            n_plan = int(plan.route_id.astype(str).eq(route).sum())
            obs = observed.loc[observed.route_id.astype(str).eq(route)]
            n_good = int(
                np.isfinite(
                    obs.arr_delay_s.to_numpy(dtype=float, na_value=np.nan)
                ).sum()
            )
            coverage.append(
                {
                    "service_date": day,
                    "partition": partition,
                    "route_id": route,
                    "n_planned": n_plan,
                    "n_raw": int(raw.route_id.astype(str).eq(route).sum()),
                    "n_good": n_good,
                    "status": "inactive"
                    if not n_plan
                    else ("ok" if n_good else "no_good_observations"),
                    "day_ambiguous_trips_all_routes": ambiguous,
                }
            )
    curves = pd.concat(positions, ignore_index=True)
    tables |= {
        "metrics.parquet": pd.concat(metrics, ignore_index=True),
        "position-curves.parquet": curves,
        "hourly-curves.parquet": pd.concat(hours, ignore_index=True),
        "slopes.parquet": slopes(curves, options["position_bins"]),
        "coverage.parquet": pd.DataFrame(coverage),
    }
    sources = {
        "inputs/config.yaml": config,
        "inputs/global.yaml": registry_path / "global.yaml",
        "inputs/groups.yaml": registry_path / "groups.yaml",
        "inputs/training-snapshot.json": snapshot / "snapshot.json",
    }
    sources.update(
        {
            f"predictions/{name}": prediction / name
            for name in verify_snapshot(prediction)["files"]
        }
    )
    sources["predictions/snapshot.json"] = prediction / "snapshot.json"
    for day in networks:
        sources[f"raw/events/{day}.parquet"] = snapshot / f"raw/events/{day}.parquet"
    sources.update(
        {
            str(p.relative_to(ROOT)): p
            for p in [
                Path(__file__),
                ROOT / "src/krakbus/calib/loo_metrics.py",
                ROOT / "src/krakbus/calib/empirical_boundary.py",
                ROOT / "src/krakbus/calib/registry.py",
            ]
        }
    )
    return create_snapshot(
        output.parent,
        output.name,
        {
            "routes": routes,
            "model_hashes": registry.hashes,
            "split": split,
            "options": options,
            "boundary": "empirical_training_only",
            "prediction_sha256": sha256(prediction / "snapshot.json"),
            "warning": "Spatial OOS on calib and valid days; pooled MC KS is descriptive, not an independent-sample p-value. Sparse bins undefined, never imputed.",
        },
        tables,
        sources,
    )


def main(argv=None):
    """Uruchamia interfejs CLI: Najpierw niezmienne prognozy global+grupa, potem metryki sześciu linii OOS.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["snapshot", "registry", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--static-dir", type=Path)
    args = parser.parse_args(argv)
    setup_logging()
    evaluate(
        args.snapshot,
        args.registry,
        args.output,
        args.config,
        static_dir=args.static_dir,
    )


if __name__ == "__main__":
    main()
